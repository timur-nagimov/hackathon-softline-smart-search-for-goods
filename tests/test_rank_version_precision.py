"""Requested version precision through public search; novel families are synthetic."""

import sqlite3
from copy import deepcopy
from pathlib import Path

import pytest

from search.build import build_index, load_products
from search.models import Product, Variant
from search.rank import search


def parameter(value):
    return {"name": "Версия", "value": value, "unit": None}


def variant(sku, version=None, *, params=None, name=None, price=1, available=True):
    return Variant(
        sku,
        name or (f"Synthetic Nebula {version}" if version else "Synthetic Nebula"),
        f"https://example.test/{sku}",
        params=params or [],
        price=price,
        available=available,
    )


@pytest.fixture(params=["memory", "sqlite"])
def public_search(request, tmp_path):
    def run(variants, requested, suffix=""):
        product = Product("synthetic:nebula", "Synthetic Nebula", variants=variants)
        before = deepcopy(product)
        index = None
        if request.param == "sqlite":
            index = tmp_path
            with sqlite3.connect(index / "search.sqlite3") as db:
                db.execute("DROP TABLE IF EXISTS products_fts")
                db.execute(
                    "CREATE VIRTUAL TABLE products_fts USING fts5("
                    "product_key UNINDEXED,name,vendor,aliases,category,description,"
                    "tokenize='unicode61')"
                )
                db.execute(
                    "INSERT INTO products_fts VALUES (?,?,?,?,?,?)",
                    (product.product_key, product.name, "", "", "", ""),
                )
        response = search(f"Synthetic Nebula версии {requested}{suffix}", [product], index)
        assert response["understanding"]["constraints"]["version"] == requested
        assert product == before
        card = response["results"][0]
        assert card["relevant"]
        if index:
            assert card["score_components"]["full_text"] > 0
        return card

    return run


@pytest.mark.parametrize("version", ["5", "5.0", "5.2", "5.20", "5.2.7"])
@pytest.mark.parametrize("source", ["title", "parameter", "both"])
def test_major_precision_selects_same_major_before_price_stock_and_other_majors(
    public_search, version, source
):
    params = [parameter(version)] if source != "title" else []
    name = "Synthetic Nebula" if source == "parameter" else f"Synthetic Nebula версия {version}"
    card = public_search(
        [
            variant("fifteen", "15.0"),
            variant("four", "4.0"),
            variant("correct", params=params, name=name, price=100, available=False),
        ],
        "5",
    )
    assert card["selected_sku"] == "correct"
    assert card["constraint_status"] == {"version": "match"}
    assert [v["sku"] for v in card["variants"]][0] == "correct"
    assert card["price"] == 100 and card["url"].endswith("/correct")
    assert "conflict" not in card["explanation"]
    assert "основной версии «5»" in card["explanation"]


@pytest.mark.parametrize("other", ["5.0", "5.20", "5.2.1", "15.2", "4.2", "5"])
def test_dotted_precision_requires_existing_exact_release(public_search, other):
    card = public_search(
        [variant("wrong", params=[parameter(other)]), variant("exact", "5.2", price=100)],
        "5.2",
    )
    assert card["selected_sku"] == "exact"
    assert card["constraint_status"] == {"version": "match"}
    wrong_only = public_search([variant("wrong", params=[parameter(other)])], "5.2")
    assert wrong_only["constraint_status"] == {"version": "conflict"}
    assert "version (conflict)" in wrong_only["explanation"]


