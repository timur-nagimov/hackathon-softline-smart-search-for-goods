"""Real-source T-1617 controls; no catalogue or frozen evaluation edits.

Default HTTP checks use the committed sample. Set T1617_INDEX to an independently
verified, durable full-index copy to repeat them on the complete catalogue.
Full-index observations belong here after that run, not inferred from the sample.
"""

import os
from copy import deepcopy
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from search.api import create_app
from search.build import load_products
from search.families import hardware_family_identity
from search.feed import parse_feed

ROOT = Path(__file__).resolve().parents[1]
SKUS = ("542026", "542027", "542029", "542031", "542032", "495888",
        "538620", "501853", "531179", "501525", "501826")


@pytest.fixture(scope="module")
def products():
    return parse_feed(ROOT / "tests/fixtures/feed_sample.xml")


@pytest.fixture(scope="module")
def offers(products):
    return {v.sku: p for p in products for v in p.variants if v.sku in SKUS}


def test_a1_real_source_pairs_and_distinct_models(offers):
    assert set(offers) == set(SKUS)
    before = {sku: p.to_dict() for sku, p in offers.items()}
    identities = {sku: hardware_family_identity(p) for sku, p in offers.items()}
    assert all(i["proven"] for i in identities.values())
    keys = {sku: i["key"] for sku, i in identities.items()}
    for first, second in [("542027", "542029"), ("542031", "542032"),
                          ("495888", "538620"), ("501853", "531179")]:
        assert keys[first] == keys[second]
        assert offers[first].product_key != offers[second].product_key
        assert offers[first].variants[0].url != offers[second].variants[0].url
    assert len({keys[s] for s in ("542026", "542027", "542031")}) == 3
    assert keys["501525"] != keys["501826"]
    assert {sku: p.to_dict() for sku, p in offers.items()} == before
    for sku, identity in identities.items():
        assert identity["evidence"][0]["sku"] == sku
        assert identity["evidence"][0]["url"] == offers[sku].variants[0].url
    # Caller-owned proof trees must not mutate the original ordered parameters.
    identities["495888"]["evidence"][0]["parameters"][0]["value"] = "corrupted"
    assert offers["495888"].to_dict() == before["495888"]


def _title(product, title):
    product.name = product.variants[0].name = title
    product.variants[0].raw_fields["fields"]["name"] = [title]


@pytest.mark.parametrize("title", [
    "INFERIT RS108", "Сервер INFERIT RS108", "Сервер INFERIT RS108/2x4216",
    "Сервер INFERIT RS108 R1G2D24", "Сервер INFERIT RS108 R1G2D24/",
    "Шасси INFERIT RS108 R1G2D24/2x4216", "Сервер INFERIT RS108 R1G2D24X/2x4216",
])
def test_a1_incomplete_and_component_titles_stay_unproven(offers, title):
    product = deepcopy(offers["542027"])
    _title(product, title)
    assert hardware_family_identity(product) == {
        "key": product.product_key, "proven": False, "evidence": []}


@pytest.mark.parametrize("sku", ["542027", "495888"])
@pytest.mark.parametrize("defect", ["category", "vendor", "source_vendor", "source_name",
                                    "source_url", "source_sku", "software", "params"])
def test_a1_conflicting_source_is_not_proof(offers, sku, defect):
    product = deepcopy(offers[sku])
    variant = product.variants[0]
    fields = variant.raw_fields["fields"]
    if defect == "category":
        product.category_ids = fields["categoryId"] = ["component-category"]
    elif defect == "vendor":
        product.vendor = "Other vendor"
    elif defect == "source_vendor":
        fields["vendor"] = ["Other vendor"]
    elif defect == "source_name":
        fields["name"] = ["Different source name"]
    elif defect == "source_url":
        fields["url"] = ["https://example.org/other"]
    elif defect == "source_sku":
        variant.raw_fields["attributes"]["id"] = "other"
    elif defect == "software":
        product.product_type = "софт"
    elif defect == "params":
        variant.params.append({"name": "broken"})
    before = product.to_dict()
    assert hardware_family_identity(product) == {
        "key": product.product_key, "proven": False, "evidence": []}
    assert product.to_dict() == before


