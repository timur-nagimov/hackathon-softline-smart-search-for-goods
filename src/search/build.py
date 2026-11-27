"""Build an offline JSON/FTS index and atomically publish its generation."""

import argparse
import hashlib
import json
import os
import resource
import shutil
import sqlite3
import sys
import tempfile
import time
from collections import Counter
from datetime import date
from pathlib import Path

import yaml

from search import project_path
from search.feed import parse_feed_with_categories
from search.knowledge import _load as _load_sourced_knowledge
from search.models import Product
from search.monetary_json import _loads_products

FTS_WEIGHTS = (0.0, 10.0, 5.0, 3.0, 2.0, 1.0)


def _decode_rows(payload: str):
    """Decode products.json once when the monetary guard could not change or reject it.

    _loads_products defers every float token, checks monetary precision and then
    walks the whole tree to restore floats. A token that is already the shortest
    repr of its float, as json.dump writes every float in build_index, passes that
    check and restores to the same float, so such payloads decode straight to floats.
    Any other float token falls back to the guarded decoder and its exact errors;
    malformed JSON raises the same JSONDecodeError on either path.
    """
    shortest = True

    def parse_float(token: str) -> float:
        nonlocal shortest
        number = float(token)
        shortest = shortest and repr(number) == token
        return number

    rows = json.loads(payload, parse_float=parse_float)
    return rows if shortest else _loads_products(payload)


def load_products(path: str | Path) -> list[Product]:
    path = Path(path)
    if path.is_dir():
        path = path / "products.json"
    with path.open(encoding="utf-8") as stream:
        # The rows were just decoded and are never shared, so products adopt them uncopied.
        return [Product._from_owned_dict(row) for row in _decode_rows(stream.read())]


def _aliases(path: Path) -> tuple[dict[str, list[str]], dict]:
    """Read aliases with the legacy entries-only build contract.

    Diagnostics describe this file, not other query knowledge. alias_count counts
    eligible records; indexed_alias_count counts product associations (a vendor
    alias can occur on many products). Exclude path from semantic determinism
    comparisons: it records diagnostic provenance only.
    """
    diagnostics = {
        "path": str(path.absolute()),
        "status": "missing",
        "aliases_available": False,
        "alias_count": 0,
        "indexed_alias_count": 0,
    }
    if not path.exists():
        return {}, diagnostics
    with path.open(encoding="utf-8") as stream:
        document = yaml.safe_load(stream)
    if not isinstance(document, dict):
        raise ValueError(f"{path}: expected a knowledge mapping")
    if "schema_version" in document:
        # Use the existing validator for versioned knowledge, including --aliases
        # filenames outside the default knowledge directory.
        stat = path.stat()
        _load_sourced_knowledge(((str(path.absolute()), stat.st_mtime_ns, stat.st_size),))
    if not isinstance(document.get("entries"), list):
        raise ValueError(f"{path}: entries must be a list")
    required = {"type", "source", "target", "direction", "source_url", "verified_on", "verified_by"}
    relations = {
        "alias",
        "slang",
        "former_name",
        "successor",
        "alternative",
        "compatible_with",
        "complements",
    }
    aliases: dict[str, list[str]] = {}
    for row in document["entries"]:
        if not isinstance(row, dict) or required - row.keys():
            raise ValueError(f"{path}: incomplete sourced knowledge entry")
        if any(not isinstance(row[field], str) or not row[field] for field in required):
            raise ValueError(f"{path}: evidence fields must be nonempty strings")
        if row["type"] not in relations or row["direction"] != "source_to_target":
            raise ValueError(f"{path}: unsupported relation or direction")
        try:
            date.fromisoformat(row["verified_on"])
        except ValueError as error:
            raise ValueError(f"{path}: invalid verified_on date") from error
        if row["target"].split(":", 1)[0] not in {"group", "vendor", "family", "category"}:
            raise ValueError(f"{path}: untyped target")
        if (
            row["type"] in {"alias", "slang", "former_name"}
            and row.get("evidence_status") != "proposed"
        ):
            aliases.setdefault(row["target"], []).append(row["source"])
    count = sum(map(len, aliases.values()))
    diagnostics.update(
        status="loaded" if document["entries"] else "empty",
        aliases_available=bool(count),
        alias_count=count,
    )
    return aliases, diagnostics


