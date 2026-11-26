"""Public switch identity controls: audited source rows and synthetic adversaries."""

import hashlib
import os
from copy import deepcopy
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from search.api import create_app
from search.build import load_products
from search.feed import parse_feed
from search.models import Product, Variant
from search.rank import search
from search.understand import understand

# Exact names/URLs from docs/audits/hardware-scope-identities.md, source 2026-11-25.
# The committed stratified fixture contains no switches. These are source excerpts,
# not generated inventory; SEARCH_SWITCH_PRODUCTS also checks the genuine full index.
SOURCE_SWITCHES = (
    ("141729", "mgs-3712-141729", "ZyXEL MGS-3712 12-port Managed Layer 2+ Metro Gigabit "
     "Switch with 4 of 12 RJ-45 connectors shared with SFP slots"),
    ("405345", "gs2220-50-eu0101f-405345", "ZYXEL NebulaFlex Pro GS2220-50 Hybrid L2 Switch , "
     "19 &quot;rack, 44xGE, 4 combo ports (SFP / RJ-45), 2xSFP, standalone"),
    ("406512", "xs1930-10-zz0101f-406512", "ZYXEL Hybrid Smart Switch ZYXEL NebulaFlex "
     "XS1930-10, rack 19 &quot;, 8xRJ-45: 1 / 2.5 / 5 / 10G, 2xSFP +, standalone /"),
)
# Genuine full-source telephone accessories reviewed during the full-catalog run.
SOURCE_ACCESSORIES = (
    ("468577", "rch40-e2-468577", "Yealink RCH40 (коммутатор неуправляемый E2 PoE 90Вт, "
     "EEE отключен, 4 порта PoE GE, AMS - 2 года)"),
    ("485146", "avhub-485146", "Yealink AVhub (коммутатор аудио и видеопериферии для "
     "терминалов Yealink, AMS - 2 года)"),
)


def scope_keys(result):
    return {key for entity in result.entities for key in entity.get("product_keys", [])}


def named_keys(result):
    return {entity["product_key"] for entity in result.entities if entity["kind"] == "product"}


def synthetic(name, *, product_type="электроника", vendor="Northstar Networks"):
    return Product(
        "synthetic:" + name, name, vendor, product_type=product_type,
        category_ids=["synthetic-switch-leaf"],
        category_path=["Сетевое оборудование", "Коммутаторы"],
    )


@pytest.fixture(scope="module")
def catalog():
    if path := os.environ.get("SEARCH_SWITCH_PRODUCTS"):
        return load_products(path)
    products = parse_feed(Path(__file__).parent / "fixtures/feed_sample.xml")
    for sku, slug, name in SOURCE_SWITCHES:
        url = f"https://store.softline.ru/zyxel/{slug}/"
        products.append(Product(
            "url:" + url, name, "ZyXEL", product_type="электроника",
            category_ids=["85741"], category_path=["Сетевое оборудование", "Коммутаторы"],
            variants=[Variant(sku, name, url)],
        ))
    return products


@pytest.mark.parametrize("query", [
    "коммутатор", "коммутаторы", "купить коммутаторы", "для покупки коммутаторов",
])
def test_a1_audited_switches_and_previous_members(catalog, query):
    result = understand(query, catalog)
    assert result.intent == "hardware_category"
    assert result.entities[0]["semantic_category"] == "network-switches"
    actual = scope_keys(result)
    for sku, slug, name in SOURCE_SWITCHES:
        product = next(p for p in catalog if any(v.sku == sku for v in p.variants))
        assert product.product_key == f"url:https://store.softline.ru/zyxel/{slug}/"
        assert product.name == name
        assert product.category_ids == ["85741"]
        assert product.category_path == ["Сетевое оборудование", "Коммутаторы"]
        assert product.product_key in actual
    if os.environ.get("SEARCH_SWITCH_PRODUCTS"):
        # Independently audited source denominator, including all 412 former members.
        expected = {p.product_key for p in catalog if p.category_ids == ["85741"]}
        assert len(expected) == 415
        assert actual == expected


