"""Optical units are identity text, not software versions.

Camera rows are unchanged original-source witnesses from T1256. Novel optical
spellings are synthetic queries; no inventory or frozen evaluation rows change.
"""

import json
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest
from fastapi.testclient import TestClient

from search.api import create_app
from search.build import build_index, load_products
from search.normalize import normalize
from search.rank import search
from search.understand import understand

ROOT = Path(__file__).resolve().parents[1]
WITNESSES = json.loads(
    (ROOT / "docs/audits/catalogue-name-sample/witness-source.xml.json").read_text()
)
CAMERAS = [ET.fromstring(WITNESSES[sku]) for sku in ("451723", "453857")]


@pytest.fixture(scope="module")
def catalogue(tmp_path_factory):
    directory = tmp_path_factory.mktemp("optical-source")
    tree = ET.parse(ROOT / "tests/fixtures/feed_sample.xml")
    categories = tree.find("shop/categories")
    # Original full-feed category rows, retained with the unchanged camera offers.
    for category_id, name, parent in [
        ("98672", "Системы безопасности", None),
        ("98673", "IP-видеокамеры", "98672"),
        ("98826", "Аналоговые видеокамеры", "98672"),
    ]:
        if not any(row.get("id") == category_id for row in categories):
            attributes = {"id": category_id}
            if parent:
                attributes["parentId"] = parent
            ET.SubElement(categories, "category", attributes).text = name
    offers = tree.find("shop/offers")
    for camera in CAMERAS:
        assert not any(row.get("id") == camera.get("id") for row in offers)
        offers.append(camera)
    feed = directory / "feed.xml"
    tree.write(feed, encoding="utf-8", xml_declaration=True)
    index = directory / "index"
    build_index(feed, index)
    return load_products(index), index


def assert_camera(response, camera, *, query=None):
    original_name = camera.findtext("name")
    query = original_name if query is None else query
    assert response["query"] == query
    understanding = response["understanding"]
    assert understanding["normalized"] == normalize(query)
    assert "version" not in understanding["constraints"]
    assert understanding["intent"] == "product"
    key = "url:" + camera.findtext("url")
    assert understanding["entities"][0]["product_key"] == key
    card = response["results"][0]
    assert card["product_key"] == key and card["relevant"]
    assert card["name"] == original_name
    assert card["product_type"] == "электроника"
    assert card["vendor"] == camera.findtext("vendor")
    assert card["selected_sku"] == camera.get("id")
    assert card["price"] == float(camera.findtext("price"))
    assert card["url"] == camera.findtext("url")
    variant = next(v for v in card["variants"] if v["sku"] == card["selected_sku"])
    assert variant["name"] == original_name
    assert variant["currency"] == camera.findtext("currencyId")
    assert "version" not in card.get("constraint_status", {})
    assert "верси" not in card["explanation"].casefold()
    assert len({c["product_key"] for c in response["results"]}) >= 4


@pytest.mark.parametrize("camera", CAMERAS, ids=["451723", "453857"])
@pytest.mark.parametrize("sqlite", [False, True], ids=["memory", "sqlite"])
def test_a1_original_camera_public_search(catalogue, camera, sqlite):
    products, index = catalogue
    assert_camera(search(camera.findtext("name"), products, index if sqlite else None), camera)


@pytest.mark.parametrize("sqlite", [False, True], ids=["memory", "sqlite"])
def test_a1_original_camera_http(catalogue, sqlite):
    products, index = catalogue
    app = create_app(index_dir=index) if sqlite else create_app(products=products)
    with TestClient(app) as client:
        for camera in CAMERAS:
            response = client.get("/search", params={"q": camera.findtext("name")})
            assert response.status_code == 200
            assert_camera(response.json(), camera)


@pytest.mark.parametrize("separator", ["‑", "~", "‐", "‒", "―", "∼", "〜"])
@pytest.mark.parametrize("sqlite", [False, True], ids=["memory", "sqlite"])
def test_a2_novel_camera_ranges_public_entries(catalogue, separator, sqlite):
    """Only query punctuation changes; catalogue source rows remain unchanged."""
    products, index = catalogue
    camera = CAMERAS[0]
    query = camera.findtext("name").replace("2.8-12мм", f"2.8{separator}12мм")
    selected_index = index if sqlite else None
    assert_camera(search(query, products, selected_index), camera, query=query)
    app = create_app(index_dir=index) if sqlite else create_app(products=products)
    with TestClient(app) as client:
        response = client.get("/search", params={"q": query})
        assert response.status_code == 200
        assert_camera(response.json(), camera, query=query)


@pytest.mark.parametrize("measurement", [
    "2.8-12мм", "2,8–12 мм", "3.5 — 13.5 MM", "2.8мм-12мм",
    "(2.8mm)", "4,5 mm", "850.5nm", "850,5 нм", "850.5–950.5 nm",
    "2.8 − 8.5 мм", "2.8 - 12 mm", "F2.8mm", "２.８ｍｍ",
    "2.8‑12mm", "2.8~12mm", "2,8 ‑ 12 мм", "2,8 ～ 12 mm",
    "2.8mm~12mm", "850.5∼950.5nm", "850,5〜950,5 нм",
])
def test_a2_novel_unit_spans_do_not_supply_version(catalogue, measurement):
    products, _ = catalogue
    result = understand(f"Камера Acme X7 {measurement}", products)
    assert "version" not in result.constraints


@pytest.mark.parametrize(("query", "version"), [
    ("крипто про csp 5.0", "5.0"), ("КриптоПро CSP5.0", "5.0"),
    ("version 2.8", "2.8"), ("version2.8", "2.8"), ("версия 2,8", "2.8"),
    ("Камера 2.8-12мм version 5.0", "5.0"),
    ("version 2.8 mm", "2.8"), ("версия 2.8 850.5nm", "2.8"),
    ("КриптоПро CSP5.0 объектив 2.8-12мм", "5.0"),
    ("Камера 2.8-12мм version 3", "3"),
    ("Камера 2.8‑12мм version 5.0", "5.0"),
    ("Камера 2.8~12мм version2.8", "2.8"),
    ("КриптоПро CSP5.0 объектив 2.8~12мм", "5.0"),
    ("version2.8 ~ 12mm", "2.8"),
])
def test_a2_explicit_and_bound_software_versions_survive(catalogue, query, version):
    products, _ = catalogue
    assert understand(query, products).constraints["version"] == version


@pytest.mark.parametrize("sqlite", [False, True], ids=["memory", "sqlite"])
def test_a2_csp_version_selects_matching_source_sku(catalogue, sqlite):
    products, index = catalogue
    response = search("КриптоПро CSP5.0", products, index if sqlite else None)
    assert response["understanding"]["constraints"]["version"] == "5.0"
    card = response["results"][0]
    assert card["product_key"] == "group:22268"
    assert card["constraint_status"]["version"] == "match"
    selected = next(v for v in card["variants"] if v["sku"] == card["selected_sku"])
    assert "5.0" in selected["name"]
