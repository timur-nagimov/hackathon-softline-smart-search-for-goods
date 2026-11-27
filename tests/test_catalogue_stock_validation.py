"""Tiny literal catalogue inputs exercise stock evidence through real readers."""

import hashlib
import json
from decimal import Decimal
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from search.api import create_app
from search.badges import selected_feed_badges
from search.build import load_products
from search.inspect_product import inspect_product
from search.rank import search
from search.suggest import suggest

KEY = "group:synthetic-stock"
QUERY = "Neutral Notebook"
MISSING = object()
INVALID_TOKENS = ['"false"', '"true"', '""', "1", "0", "-1", "0.0", "1.0",
                  "null", "[]", "[false]", "{}", '{"stock":true}']


def source(product_stock="true", variant_stock="true", *, reverse=False, price="17.17"):
    """Stock arguments are literal JSON tokens; MISSING omits the source field."""
    product_field = "" if product_stock is MISSING else f',"available":{product_stock}'
    variant_field = "" if variant_stock is MISSING else f',"available":{variant_stock}'
    variants = [
        '{"sku":"selected","name":"Neutral Notebook","url":"https://example.test/selected",'
        f'"price":{price},"oldprice":25,"currency":"RUB"{variant_field}}}',
        '{"sku":"other","name":"Neutral Notebook","url":"https://example.test/other",'
        '"price":50,"oldprice":60,"currency":"RUR","available":false}',
    ]
    if reverse:
        variants.reverse()
    return ('[{"product_key":"' + KEY + '","name":"' + QUERY + '"'
            + product_field + ',"raw_fields":{"catalog_date":"2026-11-25",'
            '"available":"uninterpreted source metadata"},"variants":['
            + ','.join(variants) + ']}]').encode()


@pytest.fixture
def catalogue(tmp_path):
    index = tmp_path / "index"
    index.mkdir()
    knowledge = tmp_path / "empty-knowledge"
    knowledge.mkdir()
    return index, knowledge


@pytest.mark.parametrize("token", INVALID_TOKENS)
@pytest.mark.parametrize("field", ["product", "variant"])
@pytest.mark.parametrize("reverse", [False, True])
def test_a1_rejects_non_boolean_before_loader_api_or_inspector_output(
    catalogue, token, field, reverse,
):
    index, knowledge = catalogue
    payload = source(token if field == "product" else "true",
                     token if field == "variant" else "true", reverse=reverse)
    path = index / "products.json"
    path.write_bytes(payload)
    expected_path = ("products[0].available" if field == "product" else
                     f"products[0].variants[{int(reverse)}].available")
    with pytest.raises(ValueError) as error:
        load_products(index)
    assert expected_path in str(error.value)
    with pytest.raises(ValueError):
        inspect_product(path, KEY)
    app = create_app(index_dir=index, knowledge_dir=knowledge)
    with pytest.raises(ValueError), TestClient(app) as client:
        # Startup must fail before any endpoint can expose stock or discounts.
        client.get("/search", params={"q": QUERY})
        pytest.fail("Malformed catalogue reached HTTP search")
    assert not hasattr(app.state, "products")
    assert list(index.iterdir()) == [path]
    assert path.read_bytes() == payload


def test_a1_validates_all_rows_before_constructing_any_model(catalogue, monkeypatch):
    index, _ = catalogue
    rows = json.loads(source()) + json.loads(source(variant_stock='"false"'))
    rows[1]["product_key"] = "group:invalid-later-row"
    (index / "products.json").write_text(json.dumps(rows))

    def forbidden_model(_):
        pytest.fail("Model constructed before stock validation completed")

    monkeypatch.setattr("search.build.Product", SimpleNamespace(from_dict=forbidden_model))
    with pytest.raises(ValueError, match=r"products\[1\].variants\[0\].available"):
        load_products(index)


