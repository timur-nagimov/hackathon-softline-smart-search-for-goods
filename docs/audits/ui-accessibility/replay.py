"""One-shot static UI audit. All API responses are SYNTHETIC, never live evidence.

Run with a Python containing Playwright and its installed Chromium. No project
dependencies are added. Only the real checkout's web assets are served.
"""

import json
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
ATTACK = '<img src=x onerror="window.auditExecuted=1"><script>window.auditExecuted=2</script>'
CALLS = []


def card(index):
    return {
        "product_key": f"synthetic:{index}",
        "name": f"SYNTHETIC {index} {ATTACK}",
        "section": "SYNTHETIC section " + ATTACK,
        "explanation": "SYNTHETIC reason " + ATTACK,
        "source": "javascript:window.auditExecuted=3",
        "date": ATTACK,
        "picture": "data:image/svg+xml,<svg onload='window.auditExecuted=4'/>",
        "selected_sku": "new",
        "badges": [{"label": ATTACK, "conditions": ATTACK, "source": ATTACK}],
        "variants": [
            {
                "sku": "new",
                "name": "SYNTHETIC new " + ATTACK,
                "price": None,
                "url": "javascript:window.auditExecuted=5",
                "available": True,
                "params": [{"name": "version", "value": ATTACK, "unit": ATTACK}],
            },
            {
                "sku": "renew",
                "name": "SYNTHETIC renewal",
                "price": 9876,
                "url": "https://example.invalid/synthetic-renewal",
                "available": False,
                "params": [{"name": "version", "value": "7.1", "unit": None}],
            },
        ],
    }


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_args):
        pass

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path in ("/", "/app.js", "/style.css"):
            name = "index.html" if parsed.path == "/" else parsed.path[1:]
            body = (ROOT / "web" / name).read_bytes()
            mime = {
                "index.html": "text/html",
                "app.js": "text/javascript",
                "style.css": "text/css",
            }[name]
            self.reply(200, body, mime)
            return
        params = parse_qs(parsed.query)
        q, mode = params.get("q", [""])[0], params.get("mode", ["smart"])[0]
        CALLS.append({"path": parsed.path, "q": q, "mode": mode})
        if q == "slow":
            time.sleep(0.6)
        if q == "error":
            self.reply(503, b"SYNTHETIC failure", "text/plain")
            return
        if parsed.path == "/suggest":
            data = {
                "queries": [{"query": "SYNTHETIC query " + ATTACK, "explanation": ATTACK}],
                "categories": [{"category_id": "synthetic", "name": "SYNTHETIC category"}],
                "products": [
                    {
                        "product_key": f"synthetic:{i}",
                        "name": f"SYNTHETIC product {i} " + ATTACK,
                        "price": None,
                        "picture": "javascript:window.auditExecuted=6",
                        "explanation": ATTACK,
                    }
                    for i in range(12)
                ],
            }
        elif parsed.path == "/search":
            data = {
                "query": q,
                "results": [card(i) for i in range(4)],
                "recommendations": [],
                "understanding": {
                    "normalized": q,
                    "intent": "product",
                    "constraints": {"os": [ATTACK]},
                    "mechanisms": [ATTACK],
                    "sources": [{"source": ATTACK, "date": ATTACK}],
                },
            }
            if q == "empty":
                data["results"] = []
            if mode == "site":
                data.update(
                    results=[],
                    baseline={
                        "status": "unavailable_no_snapshot",
                        "reason": ATTACK,
                        "source": "javascript:window.auditExecuted=7",
                        "date": ATTACK,
                    },
                )
                if q.startswith("cache"):
                    data["baseline"]["status"] = "available"
                    if q != "cache-empty":
                        data["results"] = [
                            {
                                "product_key": None,
                                "name": ATTACK,
                                "explanation": ATTACK,
                                "source": ATTACK,
                                "date": ATTACK,
                                "url": "data:text/html," + ATTACK,
                            }
                        ]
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
            pass  # Browser cancellation is expected for debounced input.


