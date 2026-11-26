"""Public model boundary audit: genuine feed witnesses and labelled synthetic controls."""

import json
import xml.etree.ElementTree as ET
from copy import deepcopy
from pathlib import Path

import pytest

from search.feed import parse_feed
from search.models import Category, Product, QueryUnderstanding, Variant

FIXTURE = Path(__file__).parent / "fixtures/feed_sample.xml"


def json_payload(model):
    return json.loads(json.dumps(model.to_dict(), ensure_ascii=False, allow_nan=False))


@pytest.fixture(scope="module")
def genuine_products():
    return parse_feed(FIXTURE)


@pytest.mark.parametrize("sku", ["2467", "57805", "504"])
def test_a1_genuine_license_units_and_unknown_price(genuine_products, sku):
    """Witnesses: repeated licence types, bit units, and raw 0.00 respectively."""
    offer = ET.parse(FIXTURE).find(f"./shop/offers/offer[@id='{sku}']")
    product = next(p for p in genuine_products if any(v.sku == sku for v in p.variants))
    payload = json_payload(product)
    restored = Product.from_dict(payload)
    assert restored == product
    variant = next(v for v in restored.variants if v.sku == sku)
    assert isinstance(variant, Variant)
    assert variant.params == [
        {"name": node.get("name"), "value": node.text or "", "unit": node.get("unit")}
        for node in offer.findall("param")
    ]
    assert variant.raw_fields["attributes"] == offer.attrib
    assert variant.raw_fields["fields"]["price"] == [offer.findtext("price")]
    assert Variant.from_dict(json_payload(variant)) == variant
    if sku == "2467":
        assert [p["value"] for p in variant.params if p["name"] == "Тип лицензии"] == [
            "Продление", "Подписка CSP"
        ]
    elif sku == "57805":
        assert {"name": "Разрядность", "value": "32", "unit": "bit"} in variant.params
    else:
        assert float(offer.findtext("price")) == 0
        assert variant.price is None
        assert next(v for v in payload["variants"] if v["sku"] == sku)["price"] is None


def synthetic_product():
    """Invented JSON edge values, never catalogue or verified evidence."""
    return Product(
        product_key="group:синтетика-Ё-Ω",
        name="Синтетическая лицензия",
        vendor="Тестовый вендор",
        vendor_url="https://example.invalid/вендор/",
        category_ids=["категория-Ω"],
        category_path=["Тесты", "Лицензии"],
        variants=[Variant(
            sku="артикул-Ё-Ω",
            name="Продление 5.7",
            url="https://example.invalid/лицензия/A%2Fb?x=1&x=2#ёж",
            oldprice=23.75,
            currency="RUB",
            available=True,
            params=[
                {"name": "Срок", "value": "18", "unit": "мес."},
                {"name": "Срок", "value": "1.5", "unit": "год"},
                {"name": "Срок", "value": "бессрочно", "unit": None},
            ],
            picture="https://example.invalid/картинка.png",
            vendor_code="КОД-Ω",
            description="Синтетическое описание • Ω",
            raw_fields={"provenance": [{"attributes": {"id": "Ё"}, "values": [None, False, 0]}]},
        )],
        available=True,
        picture="https://example.invalid/продукт.png",
        description="Синтетический продукт",
        raw_fields={"source": {"observations": [{"raw_price": "0.00", "tags": ["тест"]}]}},
    )


def synthetic_understanding():
    return QueryUnderstanding(
        normalized="синтетика 5.7 продление на 18 месяцев",
        intent="product",
        entities=[{
            "kind": "product", "product_key": "group:синтетика-Ё-Ω",
            "name": "Синтетика", "matched": "синтетика", "mechanism": "exact",
            "evidence": {"tokens": ["синтетика", "5.7"]},
        }],
        constraints={
            "version": "5.7", "year": 2027, "duration_months": 18,
            "users": 13, "devices": 7, "os": ["Linux", "Windows"], "license_type": "renewal",
        },
        mechanisms=["normalization", "exact"],
        sources=[{
            "source": "https://example.invalid/synthetic-evidence", "date": "2026-11-26",
            "verified_by": "synthetic-control", "relation": "alias", "from": "синтетика",
            "to": "group:синтетика-Ё-Ω", "note": "Invented test evidence",
        }],
    )


@pytest.mark.parametrize("model", [
    Category("категория-Ё-Ω", "Синтетическая категория", "родитель-Ω"),
    synthetic_product(),
    synthetic_product().variants[0],
    synthetic_understanding(),
])
def test_a1_synthetic_declared_fields_and_optional_evidence_roundtrip(model):
    payload = json_payload(model)
    restored = type(model).from_dict(payload)
    assert restored == model
    assert restored.to_dict() == payload
    if isinstance(restored, Product):
        assert restored.min_price is None
        assert restored.variants[0].price is None
        assert restored.variants[0].oldprice == 23.75


def containers(value, path=()):
    """Enumerate payload collection paths, including nested evidence and params."""
    if isinstance(value, (dict, list)):
        yield path
        children = value.items() if isinstance(value, dict) else enumerate(value)
        for key, child in children:
            yield from containers(child, (*path, key))


@pytest.mark.parametrize("model", [
    synthetic_product(), synthetic_product().variants[0], synthetic_understanding(),
])
def test_a2_each_snapshot_container_can_be_edited_without_mutating_model(model):
    before = deepcopy(model)
    expected = json_payload(model)
    for path in containers(expected):
        payload = model.to_dict()
        target = payload
        for key in path:
            target = target[key]
        if isinstance(target, dict):
            target["synthetic-edit"] = ["edited"]
        else:
            target.append({"synthetic-edit": True})
        assert model == before, path
        assert model.to_dict() == expected, path


def test_a2_genuine_nested_snapshot_edit_leaves_source_and_next_payload_unchanged(genuine_products):
    product = next(p for p in genuine_products if any(v.sku == "2467" for v in p.variants))
    before = deepcopy(product)
    snapshot = product.to_dict()
    variant = next(v for v in snapshot["variants"] if v["sku"] == "2467")
    variant["params"][2]["value"] = "synthetic edit"
    variant["raw_fields"]["fields"]["price"].append("synthetic edit")
    variant["raw_fields"]["attributes"]["id"] = "synthetic edit"
    assert product == before
    assert product.to_dict() == before.to_dict()
