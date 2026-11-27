"""Synthetic source polarity through real build, search and SKU-selection HTTP paths."""

from copy import deepcopy
from xml.etree import ElementTree as ET

import pytest
from fastapi.testclient import TestClient

from search.api import create_app
from search.build import build_index, load_products
from search.rank import search

FAMILY = "Synthetic Meridian"
KEY = "group:synthetic-meridian"


def parameter(value, name="Version"):
    return {"name": name, "value": value, "unit": None}


def write_feed(path, variants, family):
    root = ET.Element("yml_catalog", date="2026-11-25 12:00")
    shop = ET.SubElement(root, "shop")
    categories = ET.SubElement(shop, "categories")
    ET.SubElement(categories, "category", id="software").text = "Synthetic software"
    ET.SubElement(
        categories, "category", id="synthetic-meridian", parentId="software"
    ).text = family
    offers = ET.SubElement(shop, "offers")
    for sku, title, params, price in variants:
        offer = ET.SubElement(
            offers, "offer", id=sku, group_id="synthetic-meridian", available="true"
        )
        for name, value in {
            "name": title,
            "url": f"https://example.test/sku/{sku}",
            "price": str(price),
            "categoryId": "software",
        }.items():
            ET.SubElement(offer, name).text = value
        ET.SubElement(offer, "param", name="Тип продукта").text = "софт"
        for field in params:
            ET.SubElement(offer, "param", name=field["name"]).text = field["value"]
    ET.ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)


@pytest.fixture(params=["memory", "fts"])
def public_paths(request, tmp_path):
    def run(query, variants, expected, selected="source", family=FAMILY):
        feed = tmp_path / "synthetic.xml"
        write_feed(feed, variants, family)
        index = tmp_path / "index"
        knowledge = tmp_path / "knowledge"
        knowledge.mkdir()
        build_index(feed, index, aliases_path=knowledge / "aliases.yaml")
        products = load_products(index)
        before = deepcopy(products)
        indexed = request.param == "fts"
        payload = search(query, products, index if indexed else None, knowledge)
        card = payload["results"][0]
        assert card["product_key"] == KEY
        assert card["constraint_status"] == expected
        assert card["selected_sku"] == selected
        source = next(v for v in products[0].variants if v.sku == selected)
        assert card["price"] == source.price
        assert card["url"] == source.url
        assert next(v for v in card["variants"] if v["sku"] == selected) == source.to_dict()
        assert products == before
        if indexed and card["relevant"]:
            assert card["score_components"]["full_text"] > 0
        app = create_app(
            **({"index_dir": index} if indexed else {"products": products}),
            knowledge_dir=knowledge,
        )
        with TestClient(app) as client:
            selection = {"product_key": KEY, "sku": selected, "q": query}
            direct = client.get("/variant-badges", params=selection)
            assert direct.status_code == 200
            assert direct.json()["constraint_status"] == expected
            response = client.get("/search", params={"q": query})
            assert response.status_code == 200
            http_card = response.json()["results"][0]
            for field in ("selected_sku", "price", "url", "constraint_status", "variants"):
                assert http_card[field] == card[field]
            cached = client.get("/variant-badges", params=selection)
            assert cached.status_code == 200
            assert cached.json() == direct.json()
            # Explicitly selecting a different source SKU must evaluate that SKU.
            for sku, _, _, _ in variants:
                if sku != selected:
                    other = client.get("/variant-badges", params={**selection, "sku": sku})
                    assert other.status_code == 200
                    assert other.json()["constraint_status"] != expected
        return payload

    return run


@pytest.mark.parametrize(
    "fields,title,requested,key,status",
    [
        (["not5.0"], "5.0", "5.0", "version", "conflict"),
        (["не 5.0"], "5.0", "5.0", "version", "conflict"),
        (["5.0 excluded"], "", "5.0", "version", "conflict"),
        (["5.0", "not5.0"], "", "5.0", "version", "conflict"),
        (["not5.0", "5.0"], "", "5.0", "version", "conflict"),
        (["5.0", "4.0"], "5.0", "5.0", "version", "conflict"),
        (["5.0", "5.0"], "5.0", "5.0", "version", "match"),
        (["5.2"], "", "5", "version", "match"),
        (["15.0"], "", "5", "version", "conflict"),
        (["5.2"], "", "5.0", "version", "conflict"),
        (["не определено"], "", "5.0", "version", "unknown"),
        (["не определено"], "5.0", "5.0", "version", "match"),
        (["maybe 5.0"], "5.0", "5.0", "version", "unknown"),
        (["build5.0"], "5.0", "5.0", "version", "unknown"),
        (["5,0"], "5.0", "5.0", "version", "unknown"),
        ([], "not 5.0", "5.0", "version", "conflict"),
        ([], "build5.0", "5.0", "version", "unknown"),
        ([], "not 4.0; version 5.0", "5.0", "version", "match"),
        ([], "на 5 устройств", "5", "version", "unknown"),
        ([], "для Astra Linux 5.0", "5.0", "version", "unknown"),
        ([], "5.0 for Windows Server 2025", "5.0", "version", "match"),
        (["not2028"], "2028", "2028", "year", "conflict"),
        (["2028 исключен"], "", "2028", "year", "conflict"),
        (["2028", "2027"], "", "2028", "year", "conflict"),
        (["2028"], "2028", "2028", "year", "match"),
        (["2028.1"], "", "2028", "year", "unknown"),
        ([], "2028.1", "2028", "year", "unknown"),
        ([], "для Windows Server 2028", "2028", "year", "unknown"),
    ],
)
def test_a1_a2_release_source_polarity(public_paths, fields, title, requested, key, status):
    params = [parameter(value, "Year" if key == "year" else "Version") for value in fields]
    query = f"{FAMILY} {'версии ' if key == 'version' else ''}{requested}"
    public_paths(query, [("source", f"{FAMILY} {title}", params, 137)], {key: status})


