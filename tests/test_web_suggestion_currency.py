"""Synthetic currency API → checkout UI regression; --browser uses existing Playwright.

No foreign-currency offer is claimed to exist in the genuine feed. Browser routing
executes the actual FastAPI app, including its assets, without a listening server.
Only malformed-label controls alter responses, explicitly at the test boundary.
"""

import sys
from copy import deepcopy
from urllib.parse import urlsplit

import pytest
from fastapi.testclient import TestClient

from search.api import create_app
from search.models import Product, Variant

HOSTILE = '<img src=x onerror="window.currencyExecuted=1"><a href="javascript:alert(1)">USD</a>'
CONTROLS = [
    ("Dollar", "USD", 25, "25 USD"),
    ("Rouble", "RUR", 25, "25 ₽"),
    ("Ruble", "RUB", 25, "25 ₽"),
    ("Unknown", "USD", None, "Цена по запросу"),
    ("Euro", "EUR", 19.75, "19.75 EUR"),
    ("Markup", HOSTILE, 25, f"25 {HOSTILE}"),
]


def synthetic_products():
    return [
        Product(
            f"group:synthetic-{name}", f"Synthetic {name}", vendor="Synthetic vendor",
            variants=[Variant(
                f"synthetic-{name}", f"Synthetic {name}",
                f"https://example.invalid/{name}", price=amount,
                currency=currency, available=True,
            )],
            min_price=amount, available=True,
        )
        for name, currency, amount, _label in CONTROLS
    ]


@pytest.mark.parametrize(("name", "currency", "amount", "label"), CONTROLS)
def test_a1_a2_actual_api_preserves_synthetic_selected_money_and_identity(
    name, currency, amount, label,
):
    products = synthetic_products()
    before = deepcopy([p.to_dict() for p in products])
    with TestClient(create_app(products=products)) as client:
        query = f"Synthetic {name}"
        response = client.get("/suggest", params={"q": query})
        assert response.status_code == 200
        row = next(r for r in response.json()["products"] if r["name"] == query)
        assert row["price_label"] == label
        assert row["price"] == amount
        assert row["product_key"] == f"group:synthetic-{name}"
        assert row["url"] == f"https://example.invalid/{name}"
        card = next(r for r in client.get("/search", params={"q": query}).json()["results"]
                    if r["product_key"] == row["product_key"])
        variant = next(v for v in card["variants"] if v["sku"] == card["selected_sku"])
        assert (variant["price"], variant["currency"], variant["url"]) == (
            amount, currency, row["url"],
        )
    assert [p.to_dict() for p in products] == before


