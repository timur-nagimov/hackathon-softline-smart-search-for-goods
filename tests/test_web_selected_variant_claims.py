"""Selected licence claims through FastAPI; run --browser for the one-shot Chromium audit."""

import sys
from copy import deepcopy
from urllib.parse import parse_qs, urlsplit

import pytest
from fastapi.testclient import TestClient
from test_variant_discount_selection import TRANSPORT, real_http

from search import project_path
from search.api import create_app
from search.feed import parse_feed
from search.models import Product, Variant

CSP = "КриптоПро CSP версии 5"
CSP_KEY = "group:22268"
MATCH_REASON = "Версия SKU соответствует запрошенной основной версии «5»."
ASTRA = "astra linux на 2 года"
ASTRA_KEY = "group:121231"


@pytest.fixture(scope="module")
def genuine():
    return parse_feed(project_path("tests/fixtures/feed_sample.xml"))


def selection(client, key, sku, query):
    response = client.get("/variant-badges", params={"product_key": key, "sku": sku, "q": query})
    assert response.status_code == 200
    data = response.json()
    assert (data["product_key"], data["sku"], data["query"]) == (key, sku, query)
    return data


def test_genuine_version_change_and_return(genuine, monkeypatch):
    product = next(row for row in genuine if row.product_key == CSP_KEY)
    variants = {row.sku: row for row in product.variants}
    with TestClient(create_app(products=genuine)) as client:
        response = client.get("/search", params={"q": CSP})
        assert response.status_code == 200
        card = response.json()["results"][0]
        assert (card["product_key"], card["selected_sku"]) == (CSP_KEY, "411620")
        assert MATCH_REASON in card["explanation"]
        assert card["constraint_status"] == {"version": "match"}
        assert (card["price"], card["url"]) == (variants["411620"].price, variants["411620"].url)
        assert any(p["name"] == "Тип лицензии" and p["value"] == "Полная версия"
                   for p in variants["411620"].params)
        assert "4.0" in variants["197905"].name and "5.0" in variants["197894"].name
        before = deepcopy(product)

        def unexpected_search(*args, **kwargs):
            pytest.fail("a warm selection attempted another full search or query interpretation")

        monkeypatch.setattr(client.app.state, "search", unexpected_search)
        monkeypatch.setattr("search.understand.understand", unexpected_search)
        for sku, status in [("197894", "match"), ("197905", "conflict"), ("197894", "match")]:
            data = selection(client, CSP_KEY, sku, CSP)
            assert data["constraint_status"] == {"version": status}
            legacy = client.get("/variant-badges", params={"product_key": CSP_KEY, "sku": sku})
            assert legacy.json() == {"product_key": CSP_KEY, "sku": sku, "badges": data["badges"]}
        assert product == before


def test_term_capacity_and_contradictory_selected_evidence():
    # Synthetic licence family. Only the selected variant's ordered parameters prove suitability.
    variants = []
    for sku, months, users in [
        ("fits", ["18 мес."], ["7"]), ("short", ["12 мес."], ["3"]),
        ("unstated", [], []), ("contradicts-itself", ["18 мес.", "12 мес."], ["3", "8"]),
    ]:
        params = [
            {"name": name, "value": value, "unit": None}
            for name, values in [("Срок действия", months), ("К-во пользователей до", users)]
            for value in values
        ]
        variants.append(Variant(sku, "Orchid Atlas", f"https://example.org/{sku}", price=19,
                                available=True, params=params))
    product = Product("synthetic:atlas", "Orchid Atlas", available=True, variants=variants)
    foreign = Product("synthetic:other", "Other", variants=[
        Variant("foreign", "Other", "https://example.org/other")])
    query = "Orchid Atlas на 18 месяцев для 7 пользователей"
    with TestClient(create_app(products=[product, foreign])) as client:
        # A directly requested selection must also work without a prior /search.
        for sku, status in [("short", "conflict"), ("fits", "match"), ("unstated", "unknown"),
                            ("contradicts-itself", "conflict")]:
            data = selection(client, product.product_key, sku, query)
            assert data["constraint_status"] == {"duration_months": status, "users": status}
        result = client.get("/search", params={"q": query}).json()
        assert result["understanding"]["constraints"] == {"duration_months": 18, "users": 7}
        assert result["results"][0]["selected_sku"] == "fits"
        wrong = client.get("/variant-badges", params={
            "product_key": product.product_key, "sku": "foreign", "q": query,
        })
        assert wrong.status_code == 404


