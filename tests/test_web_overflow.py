"""Real-asset layout QA: run with --browser using a Python with Playwright.

The temporary loopback server returns explicitly synthetic HTTP responses.
These checks make no claims about real search results or ranking quality.
"""

import json
import re
import sys
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlparse

WEB = Path(__file__).resolve().parents[1] / "web"
HEADINGS = [
    'SYNTHETIC section <img src=x onerror="window.auditExecuted=1">'
    "<script>window.auditExecuted=2</script>",
    "https://example.invalid/" + "longSyntheticPathSegment" * 18,
    "СинтетическоезаглавиеΩЖ" * 24,
    "Совместимо / может понадобиться",
]


def test_a1_section_headings_allow_unbroken_text_to_wrap():
    css = (WEB / "style.css").read_text()
    rules = re.findall(r"\.result-section h2\s*\{([^}]+)\}", css)
    assert any("overflow-wrap:anywhere" in rule.replace(" ", "") for rule in rules)
    script = (WEB / "app.js").read_text()
    assert "group.append(el('h2', section), cards)" in script
    assert "node.textContent = text" in script


def test_a2_wrapping_preserves_layout_and_focus_rules():
    css = (WEB / "style.css").read_text()
    rules = re.findall(r"\.result-section h2\s*\{([^}]+)\}", css)
    assert all("hidden" not in rule and "clip" not in rule for rule in rules)
    assert "outline:3px solid #2967ac" in css
    assert "grid-template-columns:repeat(2,minmax(0,1fr))" in css
    assert "grid-template-columns:1fr" in css


def synthetic_response():
    def card(index, heading):
        return {
            "product_key": f"synthetic:overflow-{index}",
            "name": f"SYNTHETIC товар {index}",
            "section": heading,
            "explanation": "Синтетическая проверка вёрстки",
            "variants": [
                {
                    "sku": f"synthetic-{index}",
                    "name": "Тестовая лицензия",
                    "price": None,
                    "available": True,
                    "params": [],
                    "url": "https://example.invalid/product",
                }
            ],
            "selected_sku": f"synthetic-{index}",
        }

    return {
        "query": "layout",
        "understanding": {},
        "results": [card(i, heading) for i, heading in enumerate(HEADINGS)]
        + [card(4, HEADINGS[-1])],
        "recommendations": [card(5, HEADINGS[1])],
    }


@contextmanager
def synthetic_http():
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            path = urlparse(self.path).path
            assets = {
                "/": ("index.html", "text/html"),
                "/app.js": ("app.js", "text/javascript"),
                "/style.css": ("style.css", "text/css"),
            }
            if path in assets:
                name, content_type = assets[path]
                body = (WEB / name).read_bytes()
            elif path in ("/search", "/suggest"):
                content_type = "application/json"
                data = (
                    synthetic_response()
                    if path == "/search"
                    else {"queries": [], "categories": [], "products": []}
                )
                body = json.dumps(data, ensure_ascii=False).encode()
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", content_type + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


def browser_check(before_fix=False):
    from playwright.sync_api import expect, sync_playwright

    measurements = []
    with synthetic_http() as origin, sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            for width in (360, 1280):
                page = browser.new_page(viewport={"width": width, "height": 900})
                errors = []
                page.on("pageerror", lambda error, errors=errors: errors.append(str(error)))
                page.route(
                    "**/*",
                    lambda route: (
                        route.continue_()
                        if route.request.url.startswith(origin + "/")
                        else route.abort()
                    ),
                )
                page.goto(origin)
                page.locator("#query").fill("layout")
                page.locator("#query").press("Enter")
                expect(page.locator("#results .card")).to_have_count(5)
                expect(page.locator("#recommendations .card")).to_have_count(1)
                for index, heading in enumerate(HEADINGS):
                    expect(page.locator("#results h2").nth(index)).to_have_text(heading)
                assert page.evaluate("window.auditExecuted") is None
                assert (
                    page.locator(".result-section h2 img, .result-section h2 script").count() == 0
                )
                sizes = page.evaluate("""() => ({viewport: innerWidth,
                    document: document.documentElement.scrollWidth,
                    headings: [...document.querySelectorAll('.result-section h2')].map(h => ({
                      width: h.clientWidth, scroll: h.scrollWidth,
                      lines: h.offsetHeight / parseFloat(getComputedStyle(h).lineHeight)
                    }))})""")
                measurements.append(sizes)
                if before_fix:
                    assert sizes["document"] > width
                    page.close()
                    continue
                assert sizes["document"] <= width, sizes
                assert all(h["scroll"] <= h["width"] for h in sizes["headings"]), sizes
                assert all(h["lines"] > 1 for h in sizes["headings"][:3]), sizes
                assert page.evaluate("""() => [...document.querySelectorAll(
                    '.card, .card select, .product-link a, #query, .search-row button'
                    )].every(el => {
                      const r = el.getBoundingClientRect();
                      return r.left >= 0 && r.right <= innerWidth && r.width > 0
                        && el.scrollWidth <= el.clientWidth + 1;
                    })""")
                cards = page.locator("#results .result-section").last.locator(".card")
                first, second = cards.nth(0).bounding_box(), cards.nth(1).bounding_box()
                assert (
                    (second["y"] > first["y"])
                    if width == 360
                    else (second["y"] == first["y"] and second["x"] > first["x"])
                )
                page.locator("#query").focus()
                for _ in range(12):
                    page.keyboard.press("Tab")
                    if page.locator(".card select:focus").count():
                        break
                assert page.locator(".card select:focus").count() == 1
                for _ in range(2):  # SKU selector, then product link
                    page.locator(":focus").evaluate("el => el.scrollIntoView({block: 'center'})")
                    focus = page.evaluate("""() => {
                      const el = document.activeElement, s = getComputedStyle(el);
                      const r = el.getBoundingClientRect(), pad =
                        parseFloat(s.outlineWidth) + parseFloat(s.outlineOffset);
                      return {visible: el.matches(':focus-visible'), style: s.outlineStyle,
                        width: parseFloat(s.outlineWidth), left: r.left-pad,
                        right: r.right+pad, top: r.top-pad, bottom: r.bottom+pad};
                    }""")
                    assert focus["visible"] and focus["style"] == "solid" and focus["width"] >= 3
                    assert focus["left"] >= 0 and focus["right"] <= width
                    assert focus["top"] >= 0 and focus["bottom"] <= 900
                    page.keyboard.press("Tab")
                assert not errors, errors
                page.close()
        finally:
            browser.close()
    print(
        json.dumps(
            {"synthetic_layout_only": True, "before_fix": before_fix, "measurements": measurements},
            ensure_ascii=False,
        )
    )


if __name__ == "__main__" and "--browser" in sys.argv:
    browser_check(before_fix="--before-fix" in sys.argv)
