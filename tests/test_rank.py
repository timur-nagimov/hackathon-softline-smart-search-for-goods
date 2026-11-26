"""Synthetic catalogues isolate scoring, licence and evidence rules."""

import json
import sqlite3
from copy import deepcopy

import pytest
import yaml

from search.knowledge import load_knowledge
from search.models import Product, QueryUnderstanding, Variant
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


@pytest.mark.parametrize("evidence", ["parameter", "russian_title", "english_title"])
@pytest.mark.parametrize("requested", ["4", "5"])
def test_synthetic_integer_versions_select_matching_sku_before_price(evidence, requested):
    variants = []
    for version, price in [("4", 1), ("5", 100)]:
        name = "Synthetic Vault на 10 устройств"
        params = []
        if evidence == "parameter":
            params = [{"name": "Версия", "value": version, "unit": None}]
        else:
            name += f" {'версия' if evidence == 'russian_title' else 'version'} {version}"
        variants.append(
            variant(f"v{version}", name=name, price=price, available=True, params=params)
        )
    product = Product("synthetic:vault", "Synthetic Vault", variants=variants)
    response = search(f"Synthetic Vault версия {requested}", [product])
    assert response["understanding"]["constraints"] == {"version": requested}
    card = response["results"][0]
    assert card["selected_sku"] == f"v{requested}"
    assert card["constraint_status"] == {"version": "match"}
    assert [v["sku"] for v in card["variants"]] == [
        f"v{requested}",
        f"v{'4' if requested == '5' else '5'}",
    ]
    conflicting = Product(
        "synthetic:vault", "Synthetic Vault", variants=[variants[0 if requested == "5" else 1]]
    )
    assert search(f"Synthetic Vault версия {requested}", [conflicting])["results"][0][
        "constraint_status"
    ] == {"version": "conflict"}


def test_synthetic_unlabeled_integer_count_is_not_version_evidence():
    product = Product(
        "synthetic:vault",
        "Synthetic Vault",
        variants=[variant("count", name="Synthetic Vault на 5 устройств")],
    )
    card = search("Synthetic Vault версия 5", [product])["results"][0]
    assert card["constraint_status"] == {"version": "unknown"}


def test_synthetic_response_edits_do_not_change_catalogue_knowledge_or_next_call():
    product = Product(
        "group:306539",
        "AnyDesk",
        category_ids=["remote"],
        variants=[
            variant(
                "synthetic:mutable",
                params=[{"name": "Тип лицензии", "value": "Полная версия", "unit": None}],
                raw_fields={"nested": [{"tags": ["original"]}]},
            )
        ],
    )
    original = deepcopy(product)
    knowledge = load_knowledge()
    expected = search("анидеск", [product])
    response = search("анидеск", [product])
    card = response["results"][0]
    card["category_ids"].append("mutated")
    card["variants"][0]["params"][0]["value"] = "mutated"
    card["variants"][0]["raw_fields"]["nested"][0]["tags"].append("mutated")
    card["sources"][0]["scope"] = "mutated"
    response["understanding"]["entities"][0]["name"] = "mutated"
    response["understanding"]["sources"][0]["scope"] = "mutated"
    assert product == original
    assert load_knowledge() == knowledge
    assert search("анидеск", [product]) == expected


def test_synthetic_architecture_metadata_does_not_mask_explicit_sku_os():
    architecture = [{"name": "Совместимая архитектура/платформа", "value": "x86-64", "unit": None}]
    product = Product(
        "synthetic:platform",
        "Platform Tool",
        variants=[
            variant(
                "windows",
                name="Platform Tool Windows",
                price=1,
                available=True,
                params=architecture,
            ),
            variant("linux", name="Platform Tool Linux", price=100, params=architecture),
        ],
    )
    card = search("Platform Tool на Linux", [product])["results"][0]
    assert card["selected_sku"] == "linux"
    assert card["constraint_status"] == {"os": "match"}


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


@pytest.mark.parametrize(
    ("query", "name"),
    [
        ("нужен блок питания для сервера", "Блок питания для сервера 900W"),
        ("память для сервера", "Модуль памяти ECC 32GB для сервера"),
        ("серверное шасси", "Шасси Rack 2U для сервера"),
        ("направляющие для сервера", "Направляющие телескопические 2U"),
        ("процессор для сервера", "Процессор Xeon для сервера"),
    ],
)
def test_synthetic_unseen_component_phrase_is_not_a_complete_server(query, name):
    products = [
        Product("synthetic:component", name, product_type="электроника"),
        Product("synthetic:server", "Сервер Rack", product_type="электроника"),
        Product("synthetic:os", "Server Operating System"),
        Product("synthetic:other", "Notebook", product_type="электроника"),
    ]
    response = search(query, products)
    card = response["results"][0]
    assert card["product_key"] == "synthetic:component" and card["relevant"]
    assert card["section"] == "По намерению"
    assert response["understanding"]["intent"] == "hardware_category"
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


def test_synthetic_json_only_index_keeps_in_memory_search_without_creating_database(tmp_path):
    products = [Product(f"synthetic:{n}", f"Package {n}") for n in range(4)]
    expected = search("Package 2", products)
    assert search("Package 2", products, index_dir=tmp_path) == expected
    assert search("Package 2", products, index_dir=tmp_path / "missing") == expected
    assert not (tmp_path / "search.sqlite3").exists()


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


