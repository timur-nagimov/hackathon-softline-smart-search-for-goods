"""Selective retrieval uses real fixture identities and never pads a shortage."""

import json
from copy import deepcopy
from pathlib import Path

import pytest

from search.agent.tools import CatalogTools
from search.build import build_index
from search.feed import parse_feed
from search.models import Product
from search.rank import search
from search.understand import _semantic_member

FEED = Path(__file__).parent / "fixtures/feed_sample.xml"


@pytest.fixture(scope="module")
def products():
    return parse_feed(FEED)


@pytest.fixture(scope="module")
def index(tmp_path_factory):
    directory = tmp_path_factory.mktemp("filtered-index") / "index"
    build_index(FEED, directory)
    return directory


@pytest.fixture(params=[False, True], ids=["memory", "fts"])
def tools(request, products, index):
    tools = CatalogTools(products, index_dir=index if request.param else None)
    tools.search_catalog("ноутбук", {"vendors_include": ["IRU"]}, limit=4)
    tools.calls.clear()
    return tools


@pytest.mark.parametrize("vendor,suffix", [
    ("IRU", "/491028-125344/"),
    ("Dell Technologies", "/pro14-5653-532884/"),
])
def test_a1_notebooks_return_only_the_requested_vendor_laptop(tools, vendor, suffix):
    filters = {"vendors_include": [vendor]}
    saved = deepcopy(filters)
    cards = tools.search_catalog("ноутбук", filters, limit=4)
    assert tools.calls[-1].latency_ms < 300
    assert isinstance(cards, list) and len(cards) == 1
    assert cards[0]["product_key"].endswith(suffix)
    assert cards[0]["relevant"] is True
    assert cards[0]["kind"] == "hardware"
    assert not any("68844" in card["product_key"] for card in cards)
    assert filters == saved
    call = tools.calls[-1]
    assert call.result_count == 1
    assert call.args["filters"] == filters
    assert call.args["shortage"]["requested"] == 4
    assert call.args["shortage"]["returned"] == 1
    assert call.args["shortage"]["note"]
    json.dumps(call.to_dict(), ensure_ascii=False, allow_nan=False)


def test_a1_antivirus_hardware_is_an_empty_traced_shortage(tools):
    cards = tools.search_catalog("антивирус", {"kind": "hardware"}, limit=4)
    assert tools.calls[-1].latency_ms < 300
    assert cards == [] and isinstance(cards, list)
    call = tools.calls[-1]
    assert call.result_count == 0
    assert call.args["shortage"]["returned"] == 0
    assert call.args["shortage"]["requested"] == 4
    assert call.args["shortage"]["note"]


def test_a2_exclusion_keeps_relevant_antivirus_order(tools):
    eligible = [p for p in tools.products if not tools.vendor_matches(p.vendor, "Kaspersky")]
    expected = search("антивирус", eligible, tools.index_dir, limit=4)["results"]
    cards = tools.search_catalog("антивирус", {"vendors_exclude": ["Kaspersky"]}, limit=4)
    assert tools.calls[-1].latency_ms < 300
    assert isinstance(cards, list) and len(cards) == 4
    assert [c["product_key"] for c in cards] == [
        c["product_key"] for c in expected if c["relevant"]
    ][:4]
    assert all(c["relevant"] for c in cards)
    assert all(_semantic_member("antivirus", tools.catalog[c["product_key"]]) for c in cards)
    assert not any(tools.vendor_matches(c["vendor"], "Kaspersky") for c in cards)
    assert "shortage" not in tools.calls[-1].args


def test_a2_software_filter_cannot_turn_server_hardware_into_a_match(tools):
    cards = tools.search_catalog("сервер", {"kind": "software"}, limit=4)
    assert tools.calls[-1].latency_ms < 300
    # Bare сервер is a hardware intent, as required by SPEC AC-2.
    assert cards == []
    assert tools.calls[-1].result_count == 0
    explicit = tools.search_catalog("ПО для сервера", {"kind": "software"}, limit=4)
    assert explicit
    assert all(c["kind"] == "software" and c["relevant"] for c in explicit)


