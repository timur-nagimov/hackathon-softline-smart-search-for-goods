"""Shared order sizes through a fixture-built FTS index and public HTTP routes."""

import hashlib
import importlib
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from search.api import create_app
from search.build import build_index, load_products
from search.eval import corpus
from search.metrics import evaluate

ROOT = Path(__file__).resolve().parents[1]
OFFICE_FAMILIES = ({"group:344604", "group:414853"}, {"group:222227", "group:222293"})


@pytest.fixture(scope="module")
def catalogue(tmp_path_factory):
    index = tmp_path_factory.mktemp("shared-count-index")
    build_index(ROOT / "tests/fixtures/feed_sample.xml", index)
    return load_products(index), index


@pytest.fixture(scope="module")
def client(catalogue, tmp_path_factory):
    _, index = catalogue
    app = create_app(index_dir=index, baseline_dir=tmp_path_factory.mktemp("shared-count-cache"))
    with TestClient(app) as client:
        # Supplying products= would bypass FTS in the real application lifespan.
        assert app.state.index == (index / "products.json").resolve().parent
        assert (app.state.index / "search.sqlite3").is_file()
        yield client


def lookup(client, query):
    response = client.get("/search", params={"q": query})
    assert response.status_code == 200
    return response.json()


def identities(response):
    return {entity["product_key"] for entity in response["understanding"]["entities"]
            if entity["kind"] == "product"}


@pytest.mark.parametrize("query,count", [
    ("МойОфис или Р7-Офис для 10 пользователей", 10),
    ("На 10 пользователей нужны МойОфис или Р7-Офис", 10),
    ("На 8 сотрудников МойОфис or Р7-Офис", 8),
    ("МойОфис / Р7-Офис на 7 человек", 7),
])
def test_a1_office_families_share_order_size_and_keep_source_uncertainty(client, query, count):
    result = lookup(client, query)
    uncounted = lookup(client, "МойОфис или Р7-Офис")
    assert identities(result) == identities(uncounted)
    assert result["understanding"]["constraints"] == {"users": count}
    assert {source["to"] for source in result["understanding"]["sources"]} >= {
        "family:МойОфис", "family:Р7-Офис",
    }
    relevant = [card for card in result["results"][:4] if card["relevant"]]
    for family in OFFICE_FAMILIES:
        assert any(card["product_key"] in family for card in relevant)
    for card in relevant:
        # These fixture licences contain no user capacity evidence. A device
        # licence in the title cannot establish a user count.
        assert card["constraint_status"] == {"users": "unknown"}
        selected = next(v for v in card["variants"] if v["sku"] == card["selected_sku"])
        assert not any("пользоват" in p["name"].casefold() and p["value"].isdigit()
                       for p in selected["params"])
        evidence = client.get("/variant-badges", params={
            "q": query, "product_key": card["product_key"], "sku": card["selected_sku"],
        })
        assert evidence.status_code == 200
        assert evidence.json()["constraint_status"] == card["constraint_status"]


def test_a2_vendor_choices_preserve_users_and_report_real_capacity_conflicts(client, catalogue):
    result = lookup(client, "Kaspersky или Dr.Web для 50 пользователей")
    assert identities(result) == identities(lookup(client, "Kaspersky или Dr.Web"))
    assert result["understanding"]["constraints"] == {"users": 50}
    relevant = [card for card in result["results"][:4] if card["relevant"]]
    assert any(card["name"].startswith("Kaspersky") for card in relevant)
    assert any(card["name"].startswith("Dr.Web") for card in relevant)
    by_key = {p.product_key: p for p in catalogue[0]}
    for card in relevant:
        selected = next(v for v in by_key[card["product_key"]].variants
                        if v.sku == card["selected_sku"])
        if card["name"].startswith("Dr.Web"):
            assert card["constraint_status"] == {"users": "conflict"}
            # Source params explicitly bound these fixture SKUs below 50.
            assert any("пользовател" in p["name"].casefold() and int(p["value"]) < 50
                       for p in selected.params if p["value"].isdigit())
        else:
            assert card["constraint_status"] == {"users": "unknown"}


@pytest.mark.parametrize("query,expected", [
    ("Для 12 устройств нужны AnyDesk или TeamViewer", {"devices": 12}),
    ("AnyDesk / TeamViewer на 6 компьютеров", {"devices": 6}),
    ("For 9 devices AnyDesk or TeamViewer", {"devices": 9}),
    ("Для １２ устройств нужны AnyDesk или TeamViewer", {"devices": 12}),
    ("AnyDesk or TeamViewer для １２ пользователей", {"users": 12}),
    ("AnyDesk or TeamViewer for 2024 users", {"users": 2024}),
    ("На 8 пользователей AnyDesk или TeamViewer для 12 устройств",
     {"users": 8, "devices": 12}),
])
def test_a2_novel_shared_devices_are_independent_of_users(client, query, expected):
    result = lookup(client, query)
    assert identities(result) == identities(lookup(client, "AnyDesk или TeamViewer"))
    assert identities(result) == {"group:306539", "group:61968"}
    assert result["understanding"]["constraints"] == expected
    for card in result["results"][:2]:
        assert card["relevant"]
        assert card["constraint_status"] == dict.fromkeys(expected, "unknown")


