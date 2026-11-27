"""Source-backed base/add-on selection through the public rules pipeline."""

from copy import deepcopy
from xml.etree import ElementTree

import pytest
from fastapi.testclient import TestClient

from search import project_path
from search.api import create_app
from search.build import build_index, load_products
from search.feed import parse_feed
from search.models import Product, Variant
from search.rank import search

FIXTURE = project_path("tests/fixtures/feed_sample.xml")


@pytest.fixture(scope="module")
def catalogue(tmp_path_factory):
    index = tmp_path_factory.mktemp("base-offer") / "index"
    build_index(FIXTURE, index)
    return parse_feed(FIXTURE), load_products(index), index


def test_a1_genuine_anydesk_source_witness_and_backend_parity(catalogue, monkeypatch):
    monkeypatch.delenv("SEARCH_LLM_API_KEY", raising=False)
    products, persisted, index = catalogue
    offers = {o.get("id"): o for o in ElementTree.parse(FIXTURE).iter("offer")}
    base, addon = offers["402265"], offers["494431"]
    assert "лицензия на 1 год" in base.findtext("name")
    assert "Additional Managed Devices" in addon.findtext("name")
    assert base.findtext("param[@name='Тип лицензии']") == "Полная версия"
    assert addon.findtext("param[@name='Тип лицензии']") == "Полная версия"
    direct = search("AnyDesk", products)["results"][0]
    fts = search("AnyDesk", persisted, index_dir=index)["results"][0]
    with TestClient(create_app(index_dir=index)) as client:
        response = client.get("/search", params={"q": "AnyDesk"})
        assert response.status_code == 200
        http = response.json()["results"][0]
        assert client.get("/").status_code == 200
    for card in (direct, fts, http):
        assert card["product_key"] == "group:306539"
        assert card["selected_sku"] == "402265"
        assert card["price"] == float(base.findtext("price")) == 37358
        assert card["url"] == base.findtext("url")
        selected = next(v for v in card["variants"] if v["sku"] == card["selected_sku"])
        assert selected["name"] == base.findtext("name")
        assert len(card["variants"]) == 11
        assert card["relevant"] and card["section"] == "Точное совпадение"


def offer(sku, title, price=1, **kwargs):
    return Variant(sku, title, f"https://example.test/{sku}", price=price,
                   available=True, **kwargs)


@pytest.mark.parametrize("addon", [
    "Additional Concurrent connection", "Additional Users", "Additional Managed Devices",
    "Custom Namespace", "Upgrade only", "Add-on", "дополнительное подключение",
    "дополнительный пользователь", "дополнительное устройство", "дополнение",
])
@pytest.mark.parametrize("source", ["title", "parameter"])
def test_a1_unseen_family_source_semantics_override_cheaper_addon(addon, source):
    extra = offer("cheap", "Nebula Relay " + (addon if source == "title" else "лицензия"),
                  params=[{"name": "Тип лицензии", "value": addon, "unit": None}]
                  if source == "parameter" else [])
    base = offer("base", "Nebula Relay лицензия на 1 год", 150)
    p = Product("synthetic:relay", "Nebula Relay", variants=[extra, base])
    before = deepcopy(p)
    card = search("Nebula Relay", [p])["results"][0]
    assert card["selected_sku"] == base.sku
    assert (card["price"], card["url"]) == (base.price, base.url)
    assert p == before


@pytest.mark.parametrize(("query", "sku"), [
    ("additional connection AnyDesk", "404142"),
    ("Custom Namespace AnyDesk", "404144"),
    ("additional managed devices AnyDesk", "494431"),
])
def test_a2_explicit_genuine_addon_remains_selected(catalogue, query, sku):
    products, persisted, index = catalogue
    witness = next(v for p in products for v in p.variants if v.sku == sku)
    cards = [search(query, products)["results"][0],
             search(query, persisted, index_dir=index)["results"][0]]
    with TestClient(create_app(index_dir=index)) as client:
        cards.append(client.get("/search", params={"q": query}).json()["results"][0])
    for card in cards:
        assert card["selected_sku"] == sku
        assert (card["price"], card["url"]) == (witness.price, witness.url)


@pytest.mark.parametrize(("query", "sku", "price"), [
    ("astra linux", "517991", 3100),
    ("Microsoft Office для дома и бизнеса", "473582", 36584),
])
def test_a2_genuine_controls_keep_source_selection(catalogue, query, sku, price):
    products, _, _ = catalogue
    card = search(query, products)["results"][0]
    assert (card["selected_sku"], card["price"]) == (sku, price)
    source = next(v for p in products for v in p.variants if v.sku == sku)
    assert card["url"] == source.url


def test_a2_renewal_and_hard_requirements_precede_base_preference():
    p = Product("synthetic:relay", "Nebula Relay", variants=[
        offer("base", "Nebula Relay 4.0 Common Edition Windows на 2 пользователей на 1 год "
              "новая лицензия", 100),
        offer("fits", "Nebula Relay 5.0 Special Edition Linux на 8 пользователей на 2 года "
              "продление дополнительного подключения", 5),
    ])
    query = "Nebula Relay 5.0 Special Edition на Linux на 8 пользователей на 2 года продление"
    card = search(query, [p])["results"][0]
    assert card["selected_sku"] == "fits"
    assert set(card["constraint_status"].values()) == {"match"}
    assert (card["price"], card["url"]) == (5, p.variants[1].url)


@pytest.mark.parametrize("title", ["Nebula Relay дополнительное подключение", "Nebula Relay"])
def test_a2_no_base_entitlement_invented_for_addon_or_unknown_only(title):
    p = Product("synthetic:relay", "Nebula Relay", variants=[offer("only", title)])
    card = search("Nebula Relay", [p])["results"][0]
    assert card["selected_sku"] == "only"
    assert "базовая лицензия подтверждена" not in card["explanation"].lower()
    assert card["constraint_status"] == {}
    assert card["variants"] == [p.variants[0].to_dict()]
