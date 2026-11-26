"""Selected-SKU discounts through the real API and one-shot browser entry point."""

from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

from search import project_path
from search.api import create_app
from search.feed import parse_feed
from search.models import Product, Variant


@pytest.fixture(scope="module")
def genuine_products():
    return parse_feed(project_path("tests/fixtures/feed_sample.xml"))


def discount(client, product_key, sku):
    return client.get("/variant-badges", params={"product_key": product_key, "sku": sku})


def test_a1_genuine_astra_selection_has_own_discount(genuine_products):
    product = next(p for p in genuine_products if p.product_key == "group:121231")
    with TestClient(create_app(products=genuine_products)) as client:
        card = client.get("/search", params={"q": "astra linux"}).json()["results"][0]
        assert card["selected_sku"] == "517991"
        for sku in ("517991", "517989", "517995", "482091", "517991"):
            variant = next(v for v in product.variants if v.sku == sku)
            response = discount(client, product.product_key, sku)
            assert response.status_code == 200
            data = response.json()
            assert data["product_key"] == product.product_key and data["sku"] == sku
            if sku == "482091":
                assert data["badges"] == []
                continue
            badge, = data["badges"]
            assert badge["evidence_status"] == "feed" and badge["sku"] == sku
            assert badge["source"] == variant.url and badge["date"] == "2026-11-25"
            assert badge["conditions"] == {
                "sku": sku, "price": variant.price, "oldprice": variant.oldprice,
            }
            assert variant.oldprice > variant.price > 0


@pytest.mark.parametrize("damage", [
    "unavailable", "missing-price", "zero", "negative", "bool", "nan", "infinite",
    "invalid-oldprice", "equal-oldprice", "missing-date", "invalid-date", "future-date",
    "invalid-url",
])
def test_a2_ineligible_sku_has_no_selection_evidence(damage):
    # Synthetic malformed catalogue controls: assignments intentionally bypass model validation.
    variant = Variant("synthetic-sku", "Synthetic licence", "https://example.org/sku",
                      price=40, oldprice=70, available=True)
    product = Product("group:synthetic", "Synthetic product", variants=[variant],
                      raw_fields={"catalog_date": "2026-11-25"})
    if damage == "unavailable":
        variant.available = False
    elif damage in {"missing-price", "zero", "negative", "bool", "nan", "infinite"}:
        variant.price = {"missing-price": None, "zero": 0, "negative": -1, "bool": True,
                         "nan": float("nan"), "infinite": float("inf")}[damage]
    elif damage == "invalid-oldprice":
        variant.oldprice = "70"
    elif damage == "equal-oldprice":
        variant.oldprice = variant.price
    elif damage.endswith("date"):
        product.raw_fields["catalog_date"] = {
            "missing-date": None, "invalid-date": "2026-02-30", "future-date": "2099-01-01",
        }[damage]
    else:
        variant.url = "javascript:alert(1)"
    with TestClient(create_app(products=[product])) as client:
        response = discount(client, product.product_key, variant.sku)
        assert response.status_code == 200
        assert response.json()["badges"] == []


def test_a2_unknown_and_cross_product_skus_are_rejected(genuine_products):
    with TestClient(create_app(products=genuine_products)) as client:
        for key, sku in [("group:missing", "517991"), ("group:121231", "missing"),
                         ("group:165034", "517991")]:
            assert discount(client, key, sku).status_code == 404
        assert client.get("/variant-badges").status_code == 422
        assert discount(client, "x" * 2001, "517991").status_code == 422


def test_a2_selection_is_bounded_and_response_isolated(genuine_products, monkeypatch):
    with TestClient(create_app(products=genuine_products)) as client:
        before = deepcopy(client.app.state.by_key["group:121231"].to_dict())

        def forbidden(*args, **kwargs):
            raise AssertionError("Selection must not search or read external observations")

        monkeypatch.setattr(client.app.state, "search", forbidden)
        monkeypatch.setattr("search.badges.read_observations", forbidden)
        data = discount(client, "group:121231", "517989").json()
        data["badges"][0]["conditions"]["sku"] = "foreign"
        again = discount(client, "group:121231", "517989").json()
        assert again["badges"][0]["conditions"]["sku"] == "517989"
        assert client.app.state.by_key["group:121231"].to_dict() == before
