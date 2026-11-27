"""Synthetic catalogue controls for identity relevance versus confirmed constraints."""

from copy import deepcopy
from xml.etree.ElementTree import Element, SubElement, tostring

import pytest
from fastapi.testclient import TestClient

from search.api import create_app
from search.build import build_index, load_products
from search.rank import search

# Independent expectations: none are calculated by the production evaluator.
CASES = [
    ("Supported", "на 18 месяцев для 6 пользователей", "18", "6",
     {"duration_months": "match", "users": "match"}),
    ("Term Unknown", "на 18 месяцев для 6 пользователей", "не определено", "6",
     {"duration_months": "unknown", "users": "match"}),
    ("Seats Unknown", "на 18 месяцев для 6 пользователей", "18", "не определено",
     {"duration_months": "match", "users": "unknown"}),
    ("Mixed Conflict", "на 18 месяцев для 6 пользователей", "24", "не определено",
     {"duration_months": "conflict", "users": "unknown"}),
    ("Release Unknown", "версия 5.0 на 18 месяцев", "18", "6",
     {"duration_months": "match", "version": "unknown"}),
    ("Platform Unknown", "на 18 месяцев для Linux", "18", "6",
     {"duration_months": "match", "os": "unknown"}),
    ("Unconstrained", "", "не определено", "не определено", {}),
]


@pytest.fixture(scope="module")
def catalogue(tmp_path_factory):
    root = tmp_path_factory.mktemp("unknown-section-synthetic")
    yml = Element("yml_catalog", date="2026-11-27 12:00")
    shop = SubElement(yml, "shop")
    categories = SubElement(shop, "categories")
    SubElement(categories, "category", id="1").text = "Synthetic applications"
    offers = SubElement(shop, "offers")
    for number, (label, _, term, seats, _) in enumerate(CASES, start=920):
        name = f"Synthetic Lumen {label}"
        SubElement(categories, "category", id=str(number), parentId="1").text = name
        # A cheaper conflicting sibling cannot supply the selected SKU's evidence.
        for suffix, months, count, price in (
            ("selected", term, seats, "73"), ("sibling", "36", "2", "1"),
        ):
            offer = SubElement(offers, "offer", id=f"{number}-{suffix}",
                               group_id=str(number), available="true")
            for tag, value in {
                "name": name, "url": f"https://example.test/lumen/{number}/{suffix}",
                "categoryId": "1", "price": price, "currencyId": "RUR",
                "description": "Synthetic evidence; no inherited entitlement.",
            }.items():
                SubElement(offer, tag).text = value
            SubElement(offer, "param", name="Тип продукта").text = "софт"
            SubElement(offer, "param", name="Срок действия", unit="months").text = months
            SubElement(offer, "param", name="К-во пользователей до", unit="users").text = count
            SubElement(offer, "param", name="Срок действия", unit="months").text = months
    feed = root / "synthetic.xml"
    feed.write_bytes(tostring(yml, encoding="utf-8", xml_declaration=True))
    index = root / "index"
    build_index(feed, index)
    return load_products(index), index, root


@pytest.fixture(scope="module", params=["memory", "fts", "http-memory", "http-fts"])
def entry(request, catalogue):
    products, index, root = catalogue
    before = deepcopy(products)
    if request.param in {"memory", "fts"}:
        def run(query):
            return search(query, products, index_dir=index if request.param == "fts" else None)
        yield run
    else:
        options = {"products": products} if request.param == "http-memory" else {
            "index_dir": index,
        }
        with TestClient(create_app(**options, baseline_dir=root / "baseline")) as client:
            def run(query):
                response = client.get("/search", params={"q": query})
                assert response.status_code == 200
                return response.json()
            yield run
    assert products == before


@pytest.mark.parametrize("number,case", list(enumerate(CASES, start=920)),
                         ids=[case[0] for case in CASES])
