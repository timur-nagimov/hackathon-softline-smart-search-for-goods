"""Synthetic saved-cache → actual API → browser controls; zero genuine observations.

One-shot Chromium entry: python tests/test_web_site_observations.py --browser.
Playwright is an external audit tool, not a project runtime dependency.
"""

import json
import re
import sys
import threading
from collections import Counter
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlencode

from fastapi.testclient import TestClient

from search import project_path
from search.api import create_app
from search.feed import parse_feed

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.capture_baseline import cache_path  # noqa: E402
from scripts.import_baseline import import_saved  # noqa: E402

QUERY = "Astra Linux Special Edition"
KEY = "group:121231"
HOSTILE = '<img src=x onerror="window.injected=true"> & SYNTHETIC Ω'


@contextmanager
def saved_site(tmp_path):
    products = parse_feed(project_path("tests/fixtures/feed_sample.xml"))
    root = tmp_path / "cache"
    rows = [
        {"name": QUERY, "url": "https://store.softline.ru/synthetic-a/"},
        {"name": "SYNTHETIC unmapped B", "url": "https://store.softline.ru/synthetic-b/"},
        {"name": QUERY, "url": "https://store.softline.ru/synthetic-c/"},
    ]
    novel = [*rows, {"name": " ASTRA   LINUX SPECIAL EDITION ",
                     "url": "https://store.softline.ru/synthetic-d/"},
             rows[0].copy(), {"name": HOSTILE,
                              "url": "https://store.softline.ru/%3Cscript%3E/"}]
    cases = {QUERY: rows, "synthetic novel": novel, "synthetic empty": []}
    for query, observations in cases.items():
        raw = tmp_path / "synthetic.json"
        raw.write_text(json.dumps(observations), encoding="utf-8")
        import_saved(raw, query=query,
                     source_url="https://store.softline.ru/search/?" + urlencode({"query": query}),
                     fetched_at="2026-11-26T12:00:00+00:00", saved_by="SYNTHETIC UI control",
                     root=root, products=[p.to_dict() for p in products])
    denied = cache_path(root, "synthetic denied", "2026-11-26")
    denied.write_text(json.dumps({
        "query": "synthetic denied", "source_url":
        "https://store.softline.ru/search/?query=synthetic+denied",
        "fetched_at": "2026-11-26T12:00:00+00:00", "status": "unavailable_robots",
        "results": [], "reason": "SYNTHETIC robots denial; no observation",
    }))
    # Invalid saved URLs must be rejected by the real API before rendering.
    unsafe = cache_path(root, "synthetic unsafe", "2026-11-26")
    record = json.loads(cache_path(root, QUERY, "2026-11-26").read_text())
    record.update(query="synthetic unsafe", source_url=
                  "https://store.softline.ru/search/?query=synthetic+unsafe")
    record["results"][0]["url"] = "javascript:window.injected=true"
    unsafe.write_text(json.dumps(record))
    before = {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}
    with TestClient(create_app(products=products, baseline_dir=root)) as client:
        yield client, root, cases
    assert {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()} == before


def test_a1_a2_integrity_valid_order_duplicates_denial_and_no_genuine_coverage(tmp_path):
    with saved_site(tmp_path) as (client, root, cases):
        for query, rows in cases.items():
            data = client.get("/search", params={"q": query, "mode": "site"}).json()
            assert data["baseline"]["status"] == "available"
            assert [(r["name"], r["url"]) for r in data["results"]] == [
                (r["name"], r["url"]) for r in rows]
            assert all(not ({"price", "variants", "selected_sku", "picture", "available"}
                            & r.keys()) for r in data["results"])
        data = client.get("/search", params={"q": QUERY, "mode": "site"}).json()
        assert [r["product_key"] for r in data["results"]] == [KEY, None, KEY]
        for query, status in [("synthetic denied", "unavailable_robots"),
                              ("synthetic unsafe", "unavailable_provenance"),
                              ("missing", "unavailable_missing")]:
            data = client.get("/search", params={"q": query, "mode": "site"}).json()
            assert data["baseline"]["status"] == status
            assert data["results"] == []
        for query in cases:
            record = json.loads(cache_path(root, query, "2026-11-26").read_text())
            assert record["saved_by"] == "SYNTHETIC UI control"
            assert record["provenance"] == "manual_import"


@contextmanager
def real_http(client):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_args):
            pass

        def do_GET(self):
            response = client.get(self.path)
            self.send_response(response.status_code)
            self.send_header("Content-Type", response.headers.get("content-type", ""))
            self.send_header("Content-Length", str(len(response.content)))
            self.end_headers()
            self.wfile.write(response.content)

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


TRANSPORT = """(() => {
  const original = window.fetch;
  window.siteAudit = {hold: false, pending: []};
  window.fetch = async (url, options = {}) => {
    const response = await original(url, {...options, signal: undefined});
    if (new URL(url, location.href).pathname === '/search' && siteAudit.hold) {
      await new Promise(resolve => siteAudit.pending.push(resolve));
    }
    return response;
  };
})();"""


