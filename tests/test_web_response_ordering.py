"""Synthetic loopback response-order audit; no catalogue/website quality evidence.

One-shot browser entry: python tests/test_web_response_ordering.py --browser
Requires an existing Python with Playwright/Chromium (no project dependency changes).
Pytest verifies the real HTTP harness; the browser command verifies visible outcomes.
"""

import json
import sys
import threading
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]


def payload(path, q, mode, token):
    label = f"SYNTHETIC {mode} {q} #{token}"
    if path == "/suggest":
        return {"queries": [{"query": label}], "categories": [], "products": []}
    cards = [
        {"product_key": f"synthetic:{token}:{i}", "name": f"{label} / {i}",
         "section": "SYNTHETIC control", "explanation": "Synthetic ordering control"}
        for i in range(4)
    ]
    data = {"query": q, "results": cards, "recommendations": [],
            "understanding": {"normalized": label, "intent": "product"}}
    if mode == "site":
        data["baseline"] = {"status": "available", "reason": "SYNTHETIC control"}
    return data


@contextmanager
def loopback():
    """Only actual web assets and explicitly synthetic API bodies; always closes."""
    pending = {}
    lock = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_args):
            pass

        def do_GET(self):
            parsed = urlparse(self.path)
            if parsed.path in ("/", "/app.js", "/style.css"):
                name = "index.html" if parsed.path == "/" else parsed.path[1:]
                body = (ROOT / "web" / name).read_bytes()
                mime = {"index.html": "text/html", "app.js": "text/javascript",
                        "style.css": "text/css"}[name]
                status = 200
            elif parsed.path in ("/search", "/suggest"):
                params = parse_qs(parsed.query)
                q, mode = params.get("q", [""])[0], params.get("mode", ["smart"])[0]
                token = self.headers.get("X-Audit-Id", "http-test")
                event = threading.Event()
                with lock:
                    pending[token] = {"path": parsed.path, "q": q, "mode": mode,
                                      "event": event}
                if token != "http-test" and not event.wait(15):
                    status, body = 504, b"SYNTHETIC unreleased gate"
                else:
                    status = 503 if q.startswith("failure") else 200
                    body = json.dumps(payload(parsed.path, q, mode, token)).encode()
                mime = "application/json"
            else:
                status, body, mime = 404, b"", "text/plain"
            self.send_response(status)
            self.send_header("Content-Type", mime + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}", pending
    finally:
        with lock:
            for row in pending.values():
                row["event"].set()
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
        assert not thread.is_alive()


def test_a2_loopback_serves_unchanged_assets_and_labels_synthetic_controls():
    with loopback() as (origin, _pending):
        for name in ("index.html", "app.js", "style.css"):
            with urlopen(origin + ("/" if name == "index.html" else "/" + name)) as response:
                assert response.read() == (ROOT / "web" / name).read_bytes()
        for path in ("/search", "/suggest"):
            for mode in ("site", "smart"):
                url = origin + path + "?" + urlencode({"q": "резерв Ω", "mode": mode})
                with urlopen(url) as response:
                    actual = json.load(response)
                assert actual == payload(path, "резерв Ω", mode, "http-test")
                assert "SYNTHETIC" in json.dumps(actual)


# Abort is deliberately ignored only by this synthetic transport. Serial guards
# must work even when an already dispatched request cannot be cancelled.
TRANSPORT = """(() => {
  const original = window.fetch;
  window.audit = {calls: [], completed: []};
  window.fetch = async (url, options = {}) => {
    const token = String(window.audit.calls.length + 1);
    const parsed = new URL(url, location.href);
    window.audit.calls.push({token, path: parsed.pathname,
      q: parsed.searchParams.get('q'), mode: parsed.searchParams.get('mode') || 'smart'});
    const response = await original(url, {...options, signal: undefined, cache: 'no-store',
      headers: {'X-Audit-Id': token}});
    const body = await response.text();
    window.audit.completed.push(token);
    return new Response(body, {status: response.status,
      headers: {'Content-Type': 'application/json'}});
  };
})();"""


