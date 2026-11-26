"""Exact lookup against genuine fixture offers and explicitly synthetic edge cases."""

from copy import deepcopy
from pathlib import Path

import pytest

from search.exact_sku import resolve_exact_sku
from search.feed import parse_feed
from search.models import Product, Variant


@pytest.fixture(scope="module")
def fixture_products():
    return parse_feed(Path(__file__).parent / "fixtures/feed_sample.xml")


def synthetic_product(sku="Novel-008901", key="synthetic:one", **fields):
    return Product(
        key,
        "Synthetic product",
        variants=[Variant(sku, "Synthetic offer", "https://example.test/offer", **fields)],
    )


def resolved(sku, key="synthetic:one", *, explicit=False, ambiguous=False):
    return {"product_key": key, "sku": sku, "explicit": explicit, "ambiguous": ambiguous}


@pytest.mark.parametrize(
    "sku,key",
    [
        ("487941", "group:121231"),
        ("487942", "group:121231"),
        ("197905", "group:22268"),
        ("3574", "group:3655"),
        ("503657", "group:3761"),
    ],
)
def test_a1_original_fixture_identifiers(fixture_products, sku, key):
    before = deepcopy(fixture_products)
    for products in (fixture_products, tuple(reversed(fixture_products))):
        assert resolve_exact_sku(f"SKU {sku}", products) == resolved(sku, key, explicit=True)
        assert resolve_exact_sku(sku, products) == resolved(sku, key)
    assert fixture_products == before


@pytest.mark.parametrize("query", ["Novel-008901", " SKU Novel-008901 ", "sKu\tNovel-008901"])
def test_a1_synthetic_whole_identifier_is_order_independent(query):
    target = synthetic_product()
    other = synthetic_product("other", "synthetic:other", price=1, available=True)
    before = deepcopy([target, other])
    for products in ([target, other], [other, target]):
        assert resolve_exact_sku(query, products) == resolved(
            "Novel-008901", explicit=query.strip() != "Novel-008901"
        )
    assert [target, other] == before


@pytest.mark.parametrize("explicit", [False, True])
def test_a2_synthetic_cross_product_identity_is_ambiguous(explicit):
    one = synthetic_product(price=100)
    two = synthetic_product(key="synthetic:two", price=1, available=True)
    query = ("SKU " if explicit else "") + one.variants[0].sku
    for products in ([one, two], [two, one]):
        assert resolve_exact_sku(query, products) == resolved(
            one.variants[0].sku, None, explicit=explicit, ambiguous=True
        )


@pytest.mark.parametrize(
    "query",
    [
        "", " ", "SKU", "SKU ", "unknown", "48794", "87941", "0487941",
        "4879410", "487 941", "SKU487941", "xSKU 487941", "SKU: 487941",
        "SKU 487941 на 2 года", "487941 продление", "не SKU 487941",
        "SKU 487941 не продление", "SKU 487941 или SKU 487942",
        "SKU 487941 новая лицензия", "купить 487941", "SKU 487941\nбез Windows",
    ],
)
def test_a2_absent_partial_and_longer_requests_are_not_consumed(fixture_products, query):
    assert resolve_exact_sku(query, fixture_products) is None


@pytest.mark.parametrize(
    "sku",
    ["365", "2019", "2024", "5", "5.0", "5,0", "v5", "V5.0", "1.2.3-rc.1+build.7"],
)
def test_a2_synthetic_bare_family_year_and_release_tokens_require_explicit_marker(sku):
    products = [synthetic_product(sku)]
    assert resolve_exact_sku(sku, products) == resolved(sku, None, ambiguous=True)
    assert resolve_exact_sku(f"SKU {sku}", products) == resolved(sku, explicit=True)
    assert resolve_exact_sku(sku, []) is None


def test_a2_synthetic_identical_rows_keep_identity():
    product = synthetic_product(raw_fields={"fields": {"price": ["0"]}})
    product.variants.append(deepcopy(product.variants[0]))
    before = deepcopy(product)
    assert resolve_exact_sku("SKU Novel-008901", [product]) == resolved(
        "Novel-008901", explicit=True
    )
    assert product == before


