"""Capture the actual public server search once, then close the browser.

Run with a separate Playwright-equipped interpreter, after serial collection.
No saved HTML is replayed and no DOM is modified. All permitted requests share
the collector's two-second limiter; unrelated third-party resources are blocked.
"""

import hashlib
import json
import sys
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))
from scripts.capture_baseline import SiteLimiter, source_url, utcnow  # noqa: E402

ROOT = Path("data/baseline/authorized-A1355")


def reserve_and_continue(limiter, route, requests):
    def reserve():
        requests.append({"url": route.request.url, "dispatched_at": utcnow()})

    # Playwright may reenter routing while continue_ awaits its protocol reply.
    # Release the shared lock before calling back into Playwright.
    limiter.run(reserve)
    route.continue_()


def main():
    from playwright.sync_api import sync_playwright

    destination = Path("docs/assets/server-before.png")
    if destination.exists():
        raise FileExistsError("Preserve the original screenshot")
    destination.parent.mkdir(parents=True, exist_ok=True)
    limiter = SiteLimiter(ROOT)
    requests, responses, blocked = [], [], []
    denials = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            page = browser.new_page(viewport={"width": 1440, "height": 1600})

            def route_request(route):
                request = route.request
                parts = urlsplit(request.url)
                allowed = (
                    parts.scheme == "https"
                    and parts.hostname in {"store.softline.ru", "img.softline.com"}
                    and request.method == "GET"
                    and not denials
                )
                if not allowed:
                    blocked.append(request.url)
                    route.abort()
                    return

                reserve_and_continue(limiter, route, requests)
                if len(requests) % 10 == 0:
                    print(f"Browser dispatched {len(requests)} resources", flush=True)

            def observe(response):
                responses.append({"url": response.url, "status": response.status})
                if response.status in {401, 403, 429}:
                    denials.append(responses[-1])

            page.route("**/*", route_request)
            page.on("response", observe)
            started = utcnow()
            response = page.goto(source_url("сервер"), wait_until="load", timeout=600_000)
            if response.status != 200 or denials:
                raise ValueError(f"Stop on access denial: {denials}")
            heading = page.locator("h1.b-search__title")
            heading.wait_for()
            if "сервер" not in heading.inner_text():
                raise ValueError("Actual search heading missing; inspect challenge")
            anchors = page.locator(".b-search__result a.b-product-item__description")
            if anchors.count() == 0:
                raise ValueError("Actual product cards missing; inspect challenge")
            names = anchors.all_inner_texts()
            heading.scroll_into_view_if_needed()
            captured = utcnow()
            page.screenshot(path=str(destination), full_page=False)
            raw = destination.read_bytes()
            report = {
                "source_url": source_url("сервер"),
                "final_url": page.url,
                "query": "сервер",
                "collector": "agent:A-1355; Playwright Chromium live navigation",
                "navigation_started_at": started,
                "captured_at": captured,
                "http_status": response.status,
                "viewport": {"width": 1440, "height": 1600},
                "path": str(destination),
                "sha256": hashlib.sha256(raw).hexdigest(),
                "size": len(raw),
                "observed_heading": heading.inner_text(),
                "dom_result_names": names,
                "requests": requests,
                "responses": responses,
                "blocked_resources": blocked,
                "capture_note": "Actual live page; no DOM edits or saved-HTML replay. "
                "Only store.softline.ru and img.softline.com GETs permitted; "
                "all dispatched through the shared >=2-second limiter.",
            }
            (ROOT / "screenshot.metadata.json").write_text(
                json.dumps(report, ensure_ascii=False, indent=2) + "\n"
            )
            print(json.dumps({k: v for k, v in report.items()
                              if k not in {"requests", "responses", "blocked_resources"}},
                             ensure_ascii=False), flush=True)
        finally:
            browser.close()


if __name__ == "__main__":
    main()
