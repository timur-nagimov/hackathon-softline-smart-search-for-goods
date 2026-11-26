"""Independent XML-to-published-index evidence; synthetic inputs are labelled below."""

import json
import sqlite3
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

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
