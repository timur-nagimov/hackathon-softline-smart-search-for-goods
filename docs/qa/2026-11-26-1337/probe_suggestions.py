"""One-shot public suggestions over independently verified genuine full products."""

import hashlib
import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path

from search.build import load_products
from search.suggest import suggest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def main():
    catalog = ROOT / "data/index/products.json"
    digest = hashlib.file_digest(catalog.open("rb"), "sha256").hexdigest()
    if digest != "f59dc02ce25f843b2b735a3ab2ff0526926881ad0d3c98549cce9da64d21f4ab":
        raise ValueError("Full catalogue SHA mismatch; refusing observations")
    products = load_products(catalog)
    queries = [
        "аст", "фыек", "каспер", "криптоп", "мдае", "серв", "а",
        "асрта", "anydsek", "вин", "офис", "р7", "windows ser",
        "max patrol vm", "maxpatrol vm", "Astra Linux Common Edition",
        "", "   ", "☃??", "рецепт торта", "<script>alert(1)</script>",
        "коммутатор на 48 портов", "microsoft 365 business premium",
    ]
    report = {
        "checked_head": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "captured_at": datetime.now(UTC).isoformat(),
        "population": "genuine full catalogue, not synthetic",
        "products": len(products),
        "products_sha256_before_use": digest,
        "scope": "Public component responses, not HTTP behavior or timing measurements",
        "queries": [{"query": q, "response": suggest(q, products)} for q in queries],
    }
    (HERE / "suggestion-observations.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    )
    print([(r["query"], len(r["response"]["products"])) for r in report["queries"]])


if __name__ == "__main__":
    main()
