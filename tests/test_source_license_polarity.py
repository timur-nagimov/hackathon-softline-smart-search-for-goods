"""Synthetic source evidence controls, separate from compound request controls."""

import copy
import json
import sqlite3

import pytest
from fastapi.testclient import TestClient

from search.api import create_app
from search.context import apply_context
from search.models import Product, Variant
from search.rank import search

# Independent expected (new, renewal) verdicts for raw selected-SKU assertions.
SOURCE_CASES = [
    (["Новая лицензия, не продление"], "Prism Journal", "match", "conflict"),
    (["Продление, не новая лицензия"], "Prism Journal", "conflict", "match"),
    (["New licence; not a renewal"], "Prism Journal", "match", "conflict"),
    (["Renewal; not a new licence"], "Prism Journal", "conflict", "match"),
    (["не продление; новая лицензия"], "Prism Journal", "match", "conflict"),
    (["not a new licence; renewal"], "Prism Journal", "conflict", "match"),
    (["Без продления"], "Prism Journal", "unknown", "conflict"),
    (["Not a new licence"], "Prism Journal", "conflict", "unknown"),
    (["Полная", "Продление"], "Prism Journal", "unknown", "unknown"),
    (["Продление", "Полная"], "Prism Journal", "unknown", "unknown"),
    (["new", "renewal"], "Prism Journal", "unknown", "unknown"),
    (["renewal", "new"], "Prism Journal", "unknown", "unknown"),
    (["Полная"], "Prism Journal renewal", "unknown", "unknown"),
    (["Продление"], "Prism Journal new licence", "unknown", "unknown"),
    ([], "Prism Journal new licence, not renewal", "match", "conflict"),
    ([], "Prism Journal renewal without new licences", "conflict", "match"),
    (["not stated"], "Prism Journal new licence", "match", "conflict"),
    (["Полная"], "Prism Journal", "match", "conflict"),
    (["Новая"], "Prism Journal", "match", "conflict"),
    (["Первичная"], "Prism Journal", "match", "conflict"),
    (["full"], "Prism Journal", "match", "conflict"),
    (["new"], "Prism Journal", "match", "conflict"),
    (["Продлённая лицензия"], "Prism Journal", "conflict", "match"),
    (["renewal"], "Prism Journal", "conflict", "match"),
    (["Новая лицензия с поддержкой"], "Prism Journal", "match", "conflict"),
    (["Продление с поддержкой"], "Prism Journal", "conflict", "match"),
    (["new licence with support"], "Prism Journal", "match", "conflict"),
    (["renewal with support"], "Prism Journal", "conflict", "match"),
    (["new or renewal licence"], "Prism Journal", "unknown", "unknown"),
    (["new licence; not new licence"], "Prism Journal", "conflict", "unknown"),
    (["new licence", "not new licence"], "Prism Journal", "conflict", "unknown"),
    (["not new licence", "new licence"], "Prism Journal", "conflict", "unknown"),
    (["Без продления", "Новая лицензия"], "Prism Journal", "match", "conflict"),
    (["Новая лицензия", "Без продления"], "Prism Journal", "match", "conflict"),
    (["renewal history"], "Prism Journal", "unknown", "unknown"),
    (["not stated"], "Prism Journal", "unknown", "unknown"),
    ([], "Prism Journal", "unknown", "unknown"),
    (["Миграция"], "Prism Journal", "conflict", "conflict"),
]


def synthetic_catalog(variants):
    return [Product(
        product_key=f"synthetic:{i}", name=name, vendor="Synthetic vendor",
        category_path=["Synthetic journals"], available=True,
        raw_fields={"synthetic": True},
        variants=variants if i == 0 else [Variant(
            sku=f"filler-{i}", name=name, url=f"https://example.test/filler-{i}",
            price=90 + i, available=True,
        )],
    ) for i, name in enumerate(["Prism Journal", "Quartz Editor", "Opal Viewer", "Amber Archive"])]