def test_a1_a2_exact_requires_all_selected_constraints(catalogue, entry, number, case):
    label, clause, _, _, expected = case
    products, _, _ = catalogue
    query = f"Synthetic Lumen {label} {clause}".strip()
    response = entry(query)
    assert response["query"] == query
    assert set(response["understanding"]["constraints"]) == set(expected)
    assert len({card["product_key"] for card in response["results"]}) >= 4
    card = response["results"][0]
    assert card["product_key"] == f"group:{number}"
    assert card["relevant"] is True
    assert response["relevant_count"] >= 1
    assert card["constraint_status"] == expected
    all_matched = all(value == "match" for value in expected.values())
    assert card["section"] == (
        "Точное совпадение" if all_matched else "Требует проверки ограничений"
    )
    for key, verdict in expected.items():
        if verdict != "match":
            assert f"{key} ({verdict})" in card["explanation"]
    source = next(p for p in products if p.product_key == card["product_key"])
    original = {v.sku: v.to_dict() for v in source.variants}
    assert {v["sku"]: v for v in card["variants"]} == original
    # With no constraints the ordinary commercial preference selects the cheaper sibling.
    selected_sku = f"{number}-selected" if expected else f"{number}-sibling"
    assert card["selected_sku"] == selected_sku
    assert (card["url"], card["price"]) == (
        original[selected_sku]["url"], original[selected_sku]["price"],
    )
    assert sum(card["score_components"].values()) == card["score"]
    for fallback in response["results"][1:]:
        assert fallback["relevant"] is False
        assert fallback["section"] == "Популярное в категории"


@pytest.fixture(scope="module")
def alternative_catalogue(tmp_path_factory):
    """Synthetic offers using a sourced predecessor/successor naming relationship."""
    root = tmp_path_factory.mktemp("unknown-section-alternative")
    yml = Element("yml_catalog", date="2026-11-27 12:00")
    shop = SubElement(yml, "shop")
    categories = SubElement(shop, "categories")
    SubElement(categories, "category", id="1").text = "Synthetic applications"
    offers = SubElement(shop, "offers")
    for number, name in enumerate([
        "Kaspersky Internet Security", "Kaspersky Standard", "Synthetic Comet", "Synthetic Prism",
    ], start=980):
        SubElement(categories, "category", id=str(number), parentId="1").text = name
        offer = SubElement(offers, "offer", id=f"synthetic-{number}",
                           group_id=str(number), available="true")
        for tag, value in {
            "name": name, "url": f"https://example.test/synthetic/{number}",
            "categoryId": "1", "price": "89", "currencyId": "RUR",
        }.items():
            SubElement(offer, tag).text = value
        SubElement(offer, "param", name="Тип продукта").text = "софт"
    feed = root / "synthetic.xml"
    feed.write_bytes(tostring(yml, encoding="utf-8", xml_declaration=True))
    index = root / "index"
    build_index(feed, index)
    return load_products(index), index, root


@pytest.mark.parametrize("mode", ["memory", "fts", "http-memory", "http-fts"])
def test_a2_unknown_successor_remains_an_explained_alternative(alternative_catalogue, mode):
    products, index, root = alternative_catalogue
    before = deepcopy(products)
    query = "Kaspersky Internet Security на 18 месяцев"
    if mode in {"memory", "fts"}:
        response = search(query, products, index_dir=index if mode == "fts" else None)
    else:
        options = {"products": products} if mode == "http-memory" else {"index_dir": index}
        with TestClient(create_app(**options, baseline_dir=root / "baseline")) as client:
            result = client.get("/search", params={"q": query})
            assert result.status_code == 200
            response = result.json()
    cards = {card["product_key"]: card for card in response["results"]}
    assert cards["group:980"]["section"] == "Требует проверки ограничений"
    alternative = cards["group:981"]
    assert alternative["relevant"] is True
    assert alternative["section"] == "Альтернатива"
    assert alternative["constraint_status"] == {"duration_months": "unknown"}
    assert "Преемник" in alternative["explanation"]
    assert "duration_months (unknown)" in alternative["explanation"]
    source = next(p for p in products if p.product_key == "group:981").variants[0]
    assert alternative["selected_sku"] == source.sku
    assert (alternative["url"], alternative["price"]) == (source.url, source.price)
    assert alternative["variants"] == [source.to_dict()]
    assert products == before
