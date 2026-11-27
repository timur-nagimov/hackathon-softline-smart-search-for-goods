"""T-1236 integration: source-derived wrappers and explicitly synthetic boundaries.

The XML witness is immutable source evidence, not a complete router inventory or
full parser output. No test reads the full feed or frozen evaluation queries.
"""

import hashlib
import json
import os
import sqlite3
from copy import deepcopy
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from search.api import create_app
from search.feed import parse_feed
from search.models import Product, Variant
from search.rank import search
from search.suggest import suggest
from search.understand import understand

ROOT = Path(__file__).resolve().parents[1]
WITNESS_SHA = "9cde5d0a13a7df84533724c5c130d1ced05bcd83db8407ee3412ce34dffe0f7c"
AVAILABLE_LTE = {
    "84937", "371481", "372541", "424281", "462209", "490422", "535738", "535739", "535745",
}
OTHER_ROUTERS = {"85096", "233387", "129185", "540594"}
MODULES = {"473262", "473263"}
SOFTWARE = {"58811", "463791"}


def scope_keys(result):
    return {key for entity in result.entities if entity.get("semantic_category") == "routers"
            for key in entity["product_keys"]}


def from_source(row):
    """Wrap only recorded fields; vendor, prices and parameter units are unknown."""
    kinds = [p["value"] for p in row["params"] if p["name"] == "Тип продукта"]
    return Product(
        product_key="url:" + row["url"], name=row["name"],
        product_type=kinds[0] if kinds else "",
        category_ids=[row["category_id"]], category_path=list(row["category_path"]),
        available=row["available"] == "true",
        variants=[Variant(
            sku=row["sku"], name=row["name"], url=row["url"],
            available=row["available"] == "true",
            params=[{**p, "unit": None} for p in row["params"]],
        )],
    )


@pytest.fixture(scope="module")
def source_products():
    witness = Path(os.environ.get("SEARCH_ROUTER_WITNESS", ROOT / "docs/router-scope-source.json"))
    raw = witness.read_bytes()
    assert len(raw) == 283063
    assert hashlib.sha256(raw).hexdigest() == WITNESS_SHA
    document = json.loads(raw)
    assert document["method"] == "direct source XML inventory; no rank/understand inference"
    assert document["feed_sha256"] == (
        "27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148"
    )
    wanted = AVAILABLE_LTE | OTHER_ROUTERS | MODULES | SOFTWARE
    rows = [r for r in document["matching_title_rows"] if r["sku"] in wanted]
    assert {r["sku"] for r in rows} == wanted
    return [from_source(row) for row in rows]


def expected_router_keys(products):
    # Independent source SKU oracle, never a helper-derived expected scope.
    return {p.product_key for p in products
            if p.variants[0].sku in AVAILABLE_LTE | OTHER_ROUTERS}


def write_index(path, products):
    """Fresh tiny FTS with deliberately tempting aliases on every negative too."""
    (path / "products.json").write_text(
        json.dumps([p.to_dict() for p in products], ensure_ascii=False), encoding="utf-8",
    )
    with sqlite3.connect(path / "search.sqlite3") as db:
        db.execute("CREATE VIRTUAL TABLE products_fts USING fts5("
                   "product_key UNINDEXED,name,vendor,aliases,category,description,"
                   "tokenize='unicode61')")
        db.executemany("INSERT INTO products_fts VALUES (?,?,?,?,?,?)", [
            (p.product_key, p.name, p.vendor, "маршрутизатор router routers",
             " ".join(p.category_path), p.description) for p in products
        ])


@pytest.mark.parametrize("query", [
    "маршрутизатор", "маршрутизаторы", "купить маршрутизатор",
    "для покупки маршрутизаторов", "роутер", "роутеры", "router", "routers",
])
def test_a1_source_semantic_scope_and_morphology(source_products, query):
    before = deepcopy(source_products)
    result = understand(query, source_products)
    assert result.intent == "hardware_category"
    assert result.entities[0]["semantic_category"] == "routers"
    assert scope_keys(result) == expected_router_keys(source_products)
    assert all(p.available for p in source_products if p.variants[0].sku in AVAILABLE_LTE)
    assert result.sources
    assert all(s["relation"] == "alias" for s in result.sources)
    assert source_products == before


