"""Bounded follow-up for an overflow observed in the standalone inspector."""

import json
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent


def main():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            page = browser.new_page(viewport={"width": 390, "height": 844})
            page.goto((HERE / "product-evidence.html").as_uri())
            report = page.evaluate("""() => ({
                viewport: innerWidth, document_width: document.documentElement.scrollWidth,
                viewport_meta: document.querySelector('meta[name=viewport]')?.content ?? null,
                overflowing: [...document.querySelectorAll('body *')].filter(
                    e => e.getBoundingClientRect().right > innerWidth + 1
                ).slice(0, 12).map(e => ({tag: e.tagName, text: e.textContent.slice(0, 160),
                    right: e.getBoundingClientRect().right}))
            })""")
            page.screenshot(path=str(HERE / "inspector-mobile-viewport.png"))
            page.set_viewport_size({"width": 1280, "height": 900})
            report["desktop"] = page.evaluate("""() => ({viewport: innerWidth,
                document_width: document.documentElement.scrollWidth})""")
            page.screenshot(path=str(HERE / "inspector-desktop-viewport.png"))
            (HERE / "inspector-mobile.json").write_text(
                json.dumps(report, ensure_ascii=False, indent=2) + "\n"
            )
        finally:
            browser.close()


if __name__ == "__main__":
    main()
