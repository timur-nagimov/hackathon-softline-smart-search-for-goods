"""Selected-SKU discounts through the real API and one-shot browser entry point."""

import json
import sys
import threading
from contextlib import contextmanager
from copy import deepcopy
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from fastapi.testclient import TestClient

from search import project_path
from search.api import create_app
from search.feed import parse_feed
from search.models import Product, Variant


@pytest.fixture(scope="module")
def genuine_products():
    return parse_feed(project_path("tests/fixtures/feed_sample.xml"))


def discount(client, product_key, sku):
    return client.get("/variant-badges", params={"product_key": product_key, "sku": sku})


def test_a1_genuine_astra_selection_has_own_discount(genuine_products):
    product = next(p for p in genuine_products if p.product_key == "group:121231")
    with TestClient(create_app(products=genuine_products)) as client:
        card = client.get("/search", params={"q": "astra linux"}).json()["results"][0]
        assert card["selected_sku"] == "517991"
        for sku in ("517991", "517989", "517995", "482091", "517991"):
            variant = next(v for v in product.variants if v.sku == sku)
            response = discount(client, product.product_key, sku)
            assert response.status_code == 200
            data = response.json()
            assert data["product_key"] == product.product_key and data["sku"] == sku
            if sku == "482091":
                assert data["badges"] == []
                continue
            badge, = data["badges"]
            assert badge["evidence_status"] == "feed" and badge["sku"] == sku
            assert badge["source"] == variant.url and badge["date"] == "2026-11-25"
            assert badge["conditions"] == {
                "sku": sku, "price": variant.price, "oldprice": variant.oldprice,
            }
            assert variant.oldprice > variant.price > 0


@pytest.mark.parametrize("damage", [
    "unavailable", "missing-price", "zero", "negative", "bool", "nan", "infinite",
    "invalid-oldprice", "equal-oldprice", "missing-date", "invalid-date", "future-date",
    "invalid-url",
])
def test_a2_ineligible_sku_has_no_selection_evidence(damage):
    # Synthetic malformed catalogue controls: assignments intentionally bypass model validation.
    variant = Variant("synthetic-sku", "Synthetic licence", "https://example.org/sku",
                      price=40, oldprice=70, available=True)
    product = Product("group:synthetic", "Synthetic product", variants=[variant],
                      raw_fields={"catalog_date": "2026-11-25"})
    if damage == "unavailable":
        variant.available = False
    elif damage in {"missing-price", "zero", "negative", "bool", "nan", "infinite"}:
        variant.price = {"missing-price": None, "zero": 0, "negative": -1, "bool": True,
                         "nan": float("nan"), "infinite": float("inf")}[damage]
    elif damage == "invalid-oldprice":
        variant.oldprice = "70"
    elif damage == "equal-oldprice":
        variant.oldprice = variant.price
    elif damage.endswith("date"):
        product.raw_fields["catalog_date"] = {
            "missing-date": None, "invalid-date": "2026-02-30", "future-date": "2099-01-01",
        }[damage]
    else:
        variant.url = "javascript:alert(1)"
    with TestClient(create_app(products=[product])) as client:
        response = discount(client, product.product_key, variant.sku)
        assert response.status_code == 200
        assert response.json()["badges"] == []


def test_a2_unknown_and_cross_product_skus_are_rejected(genuine_products):
    with TestClient(create_app(products=genuine_products)) as client:
        for key, sku in [("group:missing", "517991"), ("group:121231", "missing"),
                         ("group:165034", "517991")]:
            assert discount(client, key, sku).status_code == 404
        assert client.get("/variant-badges").status_code == 422
        assert discount(client, "x" * 2001, "517991").status_code == 422


def test_a2_selection_is_bounded_and_response_isolated(genuine_products, monkeypatch):
    with TestClient(create_app(products=genuine_products)) as client:
        before = deepcopy(client.app.state.by_key["group:121231"].to_dict())

        def forbidden(*args, **kwargs):
            raise AssertionError("Selection must not search or read external observations")

        monkeypatch.setattr(client.app.state, "search", forbidden)
        monkeypatch.setattr("search.badges.read_observations", forbidden)
        data = discount(client, "group:121231", "517989").json()
        data["badges"][0]["conditions"]["sku"] = "foreign"
        again = discount(client, "group:121231", "517989").json()
        assert again["badges"][0]["conditions"]["sku"] == "517989"
        assert client.app.state.by_key["group:121231"].to_dict() == before


