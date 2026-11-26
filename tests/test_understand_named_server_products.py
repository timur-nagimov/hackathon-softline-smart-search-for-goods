"""Named-product intent on genuine feed rows and explicitly synthetic controls."""

import os
from pathlib import Path

import pytest

from search.build import load_products
from search.feed import parse_feed
from search.models import Product
from search.understand import understand


@pytest.fixture(scope="module")
def catalog():
    if index := os.environ.get("SEARCH_NAMED_PRODUCTS"):
        return load_products(index)
    return parse_feed(Path(__file__).parent / "fixtures" / "feed_sample.xml")


def keys(result):
    return {e["product_key"] for e in result.entities if e["kind"] == "product"}


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("MDeamon Messaging Server", "group:16940"),
        ("купить MDeamon Messaging Server на 2 года", "group:16940"),
        ("MDeamon Messaging Server для 7 устройств на Linux продление", "group:16940"),
    ],
)
def test_a1_genuine_misspelled_server_product(catalog, query, expected):
    assert any(p.product_key == expected for p in catalog)
    result = understand(query, catalog)
    assert result.intent == "product"
    assert keys(result) == {expected}
    assert "typo" in result.mechanisms
    if "7 устройств" in query:
        assert result.constraints == {"devices": 7, "os": ["Linux"], "license_type": "renewal"}
    if "2 года" in query:
        assert result.constraints["duration_months"] == 24


@pytest.mark.parametrize(
    ("name", "query"),
    [
        ("Northstar Messaging Server", "Northsatr Messaging Server"),
        ("Telemetry Server Simulator", "Telemetry Server Simualtor"),
        ("OPC Server Simulator", "OPC Server Simualtor"),
        ("Орбита почтовый сервер", "Орбита почтовый серевр"),
        ("Сервер Орбита Телеметрия", "сервер Орбита Телемтерия"),
    ],
)
def test_a1_novel_synthetic_names_beat_short_generic_category(name, query):
    product = Product("synthetic:named", name, "Synthetic Vendor")
    result = understand(query, [product])
    assert result.intent == "product"
    assert keys(result) == {product.product_key}
    assert "typo" in result.mechanisms


def test_a1_opc_software_identity(catalog):
    # The small genuine fixture lacks OPC. The synthetic OPC control above runs
    # unconditionally; a full-catalog run checks the actual feed identity too.
    if os.environ.get("SEARCH_NAMED_PRODUCTS"):
        product = next(p for p in catalog if p.product_key == "group:436119")
        products = catalog
    else:
        product = Product("synthetic:opc", "OPC Server Simulator")
        products = [*catalog, product]
    result = understand("OPC Server Simualtor", products)
    assert result.intent == "product"
    assert keys(result) == {product.product_key}
    assert "typo" in result.mechanisms


@pytest.mark.parametrize("query", ["сервер", "купить сервер", "серверы", "server"])
def test_a1_bare_server_keeps_hardware_scope(catalog, query):
    result = understand(query, catalog)
    assert result.intent == "hardware_category"
    assert result.entities[0]["semantic_category"] == "servers"
    assert result.entities[0]["product_keys"]
    members = {p.product_key: p for p in catalog}
    assert all(
        members[key].product_type == "электроника"
        for key in result.entities[0]["product_keys"]
    )


def test_a1_exact_catalog_name_beats_similar_software():
    products = [
        Product("synthetic:literal", "Northsatr Messaging Server", product_type="электроника"),
        Product("synthetic:similar", "Northstar Messaging Server"),
    ]
    result = understand(products[0].name, products)
    assert keys(result) == {products[0].product_key}
    assert result.entities[0]["mechanism"] == "exact"


def test_a1_fuzzy_cannot_replace_explicit_edition():
    product = Product("synthetic:edition", "Telemetry Server Special Edition")
    result = understand("Telemetry Server Common Edition", [product])
    assert keys(result) == set()
    assert result.constraints["edition"] == "common edition"
    assert "typo" not in result.mechanisms


@pytest.mark.parametrize("term", ["на 2 года", "на 24 месяца"])
def test_a2_genuine_platform_in_product_name_survives_qualifiers(catalog, term):
    result = understand(f"купить Технософт ПВ-Безопасность для Windows 3.X {term}", catalog)
    assert result.intent == "product"
    assert keys(result) == {"group:64086"}
    assert result.constraints == {"duration_months": 24, "os": ["Windows"]}
    assert result.entities[0]["mechanism"] == "exact"


@pytest.mark.parametrize("platform", ["Windows", "Linux", "Android"])
def test_a2_novel_synthetic_platform_name_keeps_whole_identity(platform):
    product = Product("synthetic:platform", f"Орбита Защита для {platform}", "Орбита")
    result = understand(f"купить {product.name} для 9 устройств на 3 года продление", [product])
    assert keys(result) == {product.product_key}
    assert result.intent == "product"
    assert result.constraints == {
        "os": [platform], "devices": 9, "duration_months": 36, "license_type": "renewal"
    }


@pytest.mark.parametrize(
    ("query", "os_name"),
    [
        ("антивирь для Windows для 11 устройств на 24 месяца", "Windows"),
        ("офис на Linux для 11 пользователей на 2 года", "Linux"),
        ("антивирус на Astra Linux для 11 компьютеров на 2 года", "Astra Linux"),
    ],
)
def test_a2_generic_platform_tasks_remain_tasks(catalog, query, os_name):
    result = understand(query, catalog)
    assert result.intent == "task"
    assert not keys(result)
    assert result.constraints["os"] == [os_name]
    assert result.constraints["duration_months"] == 24
    assert result.constraints.get("devices", result.constraints.get("users")) == 11


def test_a2_platform_alone_is_not_a_requested_named_product():
    product = Product("synthetic:os", "Astra Linux Common Edition")
    result = understand("несуществующийпродукт на Astra Linux Common Edition", [product])
    assert result.entities == []
    assert result.constraints == {"os": ["Astra Linux"], "os_edition": "common edition"}
