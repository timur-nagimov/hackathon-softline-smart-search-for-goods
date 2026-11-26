"""Dated follow-up of merged version/year selection through the actual demo.

Uses the host Playwright installation. Earlier captures remain historical.
"""

# Host Playwright runs Python 3.9.
# ruff: noqa: UP017
import hashlib
import json
import os
import signal
import socket
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
QUERIES = [
    "крипто про csp 5.0",
    "КриптоПро CSP версии 5",
    "КриптоПро CSP 4.0",
    "Продление КриптоПро CSP 5.0 на 19 устройств на 4 года",
    "Microsoft Office 2024 для дома и бизнеса",
    "Microsoft Office 2021 для дома и бизнеса",
    "Microsoft Office 2019",
    "Targetprocess On-Site workshop на 329 месяцев",
    "BotMek на 9856 месяцев",
    "EB Strada FormReturn на 1 пользователя",
    "PRO32 на 21 пользователя",
    "КриптоПро CSP 5.0 на Linux на 23 устройства на 3 года",
    "Microsoft 365 Business Standard на 7 пользователей",
    "Microsoft 365 Персональный на 2 года",
    "zzqx-62837?!",
    "сервер Dell",
    "сервер DEPO",
    "сервер INFERIT",
    "ноутбук Lenovo",
    "коммутатор D-Link",
]


def main():
    catalog = ROOT / "data/index/products.json"
    with catalog.open("rb") as stream:
        digest = hashlib.sha256()
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    assert digest.hexdigest() == "f59dc02ce25f843b2b735a3ab2ff0526926881ad0d3c98549cce9da64d21f4ab"
    with socket.socket() as reservation:
        reservation.bind(("127.0.0.1", 0))
        port = reservation.getsockname()[1]
    base = f"http://127.0.0.1:{port}"
    command = ["bash", "scripts/demo.sh", "--host", "127.0.0.1", "--port", str(port)]
    report = {
        "checked_head": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "utc": datetime.now(timezone.utc).isoformat(), "base": base, "command": command,
        "population": "genuine owned full index; manual follow-ups, no heldout evaluation",
        "products_sha256_before_use": digest.hexdigest(),
        "external_images": "blocked by QA only", "flows": [], "screenshots": [],
        "page_errors": [], "server_reaped": False,
    }
    with (HERE / "version-refresh-server.log").open("w") as log:
        server = subprocess.Popen(command, cwd=ROOT, stdout=log, stderr=log,
                                  start_new_session=True)
        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(headless=True)
                try:
                    page = browser.new_page(viewport={"width": 1280, "height": 900})
                    page.set_default_timeout(60000)
                    page.on("pageerror", lambda error: report["page_errors"].append(str(error)))
                    page.route("**/*", lambda route: route.continue_()
                               if urlsplit(route.request.url).hostname == "127.0.0.1"
                               else route.abort())
                    for _ in range(240):
                        if server.poll() is not None:
                            raise RuntimeError("Demo exited before startup")
                        try:
                            if page.request.get(base + "/", timeout=1000).status == 200:
                                break
                        except Exception:
                            time.sleep(0.25)
                    else:
                        raise RuntimeError("Demo did not become ready")
                    page.goto(base, wait_until="networkidle")
                    for number, query in enumerate(QUERIES, 1):
                        page.locator("#query").fill(query)
                        with page.expect_response(
                            lambda response: urlsplit(response.url).path == "/search"
                        ) as pending:
                            page.locator("#search-form button").click()
                        response = pending.value
                        payload = response.json()
                        assert response.status == 200
                        assert len({c['product_key'] for c in payload['results']}) >= 4
                        page.wait_for_function(
                            "!document.querySelector('#status').textContent.startsWith('Ищем')"
                        )
                        filename = f"refresh-{number:02d}.png"
                        page.screenshot(path=str(HERE / filename), full_page=True)
                        report["screenshots"].append({
                            "file": filename, "query": query,
                            "horizontal_overflow": page.evaluate(
                                "document.documentElement.scrollWidth > window.innerWidth"
                            ),
                        })
                        cards = []
                        for card in payload["results"]:
                            selected = next(v for v in card["variants"]
                                            if v["sku"] == card["selected_sku"])
                            cards.append({
                                **{k: v for k, v in card.items() if k != "variants"},
                                "selected_variant": selected,
                                "selected_price_and_url_match": selected["price"] == card["price"]
                                and selected["url"] == card["url"],
                            })
                            assert cards[-1]['selected_price_and_url_match']
                        report["flows"].append({
                            "query": query, "status": response.status,
                            "understanding": payload["understanding"], "cards": cards,
                            "relevant_count": payload["relevant_count"],
                            "rendered_understanding": page.locator("#understanding").inner_text(),
                            "recommendations": [{k: c.get(k) for k in (
                                "product_key", "name", "section", "relation", "source", "date")}
                                for c in payload.get("recommendations", [])],
                        })
                        print(query, cards[0]["selected_sku"],
                              cards[0]["constraint_status"], flush=True)
                finally:
                    browser.close()
        finally:
            if server.poll() is None:
                os.killpg(server.pid, signal.SIGTERM)
            try:
                report["server_exit"] = server.wait(timeout=10)
            except subprocess.TimeoutExpired:
                os.killpg(server.pid, signal.SIGKILL)
                report["server_exit"] = server.wait(timeout=10)
            report["server_reaped"] = server.poll() is not None
            with socket.socket() as connection:
                connection.settimeout(1)
                report["listener_connect_errno"] = connection.connect_ex(("127.0.0.1", port))
            (HERE / "version-refresh.json").write_text(
                json.dumps(report, ensure_ascii=False, indent=2) + "\n"
            )


if __name__ == "__main__":
    main()