@pytest.mark.parametrize("change", ["mpn", "missing_mpn", "source_mpn", "name", "value",
                                    "unit", "repeated_parameter", "order", "vendor"])
def test_a1_laptops_require_every_exact_identity_field(offers, change):
    product = deepcopy(offers["495888"])
    original = hardware_family_identity(product)["key"]
    variant = product.variants[0]
    if change == "mpn":
        variant.vendor_code = "OTHER-MPN"
        variant.raw_fields["fields"]["vendorCode"] = [variant.vendor_code]
    elif change == "missing_mpn":
        variant.vendor_code = None
    elif change == "source_mpn":
        variant.raw_fields["fields"]["vendorCode"] = ["conflict"]
    elif change == "name":
        _title(product, product.name + " NEW")
    elif change in {"value", "unit"}:
        variant.params[0][change] = "different"
    elif change == "repeated_parameter":
        variant.params.append(deepcopy(variant.params[0]))
    elif change == "order":
        variant.params.reverse()
    elif change == "vendor":
        product.vendor = product.raw_fields["vendor"] = "Other vendor"
        variant.raw_fields["fields"]["vendor"] = [product.vendor]
    assert hardware_family_identity(product)["key"] != original


def test_a1_multiple_variants_must_agree(offers):
    product = deepcopy(offers["495888"])
    product.variants.append(deepcopy(offers["538620"].variants[0]))
    assert hardware_family_identity(product)["proven"]
    product.variants[1].params[0]["value"] = "different"
    assert not hardware_family_identity(product)["proven"]


def test_a1_unseen_configuration_retains_platform_but_conflicting_model_does_not(offers):
    product = deepcopy(offers["542027"])
    expected = hardware_family_identity(product)["key"]
    # Synthetic CPU/RAM/storage changes, without adding fictitious catalogue rows.
    _title(product, product.name.partition("/")[0] + "/new-cpu/new-ram/new-storage")
    assert hardware_family_identity(product)["key"] == expected
    product.variants[0].params.append({"name": "Модель сервера", "value": "RS212 R1G3D32",
                                       "unit": None})
    assert not hardware_family_identity(product)["proven"]


@pytest.mark.parametrize("query", ["сервер", "ноутбук", "сервер INFERIT", "ноутбук Lenovo"])
def test_a2_http_four_distinct_relevant_models_preserve_original_offers(products, query):
    index = os.environ.get("T1617_INDEX")
    catalogue = load_products(index) if index else products
    before = {p.product_key: p.to_dict() for p in catalogue}
    by_key = {p.product_key: p for p in catalogue}
    app = create_app(index_dir=index) if index else create_app(products=catalogue)
    with TestClient(app) as client:
        response = client.get("/search", params={"q": query})
    assert response.status_code == 200
    cards = response.json()["results"][:4]
    assert len(cards) == 4
    identities = []
    source_identities = []
    for card in cards:
        assert card["relevant"]
        product = by_key[card["product_key"]]
        identities.append(hardware_family_identity(product)["key"])
        variant = next(v for v in product.variants if v.sku == card["selected_sku"])
        assert card["price"] == variant.price
        assert card["url"] == variant.url
        assert card["variants"] == before[product.product_key]["variants"]
        # Independent duplicate witnesses, not just agreement with our own key.
        if product.vendor == "Инферит":
            source_identities.append((product.vendor, variant.name.partition("/")[0]))
        elif product.category_ids == ["70824"]:
            source_identities.append((product.vendor, variant.vendor_code, variant.name,
                                      repr(variant.params)))
        else:
            source_identities.append((product.vendor, variant.name))
    assert len(set(identities)) == 4
    assert len(set(source_identities)) == 4
    assert {p.product_key: p.to_dict() for p in catalogue} == before
    print({"population": "full index" if index else "committed fixture", "query": query,
           "top4": [{k: c[k] for k in ("selected_sku", "name", "price", "url", "relevant")}
                    for c in cards]})