def browser_check():
    from playwright.sync_api import expect, sync_playwright

    with TestClient(create_app(products=synthetic_products())) as client, sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            page = browser.new_page()
            errors, calls = [], []
            page.on("pageerror", lambda error: errors.append(str(error)))
            overrides = {}

            def route_request(route):
                url = urlsplit(route.request.url)
                if url.netloc != "currency.test":
                    route.abort()
                    return
                path = url.path + (f"?{url.query}" if url.query else "")
                response = client.get(path)
                calls.append(path)
                if url.path == "/suggest" and overrides:
                    body = response.json()
                    for row in body["products"]:
                        row.update(overrides)
                    route.fulfill(status=response.status_code, json=body)
                else:
                    route.fulfill(status=response.status_code, body=response.content,
                                  content_type=response.headers.get("content-type", ""))

            page.route("**/*", route_request)
            page.goto("http://currency.test/")
            entry = page.locator("#query")
            popup = page.locator("#suggestions")
            products = popup.get_by_role("group", name="Продукты", exact=True)

            def show(query):
                entry.fill(query)
                expect(popup).to_be_visible()
                option = products.get_by_role("option").filter(has=page.locator("span"))
                return option.filter(has_text=query).first

            for name, _currency, _amount, label in CONTROLS:
                query = f"Synthetic {name}"
                option = show(query)
                expect(option.locator("small").first).to_have_text(label)
                # Product labels never become HTML, links or executable attributes.
                expect(option.locator("img, a, script, svg")).to_have_count(0)
                assert page.evaluate("window.currencyExecuted") is None
                if name == "Dollar":
                    # Navigate the actual grouped list to this exact product option.
                    entry.press("ArrowUp")
                    for _ in range(20):
                        if option.get_attribute("aria-selected") == "true":
                            break
                        entry.press("ArrowUp")
                    expect(option).to_have_attribute("aria-selected", "true")
                    entry.press("Enter")
                else:
                    option.click()
                card = page.locator(f'#results .card[data-product-key="group:synthetic-{name}"]')
                expect(card).to_be_visible()
                expect(entry).to_have_value(query)
                expect(card.locator(".product-link a")).to_have_attribute(
                    "href", f"https://example.invalid/{name}",
                )
                if name == "Dollar":
                    expect(card.locator(".price")).to_have_text("25 USD")
                expect(popup).to_be_hidden()

            # Labels are opaque text, including unexpected but well-typed strings.
            for label in (HOSTILE, "Unexpected label Ω", "0.000000123 USD"):
                overrides.update(price_label=label)
                option = show("Synthetic Dollar")
                expect(option.locator("small").first).to_have_text(label)
                expect(option.locator("img, a, script, svg")).to_have_count(0)
                entry.press("Escape")
                expect(popup).to_be_hidden()
            # Non-string/empty labels fall back to amount + explicit currency.
            for label in (None, "", "  ", {}, [], 17, False):
                overrides.update(price_label=label, currency="USD")
                option = show("Synthetic Dollar")
                expect(option.locator("small").first).to_have_text("25 USD")
                entry.press("Escape")
            overrides.update(price_label=None, price=None, currency="USD")
            option = show("Synthetic Dollar")
            expect(option.locator("small").first).to_have_text("Цена по запросу")
            entry.press("Escape")
            overrides.clear()

            # Hold actual API responses beyond abort to test stale serial guards.
            page.evaluate("""() => {
              const original = window.fetch;
              window.currencyPending = [];
              window.fetch = async (url, options = {}) => {
                const response = await original(url, {...options, signal: undefined});
                if (url.startsWith('/suggest?')) {
                  await new Promise(resolve => currencyPending.push(resolve));
                }
                return response;
              };
            }""")
            entry.fill("Synthetic Dollar")
            page.wait_for_function("currencyPending.length === 1")
            entry.fill("Synthetic Euro")
            page.wait_for_function("currencyPending.length === 2")
            page.evaluate("currencyPending[1]()")
            expect(products.get_by_role("option").first.locator("small").first).to_have_text(
                "19.75 EUR",
            )
            page.evaluate("currencyPending[0]()")
            # Drain the obsolete fetch's JSON/render callbacks before asserting.
            page.evaluate("() => new Promise(r => requestAnimationFrame(r))")
            expect(products.get_by_role("option").first.locator("small").first).to_have_text(
                "19.75 EUR",
            )
            # Modeled composition blocks keys, searches and interim suggestion work.
            before = len(calls)
            entry.dispatch_event("compositionstart")
            entry.evaluate("e => {e.value = 'Synthetic Dollar';}")
            entry.dispatch_event("input", {"isComposing": True})
            for key in ("ArrowDown", "Enter", "Escape"):
                entry.dispatch_event("keydown", {"key": key, "isComposing": True})
            page.wait_for_timeout(220)
            expect(popup).to_be_hidden()
            assert len(calls) == before
            entry.dispatch_event("compositionend")
            page.wait_for_function("currencyPending.length === 3")
            page.evaluate("currencyPending[2]()")
            expect(products.get_by_role("option").first.locator("small").first).to_have_text(
                "25 USD",
            )
            assert not errors, errors
            assert page.evaluate("window.currencyExecuted") is None
            print("PASS currency API→app.js, inert labels, keyboard/IME/stale; "
                  f"Chromium {browser.version}")
        finally:
            browser.close()


if __name__ == "__main__" and "--browser" in sys.argv:
    browser_check()
