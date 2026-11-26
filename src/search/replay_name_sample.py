"""Replay frozen original names with verified local inputs and current runtime.

Outputs are new observations, never replacements for the historical archive.
"""

import argparse
import gzip
import hashlib
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from search import project_path

ARCHIVE = project_path("docs/audits/catalogue-name-sample")
CANONICAL = ("products.json", "search.sqlite3", "metadata.json")


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path: Path, value) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, allow_nan=False, indent=2) + "\n",
                    encoding="utf-8")


def verify(index: Path, feed: Path, plan: dict, expected: dict) -> dict:
    """Pin once, verify independent bytes and source binding before any output."""
    pinned = (index / ".current").resolve(strict=True) if (index / ".current").is_symlink() \
        else index.resolve(strict=True)
    required = {"feed.xml", *("index/" + name for name in CANONICAL)}
    if set(expected) != required or expected != plan["verification"]["expected"]:
        raise ValueError("independent expected hashes must match the plan's four canonical hashes")
    paths = {"feed.xml": feed.resolve(strict=True)}
    paths.update({"index/" + name: (pinned / name).resolve(strict=True) for name in CANONICAL})
    if any(paths["index/" + name].parent != pinned for name in CANONICAL):
        raise ValueError("canonical files must belong to one completed index generation")
    observed = {name: digest(path) for name, path in paths.items()}
    for name in required:
        if observed[name] != expected[name]:
            raise ValueError(f"SHA-256 mismatch: {name}")
    metadata = read(paths["index/metadata.json"])
    if metadata["source_sha256"] != expected["feed.xml"]:
        raise ValueError("index source feed hash does not match verified feed")
    products = sorted(read(paths["index/products.json"]), key=lambda p: p["product_key"])
    offsets, limit = plan["offsets"], plan["limit"]
    if (not offsets or len(set(offsets)) != len(offsets)
            or any(type(n) is not int or n < 0 for n in offsets)
            or type(limit) is not int or not 1 <= limit <= 200):
        raise ValueError("invalid frozen offsets or count")
    selected = [{"product_key": p["product_key"], "query": p["name"]}
                for offset in offsets for p in products[offset:offset + limit]]
    if (plan["order"] != "product_key ascending (lexicographic)"
            or len(products) != plan["population"]
            or len(selected) != plan["selected"] or selected != plan["names"]
            or len(selected) != len(offsets) * limit):
        raise ValueError("local catalogue does not preserve frozen selection/counts")
    with sqlite3.connect(paths["index/search.sqlite3"].as_uri() + "?mode=ro", uri=True) as db:
        if db.execute("PRAGMA integrity_check").fetchone() != ("ok",):
            raise ValueError("SQLite integrity check failed")
        count = db.execute("SELECT count(*) FROM products_fts").fetchone()[0]
        if count != len(products):
            raise ValueError("SQLite product count differs from canonical catalogue")
    return {"index_generation": str(pinned), "physical_inputs": {
        name: {"path": str(path), "sha256": observed[name]} for name, path in paths.items()
    }, "expected": expected, "sqlite_integrity": "ok", "fts_products": count}


