"""DEV-only public-search observations; raw responses stay in ignored owned storage."""

import argparse
import csv
import gzip
import hashlib
import json
import sqlite3
import subprocess
from datetime import UTC, datetime
from pathlib import Path

from search.build import load_products
from search.eval import validate_engine_response
from search.metrics import evaluate
from search.rank import search

ROOT = Path(__file__).resolve().parents[3]
SOURCE_SHA = "27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148"
CANONICAL = ("feed.xml", "index/products.json", "index/search.sqlite3", "index/metadata.json")


def encoded(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False).encode()


def sha256(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_dev(path):
    with Path(path).open(encoding="utf-8", newline="") as stream:
        # Discard other splits before any label analysis or engine call.
        return [row for row in csv.DictReader(stream) if row["split"] == "dev"]


def validate_rows(rows, expected_count):
    if not rows or len(rows) != expected_count:
        raise ValueError("Incomplete DEV population")
    ids = [r["query_id"] for r in rows]
    if len(set(ids)) != len(ids) or any(not key.strip() for key in ids):
        raise ValueError("Duplicate or empty DEV query IDs")
    if any(r["split"] != "dev" or not r["query"].strip() for r in rows):
        raise ValueError("Only nonempty DEV queries are allowed")


def verify_source(full, expected):
    if set(expected) != set(CANONICAL) or expected["feed.xml"] != SOURCE_SHA:
        raise ValueError("Independent expected manifest must cover the original four files")
    observed = {}
    for name in CANONICAL:
        path = full / name
        if path.is_symlink():
            raise ValueError("Source must be an ordinary consumer-owned copy")
        observed[name] = sha256(path)
        if observed[name] != expected[name]:
            raise ValueError(f"SHA-256 mismatch: {name}")
    metadata = json.loads((full / "index/metadata.json").read_text())
    if metadata["source_sha256"] != SOURCE_SHA or metadata["products"] != 12538:
        raise ValueError("Wrong catalog metadata")
    with sqlite3.connect(
        (full / "index/search.sqlite3").resolve().as_uri() + "?mode=ro", uri=True
    ) as db:
        if db.execute("PRAGMA integrity_check").fetchone() != ("ok",):
            raise ValueError("Invalid SQLite index")
        if db.execute("SELECT count(*) FROM products_fts").fetchone() != (12538,):
            raise ValueError("Incomplete SQLite index")
    return observed


def runtime_hashes():
    paths = sorted((ROOT / "src/search").glob("*.py"))
    paths += sorted(p for p in (ROOT / "knowledge").rglob("*") if p.is_file())
    paths += [ROOT / "uv.lock", ROOT / "data/eval/queries.csv", ROOT / "data/eval/manifest.json"]
    return {str(p.relative_to(ROOT)): sha256(p) for p in paths}


def summarize(rows, observations, products):
    """Use official semantics and reject unavailable/partial replay evidence."""
    validate_rows(rows, len(rows))
    ids = [row["query_id"] for row in rows]
    if [o["query_id"] for o in observations] != ids:
        raise ValueError("Observations must cover every DEV input in original order")
    responses = {}
    for row, observed in zip(rows, observations, strict=True):
        response = observed["response"]
        validate_engine_response(response)
        digest = hashlib.sha256(encoded(response)).hexdigest()
        if observed["response_sha256"] != digest or response["query"] != row["query"]:
            raise ValueError("Response digest or query mismatch")
        responses[row["query_id"]] = response
    metrics = evaluate(rows, responses, products=products)
    outcomes = []
    for row in rows:
        response = responses[row["query_id"]]
        outcomes.append({
            **row,
            "metrics": metrics["per_query"][row["query_id"]],
            "predicted_intent": response["understanding"]["intent"],
            "understanding": response["understanding"],
            "response_sha256": hashlib.sha256(encoded(response)).hexdigest(),
            "results": [{k: card.get(k) for k in (
                "product_key", "name", "relevant", "section", "selected_sku"
            )} for card in response["results"]],
        })
    return {"metrics": metrics, "outcomes": outcomes}


def replay(full, output):
    expected_path = full / "expected.json"
    expected = json.loads(expected_path.read_text())
    source_before = verify_source(full, expected)
    hashes_before = runtime_hashes()
    manifest = json.loads((ROOT / "data/eval/manifest.json").read_text())
    if hashes_before["data/eval/queries.csv"] != manifest["csv_sha256"]:
        raise ValueError("Frozen query hash mismatch")
    rows = read_dev(ROOT / "data/eval/queries.csv")
    validate_rows(rows, 466)
    if manifest["split_counts"]["dev"] != len(rows):
        raise ValueError("Frozen DEV count mismatch")
    products = load_products(full / "index")
    if len(products) != 12538 or sum(len(p.variants) for p in products) != 136040:
        raise ValueError("Incomplete full catalog")
    # This complete mapping supplies category membership and category IDCG.
    catalog = {p.product_key: {"product_key": p.product_key,
                              "category_ids": p.category_ids,
                              "category_path": p.category_path} for p in products}
    output.mkdir(parents=True, exist_ok=False)
    started = datetime.now(UTC).isoformat()
    observations = []
    raw_path = output / "responses.jsonl.gz"
    with gzip.open(raw_path, "xb") as stream:
        for index, row in enumerate(rows, 1):
            response = search(row["query"], products, index_dir=full / "index")
            validate_engine_response(response)
            observation = {"query_id": row["query_id"], "response": response,
                           "response_sha256": hashlib.sha256(encoded(response)).hexdigest()}
            stream.write(encoded(observation) + b"\n")
            observations.append(observation)
            if index % 50 == 0:
                print(f"Observed {index}/{len(rows)} DEV queries", flush=True)
    summary = summarize(rows, observations, catalog)
    if runtime_hashes() != hashes_before or verify_source(full, expected) != source_before:
        raise ValueError("Inputs changed during replay; run is preliminary, not reportable")
    report = {
        "provenance": {
            "started_at": started, "finished_at": datetime.now(UTC).isoformat(),
            "runtime_commit": subprocess.check_output(
                ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
            "runtime_hashes": hashes_before, "catalog_hashes": source_before,
            "expected_manifest_sha256": sha256(expected_path),
            "dev_rows_sha256": hashlib.sha256(encoded(rows)).hexdigest(),
            "raw_path": str(raw_path.relative_to(ROOT)), "raw_sha256": sha256(raw_path),
            "response_digests_sha256": hashlib.sha256(encoded([
                [o["query_id"], o["response_sha256"]] for o in observations
            ])).hexdigest(),
            "harness_sha256": sha256(Path(__file__)),
            "split": "dev", "products": len(products), "variants": 136040,
        }, **summary,
    }
    (output / "report.json").write_bytes(encoded(report) + b"\n")
    print(json.dumps({"aggregate": report["metrics"]["aggregate"],
                      "provenance": report["provenance"]}, ensure_ascii=False, indent=2))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    replay(args.full.resolve(), args.output.resolve())