def source_variant(sku, values, title="Prism Journal", price=11):
    return Variant(
        sku=sku, name=title, url=f"https://example.test/{sku}", price=price,
        available=True,
        params=[{"name": "Тип лицензии", "value": value, "unit": None} for value in values]
        + [{"name": "К-во пользователей до", "value": "7", "unit": None}],
    )


def fresh_index(directory, products):
    index = directory / "index"
    index.mkdir()
    (index / "products.json").write_text(
        json.dumps([p.to_dict() for p in products], ensure_ascii=False), encoding="utf-8",
    )
    with sqlite3.connect(index / "search.sqlite3") as db:
        db.execute("CREATE VIRTUAL TABLE products_fts USING fts5("
                   "product_key UNINDEXED,name,vendor,aliases,category,description)")
        db.executemany("INSERT INTO products_fts VALUES (?,?,?,?,?,?)", [
            (p.product_key, p.name, p.vendor, "", " ".join(p.category_path), "") for p in products
        ])
    return index


def source_card(body):
    return next(c for c in body["results"] if c["product_key"] == "synthetic:0")


def observe(products, query, directory):
    """Real entry points, fresh persisted FTS, direct then cached explicit selection."""
    original = copy.deepcopy([p.to_dict() for p in products])
    memory = search(query, products, knowledge_dir=directory)
    index = fresh_index(directory, products)
    indexed = search(query, products, index_dir=index, knowledge_dir=directory)
    with TestClient(create_app(index_dir=index, knowledge_dir=directory,
                               baseline_dir=directory)) as client:
        selections = {v.sku: {
            "product_key": "synthetic:0", "sku": v.sku, "q": query,
        } for v in products[0].variants}
        direct = {sku: client.get("/variant-badges", params=params)
                  for sku, params in selections.items()}
        reply = client.get("/search", params={"q": query})
        assert reply.status_code == 200
        cached = {sku: client.get("/variant-badges", params=params)
                  for sku, params in selections.items()}
    for sku in selections:
        assert direct[sku].status_code == cached[sku].status_code == 200
        assert direct[sku].json() == cached[sku].json()
        assert direct[sku].json()["sku"] == sku
    bodies = [memory, indexed, reply.json()]
    assert all(body["understanding"] == memory["understanding"] for body in bodies)
    assert [p.to_dict() for p in products] == original
    assert json.loads((index / "products.json").read_text()) == original
    for body in bodies:
        assert len({c["product_key"] for c in body["results"]}) == 4
        card = source_card(body)
        selected = next(v for v in products[0].variants if v.sku == card["selected_sku"])
        assert (card["price"], card["url"]) == (selected.price, selected.url)
        assert card["variants"][0]["params"] == selected.params
        assert card["constraint_status"] == direct[selected.sku].json()["constraint_status"]
    return bodies, {sku: response.json() for sku, response in direct.items()}


@pytest.mark.parametrize("case", SOURCE_CASES)
@pytest.mark.parametrize("requested", ["new", "renewal"])
def test_plain_positive_request_uses_raw_selected_source(case, requested, tmp_path):
    values, title, new, renewal = case
    selected = source_variant("source", values, title)
    products = synthetic_catalog([selected])
    # Group and description text must never certify missing selected-SKU entitlement.
    products[0].description = "New licence and renewal"
    selected.description = "Purchase a new licence or renewal"
    query = "Prism Journal " + ("new licence" if requested == "new" else "renewal")
    bodies, selections = observe(products, query, tmp_path)
    expected = new if requested == "new" else renewal
    assert selections["source"]["constraint_status"] == {"license_type": expected}
    for body in bodies:
        card = source_card(body)
        assert card["constraint_status"] == {"license_type": expected}
        assert card["relevant"] is (expected == "match")
        contextual = apply_context(body, products, {
            "schema_version": 1, "id": "synthetic-source", "label": "Synthetic source",
            "synthetic": True, "users": 7,
        })
        contextual_card = source_card(contextual)
        assert contextual_card["constraint_status"] == card["constraint_status"]
        assert contextual_card["context_status"] == {"users": "match"}
        assert contextual_card["context_evidence"]["params"] == selected.params


