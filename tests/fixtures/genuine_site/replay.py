"""Replay all final original-byte captures through the real product entry points.

Offline one-shot check. Requires the retained ignored cache and reviewed
T-1347/T-1349 integration; uses only a small SQLite name/key projection.
"""

import hashlib
import json
import sqlite3
from pathlib import Path
from types import SimpleNamespace

from fastapi.testclient import TestClient

from search.api import create_app
from search.baseline import WebsiteBaseline


def main():
    output = Path("docs/evidence")
    records = json.loads((output / "site_results.json").read_text())
    manifest_path = output / "site_results_manifest.json"
    manifest = json.loads(manifest_path.read_text())
    sqlite = Path("data/site-mapping/search.sqlite3")
    with sqlite.open("rb") as stream:
        observed = hashlib.file_digest(stream, "sha256").hexdigest()
        assert observed == manifest["mapping_sqlite_sha256"]
    with sqlite3.connect(sqlite.resolve().as_uri() + "?mode=ro", uri=True) as connection:
        products = [SimpleNamespace(product_key=key, name=name) for key, name in connection.execute(
            "SELECT product_key,name FROM products_fts"
        )]
    cache = Path(manifest["import_cache"])
    baseline = WebsiteBaseline([cache], products)
    with TestClient(create_app(products=[], baseline_dir=cache)) as client:
        for record in records:
            response = client.get("/search", params={"q": record["query"], "mode": "site"})
            assert response.status_code == 200
            payload = response.json()
            assert payload["baseline"]["status"] == "available"
            assert payload["baseline"]["source"] == record["source_url"]
            assert payload["baseline"]["date"] == record["fetched_at"]
            assert [{k: r[k] for k in ("name", "url", "product_key")}
                    for r in payload["results"]] == record["results"]
            ranking, evidence = baseline.observation(record["query"])
            assert evidence["status"] == "ok"
            assert evidence["provenance"] == "automated_authorized"
            assert [{"name": r["name"], "url": r["url"]} for r in ranking["results"]] == [
                {"name": r["name"], "url": r["url"]} for r in record["results"]
            ]
            for actual, expected in zip(ranking["results"], record["results"], strict=True):
                if expected["product_key"] is None:
                    assert actual["product_key"].startswith("unmapped-site:")
                else:
                    assert actual["product_key"] == expected["product_key"]
    manifest["runtime_replay"] = {
        "api_available_queries": len(records),
        "website_baseline_ok_queries": len(records),
        "source": "retained original HTTP HTML bytes through final automated_authorized cache",
        "network_requests": 0,
        "server_started": False,
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(manifest["runtime_replay"]))


if __name__ == "__main__":
    main()
