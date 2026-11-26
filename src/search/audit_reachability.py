"""Bounded original-display-name diagnostic, never frozen-test relevance or popularity.

Run ``python -m search.audit_reachability --index PATH --limit 20 --offset 0
--output PATH.json [--raw-output RAW.json]``. At most 200 products are queried.
"""

import argparse
import hashlib
import json
import platform
import sys
from collections import defaultdict
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path

from search import project_path
from search.build import load_products
from search.catalog_audit import _validate_cli_record
from search.rank import search

MAX_LIMIT = 200
POPULATIONS = ("unspecified", "stratified_fixture", "synthetic")
LIMITATIONS = [
    "Diagnostic of original display names only; not frozen-test relevance quality or popularity.",
    "Selection is a bounded product_key-ordered slice, not a representative sample.",
    "Denominators cover observed selected rows only; no whole-catalogue extrapolation.",
    "Self metrics require the exact product_key and relevant=true in the observed position; "
    "fallback presence does not count. Relevance is the engine's flag, not a human judgement.",
    "Exact display-name collisions are ambiguous identities, not unique desired answers; "
    "unambiguous metrics are reported separately. Normalized collisions are not inferred.",
    "Missing observations/evidence have null metrics, never retrieval-failure scores.",
    "Build metadata is retained provenance; its feed hash is not independent feed verification.",
    "Before/after inventories detect persistent changes, not transient edits restored "
    "between checks. "
    "Use a fresh CLI process and keep sources and inputs frozen throughout the run.",
]


def _file_record(path: Path) -> dict:
    try:
        before = path.stat()
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        after = path.stat()
        # Hashing can update atime. Only identity/content change signals matter.
        stable = all(
            getattr(before, name) == getattr(after, name)
            for name in ("st_dev", "st_ino", "st_size", "st_mtime_ns", "st_ctime_ns")
        )
        return {
            "path": str(path.resolve()), "sha256": digest, "bytes": after.st_size,
            "mtime_ns": after.st_mtime_ns, "ctime_ns": after.st_ctime_ns,
            "stable_read": stable,
        }
    except FileNotFoundError:
        return {"path": str(path.resolve()), "sha256": None, "status": "absent"}


def _inventory(index: Path, pinned: Path, knowledge: Path) -> dict:
    package = Path(__file__).resolve().parent
    groups = {
        "catalogue": {name: _file_record(pinned / name) for name in (
            "products.json", "search.sqlite3", "metadata.json",
        )},
        "runtime": {
            str(p.relative_to(package)): _file_record(p) for p in sorted(package.rglob("*.py"))
        },
        "knowledge": {
            str(p.relative_to(knowledge)): _file_record(p)
            for p in sorted(knowledge.rglob("*")) if p.is_file()
        },
        "configuration": {
            name: _file_record(project_path(name)) for name in ("pyproject.toml", "uv.lock")
        },
    }
    hashes = {
        group: hashlib.sha256(json.dumps(
            {name: record["sha256"] for name, record in files.items()}, sort_keys=True,
        ).encode()).hexdigest()
        for group, files in groups.items()
    }
    return {
        "files": groups, "sha256": hashes,
        "index_generation": str((index / ".current").resolve())
        if (index / ".current").is_symlink() else str(index.resolve()),
        "knowledge_path": str(knowledge.resolve()),
    }


def _metric(rows: list[dict], field: str) -> dict:
    values = [row[field] for row in rows if isinstance(row[field], bool)]
    return {
        "numerator": sum(values), "denominator": len(values),
        "rate": sum(values) / len(values) if values else None,
    }