@pytest.mark.parametrize(
    "field,value",
    [
        ("name", "Different source offer"), ("url", "https://example.test/different"),
        ("price", 12), ("oldprice", 20), ("currency", "USD"), ("available", True),
        ("params", [{"name": "Версия", "value": "8.0", "unit": None}]),
        ("picture", "https://example.test/image"), ("vendor_code", "different"),
        ("description", "Different source description"),
        ("raw_fields", {"fields": {"sales_notes": ["different"]}}),
    ],
)
def test_a2_synthetic_contradictory_duplicate_rows_are_ambiguous(field, value):
    product = synthetic_product()
    duplicate = deepcopy(product.variants[0])
    setattr(duplicate, field, value)
    product.variants.append(duplicate)
    for variants in (product.variants[:], list(reversed(product.variants))):
        product.variants = variants
        before = deepcopy(product)
        assert resolve_exact_sku("SKU Novel-008901", [product]) == resolved(
            "Novel-008901", None, explicit=True, ambiguous=True
        )
        assert product == before


def test_a2_synthetic_mutable_catalogue_is_read_afresh():
    products = [synthetic_product()]
    assert resolve_exact_sku("Novel-008901", products) == resolved("Novel-008901")
    products[0].variants[0].sku = "changed"
    assert resolve_exact_sku("Novel-008901", products) is None
    assert resolve_exact_sku("changed", products) == resolved("changed")
    products[0].product_key = "synthetic:changed"
    assert resolve_exact_sku("changed", products) == resolved("changed", "synthetic:changed")
    products.append(synthetic_product("changed", "synthetic:two"))
    assert resolve_exact_sku("changed", products) == resolved("changed", None, ambiguous=True)
    products.clear()
    assert resolve_exact_sku("changed", products) is None


@pytest.mark.parametrize(
    "sku,altered",
    [
        ("654321", "65432"),
        ("AbC-009", "abc-009"),
        ("Ключ-Ё7", "Ключ-Е7"),
        ("clé-7", "cle\u0301-7"),
        ("４８７９４１", "487941"),
        ("Part‐007", "Part-007"),
        ("id/007.03", "id/7.3"),
    ],
)
def test_a1_a2_synthetic_case_unicode_and_punctuation_stay_literal(sku, altered):
    product = synthetic_product(sku)
    before = deepcopy(product)
    for query, explicit in (
        (sku, False), (f"\u2003{sku}\u00a0", False),
        (f" \tSkU\u00a0{sku}\n", True),
    ):
        assert resolve_exact_sku(query, [product]) == resolved(sku, explicit=explicit)
    assert resolve_exact_sku(altered, [product]) is None
    assert resolve_exact_sku(f"SKU {altered}", [product]) is None
    assert product == before


@pytest.mark.parametrize("query", ["ſKU Novel-008901", "ＳＫＵ Novel-008901"])
def test_a2_synthetic_unicode_lookalikes_do_not_become_sku_markers(query):
    assert resolve_exact_sku(query, [synthetic_product()]) is None


def test_a2_synthetic_repeated_product_key_requires_agreeing_source_rows():
    one = synthetic_product(raw_fields={"fields": {"price": ["0"]}})
    two = deepcopy(one)
    for products in ([one, two], [two, one]):
        assert resolve_exact_sku("Novel-008901", products) == resolved("Novel-008901")
    two.variants[0].raw_fields["fields"]["price"] = ["0.0"]
    for products in ([one, two], [two, one]):
        before = deepcopy(products)
        assert resolve_exact_sku("Novel-008901", products) == resolved(
            "Novel-008901", None, ambiguous=True
        )
        assert products == before


@pytest.mark.parametrize("query", ["365", "2019", "2024", "5.0", "SKU 5.0"])
def test_a2_nonexistent_guarded_tokens_are_unresolved_in_genuine_fixture(fixture_products, query):
    assert resolve_exact_sku(query, fixture_products) is None
