"""Scoped exclusions: unchanged source fixture and explicitly synthetic identities."""

import json
import sqlite3
from dataclasses import replace
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest

from search.build import build_index, load_products
from search.models import Product, Variant
from search.normalize import normalize
from search.rank import search
from search.understand import understand


@pytest.fixture(scope="module")
def genuine(tmp_path_factory):
    index = tmp_path_factory.mktemp("negation-source")
    build_index(Path(__file__).parent / "fixtures/feed_sample.xml", index)
    return load_products(index), index


@pytest.mark.parametrize("sqlite", [False, True])
@pytest.mark.parametrize("query", [
    "сервер, не антивирус", "офис без Microsoft", "office without Microsoft",
    "AnyDesk without Kaspersky", "AnyDesk не Microsoft", "AnyDesk не антивирус",
])
def test_a1_source_exclusions_in_relevance_and_fallback(genuine, sqlite, query):
    from search.understand import is_excluded

    products, index = genuine
    response = search(query, products, index if sqlite else None, limit=30)
    parsed = response["understanding"]
    exclusions = parsed["constraints"]["excluded_entities"]
    assert exclusions
    by_key = {p.product_key: p for p in products}
    assert len(response["results"]) >= 4
    assert any(is_excluded(p, exclusions) for p in products)
    for card in response["results"]:
        assert not is_excluded(by_key[card["product_key"]], exclusions)
        assert "excluded_entities" not in card["constraint_status"]
    assert parsed["normalized"] == normalize(query)
    if query.startswith("сервер"):
        assert parsed["intent"] == "hardware_category"
        assert all(c["product_type"] == "электроника" and c["relevant"]
                   for c in response["results"][:4])
    elif query.startswith("AnyDesk"):
        assert response["results"][0]["product_key"] == "group:306539"
    else:
        assert parsed["intent"] == "software_category"
        assert any(c["relevant"] for c in response["results"])


@pytest.fixture(scope="module")
def neutral(tmp_path_factory):
    products = [Product(
        product_key=f"group:neutral-{i}", name=name, vendor=vendor,
        category_ids=[category], category_path=["Synthetic tools", category],
        variants=[Variant(sku=str(i), name=name + " version 5.0 2024", url=f"https://example.org/{i}",
                          price=100 + i, available=True, params=[
                              {"name": "Срок действия", "value": "2 года", "unit": None},
                              {"name": "Количество пользователей", "value": "10", "unit": None},
                          ])],
    ) for i, (name, vendor, category) in enumerate([
        ("Quartz Editor", "Northwind Labs", "Editors"),
        ("Violet Editor", "Southwind Labs", "Editors"),
        ("Amber Archive", "Southwind Labs", "Archives"),
        ("Jade Archive", "Northwind Labs", "Archives"),
        ("Opal Viewer", "Eastwind Labs", "Viewers"),
        ("Cobalt Viewer", "Westwind Labs", "Viewers"),
    ])]
    index = tmp_path_factory.mktemp("negation-neutral")
    with sqlite3.connect(index / "search.sqlite3") as db:
        db.execute("CREATE VIRTUAL TABLE products_fts USING fts5("
                   "product_key UNINDEXED,name,vendor,aliases,category,description)")
        db.executemany("INSERT INTO products_fts VALUES (?,?,?,?,?,?)", [
            (p.product_key, p.name, p.vendor, "", " ".join(p.category_path), "") for p in products
        ])
    return products, index


