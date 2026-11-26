"""One-shot headed keyboard audit of unchanged assets; every API row is SYNTHETIC.

No select_option, pointer interaction, scripted focus or scripted value assignment.
Browser automation sends keys; this is not physical human keyboard testing.
"""

import hashlib
import json
import platform
import socket
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
CALLS = []
VARIANTS = [
    {"sku": "synthetic-new", "name": "Alpha SYNTHETIC new", "price": None},
    {"sku": "synthetic-renew", "name": "Bravo SYNTHETIC renewal", "price": 9876},
    {"sku": "synthetic-team", "name": "Charlie SYNTHETIC team", "price": 12345},
]
for variant in VARIANTS:
    variant.update(
        url="https://example.invalid/" + variant["sku"],
        currency="RUR",
        available=True,
        params=[{"name": "Fixture", "value": variant["sku"], "unit": None}],
    )


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_args):
        pass

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path in ("/", "/app.js", "/style.css"):
            name = "index.html" if parsed.path == "/" else parsed.path[1:]
            mime = {"index.html": "text/html", "app.js": "text/javascript", "style.css": "text/css"}
            self.reply(200, (ROOT / "web" / name).read_bytes(), mime[name])
            return
        query = parse_qs(parsed.query).get("q", [""])[0]
        CALLS.append({"path": parsed.path, "query": query})
        if parsed.path == "/suggest":
            data = {"queries": [], "categories": [], "products": []}
        elif parsed.path == "/search":
            if query == "synthetic-error":
                self.reply(503, b"SYNTHETIC failure", "text/plain")
                return
            if query == "synthetic-slow":
                time.sleep(0.6)
            data = {
                "query": query,
                "understanding": {"normalized": query, "intent": "product"},
                "results": [
                    {
                        "product_key": f"synthetic:{i}",
                        "name": f"SYNTHETIC keyboard product {i}",
                        "section": "SYNTHETIC audit fixture",
                        "explanation": "Synthetic response; no catalogue or ranking claims",
                        "selected_sku": VARIANTS[0]["sku"],
                        "variants": VARIANTS,
                        "badges": [],
                    }
                    for i in range(4)
                ],
                "recommendations": [],
            }
        else:
            self.reply(404, b"", "text/plain")
            return
        self.reply(200, json.dumps(data).encode(), "application/json")

    def reply(self, code, body, mime):
        self.send_response(code)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass


def revision(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def main():
    evidence = {
        "date_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "head": revision("rev-parse", "HEAD"),
        "origin_main": revision("rev-parse", "origin/main"),
        "os": platform.platform(),
        "python": platform.python_version(),
        "headless": False,
        "interaction": "Playwright keyboard events; no physical keyboard claim",
        "programmatic_selection": False,
        "asset_sha256": {
            name: hashlib.sha256((ROOT / "web" / name).read_bytes()).hexdigest()
            for name in ("index.html", "app.js", "style.css")
        },
        "fixture": {"label": "SYNTHETIC only", "variants": VARIANTS},
        "screenreader": {
            "validation": "unavailable",
            "reason": "No isolated assistive-technology session or speech capture available. "
            "VoiceOver is an OS application on a shared macOS desktop; starting it would "
            "alter the user session. No global tool or setting enabled.",
            "announcements_measured": False,
            "dom_is_not_spoken_evidence": True,
        },
        "attempts": [],
        "browser_closed": None,
    }
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    origin = f"http://127.0.0.1:{server.server_port}"
    evidence["origin"] = origin
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=False, timeout=15000)
            evidence["browser"] = {"name": "Chromium", "version": browser.version}
            try:
                page = browser.new_page(viewport={"width": 1280, "height": 900})
                evidence["user_agent"] = page.evaluate("navigator.userAgent")
                page.route(
                    "**/*",
                    lambda route: route.continue_()
                    if route.request.url.startswith(origin + "/")
                    else route.abort(),
                )
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))

                def load(query="synthetic-keyboard"):
                    page.goto(origin)
                    page.keyboard.press("Tab")
                    expect(page.locator(".brand")).to_be_focused()
                    page.keyboard.press("Tab")
                    expect(page.locator("#query")).to_be_focused()
                    page.keyboard.type(query)
                    page.keyboard.press("Enter")

                def snapshot():
                    card = page.locator("#results .card").first
                    select = card.locator("select")
                    index = int(select.input_value())
                    details = card.locator(".parameters").inner_text()
                    result = {
                        "index": index,
                        "selected_sku": VARIANTS[index]["sku"],
                        "selected_option": select.locator("option:checked").inner_text(),
                        "price": card.locator(".price").inner_text(),
                        "link": card.locator(".product-link a").get_attribute("href"),
                        "details": details,
                        "focused": select.evaluate("e => e === document.activeElement"),
                    }
                    # Check visible card against the selected fixture, including the third SKU.
                    assert f"SKU: {VARIANTS[index]['sku']}" in details, result
                    assert result["link"] == VARIANTS[index]["url"], result
                    expected = ["Цена по запросу", "9 876 ₽", "12 345 ₽"][index]
                    assert result["price"].replace("\u00a0", " ") == expected, result
                    return result

                sequences = [
                    ["ArrowDown", "Enter"],
                    ["Space", "ArrowDown", "Enter"],
                    ["Alt+ArrowDown", "End", "Enter"],
                    ["End", "Enter"],
                    ["c", "Enter"],
                    ["b", "Enter"],
                    ["c", "Enter", "a", "Enter"],
                    ["Space", "ArrowDown", "ArrowDown", "Enter"],
                ]
                for keys in sequences:
                    load()
                    expect(page.locator("#results .card")).to_have_count(4)
                    for _ in range(3):
                        page.keyboard.press("Tab")
                    select = page.locator("#results select").first
                    expect(select).to_be_focused()
                    before = snapshot()
                    # Observers only: never mutate focus, selection, values or product assets.
                    page.evaluate("""() => {
                        window.auditEvents = [];
                        for (const type of ['keydown', 'keyup', 'input', 'change']) {
                            document.addEventListener(type, e => window.auditEvents.push({
                                type, key:e.key, trusted:e.isTrusted, tag:e.target.tagName,
                                value:e.target.value
                            }), true);
                        }
                    }""")
                    steps = []
                    for key in keys:
                        page.keyboard.press(key)
                        page.wait_for_timeout(150)
                        steps.append({"key": key, "card": snapshot()})
                    after = snapshot()
                    evidence["attempts"].append({
                        "keys": keys, "before": before, "steps": steps, "after": after,
                        "selection_changed": before["index"] != after["index"],
                        "events": page.evaluate("window.auditEvents"),
                    })
                    if before["index"] != after["index"]:
                        page.screenshot(
                            path=str(OUT / f"headed-{after['selected_sku']}.png"), full_page=True
                        )
                    # Close any native popup before the next independent navigation.
                    page.keyboard.press("Escape")
                page.screenshot(path=str(OUT / "headed-final.png"), full_page=True)
                # A2 check: record visible status transitions only, never infer speech.
                load("synthetic-slow")
                expect(page.locator("#status")).to_have_text("Ищем «synthetic-slow»…")
                loading = page.locator("#status").inner_text()
                expect(page.locator("#results .card")).to_have_count(4)
                completed = page.locator("#status").inner_text()
                load("synthetic-error")
                expect(page.locator("#status")).to_contain_text("503")
                evidence["visible_status_only"] = {
                    "loading": loading, "completed": completed,
                    "error": page.locator("#status").inner_text(),
                    "role": page.locator("#status").get_attribute("role"),
                    "aria_live": page.locator("#status").get_attribute("aria-live"),
                    "spoken_output": "NOT MEASURED",
                }
                assert not errors, errors
                evidence["page_errors"] = errors
                evidence["native_selection_changed"] = any(
                    attempt["selection_changed"] for attempt in evidence["attempts"]
                )
                assert evidence["native_selection_changed"], "No native selection change observed"
                for key, index in (("b", 1), ("c", 2)):
                    attempt = next(a for a in evidence["attempts"] if a["keys"] == [key, "Enter"])
                    assert attempt["after"]["index"] == index, attempt
                    assert any(
                        e["type"] == "change" and e["trusted"] for e in attempt["events"]
                    ), attempt
                assert not evidence["screenreader"]["announcements_measured"]
                assert evidence["screenreader"]["validation"] == "unavailable"
            finally:
                browser.close()
                evidence["browser_closed"] = True
    except Exception as error:
        evidence["error"] = f"{type(error).__name__}: {error}"
        raise
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
        evidence["server_closed"] = not thread.is_alive()
        probe = socket.socket()
        try:
            evidence["port_refuses_connection"] = probe.connect_ex(
                ("127.0.0.1", server.server_port)
            ) != 0
        finally:
            probe.close()
        evidence["requests"] = CALLS
        (OUT / "evidence.json").write_text(
            json.dumps(evidence, ensure_ascii=False, indent=2) + "\n"
        )
    print(json.dumps({
        "native_selection_changed": evidence["native_selection_changed"],
        "browser_closed": evidence["browser_closed"],
        "server_closed": evidence["server_closed"],
    }))


if __name__ == "__main__":
    main()
