"""Isolate the Office 2019 page after the long-lived QA browser stopped advancing."""

import faulthandler
import json
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
base = next(
    line.split()[-1]
    for line in (HERE / "full-server.log").read_text().splitlines()
    if line.startswith("Демо:")
).rstrip("/")
faulthandler.dump_traceback_later(45, repeat=True)
with sync_playwright() as playwright:
    browser = playwright.chromium.launch(
        executable_path=str(
            ROOT / "data/browser/chromium_headless_shell-1255/"
            "chrome-headless-shell-mac-arm64/chrome-headless-shell"
        ),
        headless=True,
    )
    try:
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.set_default_timeout(45000)
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.route(
            "**/*",
            lambda route: (
                route.continue_()
                if urlsplit(route.request.url).hostname == "127.0.0.1"
                else route.abort()
            ),
        )
        page.goto(base, wait_until="networkidle")
        print("loaded", flush=True)
        page.locator("#query").fill("Microsoft Office 2019")
        with page.expect_response(lambda response: urlsplit(response.url).path == "/search") as r:
            page.locator("#search-form button").click()
        print("response", r.value.status, flush=True)
        result = r.value.json()
        print("json", len(result["results"]), flush=True)
        page.wait_for_function("!document.querySelector('#status').textContent.startsWith('Ищем')")
        print("settled", page.locator("#status").inner_text(), errors, flush=True)
        page.screenshot(
            path=str(HERE / "office2019-diagnostic.jpg"), full_page=True, type="jpeg", quality=55
        )
        (HERE / "office2019-browser-diagnostic.json").write_text(
            json.dumps(
                {
                    "status": page.locator("#status").inner_text(),
                    "errors": errors,
                    "first": result["results"][0]["name"],
                },
                ensure_ascii=False,
                indent=2,
            )
            + "\n"
        )
        print("captured", flush=True)
    finally:
        browser.close()
        faulthandler.cancel_dump_traceback_later()
