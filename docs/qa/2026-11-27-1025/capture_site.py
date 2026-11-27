"""T-1522: site/our-search toggle over the genuine T-1036 captures, through scripts/demo.sh.

The default demo reads data/baseline/<date>/; the committed captures restore (with
tests/fixtures/genuine_site/restore.py + finalize.py) into a nested folder, so this run
points SEARCH_BASELINE_DIR at it. Run from the checkout root:
    uv run --offline --no-sync --with playwright python docs/qa/2026-11-27-1025/capture_site.py
"""

import hashlib
import json
import os
import signal
import socket
import subprocess
import time
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SHELL = (Path.home() / "Library/Caches/ms-playwright/chromium_headless_shell-1248"
         / "chrome-headless-shell-mac-arm64/chrome-headless-shell")
CACHE = "data/baseline/authorized-A1355/authorized-imported"
QUERIES = ["astra linux", "антивирь", "max patrol", "сервер"]


def main():
    with socket.socket() as reservation:
        reservation.bind(("127.0.0.1", 0))
        port = reservation.getsockname()[1]
    base = f"http://127.0.0.1:{port}"
    command = ["bash", "scripts/demo.sh", "--host", "127.0.0.1", "--port", str(port)]
    report = {"command": command, "env": {"SEARCH_BASELINE_DIR": CACHE}, "screens": [],
              "flows": [], "page_errors": []}
    log = (HERE / "site-server.log").open("w")
    server = subprocess.Popen(command, cwd=ROOT, stdout=log, stderr=log, start_new_session=True,
                              env=os.environ | {"SEARCH_BASELINE_DIR": CACHE})
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                headless=True, executable_path=str(SHELL),
                args=["--no-sandbox", "--single-process", "--no-zygote"])
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            page.set_default_timeout(120000)
            page.on("pageerror", lambda error: report["page_errors"].append(str(error)))
            page.route("**/*", lambda route: route.continue_()
                       if urlsplit(route.request.url).hostname == "127.0.0.1" else route.abort())
            for _ in range(480):
                try:
                    if page.request.get(base + "/", timeout=1000).status == 200:
                        break
                except Exception:  # noqa: BLE001 - server still starting
                    time.sleep(0.25)
            page.goto(base, wait_until="networkidle")
            for number, query in enumerate(QUERIES, 1):
                for mode in ("site", "smart"):
                    radio = page.locator(f'input[name="mode"][value="{mode}"]')
                    page.locator("#query").fill(query)
                    page.keyboard.press("Escape")
                    with page.expect_response(
                            lambda response: urlsplit(response.url).path == "/search") as pending:
                        if radio.is_checked():
                            page.locator("#search-form button").click()
                        else:
                            radio.check()
                    body = pending.value.json()
                    page.wait_for_function(
                        "!document.querySelector('#status').textContent.startsWith('Ищем')")
                    filename = f"site-{number:02d}-{mode}.jpg"
                    page.screenshot(path=str(HERE / filename), full_page=True, type="jpeg",
                                    quality=55)
                    report["flows"].append({
                        "query": query, "mode": mode, "file": filename,
                        "baseline": body.get("baseline"),
                        "status_text": page.locator("#status").inner_text(),
                        "cards": page.locator("#results .card").count(),
                        "first": [row.get("name") for row in body.get("results") or []][:4],
                        "horizontal_overflow": page.evaluate(
                            "document.documentElement.scrollWidth > window.innerWidth"),
                        "sha256": hashlib.sha256((HERE / filename).read_bytes()).hexdigest()})
            browser.close()
    finally:
        os.killpg(server.pid, signal.SIGTERM)
        server.wait(timeout=30)
        log.close()
        report["server_reaped"] = server.poll() is not None
        with socket.socket() as probe:
            report["listener_connect_errno"] = probe.connect_ex(("127.0.0.1", port))
        (HERE / "site-observations.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=1) + "\n")
    for flow in report["flows"]:
        print(flow["query"], flow["mode"], flow["cards"], flow["status_text"][:90], flow["first"])
    print(report["page_errors"], report["server_reaped"], report["listener_connect_errno"])


if __name__ == "__main__":
    main()
