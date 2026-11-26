"""Independent XML-to-published-index evidence; synthetic inputs are labelled below."""

import json
import sqlite3
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

import pytest
from lxml.etree import XMLSyntaxError

from search.build import build_index, load_products

FIXTURE = Path(__file__).parent / "fixtures/feed_sample.xml"


def assert_source_fidelity(source, output):
    """Derive expectations from stdlib XML, without feed helpers or model conversion."""
    root = ET.parse(source).getroot()
    categories = {node.attrib["id"]: node for node in root.findall("./shop/categories/category")}
    grouped = defaultdict(list)
    for offer in root.findall("./shop/offers/offer"):
        kind = offer.find("param[@name='Тип продукта']").text
        key = (
            "group:" + offer.attrib["group_id"]
            if kind == "софт"
            else "url:" + offer.findtext("url")
        )
        grouped[key].append(offer)

    products = load_products(output)
    assert products == load_products(output / "products.json")
    persisted = json.loads((output / "products.json").read_text(encoding="utf-8"))
    assert persisted == [product.to_dict() for product in products]
    assert Counter(p.product_key for p in products) == Counter(dict.fromkeys(grouped, 1))
    assert Counter(v.sku for p in products for v in p.variants) == Counter(
        offer.attrib["id"] for offers in grouped.values() for offer in offers
    )
    for product in products:
        offers = grouped[product.product_key]
        first = offers[0]
        assert product.name == (
            categories[first.attrib["group_id"]].text
            if product.product_type == "софт"
            else first.findtext("name")
        )
        assert product.product_type == first.find("param[@name='Тип продукта']").text
        assert product.raw_fields["group_id"] == first.get("group_id")
        assert product.raw_fields["vendor"] == first.findtext("vendor", "")
        assert product.vendor_url == (first.findtext("vendorUrl") or None)
        assert product.raw_fields["catalog_date"] == root.get("date")
        assert [v.sku for v in product.variants] == [o.attrib["id"] for o in offers]
        prices = []
        for variant, offer in zip(product.variants, offers, strict=True):
            assert variant.name == offer.findtext("name")
            assert variant.url == offer.findtext("url")
            assert variant.available == (offer.get("available", "false").lower() == "true")
            assert variant.currency == (offer.findtext("currencyId") or "RUR")
            assert variant.vendor_code == (offer.findtext("vendorCode") or None)
            assert variant.picture == (offer.findtext("picture") or None)
            assert variant.description == offer.findtext("description", "")
            for name in ("price", "oldprice"):
                raw = offer.findtext(name)
                expected = float(raw) if raw and float(raw) > 0 else None
                assert getattr(variant, name) == expected, (variant.sku, name, raw)
                if name == "price" and expected is not None:
                    prices.append(expected)
            assert variant.params == [
                {"name": node.get("name", ""), "value": node.text or "", "unit": node.get("unit")}
                for node in offer.findall("param")
            ]
            fields = defaultdict(list)
            for child in offer:
                if child.tag != "param":
                    fields[child.tag].append(child.text or "")
            assert variant.raw_fields == {"attributes": dict(offer.attrib), "fields": dict(fields)}
        assert product.min_price == (min(prices) if prices else None)
        assert product.available == any(
            o.get("available", "false").lower() == "true" for o in offers
        )

    with sqlite3.connect(output / "search.sqlite3") as db:
        rows = db.execute(
            "SELECT product_key,name,vendor,category,description FROM products_fts"
        ).fetchall()
    assert Counter(row[0] for row in rows) == Counter(dict.fromkeys(grouped, 1))
    assert set(rows) == {
        (p.product_key, p.name, p.vendor, " > ".join(p.category_path), p.description)
        for p in products
    }
    return products


def test_a1_every_genuine_offer_survives_public_build_and_persistence(tmp_path):
    output = tmp_path / "index"
    stats = build_index(FIXTURE, output)
    products = assert_source_fidelity(FIXTURE, output)
    # Pin the genuine sample size so an accidentally reduced fixture cannot pass.
    assert stats["variants"] == sum(len(p.variants) for p in products) == 2263


