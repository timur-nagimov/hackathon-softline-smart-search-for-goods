"""Same-model INFERIT platforms and exact duplicate laptop offers share one family key.

Real source rows come from tests/fixtures/feed_sample.xml via the production parser.
Full-index observation (A2): /search?q=сервер listed 542027, 542029, 542031 and 542032
in its top 4, which are only two INFERIT platforms (RS108 R1G2D24 and RS108 R1G3D32,
checked against inferit.com/configure/server on 2026-11-27); with the proven keys
search.rank collapses them to one card per platform and the freed slots go to other
relevant products. The same holds for the ASUS 495888/538620 laptop pair.
"""

import xml.etree.ElementTree as ET
from copy import deepcopy
from pathlib import Path

import pytest

from search.families import hardware_family_identity
from search.feed import parse_feed

ROOT = Path(__file__).resolve().parents[1]
SKUS = ("542026", "542027", "542029", "542031", "542032",
        "495888", "538620", "501853", "531179", "501525", "501826")


@pytest.fixture(scope="module")
def products(tmp_path_factory):
    root = ET.parse(ROOT / "tests/fixtures/feed_sample.xml").getroot()
    categories = {e.get("id"): e for e in root.findall("shop/categories/category")}
    offers = {e.get("id"): e for e in root.findall("shop/offers/offer")}
    tiny = ET.Element("yml_catalog", root.attrib)
    shop = ET.SubElement(tiny, "shop")
    cats = ET.SubElement(shop, "categories")
    needed = set()
    for sku in SKUS:
        key = offers[sku].findtext("categoryId")
        while key:
            needed.add(key)
            key = categories[key].get("parentId")
    for key in sorted(needed):
        cats.append(deepcopy(categories[key]))
    target = ET.SubElement(shop, "offers")
    for sku in SKUS:
        target.append(deepcopy(offers[sku]))
    path = tmp_path_factory.mktemp("inferit") / "src.xml"
    ET.ElementTree(tiny).write(path, encoding="utf-8")
    return {p.variants[0].sku: p for p in parse_feed(path)}


def _key(product):
    return hardware_family_identity(product)["key"]


def test_a1_inferit_platforms(products):
    k = {s: _key(products[s]) for s in SKUS}
    assert k["542027"] == k["542029"]
    assert k["542031"] == k["542032"]
    assert k["542027"] != k["542031"]
    assert k["542026"] not in {k["542027"], k["542031"]}
    for s in ("542027", "542029", "542031", "542032", "542026"):
        assert hardware_family_identity(products[s])["proven"] is True


def test_a1_laptops(products):
    k = {s: _key(products[s]) for s in SKUS}
    assert k["495888"] == k["538620"]
    assert k["501853"] == k["531179"]
    assert k["495888"] != k["501853"]
    assert k["501525"] != k["501826"]


def test_a1_offers_preserved_and_no_mutation(products):
    p = products["538620"]
    before = p.to_dict()
    identity = hardware_family_identity(p)
    assert p.to_dict() == before
    assert identity["evidence"][0]["sku"] == "538620"
    assert identity["evidence"][0]["url"] == p.variants[0].url


def _variant(p, sku):
    q = deepcopy(p)
    v = q.variants[0]
    v.sku = sku
    v.url = f"https://example.test/{sku}"
    v.raw_fields["attributes"]["id"] = sku
    v.raw_fields["fields"]["url"] = [v.url]
    q.product_key = f"url:{v.url}"
    return q


def _rename(q, name):
    q.name = q.variants[0].name = name
    q.variants[0].raw_fields["fields"]["name"] = [name]


def test_a1_unseen_inferit_configuration_same_platform(products):
    q = _variant(products["542027"], "synthetic-1")
    assert _key(q) == _key(products["542027"])


def test_a1_incomplete_or_different_platform_stays_separate(products):
    for name in ("Сервер INFERIT RS108", "Сервер INFERIT RS108 R1G2/x",
                 "Сервер INFERIT RS108 R1G2D24"):
        q = _variant(products["542027"], "synthetic-2")
        _rename(q, name)
        identity = hardware_family_identity(q)
        assert identity["proven"] is False and identity["key"] == q.product_key


def test_a1_laptop_different_mpn_or_param_stays_separate(products):
    base = products["495888"]
    q = _variant(base, "synthetic-3")
    q.variants[0].vendor_code = "OTHER"
    q.variants[0].raw_fields["fields"]["vendorCode"] = ["OTHER"]
    assert _key(q) != _key(base)
    q = _variant(base, "synthetic-4")
    q.variants[0].params.append({"name": "Цвет", "value": "красный", "unit": None})
    assert _key(q) != _key(base)
