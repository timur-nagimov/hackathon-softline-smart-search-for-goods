"""T-1522: AC-8 prefixes through the real /suggest after T-1538 (full data/index).

Run from the checkout root:
    uv run --offline --no-sync python docs/qa/2026-11-27-1025/probe_suggest.py
"""

import json
import time
from pathlib import Path

from fastapi.testclient import TestClient

from search.api import create_app

HERE = Path(__file__).resolve().parent
PREFIXES = ["аст", "фыек", "каспер", "криптоп", "мдае", "серв", "а", "zzzzqq", "ms", "ноут"]


def main():
    rows = []
    with TestClient(create_app()) as client:
        for prefix in PREFIXES:
            started = time.perf_counter()
            response = client.get("/suggest", params={"q": prefix})
            body = response.json()
            rows.append({
                "prefix": prefix, "status": response.status_code,
                "ms": round((time.perf_counter() - started) * 1000, 1),
                "queries": [row.get("query") for row in body.get("queries", [])][:3],
                "categories": [[row.get("name"), row.get("count", row.get("member_count"))]
                               for row in body.get("categories", [])][:3],
                "products": [[row.get("name"), row.get("price_label")]
                             for row in body.get("products", [])][:3]})
            print(json.dumps(rows[-1], ensure_ascii=False)[:300])
    (HERE / "suggest-after-T1538.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main()
