"""Real fixture API exclusions and explicitly synthetic recommendation/context controls.

One-shot browser entry: python tests/test_negation_assembled_response.py --browser
using an existing Playwright environment; no acquisition or lasting server.
"""

import os
import sys
from copy import deepcopy
from datetime import UTC, datetime

import pytest
import yaml
from fastapi.testclient import TestClient

from search import project_path
from search.api import create_app
from search.feed import parse_feed
from search.models import Product, Variant
from search.recommend import recommend

NOW = datetime(2026, 11, 27, 12, tzinfo=UTC)
ASTRA = "group:121231"
MICROSOFT_OFFICE = "group:391338"
KASPERSKY = "group:3761"
MYOFFICE = "group:344604"
R7 = "group:222227"
QUERIES = [
    "офис без Microsoft", "сервер, не антивирус",
    "астра линукс без Microsoft", "astra linxu без Microsoft",
    "astra linux не только Microsoft", "офис без НеизвестныйВендор",
    "КриптоПро CSP 5.0 на 2 года без Microsoft",
    "astra linux без МойОфис Стандартный 3",
]


@pytest.fixture(scope="module")
def genuine():
    return parse_feed(project_path("tests/fixtures/feed_sample.xml"))


def checked_cards(data, products):
    """Independent source oracle: selected SKU owns its actual price and URL."""
    catalog = {p.product_key: p for p in products}
    assert len({c["product_key"] for c in data["results"]}) >= 4
    for card in data["results"] + data["recommendations"]:
        product = catalog[card["product_key"]]
        variant = next(v for v in product.variants if v.sku == card["selected_sku"])
        assert (card["price"], card["url"]) == (variant.price, variant.url)
        assert "excluded_entities" not in card.get("constraint_status", {})
        if "relation" in card:
            assert card["source"].startswith("https://")
            assert card["date"] == "2026-11-26"
            assert not card["compatibility_badge_eligible"]
            assert not any("совместимость подтверждена" in b["label"].lower()
                           for b in card["badges"])


@pytest.mark.parametrize("query", QUERIES)
def test_a1_a2_real_api_exclusions_positive_controls_and_selected_source(genuine, query):
    with TestClient(create_app(products=genuine)) as client:
        response = client.get("/search", params={"q": query})
        assert response.status_code == 200
        data = response.json()
        checked_cards(data, genuine)
        cards = data["results"] + data["recommendations"]
        catalog = {p.product_key: p for p in genuine}
        constraints = data["understanding"]["constraints"]
        if "без Microsoft" in query:
            assert constraints["excluded_entities"][0]["kind"] == "vendor"
            assert all("microsoft" not in catalog[c["product_key"]].vendor.lower()
                       for c in cards)
        elif query == "сервер, не антивирус":
            assert constraints["excluded_entities"][0]["kind"] == "category"
            # Source category IDs, independently of the exclusion helper's selectors.
            antivirus = {p.product_key for p in genuine if "650" in p.category_ids}
            assert KASPERSKY in antivirus
            assert not antivirus.intersection(c["product_key"] for c in cards)
            assert all(c["product_type"] == "электроника" for c in data["results"][:4])
        elif query == "astra linux без МойОфис Стандартный 3":
            assert constraints["excluded_entities"][0]["kind"] == "product"
            assert MYOFFICE not in {c["product_key"] for c in cards}
        else:
            assert "excluded_entities" not in constraints
            if query.startswith("офис"):
                assert any("microsoft" in catalog[c["product_key"]].vendor.lower()
                           for c in cards)
        if query.startswith(("астра", "astra linxu")):
            assert data["results"][0]["product_key"] == ASTRA
            assert {MYOFFICE, R7} <= {c["product_key"] for c in data["recommendations"]}
            mechanism = "translit" if query.startswith("астра") else "typo"
            assert mechanism in data["understanding"]["mechanisms"]
        if query.startswith("КриптоПро"):
            assert constraints["version"] == "5.0" and constraints["duration_months"] == 24
            assert data["results"][0]["product_key"] == "group:22268"


