"""After merging main e1a6b24 (T-1458 agent page library, T-1468 replay CLI): check what the
real scripts/demo.sh serves for the agent link and routes, plus one ordinary search.

Run from the checkout root:
    uv run --offline --no-sync --with playwright==1.65.2 python
        docs/qa/2026-11-27-1326/capture_agent_merge.py
"""

import hashlib
import json
import os
import signal
import socket
import subprocess
import time
from pathlib import Path
from urllib.parse import quote, urlsplit
from urllib.request import urlopen

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SHELL = (
    ROOT
    / "data/browser/chromium_headless_shell-1255"
    / "chrome-headless-shell-mac-arm64/chrome-headless-shell"
)
PATHS = [
    "/agent",
    "/agent/",
    "/agent/assets/agent.js",
    "/agent/profiles",
    "/agent/stats",
    "/agent/search?q=" + quote("антивирус для 10 ПК на Astra"),
    "/agent/business",
]


def main():
    with socket.socket() as reservation:
        reservation.bind(("127.0.0.1", 0))
        port = reservation.getsockname()[1]
    base = f"http://127.0.0.1:{port}"
    command = ["bash", "scripts/demo.sh", "--host", "127.0.0.1", "--port", str(port)]
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    report = {"checked_head": head, "command": command, "screenshots": [], "routes": [],
              "page_errors": []}
    log = (HERE / "agent-merge-server.log").open("w")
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

            def capture(label, **extra):
                filename = f"agent-merge-{len(report['screenshots']) + 1:02d}-{label}.jpg"
                page.screenshot(path=str(HERE / filename), full_page=True, type="jpeg",
                                quality=55)
                report["screenshots"].append({
                    "file": filename, "url": page.url.replace(base, ""),
                    "horizontal_overflow": page.evaluate(
                        "document.documentElement.scrollWidth > window.innerWidth"),
                    "sha256": hashlib.sha256((HERE / filename).read_bytes()).hexdigest(),
                } | extra)

            page.goto(base, wait_until="networkidle")
            capture("landing")
            with page.expect_navigation() as navigation:
                page.get_by_role("link", name="Агентский подбор").click()
            capture("agent-link", status=navigation.value.status,
                    body=page.locator("body").inner_text()[:200])
            page.goto(base, wait_until="networkidle")
            page.locator("#query").fill("антивирус для 10 ПК на Astra")
            with page.expect_response(lambda response: urlsplit(response.url).path == "/search"):
                page.locator("#search-form button").click()
            page.wait_for_function(
                "!document.querySelector('#status').textContent.startsWith('Ищем')")
            capture("rules-task-search", status=page.locator("#status").inner_text())
            for path in PATHS:
                response = page.request.get(base + path)
                report["routes"].append({"path": path, "status": response.status,
                                         "body": response.text()[:160]})
            browser.close()
    finally:
        os.killpg(server.pid, signal.SIGTERM)
        server.wait(timeout=30)
        log.close()
        report["server_reaped"] = server.poll() is not None
        with socket.socket() as probe:
            report["listener_connect_errno"] = probe.connect_ex(("127.0.0.1", port))
        (HERE / "agent-merge-observations.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=1) + "\n")
    print(json.dumps({k: report[k] for k in ("checked_head", "server_reaped",
                                              "listener_connect_errno", "page_errors")}
                     | {"routes": [(r["path"][:30], r["status"]) for r in report["routes"]],
                        "screens": len(report["screenshots"])}, ensure_ascii=False))


if __name__ == "__main__":
    main()
