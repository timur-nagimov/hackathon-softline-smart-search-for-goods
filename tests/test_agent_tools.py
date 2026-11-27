"""Agent entry points use genuine committed feed products and core evidence."""

import json
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
from time import perf_counter

import pytest
import yaml
from fastapi.testclient import TestClient

from search.agent.contracts import ToolCall
from search.agent.tools import CatalogTools, vendor_matches
from search.api import create_app
from search.badges import load_badges
from search.build import build_index
from search.feed import parse_feed
from search.models import Product
from search.normalize import lemmas
from search.rank import _select_variants, search
from search.recommend import recommend


@pytest.fixture(scope="module")
def products():
    return parse_feed(Path(__file__).parent / "fixtures/feed_sample.xml")


@pytest.fixture
def tools(products):
    return CatalogTools(products)


def test_search_vendor_exclusion_and_call_trace(tools):
    unfiltered = tools.search_catalog("антивирус")
    filters = {"vendors_exclude": ["kAsPeRsKy"]}
    filtered = tools.search_catalog("антивирус", filters)
    assert any(tools.vendor_matches(c["vendor"], "Kaspersky") for c in unfiltered)
    assert filtered
    assert not any(tools.vendor_matches(c["vendor"], "Kaspersky") for c in filtered)
    for card in unfiltered + filtered:
        assert {"product_key", "title", "vendor", "vendor_url", "category", "kind",
                "min_price", "in_stock", "score", "section", "reason"} <= card.keys()
        assert card["section"] and card["reason"]
    assert [c.tool for c in tools.calls] == ["search_catalog", "search_catalog"]
    assert [c.result_count for c in tools.calls] == [len(unfiltered), len(filtered)]
    assert all(isinstance(c, ToolCall) and c.latency_ms >= 0 for c in tools.calls)
    filters["vendors_exclude"].clear()
    assert tools.calls[1].args["filters"] == {"vendors_exclude": ["kAsPeRsKy"]}
    json.dumps([c.to_dict() for c in tools.calls], allow_nan=False)


@pytest.mark.parametrize("requested", ["Kaspersky", "каспер", "Лаборатория Касперского"])
def test_vendor_inclusion_is_canonical_and_complete(tools, requested):
    cards = tools.search_catalog("антивирус", {"vendors_include": [requested]}, limit=2)
    assert len(cards) == 2
    assert all(tools.vendor_matches(c["vendor"], "Kaspersky") for c in cards)
    assert tools.vendor_matches("Лаборатория Касперского", requested)


def test_public_vendor_helper_is_grounded_and_has_no_trace(tools):
    assert vendor_matches("Программы и лицензии Microsoft Corporation", "microsoft")
    assert vendor_matches("Unknown Vendor", "UNKNOWN vendor")
    assert not vendor_matches("Unknown Vendor", "Vendor")
    assert not vendor_matches("Unknown Vendor", "Unknown",
                              vendor_url="https://example.test/unknown/")
    assert not vendor_matches("Unknown Vendor", "Kaspersky",
                              vendor_url="https://example.test/kaspersky/")
    assert vendor_matches("Лаборатория Касперского", "Kaspersky",
                          vendor_url="https://store.softline.ru/kaspersky/")
    assert not vendor_matches("Лаборатория Касперского", "Dr.Web",
                              vendor_url="https://example.test/dr-web/")
    assert tools.calls == []


@pytest.mark.parametrize("vendor,alias", [
    ("Лаборатория Касперского", "Kaspersky"), ("Доктор Веб", "Dr.Web"),
])
def test_url_free_bilingual_vendor_pairs_are_exact(vendor, alias):
    assert vendor_matches(vendor, alias)
    assert vendor_matches(alias, vendor)
    assert not vendor_matches(vendor + " Consulting", alias)
    assert not vendor_matches("Another " + alias, vendor)
    assert not vendor_matches(vendor, alias + " Partner")


def test_vendor_alias_provenance_binds_real_catalogue_rows(products):
    root = Path(__file__).resolve().parents[1]
    data = yaml.safe_load((root / "knowledge/agent_vendor_aliases.yaml").read_text())
    assert data["schema_version"] == 1 and len(data["entries"]) == 2
    catalog = {p.product_key: p for p in products}
    for row in data["entries"]:
        product = catalog[row["product_key"]]
        assert row["source_url"] == product.vendor_url
        assert row["target"] == "vendor:" + product.vendor
        assert row["catalog_date"] == product.raw_fields["catalog_date"]
        assert row["catalog_reference"] == "tests/fixtures/feed_sample.xml"
        assert row["sku"] in {v.sku for v in product.variants}
        assert row["source"].casefold() in product.name.casefold()
        assert row["verified_on"] and row["verified_by"] and row["scope"]
        assert row["direction"] == "source_to_target"
        assert row["evidence_status"] == "catalog_documented"
        for form in row.get("morphological_forms", []):
            assert lemmas(form) in lemmas(product.vendor).split()


