"""Synthetic source exclusions through feed/build, search, selection and context."""

from copy import deepcopy
from xml.etree import ElementTree as ET

import pytest
from fastapi.testclient import TestClient

from search.api import create_app
from search.build import build_index, load_products
from search.context import apply_context
from search.rank import search


def parameter(kind, value, unit=None):
    return {"name": kind, "value": value, "unit": unit}


def catalogue(tmp_path, variants):
    """Build a fresh four-family synthetic YML using the real index publisher."""
    root = ET.Element("yml_catalog", date="2026-11-25 14:12")
    shop = ET.SubElement(root, "shop")
    categories = ET.SubElement(shop, "categories")
    ET.SubElement(categories, "category", id="100").text = "Synthetic software"
    offers = ET.SubElement(shop, "offers")
    for group, name in enumerate(
        ("Synthetic Orbit", "Synthetic Quartz", "Synthetic Harbor", "Synthetic Meadow"), 1
    ):
        ET.SubElement(categories, "category", id=str(group), parentId="100").text = name
        sources = variants if group == 1 else [{"name": name, "params": []}]
        for ordinal, source in enumerate(sources):
            sku = f"synthetic-{group}-{ordinal}"
            offer = ET.SubElement(
                offers, "offer", id=sku, group_id=str(group),
                available="true" if source.get("available", True) else "false",
            )
            fields = {
                "name": source["name"], "vendor": "Synthetic Vendor",
                "url": f"https://example.test/{sku}", "categoryId": "100",
                "price": str(source.get("price", 137)), "currencyId": "RUR",
                "description": source.get("description", ""), "vendorCode": sku + "-raw",
            }
            for field, value in fields.items():
                ET.SubElement(offer, field).text = value
            for p in [parameter("Тип продукта", "софт"), *source["params"]]:
                attrs = {"name": p["name"]}
                if p["unit"] is not None:
                    attrs["unit"] = p["unit"]
                ET.SubElement(offer, "param", **attrs).text = p["value"]
    feed = tmp_path / "synthetic.xml"
    ET.ElementTree(root).write(feed, encoding="utf-8", xml_declaration=True)
    index = tmp_path / "index"
    assert build_index(feed, index)["products"] == 4
    return load_products(index), index


def source_case(case, kind, noun):
    count, expected = 23, "unknown"
    source = {"name": "Synthetic Orbit licence", "description": "", "params": []}
    if case == "excluded_title":
        count, expected = (10 if kind == "users" else 5), "conflict"
        source["name"] += f" не {count} {noun}"
    elif case in {"unsupported_range", "outside_exclusion"}:
        count = 13 if case == "unsupported_range" else 23
        expected = "conflict" if count == 13 else "unknown"
        source["description"] = f"Не поддерживает {noun}: от 7 до 17"
    elif case == "positive_range":
        expected = "match"
        source["params"] = [parameter(kind, "19–29", noun)]
    elif case == "positive_title":
        expected = "match"
        source["name"] += f" 23 {noun}"
        source["params"] = [parameter(kind, "Юрлицо")]
    elif case == "placeholder_title":
        expected = "match"
        source["name"] += f" 23 {noun}"
        source["params"] = [parameter(kind, "не определено")]
    elif case == "unknown_unit":
        source["params"] = [parameter(kind, "23", "GB")]
    elif case in {"repeated", "repeated_reverse"}:
        expected = "conflict"
        source["params"] = [parameter(kind, "19–29", noun), parameter(kind, "not 23", noun)]
        if case == "repeated_reverse":
            source["params"].reverse()
    elif case == "intersection":
        expected = "match"
        source["params"] = [parameter(kind, "19–29", noun), parameter(kind, "23–37", noun)]
    elif case == "raw_numeric":
        source["name"] += f" .23 {noun}"
        source["description"] = f"{noun}: от -19 до 29"
        source["params"] = [parameter(kind, "0.23", noun)]
    elif case == "uncertain":
        source["name"] += f" maybe 23 {noun}"
        source["params"] = [parameter(kind, "23", noun)]
    else:
        raise AssertionError(case)
    return count, expected, source


def own_card(response):
    assert len({card["product_key"] for card in response["results"]}) == 4
    return next(card for card in response["results"] if card["product_key"] == "group:1")