def _observe(row: dict, response: dict, keys: set[str]) -> None:
    if not isinstance(response, dict) or response.get("query") != row["query"]:
        raise ValueError("response must retain the original query")
    cards = response.get("results")
    if not isinstance(cards, list):
        raise ValueError("results must be a list")
    returned = []
    for card in cards:
        if not isinstance(card, dict) or card.get("product_key") not in keys:
            raise ValueError("result must identify a real catalogue product")
        returned.append(card["product_key"])
    if len(set(returned)) != len(returned):
        raise ValueError("duplicate result product keys")
    top = cards[:4]
    row.update(
        observed_first_key=returned[0] if returned else None,
        observed_top4_keys=returned[:4],
        relevant_top4_keys=[c["product_key"] for c in top if c.get("relevant") is True],
        status="observed",
    )
    if any(not isinstance(c.get("relevant"), bool) for c in top):
        row["status"] = "missing_evidence"
        row["explanation"].append("Top-four cards lack explicit boolean relevance evidence.")
        return
    row["self_hit1"] = bool(
        top and top[0]["product_key"] == row["product_key"] and top[0]["relevant"]
    )
    row["self_recall4"] = row["product_key"] in row["relevant_top4_keys"]
    own = next((c for c in top if c["product_key"] == row["product_key"]), None)
    if own:
        row["self_card_explanation"] = own.get("explanation")
    if not row["self_recall4"]:
        row["explanation"].append(
            "Self is absent from relevant top four; this single name does not prove "
            "the product is unreachable by other queries."
        )
    understanding = response.get("understanding", {})
    if isinstance(understanding, dict) and understanding.get("intent") == "unknown":
        row["explanation"].append("Engine reported unknown intent for this original name.")


