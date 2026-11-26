"""Manual one-shot observations of the merged interpreter, not a product test."""

import argparse
import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter

from search.build import load_products
from search.understand import understand

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
QUERIES = [
    "astra linux", "Microsoft Office для дома и бизнеса",
    "kaspersky small office security", "крипто про csp 5.0", "anydesk",
    "кибер бэкап", "сканер-вс", "мтс", "max patrol", "365",
    "антивирь", "винда", "офис", "мдаемон", "астра линукс", "фыекф дштгч",
    "каспер", "крипто про", "макс патрол", "кибербэкап", "анидеск",
    "офис 365", "р7 офис", "мой офис",
    "сервер", "серверы", "купить сервер", "ПО для сервера", "windows server",
    "серверная лицензия", "альт сервер", "ноутбук", "коммутатор",
    "офис на 10 человек на линуксе",
    "антивирус для 12 устройств на Альт Линукс",
    "офис на 7 человек под macOS на 18 месяцев новая лицензия",
    "КриптоПро CSP 4.0 продление на 3 года для 21 устройства",
    "Microsoft Office 2021 для дома и бизнеса", "max patrol vm на линуксе",
    "microsoft 365 business standard на 9 пользователей", "ПО для серверов",
    "сервера", "коммутаторы", "ноутбуки", "", "   ", "💡???", "рецепт торта",
    "Astra Linux Common Edition",
    "новая лицензия AnyDesk на 4 года для 22 пользователей",
    "КриптоПро CSP версии 5", "zzqx-72819?!", "AnyDsek",
    "CSP v5.0 для 17 устройств на 3 года продление",
    "фыекф дштгч common edition на 17 устройств",
    "коммутатор на 48 портов", "office 2024 на 13 пользователей под macOS",
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("index", type=Path)
    parser.add_argument("--output", default="understanding-observations.json")
    args = parser.parse_args()
    products = load_products(args.index)
    observations = []
    for query in QUERIES:
        started = perf_counter()
        result = understand(query, products).to_dict()
        observations.append({
            "query": query, "seconds": perf_counter() - started, "understanding": result,
        })
        print(query, result["intent"], result["constraints"], [
            (e.get("name"), e.get("product_key"), len(e.get("product_keys", [])))
            for e in result["entities"][:2]
        ], flush=True)
    (HERE / args.output).write_text(json.dumps({
        "checked_head": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "captured_at": datetime.now(UTC).isoformat(),
        "catalog": str(args.index), "products": len(products),
        "scope": "Interpreter observations only; no ranking, HTTP quality or latency benchmark",
        "queries": observations,
    }, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
