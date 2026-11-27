"""Price labels through direct suggestions and HTTP; edge amounts are synthetic."""

from copy import deepcopy
from decimal import Decimal, localcontext
from hashlib import sha256

import pytest
from fastapi.testclient import TestClient

from search import project_path
from search.api import create_app
from search.feed import parse_feed
from search.models import Product, Variant
from search.price_labels import decimal_price_text
from search.suggest import suggest


@pytest.mark.parametrize(
    ("key", "sku", "query", "price"),
    [
        ("group:4143", "228760", "Dr.Web Gateway Security Suite", 21821.04),
        ("group:173847", "205829", "Kaspersky Threat Intelligence Потоки данных об угрозах",
         8325252.9),
    ],
)
def test_a1_original_source_groups_direct_and_http(tmp_path, key, sku, query, price):
    source = project_path("tests/fixtures/feed_sample.xml")
    # Independent fixture pin supplied by lead A1456, message 4386 (T1232/1218 custody).
    expected_hash = "33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678"
    assert sha256(source.read_bytes()).hexdigest() == expected_hash
    products = [p for p in parse_feed(source) if p.product_key in {"group:4143", "group:173847"}]
    assert len(products) == 2
    before = deepcopy(products)
    product = next(p for p in products if p.product_key == key)
    selected = next(v for v in product.variants if v.sku == sku)
    assert selected.price == price
    assert selected.currency == "RUR"
    direct = suggest(query, products)
    assert [card["product_key"] for card in direct["products"]] == [key]
    card = direct["products"][0]
    assert card["url"] == selected.url
    assert_amount(card, price, selected.currency)
    with TestClient(create_app(products=products, baseline_dir=tmp_path)) as client:
        response = client.get("/suggest", params={"q": query})
        assert response.status_code == 200
        assert response.json() == direct
        assert client.app.state.products == before
    assert products == before
    assert sha256(source.read_bytes()).hexdigest() == expected_hash


def assert_amount(card, price, currency):
    assert card["price"] == price
    assert type(card["price"]) is type(price)
    if price is None:
        assert card["price_label"] == "Цена по запросу"
        return
    suffix = "₽" if currency in {"RUR", "RUB"} else currency
    amount, observed_currency = card["price_label"].split(" ", 1)
    assert observed_currency == suffix
    assert "e" not in amount.lower()
    assert Decimal(amount) == Decimal(str(price))


@pytest.mark.parametrize(
    ("price", "currency"),
    [
        (0.000000031415926535, "RUB"),
        (0.12345678901234568, "RUR"),
        (9876543.21, "USD"),
        (10**80 + 123456789, "EUR"),
        (5e-324, "JPY"),
        (1.2345678901234567e100, "RUB"),
        (42, "<script>synthetic</script>"),
        (12.0, "CHF"),
        (None, "RUR"),
        (None, "USD"),
    ],
)
def test_a2_synthetic_direct_and_http_exact_amount_and_unchanged_response(
    tmp_path, price, currency
):
    products = [
        Product(
            "synthetic:alpha", "Synthetic Price Alpha",
            category_ids=["synthetic:category"], category_path=["Synthetic category"],
            variants=[
                Variant("chosen", "Synthetic selected SKU", "https://example.test/chosen",
                        price=price, currency=currency, available=True),
                Variant("unavailable", "Synthetic other SKU", "https://example.test/other",
                        price=0.01, currency="OTHER", available=False),
            ],
        ),
        Product(
            "synthetic:beta", "Synthetic Price Bravo",
            variants=[Variant("beta", "Synthetic beta SKU", "https://example.test/beta")],
        ),
    ]
    before = deepcopy(products)
    query = "synthetic price"
    direct = suggest(query, products, knowledge_dir=tmp_path)
    assert list(direct) == ["queries", "categories", "products"]
    assert [c["product_key"] for c in direct["products"]] == [p.product_key for p in products]
    # The unavailable second SKU still gives this family a known price for category counts.
    assert direct["categories"] == [
        {"category_id": "synthetic:category", "name": "Synthetic category", "count": 1}
    ]
    assert [c["query"] for c in direct["queries"]] == [p.name for p in products]
    for card, product in zip(direct["products"], products, strict=True):
        assert list(card) == [
            "product_key", "name", "price", "price_label", "url", "picture",
            "explanation", "mechanism", "sources",
        ]
        selected = product.variants[0]
        assert card["url"] == selected.url
        assert card["name"] == product.name
        assert card["picture"] is None
        assert card["explanation"] == "Совпадение префикса"
        assert card["mechanism"] == "exact"
        assert card["sources"] == []
        assert_amount(card, selected.price, selected.currency)
    with TestClient(create_app(products=products, knowledge_dir=tmp_path)) as client:
        response = client.get("/suggest", params={"q": query})
        assert response.status_code == 200
        assert response.headers["content-type"] == "application/json"
        assert response.json() == direct
        assert client.app.state.products == before
    assert products == before
    # Caller edits to a returned label must not affect subsequent responses.
    direct["products"][0]["price_label"] = "caller edit"
    assert_amount(suggest(query, products, knowledge_dir=tmp_path)["products"][0], price, currency)


def test_a2_formatter_does_not_use_decimal_context_precision():
    with localcontext() as context:
        context.prec = 2
        for price in (10**80 + 123456789, 0.12345678901234568, 5e-324):
            assert Decimal(decimal_price_text(price)) == Decimal(str(price))
