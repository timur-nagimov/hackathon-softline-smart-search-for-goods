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
from pathlib import Path

import yaml

from search import project_path
from search.feed import parse_feed
from search.models import Product

FTS_WEIGHTS = (0.0, 10.0, 5.0, 3.0, 2.0, 1.0)


def load_products(path: str | Path) -> list[Product]:
    path = Path(path)
    if path.is_dir():
        path = path / "products.json"
    with path.open(encoding="utf-8") as stream:
        return [Product.from_dict(row) for row in json.load(stream)]


def _aliases(path: Path) -> dict[str, list[str]]:
    if not path.exists():
        return {}
    document = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    aliases: dict[str, list[str]] = {}
    for row in document.get("entries", []):
        if (
            row.get("type") in {"alias", "slang", "former_name"}
            and row.get("direction") == "source_to_target"
            and row.get("source_url")
            and row.get("verified_on")
            and row.get("verified_by")
            and row.get("evidence_status") != "proposed"
        ):
            aliases.setdefault(row["target"], []).append(row["source"])
    return aliases


def build_index(
    feed: str | Path,
    output: str | Path | None = None,
    *,
    aliases_path: str | Path | None = None,
) -> dict:
    """Publish both files together using an atomic directory symlink swap.

    Previous generations remain usable by readers. Nonempty ordinary directories
    are rejected rather than moved out from under readers.
    """
    started = time.perf_counter()
    output = Path(output) if output is not None else project_path("data/index")
    output = output.absolute()
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists() and not output.is_symlink():
        if not output.is_dir() or any(output.iterdir()):
            raise ValueError("Output is nonempty and not a managed index; choose a new path")
    products = parse_feed(feed)
    aliases = _aliases(
        Path(aliases_path) if aliases_path else project_path("knowledge/aliases.yaml")
    )
    generation = Path(tempfile.mkdtemp(prefix=f".{output.name}-", dir=output.parent))
    link = generation.with_name(generation.name + ".link")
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
            "source_bytes": Path(feed).stat().st_size,
            "source_sha256": digest.hexdigest(),
            "source": str(Path(feed).absolute()),
            "catalog_date": products[0].raw_fields.get("catalog_date"),
            "elapsed_seconds": time.perf_counter() - started,
            "peak_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            * (1 if sys.platform == "darwin" else 1024),
            "fts_weights": FTS_WEIGHTS,
        }
        (generation / "metadata.json").write_text(
            json.dumps(stats, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        link.symlink_to(generation.name, target_is_directory=True)
        if output.is_dir() and not output.is_symlink():
            output.rmdir()  # Only an empty, unpublished directory can reach this point.
        os.replace(link, output)
        return stats
    except BaseException:
        link.unlink(missing_ok=True)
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
