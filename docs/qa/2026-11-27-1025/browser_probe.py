"""Probe which cached headless Chromium the sandbox can launch (T-1522 demo check)."""

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

CACHE = Path.home() / "Library/Caches/ms-playwright"

with sync_playwright() as playwright:
    for shell in sorted(CACHE.glob("chromium_headless_shell-*/chrome-headless-shell-mac-arm64/"
                                   "chrome-headless-shell"), reverse=True):
        try:
            browser = playwright.chromium.launch(
                executable_path=str(shell),
                args=["--no-sandbox", "--single-process", "--no-zygote"])
            page = browser.new_page()
            page.set_content("<p>ok</p>")
            print("launched", shell, browser.version, page.inner_text("p"))
            browser.close()
            sys.exit(0)
        except Exception as error:  # noqa: BLE001 - probe reports every failure
            print("failed", shell, str(error).splitlines()[0])
sys.exit(1)
