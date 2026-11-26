"""Reproduce T-1036's authorized, bounded website evidence collection.

Run from the checkout root. Raw responses remain ignored under data/baseline;
only attributed original anchor spans and ordered rankings enter Git.
"""

import argparse
import csv
import hashlib
import json
import sqlite3
import sys
from pathlib import Path
from urllib.parse import urljoin

from lxml import html

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from scripts.capture_baseline import SiteLimiter, fetch, source_url, utcnow  # noqa: E402
from scripts.import_baseline import import_saved  # noqa: E402

ROOT = Path("data/baseline/authorized-A1355")
FIXTURES = Path("tests/fixtures/genuine_site")
PRODUCTS = Path("data/site-mapping/products.json")
EXPECTED_PRODUCTS = "f59dc02ce25f843b2b735a3ab2ff0526926881ad0d3c98549cce9da64d21f4ab"
SQLITE = Path("data/site-mapping/search.sqlite3")
EXPECTED_SQLITE = "68f6deaae6e917a30c1e9ddffeb55a0606e08544b29d4f10b3d57925c89b04c6"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def extract(raw):
    """Use the inspected search-result container, excluding menus and suggestions."""
    tree = html.fromstring(raw)
    headings = tree.xpath('//h1[contains(@class,"b-search__title")]')
    if len(headings) != 1 or not headings[0].text_content().startswith("По запросу «"):
        raise ValueError("Expected genuine query heading missing; inspect for challenge")
    anchors = tree.xpath(
        '//div[contains(concat(" ",normalize-space(@class)," ")," b-search__result ")]'
        '//a[contains(concat(" ",normalize-space(@class)," "),'
        '" b-product-item__description ")]'
    )
    if not anchors:
        raise ValueError("No result anchors; inspect actual empty/challenge markup")
    results = [
        {
            "name": " ".join(anchor.text_content().split()),
            "url": urljoin("https://store.softline.ru", anchor.get("href")),
        }
        for anchor in anchors[:10]
    ]
    if any(not row["name"] for row in results):
        raise ValueError("Blank result name")
    return results


def collect():
    with PRODUCTS.open("rb") as stream:
        assert hashlib.file_digest(stream, "sha256").hexdigest() == EXPECTED_PRODUCTS
    with SQLITE.open("rb") as stream:
        assert hashlib.file_digest(stream, "sha256").hexdigest() == EXPECTED_SQLITE
    with sqlite3.connect(SQLITE.resolve().as_uri() + "?mode=ro", uri=True) as connection:
        products = [
            {"product_key": key, "name": name}
            for key, name in connection.execute("SELECT product_key,name FROM products_fts")
        ]
    assert len(products) == 12538
    corpus = Path("data/eval/queries.csv")
    rows = [r for r in csv.DictReader(corpus.open()) if r["split"] == "test"]
    assert len({r["query"] for r in rows}) == len(rows) == 169
    limiter = SiteLimiter(ROOT)
    records, sources, unavailable = [], [], []
    for number, row in enumerate(rows, 1):
        query, query_id = row["query"], row["query_id"]
        folder = ROOT / "cohort"
        folder.mkdir(parents=True, exist_ok=True)
        original = folder / (query_id + ".html")
        metadata = original.with_suffix(".metadata.json")
        if not metadata.exists():
            if original.exists():
                raise FileExistsError("Preserve orphan original before resuming")
            started = utcnow()
            code, raw, headers = limiter.run(lambda q=query: fetch(source_url(q)))
            captured = utcnow()
            original.write_bytes(raw)
            meta = {
                "query_id": query_id,
                "query": query,
                "source_url": source_url(query),
                "request_queued_at": started,
                "fetched_at": captured,
                "saved_by": "agent:A-1355",
                "http_status": code,
                "headers": headers,
                "sha256": sha(raw),
                "raw_size": len(raw),
                "original_path": str(original),
            }
            metadata.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n")
        meta = json.loads(metadata.read_text())
        raw = original.read_bytes()
        assert sha(raw) == meta["sha256"] and len(raw) == meta["raw_size"]
        if meta["http_status"] == 302 and "exact_match_request=" in meta["headers"].get(
            "Location", ""
        ):
            unavailable.append({k: v for k, v in meta.items() if k != "headers"})
            print(
                f"{number}/{len(rows)} {query_id}: preserved exact-product redirect; excluded",
                flush=True,
            )
            continue
        if meta["http_status"] != 200:
            raise ValueError(f"STOP HTTP {meta['http_status']}: {original}")
        results = extract(raw)
        observed_heading = html.fromstring(raw).xpath(
            '//h1[contains(@class,"b-search__title")]/text()'
        )[0]
        ordered = folder / (query_id + ".ordered.json")
        encoded = (json.dumps(results, ensure_ascii=False, indent=2) + "\n").encode()
        if ordered.exists():
            assert ordered.read_bytes() == encoded
        else:
            ordered.write_bytes(encoded)
        cache = ROOT / "imported"
        target = cache / meta["fetched_at"][:10] / (sha(query.encode()) + ".json")
        if target.exists():
            record = json.loads(target.read_text())
        else:
            record = import_saved(
                ordered,
                query=query,
                source_url=meta["source_url"],
                fetched_at=meta["fetched_at"],
                saved_by="agent:A-1355 (authorized automated HTTP; ordered DOM extraction)",
                root=cache,
                products=products,
            )
        records.append(record)
        sources.append(
            {k: v for k, v in meta.items() if k != "headers"}
            | {"observed_heading": observed_heading}
        )
        print(f"{number}/{len(rows)} {query_id}: {len(results)} rows", flush=True)
        out = Path("docs/evidence")
        out.mkdir(parents=True, exist_ok=True)
        (out / "site_results.json").write_text(
            json.dumps(records, ensure_ascii=False, indent=2) + "\n"
        )
        manifest = {
            "collector": "agent:A-1355",
            "authorization": "person3210; T-1036 updated objective",
            "minimum_interval_seconds": 2.0,
            "corpus_sha256": sha(corpus.read_bytes()),
            "products_sha256": EXPECTED_PRODUCTS,
            "mapping_sqlite_sha256": EXPECTED_SQLITE,
            "products_count": len(products),
            "import_cache": str(cache),
            "original_responses": sources,
            "unavailable_redirects": unavailable,
            "available_distinct_test_queries": len(records),
            "mapped_rows": sum(x["product_key"] is not None for r in records for x in r["results"]),
            "unmapped_rows": sum(x["product_key"] is None for r in records for x in r["results"]),
            "note": "Importer raw SHA covers ordered JSON; original response SHA is separate. "
            "manual_import is the existing offline importer format, not a human-capture claim.",
        }
        (out / "site_results_manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect", action="store_true", required=True)
    parser.parse_args()
    collect()
