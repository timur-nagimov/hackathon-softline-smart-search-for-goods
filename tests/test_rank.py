"""Synthetic catalogues isolate scoring, licence and evidence rules."""

import json
import sqlite3
from copy import deepcopy

from search.models import Product, Variant
from search.rank import search


def variant(sku, **kwargs):
    return Variant(
        sku, kwargs.pop("name", "Synthetic licence"), f"https://example.test/{sku}", **kwargs
    )


def test_synthetic_constraints_dominate_stock_price_and_variant_order():
    product = Product(
        "synthetic:csp",
        "Test CSP",
        variants=[
            variant(
                "wrong-version",
                name="Test CSP 4.0 2024 на 10 устройств на 2 года новая лицензия",
                available=True,
                price=1,
            ),
            variant(
                "wrong-term",
                name="Test CSP 5.0 2024 на 10 устройств на 1 год новая лицензия",
                available=True,
                price=2,
            ),
            variant(
                "correct",
                name="Test CSP 5.0 2024 на 10 устройств на 2 года новая лицензия",
                price=300,
            ),
        ],
    )
    before = deepcopy(product)
    card = search("Test CSP 5.0 2024 на 10 устройств на 2 года новая лицензия", [product])[
        "results"
    ][0]
    assert card["selected_sku"] == "correct"
    assert card["price"] == 300
    assert set(card["constraint_status"].values()) == {"match"}
    assert product == before
    assert sum(card["score_components"].values()) == card["score"]
    json.dumps(card, allow_nan=False)


def test_synthetic_unknown_constraints_are_not_proof():
    product = Product("synthetic:p", "Test Package", variants=[variant("unknown")])
    card = search("Test Package на 20 пользователей на Linux продление", [product])["results"][0]
    assert set(card["constraint_status"].values()) == {"unknown"}
    assert "требуют проверки" in card["explanation"]


def test_synthetic_novel_accessory_query_overrides_generic_server_entity():
    products = [
        Product("synthetic:rack", "Сервер Rack", product_type="электроника"),
        Product("synthetic:power", "Блок питания для сервера 900W", product_type="электроника"),
        Product("synthetic:os", "Серверная ОС"),
        Product("synthetic:other", "Notebook", product_type="электроника"),
    ]
    response = search("блок питания для сервера 900W", products)
    assert response["results"][0]["product_key"] == "synthetic:power"
    assert response["understanding"]["intent"] in {"product", "hardware_category"}
    assert response["relevant_count"] == 1


def test_synthetic_weighted_bm25_and_quoted_input(tmp_path):
    products = [
        Product("synthetic:name", "Quasar"),
        Product("synthetic:description", "Tool", description="Quasar"),
        Product("synthetic:other", "Elsewhere"),
        Product("synthetic:four", "Fourth"),
    ]
    with sqlite3.connect(tmp_path / "search.sqlite3") as db:
        db.execute(
            "CREATE VIRTUAL TABLE products_fts USING fts5("
            "product_key UNINDEXED,name,vendor,aliases,category,description)"
        )
        db.executemany(
            "INSERT INTO products_fts VALUES (?,?,?,?,?,?)",
            [(p.product_key, p.name, p.vendor, "", "", p.description) for p in products],
        )
    response = search('Quasar OR " *', products, index_dir=tmp_path)
    assert response["results"][0]["product_key"] == "synthetic:name"
    assert response["results"][0]["score_components"]["full_text"] > 0
    assert len(response["results"]) == 4


def test_synthetic_historical_exact_beats_rename_successor_is_separate():
    products = [
        Product("synthetic:old", "Office 365 Business Essentials"),
        Product("synthetic:current", "Microsoft 365 Business Basic"),
        Product("synthetic:kis", "Kaspersky Internet Security"),
        Product("synthetic:standard", "Kaspersky Standard"),
    ]
    response = search("Office 365 Business Essentials на Linux продление", products)
    assert response["results"][0]["product_key"] == "synthetic:old"
    assert response["understanding"]["constraints"] == {"os": ["Linux"], "license_type": "renewal"}
    response = search("Kaspersky Internet Security", products)
    assert response["results"][0]["product_key"] == "synthetic:kis"
    successor = next(c for c in response["results"] if c["product_key"] == "synthetic:standard")
    assert successor["section"] == "Альтернатива"
    assert "Преемник" in successor["explanation"]