@pytest.mark.parametrize("missing", [
    "source_url", "verified_on", "verified_by", "catalog_date", "catalog_reference", "sku",
])
def test_incomplete_vendor_alias_evidence_cannot_establish_equivalence(tmp_path, missing):
    source = Path(__file__).resolve().parents[1] / "knowledge/agent_vendor_aliases.yaml"
    data = yaml.safe_load(source.read_text())
    for row in data["entries"]:
        row.pop(missing)
    (tmp_path / "agent_vendor_aliases.yaml").write_text(yaml.safe_dump(data))
    assert not vendor_matches("Лаборатория Касперского", "Kaspersky", knowledge_dir=tmp_path)
    assert not vendor_matches("Доктор Веб", "Dr.Web", knowledge_dir=tmp_path)


def test_missing_alias_file_and_false_url_do_not_invent_vendors(tmp_path):
    assert not vendor_matches("Лаборатория Касперского", "Kaspersky",
                              knowledge_dir=tmp_path,
                              vendor_url="https://example.test/kaspersky/")
    assert vendor_matches("Acme Corporation", "Acme", knowledge_dir=tmp_path)


@pytest.mark.parametrize("kind,source_type", [
    ("software", "софт"), ("hardware", "электроника"), ("service", "услуга"),
])
def test_kind_filter_and_limit(tools, kind, source_type):
    cards = tools.search_catalog("сервер", {"kind": kind}, limit=3)
    expected = search("сервер", [p for p in tools.products if p.product_type == source_type],
                      limit=3)["results"]
    assert [c["product_key"] for c in cards] == [
        c["product_key"] for c in expected if c["relevant"]
    ][:3]
    assert all(c["relevant"] for c in cards)
    assert all(c["kind"] == kind for c in cards)
    assert all(tools.catalog[c["product_key"]].product_type == source_type for c in cards)


def test_category_filters_accept_ids_or_complete_path_names(tools):
    for category in ("1033", "Программное обеспечение для резервного копирования"):
        cards = tools.search_catalog("кибер бэкап", {"category": category}, limit=3)
        assert cards
        assert all(category.casefold() in [x.casefold() for x in (
            *c["category"], *c["category_ids"],
        )] for c in cards)
    assert tools.search_catalog("антивирус", {"category": "does not exist"}) == []


def test_retrieval_order_and_index_path_match_core(products, tmp_path):
    index = tmp_path / "index"
    build_index(Path(__file__).parent / "fixtures/feed_sample.xml", index)
    tools = CatalogTools(products, index_dir=index)
    expected = search("крипто про csp 5.0", products, index_dir=index, limit=4)["results"]
    actual = tools.search_catalog("крипто про csp 5.0", limit=4)
    assert [c["product_key"] for c in actual] == [c["product_key"] for c in expected]
    assert [c["score"] for c in actual] == [c["score"] for c in expected]
    assert [c["reason"] for c in actual] == [c["explanation"] for c in expected]


def test_get_product_preserves_variants_and_owns_response(tools):
    product = tools.catalog["group:3761"]
    card = tools.get_product(product.product_key)
    assert card["title"] == product.name and card["vendor"] == product.vendor
    assert card["category_path"] == product.category_path
    assert card["description"] == product.description[:1000]
    assert len(card["variants"]) == len(product.variants)
    for actual, variant in zip(card["variants"], product.variants, strict=True):
        assert actual == {"sku": variant.sku, "price": variant.price,
                          "currency": variant.currency, "url": variant.url,
                          "params": variant.params}
    card["variants"][0]["params"].clear()
    assert tools.get_product(product.product_key)["variants"][0]["params"] == (
        product.variants[0].params
    )


def test_duration_selection_equals_real_search_endpoint(products, tools):
    with TestClient(create_app(products=products)) as client:
        response = client.get("/search", params={
            "q": "Kaspersky Small Office Security на 12 месяцев",
        })
        assert response.status_code == 200
        card = next(c for c in response.json()["results"] if c["product_key"] == "group:3761")
    selected = tools.select_sku("group:3761", {"duration_months": 12})
    assert selected["checks"] == {"duration_months": "match"}
    assert selected["sku"] == card["selected_sku"]
    assert selected["price"] == card["price"]
    assert selected["url"] == card["url"]
    variant = next(v for v in tools.catalog["group:3761"].variants if v.sku == selected["sku"])
    assert selected["currency"] == variant.currency