@pytest.mark.parametrize("sqlite", [False, True])
@pytest.mark.parametrize(("negative", "kind", "removed"), [
    ("без Southwind Labs", "vendor", {1, 2}),
    ("without Southwind Labs", "vendor", {1, 2}),
    ("не Violet Editor", "product", {1}),
    ("not Violet Editor", "product", {1}),
    ("без Archives", "category", {2, 3}),
    ("without Archives", "category", {2, 3}),
])
def test_a2_neutral_scopes_and_positive_constraints(neutral, sqlite, negative, kind, removed):
    products, index = neutral
    query = f"Quartz Editor version 5.0 2024 на 2 года для 10 пользователей {negative}"
    response = search(query, products, index if sqlite else None)
    constraints = response["understanding"]["constraints"]
    assert constraints["version"] == "5.0" and constraints["year"] == 2024
    assert constraints["duration_months"] == 24 and constraints["users"] == 10
    assert constraints["excluded_entities"][0]["kind"] == kind
    assert response["results"][0]["product_key"] == products[0].product_key
    assert len(response["results"]) == len(products) - len(removed)
    assert not {products[i].product_key for i in removed}.intersection(
        c["product_key"] for c in response["results"])
    assert all("excluded_entities" not in c["constraint_status"] for c in response["results"])


@pytest.mark.parametrize("suffix", ["не только Southwind Labs", "not only Southwind Labs",
                                     "без UnrecordedVendor", "without Southwimd"])
def test_a2_nonexclusive_and_unknown_never_invent_exclusions(neutral, suffix):
    products, _ = neutral
    result = understand("Quartz Editor " + suffix, products)
    assert not result.constraints.get("excluded_entities")
    assert result.entities[0]["product_key"] == products[0].product_key


def test_a2_all_excluded_does_not_fabricate_minimum(neutral):
    products, _ = neutral
    response = search("Quartz Editor without Southwind Labs without Northwind Labs", products)
    assert len(response["results"]) == 2
    assert all(c["vendor"] in {"Eastwind Labs", "Westwind Labs"} for c in response["results"])


@pytest.mark.parametrize("query", ["фыекф дштгч без Microsoft", "КриптоПро CSP5.0 без Microsoft"])
def test_a2_corrected_identity_and_software_version(genuine, query):
    products, _ = genuine
    result = understand(query, products)
    assert result.constraints["excluded_entities"]
    assert result.entities[0]["product_key"] == (
        "group:121231" if query.startswith("фыекф") else "group:22268")
    if "5.0" in query:
        assert result.constraints["version"] == "5.0"


@pytest.mark.parametrize("query", ["Quartz Editor without Violet Editor",
                                  "Quartz Editor не Violet Editor"])
def test_a2_negative_product_cannot_become_positive_entity(neutral, query):
    products, _ = neutral
    result = understand(query, products)
    assert {e.get("product_key") for e in result.entities} == {products[0].product_key}
    assert result.constraints["excluded_entities"] == [{
        "kind": "product", "target": products[1].product_key,
        "matched": query[query.index("without"):] if "without" in query else "не Violet Editor",
    }]


def test_a2_fts_uses_only_positive_spans(neutral, monkeypatch):
    import search.rank as rank

    products, index = neutral
    calls = []
    original = rank._fts

    def observe(query, directory):
        calls.append(query)
        return original(query, directory)

    monkeypatch.setattr(rank, "_fts", observe)
    search("Quartz Editor without Violet Editor", products, index)
    assert len(calls) == 1 and normalize(calls[0]) == "quartz editor"


def test_a3_retrieval_metadata_is_not_sku_evidence(neutral):
    from search.rank import _constraint_status

    products, _ = neutral
    constraints = understand("Quartz Editor without Southwind Labs", products).constraints
    assert _constraint_status(products[0].variants[0], constraints) == {}


@pytest.mark.parametrize("suffix", ["не только Southwind Labs", "not only Southwind Labs"])
def test_a2_nonexclusive_negative_syntax_keeps_original_positive_behavior(neutral, suffix):
    products, index = neutral
    response = search("Quartz Editor " + suffix, products, index)
    assert len(response["results"]) == len(products)
    assert {c["product_key"] for c in response["results"]} == {p.product_key for p in products}


@pytest.mark.parametrize("query", ["office", "office suites", "нужен office для 7 пользователей",
                                  "office not Adobe Systems", "office без КриптоПро"])