def assert_source(card, variant):
    assert card["selected_sku"] == variant.sku
    assert card["price"] == variant.price
    assert card["url"] == variant.url
    assert next(v for v in card["variants"] if v["sku"] == variant.sku) == variant.to_dict()


@pytest.mark.parametrize("kind,noun", [("users", "пользователей"), ("devices", "устройств")])
@pytest.mark.parametrize("case", [
    "excluded_title", "unsupported_range", "outside_exclusion", "positive_range",
    "positive_title", "placeholder_title", "unknown_unit", "repeated", "repeated_reverse",
    "intersection", "raw_numeric", "uncertain",
])
def test_a1_a2_source_polarity_across_public_entry_points(tmp_path, kind, noun, case):
    count, expected, source = source_case(case, kind, noun)
    products, index = catalogue(tmp_path, [source])
    before = deepcopy(products)
    variant = products[0].variants[0]
    query = f"Synthetic Orbit на {count} {noun}"
    for backend in (None, index):
        response = search(query, products, index_dir=backend)
        assert response["understanding"]["constraints"] == {kind: count}
        card = own_card(response)
        assert_source(card, variant)
        assert card["constraint_status"] == {kind: expected}

        broad = search("Synthetic Orbit", products, index_dir=backend)
        context = apply_context(broad, products, {
            "schema_version": 1, "id": "synthetic-capacity", "synthetic": True,
            "label": "Синтетический тест мест", kind: count,
        })
        contextual = own_card(context)
        assert_source(contextual, variant)
        assert contextual["context_status"] == {kind: expected}
        assert contextual["context_evidence"]["params"] == variant.params
        assert contextual["context_evidence"]["description"] == variant.description
        assert broad == search("Synthetic Orbit", products, index_dir=backend)

    with TestClient(create_app(index_dir=index)) as client:
        assert client.app.state.index == (index / "products.json").resolve().parent
        card = own_card(client.get("/search", params={"q": query}).json())
        assert_source(card, variant)
        assert card["constraint_status"] == {kind: expected}
        for original_query in (query, query + " "):
            # Cached search interpretation and direct interpretation both evaluate this SKU.
            response = client.get("/variant-badges", params={
                "product_key": "group:1", "sku": variant.sku, "q": original_query,
            })
            assert response.status_code == 200
            assert response.json()["constraint_status"] == {kind: expected}
    assert products == before


@pytest.mark.parametrize("kind,noun", [("users", "пользователей"), ("devices", "устройств")])
def test_a1_selected_sku_and_explicit_selection_never_borrow_sibling_proof(tmp_path, kind, noun):
    products, index = catalogue(tmp_path, [
        {"name": f"Synthetic Orbit not 23 {noun}", "params": [], "price": 1},
        {"name": "Synthetic Orbit unknown", "params": [], "price": 2},
        {"name": f"Synthetic Orbit 19–29 {noun}", "params": [],
         "price": 700, "available": False},
    ])
    before = deepcopy(products)
    query = f"Synthetic Orbit на 23 {noun}"
    for backend in (None, index):
        card = own_card(search(query, products, index_dir=backend))
        assert_source(card, products[0].variants[2])
        assert card["constraint_status"] == {kind: "match"}
        # The broader query selects the cheap SKU; context must inspect that same SKU.
        broad = search("Synthetic Orbit", products, index_dir=backend)
        contextual = apply_context(broad, products, {
            "schema_version": 1, "id": "synthetic-siblings", "synthetic": True,
            "label": "Синтетическая проверка выбранной лицензии", kind: 23,
        })
        card = own_card(contextual)
        assert_source(card, products[0].variants[0])
        assert card["context_status"] == {kind: "conflict"}
    with TestClient(create_app(index_dir=index)) as client:
        assert_source(own_card(client.get("/search", params={"q": query}).json()),
                      products[0].variants[2])
        for variant, expected in zip(products[0].variants, ("conflict", "unknown", "match"),
                                     strict=True):
            selected = client.get("/variant-badges", params={
                "product_key": "group:1", "sku": variant.sku, "q": query,
            })
            assert selected.status_code == 200
            assert selected.json()["constraint_status"] == {kind: expected}
    assert products == before