@pytest.mark.parametrize("field", ["not5.0", "не 5.0", "5.0 excluded"])
def test_a1_a2_positive_sibling_precedes_cheaper_negated_source(public_paths, field):
    public_paths(
        f"{FAMILY} версии 5.0",
        [
            ("negative", f"{FAMILY} 5.0", [parameter(field)], 1),
            ("source", f"{FAMILY} 5.0", [parameter("5.0")], 137),
        ],
        {"version": "match"},
    )


def test_a2_other_purchase_axes_remain_independent(public_paths):
    public_paths(
        f"{FAMILY} версии 5 новая лицензия на 2 года для Linux",
        [
            (
                "source", f"{FAMILY} 5.0 новая лицензия на 2 года для Linux",
                [parameter("5.0"), parameter("Linux", "Платформа")], 137,
            ),
        ],
        {"version": "match", "duration_months": "match", "license_type": "match", "os": "match"},
    )


def test_a2_group_release_label_does_not_certify_unknown_source(public_paths):
    public_paths(
        f"{FAMILY} версии 5.0",
        [("source", FAMILY, [], 137)],
        {"version": "unknown"},
        family=f"{FAMILY} 5.0",
    )


@pytest.mark.parametrize(
    "fields,title,edition,status",
    [
        (["not Special Edition"], "Special Edition", "Special Edition", "conflict"),
        (["не Special Edition"], "", "Special Edition", "conflict"),
        (["Special Edition excluded"], "", "Special Edition", "conflict"),
        (["Special Edition", "not Special Edition"], "", "Special Edition", "unknown"),
        (["not Special Edition", "Special Edition"], "", "Special Edition", "unknown"),
        (["Special Edition", "Common Edition"], "", "Special Edition", "unknown"),
        (["Special Edition", "Special Edition"], "", "Special Edition", "match"),
        (["Special Edition"], "Common Edition", "Special Edition", "unknown"),
        (["unknown"], "Special Edition", "Special Edition", "unknown"),
        ([], "Special Edition", "Special Edition", "match"),
        ([], "", "Special Edition", "unknown"),
        (["Common Edition"], "Common Edition", "Common Edition", "match"),
        (["Cobalt Edition"], "Cobalt Edition", "Cobalt Edition", "match"),
        (["не Cobalt Edition"], "Cobalt Edition", "Cobalt Edition", "conflict"),
        (["Cobalt Edition (unsupported)"], "", "Cobalt Edition", "conflict"),
    ],
)
def test_a3_edition_source_polarity(public_paths, fields, title, edition, status):
    public_paths(
        f"{FAMILY} {edition}",
        [("source", f"{FAMILY} {title}", [parameter(v, "Редакция") for v in fields], 137)],
        {"edition": status},
        family=f"{FAMILY} {edition}",
    )


def test_a3_positive_edition_precedes_cheaper_negated_source(public_paths):
    public_paths(
        f"{FAMILY} Special Edition",
        [
            ("negative", FAMILY, [parameter("not Special Edition", "Редакция")], 1),
            ("source", FAMILY, [parameter("Special Edition", "Редакция")], 137),
        ],
        {"edition": "match"},
        family=f"{FAMILY} Special Edition",
    )


def test_a3_fallback_card_cannot_borrow_positive_sibling_edition(public_paths):
    payload = public_paths(
        f"{FAMILY} Special Edition",
        [
            ("negative", FAMILY, [parameter("not Special Edition", "Редакция")], 1),
            ("positive", FAMILY, [parameter("Special Edition", "Редакция")], 137),
        ],
        {"edition": "conflict"},
        selected="negative",
    )
    card = payload["results"][0]
    assert not card["relevant"]
    assert "противоречит редакции товара" in card["explanation"]
