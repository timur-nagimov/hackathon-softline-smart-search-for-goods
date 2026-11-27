"""Contrast the merged offline adapter with the actual browser's default site mode."""

import json
from pathlib import Path

from search.baseline import default_site_response
from search.build import load_products

HERE = Path(__file__).resolve().parent
products = load_products("data/index")
observations = []
for query in ("astra linux", "антивирь", "max patrol", "сервер", "новый неизвестный запрос"):
    result = default_site_response(query, products)
    observations.append(
        {
            "query": query,
            "baseline": result.get("baseline"),
            "results": [
                {key: row.get(key) for key in ("product_key", "name", "url")}
                for row in result.get("results", [])
            ],
        }
    )
(HERE / "baseline-adapter.json").write_text(
    json.dumps(observations, ensure_ascii=False, indent=2) + "\n"
)
print(
    json.dumps(
        [{key: row[key] for key in ("query", "baseline")} for row in observations],
        ensure_ascii=False,
    )
)