@pytest.mark.parametrize("sku", [row[0] for row in SOURCE_SWITCHES])
def test_a2_audited_switch_exact_names_remain_retrievable(catalog, sku):
    product = next(p for p in catalog if any(v.sku == sku for v in p.variants))
    assert named_keys(understand(product.name, catalog)) == {product.product_key}


@pytest.mark.parametrize(("sku", "slug", "name"), SOURCE_ACCESSORIES)
def test_a2_genuine_telephone_accessory_mentions_keep_their_identity(catalog, sku, slug, name):
    url = f"https://store.softline.ru/yealink/{slug}/"
    if os.environ.get("SEARCH_SWITCH_PRODUCTS"):
        product = next(p for p in catalog if any(v.sku == sku for v in p.variants))
    else:
        product = Product(
            "url:" + url, name, "Yealink", product_type="электроника",
            category_ids=["85134"], category_path=["Телефония", "Аксессуары для телефонов"],
            variants=[Variant(sku, name, url)],
        )
    assert product.name == name
    assert product.product_key == "url:" + url
    assert product.category_ids == ["85134"]
    assert product.category_path == ["Телефония", "Аксессуары для телефонов"]
    assert scope_keys(understand("коммутаторы", [product])) == set()
    assert named_keys(understand(product.name, [product])) == {product.product_key}


@pytest.mark.parametrize("name", [
    "Northstar Networks NX-57 24-port Managed Layer 3 Switch with 2 SFP slots",
    "Northstar Networks Hybrid Smart Switch NX-57",
    "Northstar Networks NX-57 Switch",
    "Northstar Networks коммутатор NX-57",
    "Коммутатор Орбита NX-57",
    "Switch NX-57",
    "Northstar Networks NX-57 Switch rack-mountable fanless",
    "Northstar Networks NX-57 Switch with 4 SFP ports",
])
def test_a1_novel_complete_switch_identities(name):
    product = synthetic(name)
    result = understand("коммутаторы", [product])
    assert scope_keys(result) == {product.product_key}


REVIEW_NEGATIVE_TITLES = (
    "NX-57 Switch Rack Mount Kit",
    "NX-57 Switch Replacement Fan",
    "NX-57 Switch-compatible access point",
    "NX-57 Switch Rack Mount Kits",
    "NX-57 Switch replacement fans",
    "NX-57 Switch rack brackets",
    "NX-57 Switch cooling assembly",
    "NX-57 Switch spare parts",
    "NX-57 Switch chassis",
    "NX-57 Switch accessories",
    "NX-57 Switch-compatible wireless bridge",
    "NX-57 Switch compatibility card",
    "NX-57 Switch совместимый медиаконвертер",
    "NX-57 комплект монтажа Switch",
    "NX-57 вентилятор для Switch",
    "NX-57 Switch запасные части",
    "NX-57 Switch монтажный набор",
    "NX-57 Switch cooling fans",
    "Switch Rack Mount Kit",
    "Switch Replacement Fan",
    "Switch-compatible access point",
)


NEGATIVE_NAMES = (
    "Northstar Networks NX-57 Switch Support",
    "Northstar Networks NX-57 Switch Software",
    "Northstar Networks NX-57 Switch License",
    "Northstar Networks NX-57 Switch rack mounting kit",
    "Northstar Networks NX-57 Switch power supply",
    "Northstar Networks NX-57 Switch transceiver",
    "Northstar Networks NX-57 Switch cable",
    "Northstar Networks NX-57 Switch module",
    "Northstar Networks NX-57 Router with Switch compatibility",
    "Northstar Networks NX-57 Adapter for Switch",
    "Northstar Networks NX-57 compatible with Switch",
    "Northstar Networks NX-57 для коммутатора Switch",
    "Northstar Networks поддержка коммутатора NX-57 Switch",
    "Northstar Networks модуль NX-57 Switch",
    "Northstar Networks блок питания NX-57 Switch",
    "Switch NX-57 Support",
    "Коммутатор NX-57 комплект крепления",
    "NX-57 Switch-compatible antenna",
    "Northstar Networks Switchless NX-57",
    "Northstar Networks AVhub (коммутатор аудио и видеопериферии для терминалов)",
    "Northstar Networks RCH40 (коммутатор для подключения телефонной периферии)",
) + tuple("Northstar Networks " + title for title in REVIEW_NEGATIVE_TITLES)


