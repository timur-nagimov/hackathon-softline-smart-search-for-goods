"""After merging T-1462 (understand.py): replay every smart-mode query of the E17 walk through
the real scripts/demo.sh, diff the top four against E17, and screenshot each changed flow.

Run from the checkout root:
    uv run --offline --no-sync --with playwright==1.65.2 python
        docs/qa/2026-11-27-1326/regress_t1462.py
"""

import hashlib
import json
import os
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from urllib.request import urlopen

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SHELL = (
    ROOT
    / "data/browser/chromium_headless_shell-1255"
    / "chrome-headless-shell-mac-arm64/chrome-headless-shell"
)


def top4(cards, with_sku):
    if with_sku:
        return [f"{card['name']} [SKU {card['selected_sku']}]" for card in cards[:4]]
    return [card["name"] for card in cards[:4]]


def main():
    # Optional: output prefix, and "sku" to compare selected SKUs as well (used for T-1515).
    prefix = sys.argv[1] if len(sys.argv) > 1 else "regress"
    with_sku = sys.argv[2:3] == ["sku"]
    walk = json.loads((HERE / "final-observations.json").read_text())
    before = {}
    for flow in walk["flows"]:
        if flow["mode"] == "smart" and flow["query"].strip() and "…(" not in flow["query"]:
            before.setdefault(flow["query"], top4(flow["top4"], with_sku))
    with socket.socket() as reservation:
        reservation.bind(("127.0.0.1", 0))
        port = reservation.getsockname()[1]
    base = f"http://127.0.0.1:{port}"
    command = ["bash", "scripts/demo.sh", "--host", "127.0.0.1", "--port", str(port)]
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    report = {"checked_head": head, "compared_with": walk["checked_head"], "queries": 0,
              "changed": [], "screenshots": [], "page_errors": []}
    log = (HERE / f"{prefix}-server.log").open("w")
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
        for query, old in before.items():
            with urlopen(base + "/search?" + urlencode({"q": query}), timeout=180) as response:
                body = json.load(response)
            new = top4(body["results"], with_sku)
            report["queries"] += 1
            # The walk records no JSON for task-intent pages; compare only recorded top fours.
            if old and new != old:
                report["changed"].append({
                    "query": query, "before": old, "after": new,
                    "intent": body["understanding"].get("intent"),
                    "constraints": body["understanding"].get("constraints"),
                })
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                headless=True, executable_path=str(SHELL),
                args=["--no-sandbox", "--single-process", "--no-zygote"],
            )
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            page.set_default_timeout(180000)
            page.on("pageerror", lambda error: report["page_errors"].append(str(error)))
            page.route("**/*", lambda route: (
                route.continue_() if urlsplit(route.request.url).hostname == "127.0.0.1"
                else route.abort()
            ))
            page.goto(base, wait_until="networkidle")
            for number, change in enumerate(report["changed"], 1):
                page.locator("#query").fill(change["query"])
                page.keyboard.press("Escape")
                with page.expect_response(lambda response: urlsplit(response.url).path
                                          == "/search"):
                    page.locator("#search-form button").click()
                page.wait_for_function(
                    "!document.querySelector('#status').textContent.startsWith('Ищем')")
                filename = f"{prefix}-{number:02d}.jpg"
                page.screenshot(path=str(HERE / filename), full_page=True, type="jpeg",
                                quality=55)
                report["screenshots"].append({
                    "file": filename, "query": change["query"],
                    "understood": page.locator("#understanding").inner_text()[:300],
                    "horizontal_overflow": page.evaluate(
                        "document.documentElement.scrollWidth > window.innerWidth"),
                    "sha256": hashlib.sha256((HERE / filename).read_bytes()).hexdigest(),
                })
            browser.close()
    finally:
        os.killpg(server.pid, signal.SIGTERM)
        server.wait(timeout=30)
        log.close()
        report["server_reaped"] = server.poll() is not None
        with socket.socket() as probe:
            report["listener_connect_errno"] = probe.connect_ex(("127.0.0.1", port))
        (HERE / f"{prefix}-observations.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=1) + "\n")
    print(json.dumps({k: report[k] for k in ("checked_head", "queries", "server_reaped",
                                              "listener_connect_errno", "page_errors")}
                     | {"changed": [c["query"] for c in report["changed"]]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