def test_a2_direct_curated_targets_sources_and_absent_family_are_filtered(genuine):
    before = deepcopy(genuine)
    normal = recommend("astra linux", genuine, [ASTRA], now=NOW)
    negative = recommend("astra linux без МойОфис", genuine, [ASTRA], now=NOW)
    assert MYOFFICE in {c["product_key"] for c in normal}
    assert negative == [c for c in normal if c["product_key"] != MYOFFICE]
    assert recommend("офис без Microsoft", genuine, [MICROSOFT_OFFICE], now=NOW) == []
    assert recommend("FineReader без ContentReader PDF", genuine, [], now=NOW) == []
    assert recommend("FineReader", genuine, [], now=NOW)[0]["product_key"] == "group:433206"
    assert recommend("FineReader без НеизвестныйВендор", genuine, [], now=NOW) == []
    windows = recommend("Windows 11 Pro", genuine, ["group:286676"], now=NOW)
    assert KASPERSKY in {c["product_key"] for c in windows}
    no_antivirus = recommend("Windows 11 Pro не антивирус", genuine,
                             ["group:286676"], now=NOW)
    antivirus = {p.product_key for p in genuine if "650" in p.category_ids}
    assert no_antivirus == [c for c in windows if c["product_key"] not in antivirus]
    assert no_antivirus
    assert genuine == before


def test_a2_direct_implicit_identity_and_nonexclusive_controls(genuine):
    # Full sourced product name resolves without caller-provided matched keys.
    name = next(p.name for p in genuine if p.product_key == ASTRA)
    normal = recommend(name, genuine, [], now=NOW)
    assert normal
    assert recommend(name + " без МойОфис", genuine, [], now=NOW) == [
        c for c in normal if c["product_key"] != MYOFFICE]
    for suffix in (" не только МойОфис", " not only МойОфис", " без Несуществующий"):
        assert recommend(name + suffix, genuine, [ASTRA], now=NOW) == normal


def test_a1_a2_synthetic_context_cannot_reintroduce_source_excluded_cards(genuine):
    app = create_app(products=genuine)
    with TestClient(app) as client:
        engine = app.state.search
        all_cards = engine("офис", genuine, limit=len(genuine))["results"]
        preferred = [c for c in all_cards if c["product_key"] == MICROSOFT_OFFICE]
        preferred += [c for c in all_cards if c["product_key"] == KASPERSKY]
        assert len(preferred) == 2

        def synthetic_profile(query, *args, **kwargs):
            data = engine(query, *args, **kwargs)
            # Synthetic preference layer, deliberately trying both assembly surfaces.
            data["results"] += deepcopy(preferred)
            data["recommendations"] = deepcopy(preferred)
            return data

        app.state.search = synthetic_profile
        for query, forbidden, retained in [
            ("офис без Microsoft", MICROSOFT_OFFICE, KASPERSKY),
            ("сервер, не антивирус", KASPERSKY, MICROSOFT_OFFICE),
            ("офис не только Microsoft", None, MICROSOFT_OFFICE),
            ("офис без Microsoft", MICROSOFT_OFFICE, KASPERSKY),
        ]:
            data = client.get("/search", params={"q": query}).json()
            for field in ("results", "recommendations"):
                keys = {c["product_key"] for c in data[field]}
                assert forbidden not in keys and retained in keys
            assert len({c["product_key"] for c in data["results"]}) >= 4


def test_a2_variant_endpoint_applies_cached_and_direct_query_exclusions(genuine):
    office = next(p for p in genuine if p.product_key == MICROSOFT_OFFICE)
    astra = next(p for p in genuine if p.product_key == ASTRA)
    query = "astra linux на 2 года без Microsoft"
    with TestClient(create_app(products=genuine)) as client:
        for warm in (False, True):
            if warm:
                assert client.get("/search", params={"q": query}).status_code == 200
            denied = client.get("/variant-badges", params={
                "product_key": office.product_key, "sku": office.variants[0].sku, "q": query})
            assert denied.status_code == 404
            allowed = client.get("/variant-badges", params={
                "product_key": astra.product_key, "sku": astra.variants[0].sku, "q": query})
            assert allowed.status_code == 200
            assert set(allowed.json()["constraint_status"]) == {"os", "duration_months"}
        assert client.get("/variant-badges", params={
            "product_key": office.product_key, "sku": office.variants[0].sku}).status_code == 200