@pytest.mark.parametrize("product_stock", ["true", "false", MISSING])
@pytest.mark.parametrize("variant_stock", ["true", "false", MISSING])
@pytest.mark.parametrize("reverse", [False, True])
def test_a2_defaults_order_aggregate_and_selected_sku_survive_actual_public_consumers(
    catalogue, product_stock, variant_stock, reverse,
):
    index, knowledge = catalogue
    payload = source(product_stock, variant_stock, reverse=reverse)
    path = index / "products.json"
    path.write_bytes(payload)
    products = load_products(path)
    product = products[0]
    selected = next(v for v in product.variants if v.sku == "selected")
    expected_stock = variant_stock == "true"
    assert product.available is (product_stock == "true")
    assert selected.available is expected_stock
    assert [v.sku for v in product.variants] == (
        ["other", "selected"] if reverse else ["selected", "other"]
    )
    assert product.raw_fields["available"] == "uninterpreted source metadata"
    report = inspect_product(index, KEY)
    assert report["product"] == product.to_dict()
    assert report["source"]["products_sha256"] == hashlib.sha256(payload).hexdigest()
    ranked = search(QUERY, products, knowledge_dir=knowledge)["results"][0]
    assert ranked["selected_sku"] == "selected"
    assert ranked["score_components"]["availability"] == (2.0 if expected_stock else 0.0)
    suggested = suggest(QUERY, products, knowledge_dir=knowledge)["products"][0]
    assert suggested["url"] == selected.url
    expected_badges = selected_feed_badges(product, selected)
    assert bool(expected_badges) is expected_stock
    if expected_badges:
        assert expected_badges[0]["conditions"]["sku"] == selected.sku
        assert expected_badges[0]["source"] == selected.url
    with TestClient(create_app(index_dir=index, knowledge_dir=knowledge)) as client:
        response = client.get("/search", params={"q": QUERY})
        assert response.status_code == 200
        card = response.json()["results"][0]
        assert card["selected_sku"] == ranked["selected_sku"]
        assert card["score_components"]["availability"] == (
            ranked["score_components"]["availability"]
        )
        response = client.get("/suggest", params={"q": QUERY})
        assert response.status_code == 200
        assert response.json()["products"][0] == suggested
        for variant in product.variants:
            response = client.get("/variant-badges",
                                  params={"product_key": KEY, "sku": variant.sku})
            assert response.status_code == 200
            assert response.json()["badges"] == selected_feed_badges(product, variant)
            assert bool(response.json()["badges"]) is variant.available
    assert path.read_bytes() == payload
    original = json.loads(payload)[0]
    assert ("available" in original) is (product_stock is not MISSING)
    original_selected = next(v for v in original["variants"] if v["sku"] == "selected")
    assert ("available" in original_selected) is (variant_stock is not MISSING)


@pytest.mark.parametrize("token", ["0.1", "17.17", "1717e-2", "9007199254740993", "null"])
def test_a2_stock_validation_preserves_supported_monetary_tokens(catalogue, token):
    index, _ = catalogue
    payload = source(price=token)
    path = index / "products.json"
    path.write_bytes(payload)
    product = load_products(index)[0]
    value = product.variants[0].price
    assert (None if value is None else Decimal(str(value))) == (
        None if token == "null" else Decimal(token)
    )
    assert value is None or type(value) in (int, float)
    assert inspect_product(path, KEY)["product"] == product.to_dict()
    assert path.read_bytes() == payload


@pytest.mark.parametrize("token", ["9007199254740992.01", "1e-400", "1e400"])
def test_a2_stock_validation_keeps_monetary_precision_rejection(catalogue, token):
    index, _ = catalogue
    payload = source(price=token)
    path = index / "products.json"
    path.write_bytes(payload)
    for reader in (lambda: load_products(index), lambda: inspect_product(path, KEY)):
        with pytest.raises(ValueError, match="Unsupported monetary precision"):
            reader()
    assert path.read_bytes() == payload
