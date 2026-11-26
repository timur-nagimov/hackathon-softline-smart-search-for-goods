"""Genuine HTTP recovery boundaries; --browser adds optional Chromium interaction.

Run: uv run --offline --no-sync --with playwright python tests/test_audit_web_errors.py --browser
Transport delays and failures are synthetic; successful bodies are actual API responses.
"""

import hashlib
import json
import subprocess
import sys
from copy import deepcopy
from datetime import UTC, datetime
from time import monotonic

import pytest
from fastapi.testclient import TestClient
from test_variant_discount_selection import real_http

from search import project_path
from search.api import create_app
from search.feed import parse_feed

ASTRA = "group:121231"
QUERY = "astra linux на 2 года"


@pytest.fixture(scope="module")
def genuine():
    return parse_feed(project_path("tests/fixtures/feed_sample.xml"))


def test_a1_a2_rejection_does_not_poison_same_query_recovery(genuine):
    before = deepcopy(genuine)
    with TestClient(create_app(products=genuine)) as client:
        first = client.get("/search", params={"q": QUERY}).json()["results"][0]
        assert (first["product_key"], first["selected_sku"]) == (ASTRA, "482095")
        for params, expected in [
            ({"product_key": ASTRA, "sku": "197905", "q": QUERY}, 404),
            ({"product_key": ASTRA, "sku": "517995", "q": "x" * 2001}, 422),
        ]:
            response = client.get("/variant-badges", params=params)
            assert response.status_code == expected
            assert "detail" in response.json()
            recovered = client.get("/variant-badges", params={
                "product_key": ASTRA, "sku": "517995", "q": QUERY,
            })
            assert recovered.status_code == 200
            assert recovered.json()["constraint_status"] == {
                "duration_months": "conflict", "os": "match",
            }
            assert recovered.json()["badges"][0]["conditions"]["sku"] == "517995"
        assert client.get("/search", params={"q": QUERY}).json()["results"][0] == first
    assert genuine == before


def test_a1_a2_unavailable_site_differs_from_unknown_licence(genuine, tmp_path):
    with TestClient(create_app(products=genuine, baseline_dir=tmp_path)) as client:
        for _ in range(3):
            site = client.get("/search", params={"q": QUERY, "mode": "site"})
            assert site.status_code == 200
            assert site.json()["baseline"]["status"].startswith("unavailable_")
            assert site.json()["results"] == []
            smart = client.get("/search", params={"q": QUERY, "mode": "smart"})
            assert smart.status_code == 200
            assert smart.json()["results"][0]["selected_sku"] == "482095"
        result = client.get("/variant-badges", params={
            "product_key": "group:22268", "sku": "365879",
            "q": "КриптоПро CSP на 24 месяца для 7 пользователей",
        })
        assert result.status_code == 200
        assert result.json()["constraint_status"] == {
            "duration_months": "unknown", "users": "unknown",
        }
        assert result.json()["badges"] == []


# Abort is ignored deliberately: identity and serial protection must handle a
# dispatched reply that cannot be cancelled. No successful catalogue body is invented.
TRANSPORT = """(() => {
 const original = window.fetch;
 window.recovery = {calls: [], pending: []};
 window.fetch = async (url, options = {}) => {
   const parsed = new URL(url, location.href);
   const call = {path: parsed.pathname, params: Object.fromEntries(parsed.searchParams)};
   recovery.calls.push(call);
   const response = await original(url, {...options, signal: undefined});
   if (parsed.pathname !== '/variant-badges') return response;
   const body = await response.text();
   call.status = response.status; call.body = JSON.parse(body);
   return new Promise((resolve, reject) => recovery.pending.push({call,
     finish: (fault) => {
       call.fault = fault;
       if (fault === 'network') { reject(new TypeError('SYNTHETIC network failure')); return; }
       let status = response.status, delivered = body;
       if (fault === '503' || fault === '404') {
         status = Number(fault); delivered = '{"detail":"SYNTHETIC transport failure"}';
       }
       if (fault === 'json') delivered = '{SYNTHETIC invalid JSON';
       call.delivered_status = status; call.delivered_body = delivered;
       resolve(new Response(delivered, {status, headers: {'Content-Type': 'application/json'}}));
     }
   }));
 };
})();"""


