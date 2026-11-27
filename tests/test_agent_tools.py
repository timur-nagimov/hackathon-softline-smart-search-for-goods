"""Agent entry points use genuine committed feed products and core evidence."""

import json
from copy import deepcopy
from pathlib import Path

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
    assert not vendor_matches("Unknown Vendor", "Kaspersky",
                              vendor_url="https://example.test/kaspersky/")
    assert vendor_matches("Лаборатория Касперского", "Kaspersky",
                          vendor_url="https://store.softline.ru/kaspersky/")
    assert not vendor_matches("Лаборатория Касперского", "Dr.Web",
                              vendor_url="https://example.test/dr-web/")
    assert tools.calls == []


@pytest.mark.parametrize("kind,source_type", [
    ("software", "софт"), ("hardware", "электроника"), ("service", "услуга"),
])
def test_kind_filter_and_limit(tools, kind, source_type):
    cards = tools.search_catalog("сервер", {"kind": kind}, limit=3)
    assert len(cards) == min(3, sum(p.product_type == source_type for p in tools.products))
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
    assert [c.result_count for c in tools.calls] == [0, 0, 1, 0, 0]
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
