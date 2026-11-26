"""One-shot manual QA capture; requires Playwright outside project dependencies.

Run from any cwd with a Python that has playwright and Chromium installed.
Starts the real scripts/demo.sh entry point on an ephemeral loopback port and
always stops it. Writes only this evidence directory. This is not a product test.
"""

# Capture host has Playwright on Python 3.9; keep this evidence tool compatible.
# ruff: noqa: UP017
import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OFFICIAL = [
    "astra linux", "Microsoft Office для дома и бизнеса",
    "kaspersky small office security", "крипто про csp 5.0", "anydesk",
    "кибер бэкап", "сканер-вс", "мтс", "max patrol", "365",
]
PHENOMENA = [
    "антивирь", "винда", "офис", "мдаемон", "астра линукс", "фыекф дштгч",
    "каспер", "крипто про", "макс патрол", "кибербэкап", "анидеск",
    "офис 365", "р7 офис", "мой офис",
]
INTENTS = [
    "сервер", "серверы", "купить сервер", "ПО для сервера", "windows server",
    "серверная лицензия", "альт сервер", "ноутбук", "коммутатор",
    "офис на 10 человек на линуксе",
]
NOVEL = [
    "Продление КриптоПро CSP 5.0 на 19 устройств на 4 года",
    "Microsoft Office 2024 для 3 пользователей", "мicrosoft office",
    "коммутатор на 48 портов", "Astra Linux Common Edition на 17 устройств",
    "zzqx-72819?!", "рецепт торта", "", "   ",
    "<script>alert(1)</script>",
]
PREFIXES = ["аст", "фыек", "каспер", "криптоп", "мдае", "серв", "а", "", "☃??"]


def main():
    report = {
        "checked_head": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "started_at": datetime.now(timezone.utc).isoformat(),
        "command": "bash scripts/demo.sh --host 127.0.0.1 --port 0",
        "responses": [], "screenshots": [],
    }
    server = subprocess.Popen(
        ["bash", "scripts/demo.sh", "--host", "127.0.0.1", "--port", "0"],
        cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        start_new_session=True,
    )
    output = []
    try:
        for _ in range(2):
            output.append(server.stdout.readline().strip())
        base = next(line.split("http://", 1)[1] for line in output if "http://" in line)
        base = "http://" + base.rstrip("/")
        report["startup"] = output
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1280, "height": 900})

            def capture(name, path):
                response = page.goto(base + path, wait_until="networkidle")
                page.screenshot(path=str(HERE / name), full_page=True)
                report["screenshots"].append({
                    "file": name, "path": path, "status": response.status,
                    "title": page.title(), "text": page.locator("body").inner_text(),
                    "inputs": page.locator("input").count(),
                    "buttons": page.locator("button").count(),
                })

            capture("01-landing-desktop.png", "/")
            capture("02-root-query-ignored.png", "/?" + urlencode({"q": "сервер"}))
            capture("03-search-server-404.png", "/search?" + urlencode({"q": "сервер"}))
            capture("04-suggest-prefix-404.png", "/suggest?" + urlencode({"q": "аст"}))
            capture("05-search-empty-404.png", "/search?q=")
            capture("06-search-invalid-404.png", "/search?" + urlencode({"q": "ббб-60473?!"}))
            capture("07-unknown-route-404.png", "/not-a-real-route")
            page.set_viewport_size({"width": 390, "height": 844})
            capture("08-landing-mobile.png", "/")
            page.set_viewport_size({"width": 1280, "height": 900})
            capture("09-analytics-route-404.png", "/reports/analytics.html")
            capture("10-static-ui-route-404.png", "/web/index.html")
            capture("11-suggest-empty-404.png", "/suggest?q=")
            capture(
                "12-search-licence-404.png",
                "/search?" + urlencode({"q": "CSP 5.0 продление на 19 устройств на 4 года"}),
            )
            for endpoint, cases in [
                ("/search", OFFICIAL + PHENOMENA + INTENTS + NOVEL),
                ("/suggest", PREFIXES),
            ]:
                for query in cases:
                    response = page.request.get(base + endpoint, params={"q": query})
                    report["responses"].append({
                        "endpoint": endpoint, "query": query,
                        "status": response.status,
                        "content_type": response.headers.get("content-type"),
                        "body": response.text(),
                    })
            for path in [
                "/search", "/suggest", "/search?q=astra&q=linux",
                "/search?limit=-1&q=365", "/search?q=%FF", "/favicon.ico",
            ]:
                response = page.request.get(base + path)
                report["responses"].append({"path": path, "status": response.status})
            browser.close()
    finally:
        # Kill the script's process group, including uv's child, and reap it.
        import signal
        os.killpg(server.pid, signal.SIGTERM)
        _, stderr = server.communicate(timeout=10)
        report["server_log"] = stderr
        report["server_exit"] = server.returncode
        report["finished_at"] = datetime.now(timezone.utc).isoformat()
        (HERE / "demo-observations.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n"
        )
    print(json.dumps({
        "screenshots": len(report["screenshots"]),
        "requests": len(report["responses"]),
        "statuses": sorted({r["status"] for r in report["responses"]}),
        "server_reaped": server.poll() is not None,
    }))


if __name__ == "__main__":
    main()
