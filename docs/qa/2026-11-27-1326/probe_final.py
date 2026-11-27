"""Final HTTP projections from the real demo for flows the browser walk cannot parse.

Task-intent responses render in the page, but the walk's response capture records no JSON
for them. This starts scripts/demo.sh on a free loopback port, reads /search for each query,
keeps the top four cards with their selected SKU, and reaps the server.

Run from the checkout root:
    uv run --offline --no-sync python docs/qa/2026-11-27-1326/probe_final.py
"""

import json
import os
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
QUERIES = [
    "нужен антивирус для 10 компьютеров на Astra",
    "антивирус без Kaspersky для 10 компьютеров на Astra Linux на 1 год",
    "антивирус не Kaspersky на 10 пользователей",
    "антивирус кроме Kaspersky",
    "антивирус кроме касперского и dr.web",
    "антивирус, не касперский",
    "офис не microsoft",
    "офис кроме МойОфис",
    "Kaspersky Endpoint Security, кроме того нужен Microsoft Office Word 2019 на 2 года",
    "кроме",
    "офис для коммерческой организации на 7 пользователей",
    "офис для ООО на 7 пользователей",
    "офис на 10 человек на линуксе",
    "антивирус для macOS",
    "satra linux special edition",
    "Kaspersky Endpoint Security и Microsoft Office Word 2019",
    "astra linux и мойофис",
    "антивирус и офис для 10 пользователей",
]
PREFIXES = [
    "Бэк", "бэк", "бэка", "бэкап", "кибер бэк", "Кибер", "ms", "мс оф", "роут",
    "linux", "линукс", "endpoint", "офис", "антивирус", "резервн", "backup", "бекап",
]
# Optional first argument names the output (default final-probe → final-probes.json).
OUTPUT = sys.argv[1] if len(sys.argv) > 1 else "final-probe"
KEYS = ("product_key", "name", "section", "relevant", "explanation", "selected_sku",
        "constraint_status", "price")
VARIANT_KEYS = ("sku", "name", "params", "price", "available")


def main():
    with socket.socket() as reservation:
        reservation.bind(("127.0.0.1", 0))
        port = reservation.getsockname()[1]
    base = f"http://127.0.0.1:{port}"
    command = ["bash", "scripts/demo.sh", "--host", "127.0.0.1", "--port", str(port)]
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    report = {"checked_head": head, "command": command, "probes": []}
    log = (HERE / f"{OUTPUT}-server.log").open("w")
    server = subprocess.Popen(command, cwd=ROOT, stdout=log, stderr=log, start_new_session=True)
    try:
        for _ in range(480):
            if server.poll() is not None:
                raise RuntimeError("Demo exited before becoming ready")
            try:
                with urlopen(base + "/", timeout=2) as ready:
                    if ready.status == 200:
                        break
            except OSError:
                time.sleep(0.25)
        else:
            raise RuntimeError("Actual demo did not become ready")
        for query in QUERIES:
            with urlopen(base + "/search?" + urlencode({"q": query}), timeout=180) as response:
                status = response.status
                body = json.load(response)
            cards = []
            for card in body["results"][:4]:
                selected = next(
                    (v for v in card["variants"] if v["sku"] == card["selected_sku"]), {}
                )
                cards.append(
                    {key: card.get(key) for key in KEYS}
                    | {"selected_variant": {key: selected.get(key) for key in VARIANT_KEYS}}
                )
            report["probes"].append(
                {
                    "query": query,
                    "status": status,
                    "understanding": {
                        key: body["understanding"].get(key)
                        for key in ("normalized", "intent", "constraints", "mechanisms")
                    },
                    "result_count": len(body["results"]),
                    "top4": cards,
                    "recommendations": [
                        {key: card.get(key) for key in ("product_key", "name", "section")}
                        for card in (body.get("recommendations") or [])[:6]
                    ],
                    "projection": "Top four cards with selected SKU; siblings omitted.",
                }
            )
            print(query, "->", [card["name"] for card in body["results"][:4]], flush=True)
        report["suggestions"] = []
        for prefix in PREFIXES:
            with urlopen(base + "/suggest?" + urlencode({"q": prefix}), timeout=60) as response:
                status = response.status
                body = json.load(response)
            row = {
                "prefix": prefix,
                "status": status,
                "corrected": body.get("corrected") or body.get("layout") or None,
                "queries": [item.get("query") for item in body.get("queries") or []][:5],
                "categories": [item.get("name") for item in body.get("categories") or []][:5],
                "products": [item.get("name") for item in body.get("products") or []][:6],
            }
            report["suggestions"].append(row)
            print("suggest", prefix, "->", row["categories"], row["products"], flush=True)
    finally:
        os.killpg(server.pid, signal.SIGTERM)
        server.wait(timeout=30)
        log.close()
        report["server_reaped"] = server.poll() is not None
        with socket.socket() as probe:
            report["listener_connect_errno"] = probe.connect_ex(("127.0.0.1", port))
        (HERE / f"{OUTPUT}s.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=1) + "\n"
        )
    print(json.dumps({k: report[k] for k in ("checked_head", "server_reaped",
                                              "listener_connect_errno")}))


if __name__ == "__main__":
    main()