@contextmanager
def real_http():
    """Temporary loopback bridge to actual API/assets, never a live store request."""
    products = parse_feed(project_path("tests/fixtures/feed_sample.xml"))
    with TestClient(create_app(products=products)) as client:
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
  window.variantAudit = {calls: [], pending: [], hold: false};
  window.fetch = async (url, options = {}) => {
    const parsed = new URL(url, location.href);
    window.variantAudit.calls.push({path: parsed.pathname, sku: parsed.searchParams.get('sku')});
    // Deliberately ignore abort in this test transport to prove serial protection.
    const response = await original(url, {...options, signal: undefined});
    if (parsed.pathname === '/variant-badges' && window.variantAudit.hold) {
      await response.clone().text();
      return new Promise(resolve => window.variantAudit.pending.push({
        sku: parsed.searchParams.get('sku'), release: () => resolve(response)
      }));
    }
    return response;
  };
})();"""


def browser_check():
    """Run with project uv --with playwright; all browsers/HTTP threads close."""
    from playwright.sync_api import expect, sync_playwright

    observations = []
    with real_http() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        try:
            for width in (1280, 360):
                page = browser.new_page(viewport={"width": width, "height": 800})
                page.add_init_script(TRANSPORT)
                errors = []
                page.on("pageerror", lambda error, rows=errors: rows.append(str(error)))
                page.route("**/*", lambda route: route.continue_()
                           if route.request.url.startswith(origin + "/") else route.abort())
                try:
                    page.goto(origin)

                    def search(query, page=page):
                        page.locator("#query").fill(query)
                        with page.expect_response("**/search?*") as received:
                            page.locator("#query").press("Enter")
                        data = received.value.json()
                        expect(page.locator("#results .card").first).to_have_attribute(
                            "data-product-key", "group:121231")
                        return data["results"][0]

                    card_data = search("astra linux")
                    card = page.locator('#results .card[data-product-key="group:121231"]')
                    select = card.locator("select")
                    variants = card_data["variants"]
                    selection = {"variants": variants}

                    def choose(sku, select=select, selection=selection):
                        index = next(i for i, v in enumerate(selection["variants"])
                                     if v["sku"] == sku)
                        select.select_option(str(index))

                    def assert_sku(sku, discounted=True, page=page, card=card, selection=selection):
                        variant = next(v for v in selection["variants"] if v["sku"] == sku)
                        expect(card.locator(".parameters")).to_contain_text(f"SKU: {sku}")
                        expect(card.locator(".product-link a")).to_have_attribute(
                            "href", variant["url"])
                        formatted = page.evaluate(
                            "v => new Intl.NumberFormat('ru-RU').format(v)", variant["price"])
                        expect(card.locator(".price")).to_have_text(formatted + " ₽")
                        badges = card.locator(".badge:visible")
                        expect(badges).to_have_count(1 if discounted else 0)
                        if discounted:
                            expect(badges.locator(".evidence a")).to_have_attribute(
                                "href", variant["url"])
                            expect(badges).to_contain_text("2026-11-25")
                            delta = page.evaluate(
                                "v => new Intl.NumberFormat('ru-RU').format(v)",
                                variant["oldprice"] - variant["price"])
                            expect(badges.locator(".saving")).to_contain_text(
                                f"Экономия: {delta} ₽")

                    # No evidence fan-out while rendering hundreds of variants.
                    assert not page.evaluate(
                        "variantAudit.calls.some(c => c.path === '/variant-badges')")
                    assert_sku("517991")
                    for sku in ("517989", "517995", "482091", "517991"):
                        choose(sku)
                        assert_sku(sku, sku != "482091")
                    calls = page.evaluate("variantAudit.calls")
                    assert [c["sku"] for c in calls if c["path"] == "/variant-badges"] == [
                        "517989", "517995", "482091"]
                    assert len([c for c in calls if c["path"] == "/search"]) == 1

                    # A genuine constrained query initially selects an undiscounted SKU.
                    card_data = search("astra linux на 2 года")
                    selection["variants"] = card_data["variants"]
                    original = card_data["selected_sku"]
                    assert original == "482095" and not card_data["badges"]
                    choose("517995")
                    assert_sku("517995")
                    choose(original)
                    assert_sku(original, False)

                    # Release real API replies in reverse order, ignoring cancellation.
                    page.evaluate("variantAudit.hold = true")
                    choose("517989")
                    page.wait_for_function("variantAudit.pending.length === 1")
                    expect(card.locator(".badge:visible")).to_have_count(0)
                    choose("517995")
                    page.wait_for_function("variantAudit.pending.length === 2")
                    page.evaluate("variantAudit.pending[1].release()")
                    assert_sku("517995")
                    page.evaluate("variantAudit.pending[0].release()")
                    page.evaluate("() => new Promise(r => requestAnimationFrame(r))")
                    assert_sku("517995")
                    choose("517989")
                    page.wait_for_function("variantAudit.pending.length === 3")
                    choose(original)
                    page.evaluate("variantAudit.pending[2].release()")
                    page.evaluate("() => new Promise(r => requestAnimationFrame(r))")
                    assert_sku(original, False)

                    # A response for a removed card cannot change a subsequent search.
                    choose("517989")
                    page.wait_for_function("variantAudit.pending.length === 4")
                    page.evaluate("variantAudit.hold = false")
                    card_data = search("astra linux")
                    selection["variants"] = card_data["variants"]
                    page.evaluate("variantAudit.pending[3].release()")
                    assert_sku("517991")

                    # Failure and a mismatched identity must leave no foreign claim.
                    page.route("**/variant-badges?*", lambda route: route.fulfill(
                        status=503, body="unavailable"))
                    with page.expect_response("**/variant-badges?*"):
                        choose("517989")
                    expect(card.locator(".badge:visible")).to_have_count(0)
                    page.unroute("**/variant-badges?*")
                    choose("517991")
                    response = page.request.get(origin + "/variant-badges", params={
                        "product_key": "group:121231", "sku": "517995"}).json()
                    page.route("**/variant-badges?*",
                               lambda route, _request, data=response: route.fulfill(json=data))
                    with page.expect_response("**/variant-badges?*"):
                        choose("517989")
                    page.evaluate("() => new Promise(r => requestAnimationFrame(r))")
                    expect(card.locator(".badge:visible")).to_have_count(0)
                    page.unroute("**/variant-badges?*")

                    # Explicit synthetic display-only controls for other badge types:
                    # no claim that these fabricated external observations are verified.
                    data = page.request.get(origin + "/search?q=astra%20linux").json()
                    first = data["results"][0]
                    labels = ["SYNTHETIC promo", "SYNTHETIC competitor", "SYNTHETIC compatibility"]
                    for label, kind in zip(labels, ["dated_snapshot", "dated_comparison",
                                                   "compatible_with"], strict=True):
                        first["badges"].append({
                            "label": label, "evidence_status": kind,
                            "source": "https://example.invalid/synthetic", "date": "2026-11-25",
                            "conditions": {"sku": first["selected_sku"]},
                        })
                    page.route("**/search?*",
                               lambda route, _request, data=data: route.fulfill(json=data))
                    search("astra linux")
                    expect(card.locator(".badge:visible")).to_have_count(4)
                    choose("517989")
                    assert_sku("517989")
                    for label in labels:
                        expect(card.locator(".badge").filter(has_text=label)).to_be_hidden()
                    choose("517991")
                    expect(card.locator(".badge:visible")).to_have_count(4)
                    assert not errors, errors
                    assert page.evaluate("document.documentElement.scrollWidth") == width
                    observations.append({"width": width, "transitions": "passed",
                                         "race_failure_identity_guards": "passed"})
                finally:
                    page.close()
        finally:
            browser.close()
            assert not browser.is_connected()
    print(json.dumps({"browser": browser.version, "observations": observations,
                      "cleanup": "browser and real API HTTP bridge closed"}))


if __name__ == "__main__" and "--browser" in sys.argv:
    browser_check()