@pytest.mark.parametrize("indexed", [False, True])
def test_a1_source_top_four_and_modules_memory_fts_api(source_products, tmp_path, indexed):
    before = deepcopy(source_products)
    write_index(tmp_path, source_products)
    expected = expected_router_keys(source_products)
    kwargs = {"index_dir": tmp_path} if indexed else {"products": source_products}
    with TestClient(create_app(**kwargs)) as client:
        assert (client.app.state.index is not None) is indexed
        for query in ("маршрутизатор", "router"):
            memory = search(query, source_products, index_dir=tmp_path if indexed else None,
                            limit=len(source_products))
            response = client.get("/search", params={"q": query})
            assert response.status_code == 200
            for result in (memory, response.json()):
                cards = result["results"]
                assert result["understanding"]["intent"] == "hardware_category"
                assert {key for e in result["understanding"]["entities"]
                        if e.get("semantic_category") == "routers"
                        for key in e["product_keys"]} == expected
                assert result["relevant_count"] == len(expected)
                assert len(cards) >= 4
                assert len(cards) == len({c["product_key"] for c in cards})
                assert {c["product_key"] for c in cards[:4]} <= expected
                assert all(c["relevant"] for c in cards[:4])
                # API's public default result limit may omit some later witnesses.
                assert {c["product_key"] for c in cards if c["relevant"]} <= expected
                if result is memory:
                    assert {c["product_key"] for c in cards if c["relevant"]} == expected
                    assert result["relevant_count"] == len(expected)
                by_key = {p.product_key: p for p in source_products}
                for card in cards:
                    original = by_key[card["product_key"]]
                    variant = original.variants[0]
                    assert card["selected_sku"] == variant.sku
                    assert card["url"] == variant.url
                    assert card["price"] is None
                    assert card["category_ids"] == original.category_ids
                    assert card["explanation"] and card["section"]
                    if variant.sku in MODULES | SOFTWARE:
                        assert card["relevant"] is False
                        assert card["section"] == "Популярное в категории"
                if indexed:
                    assert cards[0]["score_components"]["full_text"] > 0
        for product in source_products:
            if product.variants[0].sku not in MODULES:
                continue
            # These are genuine full original module names, without invented codes.
            for result in (search(product.name, source_products,
                                  index_dir=tmp_path if indexed else None),
                           client.get("/search", params={"q": product.name}).json()):
                card = result["results"][0]
                assert result["understanding"]["intent"] == "product"
                assert card["product_key"] == product.product_key
                assert card["selected_sku"] == product.variants[0].sku
                assert card["relevant"] is True
                assert card["name"] == product.name
                assert card["url"] == product.variants[0].url
    assert source_products == before


def synthetic(name, *, leaf="Маршрутизаторы", kind="электроника"):
    """Invented neutral vendor and equipment, never source catalogue rows."""
    key = "synthetic:" + hashlib.sha256(name.encode()).hexdigest()[:16]
    return Product(
        product_key=key, name=name, vendor="Cedar Networks", product_type=kind,
        category_ids=["synthetic-router-leaf"], category_path=["Сетевое оборудование", leaf],
        variants=[Variant(sku=key, name=name, url="https://example.invalid/" + key,
                          available=True, price=179.0)], available=True,
    )


NEGATIVE_NAMES = [
    pattern.format(term=term)
    for term in ("Expansion module", "Chassis", "Support", "Software license",
                 "Power supply", "Mounting kit", "Модуль расширения", "Поддержка")
    for pattern in ("Cedar Networks {term} R720 Router", "Cedar Networks R720 Router {term}")
] + [
    "Cedar Networks device for Router R720",
    "Cedar Networks R720 Router-compatible access point",
    "Cedar Networks R720 совместимый с маршрутизатором",
    "Cedar Networks R720 Router Switch",
    "Cedar Networks R720 RouterOS",
]


@pytest.mark.parametrize("name", NEGATIVE_NAMES)
def test_a2_novel_prefix_suffix_negatives_and_exact_identity(name, tmp_path):
    positive = synthetic("Cedar Networks R720 Router")
    negative = synthetic(name)
    products = [negative, positive,
                synthetic("Cedar Networks R721 маршрутизатор"),
                synthetic("Cedar Networks R722 роутер")]
    before = deepcopy(products)
    assert scope_keys(understand("маршрутизатор", products)) == {
        p.product_key for p in products if p != negative
    }
    write_index(tmp_path, products)
    with TestClient(create_app(index_dir=tmp_path)) as client:
        for result in (search("router", products), search("router", products, index_dir=tmp_path),
                       client.get("/search", params={"q": "router"}).json()):
            assert len(result["results"]) == 4
            card = next(c for c in result["results"] if c["product_key"] == negative.product_key)
            assert card["relevant"] is False
            assert card["section"] == "Популярное в категории"
            assert result["results"][0]["relevant"] is True
        for result in (search(name, products), search(name, products, index_dir=tmp_path),
                       client.get("/search", params={"q": name}).json()):
            card = result["results"][0]
            assert result["understanding"]["intent"] == "product"
            assert card["product_key"] == negative.product_key
            assert card["relevant"] is True
            assert card["selected_sku"] == negative.variants[0].sku
            assert card["url"] == negative.variants[0].url
            assert card["price"] == 179.0
    assert products == before