def test_a2_combined_filters_apply_before_one_bounded_rank(tools, monkeypatch):
    calls = []

    def bounded(query, products, *args, **kwargs):
        calls.append((list(products), kwargs["limit"]))
        return search(query, products, *args, **kwargs)

    monkeypatch.setattr("search.agent.tools.search", bounded)
    filters = {"kind": "hardware", "category": "Ноутбуки", "vendors_include": ["IRU"]}
    cards = tools.search_catalog("ноутбук", filters, limit=4)
    assert len(cards) == 1 and cards[0]["product_key"].endswith("/491028-125344/")
    assert len(calls) == 1
    candidates, limit = calls[0]
    assert limit <= 8
    assert candidates and len(candidates) < len(tools.products)
    assert all(p.product_type == "электроника" and p.vendor == "IRU" for p in candidates)
    assert all("Ноутбуки" in p.category_path for p in candidates)
    assert all(c["relevant"] for c in cards)


@pytest.mark.parametrize("filters", [None, {}])
def test_a2_unfiltered_nonsense_still_pads_without_a_shortage(tools, filters):
    cards = tools.search_catalog("qzxvplm123", filters, limit=4)
    assert isinstance(cards, list) and len(cards) == 4
    assert all(c["relevant"] is False and "Популярное" in c["section"] for c in cards)
    assert tools.calls[-1].result_count == 4
    assert "shortage" not in tools.calls[-1].args


def test_empty_eligible_scope_and_nonpositive_limits_are_bounded(tools, monkeypatch):
    def unexpected(*args, **kwargs):
        pytest.fail("An empty eligible scope must not invoke ranking")

    monkeypatch.setattr("search.agent.tools.search", unexpected)
    assert tools.search_catalog("ноутбук", {"category": "несуществующая категория"}) == []
    assert tools.calls[-1].args["shortage"]["returned"] == 0
    assert tools.search_catalog("ноутбук", {"kind": "hardware"}, limit=0) == []
    assert "shortage" not in tools.calls[-1].args
    assert tools.search_catalog("ноутбук", limit=-1) == []


def test_impossible_category_intersection_does_no_ranking(tools, monkeypatch):
    def unexpected(*args, **kwargs):
        pytest.fail("An empty semantic-category intersection must not invoke ranking")

    monkeypatch.setattr("search.agent.tools.search", unexpected)
    assert tools.search_catalog("антивирус", {"kind": "hardware"}, limit=4) == []
    assert tools.calls[-1].result_count == 0
    assert tools.calls[-1].args["shortage"]["returned"] == 0


def test_exact_product_identity_stays_with_the_core_interpreter(products):
    # Synthetic collision with sourced category vocabulary, not feed evidence.
    product = Product("synthetic:category-name", "ноутбук", product_type="софт")
    tools = CatalogTools([*products, product])
    cards = tools.search_catalog("ноутбук", {"kind": "software"}, limit=4)
    assert [c["product_key"] for c in cards] == [product.product_key]
    assert cards[0]["relevant"]


def test_vendor_alias_graph_is_resolved_once_per_filtered_call(tools, monkeypatch):
    from search.agent import tools as module

    graph = module._vendor_graph
    calls = []

    def counted(knowledge_dir):
        calls.append(knowledge_dir)
        return graph(knowledge_dir)

    monkeypatch.setattr(module, "_vendor_graph", counted)
    cards = tools.search_catalog("антивирус", {
        "vendors_include": ["Доктор Веб", "Kaspersky"],
        "vendors_exclude": ["касперский"],
    }, limit=4)
    assert len(calls) == 1
    assert cards and all(c["relevant"] and c["vendor"] == "Доктор Веб" for c in cards)
