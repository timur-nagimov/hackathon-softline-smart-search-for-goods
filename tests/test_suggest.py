"""Suggestion entry-point checks: genuine fixture plus clearly synthetic edge cases."""

from pathlib import Path

import pytest

import search.suggest as module
from search.feed import parse_feed
from search.models import Product, Variant
from search.suggest import clear_cache, suggest


@pytest.fixture(scope="module")
def catalogue():
    return parse_feed(Path(__file__).parent / "fixtures/feed_sample.xml")


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("аст", "Astra Linux"),
        ("фыек", "Astra Linux"),
        ("каспер", "Kaspersky"),
        ("криптоп", "КриптоПро"),
        ("мдае", "MDaemon"),
        ("серв", "Сервер"),
    ],
)
def test_a1_real_grouped_prefixes(catalogue, query, expected):
    result = suggest(query, catalogue)
    assert set(result) == {"queries", "categories", "products"}
    assert all(result.values())
    assert any(expected in p["name"] for p in result["products"])
    by_key = {p.product_key: p for p in catalogue}
    for card in result["products"]:
        product = by_key[card["product_key"]]
        selected = next(v for v in product.variants if v.url == card["url"])
        assert card["price"] == selected.price
        assert card["picture"] == (selected.picture or product.picture)
        assert card["explanation"] and card["price_label"]
        if selected.price is None:
            assert card["price_label"] == "Цена по запросу"
    assert len({p["product_key"] for p in result["products"]}) == len(result["products"])


def synthetic(key, name, **kwargs):
    return Product(
        "synthetic:" + key,
        name,
        variants=[Variant("sku:" + key, name, "https://example.test/" + key)],
        **kwargs,
    )


def test_a1_first_letter_empty_and_limits(catalogue):
    assert suggest("а", catalogue)["products"]
    for q in ("", "  ", "--"):
        assert suggest(q, catalogue) == {"queries": [], "categories": [], "products": []}
    assert all(len(group) <= 2 for group in suggest("а", catalogue, limit=2).values())
    assert not any(suggest("а", catalogue, limit=0).values())


def test_a2_novel_typo_and_exact_precedence():
    products = [synthetic("exact", "Velox Suite"), synthetic("other", "Velux Suite")]
    exact = suggest("velox", products)["products"]
    assert [p["product_key"] for p in exact] == ["synthetic:exact"]
    assert exact[0]["mechanism"] == "exact"
    typo = suggest("veloz", products)["products"]
    assert typo[0]["product_key"] == "synthetic:exact"
    assert typo[0]["mechanism"] == "typo"
    assert not suggest("zzqx", products)["products"]
    assert not suggest("velo7", products)["products"]
    assert not suggest("vex", products)["products"]  # Too short for fuzzy correction.
    assert suggest("veolx", products)["products"][0]["mechanism"] == "typo"


def test_a2_cache_reused_and_response_independent(catalogue, monkeypatch):
    clear_cache()
    suggest("аст", catalogue)

    def forbidden(*args, **kwargs):
        raise AssertionError("catalogue understanding rebuilt per keystroke")

    monkeypatch.setattr(module, "understand", forbidden)
    result = suggest("мдае", catalogue)
    result["products"][0]["sources"].clear()
    assert suggest("мдае", catalogue)["products"][0]["sources"]
    assert suggest("серв", catalogue)["products"]


def test_a2_scoped_historical_prefix_keeps_explicit_plan():
    # Synthetic products exercise genuine sourced Office plan history.
    products = [
        synthetic("personal", "Office 365 Personal"),
        synthetic("business", "Office 365 Business Premium"),
        Product(
            "group:165034",
            "Microsoft 365 Family",
            variants=[Variant("family", "Microsoft 365 Family", "https://example.test/family")],
        ),
        synthetic("modern", "Microsoft 365 Personal"),
    ]
    cards = suggest("Office 365 Pers", products)["products"]
    assert cards[0]["product_key"] == "synthetic:personal"
    assert cards[0]["mechanism"] == "exact"
    assert not any(p["product_key"] in {"synthetic:business", "group:165034"} for p in cards)
    # A longer explicit edition cannot be redirected by the short organiser alias.
    products.append(synthetic("common", "Astra Linux Common Edition"))
    assert suggest("astra linux comm", products)["products"][0]["product_key"] == "synthetic:common"


