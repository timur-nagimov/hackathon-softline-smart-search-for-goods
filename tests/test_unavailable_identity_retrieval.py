"""Unavailable identities through public memory/FTS retrieval; novel data is synthetic."""

import sqlite3
from pathlib import Path

import pytest

from search.build import build_index, load_products
from search.models import Product
from search.normalize import correct_layout, normalize
from search.rank import search
from search.suggest import suggest
from search.understand import understand


@pytest.fixture(scope="module")
def genuine(tmp_path_factory):
    index = tmp_path_factory.mktemp("unavailable-fixture")
    build_index(Path(__file__).parent / "fixtures/feed_sample.xml", index)
    return load_products(index), index


@pytest.fixture(params=[False, True], ids=["memory", "sqlite"])
def entry(request, genuine):
    products, index = genuine
    return products, index if request.param else None


def assert_unavailable(response, identity):
    constraints = response["understanding"]["constraints"]
    assert constraints["unavailable_identity"] == normalize(identity)
    assert response["understanding"]["entities"] == []
    assert response["relevant_count"] == 0
    assert len({card["product_key"] for card in response["results"]}) >= 4
    for card in response["results"]:
        assert not card["relevant"]
        assert card["section"] == "Популярное в категории"
        assert card["explanation"]
        assert "unavailable_identity" not in card["explanation"]
        assert "unavailable_identity" not in card["constraint_status"]
        assert card["score_components"]["identity"] == 0
        assert card["score_components"]["full_text"] == 0


@pytest.mark.parametrize("query", [
    "Microsoft 365 Business Premium",
    "Microsoft Office 2021 для дома и бизнеса",
    "microsfot 365 Business Premium",
    "microsoft office 2021 dlya doma i biznesa",
])
def test_a1_genuine_absent_identity_survives_retrieval(entry, query):
    products, index = entry
    response = search(query + " new license for 7 users on 2 years", products, index)
    assert_unavailable(response, query)
    assert response["understanding"]["constraints"].items() >= {
        "license_type": "new", "users": 7, "duration_months": 24,
    }.items()
    if "2021" in query:
        assert response["understanding"]["constraints"]["year"] == 2021
    assert suggest(query, products)["products"] == []


def test_a1_layout_keeps_corrected_unavailable_identity(entry):
    products, index = entry
    identity = "Microsoft 365 Business Premium"
    query = correct_layout(identity, "en_to_ru") + " на 7 пользователей"
    response = search(query, products, index)
    assert_unavailable(response, identity)
    assert response["understanding"]["constraints"]["users"] == 7
    assert "layout" in response["understanding"]["mechanisms"]


@pytest.mark.parametrize(("query", "expected"), [
    ("Microsoft 365 Business Standard", "group:169704"),
    ("Microsoft 365 Personal", "group:283494"),
    ("Microsoft Office 2024 для дома и бизнеса", "group:391338"),
    ("365", "group:165034"),
    ("astra linux special edtion", "group:121231"),
])
def test_a2_valid_controls(entry, query, expected):
    products, index = entry
    response = search(query, products, index)
    assert "unavailable_identity" not in response["understanding"]["constraints"]
    assert response["results"][0]["product_key"] == expected
    assert response["results"][0]["relevant"]


@pytest.mark.parametrize("query", ["рецепт торта", "nebulous edtion", "сервер", "антивирус"])
def test_a2_unknown_and_category_are_not_unavailable(genuine, query):
    products, _ = genuine
    assert "unavailable_identity" not in understand(query, products).constraints


@pytest.mark.parametrize("marker", ["edition", "edtion", "editoin", "editiom"])
def test_a3_genuine_missing_edition_marker(entry, marker):
    products, index = entry
    response = search(f"astra linux common {marker} на 5 устройств на 2 года", products, index)
    assert_unavailable(response, "astra linux common edition")
    assert response["understanding"]["constraints"].items() >= {
        "edition": "common edition", "devices": 5, "duration_months": 24, "os": ["Astra Linux"],
    }.items()
    assert suggest(f"astra linux common {marker}", products)["products"] == []


@pytest.fixture
def neutral(tmp_path):
    knowledge = tmp_path / "knowledge"
    knowledge.mkdir()
    (knowledge / "aliases.yaml").write_text(
        "schema_version: 1\nentries:\n  - id: synthetic-nebula\n    type: alias\n"
        "    source: Nebula Workshop\n    target: family:Nebula Workshop\n"
        "    direction: source_to_target\n    source_url: catalog\n"
        "    verified_on: '2026-11-26'\n    verified_by: synthetic-test\n"
        "    evidence_status: proposed\n    scope: Synthetic family only\n"
        "    note: Synthetic regression vocabulary\n"
    )
    products = [Product(f"synthetic:{i}", name) for i, name in enumerate([
        "Nebula Workshop Basic Edition", "Nebula Workshop 2024 Home",
        "Nebula Workshop Team", "Nebula Workshop Legacy 2019", "Unrelated Utility",
    ])]
    index = tmp_path / "index"
    index.mkdir()
    with sqlite3.connect(index / "search.sqlite3") as db:
        db.execute("CREATE VIRTUAL TABLE products_fts USING fts5("
                   "product_key UNINDEXED,name,vendor,aliases,category,description,"
                   "tokenize='unicode61')")
        for product in products:
            # Even a full FTS match in incidental description cannot prove identity.
            db.execute("INSERT INTO products_fts VALUES (?,?,?,?,?,?)", (
                product.product_key, product.name, "", "", "",
                "Nebula Workshop Pro Edition Nebula Workshop 2021 Home",
            ))
    return products, index, knowledge


@pytest.mark.parametrize("fts", [False, True], ids=["memory", "sqlite"])
@pytest.mark.parametrize("query", [
    "Nebula Workshop Pro Edition", "Nebula Workshop Pro Edtion",
    "Nebula Workshop 2021 Home", "Nbeula Workshop 2021 Home",
    "nebula workshop 2021 khome",
])
def test_a1_a3_novel_sourced_family(neutral, fts, query):
    products, index, knowledge = neutral
    response = search(query, products, index if fts else None, knowledge)
    assert_unavailable(response, query.replace("Edtion", "edition"))


@pytest.mark.parametrize("query", [
    "Nebula Workshop Basic Edition", "Nebula Workshop Legacy 2019", "Nebula Workshop",
])
def test_a2_neutral_available_historical_broad(neutral, query):
    products, index, knowledge = neutral
    result = search(query, products, index, knowledge)
    assert "unavailable_identity" not in result["understanding"]["constraints"]
    assert result["relevant_count"] > 0


@pytest.mark.parametrize("query", [
    "Nebula Workshop edit", "Nebula Workshop editor", "Nebula Workshop common editing",
    "unrelated common edtion", "common edtion", "edition",
])
def test_a3_unrelated_words_are_not_edition_markers(neutral, query):
    products, _, knowledge = neutral
    result = understand(query, products, knowledge)
    assert "edition" not in result.constraints
    assert result.normalized == normalize(query)