def test_a2_english_office_is_a_general_workplace_category(genuine, query):
    products, index = genuine
    response = search(query, products, index)
    parsed = response["understanding"]
    assert parsed["intent"] == ("task" if "7" in query else "software_category")
    assert parsed["entities"][0]["semantic_category"] == "office-suites"
    assert response["results"][0]["relevant"]
    if "7" in query:
        assert parsed["constraints"]["users"] == 7


@pytest.mark.parametrize("suffix", ["", " without Adobe Systems"])
def test_a2_english_category_never_overrides_exact_qualified_identity(genuine, suffix):
    products, index = genuine
    name = next(p.name for p in products if p.product_key == "group:391338")
    response = search(name + suffix, products, index)
    assert response["understanding"]["intent"] == "product"
    assert response["results"][0]["product_key"] == "group:391338"


@pytest.mark.parametrize("query", ["AnyDesk without office", "AnyDesk не office suites"])
def test_a2_english_workplace_category_can_itself_be_excluded(genuine, query):
    products, index = genuine
    response = search(query, products, index, limit=len(products))
    excluded = response["understanding"]["constraints"]["excluded_entities"]
    assert all(e["kind"] == "category" for e in excluded)
    suite_keys = {key for e in understand("office", products).entities for key in e["product_keys"]}
    assert suite_keys and not suite_keys.intersection(c["product_key"] for c in response["results"])
    assert response["results"][0]["product_key"] == "group:306539"


@pytest.mark.parametrize("name", ["Violet Office Toolkit", "Quartz Office Toolkit"])
@pytest.mark.parametrize("suffix", ["", " without Southwind Labs"])
def test_a2_generic_english_category_does_not_swallow_longer_product_typo(neutral, name, suffix):
    products, _ = neutral
    product = Product(product_key="group:neutral-office", name=name, vendor="Eastwind Labs")
    result = understand(name.replace("t", "", 1) + suffix, [*products, product])
    assert result.intent == "product"
    assert result.entities[0]["product_key"] == product.product_key


@pytest.fixture(scope="module")
def optical(tmp_path_factory):
    root = Path(__file__).resolve().parents[1]
    witnesses = json.loads((root / "docs/audits/catalogue-name-sample/witness-source.xml.json")
                           .read_text())
    cameras = [ET.fromstring(witnesses[sku]) for sku in ("451723", "453857")]
    tree = ET.parse(root / "tests/fixtures/feed_sample.xml")
    for camera in cameras:
        tree.find("shop/offers").append(camera)
    categories = tree.find("shop/categories")
    for key, name in [("98672", "Системы безопасности"), ("98673", "IP-видеокамеры"),
                      ("98826", "Аналоговые видеокамеры")]:
        if not any(c.get("id") == key for c in categories):
            ET.SubElement(categories, "category", {"id": key}).text = name
    directory = tmp_path_factory.mktemp("negation-optical-source")
    feed = directory / "feed.xml"
    tree.write(feed, encoding="utf-8", xml_declaration=True)
    index = directory / "index"
    build_index(feed, index)
    return load_products(index), index, cameras


@pytest.mark.parametrize("sqlite", [False, True])
@pytest.mark.parametrize("camera_number", [0, 1])
def test_a2_original_optical_units_survive_negative_context(optical, sqlite, camera_number):
    products, index, cameras = optical
    camera = cameras[camera_number]
    query = camera.findtext("name") + " без Microsoft"
    response = search(query, products, index if sqlite else None)
    assert "version" not in response["understanding"]["constraints"]
    card = response["results"][0]
    assert card["relevant"] and card["selected_sku"] == camera.get("id")
    assert card["url"] == camera.findtext("url")
    assert card["price"] == float(camera.findtext("price"))
    assert "version" not in card["constraint_status"]


