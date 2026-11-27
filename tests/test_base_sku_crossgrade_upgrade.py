"""Source-derived base/upgrade controls at the public search entry points."""

import json
from copy import deepcopy
from xml.etree import ElementTree as ET

import pytest
from fastapi.testclient import TestClient

from search import project_path
from search.api import create_app
from search.build import build_index, load_products
from search.feed import parse_feed
from search.models import Product, Variant
from search.rank import search

FEED = project_path("tests/fixtures/feed_sample.xml")


@pytest.fixture(scope="module")
def catalogue(tmp_path_factory):
    index = tmp_path_factory.mktemp("crossgrade") / "index"
    build_index(FEED, index)
    return parse_feed(FEED), load_products(index), index, list(ET.parse(FEED).iter("offer"))


@pytest.mark.parametrize(("query", "family", "cue"), [
    ("kaspersky small office security", "Kaspersky Small Office Security", "лицензия для ПК"),
    ("сканер-вс", "СКАНЕР-ВС", "Основная лицензия"),
    ("крипто про csp 5.0", "КриптоПро CSP 5.0", "годовая лицензия"),
    ("крипто про csp 5.0 новая лицензия", "КриптоПро CSP 5.0", "годовая лицензия"),
    ("КриптоПро CSP 5.0 на новое рабочее место", "КриптоПро CSP 5.0", "годовая лицензия"),
    ("крипто про csp 5.0 обновление", "КриптоПро CSP версии 5.0", "Лицензия на обновление"),
    ("обновление сканер-вс", "Сканер-ВС", "Обновление до 7-й версии"),
    ("AnyDesk", "AnyDesk", "лицензия на 1 год), Solo"),
    ("kaspersky small office security cross-grade",
     "Kaspersky Small Office Security", "Cross-grade"),
])
def test_source_offer_and_public_backend_parity(catalogue, query, family, cue):
    products, persisted, index, rows = catalogue
    witnesses = {o.get("id"): o for o in rows
                 if family.casefold() in o.findtext("name", "").casefold()
                 and cue in o.findtext("name", "")}
    assert witnesses
    cards = [search(query, products)["results"][0], search(query, persisted, index)["results"][0]]
    with TestClient(create_app(index_dir=index)) as client:
        response = client.get("/search", params={"q": query})
        assert response.status_code == 200
        cards.append(response.json()["results"][0])
    for card in cards:
        assert card["relevant"]
        source = witnesses[card["selected_sku"]]
        assert card["price"] == float(source.findtext("price"))
        assert card["url"] == source.findtext("url")


def test_teamviewer_retained_source_offers(tmp_path):
    # Genuine retained QA source excerpt, not authored catalogue data. The fixture
    # contains only Business 11; this excerpt also preserves ServiceCamp/Business.
    record = json.loads(project_path(
        "docs/qa/2026-11-26-1337/ranked-observations.json"
    ).read_text())

    def find_rows(value):
        if isinstance(value, dict):
            rows = value.get("first_six_variants", [])
            if any("ServiceCamp" in r["name"] for r in rows):
                return rows
            for item in value.values():
                if found := find_rows(item):
                    return found
        elif isinstance(value, list):
            for item in value:
                if found := find_rows(item):
                    return found
        return []

    rows = find_rows(record)
    assert rows
    p = Product("group:61968", "TeamViewer", variants=[Variant(**r) for r in rows])
    expected = next(r for r in rows if r["name"].endswith("(лицензия), Business"))
    with TestClient(create_app(products=[p])) as client:
        card = client.get("/search", params={"q": "teamviewer"}).json()["results"][0]
    assert card["selected_sku"] == expected["sku"]
    assert card["url"] == expected["url"]
    assert card["price"] is None
    assert len(card["variants"]) == len(rows)


@pytest.mark.parametrize("modifier", [
    "Cross-grade", "Crossgrade", "Competitive upgrade", "обновление до версии 8",
    "Перекрестное обновление", "Миграция", "ServiceCamp",
])
def test_unseen_source_roles_and_explicit_requests(modifier):
    base = Variant("base", "Quartz Relay лицензия", "https://example.test/base", price=100)
    extra = Variant("extra", "Quartz Relay " + modifier, "https://example.test/extra", price=1)
    p = Product("synthetic:relay", "Quartz Relay", variants=[extra, base])
    before = deepcopy(p)
    assert search("Quartz Relay", [p])["results"][0]["selected_sku"] == "base"
    assert search("Quartz Relay " + modifier, [p])["results"][0]["selected_sku"] == "extra"
    assert p == before


@pytest.mark.parametrize("query", [
    "крипто про csp 5.0 Ultra обновление",
    "Quartz Missing обновление",
])
def test_modifier_retry_does_not_invent_identity(catalogue, query):
    result = search(query, catalogue[0])
    assert result["relevant_count"] == 0


def test_modifier_retry_preserves_unavailable_version_constraint(catalogue):
    result = search("крипто про csp 99.0 обновление", catalogue[0])
    assert result["understanding"]["constraints"]["version"] == "99.0"
    assert result["results"][0]["constraint_status"]["version"] == "conflict"


def test_short_brand_crossgrade_request(catalogue):
    result = search("kaspersky cross-grade", catalogue[0])
    assert result["relevant_count"] > 0
    card = result["results"][0]
    selected = next(v for v in card["variants"] if v["sku"] == card["selected_sku"])
    assert "Cross-grade" in selected["name"]
