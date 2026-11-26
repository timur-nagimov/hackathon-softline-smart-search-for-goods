"""One-shot --browser regressions using synthetic loopback HTTP fixtures.

The browser command uses an existing Python with Playwright/Chromium; it adds no
project dependency. The real static UI is served unchanged. No live API claims.
"""

import json
import sys
import threading
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parents[1]
ATTACK = '<img src=x onerror="window.executed=1"><script>window.executed=2</script>'
LABEL = "Вариант лицензии / комплектации"


def synthetic_card(index):
    return {
        "product_key": f"synthetic:{index}",
        "name": f"SYNTHETIC продукт {index}" + (" " + ATTACK if index == 0 else ""),
        "section": "Точное совпадение",
        "explanation": "SYNTHETIC test-only match",
        "selected_sku": f"synthetic:{index}:new",
        "badges": [{"label": "SYNTHETIC verified for selected SKU"}],
        "variants": [
            {
                "sku": f"synthetic:{index}:{kind}",
                "name": f"SYNTHETIC {kind}",
                "price": amount + index,
                "url": f"https://example.invalid/{index}/{kind}",
                "available": kind == "new",
            }
            for kind, amount in (("new", 1000), ("renew", 2000))
        ],
    }


@contextmanager
def synthetic_origin():
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_args):
            pass

        def do_GET(self):
            parsed = urlparse(self.path)
            if parsed.path in ("/", "/app.js", "/style.css"):
                name = "index.html" if parsed.path == "/" else parsed.path[1:]
                body = (ROOT / "web" / name).read_bytes()
                mime = {
                    "index.html": "text/html", "app.js": "text/javascript",
                    "style.css": "text/css",
                }[name]
                self.reply(200, body, mime)
                return
            query = parse_qs(parsed.query).get("q", [""])[0]
            if parsed.path == "/search":
                if query == "SYNTHETIC failure":
                    self.reply(503, b"SYNTHETIC unavailable", "text/plain")
                    return
                data = {
                    "query": query, "results": [synthetic_card(i) for i in range(4)],
                    "recommendations": [],
                }
            elif parsed.path == "/suggest":
                data = {
                    "queries": [{"query": "SYNTHETIC selected query"}],
                    "categories": [], "products": [],
                }
            else:
                self.reply(404, b"", "text/plain")
                return
            self.reply(200, json.dumps(data).encode(), "application/json")

        def reply(self, status, body, mime):
            self.send_response(status)
            self.send_header("Content-Type", mime + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            try:
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError):
                pass  # Expected when the UI cancels a request.

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
        assert not thread.is_alive()


def browser_a1(page, expect):
    query, popup = page.locator("#query"), page.locator("#suggestions")
    for text in ("ж", "резервная копия Ω"):
        query.fill("")
        query.press_sequentially(text)
        expect(popup).to_be_visible()
        query.press("ArrowDown")
        expect(query).to_have_attribute(
            "aria-activedescendant", popup.locator('[role="option"]').first.get_attribute("id")
        )
        query.press("Escape")
        expect(popup).to_be_hidden()
        expect(query).to_have_value(text)
        expect(query).to_be_focused()
        expect(query).to_have_attribute("aria-expanded", "false")
        assert query.get_attribute("aria-activedescendant") is None
        query.press_sequentially(" ещё")
        expect(query).to_have_value(text + " ещё")
        expect(popup).to_be_visible()
        query.press("ArrowDown")
        query.press("Enter")
        expect(query).to_have_value("SYNTHETIC selected query")
        expect(query).to_be_focused()
        expect(page.locator("#results .card")).to_have_count(4)


def browser_a2(page, expect):
    query, status = page.locator("#query"), page.locator("#status")
    query.fill("SYNTHETIC failure")
    query.press("Enter")
    expect(status).to_have_class("error")
    expect(status).to_contain_text("503")
    query.press_sequentially(" исправление")
    expect(status).to_have_class("")
    expect(status).to_have_text('Нажмите «Найти» или выберите подсказку.')
    query.fill("")
    expect(status).to_have_class("")
    expect(status).to_have_text("Введите запрос для поиска.")
    # No submit after edit/clear; a later failure must still be an error.
    query.fill("SYNTHETIC failure")
    query.press("Enter")
    expect(status).to_have_class("error")
    expect(status).to_contain_text("503")
    query.fill("SYNTHETIC recovery")
    query.press("Enter")
    expect(page.locator("#results .card")).to_have_count(4)
    expect(status).to_have_class("")
    expect(status).to_contain_text("4 продуктов")


def browser_a3(page, expect):
    query = page.locator("#query")
    query.fill("SYNTHETIC licences")
    query.press("Enter")
    cards = page.locator("#results .card")
    expect(cards).to_have_count(4)
    names = []
    for index in range(4):
        name = f"{LABEL}: {synthetic_card(index)['name']}"
        selector = page.get_by_role("combobox", name=name, exact=True)
        expect(selector).to_have_count(1)
        expect(selector).to_have_value("0")
        names.append(name)
        assert cards.nth(index).locator("label").evaluate(
            "e => e.firstChild.textContent"
        ) == LABEL
    assert len(set(names)) == 4
    untouched = [cards.nth(i).inner_text() for i in range(1, 4)]
    selector = page.get_by_role("combobox", name=names[0], exact=True)
    selector.select_option("1")
    first = cards.first
    expect(first.locator(".price")).to_contain_text("2 000")
    expect(first.locator(".parameters")).to_contain_text("SKU: synthetic:0:renew")
    expect(first.locator(".product-link a")).to_have_attribute(
        "href", "https://example.invalid/0/renew"
    )
    expect(first.locator(".badge")).to_be_hidden()
    assert [cards.nth(i).inner_text() for i in range(1, 4)] == untouched
    for index in range(1, 4):
        expect(cards.nth(index).locator("select")).to_have_value("0")
        expect(cards.nth(index).locator(".badge")).to_be_visible()
    selector.select_option("0")
    expect(first.locator(".price")).to_contain_text("1 000")
    expect(first.locator(".parameters")).to_contain_text("SKU: synthetic:0:new")
    expect(first.locator(".badge")).to_be_visible()
    expect(first.locator("h3")).to_have_text(synthetic_card(0)["name"])
    assert first.locator("img, script").count() == 0
    assert page.evaluate("window.executed") is None


def browser_check():
    from playwright.sync_api import expect, sync_playwright

    failures = []
    with synthetic_origin() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        try:
            print(f"Chromium {browser.version}; real static assets; SYNTHETIC API only")
            for check in (browser_a1, browser_a2, browser_a3):
                page = browser.new_page()
                errors = []
                page.on("pageerror", lambda error, captured=errors: captured.append(str(error)))
                page.route(
                    "**/*", lambda route: route.continue_()
                    if route.request.url.startswith(origin + "/") else route.abort()
                )
                try:
                    page.goto(origin)
                    check(page, expect)
                    assert not errors, errors
                    print(f"{check.__name__}: PASS")
                except Exception as error:
                    failures.append(f"{check.__name__}: {error}")
                    print(failures[-1])
                finally:
                    page.close()
        finally:
            browser.close()
    assert not failures, "\n".join(failures)
    print("Browser and loopback server closed.")


if __name__ == "__main__" and "--browser" in sys.argv:
    browser_check()
