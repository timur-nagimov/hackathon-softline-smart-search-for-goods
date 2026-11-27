"""Long sourced names through the real parser, memory, fresh FTS and HTTP paths.

SCAD dictionaries are the unchanged T1209 witness. Kaspersky and qualifier guards
come from the genuine feed fixture. Invented catalogue populations are labelled.
"""

import hashlib
import json
import os
import sqlite3
from copy import deepcopy
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from search import project_path
from search.api import create_app
from search.feed import parse_feed
from search.models import Product
from search.rank import search
from search.understand import understand

SCAD_SHA = "eb141708edd8a0c694cb6c577ed4a9438102bfd6564eb9aefeddbcd1d80d935b"
SCAD_SOURCE = project_path("docs/audits/dev-quality-20261126/scad-source-products.json")


@pytest.fixture(scope="module")
def catalog():
    path = Path(os.environ.get("SEARCH_SCAD_WITNESS", SCAD_SOURCE))
    body = path.read_bytes()
    assert hashlib.sha256(body).hexdigest() == SCAD_SHA
    witness = json.loads(body)
    assert witness["source_products_sha256"] == (
        "f59dc02ce25f843b2b735a3ab2ff0526926881ad0d3c98549cce9da64d21f4ab"
    )
    scad = [Product.from_dict(row) for row in witness["products"]]
    assert {p.product_key: p.name for p in scad} == {
        "group:254115": "SCAD", "group:33800": "SCAD Кристалл",
        "group:33818": "SCAD Декор", "group:33803": "SCAD Арбат",
    }
    fixture = parse_feed(project_path("tests/fixtures/feed_sample.xml"))
    kaspersky = [p for p in fixture if p.product_key in {
        "group:3707", "group:378860", "group:3723", "group:3804",
    }]
    assert len(kaspersky) == 4
    return scad + kaspersky


@pytest.fixture(scope="module")
def index(catalog, tmp_path_factory):
    # A fresh real SQLite FTS table over the unchanged tiny source population.
    path = tmp_path_factory.mktemp("sourced-identity-fts")
    (path / "products.json").write_text(
        json.dumps([p.to_dict() for p in catalog], ensure_ascii=False), encoding="utf-8",
    )
    with sqlite3.connect(path / "search.sqlite3") as db:
        db.execute(
            "CREATE VIRTUAL TABLE products_fts USING fts5("
            "product_key UNINDEXED, name, vendor, aliases, category, description)"
        )
        db.executemany("INSERT INTO products_fts VALUES (?,?,?,?,?,?)", [
            (p.product_key, p.name, p.vendor, "", " ".join(p.category_path), p.description)
            for p in catalog
        ])
    return path


@pytest.fixture(params=["parser", "memory", "fts", "http", "disk-http"])
def entry(request, catalog, index, tmp_path):
    if request.param == "parser":
        yield lambda query: {"understanding": understand(query, catalog).to_dict()}
    elif request.param in {"memory", "fts"}:
        yield lambda query: search(
            query, catalog, index_dir=index if request.param == "fts" else None,
        )
    else:
        app = create_app(
            **({"index_dir": index} if request.param == "disk-http" else {"products": catalog}),
            baseline_dir=tmp_path,
        )
        with TestClient(app) as client:
            def get(query):
                response = client.get("/search", params={"q": query})
                assert response.status_code == 200
                return response.json()
            yield get


@pytest.mark.parametrize(("query", "key"), [
    ("scad kristall", "group:33800"),
    ("scad dekor", "group:33818"),
    ("SCAD Кристалл", "group:33800"),
    ("SCAD Декор", "group:33818"),
    ("SCAD", "group:254115"),
    ("Kaspersky Security для почтовых серверов po podpiske", "group:378860"),
    ("Kaspersky Security для почтовых серверов по подписке", "group:378860"),
    ("Kaspersky Security для почтовых серверов", "group:3707"),
])
def test_a1_longer_source_identity_and_exact_short(entry, catalog, query, key):
    before = deepcopy(catalog)
    result = entry(query)
    parsed = result["understanding"]
    assert parsed["intent"] == "product"
    assert {e.get("product_key") for e in parsed["entities"]} == {key}
    if "results" in result:
        card = result["results"][0]
        assert card["product_key"] == key and card["relevant"] is True
        assert len({c["product_key"] for c in result["results"]}) >= 4
        source = next(p for p in catalog if p.product_key == key)
        variant = next(v for v in source.variants if v.sku == card["selected_sku"])
        assert card["url"] == variant.url and card["price"] == variant.price
        assert {v["sku"]: v for v in card["variants"]} == {
            v.sku: v.to_dict() for v in source.variants
        }
    assert catalog == before


def test_a1_transliteration_mechanism_is_preserved(catalog):
    parsed = understand("scad kristall", catalog)
    assert parsed.entities[0]["mechanism"] == "translit"
    assert "translit" in parsed.mechanisms
    assert "typo" not in parsed.mechanisms


@pytest.mark.parametrize("query", [
    "scad kristall Special Edition", "scad dekor Unknown Edition",
])
def test_a2_longer_mention_does_not_satisfy_unknown_edition(entry, query):
    result = entry(query)
    assert result["understanding"]["entities"] == []
    assert result["understanding"]["constraints"]["edition"].endswith(" edition")
    if "results" in result:
        assert not any(card["relevant"] for card in result["results"])


def test_a2_purchase_year_version_are_not_removed_by_specificity(catalog):
    query = "scad kristall версия 5.0 2099 на 2 года для 7 пользователей продление"
    parsed = understand(query, catalog)
    assert parsed.entities[0]["product_key"] == "group:33800"
    assert parsed.constraints == {
        "version": "5.0", "year": 2099, "duration_months": 24,
        "users": 7, "license_type": "renewal",
    }


@pytest.mark.parametrize("query", [
    "scad kristall без SCAD Декор", "scad dekor без SCAD Кристалл",
])
def test_a2_exact_exclusions_survive_positive_transliteration(entry, query):
    result = entry(query)
    parsed = result["understanding"]
    positive, negative = (("group:33800", "group:33818") if "kristall" in query
                          else ("group:33818", "group:33800"))
    assert {e.get("product_key") for e in parsed["entities"]} == {positive}
    assert parsed["constraints"]["excluded_entities"][0]["target"] == negative
    if "results" in result:
        assert result["results"][0]["product_key"] == positive
        assert negative not in {c["product_key"] for c in result["results"]}


def test_a2_specificity_does_not_turn_brand_typos_into_long_exact_names(tmp_path):
    # Entirely synthetic names: a typo is weaker than a literal short identity.
    products = [Product("synthetic:short", "Neubla"),
                Product("synthetic:long", "Nebula Кристалл")]
    parsed = understand("Neubla kristall", products, knowledge_dir=tmp_path)
    assert parsed.entities[0]["product_key"] == "synthetic:short"