@pytest.mark.parametrize(
    "title,params,status",
    [
        ("Synthetic Nebula 4.0", [], "conflict"),
        ("Synthetic Nebula 15.0", [], "conflict"),
        ("Synthetic Nebula на 5 устройств", [], "unknown"),
        ("Synthetic Nebula", [parameter("не определено")], "unknown"),
        ("Synthetic Nebula 4.0", [parameter("5.0")], "conflict"),
        ("Synthetic Nebula 5.0", [parameter("4.0")], "conflict"),
        ("Synthetic Nebula 5.2", [parameter("5.0")], "conflict"),
        ("Synthetic Nebula", [parameter("5.0"), parameter("4.0")], "conflict"),
        ("Synthetic Nebula", [parameter("5.0"), parameter("5.2")], "conflict"),
        ("Synthetic Nebula 5.0; Synthetic Nebula 4.0", [], "conflict"),
        ("Synthetic Nebula 5.0; Synthetic Nebula 5.2", [], "conflict"),
        ("Synthetic Nebula 5.0", [parameter("5.0"), parameter("5.0")], "match"),
    ],
)
def test_missing_and_contradictory_evidence_stays_conservative(
    public_search, title, params, status
):
    card = public_search([variant("only", name=title, params=params)], "5")
    assert card["constraint_status"] == {"version": status}
    if status != "match":
        assert f"version ({status})" in card["explanation"]
        if status == "conflict":
            assert card["section"] == "Требует проверки ограничений"


@pytest.mark.parametrize("qualifier", ["для", "for", "совместимо с", "compatible with"])
@pytest.mark.parametrize("own", ["", "4.0", "5.0"])
def test_os_compatibility_never_supplies_purchased_major(public_search, qualifier, own):
    card = public_search(
        [variant("only", name=f"Synthetic Nebula {own} {qualifier} Astra Linux 5.0")], "5"
    )
    expected = {"": "unknown", "4.0": "conflict", "5.0": "match"}[own]
    assert card["constraint_status"] == {"version": expected}


def test_major_precision_preserves_other_purchase_constraints(public_search):
    card = public_search(
        [
            variant("wrong-major", name="Synthetic Nebula 4.0 новая лицензия на 2 года"),
            variant("wrong-term", name="Synthetic Nebula 5.0 новая лицензия на 1 год"),
            variant("correct", name="Synthetic Nebula 5.0 новая лицензия на 2 года", price=100),
        ],
        "5",
        " новая лицензия на 2 года",
    )
    assert card["selected_sku"] == "correct"
    assert card["constraint_status"] == {
        "version": "match",
        "duration_months": "match",
        "license_type": "match",
    }


@pytest.fixture(scope="module")
def genuine_index(tmp_path_factory):
    index = tmp_path_factory.mktemp("genuine-version-index")
    build_index(Path(__file__).parent / "fixtures/feed_sample.xml", index)
    return index, load_products(index)


@pytest.mark.parametrize("indexed", [False, True])
@pytest.mark.parametrize("requested", ["5", "5.0", "4.0"])
def test_genuine_csp_selects_requested_precision_in_memory_and_built_fts(
    genuine_index, indexed, requested
):
    index, products = genuine_index
    query = (
        f"КриптоПро CSP версии {requested}" if requested == "5" else f"КриптоПро CSP {requested}"
    )
    response = search(query, products, index if indexed else None)
    assert response["understanding"]["constraints"] == {"version": requested}
    card = response["results"][0]
    assert card["product_key"] == "group:22268"
    expected = "365874" if requested == "4.0" else "411620"
    assert card["selected_sku"] == expected
    selected = next(v for p in products for v in p.variants if v.sku == expected)
    assert any(p["name"] == "Тип лицензии" and p["value"] == "Полная версия"
               for p in selected.params)
    assert ("4.0" if requested == "4.0" else "5.0") in selected.name
    assert card["variants"][0]["available"]
    assert card["constraint_status"] == {"version": "match"}
    assert "conflict" not in card["explanation"]
    if requested == "5":
        assert "основной версии «5»" in card["explanation"]
        last_five = max(i for i, v in enumerate(card["variants"]) if "5.0" in v["name"])
        first_four = min(i for i, v in enumerate(card["variants"]) if "4.0" in v["name"])
        assert last_five < first_four
    if indexed:
        assert card["score_components"]["full_text"] > 0
