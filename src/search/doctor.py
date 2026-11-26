"""Inspect local demo inputs without building, downloading or starting a server."""

import argparse
import hashlib
import json
import os
import re
import sqlite3
import stat
from contextlib import closing
from pathlib import Path

from search import project_path
from search.catalog_audit import _validate_cli_record
from search.knowledge import load_knowledge
from search.models import Product

_COLUMNS = ("product_key", "name", "vendor", "aliases", "category", "description")
_LIMITS = (
    "Local input readiness only; no search-quality, compatibility, full-catalogue "
    "coverage or whole-field FTS fidelity verification. Source scope is unknown."
)


def _present(path: Path) -> bool:
    # A dangling symlink is a broken present input, never an optional absence.
    return os.path.lexists(path)


def _read(path: Path) -> bytes:
    if not stat.S_ISREG(path.stat().st_mode):
        raise ValueError("Expected a regular file")
    return path.read_bytes()


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _file_sha(path: Path) -> str:
    if not stat.S_ISREG(path.stat().st_mode):
        raise ValueError("Expected a regular file")
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _json(data: bytes):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("Duplicate JSON field")
            result[key] = value
        return result

    def constant(_):
        raise ValueError("Nonfinite JSON number")

    return json.loads(data.decode("utf-8"), object_pairs_hook=pairs, parse_constant=constant)


def _pin(index: Path) -> Path:
    if index.is_dir():
        pointer = index / ".current"
        if _present(pointer):
            # Resolve exactly once, before reading any generation member.
            generation = pointer.resolve(strict=True)
            if not generation.is_dir():
                raise ValueError("Invalid generation")
            products = (generation / "products.json").resolve(strict=True)
            if products.parent != generation:
                raise ValueError("Product file outside pinned generation")
            return products
        index = index / "products.json"
    return index.resolve(strict=True)


def _companion(generation: Path, name: str) -> Path:
    path = generation / name
    if _present(path) and path.resolve(strict=True).parent != generation:
        raise ValueError("Companion outside pinned generation")
    return path


def _products(path: Path) -> tuple[list[Product], str]:
    data = _read(path)
    rows = _json(data)
    if not isinstance(rows, list) or not rows:
        raise ValueError("Expected nonempty Product array")
    products = []
    for row in rows:
        _validate_cli_record(row, "product")
        product = Product.from_dict(row)
        if not product.product_key.strip() or not product.name.strip():
            raise ValueError("Empty identity")
        if not product.variants:
            raise ValueError("No purchasable variant records")
        products.append(product)
    keys = [p.product_key for p in products]
    if len(set(keys)) != len(keys):
        raise ValueError("Duplicate product keys")
    return products, _sha(data)


def _fts(path: Path, keys: set[str]) -> str:
    if not stat.S_ISREG(path.stat().st_mode):
        raise ValueError("Expected SQLite file")
    # Immutable mode prevents SQLite from creating or recovering journals. Refuse
    # existing journals because immutable readers would otherwise ignore WAL data.
    if any(_present(Path(str(path) + suffix)) for suffix in ("-wal", "-journal")):
        raise ValueError("Not a completed SQLite snapshot")
    before = _file_sha(path)
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
        db.execute("PRAGMA query_only=ON")
        db.execute("PRAGMA trusted_schema=OFF")
        if db.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
            raise ValueError("SQLite structural error")
        schema = db.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name='products_fts'"
        ).fetchone()
        # Comments are not declarations. Restrict matches to their argument
        # positions so unrelated schema text cannot stand in for these options.
        sql = re.sub(r"/\*.*?\*/|--[^\r\n]*", "", schema[0], flags=re.S) if schema else ""
        if not re.search(r"\bUSING\s+fts5\s*\(", sql, re.I):
            raise ValueError("Expected FTS5 table")
        if not re.search(r"\(\s*product_key\s+UNINDEXED\s*,", sql, re.I):
            raise ValueError("Expected unindexed identity")
        if not re.search(r",\s*tokenize\s*=\s*['\"]unicode61['\"]\s*[,)]", sql, re.I):
            raise ValueError("Expected unicode61 tokenizer")
        columns = tuple(row[1] for row in db.execute("PRAGMA table_info(products_fts)"))
        if columns != _COLUMNS:
            raise ValueError("Unexpected FTS columns")
        rows = db.execute("SELECT product_key FROM products_fts").fetchall()
        if len(rows) != len(keys) or {row[0] for row in rows} != keys:
            raise ValueError("FTS product-key population mismatch")
        # Exercise the actual inverted index, independently of content-table reads.
        db.execute(
            "SELECT product_key FROM products_fts WHERE products_fts MATCH ? LIMIT 1",
            ('"doctorreadinessprobe729104"',),
        ).fetchall()
    if _file_sha(path) != before:
        raise ValueError("Snapshot changed during inspection")
    return before


