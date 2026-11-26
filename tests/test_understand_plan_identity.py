"""Plan/edition identity checks on genuine feed rows; synthetic controls are labelled."""

import os
from pathlib import Path

import pytest

from search.build import load_products
from search.feed import parse_feed
from search.models import Product
from search.normalize import correct_layout
from search.rank import search
from search.understand import understand


@pytest.fixture(scope="module")
def catalog():
    if path := os.environ.get("SEARCH_PLAN_PRODUCTS"):
        return load_products(path)
    return parse_feed(Path(__file__).parent / "fixtures" / "feed_sample.xml")


def keys(result):
    return {entity["product_key"] for entity in result.entities if "product_key" in entity}


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("Microsoft 365 Business Standard", "group:169704"),
        ("Microsoft 365 бизнес стандарт", "group:169704"),
        ("Microsoft 365 Personal", "group:283494"),
        ("Microsoft 365 Personal (Персональный)", "group:283494"),
        ("Microsoft 365 Family", "group:165034"),
        ("Microsoft 365 Business Basic", "group:65743"),
        ("Облачная платформа Microsoft 365 Business Basic", "group:65743"),
        ("Microsoft 365 F3", "group:255172"),
    ],
)
@pytest.mark.parametrize("qualifier", ["", " на 9 пользователей на 2 года продление"])
def test_a1_specific_plan_and_purchase_constraints(catalog, query, expected, qualifier):
    result = understand(query + qualifier, catalog)
    assert keys(result) == {expected}
    assert result.intent == "product"
    if qualifier:
        assert result.constraints == {"users": 9, "duration_months": 24, "license_type": "renewal"}


@pytest.mark.parametrize(
    "query",
    ["Microsoft 365 Business Premium", "Microsoft 365 F5", "Microsoft 365 Personal Plus"],
)
def test_a1_missing_plan_is_not_another_plan(catalog, query):
    result = understand(query + " для 7 устройств на Linux", catalog)
    assert result.entities == []
    assert result.constraints == {"devices": 7, "os": ["Linux"]}
    assert "typo" not in result.mechanisms


@pytest.mark.parametrize(
    ("query", "year", "expected"),
    [
        ("Microsoft Office 2021 для дома и бизнеса", 2021, set()),
        ("Microsoft Office 2024 для дома и бизнеса", 2024, {"group:391338"}),
        ("Microsoft Office для дома и бизнеса 2024", 2024, {"group:391338"}),
        ("Microsoft Office 2021 для дома и учебы", 2021, set()),
        ("Microsoft Office 2024 для дома и учебы", 2024, {"group:391335"}),
        ("Microsoft Office Standard 2021", 2021, {"group:284105"}),
        ("Microsoft Office Standard 2024", 2024, set()),
    ],
)
def test_a2_suite_edition_and_year_remain_one_identity(catalog, query, year, expected):
    result = understand(query + " для 3 устройств новая лицензия", catalog)
    assert keys(result) == expected
    assert result.constraints == {"year": year, "devices": 3, "license_type": "new"}
    if not expected:
        assert result.entities == []
        assert "typo" not in result.mechanisms


def test_a2_generic_controls(catalog):
    assert keys(understand("365", catalog)) == {"group:165034"}
    assert "group:165034" in keys(understand("Microsoft 365", catalog))
    assert len(keys(understand("Microsoft 365", catalog))) >= 6
    assert "group:391338" in keys(understand("Microsoft Office", catalog))
    assert keys(understand("Microsoft Office для дома и бизнеса", catalog)) == {"group:391338"}


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("microsoft 365 personal", {"group:283494"}),
        ("microsoft 365 business premium", set()),
        ("microsoft office 2021 для дома и бизнеса", set()),
    ],
)
def test_corrected_layout_preserves_qualified_identity(catalog, query, expected):
    result = understand(correct_layout(query, "en_to_ru"), catalog)
    assert keys(result) == expected
    assert "layout" in result.mechanisms


def test_a1_public_search_keeps_plan_identity(catalog):
    response = search("Microsoft 365 Business Standard на 9 пользователей", catalog)
    assert response["results"][0]["product_key"] == "group:169704"
    assert response["understanding"]["constraints"]["users"] == 9
    assert {e["product_key"] for e in response["understanding"]["entities"]} == {"group:169704"}


def test_a2_public_search_does_not_claim_an_unavailable_suite(catalog):
    response = search("Microsoft Office 2021 для дома и бизнеса", catalog)
    assert response["understanding"]["entities"] == []
    assert response["understanding"]["constraints"]["year"] == 2021
    assert len(response["results"]) >= 4
    assert all(card["section"] != "Точное совпадение" for card in response["results"])


def test_synthetic_edition_availability_and_exact_priority(catalog):
    # Explicitly synthetic availability; no claim that these plans exist in the feed.
    premium = Product("synthetic:premium", "Microsoft 365 Business Premium")
    suite = Product("synthetic:suite", "Microsoft Office 2021 для дома и бизнеса")
    products = [*catalog, premium, suite]
    assert keys(understand(premium.name, products)) == {premium.product_key}
    assert keys(understand(suite.name, products)) == {suite.product_key}
