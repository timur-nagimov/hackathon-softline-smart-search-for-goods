"""Selected SKU sale terms. Run this file with --browser for the offline Chromium replay."""

import sys
from xml.etree import ElementTree

import pytest
from fastapi.testclient import TestClient
from test_variant_discount_selection import TRANSPORT, real_http

from search import project_path
from search.api import create_app
from search.feed import parse_feed

FIXTURE = project_path("tests/fixtures/feed_sample.xml")
XSP = "Kaspersky Security for xSP"
READER = "ContentReader PDF 15 Business"
SMALL_OFFICE = "Kaspersky Small Office Security"
CONTROLS = [
    (XSP, "group:3655", "3574", "Кол-во от 100 до 149 шт."),
    (READER, "group:205525", "324024", "Кол-во от 3 до 10 шт."),
    (SMALL_OFFICE, "group:3761", "503657", "Кол-во от 20 до 24 шт."),
    (SMALL_OFFICE, "group:3761", "503656", "Кол-во от 15 до 19 шт."),
    (SMALL_OFFICE, "group:3761", "248972", None),
]


@pytest.fixture(scope="module")
def client_and_offers():
    offers = {row.get("id"): row for row in ElementTree.parse(FIXTURE).iter("offer")}
    with TestClient(create_app(products=parse_feed(FIXTURE))) as client:
        yield client, offers


@pytest.mark.parametrize(("query", "key", "sku", "expected"), CONTROLS)
def test_public_card_binds_terms_and_price_to_raw_sku(client_and_offers, query, key, sku, expected):
    client, offers = client_and_offers
    offer = offers[sku]
    raw = [node.text for node in offer.findall("sales_notes")]
    assert [note.strip() for note in raw] == ([expected] if expected else [])
    response = client.get("/search", params={"q": query})
    assert response.status_code == 200
    card = next(item for item in response.json()["results"] if item["product_key"] == key)
    if query in (XSP, READER):
        assert card["selected_sku"] == sku
    variant = next(item for item in card["variants"] if item["sku"] == sku)
    assert variant["raw_fields"]["fields"].get("sales_notes", []) == raw
    assert variant["price"] == float(offer.findtext("price"))
    assert variant["url"] == offer.findtext("url")


def browser_check():
    from playwright.sync_api import expect, sync_playwright

    with real_http() as origin, sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            page = browser.new_page(viewport={"width": 390, "height": 844})
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.add_init_script(TRANSPORT)
            page.route("**/*", lambda route: route.continue_()
                       if route.request.url.startswith(origin + "/") else route.abort())
            page.goto(origin)
            entry = page.locator("#query")

            def search(query, key):
                entry.fill(query)
                with page.expect_response("**/search?*") as received:
                    entry.press("Enter")
                rows = received.value.json()["results"]
                card = page.locator(f'#results .card[data-product-key="{key}"]')
                expect(card).to_be_visible()
                return card, next(row for row in rows if row["product_key"] == key)

            def choose(card, row, sku):
                index = next(i for i, v in enumerate(row["variants"]) if v["sku"] == sku)
                card.locator("select").select_option(str(index))

            def inspect(card, row, sku, notes):
                variant = next(v for v in row["variants"] if v["sku"] == sku)
                expect(card.locator(".parameters")).to_contain_text(f"SKU: {sku}")
                expect(card.locator(".product-link a")).to_have_attribute("href", variant["url"])
                amount = page.evaluate("n => new Intl.NumberFormat('ru-RU').format(n)",
                                       variant["price"])
                expect(card.locator(".price")).to_have_text(f"{amount} ₽")
                if notes:
                    block = card.locator(".price + .sales-notes")
                    expect(block).to_be_visible()
                    expect(block).to_contain_text("Условия продажи")
                    raw = variant["raw_fields"]["fields"]["sales_notes"]
                    source = [s for s in raw if isinstance(s, str) and s.strip() in notes]
                    assert [s.strip() for s in source] == notes
                    assert block.locator("li").all_text_contents() == source
                    expect(block.locator("a, b, img, script, .badge")).to_have_count(0)
                else:
                    expect(card.locator(".sales-notes")).to_have_count(0)

            for query, key, sku, note in CONTROLS[:2]:
                card, row = search(query, key)
                inspect(card, row, sku, [note])

            # Keep three real responses suspended through another choice, then release in reverse.
            card, row = search(SMALL_OFFICE, "group:3761")
            page.evaluate("variantAudit.hold = true")
            for count, (_, _, sku, note) in enumerate(CONTROLS[2:], 1):
                choose(card, row, sku)
                inspect(card, row, sku, [note] if note else [])
                page.wait_for_function("count => variantAudit.pending.length === count", arg=count)
            for i in reversed(range(3)):
                page.evaluate("i => variantAudit.pending[i].release()", i)
                page.evaluate("() => new Promise(r => requestAnimationFrame(r))")
                inspect(card, row, "248972", [])
            page.evaluate("variantAudit.hold = false")
            choose(card, row, "503657")
            inspect(card, row, "503657", ["Кол-во от 20 до 24 шт."])

            # DOM composition events model an IME edit; Enter submits only after its commit.
            before = page.evaluate("variantAudit.calls.filter(x => x.path === '/search').length")
            entry.focus()
            entry.dispatch_event("compositionstart")
            entry.fill(READER)
            entry.press("Enter")
            expect(page.locator("#results .sales-notes")).to_have_count(0)
            searches = page.evaluate("variantAudit.calls.filter(x => x.path === '/search').length")
            assert searches == before
            entry.dispatch_event("compositionend", {"data": READER})
            with page.expect_response("**/search?*") as received:
                entry.press("Enter")
            payload = received.value.json()
            row = next(r for r in payload["results"] if r["product_key"] == "group:205525")
            card = page.locator('#results .card[data-product-key="group:205525"]')
            inspect(card, row, "324024", ["Кол-во от 3 до 10 шт."])

            # Synthetic display controls extend a genuine card without changing the fixture.
            selected = next(v for v in row["variants"] if v["sku"] == row["selected_sku"])
            fields = selected["raw_fields"]["fields"]
            repeated = "Поставка <b>партиями</b>\nпо заявке"
            text = [repeated, "Поле <script>пример</script> не указано в первом счёте", repeated]
            placeholders = [" ", "-", "—", "–", "n/a", "НЕ ОПРЕДЕЛЕНА", "не указано",
                            "Не определено", "не определен", "ДРУГОЕ ИЛИ ОТСУТСТВУЕТ"]
            fields["sales_notes"] = [*placeholders, None, {"text": "ignore"}, *text]
            page.route("**/search?*", lambda route: route.fulfill(json=payload))
            card, row = search(READER, "group:205525")
            inspect(card, row, "324024", text)
            fields["sales_notes"] = placeholders
            card, row = search(READER, "group:205525")
            inspect(card, row, "324024", [])
            assert not errors, errors
        finally:
            browser.close()
            assert not browser.is_connected()
    print("Chromium: selected-SKU sales notes, switchback, response ordering and IME passed")


if __name__ == "__main__" and "--browser" in sys.argv:
    browser_check()
