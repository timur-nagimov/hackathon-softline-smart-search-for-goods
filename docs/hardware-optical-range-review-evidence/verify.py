"""Verify the corrected optical-range DEV capture without loading the application."""

import argparse
import gzip
import json
import runpy
from pathlib import Path

HISTORICAL = Path(__file__).resolve().parents[1] / "hardware-optical-measurement-evidence"
shared = runpy.run_path(str(HISTORICAL / "verify.py"))
require = shared["require"]
file_digest = shared["file_digest"]
read_pairs = shared["read_pairs"]
ReplayMetrics = runpy.run_path(str(HISTORICAL / "replay_metrics.py"))["ReplayMetrics"]
MANIFEST_SHA256 = '070c13a02e1dfb7eb03f04e4530576d660da059ebb114779a0383dab6ab4031a'


def check_controls(path, expected, sources):
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        rows = json.load(stream)
    require(len(rows) == expected == 38, "control count")
    seen = set()
    camera_queries = set()
    software = 0
    for row in rows:
        backend, entry, query = row["backend"], row["entry"], row["query"]
        require(backend in {"memory", "sqlite"} and entry in {"search", "http"},
                "control entry")
        key = backend, entry, query
        require(key not in seen, "duplicate control")
        seen.add(key)
        body = row["after"] if entry == "search" else row["response"]
        require(body["query"] == query, "control query")
        card = body["results"][0]
        if row["case_kind"] == "genuine software version":
            software += 1
            require(entry == "search" and row["before"] == body, "software baseline")
            require(body["understanding"]["constraints"]["version"] == "5.0",
                    "software version")
            require(card["product_key"] == "group:22268"
                    and card["constraint_status"]["version"] == "match", "software selection")
            continue
        camera_queries.add(query)
        require(row["case_kind"] in {"original",
                "synthetic query separator; original source SKU"}, "camera provenance")
        if entry == "search":
            require(row["before"]["query"] == query
                    and row["before"]["understanding"]["constraints"]["version"] == "2.8",
                    "camera baseline")
        require("version" not in body["understanding"]["constraints"], "camera version")
        require(body["understanding"]["intent"] == "product", "camera intent")
        sku = card["selected_sku"]
        require(sku in {"451723", "453857"}, "camera SKU")
        source = sources[sku]
        for field in ("name", "vendor", "url", "price"):
            require(card[field] == source[field], f"camera source {field}")
        require(card["product_key"] == "url:" + source["url"]
                and card["product_type"] == "электроника" and card["relevant"], "camera card")
        selected = next(v for v in card["variants"] if v["sku"] == sku)
        require(selected["name"] == source["name"] and selected["currency"] == "RUR",
                "camera selected variant")
        require("version" not in card.get("constraint_status", {})
                and "верси" not in card["explanation"].casefold(), "camera explanation")
        require(len({c["product_key"] for c in body["results"]}) >= 4, "camera coverage")
    require(len(camera_queries) == 9 and software == 2, "control populations")
    for query in camera_queries:
        require(all((backend, entry, query) in seen
                    for backend in ("memory", "sqlite") for entry in ("search", "http")),
                "camera matrix")
    return len(rows)


def verify(directory, *, expected_manifest_sha256=MANIFEST_SHA256, consume_pair=None,
           replay_metrics=True):
    directory = Path(directory)
    try:
        require(file_digest(directory / "manifest.json") == expected_manifest_sha256,
                "manifest SHA")
        manifest = json.loads((directory / "manifest.json").read_bytes())
        require(sum(p.stat().st_size for p in directory.rglob("*") if p.is_file()) <= 50 * 2**20,
                "evidence exceeds 50 MiB")
        for base, records in ((directory, manifest["files"]),
                              (HISTORICAL, manifest["historical_files"])):
            for name, record in records.items():
                require(Path(name).name == name, "artifact name")
                path = base / name
                require(path.is_file() and not path.is_symlink(), "regular artifact")
                require(path.stat().st_size == record["bytes"]
                        and file_digest(path) == record["sha256"], f"artifact identity: {name}")
        comparison = json.loads((directory / "comparison.json").read_bytes())
        for key in ("expected_and_observed", "runtime_inputs", "baseline_understand_sha256"):
            require(manifest[key] == comparison[key], f"capture input: {key}")
        require(comparison["application_revision"] == manifest["candidate_revision"]
                and comparison["baseline_understand_revision"] == manifest["baseline_revision"][:7]
                and comparison["seed"] == 0, "capture revision/seed")
        require(comparison["files"] == {name: manifest["files"][name] for name in
                ("before-dev.jsonl.gz", "after-dev.jsonl.gz", "controls.json.gz")}, "archive pins")
        replay = ReplayMetrics(directory) if replay_metrics else None

        def consume(qid, left, right):
            if replay:
                replay.add(qid, left, right)
            if consume_pair:
                consume_pair(qid, left, right)

        count, changed = read_pairs(directory, comparison, consume)
        require(count == comparison["dev_pairs"] == manifest["rows"], "DEV population")
        if replay:
            replay.verify(comparison["metrics"])
        sources = json.loads((directory / "camera-sources.json").read_bytes())
        return {"rows": count, "changed_ids": changed, "metrics": comparison["metrics"],
                "controls": check_controls(directory / "controls.json.gz",
                                           comparison["controls_count"],
                                           sources)}
    except (KeyError, TypeError, OSError, EOFError, IndexError, StopIteration) as exc:
        raise ValueError(f"invalid corrected optical evidence: {exc}") from exc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", nargs="?", type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    try:
        result = verify(args.directory)
    except ValueError as exc:
        parser.exit(1, f"Verification failed: {exc}\n")
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