def audit_reachability(
    index: str | Path, *, limit: int = 20, offset: int = 0,
    knowledge_dir: str | Path = "knowledge", source_population: str = "unspecified",
) -> tuple[dict, dict]:
    """Return report and complete JSON response snapshots; never write source data."""
    if not 1 <= limit <= MAX_LIMIT or offset < 0:
        raise ValueError("limit must be 1..200 and offset must be nonnegative")
    if source_population not in POPULATIONS:
        raise ValueError("unknown source population")
    index = Path(index).absolute()
    if not index.is_dir():
        raise ValueError("index must be a directory containing canonical products.json")
    # Resolve the publication pointer once; loader and rank consume the same generation.
    pinned = (index / ".current").resolve(strict=True) if (index / ".current").is_symlink() \
        else index.resolve()
    knowledge = project_path(knowledge_dir).absolute()
    before = _inventory(index, pinned, knowledge)
    data = json.loads((pinned / "products.json").read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError("products.json must be an array")
    for i, record in enumerate(data):
        _validate_cli_record(record, f"products[{i}]")
    products = sorted(load_products(pinned), key=lambda p: p.product_key)
    keys = {p.product_key for p in products}
    if len(keys) != len(products) or any(not key.strip() for key in keys):
        raise ValueError("canonical products must have unique nonempty product keys")
    names = defaultdict(list)
    for product in products:
        if product.name.strip():
            names[product.name].append(product.product_key)
    collisions = {name: members for name, members in sorted(names.items()) if len(members) > 1}
    metadata_path = pinned / "metadata.json"
    metadata = json.loads(metadata_path.read_text(encoding="utf-8")) \
        if metadata_path.exists() else None
    observed_at = datetime.now(UTC).isoformat()
    rows, raw_rows = [], []
    for product in products[offset:offset + limit]:
        row = {
            "product_key": product.product_key, "query": product.name,
            "name_collision_keys": collisions.get(product.name, []),
            "status": "missing_observation", "observed_first_key": None,
            "observed_top4_keys": None, "relevant_top4_keys": None,
            "self_hit1": None, "self_recall4": None, "explanation": [],
        }
        if row["name_collision_keys"]:
            row["explanation"].append(
                "Several catalogue identities share this exact display name; "
                "self identity is ambiguous without additional attributes."
            )
        raw = {"product_key": product.product_key, "query": product.name, "response": None}
        if not product.name.strip():
            row["explanation"].append("No nonempty source display name; no search observation.")
        else:
            try:
                response = search(
                    product.name, products, index_dir=pinned, knowledge_dir=knowledge, limit=4,
                )
                # Snapshot immediately, including all cards, understanding and response fields.
                raw["response"] = json.loads(json.dumps(response, allow_nan=False))
            except Exception as exc:
                row["status"] = "search_error"
                raw["error"] = f"{type(exc).__name__}: {exc}"
                row["explanation"].append("Search observation unavailable: " + raw["error"])
            else:
                try:
                    _observe(row, raw["response"], keys)
                except (ValueError, TypeError) as exc:
                    row["status"] = "invalid_response"
                    row["explanation"].append("Response evidence unusable: " + str(exc))
        raw["status"] = row["status"]
        rows.append(row)
        raw_rows.append(raw)
    after = _inventory(index, pinned, knowledge)
    stable = before == after and all(
        record.get("stable_read", True)
        for snapshot in (before, after) for files in snapshot["files"].values()
        for record in files.values()
    )
    status = "observed"
    if not products:
        status = "empty_catalogue"
    elif not rows:
        status = "empty_selection"
    elif any(row["status"] != "observed" for row in rows):
        status = "partial"
    if not stable:
        status = "preliminary"
    unambiguous = [r for r in rows if not r["name_collision_keys"]]
    summary = {
        "selected_rows": len(rows),
        "observed_rows": sum(r["status"] == "observed" for r in rows),
        "unscored_rows": sum(r["self_recall4"] is None for r in rows),
        "selected_collision_rows": sum(bool(r["name_collision_keys"]) for r in rows),
        "self_hit1": _metric(rows, "self_hit1"),
        "self_recall4": _metric(rows, "self_recall4"),
        "unambiguous_self_hit1": _metric(unambiguous, "self_hit1"),
        "unambiguous_self_recall4": _metric(unambiguous, "self_recall4"),
    }
    report = {
        "schema_version": 1, "observed_at": observed_at, "status": status,
        "diagnostic_only": True, "stable_inputs": stable,
        "provenance": {"before": before, "after": after},
        "environment": {
            "python": sys.version, "platform": platform.platform(),
            "dependencies": {name: version(name) for name in (
                "lxml", "rapidfuzz", "pymorphy3", "pymorphy3-dicts-ru", "PyYAML",
            )},
        },
        "catalogue": {
            "path": str(pinned), "population_kind": source_population,
            "products": len(products), "variants": sum(len(p.variants) for p in products),
            "build_metadata": metadata, "name_collision_groups": collisions,
            "name_collision_products": sum(map(len, collisions.values())),
        },
        "selection": {
            "order": "product_key ascending (lexicographic)", "offset": offset,
            "requested_limit": limit, "maximum_limit": MAX_LIMIT, "count": len(rows),
            "coverage_fraction": len(rows) / len(products) if products else None,
            "partial_catalogue": len(rows) < len(products),
        },
        "rows": rows, "summary": summary, "limitations": LIMITATIONS,
    }
    raw_report = {
        "schema_version": 1, "observed_at": observed_at, "status": status,
        "provenance": report["provenance"], "records": raw_rows,
    }
    return report, raw_report


def _check_outputs(paths: list[Path], index: Path, knowledge: Path) -> None:
    resolved = [p.resolve() for p in paths]
    protected = [
        index.resolve(), (index / ".current").resolve(), project_path(knowledge).resolve(),
        Path(__file__).resolve().parent, project_path("data/eval").resolve(),
        project_path("tests/fixtures").resolve(),
    ]
    if len(set(resolved)) != len(resolved):
        raise ValueError("output and raw-output must be different files")
    for path in resolved:
        if any(path == root or root in path.parents for root in protected) or path in (
            project_path("pyproject.toml").resolve(), project_path("uv.lock").resolve(),
        ):
            raise ValueError("output must not overwrite catalogue, knowledge, runtime or labels")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index", type=Path, required=True)
    parser.add_argument("--limit", type=int, default=20)
    parser.add_argument("--offset", type=int, default=0)
    parser.add_argument("--knowledge-dir", type=Path, default=project_path("knowledge"))
    parser.add_argument("--source-population", choices=POPULATIONS, default="unspecified")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--raw-output", type=Path)
    args = parser.parse_args(argv)
    try:
        _check_outputs(
            [args.output] + ([args.raw_output] if args.raw_output else []),
            args.index, args.knowledge_dir,
        )
        report, raw = audit_reachability(
            args.index, limit=args.limit, offset=args.offset,
            knowledge_dir=args.knowledge_dir, source_population=args.source_population,
        )
    except (OSError, ValueError, TypeError) as exc:
        parser.error(str(exc))
    for path, payload in ((args.output, report), (args.raw_output, raw)):
        if path:
            path.parent.mkdir(parents=True, exist_ok=True)
            encoded = json.dumps(payload, ensure_ascii=False, allow_nan=False, indent=2)
            path.write_text(encoded + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "output": str(args.output),
                      "summary": report["summary"]}, ensure_ascii=False, allow_nan=False))
    if report["status"] != "observed":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
