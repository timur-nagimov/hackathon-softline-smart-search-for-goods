"""Native Tab QA with real assets and explicitly synthetic loopback responses.

Run with --browser using an existing Playwright installation. No real pipeline
claims; no programmatic scrolling or control value manipulation during validation.
"""

import json
import re
import socket
import sys
from unittest.mock import patch
from urllib.parse import urlparse

from test_web_overflow import WEB, synthetic_http, synthetic_response


def test_a1_native_focus_scroll_spacing_covers_outline():
    css = (WEB / "style.css").read_text()
    assert "outline:3px solid #2967ac;outline-offset:3px" in css
    assert re.search(r"html\s*\{[^}]*scroll-padding:8px", css)


def test_a2_long_heading_and_responsive_layout_preserved():
    css = (WEB / "style.css").read_text()
    assert "overflow-wrap:anywhere" in css
    assert "grid-template-columns:repeat(2,minmax(0,1fr))" in css
    assert "grid-template-columns:1fr" in css
    data = focus_response()
    assert max(len(card["section"]) for card in data["recommendations"]) > 1000
    assert all(len(card["variants"]) == 2 for card in data["results"])


def test_a2_synthetic_server_closes_on_failure():
    try:
        with synthetic_http() as origin:
            port = urlparse(origin).port
            raise RuntimeError("SYNTHETIC validation failure")
    except RuntimeError:
        pass
    with socket.socket() as client:
        client.settimeout(1)
        assert client.connect_ex(("127.0.0.1", port)) != 0


def focus_response():
    data = synthetic_response()
    for card in data["results"] + data["recommendations"]:
        first = card["variants"][0]
        card["variants"].append({
            **first, "sku": first["sku"] + "-second", "name": "SYNTHETIC второй вариант",
            "price": 2345, "url": "https://example.invalid/second",
        })
    data["recommendations"][0]["section"] = "SYNTHETICΩдлинноезаглавие" * 180
    return data


def assert_focus_visible(page):
    geometry = page.evaluate("""() => {
      const el = document.activeElement, s = getComputedStyle(el);
      const r = el.getBoundingClientRect();
      const pad = parseFloat(s.outlineWidth) + parseFloat(s.outlineOffset);
      return {tag: el.tagName, visible: el.matches(':focus-visible'), style: s.outlineStyle,
        width: parseFloat(s.outlineWidth), left: r.left-pad, right: r.right+pad,
        top: r.top-pad, bottom: r.bottom+pad, viewport: [innerWidth, innerHeight]};
    }""")
    assert geometry["visible"] and geometry["style"] == "solid", geometry
    assert geometry["width"] == 3, geometry
    assert geometry["left"] >= 0 and geometry["right"] <= geometry["viewport"][0], geometry
    assert geometry["top"] >= 0 and geometry["bottom"] <= geometry["viewport"][1], geometry
    return geometry


def browser_check():
    from playwright.sync_api import expect, sync_playwright

    measurements = []
    with patch("test_web_overflow.synthetic_response", focus_response):
        with synthetic_http() as origin, sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            version = browser.version
            try:
                for width, height in ((360, 900), (1280, 900), (360, 640), (1280, 640)):
                    page = browser.new_page(viewport={"width": width, "height": height})
                    errors = []
                    page.on("pageerror", lambda error, errors=errors: errors.append(str(error)))
                    page.route("**/*", lambda route: route.continue_()
                               if route.request.url.startswith(origin + "/") else route.abort())
                    try:
                        page.goto(origin)
                        query = page.locator("#query")
                        query.press_sequentially("layout")
                        query.press("Enter")
                        expect(page.locator(".card")).to_have_count(6)
                        assert page.evaluate("document.documentElement.scrollWidth") == width
                        assert page.evaluate("""() => [...document.querySelectorAll(
                            '.result-section h2')].every(h => h.scrollWidth <= h.clientWidth)""")
                        assert page.locator("#recommendations h2").bounding_box()["height"] > height
                        assert page.evaluate("window.auditExecuted") is None
                        assert page.locator(
                            ".result-section h2 img, .result-section h2 script").count() == 0
                        cards = page.locator("#results .result-section").last.locator(".card")
                        first, second = cards.nth(0).bounding_box(), cards.nth(1).bounding_box()
                        assert (second["y"] > first["y"]) if width == 360 else (
                            second["y"] == first["y"] and second["x"] > first["x"])
                        query.focus()
                        controls = page.locator(".card select, .card .product-link a")
                        expected = controls.count()
                        observed = []
                        for _ in range(expected + 8):
                            page.keyboard.press("Tab")
                            if page.locator(".card :focus").count():
                                expect(controls.nth(len(observed))).to_be_focused()
                                observed.append(assert_focus_visible(page))
                                if len(observed) == expected:
                                    break
                        assert len(observed) == expected
                        reverse = []
                        for index in range(expected - 2, -1, -1):
                            page.keyboard.press("Shift+Tab")
                            expect(controls.nth(index)).to_be_focused()
                            reverse.append(assert_focus_visible(page))
                        # Native select type-ahead chooses the uniquely S-prefixed option.
                        page.keyboard.press("s")
                        expect(controls.first).to_have_value("1")
                        card = page.locator(".card").first
                        expect(card.locator(".price")).to_contain_text("2 345")
                        expect(card.locator(".product-link a")).to_have_attribute(
                            "href", "https://example.invalid/second")
                        assert_focus_visible(page)
                        assert page.evaluate("document.documentElement.scrollWidth") == width
                        assert not errors, errors
                        measurements.append({"viewport": [width, height], "controls": observed,
                                             "reverse": reverse})
                    finally:
                        page.close()
            finally:
                browser.close()
                assert not browser.is_connected()
    print(json.dumps({"synthetic_layout_only": True, "chromium": version,
                      "measurements": measurements,
                      "cleanup": "browser disconnected; loopback server shut down and joined"}))


if __name__ == "__main__" and "--browser" in sys.argv:
    browser_check()
