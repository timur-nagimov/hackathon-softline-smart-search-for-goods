"""Raw keyboard evidence regressions; synthetic controls unless marked genuine."""

import os
from pathlib import Path

import pytest

from search.build import load_products
from search.feed import parse_feed
from search.models import Product
from search.normalize import correct_layout, normalize
from search.understand import understand


def keys(result):
    return {entity["product_key"] for entity in result.entities if entity["kind"] == "product"}


def test_a1_rebus_comma_key():
    product = Product("synthetic:rebus", "Ребус")
    result = understand("ht,ec", [product])
    assert result.intent == "product"
    assert keys(result) == {product.product_key}
    assert result.normalized == "ht ec"
    assert result.entities[0]["mechanism"] == "layout"


def test_a1_genuine_rebus_sov():
    if index := os.environ.get("SEARCH_PUNCTUATION_PRODUCTS"):
        products = load_products(index)
    else:
        # Genuine-name control from the catalog contract, not a fabricated feed row.
        products = [Product("synthetic:rebus-sov", "РЕБУС-СОВ")]
    product = next(p for p in products if p.name == "РЕБУС-СОВ")
    if os.environ.get("SEARCH_PUNCTUATION_PRODUCTS"):
        assert product.product_key == "group:415928"
    result = understand("ht,ec-cjd", products)
    assert keys(result) == {product.product_key}
    assert result.intent == "product"
    assert result.entities[0]["mechanism"] == "layout"


@pytest.mark.parametrize("name", ["Бюро", "Журнал", "Эшелон", "Хранилище", "Объект", "Ёлка", "Эх"])
def test_a2_novel_punctuation_keys(name):
    product = Product("synthetic:punctuation", name)
    query = correct_layout(name, "ru_to_en")
    assert any(char in query for char in ",.;'[]`")
    result = understand(query, [product])
    assert keys(result) == {product.product_key}
    assert result.intent == "product"
    assert result.normalized == normalize(query)
    assert result.entities[0]["mechanism"] == "layout"


@pytest.mark.parametrize("term", ["на 3 года", "на 36 месяцев"])
def test_a2_corrected_specific_identity_retains_native_constraints(term):
    products = [
        Product("synthetic:short", "Журнал"),
        Product("synthetic:specific", "Журнал Объект"),
    ]
    query = correct_layout(products[1].name, "ru_to_en")
    query += f" CSP5.0 2024 для 9 пользователей и 7 устройств на Linux {term} продление"
    result = understand(query, products)
    assert keys(result) == {products[1].product_key}
    assert result.entities[0]["mechanism"] == "layout"
    assert result.normalized == normalize(query)
    assert result.constraints == {
        "version": "5.0", "year": 2024, "users": 9, "devices": 7,
        "os": ["Linux"], "duration_months": 36, "license_type": "renewal",
    }


@pytest.mark.parametrize("edition", ["коммон", "спешиал"])
def test_a2_corrected_explicit_edition_precedes_selection(edition):
    product = Product("synthetic:edition", "Журнал спешиал едитион")
    query = correct_layout(f"Журнал {edition} едитион", "ru_to_en")
    result = understand(query, [product, Product("synthetic:short", "Журнал")])
    assert keys(result) == ({product.product_key} if edition == "спешиал" else set())
    expected = "speshial edition" if edition == "спешиал" else "kommon edition"
    assert result.constraints == {"edition": expected}
    assert "typo" not in result.mechanisms


def test_a2_whole_wrong_layout_query_recovers_purchase_constraints():
    product = Product("synthetic:qualified", "Журнал Объект")
    query = correct_layout(
        "купить Журнал Объект 5.0 2024 для 6 компьютеров на 2 года новая лицензия на винде",
        "ru_to_en",
    )
    result = understand(query, [product])
    assert keys(result) == {product.product_key}
    assert result.constraints == {
        "version": "5.0", "year": 2024, "devices": 6, "duration_months": 24,
        "license_type": "new", "os": ["Windows"],
    }
    assert result.normalized == normalize(query)
    assert result.entities[0]["mechanism"] == "layout"


def test_a2_original_native_edition_guard_survives_punctuation_correction():
    products = [
        Product("synthetic:short", "Журнал"),
        Product("synthetic:edition", "Журнал Special Edition"),
    ]
    query = correct_layout("Журнал", "ru_to_en") + " Common Edition для 11 пользователей"
    result = understand(query, products)
    assert result.entities == []
    assert result.constraints == {"edition": "common edition", "users": 11}
    assert "layout" in result.mechanisms
    assert "typo" not in result.mechanisms


@pytest.mark.parametrize("query", ["ht,ec", ";ehyfk", "ht,ec-cjd"])
def test_a2_exact_native_catalog_name_wins(query):
    products = [
        Product("synthetic:corrected", correct_layout(query, "en_to_ru")),
        Product("synthetic:literal", query),
    ]
    result = understand(query, products)
    assert keys(result) == {products[1].product_key}
    assert result.entities[0]["mechanism"] == "exact"
    assert "layout" not in result.mechanisms


@pytest.mark.parametrize("query", ["", "  ", "!?", "123,45", "неизвестныйзапрос"])
def test_a2_unrecognized_input_stays_unknown(query):
    result = understand(query, [Product("synthetic:unrelated", "Объект")])
    assert result.intent == "unknown"
    assert result.entities == []
    assert result.normalized == normalize(query)


def test_a2_existing_native_catalog_identity():
    products = parse_feed(Path(__file__).parent / "fixtures" / "feed_sample.xml")
    result = understand("КриптоПро CSP5.0 на 2 года", products)
    assert keys(result) == {"group:22268"}
    assert result.constraints == {"version": "5.0", "duration_months": 24}
    assert "layout" not in result.mechanisms