@pytest.mark.parametrize("status", ["catalog_documented", "proposed"])
def test_synthetic_vendor_preference_requires_documented_catalogue_evidence(tmp_path, status):
    template = load_knowledge()[0]
    rows = [
        dict(
            template,
            type="alias",
            source="suitevendor",
            target="vendor:Example",
            evidence_status="official_observed",
            scope="Vendor identity",
        ),
        dict(
            template,
            type="alias",
            source="Known Suite",
            target="group:preferred",
            evidence_status=status,
            scope="Catalogue preferred product",
        ),
    ]
    (tmp_path / "aliases.yaml").write_text(yaml.safe_dump({"schema_version": 1, "entries": rows}))
    products = [
        Product("group:preferred", "Known Suite", "Example", variants=[variant("unknown")]),
        Product(
            "group:stocked",
            "Other Suite",
            "Example",
            variants=[variant("stocked", available=True, price=10)],
        ),
    ]
    card = search("suitevendor", products, knowledge_dir=tmp_path)["results"][0]
    if status == "catalog_documented":
        assert card["product_key"] == "group:preferred"
        assert card["score_components"]["catalog_preference"] == 50
        assert any(source.get("evidence_status") == status for source in card["sources"])
    else:
        assert card["product_key"] == "group:stocked"
        assert "catalog_preference" not in card["score_components"]
    products[1].variants[0].name = "Other Suite на 12 пользователей"
    card = search("suitevendor для 12 пользователей", products, knowledge_dir=tmp_path)["results"][
        0
    ]
    assert card["product_key"] == "group:stocked"
    assert card["constraint_status"] == {"users": "match"}


def test_synthetic_family_alias_excludes_incidental_compatibility_but_named_product_survives():
    products = [
        Product("group:121231", "Astra Linux Special Edition"),
        Product("synthetic:common", "Операционная система Astra Linux Common Edition"),
        Product("synthetic:compatibility", "КриптоПро CSP для Astra Linux"),
        Product("synthetic:support", "Техническая поддержка Astra Linux", product_type="услуга"),
    ]
    original = deepcopy(products)
    cards = search("астра линукс", products)["results"]
    assert {c["product_key"] for c in cards if c["relevant"]} == {
        "group:121231",
        "synthetic:common",
    }
    assert all(c["section"].startswith("Популярное") for c in cards[2:])
    assert search("КриптоПро CSP для Astra Linux", products)["results"][0]["product_key"] == (
        "synthetic:compatibility"
    )
    assert products == original


def test_synthetic_unavailable_edition_is_not_a_strict_lexical_match(monkeypatch):
    query = "astra linux common edition"

    def understanding(*args, **kwargs):
        return QueryUnderstanding(query, constraints={"edition": "common edition"})

    monkeypatch.setattr("search.rank.understand", understanding)
    products = [
        Product(
            "synthetic:special",
            "Astra Linux Special Edition",
            variants=[
                variant("special", name="Astra Linux Special Edition", available=True, price=1)
            ],
        ),
        Product("synthetic:unknown", "Astra Linux", variants=[variant("unknown")]),
        Product("synthetic:third", "Package Three", variants=[variant("third")]),
        Product("synthetic:fourth", "Package Four", variants=[variant("fourth")]),
    ]
    response = search(query, products, limit=1)
    assert len(response["results"]) == 4
    assert response["relevant_count"] == 0
    assert response["understanding"]["constraints"] == {"edition": "common edition"}
    cards = {c["product_key"]: c for c in response["results"]}
    special = cards["synthetic:special"]
    assert not special["relevant"] and special["section"].startswith("Популярное")
    assert special["constraint_status"]["edition"] == "conflict"
    assert "противоречит" in special["explanation"]
    assert cards["synthetic:unknown"]["constraint_status"]["edition"] == "unknown"
    products.append(
        Product(
            "synthetic:foreign",
            "Different identity",
            variants=[variant("foreign", name="Common Edition")],
        )
    )
    products.append(
        Product(
            "synthetic:common",
            "Astra Linux Common Edition",
            variants=[
                variant("wrong", name="Astra Linux Special Edition", available=True, price=1),
                variant("common", name="Astra Linux Common Edition", price=300),
            ],
        )
    )
    card = search(query, products)["results"][0]
    assert card["product_key"] == "synthetic:common" and card["relevant"]
    assert card["selected_sku"] == "common" and card["price"] == 300
    assert card["constraint_status"]["edition"] == "match"
    foreign = next(
        c for c in search(query, products)["results"] if c["product_key"] == "synthetic:foreign"
    )
    assert not foreign["relevant"] and foreign["constraint_status"]["edition"] == "match"
    assert "редакция" not in foreign["explanation"]


def test_synthetic_platform_edition_does_not_replace_requested_product(monkeypatch):
    query = "max patrol vm на Astra Linux Common Edition"

    def understanding(*args, **kwargs):
        return QueryUnderstanding(
            query,
            intent="product",
            entities=[
                {"kind": "product", "product_key": "synthetic:vm", "mechanism": "normalization"}
            ],
            constraints={"os": ["Astra Linux"], "os_edition": "common edition"},
        )

    monkeypatch.setattr("search.rank.understand", understanding)
    products = [
        Product(
            "synthetic:vm",
            "MaxPatrol VM",
            variants=[variant("vm", name="MaxPatrol VM", description="Платформа Astra Linux")],
        ),
        Product("synthetic:special", "Astra Linux Special Edition"),
        Product("synthetic:common", "Astra Linux Common Edition"),
        Product("synthetic:other", "Other product"),
    ]
    card = search(query, products)["results"][0]
    assert card["product_key"] == "synthetic:vm" and card["relevant"]
    assert card["constraint_status"] == {"os": "match", "os_edition": "unknown"}
    assert "os_edition (unknown)" in card["explanation"]
