"""Synthetic selected-SKU source polarity through real rank/context/HTTP paths."""

import json
import sqlite3
from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

from search.api import create_app
from search.context import apply_context
from search.models import Product, Variant
from search.rank import search


def parameter(name, value):
    return {"name": name, "value": value, "unit": None}


def profile(requested):
    return {
        "schema_version": 1,
        "id": "synthetic-source-polarity",
        "label": "Синтетический контроль исходных платформ",
        "synthetic": True,
        "preferred_os": requested,
    }


def catalogue(fields=(), *, name="Synthetic licence", description=""):
    target = Product(
        "synthetic:target",
        "Антивирус Synthetic Target",
        category_path=["Антивирусы"],
        variants=[Variant(
            "synthetic-target-sku", name, "https://example.test/target/source-sku",
            price=173.25, available=True, description=description,
            params=[
                parameter("Исходное повторяемое поле", "первое"),
                *(parameter("Операционная система", field) for field in fields),
                parameter("Исходное повторяемое поле", "второе"),
            ],
            raw_fields={"synthetic": True, "nested": [{"source": "invented test row"}]},
        )],
    )
    return [target, *[
        Product(
            f"synthetic:control-{index}", f"Антивирус Synthetic Control {index}",
            category_path=["Антивирусы"],
            variants=[Variant(
                f"synthetic-control-sku-{index}", "Synthetic licence",
                f"https://example.test/control/{index}", price=200 + index,
                params=[parameter("Платформа", platform)],
            )],
        )
        for index, platform in enumerate(("Windows", "Linux", "Astra Linux"))
    ]]


@pytest.fixture(params=[False, True], ids=["memory", "fts"])
def backend(request, tmp_path):
    def prepare(products):
        if not request.param:
            return None
        # Tiny synthetic FTS fixture, using the production reader's real schema.
        with sqlite3.connect(tmp_path / "search.sqlite3") as db:
            db.execute(
                "CREATE VIRTUAL TABLE products_fts USING fts5("
                "product_key UNINDEXED,name,vendor,aliases,category,description)"
            )
            db.executemany("INSERT INTO products_fts VALUES (?,?,?,?,?,?)", [
                (p.product_key, p.name, p.vendor, "", " ".join(p.category_path), p.description)
                for p in products
            ])
        (tmp_path / "products.json").write_text(
            json.dumps([p.to_dict() for p in products], ensure_ascii=False, allow_nan=False),
            encoding="utf-8",
        )
        return tmp_path

    return prepare


def target_card(response, field="results"):
    return next(card for card in response[field] if card["product_key"] == "synthetic:target")


def assert_bound(card, variant):
    assert card["selected_sku"] == variant.sku
    assert card["price"] == variant.price
    assert card["url"] == variant.url
    assert next(v for v in card["variants"] if v["sku"] == variant.sku) == variant.to_dict()


def contextual_response(response, products, requested, expected):
    # Explicitly synthetic assembled cards exercise both context consumers;
    # they assert no genuine vendor relationship or compatibility certificate.
    response["recommendations"] = deepcopy(response["results"])
    for card in response["recommendations"]:
        card.update(relation="complements", source="https://example.test/synthetic", synthetic=True)
    preferences = profile(requested)
    before = deepcopy((response, products, preferences))
    result = apply_context(response, products, preferences)
    assert (response, products, preferences) == before
    for field in ("results", "recommendations"):
        originals = {card["product_key"]: card for card in response[field]}
        for card in result[field]:
            assert {
                key: value for key, value in card.items() if not key.startswith("context_")
            } == originals[card["product_key"]]
        card = target_card(result, field)
        variant = products[0].variants[0]
        assert card["context_status"] == {"os": expected}
        assert card["context_evidence"]["params"] == variant.params
        assert card["context_evidence"]["description"] == variant.description
        assert_bound(card, variant)
        assert ("подтверждено данными выбранного SKU" in card["context_explanation"]) == (
            expected == "match"
        )
    json.dumps(result, ensure_ascii=False, allow_nan=False)
    return result


@pytest.mark.parametrize(("fields", "description"), [
    (("Windows; Linux не поддерживается",), ""),
    (("Windows supported; Linux not supported",), ""),
    ((), "Linux не поддерживается; Windows"),
    (("Linux is not supported",), ""),
], ids=["ru-mixed", "en-mixed", "ru-description", "en-negative-only"])
def test_original_negative_sources_never_confirm_linux(backend, fields, description):
    products = catalogue(fields, description=description)
    response = search("антивирус", products, index_dir=backend(products))
    assert response["understanding"]["constraints"] == {}
    assert len(response["results"]) == response["relevant_count"] == 4
    contextual_response(response, products, ["Linux"], "conflict")