@pytest.mark.parametrize("case", ["software", "service", "leaf", "description", "source_title"])
def test_a2_empty_scope_never_reopens_lexical_or_fts_relevance(case, tmp_path):
    product = synthetic("Cedar Networks R730 Router")
    if case in {"software", "service"}:
        product.product_type = "софт" if case == "software" else "услуга"
    elif case == "leaf":
        product.category_path = ["Маршрутизаторы", "Сетевые карты"]
    elif case == "description":
        product.name = product.variants[0].name = "Cedar Networks R730"
        product.description = "Router маршрутизатор"
    else:
        product.variants[0].raw_fields = {"fields": {"name": [product.name + " module"]}}
    assert scope_keys(understand("маршрутизатор", [product])) == set()
    write_index(tmp_path, [product])
    with TestClient(create_app(index_dir=tmp_path)) as client:
        for result in (search("router", [product]), search("router", [product], index_dir=tmp_path),
                       client.get("/search", params={"q": "router"}).json()):
            assert result["understanding"]["intent"] == "hardware_category"
            assert all(not c["relevant"] for c in result["results"])


def test_a1_genuine_fixture_router_and_a2_semantic_negation():
    products = parse_feed(ROOT / "tests/fixtures/feed_sample.xml")
    before = deepcopy(products)
    result = understand("маршрутизатор", products)
    assert {v.sku for p in products if p.product_key in scope_keys(result)
            for v in p.variants} == {"84937"}
    module = synthetic("Cedar Networks R740 Router module")
    complete = synthetic("Cedar Networks R740 Router")
    result = search("Cedar Networks без маршрутизаторов", [complete, module])
    assert result["results"]
    assert {c["product_key"] for c in result["results"]} == {module.product_key}
    assert products == before


def test_a2_existing_fixture_and_synthetic_switch_scopes_stay_separate():
    products = parse_feed(ROOT / "tests/fixtures/feed_sample.xml")
    # The genuine fixture has no switch offers. Supply an explicitly synthetic
    # complete switch while keeping the nonempty-scope oracle for every category.
    products.append(synthetic("Cedar Networks R750 Switch", leaf="Коммутаторы"))
    before = deepcopy(products)
    for query, intent, semantic in (
        ("сервер", "hardware_category", "servers"),
        ("коммутатор", "hardware_category", "network-switches"),
        ("ноутбук", "hardware_category", "notebooks"),
        ("windows server", "software_category", "server-software"),
        ("антивирус", "software_category", "antivirus"),
    ):
        result = understand(query, products)
        assert result.intent == intent
        assert result.entities[0]["semantic_category"] == semantic
        assert result.entities[0]["product_keys"]
        assert scope_keys(result) == set()
    assert products == before


@pytest.fixture(scope="module")
def suggestion_catalogue():
    return parse_feed(ROOT / "tests/fixtures/feed_sample.xml")


@pytest.fixture(scope="module")
def suggestion_client(suggestion_catalogue):
    with TestClient(create_app(products=suggestion_catalogue)) as client:
        yield client


@pytest.mark.parametrize("query", ["Бэк", "Бэкэ"])
@pytest.mark.parametrize("http", [False, True])
def test_layout_prefix_with_one_remaining_letter_does_not_narrow_to_routers(
    query, http, suggestion_catalogue, suggestion_client,
):
    # Independent pre-router main oracle, checked with its original knowledge.
    # These preserve the prior groups; they do not claim backup relevance.
    if http:
        response = suggestion_client.get("/suggest", params={"q": query})
        assert response.status_code == 200
        result = response.json()
    else:
        result = suggest(query, suggestion_catalogue)
    assert [entry["query"] for entry in result["queries"]] == [
        "RuDesktop", "Retrospect for Windows", "RMS Удаленный доступ 7.1",
        "Red Hat High Availability", "Rack-сервер DEPO Storm 3470E2A",
        "Rack-сервер DEPO Storm 3470G2A", "Rack-сервер DEPO Storm 3470S2A",
        "Rack-сервер DEPO Storm 3470U1A",
    ]
    assert [entry["product_key"] for entry in result["products"]] == [
        "group:360667", "group:158326", "group:33846", "group:5201",
        "url:https://store.softline.ru/depo/3470e2a-6-467607/",
        "url:https://store.softline.ru/depo/3470e2a-7-467608/",
        "url:https://store.softline.ru/depo/3470e2a-8-467609/",
        "url:https://store.softline.ru/depo/depo-storm-3470g2a-528224/",
    ]
    assert all(entry["mechanism"] == "layout" for entry in result["queries"])


@pytest.mark.parametrize("query", ["router", "routers", "маршрутизатор", "роутер", "hjenth"])
@pytest.mark.parametrize("http", [False, True])
def test_complete_router_suggestions_keep_russian_english_and_layout_scope(
    query, http, suggestion_catalogue, suggestion_client,
):
    products = suggestion_catalogue
    expected = {p.product_key for p in products if any(v.sku == "84937" for v in p.variants)}
    assert len(expected) == 1
    if http:
        response = suggestion_client.get("/suggest", params={"q": query})
        assert response.status_code == 200
        result = response.json()
    else:
        result = suggest(query, products)
    assert result["queries"]
    assert {entry["product_key"] for entry in result["products"]} == expected
    assert all(entry["mechanism"] == ("layout" if query == "hjenth" else "alias")
               for entry in result["queries"])
