"""T-1522: the product inspector HTML after T-1445, at 390 px and 1280 px.

Run from the checkout root after
    uv run --offline --no-sync python -m search.inspect_product --index data/index
        --product-key group:22268 --format html --output docs/qa/2026-11-27-1025/inspector.html
then
    uv run --offline --no-sync --with playwright python docs/qa/2026-11-27-1025/capture_inspector.py
"""

import hashlib
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
SHELL = (Path.home() / "Library/Caches/ms-playwright/chromium_headless_shell-1248"
         / "chrome-headless-shell-mac-arm64/chrome-headless-shell")


def main():
    report = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            headless=True, executable_path=str(SHELL),
            args=["--no-sandbox", "--single-process", "--no-zygote"])
        page = browser.new_page()
        page.route("**/*", lambda route: route.continue_()
                   if route.request.url.startswith("file:") else route.abort())
        for width, height in ((390, 844), (1280, 900)):
            page.set_viewport_size({"width": width, "height": height})
            page.goto((HERE / "inspector.html").as_uri())
            filename = f"inspector-{width}.jpg"
            # The page is taller than JPEG's 65535 px limit; capture the first viewport.
            page.screenshot(path=str(HERE / filename), type="jpeg", quality=60)
            report.append({"file": filename, "viewport": width, "document_width": page.evaluate(
                "document.documentElement.scrollWidth"),
                "sha256": hashlib.sha256((HERE / filename).read_bytes()).hexdigest()})
        browser.close()
    (HERE / "inspector-observations.json").write_text(json.dumps(report, indent=1) + "\n")
    print(report)


if __name__ == "__main__":
    main()