def replay(*, index: Path, feed: Path, output: Path, plan_path: Path,
           expected_path: Path) -> dict:
    output = output.absolute()
    if output.exists() or output.is_symlink():
        raise ValueError("output collision: choose a new directory")
    resolved = output.resolve()
    protected = [ARCHIVE.resolve(), index.resolve(), feed.resolve(),
                 project_path("src").resolve(), project_path("knowledge").resolve(),
                 project_path("data/eval").resolve(), project_path("tests").resolve()]
    if any(resolved == path or path in resolved.parents for path in protected):
        raise ValueError("output must be outside archived evidence, sources and inputs")
    plan_hash, expected_hash = digest(plan_path), digest(expected_path)
    if plan_path.resolve() == (ARCHIVE / "plan.json").resolve():
        if plan_hash != read(ARCHIVE / "manifest.json")["plan.json"]:
            raise ValueError("frozen plan SHA-256 mismatch")
    plan, expected = read(plan_path), read(expected_path)
    verified = verify(index, feed, plan, expected)
    pinned = Path(verified["index_generation"])
    if resolved == pinned or pinned in resolved.parents:
        raise ValueError("output must be outside the pinned generation")
    started = datetime.now(UTC).isoformat()
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".name-replay-", dir=output.parent) as temporary:
        stage = Path(temporary)
        commands = []
        source_hashes = None
        for i, offset in enumerate(plan["offsets"]):
            report_path, raw_path = stage / f"report-{offset}.json", stage / f"raw-{offset}.json"
            command = [sys.executable, "-m", "search.audit_reachability", "--index", str(pinned),
                       "--limit", str(plan["limit"]), "--offset", str(offset),
                       "--output", str(report_path), "--raw-output", str(raw_path)]
            result = subprocess.run(command, capture_output=True, text=True,
                                    env={**os.environ, "PYTHONHASHSEED": "0"})
            record = {"argv": command, "PYTHONHASHSEED": "0", "returncode": result.returncode,
                      "stdout": result.stdout, "stderr": result.stderr}
            if result.returncode:
                detail = result.stderr or result.stdout
                raise ValueError(f"audit failed at offset {offset}: {detail}")
            report = read(report_path)
            start = i * plan["limit"]
            if (report["status"] != "observed" or not report["stable_inputs"]
                    or [{k: row[k] for k in ("product_key", "query")} for row in report["rows"]]
                    != plan["names"][start:start + plan["limit"]]):
                raise ValueError(f"audit did not preserve frozen selection at offset {offset}")
            current_hashes = report["provenance"]["before"]["sha256"]
            if source_hashes is not None and current_hashes != source_hashes:
                raise ValueError("current source inventories changed between audit processes")
            source_hashes = current_hashes
            with gzip.GzipFile(filename=str(raw_path) + ".gz", mode="wb", mtime=0) as stream:
                stream.write(raw_path.read_bytes())
            raw_path.unlink()
            write(stage / f"command-{offset}.json", record)
            commands.append(record)
        after = verify(pinned, feed, plan, expected)
        if (after != verified or digest(plan_path) != plan_hash
                or digest(expected_path) != expected_hash):
            raise ValueError("replay inputs changed during measurement")
        provenance = {
            "diagnostic_only": True, "started_at": started,
            "completed_at": datetime.now(UTC).isoformat(),
            "notice": "New current-runtime observations; historical timestamps/outcomes unchanged.",
            "plan": {"path": str(plan_path.resolve()), "sha256": plan_hash,
                     "historical_code_revision": plan.get("code_revision"),
                     "historical_verification": plan["verification"]},
            "expected_manifest": {"path": str(expected_path.resolve()), "sha256": expected_hash},
            "selection": {k: plan[k] for k in ("offsets", "limit", "population", "selected")},
            "local_verification": verified, "wrapper_sha256": digest(Path(__file__)),
            "commands": commands,
            "current_sources": "Each report retains current before/after runtime, knowledge, "
                               "configuration and catalogue inventories and environment.",
        }
        write(stage / "replay.json", provenance)
        # Exclusive reservation protects an output created while the audit was running.
        output.mkdir(exist_ok=False)
        for path in stage.iterdir():
            path.rename(output / path.name)
    return provenance


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index", type=Path, required=True)
    parser.add_argument("--feed", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True, help="new replay directory")
    parser.add_argument("--plan", type=Path, default=ARCHIVE / "plan.json",
                        help="frozen plan; override only for a separately labelled diagnostic")
    parser.add_argument("--expected", type=Path, default=ARCHIVE / "expected.json",
                        help="independently supplied canonical SHA-256 manifest")
    args = parser.parse_args(argv)
    try:
        provenance = replay(index=args.index, feed=args.feed, output=args.output,
                            plan_path=args.plan, expected_path=args.expected)
    except (OSError, ValueError, TypeError, KeyError, sqlite3.Error) as exc:
        parser.error(str(exc))
    print(json.dumps({"output": str(args.output), "plan_sha256": provenance["plan"]["sha256"],
                      "selection": provenance["selection"]}))


if __name__ == "__main__":
    main()
