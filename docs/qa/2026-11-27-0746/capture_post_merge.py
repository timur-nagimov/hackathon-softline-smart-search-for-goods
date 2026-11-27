"""One-shot walkthrough of the screens changed by main after T-1443 (T-1465 link, T-1367 site
reason) and of the SPEC AC-18 known-defect queries, through the actual scripts/demo.sh.

Run from the checkout root, as one command line:
    uv run --offline --no-sync --with playwright python
        docs/qa/2026-11-27-0746/capture_post_merge.py
External images are blocked to keep the run offline; the loopback demo and its API are real.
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

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
# The runner's cached headless shell; the sandbox only permits single-process Chromium.
SHELL = (Path.home() / "Library/Caches/ms-playwright/chromium_headless_shell-1248"
         / "chrome-headless-shell-mac-arm64/chrome-headless-shell")
# SPEC AC-18 known defects, then inputs of our own around the same products.
QUERIES = [
    ("satra linux special edition", "ac18-satra"),
    ("макс патрол epp", "ac18-maxpatrol"),
    ("антивирус кроме Kaspersky", "ac18-av-except-kaspersky"),
    ("AnyDesk", "ac18-anydesk"),
    ("Microsoft Office 2019", "ac18-office-2019"),
    ("сервер", "ac18-server"),
    ("антивирус, не касперский", "own-av-not-kaspersky"),
    ("anydesk лицензия на 1 год", "own-anydesk-licence-year"),
    ("агентский подбор", "own-agent-words"),
]


def main():
    with socket.socket() as reservation:
        reservation.bind(("127.0.0.1", 0))
        port = reservation.getsockname()[1]
    base = f"http://127.0.0.1:{port}"
    command = ["bash", "scripts/demo.sh", "--host", "127.0.0.1", "--port", str(port)]
    report = {
        "checked_head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT,
                                                text=True).strip(),
        "started_at": datetime.now(UTC).isoformat(),
        "population": "committed genuine fixture, documented built index data/index",
        "command": command,
        "browser": f"{SHELL.name} 1248, --no-sandbox --single-process --no-zygote",
        "screenshots": [], "flows": [], "http_edges": [], "page_errors": [],
    }
    log = (HERE / "post-merge-server.log").open("w")
    server = subprocess.Popen(command, cwd=ROOT, stdout=log, stderr=log, start_new_session=True)
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                headless=True, executable_path=str(SHELL),
                args=["--no-sandbox", "--single-process", "--no-zygote"])
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            page.set_default_timeout(60000)
            page.on("pageerror", lambda error: report["page_errors"].append(str(error)))
            page.route("**/*", lambda route: route.continue_()
                       if urlsplit(route.request.url).hostname == "127.0.0.1" else route.abort())
            for _ in range(240):
                if server.poll() is not None:
                    raise RuntimeError("Demo exited before becoming ready")
                try:
                    if page.request.get(base + "/", timeout=1000).status == 200:
                        break
                except Exception:  # noqa: BLE001 - server still starting
                    time.sleep(0.25)
            else:
                raise RuntimeError("Actual demo did not become ready")

            def capture(label, **extra):
                filename = f"post-{len(report['screenshots']) + 1:02d}-{label}.png"
                page.screenshot(path=str(HERE / filename), full_page=True)
                report["screenshots"].append({
                    "file": filename, "url": page.url, "viewport": page.viewport_size,
                    "horizontal_overflow": page.evaluate(
                        "document.documentElement.scrollWidth > window.innerWidth"),
                    "sha256": hashlib.sha256((HERE / filename).read_bytes()).hexdigest(),
                } | extra)

            page.goto(base, wait_until="networkidle")
            link = page.get_by_role("link", name="Агентский подбор")
            capture("landing-desktop", agent_links=link.count(),
                    href=link.get_attribute("href"))
            page.set_viewport_size({"width": 390, "height": 844})
            capture("landing-mobile")
            page.set_viewport_size({"width": 1280, "height": 900})
            page.locator("body").focus()
            page.keyboard.press("Tab")
            page.keyboard.press("Tab")
            capture("keyboard-focus", focused=page.evaluate(
                "document.activeElement.textContent.trim()"))
            page.evaluate("document.activeElement.blur()")
            with page.expect_navigation() as navigation:
                link.click()
            capture("agent-link-target", status=navigation.value.status,
                    body=page.locator("body").inner_text()[:200])
            page.go_back(wait_until="networkidle")

            def search(query, label, mode="smart"):
                page.locator(f'input[name="mode"][value="{mode}"]').check()
                page.locator("#query").fill(query)
                with page.expect_response(
                        lambda response: urlsplit(response.url).path == "/search") as pending:
                    page.locator("#search-form button").click()
                response = pending.value
                data = response.json()
                page.wait_for_function(
                    "!document.querySelector('#status').textContent.startsWith('Ищем')")
                flow = {
                    "query": query, "mode": mode, "http_status": response.status,
                    "status_text": page.locator("#status").inner_text(),
                    "intent": (data.get("understanding") or {}).get("intent"),
                    "excluded": (data.get("understanding") or {}).get("excluded_entities"),
                    "unavailable_identity": (data.get("understanding") or {}).get(
                        "unavailable_identity"),
                    "baseline": data.get("baseline"),
                    "top4": [{key: card.get(key) for key in (
                        "product_key", "name", "vendor", "selected_sku", "section", "relevant",
                        "explanation")} for card in (data.get("results") or [])[:4]],
                    "distinct_keys": len({c["product_key"] for c in data.get("results") or []}),
                    "visible_cards": page.locator("#results .card:visible").count(),
                }
                report["flows"].append(flow)
                capture(label, query=query, mode=mode)

            search("сервер", "site-mode-server", mode="site")
            for query, label in QUERIES:
                search(query, label)
            for path in ("/agent", "/agent?q=%D1%81%D0%B5%D1%80%D0%B2%D0%B5%D1%80", "/"):
                response = page.request.get(base + path)
                report["http_edges"].append({"path": path, "status": response.status})
            browser.close()
    finally:
        os.killpg(server.pid, signal.SIGTERM)
        server.wait(timeout=30)
        log.close()
        report["server_exit"] = server.returncode
        report["finished_at"] = datetime.now(UTC).isoformat()
        report["server_reaped"] = server.poll() is not None
        with socket.socket() as probe:
            report["listener_connect_errno"] = probe.connect_ex(("127.0.0.1", port))
        (HERE / "post-merge-observations.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({key: report[key] for key in (
        "checked_head", "server_reaped", "listener_connect_errno", "page_errors")} | {
        "screens": len(report["screenshots"]), "edges": report["http_edges"]},
        ensure_ascii=False))


if __name__ == "__main__":
    main()