@pytest.mark.parametrize("constraints", [
    {"version": "5.0"}, {"version": "4.0"}, {"edition": "enterprise"},
    {"duration_months": 24, "users": 10, "license_type": "renewal"},
    {"os": "Astra Linux", "devices": 5},
    {"unknown_requirement": "anything", "users": None},
])
def test_selected_evidence_reuses_core_and_keeps_unknowns(tools, constraints):
    core = {k: v for k, v in constraints.items() if v is not None}
    if isinstance(core.get("os"), str):
        core["os"] = [core["os"]]
    expected, status = _select_variants(tools.catalog["group:22268"], core)
    actual = tools.select_sku("group:22268", constraints)
    assert actual["sku"] == expected[0].sku
    assert actual["checks"] == status
    assert actual["price"] == expected[0].price and actual["url"] == expected[0].url


@pytest.mark.parametrize("currency,price,budget,expected", [
    ("RUB", 500, 500, "match"), ("RUR", 500, 501, "match"),
    ("RUR", 500, 499, "conflict"), ("USD", 500, 1000, "unknown"),
    ("RUB", None, 1000, "unknown"),
])
def test_budget_uses_only_chosen_sku_known_ruble_price(products, currency, price, budget, expected):
    # Labeled synthetic price/currency perturbation of a real fixture SKU.
    product = deepcopy(next(p for p in products if p.product_key == "group:3761"))
    variant = deepcopy(product.variants[0])
    variant.currency, variant.price = currency, price
    product.variants = [variant]
    actual = CatalogTools([product]).select_sku(product.product_key, {"budget_rub": budget})
    assert actual["checks"] == {"budget_rub": expected}
    assert actual["sku"] == variant.sku and actual["price"] == price
    assert actual["currency"] == currency and actual["url"] == variant.url


def test_recommendation_tools_match_core_evidence_and_badges(tools):
    analogs = tools.find_analogs("group:391338")
    assert {"group:344604", "group:222227"} <= {c["product_key"] for c in analogs}
    complements = tools.cross_sell(["group:121231", "group:121231"], limit=3)
    assert len(complements) == 3
    core = {c["product_key"]: c for c in recommend("", tools.products, ["group:121231"])}
    for card in analogs + complements:
        assert card["reason"] and card["source"] and card["date"]
        assert card["product_key"] in tools.catalog
        assert card["relation"] in {"alternative", "complements", "compatible_with"}
    for card in complements:
        assert card["badges"] == core[card["product_key"]]["badges"]
        assert card["reason"] == core[card["product_key"]]["explanation"]
        product = tools.catalog[card["product_key"]]
        variant = next(v for v in product.variants if v.sku == card["selected_sku"])
        assert card["badges"] == load_badges(product, variant)
    json.dumps([analogs, complements], allow_nan=False)


def test_knowledge_successor_and_alternative_are_directed(products, tmp_path):
    # Synthetic knowledge edges between real fixture products exercise resolution,
    # without changing or asserting new relations in the committed knowledge.
    rows = [{
        "type": relation, "source": "Microsoft Office 2024 для дома и бизнеса",
        "target": target, "direction": "source_to_target",
        "source_url": "https://example.test/synthetic-relation", "verified_on": "2020-01-01",
        "verified_by": "synthetic test", "evidence_status": "synthetic",
        "scope": "Synthetic candidate; check suitability.", "note": "No equivalence asserted.",
    } for relation, target in [("successor", "family:МойОфис Стандартный"),
                               ("alternative", "group:222227")]]
    (tmp_path / "aliases.yaml").write_text(yaml.safe_dump({"schema_version": 1, "entries": rows}))
    tools = CatalogTools(products, knowledge_dir=tmp_path)
    cards = tools.find_analogs("group:391338")
    assert {"group:344604", "group:222227"} <= {c["product_key"] for c in cards}
    assert {c["relation"] for c in cards} == {"successor", "alternative"}
    assert tools.find_analogs("group:344604") == []
    assert tools.find_analogs("group:391338", limit=1) == cards[:1]


