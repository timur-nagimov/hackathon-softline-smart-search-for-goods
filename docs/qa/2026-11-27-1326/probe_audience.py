"""Record buyer eligibility from the real demo during its managed browser walk."""

import json
import re
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
base = re.search(r"http://127\.0\.0\.1:\d+", (HERE / "full-server.log").read_text())[0]
report = []
for query in (
    "офис для небольшой компании на 7 пользователей",
    "офис для бизнеса",
    "офис на 10 человек на линуксе",
    "Р7-Офис для юридических лиц",
):
    with urlopen(base + "/search?" + urlencode({"q": query}), timeout=120) as response:
        body = json.load(response)
    cards = []
    for card in body["results"][:4]:
        selected = next(v for v in card["variants"] if v["sku"] == card["selected_sku"])
        cards.append(
            {
                key: card[key]
                for key in (
                    "product_key",
                    "name",
                    "section",
                    "relevant",
                    "explanation",
                    "selected_sku",
                    "constraint_status",
                    "url",
                    "price",
                )
            }
            | {
                "selected_variant": {
                    key: selected[key]
                    for key in (
                        "sku",
                        "name",
                        "params",
                        "description",
                        "price",
                        "available",
                        "url",
                    )
                }
            }
        )
    report.append(
        {
            "query": query,
            "response": {
                "understanding": body["understanding"],
                "results": cards,
                "projection": "Top four cards and their selected SKU; sibling variants omitted.",
            },
        }
    )
    print(query, [row["name"] for row in body["results"][:4]], flush=True)
(HERE / "audience-probes.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
