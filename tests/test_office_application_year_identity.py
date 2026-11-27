"""Source-derived Office year regression; invented guard catalogues are labelled."""

import hashlib
import json
import sqlite3
from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

from search import project_path
from search.api import create_app
from search.feed import parse_feed
from search.models import Product, Variant
from search.rank import search
from search.understand import understand


@pytest.fixture(scope="module")
def catalog():
    body = project_path("data/eval/sku_constraints_manifest.json").read_bytes()
    assert hashlib.sha256(body).hexdigest() == (
        "d86e4d834aa737cd2f98cf4c7cb839b0a677728dcbb80f8d5851d6c9ae2fe0b6"
    )
    inspection = json.loads(body)["inspection"]
    products = parse_feed(project_path("tests/fixtures/feed_sample.xml"))
    products = [p for p in products if p.product_key in inspection]
    for product in products:
        # Exact original projection; prices/availability absent from this witness
        # remain unknown. Complete ordered names, URLs and parameters survive.
        product.variants = [
            Variant(**{k: row[k] for k in ("sku", "name", "url", "params")})
            for row in inspection[product.product_key]["variants"]
        ]
    return products


@pytest.fixture(scope="module")
def index(catalog, tmp_path_factory):
    path = tmp_path_factory.mktemp("office-year-fts")
    (path / "products.json").write_text(json.dumps([p.to_dict() for p in catalog]))
    with sqlite3.connect(path / "search.sqlite3") as db:
        db.execute("CREATE VIRTUAL TABLE products_fts USING fts5("
                   "product_key UNINDEXED,name,vendor,aliases,category,description)")
        db.executemany("INSERT INTO products_fts VALUES (?,?,?,?,?,?)", [
            (p.product_key, p.name, p.vendor, "", " ".join(p.category_path), p.description)
            for p in catalog
        ])
    return path


@pytest.fixture(params=["parser", "memory", "fts", "http", "disk-http"])
def entry(request, catalog, index, tmp_path):
    if request.param == "parser":
        yield lambda q: {"understanding": understand(q, catalog).to_dict()}
    elif request.param in {"memory", "fts"}:
        yield lambda q: search(q, catalog, index if request.param == "fts" else None)
    else:
        app = create_app(
            **({"index_dir": index} if request.param == "disk-http" else {"products": catalog}),
            baseline_dir=tmp_path,
        )
        with TestClient(app) as client:
            def get(q):
                response = client.get("/search", params={"q": q})
                assert response.status_code == 200
                return response.json()
            yield get


@pytest.mark.parametrize(("app", "key", "sku"), [
    ("Excel", "group:162090", "1550"),
    ("Word", "group:162037", "1520"),
    ("Outlook", "group:162110", "1580"),
])
@pytest.mark.parametrize("year", [2019, 2021])
def test_a1_source_year_identity(entry, catalog, app, key, sku, year):
    before = deepcopy(catalog)
    response = entry(f"Microsoft Office {app} {year}")
    parsed = response["understanding"]
    assert parsed["constraints"] == {"year": year}
    assert parsed["intent"] == "product"
    assert {e.get("product_key") for e in parsed["entities"]} == {key}
    if "results" in response:
        card = response["results"][0]
        assert card["product_key"] == key and card["relevant"]
        assert card["constraint_status"] == {"year": "match"}
        if year == 2019:
            assert card["selected_sku"] == sku
        source = next(p for p in catalog if p.product_key == key)
        selected = next(v for v in source.variants if v.sku == card["selected_sku"])
        assert card["url"] == selected.url
        assert {v["sku"]: v for v in card["variants"]} == {
            v.sku: v.to_dict() for v in source.variants
        }
        assert len({c["product_key"] for c in response["results"]}) >= 4
    assert catalog == before


@pytest.mark.parametrize("query", [
    "Microsoft Office Excel 2099", "Microsoft Office Word 2099",
    "Microsoft Office Outlook 2099", "Microsoft Office Excel Galactic Edition 2019",
    "Microsoft Office 2019", "Microsoft 365 Business Premium 2019",
])
def test_a2_unavailable_release_or_edition_is_not_an_application(entry, query):
    response = entry(query)
    assert response["understanding"]["constraints"]["unavailable_identity"]
    assert not response["understanding"]["entities"]
    if "results" in response:
        assert all(not c["relevant"] for c in response["results"])


