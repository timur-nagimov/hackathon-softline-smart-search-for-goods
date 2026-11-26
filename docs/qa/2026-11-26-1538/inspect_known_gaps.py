"""Current public-entry controls for newly assigned gaps, not new defect tasks."""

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
        for query in ("AnyDesk на 1,5 года", "AnyDesk на 0.5 года",
                      "КриптоПро CSP 5.0 на 1,5 года", "AnyDesk на 18 месяцев"):
            response = client.get("/search", params={"q": query})
            assert response.status_code == 200
            data = response.json()
            report["queries"].append({"query": query, "understanding": data["understanding"],
                                       "first": {k: data["results"][0].get(k) for k in (
                                           "name", "selected_sku", "constraint_status")}})
        response = client.get("/search", params={"q": "365"})
        data = response.json()
        first = data["results"][0]
        product = next(p for p in products if p.product_key == first["product_key"])
        report["feed_badge"] = {"query": "365", "sku": first["selected_sku"],
                                  "catalog_date": product.raw_fields.get("catalog_date"),
                                  "badges": first["badges"]}
    (HERE / "known-owned-gaps.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print([(q["query"], q["understanding"]["constraints"]) for q in report["queries"]])
    print(report["feed_badge"])


if __name__ == "__main__":
    main()
