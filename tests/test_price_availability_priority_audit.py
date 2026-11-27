"""Independent public-entry audit; invented products below are explicitly synthetic.

Source observations and limits: docs/audits/price-availability-priority.md.
No evaluation queries or labels are consumed by these tests.
"""

import hashlib
import json
from copy import deepcopy
from pathlib import Path
from xml.etree import ElementTree

import pytest
from fastapi.testclient import TestClient

from search.api import create_app
from search.feed import parse_feed
from search.models import Product, Variant
from search.rank import search

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/fixtures/feed_sample.xml"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.fixture(scope="module", autouse=True)
def unchanged_sources():
    paths = [FIXTURE, *sorted((ROOT / "src/search").glob("*.py")),
             *sorted((ROOT / "knowledge").glob("*.*")),
             *sorted(p for p in (ROOT / "data/eval").rglob("*") if p.is_file())]
    before = {path: digest(path) for path in paths}
    provenance = json.loads((FIXTURE.parent / "feed_provenance.json").read_text())
    assert before[FIXTURE] == provenance["fixture_sha256"]
    yield
    assert {path: digest(path) for path in paths} == before


@pytest.fixture(params=["rank", "api"])
def public_entry(request):
    def run(query, products):
        before = deepcopy(products)
        if request.param == "rank":
            response = search(query, products)
        else:
            # Real lifespan, understanding, ranking, recommendations and badge assembly.
            with TestClient(create_app(products=products)) as client:
                result = client.get("/search", params={"q": query})
                assert result.status_code == 200
                response = result.json()
        assert products == before
        return response
    return run


def synthetic_variant(sku, available=False, price=None, *, title="Synthetic Nimbus", params=()):
    return Variant(sku, title, f"https://example.test/{sku}", available=available,
                   price=price, params=list(params))


def synthetic_product(key, variants, name="Synthetic Nimbus"):
    prices = [v.price for v in variants if v.price is not None]
    return Product(f"synthetic:{key}", name, variants=variants,
                   min_price=min(prices, default=None),
                   available=any(v.available for v in variants))


# Each pair changes one commercial axis, except the explicitly labelled mixed tradeoff.
# P1-P4 audit distinct groups; P5-P8 audit SKU selection in one group.
PAIRS = [
    ("P1-family-known-price", "family", (True, 930), (True, None)),
    ("P2-family-stock", "family", (True, 930), (False, 930)),
    ("P3-family-unavailable-price", "family", (False, 930), (False, None)),
    ("P4-family-unknown-stock", "family", (True, None), (False, None)),
    ("P5-sku-known-price", "sku", (True, 930), (True, None)),
    ("P6-sku-stock", "sku", (True, 930), (False, 930)),
    ("P7-sku-unavailable-price", "sku", (False, 930), (False, None)),
    ("P8-sku-unknown-stock", "sku", (True, None), (False, None)),
    ("P9-family-stock-price-tradeoff", "family", (True, None), (False, 1)),
    ("P10-sku-stock-price-tradeoff", "sku", (True, None), (False, 1)),
]


@pytest.mark.parametrize("case,scope,preferred,secondary", PAIRS, ids=[p[0] for p in PAIRS])
@pytest.mark.parametrize("reverse", [False, True])
def test_synthetic_equal_suitability_priority(
    public_entry, case, scope, preferred, secondary, reverse
):
    good = synthetic_variant("z-preferred", *preferred)
    other = synthetic_variant("a-secondary", *secondary)
    if scope == "family":
        products = [synthetic_product("z-preferred", [good], name="Nimbus Alpha"),
                    synthetic_product("a-secondary", [other], name="Nimbus Beta")]
        for product in products:
            product.vendor = "Synthetic Nimbus"
    else:
        products = [synthetic_product("nimbus", [other, good][:: -1 if reverse else 1])]
    if reverse:
        products.reverse()
    response = public_entry("Synthetic Nimbus", products)
    card = response["results"][0]
    assert card["relevant"] and card["constraint_status"] == {}
    assert card["selected_sku"] == "z-preferred", case
    assert card["price"] == preferred[1]
    assert card["variants"][0]["available"] is preferred[0]
    if scope == "family":
        assert all(c["relevant"] for c in response["results"])
        assert card["product_key"] == "synthetic:z-preferred"
        first, second = response["results"]
        for signal in ("identity", "intent", "full_text", "constraints"):
            assert first["score_components"][signal] == second["score_components"][signal]
    else:
        assert [v["sku"] for v in card["variants"]] == ["z-preferred", "a-secondary"]


