"""T-1522: agent edge probes over data/index (clarify on nonsense, LLM path, tool latency).

Run from the checkout root:
    uv run --offline --no-sync python docs/qa/2026-11-27-1025/exercise_agent_edges.py
"""

import json
import time
from pathlib import Path

from search.agent.clarify import clarifying_questions
from search.agent.llm import FakeProvider
from search.agent.parse import parse_task
from search.agent.tools import CatalogTools
from search.build import load_products

HERE = Path(__file__).resolve().parent


def main():
    products = load_products(Path("data/index/products.json"))
    report = {"clarify_intents": [], "llm_path": {}, "tool_latency": []}
    for query in ("рецепт торта", "погода в москве", "нужно защитить ПК", "защитить компьютеры",
                  "подобрать софт для бухгалтерии", "drweb", "kasperski", "нужен офис"):
        record, meta = parse_task(query, products)
        report["clarify_intents"].append({
            "query": query, "intent": record.intent, "fast_path": meta["fast_path"],
            "questions": [q["text"] for q in clarifying_questions(record)]})

    query = "нужно защитить 10 ПК на Astra"
    record, _ = parse_task(query, products)
    llm = {key: value for key, value in record.to_dict().items()
           if key not in {"query", "source", "confidence"}}
    llm |= {"intent": "task", "kind": "software", "category": "Антивирусы",
            "search_queries": ["антивирус для astra linux", "защита рабочих станций astra"]}
    record, meta = parse_task(query, products, provider=FakeProvider(lambda **_: llm))
    report["llm_path"] = {"error": meta["error"], "notes": meta["notes"],
                          "source": record.source, "intent": record.intent,
                          "category": record.category, "search_queries": record.search_queries,
                          "constraints": record.constraints.to_dict()}

    tools = CatalogTools(products, index_dir=Path("data/index"))
    for query, filters in (("сервер", {"kind": "hardware"}),
                           ("антивирус", {"kind": "software"}),
                           ("антивирус", {"vendors_include": ["Доктор Веб"]}),
                           ("ноутбук", {"vendors_include": ["Dell Technologies"]}),
                           ("офис", {"vendors_exclude": ["Microsoft Corporation"]}),
                           ("антивирус для astra linux", {"kind": "software",
                                                          "vendors_exclude": ["Kaspersky"]})):
        started = time.perf_counter()
        rows = tools.search_catalog(query, filters, limit=4)
        report["tool_latency"].append({
            "query": query, "filters": filters, "seconds": round(time.perf_counter() - started, 3),
            "titles": [row["title"] for row in rows]})
    (HERE / "agent-edges.json").write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n")
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