@pytest.mark.parametrize("marker", ["кроме", "без"])
def test_a2_native_identity_purchase_and_exclusion(entry, marker):
    response = entry(f"Microsoft Office Word 2019 на 2 года {marker} Microsoft Office Excel 2021")
    parsed = response["understanding"]
    assert parsed["constraints"]["year"] == 2019
    assert parsed["constraints"]["duration_months"] == 24
    assert "unavailable_identity" not in parsed["constraints"]
    assert parsed["constraints"]["excluded_entities"]
    assert {e.get("product_key") for e in parsed["entities"]} == {"group:162037"}
    if "results" in response:
        card = response["results"][0]
        assert card["product_key"] == "group:162037"
        assert card["constraint_status"] == {"year": "match", "duration_months": "unknown"}
        assert all(c["product_key"] != "group:162090" for c in response["results"])


@pytest.mark.parametrize(("query", "key"), [
    ("Microsoft Excel 2019", "group:162090"),
    ("Microsoft Word 2019", "group:162037"),
    ("Microsoft Outlook 2019", "group:162110"),
])
def test_a2_native_source_application_names(entry, query, key):
    response = entry(query)
    parsed = response["understanding"]
    assert parsed["constraints"] == {"year": 2019}
    assert {e.get("product_key") for e in parsed["entities"]} == {key}
    if "results" in response:
        assert response["results"][0]["product_key"] == key
        assert response["results"][0]["constraint_status"]["year"] == "match"


def test_a2_synthetic_native_version_term_and_exact_identity_priority(tmp_path):
    products = [
        Product("synthetic:exact", "Neubla Ledger 2025", variants=[Variant(
            "historical", "Neubla Ledger 2017 версия 5.1 (лицензия)",
            "https://example.test/historical", params=[
                {"name": "Срок действия", "value": "24 месяца", "unit": None},
            ],
        )]),
        Product("synthetic:fuzzy", "Nebula Ledger 2017", variants=[Variant(
            "fuzzy", "Nebula Ledger 2017 версия 9.2", "https://example.test/fuzzy",
        )]),
    ]
    query = "Neubla Ledger 2017 версия 5.1 на 2 года"
    parsed = understand(query, products, tmp_path)
    assert parsed.constraints == {"year": 2017, "version": "5.1", "duration_months": 24}
    assert parsed.entities[0]["product_key"] == "synthetic:exact"
    card = search(query, products, knowledge_dir=tmp_path)["results"][0]
    assert card["product_key"] == "synthetic:exact"
    assert card["selected_sku"] == "historical"
    assert card["constraint_status"] == {
        "year": "match", "version": "match", "duration_months": "match",
    }


def test_a2_synthetic_neutral_complete_sku_identity_and_no_compatibility_leak(tmp_path):
    # No Office names, known IDs, aliases or frozen queries in this population.
    products = [Product("synthetic:ledger", "Nebula Ledger 2025", variants=[
        Variant("legacy", "Nebula Ledger 2017 (лицензия)", "https://example.test/legacy"),
        Variant("current", "Nebula Ledger 2025 (лицензия)", "https://example.test/current"),
        Variant("support", "Support for Nebula Ledger 2018", "https://example.test/support"),
        Variant("mixed", "Nebula Ledger 2016-2017", "https://example.test/mixed"),
    ])]
    parsed = understand("Nebula Ledger 2017 на 2 года", products, tmp_path)
    assert parsed.intent == "product"
    assert parsed.constraints == {"year": 2017, "duration_months": 24}
    response = search("Nebula Ledger 2017 на 2 года", products, knowledge_dir=tmp_path)
    card = response["results"][0]
    assert card["selected_sku"] == "legacy"
    assert card["constraint_status"] == {"year": "match", "duration_months": "unknown"}
    for query in ("Nebula Ledger 2018", "Nebula Ledger 2016", "Nebula Ledger Galactic 2017"):
        assert not understand(query, products, tmp_path).entities


def test_a2_frozen_source_bytes_are_unchanged():
    manifest = json.loads(project_path("data/eval/sku_constraints_manifest.json").read_text())
    for name, expected in manifest["frozen_product_corpora"].items():
        assert hashlib.sha256(project_path(name).read_bytes()).hexdigest() == expected