# Expected verdicts are literal source assertions, never computed by the helper.
CASES = [
    (("Windows; Linux не поддерживается",), "Synthetic licence", "", ["Windows"], "match"),
    (("Windows; Linux",), "Synthetic licence", "", ["Linux"], "match"),
    (("Astra Linux",), "Synthetic licence", "", ["Astra Linux"], "match"),
    (("Astra Linux",), "Synthetic licence", "", ["Linux"], "unknown"),
    (("Linux", "Linux is not supported"), "Synthetic licence", "", ["Linux"], "conflict"),
    (("Linux не поддерживается", "Linux"), "Synthetic licence", "", ["Linux"], "conflict"),
    (("Не поддерживает macOS",), "Synthetic licence", "", ["macOS"], "conflict"),
    (("Not compatible with Android",), "Synthetic licence", "", ["Android"], "conflict"),
    (("Кроме РЕД ОС",), "Synthetic licence", "", ["РЕД ОС"], "conflict"),
    (("Linux?",), "Synthetic licence", "", ["Linux"], "unknown"),
    (("Linux is supported?", "Linux"), "Synthetic licence", "", ["Linux"], "unknown"),
    (("Linux", "поддержка Linux планируется"), "Synthetic licence", "", ["Linux"], "unknown"),
    (("x86-64",), "Synthetic licence", "", ["Linux"], "unknown"),
    (("x86-64",), "for Linux", "", ["Linux"], "match"),
    ((), "для Windows", "", ["Windows"], "match"),
    ((), "for Astra Linux", "", ["Astra Linux"], "match"),
    ((), "Linux utility", "", ["Linux"], "unknown"),
    (("UnknownOS",), "for Linux", "", ["Linux"], "unknown"),
    (("Windows",), "for Linux", "", ["Linux"], "unknown"),
    (("Linux",), "Synthetic licence", "Linux not supported", ["Linux"], "conflict"),
    (("Linux not supported",), "for Linux", "", ["Linux"], "conflict"),
    (("Поддерживает РЕД ОС",), "Synthetic licence", "", ["РЕД ОС"], "match"),
    (("Supported: Android / macOS",), "Synthetic licence", "", ["Android", "macOS"], "match"),
    (("Supports not only Linux but also Windows",), "Synthetic licence", "",
     ["Linux", "Windows"], "match"),
    (('"Linux is supported"',), "Synthetic licence", "", ["Linux"], "unknown"),
]


@pytest.mark.parametrize(("fields", "name", "description", "requested", "expected"), CASES)
def test_source_polarity_in_rank_and_context(
    backend, fields, name, description, requested, expected
):
    products = catalogue(fields, name=name, description=description)
    before = deepcopy(products)
    index = backend(products)
    response = search("антивирус", products, index_dir=index)
    contextual_response(response, products, requested, expected)
    explicit = search("антивирус на " + " и ".join(requested), products, index_dir=index)
    assert set(explicit["understanding"]["constraints"]["os"]) == set(requested)
    card = target_card(explicit)
    assert card["constraint_status"]["os"] == expected
    assert_bound(card, products[0].variants[0])
    assert products == before


@pytest.mark.parametrize("direct_selection", [False, True], ids=["cached-query", "direct-query"])
def test_http_search_context_and_explicit_variant_selection(backend, direct_selection):
    products = catalogue(("Windows; Linux не поддерживается",))
    unsupported = products[0].variants[0]
    supported = Variant(
        "synthetic-supported-sibling", "Synthetic licence", "https://example.test/target/linux",
        price=811.75, params=[parameter("Совместимые ОС", "Linux")],
    )
    products[0].variants.append(supported)
    before = deepcopy(products)
    index = backend(products)
    app = create_app(index_dir=index) if index else create_app(products=products)
    with TestClient(app) as client:
        response = client.get("/search", params={"q": "антивирус"})
        assert response.status_code == 200
        broad = response.json()
        assert_bound(target_card(broad), unsupported)
        contextual_response(broad, products, ["Linux"], "conflict")
        query = "антивирус на Linux"
        if not direct_selection:
            response = client.get("/search", params={"q": query})
            assert response.status_code == 200
            card = target_card(response.json())
            assert card["constraint_status"] == {"os": "match"}
            assert_bound(card, supported)
        for variant, expected in ((unsupported, "conflict"), (supported, "match")):
            response = client.get("/variant-badges", params={
                "product_key": products[0].product_key, "sku": variant.sku, "q": query,
            })
            assert response.status_code == 200
            assert response.json() == {
                "product_key": products[0].product_key, "sku": variant.sku, "badges": [],
                "query": query, "constraint_status": {"os": expected},
            }
        assert client.get("/variant-badges", params={
            "product_key": products[1].product_key, "sku": unsupported.sku, "q": query,
        }).status_code == 404
    assert products == before


@pytest.mark.parametrize(("fields", "expected_linux"), [
    (("Windows; Linux не поддерживается",), "conflict"),
    (("Windows; Unsupported: Linux",), "conflict"),
    (("Windows; Исключен Linux",), "conflict"),
    (("Windows", "Linux?"), "unknown"),
    (("Windows", "Linux", "Linux support is unconfirmed"), "unknown"),
    (("Windows", "Linux compatibility pending"), "unknown"),
])
def test_http_search_same_sku_preserves_source_and_platform_polarity(
    backend, fields, expected_linux
):
    products = catalogue(fields)
    before = deepcopy(products)
    selected = products[0].variants[0]
    index = backend(products)
    app = create_app(index_dir=index) if index else create_app(products=products)
    with TestClient(app) as client:
        for platform, expected in (("Linux", expected_linux), ("Windows", "match")):
            response = client.get("/search", params={"q": f"антивирус на {platform}"})
            assert response.status_code == 200
            result = response.json()
            assert result["understanding"]["constraints"]["os"] == [platform]
            card = target_card(result)
            assert card["constraint_status"]["os"] == expected
            assert_bound(card, selected)
    assert products == before