def synthetic_products():
    """Labelled synthetic source and variants, with independent source observations."""
    return [Product(
        f"synthetic:{i}", name, vendor=vendor, available=available,
        category_ids=["synthetic-tools"], category_path=["Synthetic tools"],
        raw_fields={"catalog_date": "2026-11-26"}, variants=[Variant(
            str(i), name, f"https://example.org/{i}", price=100+i, available=available,
            params=[{"name": "Срок действия", "value": "24 мес.", "unit": None}],
        )],
    ) for i, (name, vendor, available) in enumerate([
        ("Quartz Editor", "Eastwind Labs", False),
        ("Violet Editor", "Southwind Labs", True),
        ("Amber Archive", "Eastwind Labs", True),
        ("Indigo Tools", "Northwind Labs", True),
        ("Silver Writer", "Northwind Labs", True),
    ])]


def test_a1_a2_synthetic_category_fallback_and_purchase_terms(tmp_path):
    products = synthetic_products()
    products[2].variants.append(Variant(
        "cheap-short", "Amber Archive", "https://example.org/cheap-short", price=1,
        available=True, params=[{"name": "Срок действия", "value": "12 мес.", "unit": None}],
    ))
    (tmp_path / "relations.yaml").write_text(yaml.safe_dump({"entries": []}))
    baseline = recommend("Quartz Editor на 2 года", products, ["synthetic:0"], tmp_path, now=NOW)
    query = "Quartz Editor на 2 года without Southwind Labs"
    cards = recommend(query, products, ["synthetic:0"], tmp_path, now=NOW)
    assert len(baseline) == 4 and len(cards) == 3
    assert cards == [c for c in baseline if c["product_key"] != "synthetic:1"]
    for card in cards:
        assert card["constraint_status"] == {"duration_months": "match"}
        assert card["date"] == "2026-11-26"
        assert card["provenance"]["catalog_observations"]["target"]["sku"] == card["selected_sku"]
        if card["product_key"] == "synthetic:2":
            assert (card["selected_sku"], card["price"], card["url"]) == (
                "2", 102, "https://example.org/2")
    with TestClient(create_app(products=products, knowledge_dir=tmp_path)) as client:
        data = client.get("/search", params={"q": query}).json()
        assert len(data["results"]) == 4
        assert "synthetic:1" not in {c["product_key"] for c in data["results"]}
        assert {c["product_key"] for c in data["recommendations"]} == {
            "synthetic:2", "synthetic:3", "synthetic:4"}


@pytest.mark.parametrize("relation,status", [
    ("complements", "task_template"), ("alternative", "functional_alternative"),
])
def test_a2_synthetic_curated_vendor_filter_retains_other_upsell(tmp_path, relation, status):
    products = synthetic_products()
    rows = [{
        "id": f"synthetic-{target}", "source": "synthetic:0", "target": f"synthetic:{target}",
        "direction": "source_to_target", "type": relation,
        "reason": "SYNTHETIC business task", "caveat": "SYNTHETIC check required",
        "source_url": "https://example.org/synthetic-evidence", "verified_on": "2026-11-26",
        "verified_by": "SYNTHETIC test", "evidence_status": status,
    } for target in (1, 2)]
    (tmp_path / "relations.yaml").write_text(yaml.safe_dump({"entries": rows}))
    normal = recommend("Quartz Editor", products, ["synthetic:0"], tmp_path, now=NOW)
    excluded = recommend("Quartz Editor without Southwind Labs", products,
                         ["synthetic:0"], tmp_path, now=NOW)
    assert {c["product_key"] for c in normal} == {
        "synthetic:1", "synthetic:2", "synthetic:3", "synthetic:4"}
    assert excluded == [c for c in normal if c["product_key"] != "synthetic:1"]
    assert next(c for c in excluded if c["product_key"] == "synthetic:2")["relation"] == relation