def diagnose(index: Path, knowledge: Path) -> dict:
    """Return bounded check results; never print input contents or exception text."""
    report = {
        "schema_version": 1,
        "ready": False,
        "mode": "unavailable",
        "source_scope": "unknown",
        "source_verified": False,
        "counts": {"products": None, "variants": None},
        "input_sha256": {},
        "checks": [],
        "limitations": _LIMITS,
    }

    def check(name, operation, diagnostic, action):
        try:
            details = operation()
        except Exception:
            # Loader/parser/SQLite errors can contain catalogue text, credentials
            # or private paths. Emit only this stage's fixed diagnostic/action.
            report["checks"].append(
                {"name": name, "status": "error", "diagnostic": diagnostic, "action": action}
            )
            return False
        report["checks"].append({"name": name, "status": "ok", **(details or {})})
        return True

    pinned = None
    products = []

    def pin():
        nonlocal pinned
        pinned = _pin(project_path(index))
        return {"diagnostic": "Pinned one local product file and its companion directory."}

    pinned_ok = check(
        "index_path",
        pin,
        "Index path or completed generation is missing or unreadable.",
        "Pass --index with an existing index directory or Product JSON file; "
        "restore a completed local snapshot if its pointer is broken.",
    )

    def product_check():
        nonlocal products
        products, digest = _products(pinned)
        report["input_sha256"]["products.json"] = digest
        report["counts"].update(
            products=len(products), variants=sum(len(p.variants) for p in products)
        )
        return {"diagnostic": "Product JSON loads; nonempty unique product keys and variants."}

    loaded = pinned_ok and check(
        "products",
        product_check,
        "Product JSON is unreadable, invalid, empty or has duplicate keys.",
        "Pass --index with a valid Product JSON array or restore the local snapshot; "
        "do not substitute a fixture for a full catalogue.",
    )
    if pinned_ok:

        def metadata_check():
            path = _companion(pinned.parent, "metadata.json")
            if not _present(path):
                return {
                    "status": "warning",
                    "diagnostic": "Optional metadata absent; source unknown.",
                }
            data = _read(path)
            metadata = _json(data)
            if not isinstance(metadata, dict):
                raise ValueError("Expected metadata object")
            if loaded:
                for name, count in report["counts"].items():
                    if name in metadata and (
                        type(metadata[name]) is not int or metadata[name] != count
                    ):
                        raise ValueError("Metadata count mismatch")
            report["input_sha256"]["metadata.json"] = _sha(data)
            counts = "Present counts checked against JSON." if loaded else "Counts not checked."
            return {
                "diagnostic": "Metadata readable. "
                + counts
                + " Source declarations remain unverified; feed not read."
            }

        check(
            "metadata",
            metadata_check,
            "Metadata is unreadable, invalid or its counts disagree.",
            "Restore matching metadata.json from the same completed snapshot or "
            "use a separate valid JSON export without optional metadata.",
        )

        def fts_check():
            path = _companion(pinned.parent, "search.sqlite3")
            if not _present(path):
                if not loaded:
                    return {
                        "status": "skipped",
                        "diagnostic": "SQLite absent; JSON-only mode requires valid Product JSON.",
                    }
                report["mode"] = "json-only"
                return {
                    "status": "warning",
                    "diagnostic": "SQLite FTS absent; JSON-only mode usable.",
                }
            if not loaded:
                raise ValueError("Cannot compare FTS without products")
            digest = _fts(path, {p.product_key for p in products})
            report["input_sha256"]["search.sqlite3"] = digest
            report["mode"] = "json+fts"
            return {
                "diagnostic": "FTS5 schema, readability and exact key population checked; "
                "whole-field fidelity not verified."
            }

        check(
            "fts",
            fts_check,
            "Present SQLite FTS is invalid, incomplete or disagrees with JSON.",
            "Restore search.sqlite3 from the same completed snapshot; for intentional "
            "JSON-only use, choose a separate export with no SQLite companion.",
        )

    def knowledge_check():
        directory = project_path(knowledge)
        entries = load_knowledge(directory)
        hashes = {}
        for name in ("aliases.yaml", "intents.yaml"):
            path = directory / name
            if _present(path):
                hashes[name] = _sha(_read(path))
        report["input_sha256"]["knowledge"] = hashes
        return {
            "status": "ok" if entries else "warning",
            "entries": len(entries),
            "diagnostic": "Existing vocabulary loader accepted aliases/intents. "
            "Relations, promotions and compatibility are not validated here.",
        }

    check(
        "knowledge",
        knowledge_check,
        "Knowledge directory or aliases/intents cannot be loaded.",
        "Pass --knowledge with a readable directory containing valid sourced YAML; "
        "restore its aliases.yaml/intents.yaml if malformed.",
    )

    def web_check():
        hashes = {}
        for name in ("index.html", "app.js", "style.css"):
            hashes[name] = _sha(_read(project_path("web") / name))
        report["input_sha256"]["web"] = hashes
        return {"diagnostic": "Landing page, script and stylesheet are readable at project root."}

    check(
        "web",
        web_check,
        "Required web assets are missing or unreadable at the configured root.",
        "Set SEARCH_PROJECT_ROOT to the checkout or deployment root containing web/ "
        "and knowledge/ before starting Python; restore index.html, app.js and style.css.",
    )
    report["ready"] = bool(loaded) and all(c["status"] != "error" for c in report["checks"])
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index", type=Path, default=None)
    parser.add_argument("--knowledge", type=Path, default=Path("knowledge"))
    parser.add_argument("--json", action="store_true", help="Print one JSON readiness report")
    args = parser.parse_args(argv)
    index = (
        args.index
        if args.index is not None
        else Path(os.environ.get("SEARCH_INDEX_DIR", "data/index"))
    )
    report = diagnose(index, args.knowledge)
    if args.json:
        print(json.dumps(report, ensure_ascii=True, allow_nan=False))
    else:
        print(
            f"{'READY' if report['ready'] else 'NOT READY'}: {report['mode']}; "
            f"products={report['counts']['products']}, variants={report['counts']['variants']}"
        )
        for row in report["checks"]:
            print(f"{row['status'].upper()} {row['name']}: {row['diagnostic']}")
            if "action" in row:
                print(f"  Next: {row['action']}")
        print("Input SHA-256: " + json.dumps(report["input_sha256"], sort_keys=True))
        print(_LIMITS)
    return 0 if report["ready"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
