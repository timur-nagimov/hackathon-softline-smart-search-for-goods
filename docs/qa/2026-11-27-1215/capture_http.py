"""Probe the running full demo without loading another catalogue into memory.

Records synthetic audit events, never customer demand. Run during capture_walk.py full.
"""

import json
import re
import time
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

from search.events import append_event, build_event

HERE = Path(__file__).resolve().parent
base = re.search(r"Демо: (http://127\.0\.0\.1:\d+)/", (HERE / "full-server.log").read_text())[1]
queries = [
    "почта для 25 сотрудников", "электронная подпись для ИП",
    "Р7 офис для 30 пользователей на год", "КриптоПро CSP 5.0 для macOS",
    "Серверное ПО", "Антивирусы для дома", "Защита информации для смартфонов",
    "Windows server 2022 16 ядер", "РЕД ОС", "Astra Linux 1.8", "4k монитор", "RMS",
]
rows = []
events = HERE / "audit-events.jsonl"
events.unlink(missing_ok=True)
for query in queries:
    started = time.perf_counter()
    with urlopen(base + "/search?" + urlencode({"q": query}), timeout=60) as response:
        body = json.load(response)
        status = response.status
    elapsed = (time.perf_counter() - started) * 1000
    append_event(events, build_event(query, body, elapsed, context={"source": "mock"}))
    rows.append({
        "query": query, "status": status, "seconds": round(elapsed / 1000, 3),
        "intent": body["understanding"]["intent"],
        "constraints": body["understanding"].get("constraints"),
        "top4": [{key: card.get(key) for key in (
            "product_key", "name", "vendor", "selected_sku", "section", "relevant",
            "explanation")} for card in body["results"][:4]],
    })
    print(query, status, flush=True)
(HERE / "full-probes.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n")
print(f"Saved {len(rows)} full-catalogue probes and mock-labelled events")