# Compound request assertions have their own oracle, independent of SOURCE_CASES.
@pytest.mark.parametrize(("phrase", "selected_sku", "expected", "eligible"), [
    ("новая лицензия без продления", "new", {"license_type": "match",
                                          "excluded_license_types": "match"}, True),
    ("не продление; новая лицензия", "new", {"license_type": "match",
                                          "excluded_license_types": "match"}, True),
    ("new licence, not renewal", "new", {"license_type": "match",
                                       "excluded_license_types": "match"}, True),
    ("renewal without new licences", "renewal", {"license_type": "match",
                                                "excluded_license_types": "match"}, True),
    ("без новой лицензии; продление", "renewal", {"license_type": "match",
                                                "excluded_license_types": "match"}, True),
    ("without renewal", "new", {"excluded_license_types": "match"}, True),
    ("без новой лицензии", "renewal", {"excluded_license_types": "match"}, True),
    ("new or renewal licence", None, {"license_type_ambiguous": "unknown"}, False),
    ("новая лицензия и продление", None, {"license_type_ambiguous": "unknown"}, False),
    ("renewal; without renewal", "new", {"excluded_license_types": "match",
                                        "license_type_ambiguous": "unknown"}, False),
    ("new licence; not new licence", "renewal", {"excluded_license_types": "match",
                                               "license_type_ambiguous": "unknown"}, False),
    ("without new licences and any renewals", None, None, False),
])
def test_compound_requests_select_explicit_allowed_source(tmp_path, phrase, selected_sku,
                                                        expected, eligible):
    products = synthetic_catalog([
        source_variant("new", ["Новая лицензия, не продление"], price=31),
        source_variant("renewal", ["Renewal; not a new licence"], price=17),
        source_variant("unknown", [], price=9),
    ])
    bodies, selections = observe(products, "Prism Journal " + phrase, tmp_path)
    for body in bodies:
        card = source_card(body)
        assert card["relevant"] is eligible
        if selected_sku:
            assert card["selected_sku"] == selected_sku
        if expected:
            assert card["constraint_status"] == expected
        else:
            assert card["constraint_status"]["license_type_ambiguous"] == "unknown"
            assert card["constraint_status"]["excluded_license_types"] != "match"
    unknown = selections["unknown"]["constraint_status"]
    assert set(unknown.values()) == {"unknown"}


@pytest.mark.parametrize("source", [[], ["not renewal"], ["new or renewal licence"]])
def test_exclusion_does_not_invent_source_entitlement(tmp_path, source):
    bodies, selections = observe(synthetic_catalog([source_variant("source", source)]),
                                 "Prism Journal without renewal", tmp_path)
    assert selections["source"]["constraint_status"] == {"excluded_license_types": "unknown"}
    assert all(source_card(body)["relevant"] is False for body in bodies)


def test_licence_status_preserves_independent_selected_constraints(tmp_path):
    selected = source_variant("source", ["Новая лицензия, не продление"])
    selected.params.extend([
        {"name": "Срок действия", "value": "12 месяцев", "unit": None},
        {"name": "Операционная система", "value": "Linux", "unit": None},
    ])
    query = "Prism Journal new licence without renewal for 7 users на 12 месяцев для Linux"
    bodies, selections = observe(synthetic_catalog([selected]), query, tmp_path)
    expected = {key: "match" for key in (
        "license_type", "excluded_license_types", "users", "duration_months", "os",
    )}
    assert selections["source"]["constraint_status"] == expected
    assert all(source_card(body)["constraint_status"] == expected for body in bodies)