def browser_check():
    """Genuine fixture → actual API → checkout app.js DOM, with no JSON rewriting."""
    from playwright.sync_api import expect, sync_playwright
    from test_web_site_observations import real_http

    products = parse_feed(project_path("tests/fixtures/feed_sample.xml"))
    app = create_app(products=products)
    with TestClient(app) as client, real_http(client) as origin:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(
                headless=True, executable_path=os.environ.get("AUDIT_CHROMIUM_EXECUTABLE"))
            try:
                page = browser.new_page()
                errors, requests = [], []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.on("request", lambda request: requests.append(request.url))
                page.route("**/*", lambda route: route.continue_()
                           if route.request.url.startswith(origin + "/") else route.abort())
                page.goto(origin)
                for query in QUERIES + [QUERIES[0]]:
                    page.locator("#query").fill(query)
                    with page.expect_response("**/search?*") as received:
                        page.locator("#query").press("Enter")
                    data = received.value.json()
                    checked_cards(data, products)
                    expect(page.locator("#status")).to_contain_text(query)
                    expected = list(dict.fromkeys(c["product_key"] for c in
                                                 data["results"] + data["recommendations"]))
                    expect(page.locator(".card[data-product-key]")).to_have_count(len(expected))
                    assert set(page.locator(".card[data-product-key]").evaluate_all(
                        "nodes => nodes.map(n => n.dataset.productKey)")) == set(expected)
                    text = page.locator("#understanding").inner_text()
                    assert "excluded_entities" not in text and "product_keys" not in text
                    assert "[object Object]" not in text and "unavailable_identity" not in text
                    exclusions = data["understanding"]["constraints"].get("excluded_entities", [])
                    expect(page.locator(".query-exclusions")).to_have_count(1 if exclusions else 0)
                    for exclusion in exclusions:
                        assert exclusion["matched"] in text
                        label = {"vendor": "вендор", "category": "категория",
                                 "product": "продукт"}[exclusion["kind"]]
                        assert f"Исключено по запросу: {label} —" in text
                    if query.startswith("КриптоПро"):
                        assert "Версия: 5.0" in text and "Срок, мес.: 24" in text
                    for card in data["results"]:
                        node = page.locator(f'.card[data-product-key="{card["product_key"]}"]')
                        assert node.locator(".product-link a").get_attribute("href") == card["url"]
                # Real assembled engine responses with a labelled synthetic preference layer.
                engine = app.state.search
                all_cards = engine("офис", products, limit=len(products))["results"]
                preferred = [c for c in all_cards
                             if c["product_key"] in {MICROSOFT_OFFICE, KASPERSKY}]
                assert len(preferred) == 2

                def synthetic_profile(query, *args, **kwargs):
                    data = engine(query, *args, **kwargs)
                    data["results"] += deepcopy(preferred)
                    data["recommendations"] = deepcopy(preferred)
                    return data

                app.state.search = synthetic_profile
                contexts = [
                    ("офис без Microsoft", MICROSOFT_OFFICE, KASPERSKY),
                    ("сервер, не антивирус", KASPERSKY, MICROSOFT_OFFICE),
                    ("офис не только Microsoft", None, MICROSOFT_OFFICE),
                    ("офис без Microsoft", MICROSOFT_OFFICE, KASPERSKY),
                ]
                for query, forbidden, retained in contexts:
                    page.locator("#query").fill(query)
                    with page.expect_response("**/search?*") as received:
                        page.locator("#query").press("Enter")
                    data = received.value.json()
                    expect(page.locator("#status")).to_contain_text(query)
                    expected = {c["product_key"] for c in
                                data["results"] + data["recommendations"]}
                    expect(page.locator(".card[data-product-key]")).to_have_count(len(expected))
                    keys = set(page.locator(".card[data-product-key]").evaluate_all(
                        "nodes => nodes.map(n => n.dataset.productKey)"))
                    assert keys == expected and forbidden not in keys and retained in keys
                assert not errors, errors
                searches = sum("/search?" in url for url in requests)
                assert searches == len(QUERIES) + 1 + len(contexts)
                assert not any("/variant-badges?" in url for url in requests)
            finally:
                browser.close()
    print("PASS: genuine fixture API → DOM exclusions/constraints/interleaving; all closed")


if __name__ == "__main__":
    if sys.argv[1:] == ["--browser"]:
        browser_check()
    else:
        raise SystemExit("Use pytest or --browser")
