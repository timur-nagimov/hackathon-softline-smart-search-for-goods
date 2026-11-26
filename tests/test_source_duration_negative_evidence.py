"""Strict source-polarity audit. All catalogue inputs are explicitly synthetic."""

import json
from copy import deepcopy
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from search.api import create_app
from search.build import build_index, load_products
from search.feed import parse_feed
from search.rank import search

BASE = Path(__file__).resolve().parents[1] / "docs/qa/source_duration_negative_evidence"
CASES = json.loads((BASE / "cases.json").read_text())


@pytest.fixture(scope="module")
def catalogue(tmp_path_factory):
    root = tmp_path_factory.mktemp("source-negative-duration")
    index = root / "index"
    build_index(BASE / "synthetic-feed.xml", index)
    products = load_products(index)
    assert products == parse_feed(BASE / "synthetic-feed.xml")
    return products, index, root


@pytest.fixture(scope="module", params=["memory", "fts", "http-memory", "http-fts"])
def entry(request, catalogue):
    products, index, root = catalogue
    before = deepcopy(products)
    if request.param in {"memory", "fts"}:
        def run(case):
            return {"search": search(
                case["query"], products,
                index_dir=index if request.param == "fts" else None,
            )}
        yield run
    else:
        options = {"products": products} if request.param == "http-memory" else {
            "index_dir": index
        }
        with TestClient(create_app(**options, baseline_dir=root / "baseline")) as client:
            def run(case):
                selection = {"product_key": case["product_key"], "sku": case["sku"],
                             "q": case["query"]}
                direct = client.get("/variant-badges", params=selection)
                response = client.get("/search", params={"q": case["query"]})
                cached = client.get("/variant-badges", params=selection)
                assert (direct.status_code, response.status_code, cached.status_code) == (200,)*3
                return {"search": response.json(), "direct": direct.json(),
                        "cached": cached.json()}
            yield run
    assert products == before


@pytest.fixture(scope="module", params=["http-memory", "http-fts"])
def selection_entry(request, catalogue):
    yield from entry.__wrapped__(request, catalogue)


def check_selection(case, outcome):
    for key in ("direct", "cached"):
        selected_evidence = outcome[key]
        assert selected_evidence["query"] == case["query"]
        assert selected_evidence["sku"] == case["sku"]
        assert selected_evidence["product_key"] == case["product_key"]
        assert selected_evidence["constraint_status"]["duration_months"] in (
            case["allowed_selection_status"]
        )


def check_outcome(case, outcome):
    """Independent allowed verdicts, never derived from the production parser."""
    response = outcome["search"]
    assert response["query"] == case["query"]
    assert response["understanding"]["constraints"] == {
        "duration_months": case["months"]
    }
    assert len({c["product_key"] for c in response["results"]}) >= 4
    card = response["results"][0]
    assert card["product_key"] == case["product_key"]
    assert card["selected_sku"] == case["expected_selected_sku"]
    selected = next(v for v in card["variants"] if v["sku"] == card["selected_sku"])
    assert card["price"] == selected["price"]
    assert card["url"] == selected["url"]
    assert card["explanation"] and card["section"]
    assert card["constraint_status"]["duration_months"] in case["allowed_search_status"]
    if card["constraint_status"]["duration_months"] != "match":
        assert card["section"] != "Точное совпадение"
        assert "duration_months" in card["explanation"]
    if "direct" in outcome:
        check_selection(case, outcome)


@pytest.mark.parametrize("case", CASES, ids=lambda c: c["id"])
def test_a1_a2_source_duration_claims(entry, case):
    check_outcome(case, entry(case))


@pytest.mark.parametrize("case", CASES, ids=lambda c: c["id"])
def test_a1_a2_selection_claims_independently(selection_entry, case):
    check_selection(case, selection_entry(case))


def test_a2_raw_order_and_source_bytes_survive_public_entries(catalogue, entry):
    products, _, _ = catalogue
    before = [p.to_dict() for p in products]
    raw = (BASE / "synthetic-feed.xml").read_bytes()
    for case in CASES:
        outcome = entry(case)
        card = next(c for c in outcome["search"]["results"]
                    if c["product_key"] == case["product_key"])
        source = next(p for p in products if p.product_key == case["product_key"])
        by_sku = {v.sku: v.to_dict() for v in source.variants}
        assert {v["sku"]: v for v in card["variants"]} == by_sku
    assert [p.to_dict() for p in products] == before
    assert (BASE / "synthetic-feed.xml").read_bytes() == raw
