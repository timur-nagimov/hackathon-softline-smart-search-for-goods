"""Isolate recipe task/skip in a fresh browser against the running real demo."""

import faulthandler
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
base = next(
    line.split()[-1]
    for line in (HERE / "full-agent-server.log").read_text().splitlines()
    if line.startswith("Демо:")
).rstrip("/")
faulthandler.dump_traceback_later(30, repeat=True)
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
        page.set_default_timeout(30000)
        page.route(
            "**/*",
            lambda route: (
                route.continue_()
                if urlsplit(route.request.url).hostname == "127.0.0.1"
                else route.abort()
            ),
        )
        page.goto(base + "/agent", wait_until="networkidle")
        page.locator('input[name="mode"][value="task"]').check()
        page.locator("#task").fill("рецепт торта")
        page.locator("#submit").click()
        page.wait_for_function("!document.querySelector('#submit').disabled")
        print("task rendered: " + page.locator("#status").inner_text(), flush=True)
        page.locator("#skip").click()
        print("skip clicked", flush=True)
        page.wait_for_function("!document.querySelector('#submit').disabled")
        print("skip rendered: " + page.locator("#status").inner_text(), flush=True)
        page.screenshot(
            path=str(HERE / "recipe-skip-diagnostic.jpg"), full_page=True, type="jpeg", quality=55
        )
        print("captured", flush=True)
    finally:
        browser.close()
        faulthandler.cancel_dump_traceback_later()