def browser_check():
    from playwright.sync_api import expect, sync_playwright

    started = monotonic()
    evidence = {"revision": subprocess.check_output(
        ["git", "rev-parse", "HEAD"], text=True).strip(),
        "utc": datetime.now(UTC).isoformat(), "python": sys.version,
        "fixture_sha256": hashlib.sha256(project_path(
            "tests/fixtures/feed_sample.xml").read_bytes()).hexdigest(), "cases": []}
    evidence["asset_sha256"] = {name: hashlib.sha256(project_path(
        "web/" + name).read_bytes()).hexdigest() for name in ("index.html", "app.js", "style.css")}
    with real_http() as origin, sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        evidence["chromium"] = browser.version
        try:
            page = browser.new_page(viewport={"width": 1024, "height": 800})
            page.add_init_script(TRANSPORT)
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.route("**/*", lambda route: route.continue_()
                       if route.request.url.startswith(origin + "/") else route.abort())
            if "--remove-selection-guard" in sys.argv:
                # Explicit synthetic sensitivity control; never touches an on-disk asset.
                def altered_script(route):
                    response = route.fetch()
                    script = response.text()
                    guard = "serial !== selectionSerial || "
                    assert script.count(guard) == 1
                    route.fulfill(response=response, body=script.replace(guard, ""))

                page.route("**/app.js", altered_script)
            page.goto(origin)

            def settle():
                page.evaluate("() => new Promise(r => requestAnimationFrame("
                              "() => requestAnimationFrame(r)))")

            def search(query=QUERY, key=ASTRA):
                entry = page.locator("#query")
                entry.fill(query)
                with page.expect_response("**/search?*") as response:
                    entry.press("Enter")
                row = next(r for r in response.value.json()["results"] if r["product_key"] == key)
                card = page.locator(f'#results .card[data-product-key="{key}"]')
                expect(card).to_be_visible()
                return card, row

            def selected(card, row, sku):
                variant = next(v for v in row["variants"] if v["sku"] == sku)
                expect(card.locator(".parameters")).to_contain_text(f"SKU: {sku}")
                expect(card.locator(".product-link a")).to_have_attribute("href", variant["url"])
                amount = page.evaluate("n => new Intl.NumberFormat('ru-RU').format(n)",
                                       variant["price"])
                expect(card.locator(".price")).to_have_text(
                    amount + " ₽" if variant["price"] else "Цена по запросу")
                return variant

            def choose(card, row, sku):
                index = next(i for i, v in enumerate(row["variants"]) if v["sku"] == sku)
                pending = page.evaluate("recovery.pending.length")
                calls = page.evaluate(
                    "recovery.calls.filter(c => c.path === '/variant-badges').length")
                card.locator("select").select_option(str(index))
                selected(card, row, sku)
                if sku == row["selected_sku"]:
                    assert page.evaluate("recovery.pending.length") == pending
                    return None
                page.wait_for_function("n => recovery.pending.length === n + 1", arg=pending)
                assert page.evaluate(
                    "recovery.calls.filter(c => c.path === '/variant-badges').length") == calls + 1
                return pending

            def finish(index, fault=None):
                page.evaluate("x => recovery.pending[x[0]].finish(x[1])", [index, fault])
                settle()

            def absent(card):
                expect(card.locator(".badge:visible")).to_have_count(0)
                expect(card.locator(".sku-constraint")).to_have_count(0)
                expected = {
                    ASTRA: 'В словаре «astra linux» указывает на товар '
                           '«Astra Linux Special Edition».',
                    "group:22268": 'В словаре «крипто про csp» указывает на товар '
                                   '«Программа КриптоПро CSP 5.0».',
                }
                expect(card.locator(".reason").first).to_have_text(
                    expected[card.get_attribute("data-product-key")])

            def verified(card, status="conflict", badges=1):
                expect(card.locator('[data-constraint="duration_months"]')).to_have_attribute(
                    "data-status", status)
                expect(card.locator(".badge:visible")).to_have_count(badges)
                if badges:
                    expect(card.locator(".badge:visible")).to_contain_text("2026-11-25")
                    expect(card.locator(".badge:visible a")).to_have_attribute(
                        "href", card.locator(".product-link a").get_attribute("href"))

            def record(name, card, row, sku, expected):
                variant = selected(card, row, sku)
                evidence["cases"].append({"case": name,
                    "query": page.locator("#query").input_value(), "expected": expected,
                    "source_variant": variant,
                    "ranked": {k: row[k] for k in (
                        "product_key", "selected_sku", "price", "url", "explanation",
                        "constraint_status", "badges")},
                    "actual": {"sku": sku, "price": card.locator(".price").inner_text(),
                               "parameters": card.locator(".parameters").inner_text(),
                               "url": card.locator(".product-link a").get_attribute("href"),
                               "reasons": card.locator(".reason").all_text_contents(),
                               "badges": card.locator(".badge:visible").all_text_contents()}})

            # 1: Verified evidence, 503, restore ranked SKU, retry failed SKU.
            card, row = search()
            finish(choose(card, row, "517989"))
            verified(card)
            finish(choose(card, row, "517995"), "503")
            absent(card)
            record("verified then 503", card, row, "517995", "current SKU; no claims or badges")
            choose(card, row, row["selected_sku"])
            expect(card.locator(".reason").first).to_have_text(row["explanation"])
            finish(choose(card, row, "517995"))
            verified(card)
            record("restore and retry after 503", card, row, "517995", "conflict; own feed badge")

            # 2: Older success arrives after current selection failed.
            card, row = search()
            stale = choose(card, row, "517989")
            finish(choose(card, row, "517995"), "network")
            absent(card)
            finish(stale)
            absent(card)
            record("stale success after network error", card, row, "517995", "no stale evidence")

            # 3: Same query AND SKU again; identity alone cannot reject old success.
            card, row = search()
            stale = choose(card, row, "517989")
            choose(card, row, row["selected_sku"])
            finish(choose(card, row, "517989"), "404")
            finish(stale)
            absent(card)
            record("same SKU reselection after 404", card, row, "517989", "no older evidence")

            # 4: Parse failure, retry, then real suggestions replace removed cards.
            card, row = search()
            finish(choose(card, row, "517995"), "json")
            absent(card)
            record("invalid JSON", card, row, "517995", "no unverified evidence")
            stale = choose(card, row, "517989")
            page.locator("#query").fill("аст")
            expect(page.locator('#suggestions [role="option"]').first).to_be_visible()
            suggestions = page.locator("#suggestions").inner_text()
            finish(stale)
            expect(page.locator("#results .card")).to_have_count(0)
            assert page.locator("#suggestions").inner_text() == suggestions
            evidence["cases"].append({"case": "suggestions during retry", "query": "аст",
                "expected": "no card resurrection; suggestions retained",
                "actual": {"cards": 0, "suggestions": suggestions}})
            page.locator('#suggestions [role="option"]').filter(
                has_text="Astra Linux").first.click()
            expect(page.locator(f'#results .card[data-product-key="{ASTRA}"]')).to_be_visible()

            # 5: Missing genuine site evidence stays unavailable through toggles.
            for cycle in range(3):
                card, row = search()
                stale = choose(card, row, "517995")
                with page.expect_response("**/search?*") as site:
                    page.locator('[name="mode"][value="site"]').check()
                site_data = site.value.json()
                assert site_data["baseline"]["status"].startswith("unavailable_")
                expect(page.locator("#status")).to_contain_text("Выдача сайта недоступна")
                expect(page.locator("#results .card")).to_have_count(0)
                with page.expect_response("**/search?*"):
                    page.locator('[name="mode"][value="smart"]').check()
                card = page.locator(f'#results .card[data-product-key="{ASTRA}"]')
                expect(card).to_be_visible()
                finish(stale)
                selected(card, row, row["selected_sku"])
                expect(card.locator(".reason").first).to_have_text(row["explanation"])
                expect(card.locator(".sku-constraint")).to_have_count(0)
                record(f"site/smart cycle {cycle + 1}", card, row, row["selected_sku"],
                       "ranked selection/reason restored; stale conflict suppressed")
                evidence["cases"][-1]["site_response"] = site_data

            # 6: Failed request recovers to valid but unknown licence evidence.
            card, row = search("КриптоПро CSP на 24 месяца для 7 пользователей", "group:22268")
            finish(choose(card, row, "197905"), "503")
            absent(card)
            finish(choose(card, row, "365879"))
            verified(card, status="unknown", badges=0)
            expect(card.locator('[data-constraint="users"]')).to_have_attribute(
                "data-status", "unknown")
            record("503 to valid unknown", card, row, "365879", "unknown duration/users; no badge")
            assert not errors, errors
            evidence["requests"] = page.evaluate("recovery.calls")
            evidence["javascript_errors"] = errors
        finally:
            browser.close()
            assert not browser.is_connected()
    evidence["cleanup"] = "Chromium disconnected; real_http server closed and thread joined"
    assert hashlib.sha256(project_path("tests/fixtures/feed_sample.xml").read_bytes()).hexdigest() \
        == evidence["fixture_sha256"]
    evidence["seconds"] = round(monotonic() - started, 3)
    print(json.dumps(evidence, ensure_ascii=False, indent=2))


if __name__ == "__main__" and "--browser" in sys.argv:
    browser_check()
