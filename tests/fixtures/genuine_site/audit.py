"""Offline source-byte and conservative-name audit; never requests the website."""

import csv
import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path
from urllib.parse import urljoin

from catalogue_projection import product_names, provenance
from lxml import html

ROOT = Path("data/baseline/authorized-A1355")
FIXTURES = Path("tests/fixtures/genuine_site")
OUTPUT = Path("docs/evidence")
EXPECTED_PRODUCTS = "f59dc02ce25f843b2b735a3ab2ff0526926881ad0d3c98549cce9da64d21f4ab"
EXPECTED_SQLITE = "68f6deaae6e917a30c1e9ddffeb55a0606e08544b29d4f10b3d57925c89b04c6"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def main():
    with Path("data/site-mapping/products.json").open("rb") as stream:
        assert hashlib.file_digest(stream, "sha256").hexdigest() == EXPECTED_PRODUCTS
    by_name = defaultdict(set)
    products = product_names()
    for product in products:
        by_name[" ".join(product["name"].casefold().split())].add(product["product_key"])
    records = json.loads((OUTPUT / "site_results.json").read_text())
    manifest = json.loads((OUTPUT / "site_results_manifest.json").read_text())
    sources = {s["query"]: s for s in manifest["original_responses"]}
    observed_names = {}
    for record in records:
        source = sources[record["query"]]
        raw = Path(source["original_path"]).read_bytes()
        assert sha(raw) == source["sha256"] and len(raw) == source["raw_size"]
        spans = re.findall(
            rb'<a [^>]*class="b-product-item__description[^"]*"[^>]*>.*?</a>', raw, re.S
        )[:10]
        observed = []
        for span in spans:
            anchor = html.fromstring(span.decode("utf-8"))
            observed.append({
                "name": " ".join(anchor.text_content().split()),
                "url": urljoin("https://store.softline.ru", anchor.get("href")),
            })
        assert observed == [{"name": r["name"], "url": r["url"]} for r in record["results"]]
        snippet = b"\n".join(spans) + b"\n"
        path = FIXTURES / "rankings" / (source["query_id"] + ".html")
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(snippet)
        source["snippet_path"] = str(path)
        source["snippet_sha256"] = sha(snippet)
        for row in record["results"]:
            normalized = " ".join(row["name"].casefold().split())
            candidates = sorted(by_name[normalized])
            assert row["product_key"] == (candidates[0] if len(candidates) == 1 else None)
            observed_names[normalized] = candidates
        if record["provenance"] == "automated_authorized":
            assert sha(raw) == record["sha256"]
        else:
            ordered_path = ROOT / "cohort" / (source["query_id"] + ".ordered.json")
            assert sha(ordered_path.read_bytes()) == record["sha256"]
    cohort = [r for r in csv.DictReader(open("data/eval/queries.csv")) if r["split"] == "test"]
    covered = {r["query"] for r in records}
    excluded = []
    for row in cohort:
        if row["query"] in covered:
            continue
        sidecar = ROOT / "cohort" / (row["query_id"] + ".metadata.json")
        meta = json.loads(sidecar.read_text())
        raw = Path(meta["original_path"]).read_bytes()
        assert sha(raw) == meta["sha256"] and len(raw) == meta["raw_size"]
        excluded.append(
            {k: v for k, v in meta.items() if k != "headers"}
            | {"location": meta["headers"].get("Location"), "reason": "exact_product_redirect"}
        )
    manifest["mapping_audit"] = observed_names
    manifest["mapping_sqlite_sha256"] = EXPECTED_SQLITE
    manifest["mapping_replay"] = provenance(products)
    assert excluded == manifest["unavailable_redirects"], "Acquisition exclusions changed"
    manifest["unavailable_redirects"] = excluded
    manifest["frozen_test_count"] = len(cohort)
    manifest["minimum_rows_per_response"] = min(len(r["results"]) for r in records)
    manifest["maximum_rows_per_response"] = max(len(r["results"]) for r in records)
    manifest["audit"] = (
        "Every ordered row checked against original anchor bytes and unique exact "
        "case/whitespace-folded names in the independently hash-verified full catalogue JSON. "
        "mapping_sqlite_sha256 identifies the historical acquisition index; mapping_replay "
        "identifies the current audit source."
    )
    (OUTPUT / "site_results_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    )
    source_snapshot = {k: manifest[k] for k in (
        "collector", "authorization", "corpus_sha256", "products_sha256",
        "mapping_sqlite_sha256", "original_responses", "unavailable_redirects",
    )}
    source_snapshot["note"] = (
        "Authorized automated source acquisition; original anchor spans, not complete pages. "
        "Final original-HTTP imports and runtime replay are recorded in site_results_manifest.json."
    )
    (FIXTURES / "cohort_sources.json").write_text(
        json.dumps(source_snapshot, ensure_ascii=False, indent=2) + "\n"
    )
    print(json.dumps({"available": len(records), "excluded": len(excluded),
                      "distinct_observed_names": len(observed_names)}))


if __name__ == "__main__":
    main()
