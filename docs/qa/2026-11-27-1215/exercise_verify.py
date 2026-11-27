"""T-1587: the merged verifier (T-1453) over rules-parsed records and real tool candidates.

Run from the checkout root after merging main:
    uv run --offline --no-sync python docs/qa/2026-11-27-1215/exercise_verify.py
No provider: the optional LLM judge is skipped and only deterministic checks run.
"""

import json
import time
from pathlib import Path

from search.agent.parse import parse_task
from search.agent.tools import CatalogTools
from search.agent.verify import verify
from search.build import load_products

HERE = Path(__file__).resolve().parent
QUERIES = ["антивирус кроме Kaspersky", "антивирус, не касперский", "сервер", "windows 10 pro",
           "антивирус для astra linux", "kaspersky small office security 10 пк на 2 года",
           "AnyDesk", "сервер depo", "рецепт торта", "нужно защитить 10 ПК на Astra"]


def main():
    products = load_products(Path("data/index/products.json"))
    tools = CatalogTools(products, index_dir=Path("data/index"))
    rows = []
    for query in QUERIES:
        record, meta = parse_task(query, products)
        filters = {"vendors_exclude": record.vendors_exclude} if record.vendors_exclude else {}
        started = time.perf_counter()
        candidates = []
        for text in record.search_queries or [query]:
            candidates += tools.search_catalog(text, filters, limit=12)
        for item in candidates:
            item.update(tools.select_sku(item["product_key"], {
                k: v for k, v in record.constraints.to_dict().items() if v is not None}))
        cards, rejected = verify(record, candidates)
        rows.append({
            "query": query, "intent": record.intent, "fast_path": meta["fast_path"],
            "vendors_exclude": record.vendors_exclude, "seconds":
            round(time.perf_counter() - started, 3),
            "cards": [[card.role, card.title, card.selected_sku, card.checks] for card in cards],
            "rejected": sorted({rejection.reason_code for rejection in rejected}),
            "rejected_count": len(rejected)})
        row = rows[-1]
        print(f"{query[:34]:34} {row['intent']:9} {row['seconds']:6}s cards="
              f"{[c[1][:28] + '/' + c[0] for c in row['cards']]} rej={row['rejected']}")
    (HERE / "agent-verify.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main()
