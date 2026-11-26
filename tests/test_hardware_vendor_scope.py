"""Explicit hardware vendors through public search; novel catalogues are synthetic."""

from pathlib import Path

import pytest

from search.build import build_index, load_products
from search.rank import search


@pytest.fixture(scope="module")
def genuine(tmp_path_factory):
    index = tmp_path_factory.mktemp("hardware-vendor")
    build_index(Path(__file__).parent / "fixtures/feed_sample.xml", index)
    return load_products(index), index


@pytest.fixture(params=[False, True], ids=["memory", "sqlite"])
def entry(request, genuine):
    products, index = genuine
    return products, index if request.param else None


@pytest.mark.parametrize("query", ["сервер Dell", "Dell сервер", "купить сервер DELL"])
def test_a1_genuine_absent_dell_server_keeps_honest_four_cards(entry, query):
    products, index = entry
    assert any(p.vendor == "Dell Technologies" for p in products)
    assert not any(p.vendor == "Dell Technologies" and p.name.startswith("Сервер")
                   for p in products)
    response = search(query, products, index)
    assert response["understanding"]["intent"] == "hardware_category"
    categories = response["understanding"]["entities"]
    assert categories and all(e["vendor"] == "Dell Technologies" for e in categories)
    assert all(e["product_keys"] == [] for e in categories)
    assert response["relevant_count"] == 0
    assert len({c["product_key"] for c in response["results"]}) >= 4
    by_key = {p.product_key: p for p in products}
    for card in response["results"]:
        assert card["product_key"] in by_key
        assert not card["relevant"]
        assert card["section"] == "Популярное в категории"
        assert "не подтверждено" in card["explanation"]
        assert card["score_components"]["identity"] == 0
        assert card["score_components"]["intent"] == 0
        assert card["selected_sku"] in {v.sku for v in by_key[card["product_key"]].variants}


@pytest.mark.parametrize(("category", "vendor", "source_vendor", "prefix"), [
    ("сервер", "DEPO", "DEPO", ("Rack-сервер", "Микросервер")),
    ("сервер", "INFERIT", "Инферит", ("Сервер INFERIT",)),
    ("сервер", "Инферит", "Инферит", ("Сервер INFERIT",)),
    ("ноутбук", "Lenovo", "Lenovo", ("Ноутбук",)),
    ("ноутбук", "ASUS", "ASUS", ("Ноутбук",)),
    ("коммутатор", "D-Link", "D-Link", ("Коммутатор",)),
    ("коммутатор", "DLink", "D-Link", ("Коммутатор",)),
])
@pytest.mark.parametrize("order", ["{category} {vendor}", "{vendor} {category}",
                                   "купить {category} {vendor}"])
def test_a2_genuine_vendor_category_intersection(entry, category, vendor, source_vendor,
                                                prefix, order):
    products, index = entry
    expected = {p.product_key for p in products
                if p.vendor.casefold() == source_vendor.casefold()
                and p.product_type == "электроника" and p.name.startswith(prefix)}
    response = search(order.format(category=category, vendor=vendor), products, index, limit=100)
    assert response["understanding"]["intent"] == "hardware_category"
    entities = response["understanding"]["entities"]
    assert entities and all(e["kind"] == "category" for e in entities)
    assert {k for e in entities for k in e["product_keys"]} == expected
    relevant = {c["product_key"] for c in response["results"] if c["relevant"]}
    assert relevant == expected
    assert response["relevant_count"] == len(expected)
    assert len(response["results"]) >= 4
    for card in response["results"]:
        assert card["relevant"] == (card["product_key"] in expected)
        if not card["relevant"]:
            assert card["section"] == "Популярное в категории"