@pytest.mark.parametrize("scope", ["family", "sku"])
@pytest.mark.parametrize("constraint,good,bad,status", [
    ("Professional Edition", "Synthetic Nimbus Professional Edition",
     "Synthetic Nimbus Home Edition",
     {"edition": "match"}),
    ("7.2", "Synthetic Nimbus 7.2", "Synthetic Nimbus 6.1", {"version": "match"}),
    ("на Linux", "Synthetic Nimbus на Linux", "Synthetic Nimbus на Windows", {"os": "match"}),
    ("на 2 года", "Synthetic Nimbus на 2 года", "Synthetic Nimbus на 1 год",
     {"duration_months": "match"}),
    ("на 13 устройств", "Synthetic Nimbus на 13 устройств", "Synthetic Nimbus на 7 устройств",
     {"devices": "match"}),
])
def test_synthetic_positive_constraints_beat_cheap_stock(
    public_entry, scope, constraint, good, bad, status
):
    valid = synthetic_variant("valid-unknown", title=good)
    wrong = synthetic_variant("wrong-cheap", True, 1, title=bad)
    if scope == "sku":
        products = [synthetic_product("nimbus", [wrong, valid], name=good)]
    else:
        products = [synthetic_product("wrong", [wrong], name=bad),
                    synthetic_product("valid", [valid], name=good)]
    response = public_entry(f"Synthetic Nimbus {constraint}", products)
    card = response["results"][0]
    assert card["selected_sku"] == "valid-unknown"
    assert card["constraint_status"] == status
    assert card["price"] is None
    assert card["relevant"]
    if scope == "family" and "edition" in status:
        assert response["results"][1]["relevant"] is False


def test_synthetic_all_unknown_and_fallback_keep_null(public_entry):
    products = [synthetic_product(str(i), [synthetic_variant(str(i))]) for i in range(4)]
    exact = public_entry("Synthetic Nimbus", products)
    fallback = public_entry("zzqxvplk", products)
    for response in (exact, fallback):
        assert len({c["product_key"] for c in response["results"]}) == 4
        assert all(c["price"] is None for c in response["results"])
        assert all(v["price"] is None for c in response["results"] for v in c["variants"])
    assert all(not c["relevant"] for c in fallback["results"])
    assert all("Популярное" in c["section"] for c in fallback["results"])


@pytest.fixture(scope="module")
def genuine_catalog():
    return parse_feed(FIXTURE)


@pytest.mark.parametrize("preferred,secondary,price,available", [
    ("group:283494", "group:414853", 9105, True),
    ("group:414853", "group:161788", 34810, False),
    ("group:283494", "group:161788", 9105, True),
])
def test_genuine_office_category_witnesses(
    public_entry, genuine_catalog, preferred, secondary, price, available
):
    # Actual source families, unchanged. Broad category suitability does not certify licences.
    products = [p for p in genuine_catalog if p.product_key in (preferred, secondary)]
    response = public_entry("офис", products)
    assert all(c["relevant"] for c in response["results"])
    first, second = response["results"]
    assert (first["product_key"], second["product_key"]) == (preferred, secondary)
    assert first["price"] == price
    assert first["variants"][0]["available"] is available
    for signal in ("identity", "intent", "full_text", "constraints"):
        assert first["score_components"][signal] == second["score_components"][signal]


def test_genuine_csp_version_and_alternative_assembly(public_entry, genuine_catalog):
    response = public_entry("КриптоПро CSP 5.0 новая лицензия на 1 год", genuine_catalog)
    card = response["results"][0]
    assert card["product_key"] == "group:22268"
    assert card["selected_sku"] == "411620"
    assert set(card["constraint_status"].values()) == {"match"}
    assert card["price"] == 1850
    response = public_entry("AnyDesk", genuine_catalog)
    assert response["results"][0]["product_key"] == "group:306539"
    # Independent source oracle: the plain request selects a base licence, not an add-on.
    base = ElementTree.parse(FIXTURE).find(".//offer[@id='402265']")
    assert base is not None
    assert "лицензия на 1 год" in base.findtext("name")
    assert response["results"][0]["selected_sku"] == base.get("id")
    assert response["results"][0]["price"] == float(base.findtext("price"))
    assert response["results"][0]["url"] == base.findtext("url")
    teamviewer = next(c for c in response["results"] if c["product_key"] == "group:61968")
    assert teamviewer["price"] is None and not teamviewer["relevant"]
    # Rank deliberately delegates relation assembly to the API; test that real assembly too.
    if "catalog" in response:
        alternatives = [c for c in response["recommendations"] if c["relation"] == "alternative"]
        assert alternatives
        assert all(c["source"] and c["date"] and c["explanation"] for c in alternatives)