def browser_check():
    """Use the actual application, real fixture and delayed genuine HTTP responses."""
    from playwright.sync_api import expect, sync_playwright

    with real_http() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        try:
            page = browser.new_page(viewport={"width": 1024, "height": 800})
            page.add_init_script(TRANSPORT)
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.route("**/*", lambda route: route.continue_()
                       if route.request.url.startswith(origin + "/") else route.abort())
            page.goto(origin)

            def search(query, key):
                entry = page.locator("#query")
                entry.fill(query)
                with page.expect_response("**/search?*") as received:
                    entry.press("Enter")
                card = page.locator(f'#results .card[data-product-key="{key}"]')
                expect(card).to_be_visible()
                return card, next(r for r in received.value.json()["results"]
                                  if r["product_key"] == key)

            def choose(card, original, sku):
                index = next(i for i, v in enumerate(original["variants"]) if v["sku"] == sku)
                card.locator("select").select_option(str(index))
                v = original["variants"][index]
                expect(card.locator(".parameters")).to_contain_text(f"SKU: {sku}")
                expect(card.locator(".product-link a")).to_have_attribute("href", v["url"])
                amount = page.evaluate("n => new Intl.NumberFormat('ru-RU').format(n)", v["price"])
                expect(card.locator(".price")).to_have_text(amount + " ₽")

            def release(index):
                page.wait_for_function(f"variantAudit.pending.length > {index}")
                page.evaluate(f"variantAudit.pending[{index}].release()")
                page.evaluate("() => new Promise(resolve => requestAnimationFrame(resolve))")

            csp, card_data = search(CSP, CSP_KEY)
            assert card_data["selected_sku"] == "197894"
            expect(csp).to_contain_text(MATCH_REASON)
            expect(page.locator("#understanding")).to_contain_text("Версия: 5")
            sources = page.locator("#understanding .evidence").all_text_contents()
            assert any("каталог" in source for source in sources)
            assert not page.evaluate("variantAudit.calls.some(c => c.path === '/variant-badges')")
            page.evaluate("variantAudit.hold = true")
            with page.expect_request("**/variant-badges?*") as selected:
                choose(csp, card_data, "197905")
            assert parse_qs(urlsplit(selected.value.url).query)["q"] == [CSP]
            expect(csp).not_to_contain_text(MATCH_REASON)
            expect(csp.locator(".sku-constraint")).to_have_count(0)
            release(0)
            version = csp.locator('.sku-constraint[data-constraint="version"]')
            expect(version).to_have_attribute("data-status", "conflict")
            expect(version).to_contain_text("не соответствует")
            expect(csp.locator(".reason").first).not_to_have_text("")
            choose(csp, card_data, "197894")
            expect(csp).to_contain_text(card_data["explanation"])
            expect(csp.locator(".badge:visible")).to_have_count(len(card_data["badges"]))
            assert page.locator("#understanding .evidence").all_text_contents() == sources

            # Late answers after returning to the original SKU cannot replace its original reason.
            choose(csp, card_data, "197905")
            page.wait_for_function("variantAudit.pending.length === 2")
            choose(csp, card_data, "197894")
            release(1)
            expect(csp).to_contain_text(MATCH_REASON)
            expect(csp.locator('.sku-constraint[data-status="conflict"]')).to_have_count(0)

            # Two different cards and queries, with the older CSP reply forced to arrive last.
            choose(csp, card_data, "197905")
            page.wait_for_function("variantAudit.pending.length === 3")
            page.locator("#query").fill("Astra")
            expect(page.locator("#results .card")).to_have_count(0)
            astra, new_data = search(ASTRA, ASTRA_KEY)
            assert new_data["selected_sku"] == "482095"
            choose(astra, new_data, "517995")
            release(3)
            duration = astra.locator('.sku-constraint[data-constraint="duration_months"]')
            expect(duration).to_have_attribute("data-status", "conflict")
            expect(astra.locator(".badge:visible")).to_contain_text("2026-11-25")
            release(2)
            expect(duration).to_have_attribute("data-status", "conflict")
            expect(astra.locator('.sku-constraint[data-constraint="version"]')).to_have_count(0)
            expect(page.locator("#understanding")).to_contain_text("Срок, мес.: 24")
            choose(astra, new_data, "482095")
            expect(astra).to_contain_text(new_data["explanation"])
            assert len([c for c in page.evaluate("variantAudit.calls")
                        if c["path"] == "/variant-badges"]) == 4

            # Genuine products can support a known duration with no SKU-level seat evidence.
            page.evaluate("variantAudit.hold = false")
            query = "КриптоПро CSP на 24 месяца для 7 пользователей"
            csp, card_data = search(query, CSP_KEY)
            for sku, status in [("509628", "match"), ("365879", "unknown"), ("197905", "conflict")]:
                choose(csp, card_data, sku)
                expect(csp.locator('[data-constraint="duration_months"]')).to_have_attribute(
                    "data-status", status)
                users = csp.locator('[data-constraint="users"]')
                expect(users).to_have_attribute("data-status", "unknown")
                expect(users).to_contain_text("не подтверждено")
            # Two nonoriginal SKUs of the same product, with answers released in reverse order.
            page.evaluate("variantAudit.hold = true")
            choose(csp, card_data, "365879")
            page.wait_for_function("variantAudit.pending.length === 5")
            choose(csp, card_data, "509628")
            release(5)
            term = csp.locator('[data-constraint="duration_months"]')
            expect(term).to_have_attribute("data-status", "match")
            release(4)
            expect(term).to_have_attribute("data-status", "match")
            page.evaluate("variantAudit.hold = false")
            # A real response for the same SKU but a different query cannot certify this query.
            wrong = page.request.get(origin + "/variant-badges", params={
                "product_key": CSP_KEY, "sku": "365879", "q": "КриптоПро CSP версии 4",
            }).json()
            assert wrong["query"] != query
            page.route("**/variant-badges?*", lambda route: route.fulfill(json=wrong))
            with page.expect_response("**/variant-badges?*"):
                choose(csp, card_data, "365879")
            page.evaluate("() => new Promise(r => requestAnimationFrame(r))")
            expect(csp.locator(".sku-constraint")).to_have_count(0)
            assert not errors
        finally:
            browser.close()
    print(f"Chromium {browser.version}: CSP and Astra SKU changes and delayed replies passed")


if __name__ == "__main__" and "--browser" in sys.argv:
    browser_check()
