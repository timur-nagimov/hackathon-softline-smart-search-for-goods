"""Manual one-shot ranked flows on real full data; no heldout evaluation or test."""

import hashlib
import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path

from search.build import load_products
from search.rank import search

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def main():
    catalog = ROOT / "data/index/products.json"
    digest = hashlib.file_digest(catalog.open("rb"), "sha256").hexdigest()
    if digest != "f59dc02ce25f843b2b735a3ab2ff0526926881ad0d3c98549cce9da64d21f4ab":
        raise ValueError("Full catalogue SHA mismatch")
    products = load_products(catalog)
    from probe_understanding import QUERIES

    queries = QUERIES + [
        "kaspersky small office security на 10 пользователей на 2 года новая лицензия",
        "kaspersky small office security на 5 устройств на 1 год новая лицензия",
        "kaspersky small office security на 19 устройств на 4 года продление",
        "коммутатор D-Link на 24 порта", "антивирус на 7 устройств на 3 года", "ht,ec",
        "MDeamon Messaging Server", "Microsoft Office 2021 для дома и бизнеса",
        "фыекф дштгч common edition на 19 устройств", "cve-99999-модель?!",
    ]
    report = {
        "checked_head": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "captured_at": datetime.now(UTC).isoformat(),
        "products_sha256_before_use": digest,
        "population": "genuine full catalogue; public manual queries, no frozen test replay",
        "queries": [],
    }
    for query in queries:
        response = search(query, products, index_dir=ROOT / "data/index", limit=4)
        cards = response["results"]
        report["queries"].append({
            "query": query, "understanding": response["understanding"],
            "relevant_count": response["relevant_count"],
            "unique_results": len({c["product_key"] for c in cards}),
            "cards": [{
                **{k: v for k, v in card.items() if k != "variants"},
                "variant_count": len(card["variants"]),
                "first_six_variants": [
                    {k: v[k] for k in ("sku", "name", "price", "url")}
                    for v in card["variants"][:6]
                ],
                "selected_variant": next((
                    {k: v[k] for k in ("sku", "name", "price", "url", "params", "description")}
                    for v in card["variants"] if v["sku"] == card["selected_sku"]
                ), None),
                "selected_price_and_url_match": any(
                    v["sku"] == card["selected_sku"] and v["price"] == card["price"]
                    and v["url"] == card["url"] for v in card["variants"]
                ),
            } for card in cards],
            "recommendations": response["recommendations"],
        })
        print(query, response["relevant_count"], [c["name"] for c in cards], flush=True)
    (HERE / "ranked-observations.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    )


if __name__ == "__main__":
    main()