def main():
    evidence = {
        "date": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "revision": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "fixture": "SYNTHETIC HTTP responses; no ranking, API or website claims",
        "main_revision": subprocess.check_output(
            ["git", "rev-parse", "origin/main"], cwd=ROOT, text=True
        ).strip(),
        "asset_revision": subprocess.check_output(
            ["git", "log", "-1", "--format=%H", "--", "web"], cwd=ROOT, text=True
        ).strip(),
        "observations": {},
    }
    observed = evidence["observations"]
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    origin = f"http://127.0.0.1:{server.server_port}"
    evidence["origin"] = origin
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            evidence["browser"] = browser.version
            try:
                page = browser.new_page(viewport={"width": 1280, "height": 900})
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.route(
                    "**/*",
                    lambda route: (
                        route.continue_()
                        if route.request.url.startswith(origin + "/")
                        else route.abort()
                    ),
                )
                page.goto(origin)
                q = page.get_by_role("combobox", name="Что ищем?")
                page.keyboard.press("Tab")
                expect(page.locator(".brand")).to_be_focused()
                page.keyboard.press("Tab")
                expect(q).to_be_focused()
                observed["input_focus"] = q.evaluate(
                    "e => ({outline:getComputedStyle(e).outline,"
                    "visible:e.matches(':focus-visible')})"
                )
                page.keyboard.type("ж")
                expect(page.get_by_role("option")).to_have_count(14)
                observed["groups"] = page.get_by_role("group").all_text_contents()
                page.keyboard.press("ArrowUp")
                expect(page.get_by_role("option").last).to_have_attribute("aria-selected", "true")
                page.keyboard.press("ArrowDown")
                expect(page.get_by_role("option").first).to_have_attribute("aria-selected", "true")
                page.keyboard.press("Escape")
                expect(page.locator("#suggestions")).to_be_hidden()
                observed["escape_query"] = q.input_value()
                page.keyboard.press("ControlOrMeta+A")
                page.keyboard.type("Ω")
                expect(page.get_by_role("option")).to_have_count(14)
                page.keyboard.press("ArrowDown")
                page.keyboard.press("Enter")
                expect(page.locator("#results .card")).to_have_count(4)
                expect(q).to_have_value("SYNTHETIC query " + ATTACK)
                observed["selection_focus_retained"] = q.evaluate("e=>e===document.activeElement")
                # Tab only through submit, radio group and first card's native select.
                page.keyboard.press("Tab")
                expect(page.get_by_role("button", name="Найти")).to_be_focused()
                page.keyboard.press("Tab")
                expect(page.get_by_role("radio", name="Наш поиск", exact=True)).to_be_focused()
                page.keyboard.press("Tab")
                first_select = page.locator("#results select").first
                expect(first_select).to_be_focused()
                observed["select_names"] = [
                    s["name"]
                    for s in page.locator("#results select").evaluate_all(
                        "es=>es.map(e=>({name:e.labels[0].firstChild.textContent}))"
                    )
                ]
                observed["select_focus"] = first_select.evaluate("e=>getComputedStyle(e).outline")
                page.keyboard.press("End")
                observed["select_keyboard_value"] = first_select.input_value()
                if first_select.input_value() != "1":
                    # Native macOS popup menus are outside headless DOM automation.
                    # Record the limitation and separately verify the change handler.
                    first_select.select_option("1")
                    observed["select_change_method"] = "Playwright select_option fallback"
                else:
                    observed["select_change_method"] = "keyboard End"
                first = page.locator("#results .card").first
                expect(first.locator(".price")).to_contain_text("9 876")
                expect(first.locator(".parameters")).to_contain_text("7.1")
                expect(first.locator("a")).to_have_attribute(
                    "href", "https://example.invalid/synthetic-renewal"
                )
                expect(first.locator(".badge")).to_be_hidden()
                page.screenshot(path=str(OUT / "desktop.png"), full_page=True)
                # Return to radios without pointer interaction and change with ArrowRight.
                page.keyboard.press("Shift+Tab")
                page.keyboard.press("ArrowRight")
                expect(page.get_by_role("radio", name="Как сейчас на сайте")).to_be_checked()
                expect(page.locator("#status")).to_contain_text("Выдача сайта недоступна")
                assert CALLS[-1]["q"] == "SYNTHETIC query " + ATTACK
                observed["same_query_toggle"] = True
                expect(page.locator("#status")).to_contain_text(ATTACK)

                # Keyboard helper reaches the input from anywhere; setup reload is used below.
                def enter(text):
                    page.keyboard.press("ControlOrMeta+Home")
                    # Shift+Tab cycles to the input, never click/fill/focus.
                    for _ in range(30):
                        if q.evaluate("e=>e===document.activeElement"):
                            break
                        page.keyboard.press("Shift+Tab")
                    expect(q).to_be_focused()
                    page.keyboard.press("ControlOrMeta+A")
                    page.keyboard.type(text)
                    page.keyboard.press("Enter")

                enter("cache " + ATTACK)
                expect(page.locator(".site-observation h3")).to_have_text(ATTACK)
                assert page.locator(".site-observation a, .site-observation select").count() == 0
                enter("cache-empty")
                expect(page.locator("#status")).to_contain_text("0 наблюдений")
                assert page.evaluate("window.auditExecuted") is None
                observed["desktop_cache_inert"] = True
                page.goto(origin)
                page.keyboard.press("Tab")
                page.keyboard.press("Tab")
                enter("slow")
                expect(page.locator("#status")).to_have_text("Ищем «slow»…")
                expect(page.locator("#results .card")).to_have_count(4)
                enter("empty")
                expect(page.locator("#status")).to_contain_text("Продукты не найдены")
                enter("error")
                expect(page.locator("#status")).to_contain_text("503")
                page.keyboard.press("ControlOrMeta+A")
                page.keyboard.press("Backspace")
                expect(page.locator("#results .card")).to_have_count(0)
                expect(page.locator("#status")).to_contain_text("Введите запрос")
                observed["clear_after_error_status_class"] = page.locator("#status").get_attribute(
                    "class"
                )
                page.keyboard.press("Enter")
                expect(page.locator("#status")).to_contain_text("Введите запрос")
                # Suggestion failure must retain usable search and a readable message.
                page.keyboard.type("error")
                expect(page.locator("#status")).to_contain_text("Подсказки недоступны")
                observed["error_empty_loading_unavailable"] = "verified"
                page.set_viewport_size({"width": 360, "height": 780})
                page.keyboard.press("ControlOrMeta+A")
                page.keyboard.type("мобильный " + ATTACK)
                expect(page.get_by_role("option")).to_have_count(14)
                page.keyboard.press("ArrowUp")
                expect(page.get_by_role("option").last).to_have_attribute("aria-selected", "true")
                observed["mobile_last_option"] = page.get_by_role("option").last.bounding_box()
                page.screenshot(path=str(OUT / "mobile-suggestions.png"), full_page=True)
                page.keyboard.press("Enter")
                expect(page.locator("#results .card")).to_have_count(4)
                observed["mobile_overflow_elements"] = page.locator("body *").evaluate_all(
                    "es=>es.filter(e=>e.getBoundingClientRect().right>innerWidth+1)"
                    ".map(e=>({tag:e.tagName,id:e.id,cls:e.className,"
                    "right:e.getBoundingClientRect().right,text:e.textContent.slice(0,100)}))"
                )
                observed["mobile_width"] = page.evaluate("document.documentElement.scrollWidth")
                observed["mobile_overflow_text"] = page.evaluate("""() => {
                    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
                    const found = []; let node;
                    while ((node = walker.nextNode())) {
                      const range = document.createRange(); range.selectNodeContents(node);
                      if ([...range.getClientRects()].some(r=>r.right>innerWidth+1))
                        found.push({tag:node.parentElement.tagName,
                          cls:node.parentElement.className,text:node.textContent});
                    }
                    return found;
                }""")
                page.screenshot(path=str(OUT / "mobile-results.png"), full_page=True)
                assert page.evaluate("window.auditExecuted") is None
                assert (
                    page.locator("#results img, #results script, #understanding img").count() == 0
                )
                assert page.locator('a[href^="javascript:"], a[href^="data:"]').count() == 0
                assert not errors, errors
                observed["inert_attack"] = ATTACK
                observed["page_errors"] = errors
                (OUT / "accessibility-tree.txt").write_text(page.locator("body").aria_snapshot())
            finally:
                browser.close()
                evidence["browser_closed"] = True
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
        evidence["server_closed"] = not thread.is_alive()
        evidence["requests"] = CALLS
        (OUT / "evidence.json").write_text(
            json.dumps(evidence, ensure_ascii=False, indent=2) + "\n"
        )
    print(json.dumps(evidence, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