def test_empty_unknown_and_all_calls_json_serialize(tools):
    results = [tools.search_catalog("антивирус", limit=0), tools.get_product("missing"),
               tools.select_sku("missing", {"version": "9", "budget_rub": 1}),
               tools.find_analogs("missing"), tools.cross_sell(["missing"])]
    assert results[0:2] == [[], {}]
    assert results[2]["sku"] is None
    assert results[2]["checks"] == {"version": "unknown", "budget_rub": "unknown"}
    assert results[3:] == [[], []]
    assert [c.tool for c in tools.calls] == [
        "search_catalog", "get_product", "select_sku", "find_analogs", "cross_sell",
    ]
    assert [c.result_count for c in tools.calls] == [0, 0, 0, 0, 0]
    json.dumps({"results": results, "calls": [c.to_dict() for c in tools.calls]}, allow_nan=False)
    assert tools.cross_sell([], limit=0) == []
    assert tools.find_analogs("group:391338", limit=0) == []


def test_no_variants_and_unknown_constraints(products):
    product = Product.from_dict({**products[0].to_dict(), "variants": []})
    result = CatalogTools([product]).select_sku(product.product_key, {"duration_months": 12})
    assert result["sku"] is None and result["price"] is None
    assert result["checks"] == {"duration_months": "unknown"}


def test_every_successful_tool_result_json_serializes(tools):
    results = [tools.search_catalog("антивирус", limit=2), tools.get_product("group:3761"),
               tools.select_sku("group:3761", {"duration_months": 12}),
               tools.find_analogs("group:391338"), tools.cross_sell(["group:121231"])]
    json.dumps(results, allow_nan=False)
    assert [c.result_count for c in tools.calls] == [2, 1, 1, len(results[3]), len(results[4])]


def test_cross_sell_preserves_eligible_feed_badge_and_hides_invalid_discount(products):
    # Synthetic commercial conditions on a real linked fixture product.
    snapshot = deepcopy(products)
    target = next(p for p in snapshot if p.product_key == "group:344604")
    target.variants = [target.variants[0]]
    variant = target.variants[0]
    variant.price, variant.oldprice, variant.available = 500, 1000, True
    target.raw_fields["catalog_date"] = "2020-01-01 00:00"
    tools = CatalogTools(snapshot)
    card = next(c for c in tools.cross_sell(["group:121231"])
                if c["product_key"] == target.product_key)
    assert card["badges"]
    assert card["badges"] == load_badges(target, variant)
    assert card["badges"][0]["conditions"]["sku"] == variant.sku
    assert card["badges"][0]["date"] == "2020-01-01"
    variant.oldprice = 400
    card = next(c for c in tools.cross_sell(["group:121231"])
                if c["product_key"] == target.product_key)
    assert card["badges"] == []


def test_failed_tool_call_still_records_attempt(tools, monkeypatch):
    def fail(*args, **kwargs):
        raise RuntimeError("synthetic core failure")

    monkeypatch.setattr("search.agent.tools.search", fail)
    with pytest.raises(RuntimeError, match="synthetic core failure"):
        tools.search_catalog("unseen query")
    assert len(tools.calls) == 1
    assert tools.calls[0].tool == "search_catalog"
    assert tools.calls[0].result_count == 0
    assert tools.calls[0].latency_ms >= 0


@pytest.mark.parametrize("product_key", ["group:3761", "group:286676"])
@pytest.mark.parametrize("os", ["Windows", "windows", "WINDOWS", "Windows 11", "Windows 11 Pro"])
def test_free_string_os_matches_search_endpoint(products, tools, product_key, os):
    product = tools.catalog[product_key]
    with TestClient(create_app(products=products)) as client:
        response = client.get("/search", params={"q": product.name + " для " + os})
        assert response.status_code == 200
        card = next(c for c in response.json()["results"] if c["product_key"] == product_key)
    selected = tools.select_sku(product_key, {"os": os})
    assert selected["checks"] == {"os": "match"}
    assert card["constraint_status"]["os"] == "match"
    assert selected["sku"] == card["selected_sku"]
    assert selected["price"] == card["price"] and selected["url"] == card["url"]


@pytest.mark.parametrize("raw,canonical", [
    ("астра линукс", ["Astra Linux"]), ("LINUX", ["Linux"]),
    ("Android 13", ["Android"]), ("Mac OS Sequoia", ["macOS"]),
    (["windows 11", "LINUX"], ["Windows", "Linux"]),
])
def test_os_values_use_core_canonical_platform_evidence(tools, raw, canonical):
    variants, status = _select_variants(tools.catalog["group:3761"], {"os": canonical})
    result = tools.select_sku("group:3761", {"os": raw})
    assert result["checks"] == status
    assert result["sku"] == variants[0].sku