@pytest.mark.parametrize("sqlite", [False, True])
@pytest.mark.parametrize("marker", ["не", "без", "not", "without"])
def test_a2_exact_source_negative_keeps_comma_bearing_identity(genuine, sqlite, marker):
    products, index = genuine
    negative = next(p for p in products
                    if p.product_key == "url:https://store.softline.ru/iru/400899-68844/")
    assert negative.name == "ПК IRU City 519 MT, 400899"
    assert any(v.sku == "68844" for v in negative.variants)
    query = f"AnyDesk {marker} {negative.name}"
    response = search(query, products, index if sqlite else None, limit=30)
    parsed = response["understanding"]
    assert parsed["normalized"] == normalize(query)
    assert parsed["intent"] == "product"
    assert {e.get("product_key") for e in parsed["entities"]} == {"group:306539"}
    assert parsed["constraints"]["excluded_entities"] == [{
        "kind": "product", "target": negative.product_key,
        "matched": f"{marker} {negative.name}",
    }]
    assert response["results"][0]["product_key"] == "group:306539"
    assert negative.product_key not in {c["product_key"] for c in response["results"]}
    assert len(response["results"]) >= 4


@pytest.fixture(scope="module")
def punctuated(neutral, tmp_path_factory):
    products, _ = neutral
    products = [replace(p, vendor=p.vendor.replace("Southwind Labs", "Southwind, Labs"),
                        category_path=[c.replace("Archives", "Archives, records")
                                       for c in p.category_path]) for p in products]
    products.append(Product(product_key="group:punctuated", vendor="Eastwind Labs",
                            name="Violet Editor, Series B; Revision C", variants=[
                                Variant(sku="punctuated",
                                        name="Violet Editor, Series B; Revision C",
                                        url="https://example.org/punctuated", price=200),
                            ]))
    index = tmp_path_factory.mktemp("negation-punctuated")
    with sqlite3.connect(index / "search.sqlite3") as db:
        db.execute("CREATE VIRTUAL TABLE products_fts USING fts5("
                   "product_key UNINDEXED,name,vendor,aliases,category,description)")
        db.executemany("INSERT INTO products_fts VALUES (?,?,?,?,?,?)", [
            (p.product_key, p.name, p.vendor, "", " ".join(p.category_path), "") for p in products
        ])
    return products, index


@pytest.mark.parametrize("sqlite", [False, True])
@pytest.mark.parametrize("marker", ["не", "без", "not", "without"])
@pytest.mark.parametrize(("name", "kind", "removed"), [
    ("Violet Editor, Series B; Revision C", "product", {"group:punctuated"}),
    ("Southwind, Labs", "vendor", {"group:neutral-1", "group:neutral-2"}),
    ("Archives, records", "category", {"group:neutral-2", "group:neutral-3"}),
])
def test_a2_neutral_punctuation_resolves_longest_known_scope(
    punctuated, sqlite, marker, name, kind, removed,
):
    products, index = punctuated
    query = f"Quartz Editor version 5.0 2024 на 1.5 года для 10 пользователей {marker} {name}"
    response = search(query, products, index if sqlite else None)
    parsed = response["understanding"]
    constraints = parsed["constraints"]
    assert constraints["version"] == "5.0" and constraints["year"] == 2024
    assert constraints["duration_months"] == 18 and constraints["users"] == 10
    assert len(constraints["excluded_entities"]) == 1
    exclusion = constraints["excluded_entities"][0]
    assert exclusion["kind"] == kind and exclusion["matched"] == f"{marker} {name}"
    assert {e.get("product_key") for e in parsed["entities"]} == {"group:neutral-0"}
    assert response["results"][0]["product_key"] == "group:neutral-0"
    assert {c["product_key"] for c in response["results"]} == {
        p.product_key for p in products
    } - removed


def test_a2_comma_delimited_positive_and_multiple_negatives_stay_separate(neutral):
    products, _ = neutral
    response = search("Quartz Editor, without Violet Editor, without Amber Archive", products)
    exclusions = response["understanding"]["constraints"]["excluded_entities"]
    assert {e["target"] for e in exclusions} == {"group:neutral-1", "group:neutral-2"}
    assert response["results"][0]["product_key"] == "group:neutral-0"
    assert not {"group:neutral-1", "group:neutral-2"}.intersection(
        c["product_key"] for c in response["results"])
