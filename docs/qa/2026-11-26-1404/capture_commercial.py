"""Capture additional real commercial flows on the active owned demo process."""

import argparse
import json
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("base")
    args = parser.parse_args()
    observations = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.route("**/*", lambda route: route.continue_()
                   if urlsplit(route.request.url).hostname == "127.0.0.1" else route.abort())
        page.goto(args.base, wait_until="networkidle")
        for label, query in [
            ("office-alternatives", "microsoft office"),
            ("feed-promotion", "Интегрированная система безопасности «Интеллект»"),
        ]:
            page.locator("#query").fill(query)
            with page.expect_response(
                lambda response: urlsplit(response.url).path == "/search"
            ) as r:
                page.locator("#search-form button").click()
            response = r.value.json()
            page.wait_for_selector("#results .card")
            filename = f"live-commercial-{label}.png"
            page.screenshot(path=str(HERE / filename), full_page=True)
            observations.append({
                "query": query, "file": filename,
                "status": page.locator("#status").inner_text(),
                "badges": page.locator(".badge").all_text_contents(),
                "recommendations": page.locator("#recommendations").inner_text(),
                "result_evidence": [{key: c.get(key) for key in (
                    "product_key", "name", "selected_sku", "badges", "price",
                )} for c in response["results"]],
            })
        browser.close()
    (HERE / "commercial-browser-observations.json").write_text(
        json.dumps(observations, ensure_ascii=False, indent=2) + "\n"
    )
    print([(r["query"], r["badges"]) for r in observations])


if __name__ == "__main__":
    main()