@pytest.mark.parametrize("edition", ["Special Edition", "SPECIAL EDITION", "special", "Special"])
def test_edition_label_and_case_reuse_core_parser(tools, edition):
    variants, status = _select_variants(tools.catalog["group:121231"],
                                        {"edition": "special edition"})
    result = tools.select_sku("group:121231", {"edition": edition})
    assert status == {"edition": "match"}
    assert result["checks"] == status
    assert result["sku"] == variants[0].sku


@pytest.mark.parametrize("constraints", [
    {"os": "MartianOS"}, {"os": ["Windows", "MartianOS"]}, {"edition": "SE"},
])
def test_unrecognized_os_or_edition_remains_unknown(tools, constraints):
    result = tools.select_sku("group:121231", constraints)
    assert result["checks"] == {key: "unknown" for key in constraints}
    assert result["sku"] is not None


@pytest.mark.parametrize("filters", [None, {"vendors_exclude": ["Kaspersky"]}])
def test_real_size_synthetic_catalogue_bounds_serialization(products, filters, monkeypatch):
    # Explicitly synthetic scale control: fixture x36, 12,528 unique groups.
    # This is a regression guard, not a production-feed latency measurement.
    large = [replace(p, product_key=f"{p.product_key}:synthetic:{i}")
             for i in range(36) for p in products]
    assert len(large) >= 12000
    tools = CatalogTools(large)
    limits = []

    def bounded_search(*args, **kwargs):
        limits.append(kwargs["limit"])
        return search(*args, **kwargs)

    monkeypatch.setattr("search.agent.tools.search", bounded_search)
    started = perf_counter()
    cards = tools.search_catalog("антивирус", filters, limit=20)
    elapsed = perf_counter() - started
    assert len(cards) == 20
    assert limits[0] == (40 if filters else 20)
    assert sum(limits) < len(large) // 10
    assert elapsed < 4
    if filters:
        assert all(not tools.vendor_matches(c["vendor"], "Kaspersky") for c in cards)


def test_filtered_retrieval_expands_only_as_needed(tools, monkeypatch):
    limits = []

    def bounded_search(*args, **kwargs):
        limits.append(kwargs["limit"])
        return search(*args, **kwargs)

    monkeypatch.setattr("search.agent.tools.search", bounded_search)
    cards = tools.search_catalog("антивирус", {"vendors_include": ["Dr.Web"]}, limit=3)
    expected = [c for c in search("антивирус", tools.products, limit=len(tools.products))["results"]
                if tools.vendor_matches(c["vendor"], "Dr.Web")][:3]
    assert [c["product_key"] for c in cards] == [c["product_key"] for c in expected]
    assert all(c["relevant"] for c in cards)
    assert limits == [6]  # One bounded ranking pass; no expanding global prefix.


@pytest.mark.parametrize("vendor", ["касперский", "Касперский", "КАСПЕРСКИЙ"])
def test_catalogue_grounded_vendor_inflection_excludes_kaspersky(tools, vendor):
    assert tools.vendor_matches("Лаборатория Касперского", vendor)
    assert not tools.vendor_matches("Независимый Касперский Консалтинг", vendor)
    assert tools.search_catalog("антивирус", {"vendors_exclude": [vendor]})
    assert all(not tools.vendor_matches(c["vendor"], "Kaspersky") for c in
               tools.search_catalog("антивирус", {"vendors_exclude": [vendor]}))


def test_knowledge_source_families_resolve_catalogue_names(products, tmp_path):
    row = {
        "type": "successor", "source": "family:Microsoft Office",
        "target": "family:МойОфис Стандартный", "direction": "source_to_target",
        "source_url": "https://example.test/synthetic-successor", "verified_on": "2020-01-01",
        "verified_by": "synthetic test", "evidence_status": "synthetic",
        "scope": "Synthetic relation; check platform and edition.", "note": "Not equivalence.",
    }
    path = tmp_path / "aliases.yaml"
    path.write_text(yaml.safe_dump({"schema_version": 1, "entries": [row]}))
    tools = CatalogTools(products, knowledge_dir=tmp_path)
    cards = tools.find_analogs("group:391338")
    assert {c["product_key"] for c in cards} == {"group:344604", "group:414853"}
    assert cards[0]["provenance"] == row
    assert cards[0]["scope"] in cards[0]["reason"]
    assert tools.find_analogs("group:344604") == []


def test_core_padding_retains_explicit_relevance_flag(tools):
    cards = tools.search_catalog("qzxvplm123", limit=4)
    assert len(cards) == 4
    assert all(c["relevant"] is False and "Популярное" in c["section"] for c in cards)