@pytest.mark.parametrize("query", [
    "AnyDesk на 2 года или TeamViewer",
    "AnyDesk для 5 пользователей или TeamViewer",
    "AnyDesk для 5 пользователей или TeamViewer для 12 пользователей",
    "AnyDesk на 1 год или TeamViewer на 2 года",
    "AnyDesk на 2 года или TeamViewer для 12 устройств",
    "TP-LINK 3G/LTE для 6 устройств",
    "LENOVO Thinkbook 16/512",
    "AnyDesk на 1/2 года",
    "AnyDesk / 2 года",
])
def test_a3_local_conditions_literal_slashes_and_fractions_keep_baseline(
    client, monkeypatch, query,
):
    actual = lookup(client, query)
    module = importlib.import_module("search.understand")
    monkeypatch.setattr(module, "_disjunction", lambda *args: None)
    assert actual == lookup(client, query)


def test_a3_explicit_exclusion_survives_shared_count(client):
    result = lookup(client, "AnyDesk / TeamViewer на 6 компьютеров без AnyDesk")
    assert result["understanding"]["constraints"]["devices"] == 6
    assert result["understanding"]["constraints"]["excluded_entities"]
    relevant = [card for card in result["results"] if card["relevant"]]
    assert [card["product_key"] for card in relevant] == ["group:61968"]


@pytest.mark.parametrize("number", [
    "1.5", "1,5", "1. 5", "10–20", "10 – 20", "10-20", "10—20", "10‑20",
    "1/2", "1⁄2", "1 ⁄ 2", "1.5–2.5",
    "1．5", "1，5", "１．５", "1／2", "10－20", "1﹒5", "10﹣20", "⑫．5",
])
@pytest.mark.parametrize("unit", ["пользователей", "устройств"])
@pytest.mark.parametrize("prefix", [False, True])
def test_a3_embedded_numeric_suffixes_keep_whole_query_baseline(
    client, monkeypatch, number, unit, prefix,
):
    query = (f"Для {number} {unit} нужны AnyDesk или TeamViewer" if prefix
             else f"AnyDesk или TeamViewer для {number} {unit}")
    actual = lookup(client, query)
    module = importlib.import_module("search.understand")
    monkeypatch.setattr(module, "_disjunction", lambda *args: None)
    baseline = lookup(client, query)
    assert actual == baseline
    if prefix:
        # The existing whole-query parser resolves only the trailing name in
        # these prefix forms. Preserve it, rather than inventing two choices.
        assert actual["understanding"]["intent"] == "product"
        assert identities(actual) == {"group:61968"}
        assert actual["relevant_count"] == 1
        assert {card["product_key"] for card in actual["results"] if card["relevant"]} == {
            "group:61968",
        }
    else:
        assert actual["understanding"]["intent"] == "unknown"
        assert not identities(actual)
        assert actual["relevant_count"] == 0
        assert not any(card["relevant"] for card in actual["results"])


def test_a4_retained_dev_comparison_uses_unchanged_frozen_labels(catalogue):
    document = (ROOT / "docs/disjunction-shared-counts.md").read_text()
    evidence = json.loads(document.split("```json\n", 1)[1].split("\n```", 1)[0])
    rows, info = corpus(ROOT / "data/eval/queries.csv")
    rows = [row for row in rows if row["split"] == "dev"]
    assert info["freeze"] == "verified"
    assert info["csv_sha256"] == evidence["corpus"]["csv_sha256"]
    assert info["manifest_sha256"] == evidence["corpus"]["manifest_sha256"]
    for path, digest in evidence["frozen_files_sha256"].items():
        assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == digest
    assert evidence["scope"] == "fixture only; full-source evaluation belongs to T-1155"
    assert evidence["products"] == len(catalogue[0]) == 348
    assert len(rows) == len(evidence["outputs"]) == 466
    assert set(evidence["outputs"]) == {row["query_id"] for row in rows}
    assert evidence["before_response_sha256"] == evidence["after_response_sha256"]
    assert set(evidence["before_response_sha256"]) == set(evidence["outputs"])
    assert evidence["changed_responses"] == []
    measured = evaluate(rows, evidence["outputs"], products={
        p.product_key: p.to_dict() for p in catalogue[0]
    })["aggregate"]
    assert measured == evidence["before_metrics"] == evidence["after_metrics"]
    assert measured["denominators"]["hit_at_1"] == 460
    assert measured["hit_at_1"] == 163 / 460
    assert measured["recall_at_4"] == 165 / 460