def browser_check():
    from playwright.sync_api import expect, sync_playwright

    observations = []
    with loopback() as (origin, pending), sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            page = browser.new_page()
            page.add_init_script(TRANSPORT)
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(origin)
            query = page.locator("#query")

            def request(path, q, mode="smart"):
                page.wait_for_function(
                    "x => window.audit.calls.some(c => c.path === x[0] && "
                    "c.q === x[1] && c.mode === x[2])", arg=[path, q, mode]
                )
                return page.evaluate(
                    "x => window.audit.calls.filter(c => c.path === x[0] && "
                    "c.q === x[1] && c.mode === x[2]).at(-1).token", [path, q, mode]
                )

            def finish(token):
                # Fetch registration precedes the server thread receiving headers.
                page.wait_for_function("t => window.audit.calls.some(c => c.token === t)",
                                       arg=token)
                # Condition.wait avoids fixed sleeps and tolerates thread scheduling.
                for _ in range(100):
                    if token in pending:
                        break
                    threading.Event().wait(0.01)
                assert token in pending, token
                pending[token]["event"].set()
                page.wait_for_function("t => window.audit.completed.includes(t)", arg=token)
                page.evaluate("() => new Promise(r => requestAnimationFrame(() => "
                              "requestAnimationFrame(r)))")

            def submit(q):
                query.fill(q)
                query.press("Enter")
                return request("/search", q, page.locator('input[name="mode"]:checked')
                               .input_value())

            def snapshot(case):
                state = {"case": case, "query": query.input_value(),
                         "mode": page.locator('input[name="mode"]:checked').input_value(),
                         "status": page.locator("#status").inner_text(),
                         "cards": page.locator("#results h3").all_text_contents(),
                         "suggestions_hidden": page.locator("#suggestions").is_hidden(),
                         "suggestions": page.locator('#suggestions [role="option"]')
                         .all_text_contents()}
                observations.append(state)
                return state

            def latest(token, q, mode="smart"):
                expect(query).to_have_value(q)
                expect(page.locator('input[name="mode"]:checked')).to_have_value(mode)
                expect(page.locator("#results .card")).to_have_count(4)
                expect(page.locator("#results h3").first).to_have_text(
                    f"SYNTHETIC {mode} {q} #{token} / 0"
                )
                expect(page.locator("#suggestions")).to_be_hidden()
                expect(page.locator("#status")).to_have_text(
                    f"«{q}» · Сохранённая выдача сайта: 4 наблюдений"
                    if mode == "site" else f"«{q}» · 4 продуктов"
                )
                if mode == "smart":
                    expect(page.locator("#understanding")).to_be_visible()
                    expect(page.locator("#understanding")).to_contain_text(
                        f"SYNTHETIC smart {q} #{token}"
                    )
                else:
                    expect(page.locator("#understanding")).to_be_hidden()

            # Same-query ABA: text equality alone cannot reject the first response.
            old = submit("хранилище Ω")
            middle = submit("сеть β")
            new = submit("хранилище Ω")
            finish(new)
            latest(new, "хранилище Ω")
            finish(middle)
            finish(old)
            latest(new, "хранилище Ω")
            snapshot("query ABA: newest, middle, oldest")

            # Mode ABA with identical query and two obsolete contexts.
            old = submit("режим Ω")
            page.locator('input[value="site"]').check()
            site = request("/search", "режим Ω", "site")
            page.locator('input[value="smart"]').check()
            new = request("/search", "режим Ω")
            finish(new)
            finish(site)
            finish(old)
            latest(new, "режим Ω")
            snapshot("smart → site → smart; obsolete contexts complete after newest")
            # Also require latest site response to survive older engine completion.
            old = submit("снимок β")
            page.locator('input[value="site"]').check()
            site = request("/search", "снимок β", "site")
            finish(site)
            finish(old)
            latest(site, "снимок β", "site")
            snapshot("smart → site; engine completes last")
            page.locator('input[value="smart"]').check()
            finish(request("/search", "снимок β"))

            # Suggestions compete without a form submission or focus change.
            query.fill("резерв α")
            old = request("/suggest", "резерв α")
            query.fill("резерв β")
            new = request("/suggest", "резерв β")
            finish(new)
            expected = f"SYNTHETIC smart резерв β #{new}"
            expect(page.get_by_role("option")).to_have_text(expected)
            finish(old)
            expect(page.get_by_role("option")).to_have_text(expected)
            expect(query).to_have_value("резерв β")
            snapshot("new suggestion before obsolete suggestion")

            # Clear while BOTH channels are in flight, then complete both.
            old = submit("очистить Ω")
            query.fill("очистить β")
            suggestion = request("/suggest", "очистить β")
            query.fill("")
            finish(suggestion)
            finish(old)
            expect(query).to_have_value("")
            expect(page.locator("#results .card")).to_have_count(0)
            expect(page.locator("#suggestions")).to_be_hidden()
            expect(page.locator("#status")).to_have_text("Введите запрос для поиска.")
            snapshot("clear without submit invalidates both channels")

            # Obsolete failures must not overwrite a newer success or edit prompt.
            old = submit("failure-old")
            new = submit("восстановление Ω")
            finish(new)
            finish(old)
            latest(new, "восстановление Ω")
            snapshot("obsolete HTTP503 after latest success")
            query.fill("failure-suggest")
            old = request("/suggest", "failure-suggest")
            query.fill("только правка Ω")
            finish(old)
            expect(page.locator("#status")).to_have_text(
                "Нажмите «Найти» или выберите подсказку."
            )
            expect(page.locator("#suggestions")).to_be_hidden()
            snapshot("obsolete suggestion HTTP503 after unsubmitted edit")
            failed = submit("failure-current")
            finish(failed)
            expect(page.locator("#status")).to_contain_text("HTTP 503")
            new = submit("повтор после сбоя β")
            finish(new)
            latest(new, "повтор после сбоя β")
            expect(page.locator("#status")).not_to_have_class("error")
            snapshot("current HTTP503 then successful retry")
            assert not errors, errors
            print(json.dumps({"synthetic": True, "observations": observations,
                              "requests": page.evaluate("window.audit.calls"),
                              "page_errors": errors}, ensure_ascii=False, indent=2))
        finally:
            browser.close()
    print("Browser and temporary loopback server closed.")


if __name__ == "__main__" and "--browser" in sys.argv:
    browser_check()
