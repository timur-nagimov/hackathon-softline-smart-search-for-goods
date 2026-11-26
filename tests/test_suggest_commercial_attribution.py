"""T-1393: entirely synthetic offers; no feed, market or latency evidence."""

from copy import deepcopy
from itertools import permutations

import pytest
from fastapi.testclient import TestClient

from search.api import create_app
from search.models import Product, Variant
from search.suggest import clear_cache, suggest

QUERY = "Synthetic Lumen"


@pytest.fixture(autouse=True)
def isolated_cache():
    clear_cache()
    yield
    clear_cache()


def synthetic_product():
    """URL/name tokens deliberately disagree with authoritative currency fields."""
    return Product(
        "synthetic:lumen",
        "Synthetic Lumen Suite",
        category_ids=["synthetic:tools"],
        category_path=["Synthetic tools"],
        min_price=1,
        available=True,
        variants=[
            Variant(
                "synthetic:unavailable", "Synthetic Lumen USD 900",
                "https://example.test/lumen/usd-900", price=1,
                currency="EUR", available=False,
            ),
            Variant(
                "synthetic:selected", "Synthetic Lumen RUB 700",
                "https://example.test/lumen/rub-700", price=25,
                currency="USD", available=True,
            ),
            Variant(
                "synthetic:rub", "Synthetic Lumen EUR 1",
                "https://example.test/lumen/eur-1", price=90,
                currency="RUR", available=True,
            ),
            Variant(
                "synthetic:unknown", "Synthetic Lumen CHF 0",
                "https://example.test/lumen/chf-0", price=None,
                currency="CHF", available=True,
            ),
        ],
    )


def assert_offer(response, product, sku, expected_label):
    """Bind all commercial fields to an explicit SKU, never to URL tokens alone."""
    assert len(response["products"]) == 1
    card = response["products"][0]
    offer = next(v for v in product.variants if v.sku == sku)
    assert (card["product_key"], card["name"]) == (product.product_key, product.name)
    assert (card["price"], card["url"], card["price_label"]) == (
        offer.price, offer.url, expected_label,
    )
    # These optional fields are absent in today's public schema: absence asserts
    # no stock/currency value. If added, they must belong to this same SKU.
    for field in ("available", "currency"):
        if card.get(field) is not None:
            assert card[field] == getattr(offer, field)
    return card


@pytest.mark.parametrize("entry", ["python", "http"])
def test_a1_mixed_commercial_fields_describe_one_offer(tmp_path, entry):
    product = synthetic_product()
    before = deepcopy(product)
    if entry == "python":
        response = suggest(QUERY, [product], tmp_path)
    else:
        with TestClient(create_app(products=[product], knowledge_dir=tmp_path)) as client:
            result = client.get("/suggest", params={"q": QUERY})
            assert result.status_code == 200
            response = result.json()
    card = assert_offer(response, product, "synthetic:selected", "25 USD")
    assert card["price"] != product.min_price
    assert product == before


def test_a1_shared_url_does_not_supply_sibling_currency(tmp_path):
    product = synthetic_product()
    # Distinct offers can have identical URLs. Matching URL alone is an invalid
    # oracle: the first source row here has the wrong price, currency and stock.
    product.variants[0].url = product.variants[1].url
    response = suggest(QUERY, [product], tmp_path)
    assert_offer(response, product, "synthetic:selected", "25 USD")


def test_a1_all_unavailable_does_not_invent_stock(tmp_path):
    product = synthetic_product()
    for offer in product.variants:
        offer.available = False
    product.available = False
    response = suggest(QUERY, [product], tmp_path)
    assert_offer(response, product, "synthetic:unavailable", "1 EUR")


def test_a1_unknown_selected_price_does_not_borrow_sibling_amount(tmp_path):
    product = synthetic_product()
    for offer in product.variants:
        offer.available = offer.sku == "synthetic:unknown"
    response = suggest(QUERY, [product], tmp_path)
    assert_offer(response, product, "synthetic:unknown", "Цена по запросу")


def test_a2_all_variant_orders_and_caller_payload_mutations(tmp_path):
    product = synthetic_product()
    original = deepcopy(product)
    for order in permutations(original.variants):
        snapshot = deepcopy(product)
        snapshot.variants = deepcopy(list(order))
        products = [snapshot]
        before = deepcopy(products)
        response = suggest(QUERY, products, tmp_path)
        card = assert_offer(response, snapshot, "synthetic:selected", "25 USD")
        # Poison amount, label and URL together; the next response must still
        # describe the original USD offer, not reuse caller-owned dictionaries.
        card.update(price=1, price_label="1 EUR", url=original.variants[0].url, available=True)
        card["sources"].append({"source": "synthetic:caller-poison"})
        current = suggest(QUERY, products, tmp_path)
        assert_offer(current, snapshot, "synthetic:selected", "25 USD")
        assert current["products"][0]["sources"] == []
        assert products == before


def test_a2_source_edits_with_explicit_invalidation_remain_atomic(tmp_path):
    product = synthetic_product()
    products = [product]
    retained = suggest(QUERY, products, tmp_path)
    retained_copy = deepcopy(retained)
    product.variants[1].available = False
    product.variants[2].price = 37
    product.variants[2].currency = "GBP"
    product.variants[2].url = "https://example.test/lumen/replaced-usd-2"
    product.variants.reverse()
    clear_cache()  # Documented public contract for in-place catalogue edits.
    response = suggest(QUERY, products, tmp_path)
    assert_offer(response, product, "synthetic:rub", "37 GBP")
    assert retained == retained_copy


def test_a2_http_snapshot_survives_source_and_response_commercial_mutations(tmp_path):
    product = synthetic_product()
    frozen = deepcopy(product)
    products = [product]
    with TestClient(create_app(products=products, knowledge_dir=tmp_path)) as client:
        initial = client.get("/suggest", params={"q": QUERY})
        assert initial.status_code == 200
        expected = initial.json()
        assert_offer(expected, frozen, "synthetic:selected", "25 USD")
        product.variants.reverse()
        for offer in product.variants:
            offer.price, offer.currency, offer.available = 2, "JPY", False
            offer.url = "https://example.test/caller-replacement"
        product.min_price, product.available = 2, False
        poisoned = initial.json()
        poisoned["products"][0].update(price=1, price_label="1 EUR", available=True)
        products.clear()
        current = client.get("/suggest", params={"q": QUERY})
        assert current.status_code == 200
        assert current.json() == expected
        assert_offer(current.json(), frozen, "synthetic:selected", "25 USD")


@pytest.mark.parametrize("field,value", [
    ("price", 1), ("url", "https://example.test/lumen/usd-900"),
    ("price_label", "25 ₽"), ("available", False), ("currency", "EUR"),
])
def test_oracle_rejects_each_cross_offer_field(tmp_path, field, value):
    product = synthetic_product()
    response = suggest(QUERY, [product], tmp_path)
    assert_offer(response, product, "synthetic:selected", "25 USD")
    response["products"][0][field] = value
    with pytest.raises(AssertionError):
        assert_offer(response, product, "synthetic:selected", "25 USD")