@pytest.mark.parametrize("name", NEGATIVE_NAMES)
def test_a2_incidental_names_are_not_complete_switches(name):
    # Deliberately misleading switch ancestry and electronics type cannot admit
    # a support/software/accessory identity through an incidental name mention.
    product = synthetic(name)
    assert scope_keys(understand("коммутаторы", [product])) == set()


@pytest.mark.parametrize("name", NEGATIVE_NAMES)
def test_a2_exact_named_negative_identity_remains_retrievable(name):
    product = synthetic(name)
    result = understand(name, [product])
    assert result.intent == "product"
    assert named_keys(result) == {product.product_key}
    assert result.entities[0]["mechanism"] == "exact"


@pytest.mark.parametrize("leaf", ["Коммутаторы", "Сопутствующее оборудование", "Аксессуары"])
@pytest.mark.parametrize("titles", [REVIEW_NEGATIVE_TITLES[:3], REVIEW_NEGATIVE_TITLES[9:12]])
def test_b1_http_relevance_and_exact_retrieval(leaf, titles):
    # Synthetic complete switch plus three unrelated accessory/compatibility
    # identities: HTTP must keep four honest cards without four relevant switches.
    products = [synthetic("Northstar Networks NX-57 Switch")]
    for title in titles:
        product = synthetic("Northstar Networks " + title)
        product.category_path[-1] = leaf
        products.append(product)
    before = deepcopy(products)
    with TestClient(create_app(products=products)) as client:
        response = client.get("/search", params={"q": "коммутаторы"})
        assert response.status_code == 200
        cards = response.json()["results"]
        assert len(cards) == len({card["product_key"] for card in cards}) == 4
        assert {card["product_key"] for card in cards if card["relevant"]} == {
            products[0].product_key
        }
        for product in products[1:]:
            response = client.get("/search", params={"q": product.name})
            assert response.status_code == 200
            card = response.json()["results"][0]
            assert card["product_key"] == product.product_key
            assert card["relevant"] is True
    assert products == before


def test_a2_type_description_and_raw_ancestry_are_preserved(catalog):
    complete = synthetic("Northstar Networks NX-57 Switch")
    software = synthetic("Northstar Networks NX-58 Switch", product_type="софт")
    incidental = synthetic("Northstar Networks NX-59 monitoring appliance")
    incidental.description = "Compatible with Northstar Networks NX-57 Switch"
    products = [*catalog, complete, software, incidental]
    before = deepcopy(products)
    keys = scope_keys(understand("коммутаторы", products))
    assert complete.product_key in keys
    assert software.product_key not in keys
    assert incidental.product_key not in keys
    assert products == before


def test_a1_a2_rank_uses_scope_and_keeps_named_accessory():
    complete = synthetic("Northstar Networks NX-57 Switch")
    accessory = synthetic("Northstar Networks NX-57 Switch power supply")
    products = [accessory, complete]
    result = search("коммутаторы", products)
    assert result["results"][0]["product_key"] == complete.product_key
    assert scope_keys(understand("коммутаторы", products)) == {complete.product_key}
    assert search(accessory.name, products)["results"][0]["product_key"] == accessory.product_key


def test_a2_source_and_frozen_inputs_unchanged_by_public_calls(catalog):
    paths = [Path(__file__).parent / "fixtures/feed_sample.xml",
             *sorted(Path("data/eval").rglob("*"))]
    paths = [path for path in paths if path.is_file()]

    def hashes():
        return {str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in paths}

    before = hashes()
    for query in ("коммутаторы", SOURCE_SWITCHES[0][2]):
        understand(query, catalog)
    assert hashes() == before
