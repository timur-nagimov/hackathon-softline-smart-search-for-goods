"""Screens of the final audit's new findings, through the real scripts/demo.sh.

Run from the checkout root:
    uv run --offline --no-sync --with playwright==1.65.2 python
        docs/qa/2026-11-27-1326/capture_defects.py
Starts the demo on a free loopback port, blocks external images, captures each state
and reaps the server in finally.
"""

import hashlib
import json
import os
import signal
import socket
import subprocess
import time
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import urlopen

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SHELL = (
    ROOT
    / "data/browser/chromium_headless_shell-1255"
    / "chrome-headless-shell-mac-arm64/chrome-headless-shell"
)
PREFIXES = ["бэкап", "endpoint", "линукс", "бэк"]
QUERIES = [
    "astra linux и мойофис",
    "Kaspersky Endpoint Security и Microsoft Office Word 2019",
    "антивирус и офис для 10 пользователей",
    "нужен антивирус для 10 компьютеров на Astra",
    "офис для ООО на 7 пользователей",
    "кроме",
]


def main():
    with socket.socket() as reservation:
        reservation.bind(("127.0.0.1", 0))
        port = reservation.getsockname()[1]
    base = f"http://127.0.0.1:{port}"
    command = ["bash", "scripts/demo.sh", "--host", "127.0.0.1", "--port", str(port)]
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    report = {"checked_head": head, "started_at": datetime.now(UTC).isoformat(),
              "command": command, "screenshots": [], "page_errors": []}
    log = (HERE / "defects-server.log").open("w")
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
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                headless=True, executable_path=str(SHELL),
                args=["--no-sandbox", "--single-process", "--no-zygote"],
            )
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            page.set_default_timeout(120000)
            page.on("pageerror", lambda error: report["page_errors"].append(str(error)))
            page.route("**/*", lambda route: (
                route.continue_() if urlsplit(route.request.url).hostname == "127.0.0.1"
                else route.abort()
            ))
            page.goto(base, wait_until="networkidle")

            def capture(label, **extra):
                filename = f"defects-{len(report['screenshots']) + 1:02d}-{label}.jpg"
                page.screenshot(path=str(HERE / filename), full_page=True, type="jpeg",
                                quality=55)
                report["screenshots"].append({
                    "file": filename,
                    "horizontal_overflow": page.evaluate(
                        "document.documentElement.scrollWidth > window.innerWidth"),
                    "sha256": hashlib.sha256((HERE / filename).read_bytes()).hexdigest(),
                } | extra)

            for number, prefix in enumerate(PREFIXES, 1):
                page.locator("#query").fill("")
                page.locator("#query").press("Escape")
                with page.expect_response(
                    lambda response: urlsplit(response.url).path == "/suggest"
                ) as pending:
                    page.locator("#query").type(prefix, delay=20)
                body = pending.value.json()
                page.wait_for_timeout(450)
                capture(
                    f"suggest-{number}", prefix=prefix,
                    visible=page.locator("#suggestions").is_visible(),
                    options=page.locator("#suggestions [role=option]").count(),
                    products=[row.get("name") for row in body.get("products") or []][:6],
                )
            page.locator("#query").press("Escape")
            for number, query in enumerate(QUERIES, 1):
                page.locator("#query").fill(query)
                page.keyboard.press("Escape")
                with page.expect_response(lambda response: urlsplit(response.url).path
                                          == "/search"):
                    page.locator("#search-form button").click()
                page.wait_for_function(
                    "!document.querySelector('#status').textContent.startsWith('Ищем')")
                capture(
                    f"search-{number}", query=query,
                    status=page.locator("#status").inner_text(),
                    understood=page.locator("#understanding").inner_text(),
                    cards=[text.split("\n")[0] for text in
                           page.locator("#results .card h3").all_inner_texts()[:4]],
                )
            browser.close()
    finally:
        os.killpg(server.pid, signal.SIGTERM)
        server.wait(timeout=30)
        log.close()
        report["server_reaped"] = server.poll() is not None
        with socket.socket() as probe:
            report["listener_connect_errno"] = probe.connect_ex(("127.0.0.1", port))
        report["finished_at"] = datetime.now(UTC).isoformat()
        (HERE / "defects-observations.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=1) + "\n")
    print(json.dumps({key: report[key] for key in ("checked_head", "server_reaped",
                                                    "listener_connect_errno", "page_errors")}
                     | {"screens": len(report["screenshots"])}, ensure_ascii=False))


if __name__ == "__main__":
    main()
