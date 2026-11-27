"""T-1522 one-shot probes of the real FastAPI app over the built data/index (no listener).

Run from the checkout root:
    uv run --offline --no-sync python docs/qa/2026-11-27-1025/probe_api.py OUT.json QUERY...
"""

import json
import sys
import time
from pathlib import Path

from fastapi.testclient import TestClient

from search.api import create_app

HERE = Path(__file__).resolve().parent


def main():
    out, queries = sys.argv[1], sys.argv[2:]
    rows = []
    with TestClient(create_app()) as client:
        for query in queries:
            started = time.perf_counter()
            response = client.get("/search", params={"q": query})
            elapsed = time.perf_counter() - started
            body = response.json()
            understanding = body.get("understanding") or {}
            results = body.get("results") or []
            row = {
                "query": query, "status": response.status_code, "seconds": round(elapsed, 3),
                "intent": understanding.get("intent"),
                "constraints": understanding.get("constraints"),
                "mechanisms": understanding.get("mechanisms"),
                "top4": [{key: card.get(key) for key in (
                    "product_key", "name", "vendor", "selected_sku", "section", "relevant",
                    "explanation")} for card in results[:4]],
                "relevant": sum(1 for card in results if card.get("relevant")),
                "recommendations": [[card.get("name"), card.get("section"), card.get("reason")]
                                    for card in body.get("recommendations") or []][:6],
            }
            rows.append(row)
            top = "; ".join(f"{c['name'][:34]}[{(c.get('section') or '')[:10]}"
                            f"{'' if c.get('relevant') else ',irr'}]" for c in row["top4"])
            print(f"{query[:40]:40} {row['intent']} rel={row['relevant']} "
                  f"{row['seconds']}s | {top}")
    (HERE / out).write_text(json.dumps(rows, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main()
