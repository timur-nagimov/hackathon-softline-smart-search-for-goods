"""One-shot genuine full-catalogue identity observations, not a product test."""

import hashlib
import json
import subprocess
from pathlib import Path

from search.build import load_products
from search.understand import understand

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent


def main():
    catalog = ROOT / "data/index/products.json"
    digest = hashlib.file_digest(catalog.open("rb"), "sha256").hexdigest()
    expected = "f59dc02ce25f843b2b735a3ab2ff0526926881ad0d3c98549cce9da64d21f4ab"
    if digest != expected:
        raise ValueError("Catalogue SHA mismatch")
    products = load_products(catalog)
    cases = [
        "Microsoft 365 Business Standard",
        "microsoft 365 business standard на 9 пользователей",
        "Microsoft 365 бизнес стандарт",
        "Microsoft 365 Personal",
        "Microsoft 365 Personal (Персональный)",
        "Microsoft 365 Family (для семьи)",
        "Облачная платформа Microsoft 365 Business Basic",
        "Microsoft 365 Business Premium",
        "Microsoft Office 2021 для дома и бизнеса",
        "Microsoft Office 2024 для дома и бизнеса",
        "Microsoft Office 2024 для дома и учебы",
        "Microsoft Office для дома и учебы",
        "Microsoft Office Professional Plus 2021",
        "MDeamon Messaging Server",
        "OPC Server Simualtor",
        "купить Технософт ПВ-Безопасность для Windows 3.X на 2 года",
        "ht,ec-cjd", "РЕБУС-СОВ", "ht,ec",
        "Ребус",
    ]
    report = {
        "checked_head": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "population": "genuine full catalogue, not synthetic",
        "products_sha256_before_use": digest,
        "products": len(products),
        "cases": [
            {"query": query, "understanding": understand(query, products).to_dict()}
            for query in cases
        ],
    }
    (HERE / "final-plan-identity.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    )
    for case in report["cases"]:
        print(case["query"], [
            (e.get("name"), e.get("product_key")) for e in case["understanding"]["entities"]
        ])


if __name__ == "__main__":
    main()