def build_index(
    feed: str | Path,
    output: str | Path | None = None,
    *,
    aliases_path: str | Path | None = None,
) -> dict:
    """Publish files together through an atomic internal generation pointer.

    The output itself stays a real directory so tooling can traverse its paths.
    Stable file symlinks address .current, swapped once a generation is complete.
    Previous generations remain usable by readers.
    """
    started = time.perf_counter()
    output = Path(output) if output is not None else project_path("data/index")
    output = output.absolute()
    output.parent.mkdir(parents=True, exist_ok=True)
    names = ("products.json", "search.sqlite3", "metadata.json")
    managed = (output / ".current").is_symlink()
    if output.is_symlink() or (output.exists() and not output.is_dir()):
        raise ValueError("Output must be a real directory")
    if output.exists() and any(output.iterdir()):
        if not managed or any(
            not (output / name).is_symlink() or os.readlink(output / name) != f".current/{name}"
            for name in names
        ):
            raise ValueError("Output is nonempty and not a managed index; choose a new path")
    products, categories = parse_feed_with_categories(feed)
    aliases, knowledge = _aliases(
        Path(aliases_path) if aliases_path else project_path("knowledge/aliases.yaml")
    )
    generation = Path(tempfile.mkdtemp(prefix=f".{output.name}-", dir=output.parent))
    link = generation.with_name(generation.name + ".link")
    created_links = []
    try:
        with (generation / "products.json").open("w", encoding="utf-8") as stream:
            stream.write("[")
            for i, product in enumerate(products):
                if i:
                    stream.write(",")
                json.dump(product.to_dict(), stream, ensure_ascii=False, allow_nan=False)
            stream.write("]\n")
        with sqlite3.connect(generation / "search.sqlite3") as db:
            db.execute(
                "CREATE VIRTUAL TABLE products_fts USING fts5("
                "product_key UNINDEXED,name,vendor,aliases,category,description,"
                "tokenize='unicode61')"
            )
            for product in products:
                words = aliases.get(product.product_key, []) + aliases.get(
                    f"vendor:{product.vendor}", []
                )
                knowledge["indexed_alias_count"] += len(words)
                db.execute(
                    "INSERT INTO products_fts VALUES (?,?,?,?,?,?)",
                    (
                        product.product_key,
                        product.name,
                        product.vendor,
                        " ".join(words),
                        " > ".join(product.category_path),
                        product.description,
                    ),
                )
            db.execute(
                "CREATE VIEW weighted_products AS SELECT *, "
                "bm25(products_fts,0,10,5,3,2,1) AS score FROM products_fts"
            )
        digest = hashlib.sha256()
        with Path(feed).open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(block)
        stats = {
            "products": len(products),
            "variants": sum(len(p.variants) for p in products),
            "products_by_type": dict(Counter(p.product_type for p in products)),
            "category_parents": {
                category.id: category.parent_id
                for category in categories.values()
                if category.parent_id
            },
            "source_bytes": Path(feed).stat().st_size,
            "source_sha256": digest.hexdigest(),
            "source": str(Path(feed).absolute()),
            "catalog_date": products[0].raw_fields.get("catalog_date"),
            "elapsed_seconds": time.perf_counter() - started,
            "peak_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            * (1 if sys.platform == "darwin" else 1024),
            "fts_weights": FTS_WEIGHTS,
            "knowledge": knowledge,
        }
        (generation / "metadata.json").write_text(
            json.dumps(stats, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        output.mkdir(exist_ok=True)
        if not managed:
            for name in names:
                (output / name).symlink_to(f".current/{name}")
                created_links.append(output / name)
        link.symlink_to(f"../{generation.name}", target_is_directory=True)
        os.replace(link, output / ".current")
        return stats
    except BaseException:
        link.unlink(missing_ok=True)
        for created in created_links:
            created.unlink(missing_ok=True)
        shutil.rmtree(generation)
        raise


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("feed", type=Path)
    parser.add_argument("--output", type=Path, default=project_path("data/index"))
    parser.add_argument("--aliases", type=Path)
    args = parser.parse_args()
    stats = build_index(args.feed, args.output, aliases_path=args.aliases)
    print(json.dumps(stats, ensure_ascii=False))


if __name__ == "__main__":
    main()