def test_synthetic_explicit_edition_platform_and_version_are_preserved():
    products = [
        Product("group:437421", "MaxPatrol EPP"),
        Product(
            "synthetic:vm",
            "MaxPatrol VM 2.0",
            variants=[
                variant("vm", name="MaxPatrol VM 2.0 Linux на 15 пользователей на 2 года продление")
            ],
        ),
        Product("synthetic:siem", "MaxPatrol SIEM 10"),
        Product("synthetic:historical", "Office 365 Business Premium"),
    ]
    response = search(
        "max patrol vm 2.0 на Linux для 15 пользователей на 2 года продление", products
    )
    card = response["results"][0]
    assert card["product_key"] == "synthetic:vm"
    assert card["constraint_status"] == {
        "version": "match",
        "os": "match",
        "users": "match",
        "duration_months": "match",
        "license_type": "match",
    }
    assert "group:437421" not in {c["product_key"] for c in response["results"] if c["relevant"]}


def test_built_fixture_index_uses_real_grouped_cards(tmp_path):
    from pathlib import Path

    from search.build import build_index, load_products

    build_index(Path(__file__).parent / "fixtures/feed_sample.xml", tmp_path / "index")
    products = load_products(tmp_path / "index")
    response = search("крипто про csp 5.0", products, index_dir=tmp_path / "index")
    card = response["results"][0]
    assert card["product_key"] == "group:22268"
    assert card["constraint_status"]["version"] == "match"
    assert card["score_components"]["full_text"] > 0
    assert card["selected_sku"] == card["variants"][0]["sku"]


def test_synthetic_missing_explicit_edition_is_not_resurrected_by_fts_alias(tmp_path):
    product = Product("group:437421", "MaxPatrol EPP")
    with sqlite3.connect(tmp_path / "search.sqlite3") as db:
        db.execute(
            "CREATE VIRTUAL TABLE products_fts USING fts5("
            "product_key UNINDEXED,name,vendor,aliases,category,description)"
        )
        db.execute(
            "INSERT INTO products_fts VALUES (?,?,?,?,?,?)",
            (product.product_key, product.name, "", "max patrol", "", ""),
        )
    response = search("max patrol vm на Linux", [product], index_dir=tmp_path)
    assert response["relevant_count"] == 0
    assert response["results"][0]["section"].startswith("Популярное")


def test_synthetic_count_ranges_do_not_select_underlicensed_sku():
    def params(value):
        return [{"name": "К-во пользователей до", "value": value, "unit": None}]

    product = Product(
        "synthetic:range",
        "Range Package",
        variants=[
            variant(
                "small", price=1, params=params("9"), description="К-во пользователей от 5 до 9"
            ),
            variant(
                "suitable",
                price=100,
                params=params("14"),
                description="К-во пользователей от 10 до 14",
            ),
        ],
    )
    card = search("Range Package для 12 пользователей", [product])["results"][0]
    assert card["selected_sku"] == "suitable"
    assert card["constraint_status"] == {"users": "match"}


def test_synthetic_exact_history_survives_missing_licence_metadata():
    products = [
        Product("synthetic:old", "Office 365 Business Essentials"),
        Product(
            "synthetic:new",
            "Microsoft 365 Business Basic",
            variants=[
                variant(
                    "new",
                    name="Microsoft 365 Business Basic Linux на 12 пользователей "
                    "на 2 года продление",
                )
            ],
        ),
    ]
    card = search(
        "Office 365 Business Essentials на Linux для 12 пользователей на 2 года продление", products
    )["results"][0]
    assert card["product_key"] == "synthetic:old"
    assert set(card["constraint_status"].values()) == {"unknown"}


def test_synthetic_fallback_is_curated_by_actual_category_without_claiming_relation():
    products = [
        Product("synthetic:requested", "Requested Package", category_ids=["os"]),
        Product("synthetic:related", "Another OS", category_ids=["os"]),
        Product("synthetic:other", "Other Package", category_ids=["unrelated"]),
        Product("synthetic:fourth", "Fourth Package", category_ids=["unrelated"]),
    ]
    response = search("Requested Package", products, limit=1)
    related = response["results"][1]
    assert related["product_key"] == "synthetic:related"
    assert related["section"].startswith("Популярное") and not related["relevant"]
    assert related["score_components"]["category_context"] == 8
    assert response["relevant_count"] == 1
    assert response["recommendations"] == []
