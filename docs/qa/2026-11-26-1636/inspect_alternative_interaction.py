"""Observe family alternatives after the merged unavailable-identity guard."""
import json
from pathlib import Path

from fastapi.testclient import TestClient

from search.api import create_app
from search.feed import parse_feed

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def main():
    products = parse_feed(ROOT / "tests/fixtures/feed_sample.xml")
    report = {"population": "genuine committed fixture", "queries": []}
    with TestClient(create_app(products=products)) as client:
        for query in ("microsoft office", "Microsoft Office 2024 для дома и бизнеса",
                      "Microsoft Office 2021 для дома и бизнеса"):
            response = client.get("/search", params={"q": query})
            payload = response.json()
            report["queries"].append({
                "query": query, "status": response.status_code,
                "understanding": payload.get("understanding"),
                "results": [{k: c.get(k) for k in (
                    "product_key", "name", "section", "relevant", "explanation")}
                    for c in payload.get("results", [])],
                "recommendations": [{k: c.get(k) for k in (
                    "product_key", "name", "section", "relation", "source", "date")}
                    for c in payload.get("recommendations", [])],
            })
    (HERE / "alternative-interaction.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    for row in report["queries"]:
        print(row["query"], row["status"], row["understanding"]["constraints"],
              [(c["name"], c["section"]) for c in row["recommendations"]])


if __name__ == "__main__":
    main()