def browser_check():
    from playwright.sync_api import expect, sync_playwright

    with TemporaryDirectory(dir=project_path("data")) as temporary:
        with saved_site(Path(temporary)) as (client, _root, cases):
            with real_http(client) as origin, sync_playwright() as pw:
                browser = pw.chromium.launch()
                try:
                    page = browser.new_page()
                    page.add_init_script(TRANSPORT)
                    page.route("**/*", lambda route: route.continue_()
                               if route.request.url.startswith(origin + "/") else route.abort())
                    errors = []
                    page.on("pageerror", lambda error: errors.append(str(error)))
                    page.goto(origin)
                    query = page.locator("#query")
                    page.locator('input[value="site"]').check()

                    def search(text):
                        query.fill(text)
                        with page.expect_response("**/search?*") as response:
                            query.press("Enter")
                        return response.value.json()

                    def check_site(text):
                        rows = cases[text]
                        expect(page.locator("#status")).to_contain_text(
                            f"Сохранённая выдача сайта: {len(rows)} наблюдений")
                        expect(page.locator("#results .site-observation")).to_have_count(len(rows))
                        assert page.locator("#results h3").all_text_contents() == [
                            r["name"] for r in rows]
                        assert page.locator("#results .product-link").evaluate_all(
                            "links => links.map(a => a.href)") == [r["url"] for r in rows]
                        claims = page.locator("#results select, #results img, #results .price, "
                                              "#results .badge, #results .parameters")
                        expect(claims).to_have_count(0)
                        assert "Цена по запросу" not in page.locator("#results").inner_text()
                        expect(page.locator("#status")).to_contain_text("2026-11-26")

                    for text in cases:
                        search(text)
                        check_site(text)
                    expect(page.locator("#results img, #results script")).to_have_count(0)
                    assert page.evaluate("window.injected") is None
                    # Deliberately malformed response controls supplement (never replace)
                    # the integrity-valid cache path and real API URL rejection above.
                    malformed = client.get("/search", params={
                        "q": "synthetic novel", "mode": "site"}).json()
                    for index, url in enumerate(["javascript:window.injected=true",
                                                 "data:text/html,<script>alert(1)</script>",
                                                 "file:///etc/passwd", "//evil.invalid/path"]):
                        malformed["results"][index]["url"] = url
                        malformed["results"][index]["section"] = str(index % 2)
                    page.route("**/search?*", lambda route: route.fulfill(json=malformed))
                    search("synthetic malformed response")
                    expect(page.locator("#results .site-observation")).to_have_count(6)
                    expect(page.locator("#results .product-link")).to_have_count(2)
                    assert page.locator("#results h3").all_text_contents() == [
                        r["name"] for r in malformed["results"]]
                    assert page.evaluate("window.injected") is None
                    page.unroute("**/search?*")
                    for text in ("synthetic denied", "synthetic unsafe", "missing"):
                        search(text)
                        expect(page.locator("#status")).to_contain_text("Выдача сайта недоступна")
                        expect(page.locator("#results .card")).to_have_count(0)

                    search(QUERY)
                    check_site(QUERY)
                    with page.expect_response("**/search?*") as received:
                        page.locator('input[value="smart"]').check()
                    payload = received.value.json()
                    row = next(r for r in payload["results"] if r["product_key"] == KEY)
                    card = page.locator(f'#results .card[data-product-key="{KEY}"]')
                    select = card.locator("select")
                    expect(select.locator("option")).to_have_count(803)
                    bases = [re.sub(r"[\t\n\f\r ]+", " ", v["name"]).strip(" ")
                             or v["sku"] for v in row["variants"]]
                    counts = Counter(bases)
                    assert select.evaluate("s => [...s.options].map(o => o.label)") == [
                        f"SKU {v['sku']} · {base}" if counts[base] > 1 else base
                        for base, v in zip(bases, row["variants"], strict=True)]
                    for sku, term in [("487941", "12 мес."), ("487942", "24 мес.")]:
                        index = next(i for i, v in enumerate(row["variants"]) if v["sku"] == sku)
                        select.select_option(str(index))
                        expect(card.locator(".parameters")).to_contain_text(f"SKU: {sku}")
                        expect(card.locator(".parameters")).to_contain_text(term)
                        variant = row["variants"][index]
                        amount = page.evaluate("n => new Intl.NumberFormat('ru-RU').format(n)",
                                               variant["price"])
                        expect(card.locator(".price")).to_have_text(f"{amount} ₽")
                        expect(card.locator(".product-link a")).to_have_attribute(
                            "href", variant["url"])
                    keys = page.locator("#results .card").evaluate_all(
                        "cards => cards.map(c => c.dataset.productKey)")
                    assert len(keys) == len(set(keys))
                    # Hold actual API responses, ignoring abort to exercise mode ABA.
                    page.evaluate("siteAudit.hold = true")
                    for mode, count in [("site", 1), ("smart", 2), ("site", 3)]:
                        page.locator(f'input[value="{mode}"]').check()
                        page.wait_for_function("n => siteAudit.pending.length === n", arg=count)
                    page.evaluate("siteAudit.pending[2]()")
                    check_site(QUERY)
                    page.evaluate("siteAudit.pending[1](); siteAudit.pending[0]()")
                    page.evaluate("() => new Promise(r => requestAnimationFrame(r))")
                    check_site(QUERY)
                    assert not errors, errors
                finally:
                    browser.close()
                    assert not browser.is_connected()
    print("PASS synthetic cache→API→Chromium: ordered rows/duplicates, safe text/URLs, "
          "unavailable caches, 803 smart labels/SKU prices/terms, mode ABA; cache unchanged; "
          "zero genuine website observations. Browser/server closed.")


if __name__ == "__main__" and "--browser" in sys.argv:
    browser_check()