def test_a2_novel_scoped_plan_history_and_successor_order():
    products = [
        synthetic("old", "Office 365 Business Premium"),
        synthetic("standard", "Microsoft 365 Business Standard"),
        synthetic("premium", "Microsoft 365 Business Premium"),
        synthetic("apps", "Microsoft 365 Apps for business"),
        synthetic("kis", "Kaspersky Internet Security"),
        synthetic("standard-av", "Kaspersky Standard"),
    ]
    cards = suggest("office 365 business pre", products)["products"]
    assert [p["product_key"] for p in cards] == ["synthetic:old", "synthetic:standard"]
    assert cards[0]["mechanism"] == "exact"
    assert cards[1]["mechanism"] == "former_name"
    assert cards[1]["sources"][0]["scope"]
    cards = suggest("kaspersky internet sec", products)["products"]
    assert [p["product_key"] for p in cards] == ["synthetic:kis", "synthetic:standard-av"]
    assert cards[1]["mechanism"] == "successor"
    assert "Преемник" in cards[1]["explanation"]


@pytest.mark.parametrize(
    "query", ["max patrol vm", "maxpatrol vm", "maxpatrol v", "max patrol siem"]
)
def test_a2_unavailable_scoped_identity_cannot_become_epp_typo(query):
    # Synthetic catalogue deliberately lacks VM and SIEM; genuine knowledge
    # distinguishes them from the organiser's shorter MaxPatrol -> EPP alias.
    products = [
        Product(
            "group:437421",
            "MaxPatrol Endpoint Protection Platform",
            variants=[Variant("epp", "MaxPatrol EPP", "https://example.test/epp")],
        )
    ]
    result = suggest(query, products)
    assert result == {"queries": [], "categories": [], "products": []}
    assert suggest("max patrol", products)["products"][0]["product_key"] == "group:437421"


def test_a2_resolved_scoped_identity_still_suggests_its_own_product():
    products = [synthetic("vm", "MaxPatrol VM"), synthetic("epp", "MaxPatrol EPP")]
    result = suggest("max patrol vm", products)
    assert [p["product_key"] for p in result["products"]] == ["synthetic:vm"]
    assert result["products"][0]["mechanism"] != "typo"


def test_a1_semantic_scope_excludes_incidental_ancestry():
    products = [
        synthetic("server", "Rack-сервер Synthetic", product_type="электроника"),
        synthetic(
            "chassis",
            "Шасси сервера",
            product_type="электроника",
            category_path=["Серверы и опции"],
        ),
        synthetic("software", "Windows Server 2025", category_path=["Серверы"]),
        synthetic("service", "Сервис-Склад 10"),
        synthetic("platform", "Серверная платформа", product_type="электроника"),
    ]
    cards = suggest("серв", products)["products"]
    assert [p["product_key"] for p in cards] == ["synthetic:server"]
    assert any(
        c["category_id"] == "category:servers" for c in suggest("серв", products)["categories"]
    )
    assert suggest("сервис", products)["products"][0]["product_key"] == "synthetic:service"
    assert suggest("серверная п", products)["products"][0]["product_key"] == "synthetic:platform"


def test_a1_family_translit_and_honest_selected_price():
    p = synthetic("mail", "MDaemon Email Server", category_ids=["mail"], category_path=["Почта"])
    p.variants[0].picture = "https://example.test/mail.png"
    p.variants.append(
        Variant(
            "unavailable", "cheap synthetic", "https://example.test/cheap", price=5, available=False
        )
    )
    p.variants[0].available = True
    incidental = synthetic("compat", "Backup for MDaemon", category_path=["Почта"])
    cards = suggest("мдае", [p, incidental])["products"]
    assert [card["product_key"] for card in cards] == [p.product_key]
    card = cards[0]
    assert card["mechanism"] == "translit"
    assert card["price"] is None and card["price_label"] == "Цена по запросу"
    assert card["picture"] == p.variants[0].picture
    assert card["url"] == p.variants[0].url
    assert card["sources"][0]["scope"]


def test_a1_known_price_uses_selected_currency():
    product = synthetic("currency", "Synthetic Currency")
    product.variants[0].price = 25
    product.variants[0].currency = "USD"
    card = suggest("synthetic curr", [product])["products"][0]
    assert card["price"] == 25
    assert card["price_label"] == "25 USD"
