"""Selected-SKU description guards through public entries; all inputs synthetic."""

from copy import deepcopy
from xml.etree.ElementTree import Element, SubElement, tostring

import pytest
from fastapi.testclient import TestClient

from search.api import create_app
from search.build import build_index, load_products
from search.rank import search

# Expected verdicts are explicit purchase assertions, independent of the helper.
CASES = [
    ("Repeated Veto", [("12", "months")],
     "Срок действия: 12 месяцев; не 12 месяцев; не 12 месяцев", "conflict"),
    ("English Veto", [("12", "months")], "Term: 12 months excluded", "conflict"),
    ("Absent Description", [("12", "months")], "", "match"),
    ("Unrelated Numbers", [("12", "months")],
     "Сборка 24.12; 36 пользователей; 18 ГБ; артикул 1200", "match"),
    ("Negative Source", [("не 12 месяцев", None)], "Срок: 12 месяцев", "conflict"),
    ("Unknown Source", [("не определено", None)], "Срок: 12 месяцев", "unknown"),
    ("Repeated Source", [("12", "months"), ("24", "months")],
     "Срок: 12 месяцев", "conflict"),
    ("Description Alone", [], "Срок: 12 месяцев", "unknown"),
    ("Sibling Isolation", [("12", "months")], "Не 12 месяцев", "conflict"),
    ("Negative Description Alone", [], "Не 12 месяцев; не 12 месяцев", "unknown"),
]


@pytest.fixture(scope="module")
def catalogue(tmp_path_factory):
    root = tmp_path_factory.mktemp("duration-description")
    yml = Element("yml_catalog", date="2026-11-27 12:00")
    shop = SubElement(yml, "shop")
    categories = SubElement(shop, "categories")
    SubElement(categories, "category", id="1").text = "Synthetic applications"
    offers = SubElement(shop, "offers")
    for number, (label, periods, description, _) in enumerate(CASES, start=810):
        name = f"Synthetic Quartz {label}"
        SubElement(categories, "category", id=str(number), parentId="1").text = name
        variants = [("guarded", periods, description, "1")]
        if label in {"Description Alone", "Sibling Isolation"}:
            variants.append(("eligible", [("12", "months")], "", "29"))
        for suffix, terms, text, price in variants:
            offer = SubElement(offers, "offer", id=f"{number}-{suffix}",
                               group_id=str(number), available="true")
            for tag, value in {
                "name": name, "url": f"https://example.test/quartz/{number}/{suffix}",
                "categoryId": "1", "price": price, "currencyId": "RUR",
                "description": text,
            }.items():
                SubElement(offer, tag).text = value
            SubElement(offer, "param", name="Тип продукта").text = "софт"
            for value, unit in terms:
                attributes = {"name": "Срок действия"}
                if unit is not None:
                    attributes["unit"] = unit
                SubElement(offer, "param", **attributes).text = value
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
        def run(query, key, sku):
            return {"search": search(query, products,
                                     index_dir=index if request.param == "fts" else None)}
        yield run
    else:
        options = {"products": products} if request.param == "http-memory" else {
            "index_dir": index,
        }
        with TestClient(create_app(**options, baseline_dir=root / "baseline")) as client:
            def run(query, key, sku):
                params = {"q": query, "product_key": key, "sku": sku}
                direct = client.get("/variant-badges", params=params)
                response = client.get("/search", params={"q": query})
                cached = client.get("/variant-badges", params=params)
                assert (direct.status_code, response.status_code, cached.status_code) == (200,) * 3
                return {"search": response.json(), "direct": direct.json(),
                        "cached": cached.json()}
            yield run
    assert products == before


@pytest.mark.parametrize("number,case", list(enumerate(CASES, start=810)),
                         ids=[case[0] for case in CASES])
def test_a1_a2_selected_description_cannot_invent_or_restore_entitlement(
    catalogue, entry, number, case,
):
    label, _, _, expected = case
    key = f"group:{number}"
    sku = f"{number}-guarded"
    query = f"Synthetic Quartz {label} на 12 месяцев"
    products, _, _ = catalogue
    product = next(p for p in products if p.product_key == key)
    original = product.to_dict()
    outcome = entry(query, key, sku)
    response = outcome["search"]
    assert response["query"] == query
    assert response["understanding"]["constraints"] == {"duration_months": 12}
    assert len({card["product_key"] for card in response["results"]}) >= 4
    card = response["results"][0]
    assert card["product_key"] == key
    has_eligible = label in {"Description Alone", "Sibling Isolation"}
    assert card["selected_sku"] == (f"{number}-eligible" if has_eligible else sku)
    assert card["constraint_status"] == {
        "duration_months": "match" if has_eligible else expected,
    }
    by_sku = {v["sku"]: v for v in original["variants"]}
    assert {v["sku"]: v for v in card["variants"]} == by_sku
    selected = by_sku[card["selected_sku"]]
    assert (card["url"], card["price"]) == (selected["url"], selected["price"])
    for mode in ("direct", "cached"):
        if mode in outcome:
            evidence = outcome[mode]
            assert (evidence["query"], evidence["product_key"], evidence["sku"]) == (
                query, key, sku,
            )
            assert evidence["constraint_status"] == {"duration_months": expected}
    assert product.to_dict() == original
