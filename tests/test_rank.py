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