def synthetic_source(tmp_path):
    """Novel fake catalogue; example.test rows never represent genuine store data."""
    root = ET.Element("yml_catalog", date="2026-11-26 12:00")
    shop = ET.SubElement(root, "shop")
    categories = ET.SubElement(shop, "categories")
    ET.SubElement(categories, "category", id="root").text = "Синтетический каталог"
    ET.SubElement(categories, "category", id="soft", parentId="root").text = "ПО"
    for group in ("known", "unknown"):
        ET.SubElement(categories, "category", id=group, parentId="soft").text = (
            "Полное название " + group
        )
    ET.SubElement(categories, "category", id="hw", parentId="root").text = "Оборудование"
    offers = ET.SubElement(shop, "offers")
    hardware_url = "https://example.test/железо/A%2Fb/?редакция=ёж&x=1&x=2#вид"
    rows = [
        ("s-zero", "known", "софт", "0", None),
        ("s-positive", "known", "софт", "19.75", "false"),
        ("s-min", "known", "софт", "3.25", "true"),
        ("u-zero", "unknown", "софт", "0", "false"),
        ("u-missing", "unknown", "софт", None, None),
        ("h-zero", None, "электроника", "0", "true"),
        ("h-positive", None, "электроника", "8.50", "false"),
        ("h-distinct", None, "электроника", None, "false"),
    ]
    for sku, group, kind, price, available in rows:
        attrs = {"id": sku, "custom": "исходный атрибут"}
        if group:
            attrs["group_id"] = group
        if available is not None:
            attrs["available"] = available
        offer = ET.SubElement(offers, "offer", attrs)
        url = "https://example.test/по/вариант?sku=" + sku if group else hardware_url
        if sku == "h-distinct":
            url = hardware_url.replace("A%2Fb", "A/b")
        fields = [
            ("name", "Короткое " + sku),
            ("url", url),
            ("categoryId", "soft" if group else "hw"),
            ("vendor", " Программы и лицензии Тестовый вендор "),
            ("vendorUrl", "https://example.test/вендор/"),
            ("vendorCode", "КОД-" + sku),
            ("currencyId", "RUB"),
            ("oldprice", "0" if price is None else "25.50"),
            ("picture", "https://example.test/первая.png"),
            ("picture", "https://example.test/вторая.png"),
            ("description", "Первое описание • версия 5.0"),
            ("description", "Второе описание"),
            ("sales_notes", "От двух лицензий"),
            ("sales_notes", "Без обещаний акции"),
            ("custom", "значение 1"),
            ("custom", ""),
            ("custom", "значение 3"),
        ]
        if price is not None:
            fields.append(("price", price))
        for name, value in fields:
            ET.SubElement(offer, name).text = value
        for name, value, unit in [
            ("Тип продукта", kind, None),
            ("Объём", "8", "ГБ"),
            ("Объём", "8192", "МБ"),
            ("Объём", "не указан", None),
            ("Версия", "5.0", None),
            ("Версия", "4.0", None),
        ]:
            attrs = {"name": name}
            if unit is not None:
                attrs["unit"] = unit
            ET.SubElement(offer, "param", attrs).text = value
    source = tmp_path / "synthetic.xml"
    ET.ElementTree(root).write(source, encoding="utf-8", xml_declaration=True)
    return source


def test_a2_synthetic_repetition_units_url_identity_and_unknown_aggregates(tmp_path):
    source = synthetic_source(tmp_path)
    output = tmp_path / "index"
    build_index(source, output)
    products = {p.product_key: p for p in assert_source_fidelity(source, output)}
    assert len(products) == 4
    assert products["group:known"].min_price == 3.25
    assert products["group:known"].available is True
    assert products["group:unknown"].min_price is None
    assert products["group:unknown"].available is False
    hardware = [p for p in products.values() if p.product_type == "электроника"]
    assert sorted(len(p.variants) for p in hardware) == [1, 2]
    assert {p.min_price for p in hardware} == {None, 8.5}
    assert all(p.vendor == "Тестовый вендор" for p in products.values())


@pytest.mark.parametrize("damage", ["truncate", "price", "category", "group", "name", "url"])
def test_a2_synthetic_invalid_rebuild_keeps_all_published_files(tmp_path, damage):
    source = synthetic_source(tmp_path)
    output = tmp_path / "index"
    build_index(source, output)
    published = {
        name: (output / name).read_bytes()
        for name in ("products.json", "search.sqlite3", "metadata.json")
    }
    generation = (output / ".current").resolve()
    expected_products = load_products(output)
    if damage == "truncate":
        source.write_bytes(source.read_bytes()[:-20])
    else:
        tree = ET.parse(source)
        # Damage the last row so the parser has already consumed valid offers.
        offer = tree.findall("./shop/offers/offer")[-1]
        if damage == "price":
            ET.SubElement(offer, "price").text = "NaN"
        elif damage == "category":
            offer.find("categoryId").text = "nonexistent"
        elif damage == "group":
            offer.find("param[@name='Тип продукта']").text = "софт"
        else:
            offer.remove(offer.find(damage))
        tree.write(source, encoding="utf-8")
    with pytest.raises((ValueError, XMLSyntaxError)):
        build_index(source, output)
    assert (output / ".current").resolve() == generation
    assert {name: (output / name).read_bytes() for name in published} == published
    assert load_products(output) == expected_products
    with sqlite3.connect(output / "search.sqlite3") as db:
        assert Counter(row[0] for row in db.execute("SELECT product_key FROM products_fts")) == (
            Counter(p.product_key for p in expected_products)
        )
