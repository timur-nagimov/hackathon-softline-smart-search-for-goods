"""Resolved-identity suggestions; genuine fixture by default, optional full catalogue."""

import os
from copy import deepcopy
from pathlib import Path

import pytest

from search.build import load_products
from search.feed import parse_feed
from search.models import Product, Variant
from search.normalize import correct_layout
from search.suggest import suggest


@pytest.fixture(scope="module")
def catalog():
    if path := os.environ.get("SEARCH_PLAN_PRODUCTS"):
        return load_products(path)
    return parse_feed(Path(__file__).parent / "fixtures/feed_sample.xml")


def assert_cards(response, products, expected):
    cards = response["products"]
    assert {card["product_key"] for card in cards} == set(expected)
    assert len(cards) == len(expected)
    by_key = {p.product_key: p for p in products}
    for card in cards:
        product = by_key[card["product_key"]]
        assert card["name"] == product.name
        assert any(
            (card["price"], card["url"], card["picture"])
            == (v.price, v.url, v.picture or product.picture)
            for v in product.variants
        )
        assert card["explanation"]


@pytest.mark.parametrize(
    ("query", "key"),
    [
        ("Microsoft 365 Business Standard", "group:169704"),
        ("Microsoft 365 бизнес стандарт", "group:169704"),
        ("Microsoft 365 Personal", "group:283494"),
        ("Microsoft 365 Персональный", "group:283494"),
        ("Microsoft Office 2024 для дома и бизнеса", "group:391338"),
        ("Microsoft Office для дома и бизнеса 2024", "group:391338"),
        ("Microsoft 365 Business Basic", "group:65743"),
        ("365", "group:165034"),
    ],
)
def test_a1_genuine_translated_plan_and_display_prefix(catalog, query, key):
    response = suggest(query, catalog)
    assert_cards(response, catalog, [key])


@pytest.mark.parametrize(
    "query",
    [
        "Microsoft 365 Business Premium",
        "Microsoft 365 Personal Plus",
        "Microsoft Office 2021 для дома и бизнеса",
        "Microsoft 365 Business Standard Extra",
        "Microsoft Office Standard 2024",
        "Astra Linux Common edtion",
        "Astra Linux 2024 Common edtion",
        "Astra Linux version 1.8 Common edtion",
    ],
)
@pytest.mark.parametrize("layout", [False, True])
def test_a2_absent_identity_and_corrected_forms_stay_empty(catalog, query, layout):
    if layout:
        query = correct_layout(query.casefold(), "en_to_ru")
    assert suggest(query, catalog) == {"queries": [], "categories": [], "products": []}


@pytest.mark.parametrize("query", ["КриптоПро CSP 5.0", "Программа КриптоПро CSP 5.0"])
def test_a3_genuine_singleton_display_prefix(catalog, query):
    products = [next(p for p in catalog if p.product_key == "group:22268")]
    assert_cards(suggest(query, products), products, ["group:22268"])


@pytest.mark.parametrize("query", ["КриптоПро CSP 6.0", "КриптоПро CSP 5.0 Extra"])
def test_a3_no_unknown_version_or_identity_broadening(catalog, query):
    products = [next(p for p in catalog if p.product_key == "group:22268")]
    assert not suggest(query, products)["products"]


def synthetic_product(key, name, snapshot="A", price=None):
    return Product(
        key,
        name,
        variants=[
            Variant(
                snapshot + key,
                name,
                f"https://example.test/{snapshot}/{key}",
                price=price,
                available=True,
                picture=f"https://example.test/{snapshot}.png",
            )
        ],
    )


def synthetic_knowledge(directory):
    # Synthetic source vocabulary only; never new production knowledge rows.
    (directory / "aliases.yaml").write_text(
        "schema_version: 1\nentries:\n"
        "  - id: synthetic-suite\n    type: alias\n    source: Nebula Suite\n"
        "    target: family:Nebula Suite\n    direction: source_to_target\n"
        "    source_url: catalog\n    verified_on: '2026-11-26'\n"
        "    verified_by: synthetic-test\n    evidence_status: proposed\n"
        "    scope: Synthetic family only\n    note: Synthetic regression\n"
    )


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("Nebula Suite Team", ["synthetic:team"]),
        ("Nebula Suite Командный", ["synthetic:team"]),
        ("Nebula Suite Basic 2024", ["synthetic:basic"]),
        ("Nebula Suite Basic 2021", []),
        ("Nebula Suite Team Extra", []),
        ("Nebula Suite Basic Deluxe 2024", []),
        ("Nebula Suite Enterprise", []),
    ],
)
def test_a1_a3_novel_synthetic_translated_and_prefixed_identities(tmp_path, query, expected):
    synthetic_knowledge(tmp_path)
    products = [
        synthetic_product("synthetic:team", "Nebula Suite Team (Командный)"),
        synthetic_product("synthetic:basic", "Облачная платформа Nebula Suite Basic 2024"),
    ]
    assert_cards(suggest(query, products, tmp_path), products, expected)


def test_a2_resolved_identity_snapshot_and_response_isolation(tmp_path):
    synthetic_knowledge(tmp_path)
    a = [synthetic_product("synthetic:team", "Nebula Suite Team (Командный)")]
    b = [synthetic_product("synthetic:team", "Nebula Suite Team (Командный)", "B", 91)]
    before = deepcopy((a, b))
    for products in (a, b, a, b):
        response = suggest("Nebula Suite Командный", products, tmp_path)
        assert_cards(response, products, ["synthetic:team"])
        response["products"][0]["sources"][0]["scope"] = "changed"
        response["queries"].clear()
        again = suggest("Nebula Suite Командный", products, tmp_path)
        assert again["products"][0]["sources"][0]["scope"] != "changed"
        assert again["queries"]
    assert (a, b) == before


def test_a3_resolved_identity_selects_own_version_sku():
    # Synthetic mixed-version SKU control using genuine CSP identity knowledge.
    product = synthetic_product("group:22268", "Программа КриптоПро CSP 5.0", price=41)
    product.variants.append(
        Variant("cheap-4", "КриптоПро CSP 4.0", "https://example.test/4", price=1, available=True)
    )
    for query in ("КриптоПро CSP 5.0", "Программа КриптоПро CSP 5.0"):
        card = suggest(query, [product])["products"][0]
        assert card["url"] == product.variants[0].url
        assert card["price"] == 41
