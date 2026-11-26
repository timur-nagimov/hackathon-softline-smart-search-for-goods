"""Native licence option labels. Run with --browser for real Chromium keyboard selection."""

import re
import sys
from collections import Counter
from xml.etree import ElementTree

from fastapi.testclient import TestClient
from test_variant_discount_selection import TRANSPORT, real_http

from search import project_path
from search.api import create_app
from search.feed import parse_feed

QUERY = "Astra Linux Special Edition"
KEY = "group:121231"
AFFECTED = {"487941": (106100, "12 мес."), "487942": (162200, "24 мес."),
            "487943": (218300, "36 мес.")}
FIXTURE = project_path("tests/fixtures/feed_sample.xml")


def test_public_search_preserves_the_distinct_offers_behind_colliding_names():
    offers = [offer for offer in ElementTree.parse(FIXTURE).iter("offer")
              if offer.get("group_id") == "121231"]
    with TestClient(create_app(products=parse_feed(FIXTURE))) as client:
        response = client.get("/search", params={"q": QUERY})
        assert response.status_code == 200
        card = next(r for r in response.json()["results"] if r["product_key"] == KEY)
    variants = card["variants"]
    assert len(offers) == len(variants) == 803
    assert {v["sku"] for v in variants} == {offer.get("id") for offer in offers}
    by_sku = {v["sku"]: v for v in variants}
    assert len({by_sku[sku]["name"] for sku in AFFECTED}) == 1
    assert len({by_sku[sku]["url"] for sku in AFFECTED}) == 3
    for offer in offers:
        variant = by_sku[offer.get("id")]
        assert (variant["name"], variant["url"]) == (offer.findtext("name"), offer.findtext("url"))
        if variant["sku"] in AFFECTED:
            price, term = AFFECTED[variant["sku"]]
            assert float(offer.findtext("price")) == variant["price"] == price
            assert offer.findtext("param[@name='Срок техподдержки']") == term
            assert any(p["name"] == "Срок техподдержки" and p["value"] == term
                       for p in variant["params"])


def browser_check():
    from playwright.sync_api import expect, sync_playwright

    with real_http() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            page = browser.new_page()
            page.add_init_script(TRANSPORT)
            page.route("**/*", lambda route: route.continue_()
                       if route.request.url.startswith(origin + "/") else route.abort())
            page.goto(origin)

            def search():
                page.locator("#query").fill(QUERY)
                with page.expect_response("**/search?*") as received:
                    page.locator("#query").press("Enter")
                card = page.locator(f'#results .card[data-product-key="{KEY}"]')
                expect(card).to_be_visible()
                return card, received.value.json()

            card, payload = search()
            row = next(r for r in payload["results"] if r["product_key"] == KEY)
            variants = row["variants"]
            select = card.locator("select")
            expect(select.locator("option")).to_have_count(803)
            # Native option.label collapses HTML ASCII whitespace and ignores presentation markup.
            bases = [re.sub(r"[\t\n\f\r ]+", " ", v["name"]).strip(" ") or v["sku"]
                     for v in variants]
            counts = Counter(bases)
            expected = [f"SKU {v['sku']} · {base}" if counts[base] > 1 else base
                        for base, v in zip(bases, variants, strict=True)]
            options = select.evaluate("s => [...s.options].map(o => [o.value, o.label])")
            for i, (value, label) in enumerate(options):
                assert (value, label) == (str(i), expected[i]), (i, label, expected[i])
            assert [r["path"] for r in page.evaluate("variantAudit.calls")] == ["/search"]
            for sku in AFFECTED:
                idx = next(i for i, v in enumerate(variants) if v["sku"] == sku)
                option = select.get_by_role("option", name=expected[idx], exact=True,
                                            include_hidden=True)
                expect(option).to_have_count(1)
                expect(option).to_have_accessible_name(expected[idx])

            def check_sku(sku):
                idx = next(i for i, v in enumerate(variants) if v["sku"] == sku)
                variant = variants[idx]
                _, term = AFFECTED[sku]
                expect(select).to_have_value(str(idx))
                expect(card.locator(".parameters")).to_contain_text(f"SKU: {sku}")
                expect(card.locator(".parameters")).to_contain_text(f"Срок техподдержки: {term}")
                amount = page.evaluate("x => new Intl.NumberFormat('ru-RU').format(x)",
                                       variant["price"])
                expect(card.locator(".price")).to_have_text(f"{amount} ₽")
                expect(card.locator(".product-link a")).to_have_attribute("href", variant["url"])
                expect(card.locator(".sales-notes")).to_have_count(0)

            page.evaluate("variantAudit.hold = true")
            for count, sku in enumerate(AFFECTED, 1):
                index = next(i for i, v in enumerate(variants) if v["sku"] == sku)
                select.select_option(label=expected[index])
                check_sku(sku)
                page.wait_for_function("n => variantAudit.pending.length === n", arg=count)
            for i in reversed(range(3)):
                page.evaluate("i => variantAudit.pending[i].release()", i)
                page.evaluate("() => new Promise(r => requestAnimationFrame(r))")
                check_sku("487943")
            page.evaluate("variantAudit.hold = false")
            # The API orders variants commercially. The three examples need not be adjacent.
            target_index = next(i for i, v in enumerate(variants) if v["sku"] == "487942")
            select.select_option(str(target_index - 1))
            select.focus()
            # Native select type-ahead moves to the next visible label starting with S.
            select.press("s")
            check_sku("487942")

            # Explicit synthetic controls reuse the real HTTP response shape. SKU fallback
            # participates in collisions too. Literal markup and NBSP are meaningful text.
            definitions = [
                ("first", "Пакет <b>A</b>", "SKU first · Пакет <b>A</b>"),
                ("second", " Пакет\t<b>A</b>\n", "SKU second · Пакет <b>A</b>"),
                ("third", "Пакет <b>A</b>", "Пакет <b>A</b>"),
                ("empty", "", "empty"), ("whitespace", "\t ", "whitespace"),
                ("overlap", "", "SKU overlap · overlap"),
                ("named", "overlap", "SKU named · overlap"),
            ]
            row["variants"] = [
                {**variants[0], "sku": sku, "name": name, "price": None}
                for sku, name, _ in definitions
            ]
            row["selected_sku"] = "first"
            page.route("**/search?*", lambda route: route.fulfill(json=payload))
            card, _ = search()
            select = card.locator("select")
            expect(select.locator("option")).to_have_count(len(definitions))
            assert select.evaluate("s => [...s.options].map(o => o.label)") == [
                label for _, _, label in definitions]
            expect(select.locator("b")).to_have_count(0)
            select.select_option(label="SKU second · Пакет <b>A</b>")
            expect(card.locator(".price")).to_have_text("Цена по запросу")
            expect(card.locator(".parameters")).to_contain_text("SKU: second")
        finally:
            browser.close()
            assert not browser.is_connected()
    print("Chromium: 803 labels, keyboard selection, stale replies and synthetic controls passed")


if __name__ == "__main__" and "--browser" in sys.argv:
    browser_check()
