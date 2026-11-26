"""One-shot final-merge QA of real recommendation data and analytical CLIs."""

import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path

from search.badges import load_badges
from search.effect import effect_scenarios
from search.feed import parse_feed
from search.recommend import recommend

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def summarize(card):
    """Keep identity/evidence and SKU checks without duplicating raw catalogues."""
    return {
        **{key: value for key, value in card.items() if key != "variants"},
        "variant_count": len(card["variants"]),
        "selected_sku_in_variants": any(
            v["sku"] == card["selected_sku"] for v in card["variants"]
        ),
    }


def main():
    products = parse_feed(ROOT / "tests/fixtures/feed_sample.xml")
    queries = [
        ("astra linux", ["group:121231"]),
        ("microsoft office", ["group:391338"]),
        ("КриптоПро CSP 5.0", ["group:22268"]),
        ("купить ABBYY FineReader PDF 17", []),
        ("Windows 11 Pro", []), ("AnyDesk", ["group:306539"]),
        ("Кибер Бэкап", ["group:173614"]), ("СКАНЕР-ВС", ["group:46421"]),
        ("plugin for FineReader", []), ("ббб-60473?!", []), ("", []),
    ]
    report = {
        "checked_head": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "captured_at": datetime.now(UTC).isoformat(),
        "recommendation_population": "genuine committed fixture, not synthetic products",
        "recommendations": [
            {"query": q, "matched_keys": keys,
             "cards": [summarize(card) for card in recommend(q, products, keys)]}
            for q, keys in queries
        ],
        "actual_feed_discounts": [],
        "synthetic_model_boundary_observations": [],
        "commands": [],
    }
    for product in products:
        for variant in product.variants:
            if variant.oldprice and variant.price and variant.oldprice > variant.price:
                report["actual_feed_discounts"].append({
                    "product_key": product.product_key, "sku": variant.sku,
                    "price": variant.price, "oldprice": variant.oldprice,
                    "badges": load_badges(product, variant),
                })
    for prices in ([], [None, 0], [-1]):
        try:
            value = effect_scenarios(prices)
        except ValueError as exc:
            value = {"rejected": str(exc)}
        report["synthetic_model_boundary_observations"].append({
            "prices": prices, "result": value,
        })
    for module, extra in (
        ("search.effect", []),
        ("search.catalog_audit", ["--source-population", "stratified_fixture"]),
    ):
        command = ["uv", "run", "--offline", "--no-sync", "python", "-m", module, *extra]
        result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=90)
        report["commands"].append({
            "command": command, "exit": result.returncode,
            "stdout": json.loads(result.stdout) if result.returncode == 0 else result.stdout,
            "stderr": result.stderr,
        })
        print(module, "exit", result.returncode, flush=True)
    (HERE / "components.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    )
    print("recommendations", [(r["query"], len(r["cards"])) for r in report["recommendations"]])
    print("genuine discounted variants", len(report["actual_feed_discounts"]))


if __name__ == "__main__":
    main()
