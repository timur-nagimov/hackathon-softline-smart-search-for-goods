"""Кроме grammar: genuine source projection and labelled synthetic name guards."""

import json
import sqlite3
from copy import deepcopy

import pytest
from test_office_application_year_identity import catalog as catalog
from test_office_application_year_identity import entry as entry
from test_office_application_year_identity import index as index

from search.models import Product
from search.normalize import normalize
from search.rank import search
from search.understand import is_excluded, positive_query, understand


@pytest.mark.parametrize("query", [
    "кроме Microsoft Office Excel 2021; Microsoft Office Word 2019 на 2 года",
    "Microsoft Office Word 2019 на 2 года, КРОМЕ Microsoft Office Excel 2021",
    "кроме Microsoft Office Excel 2021\nMicrosoft Office Word 2019 на 2 года",
    "кроме Microsoft Office Excel 2021 но Microsoft Office Word 2019 на 2 года",
    "Microsoft Office Word 2019 на 2 года кроме Microsoft Office Excel 2021 "
    "кроме Microsoft Office Outlook 2021",
])
def test_a1_a2_reordered_genuine_constraints_and_runtime(entry, catalog, query):
    before = deepcopy(catalog)
    response = entry(query)
    parsed = response["understanding"]
    constraints = parsed["constraints"]
    assert constraints["year"] == 2019 and constraints["duration_months"] == 24
    assert "unavailable_identity" not in constraints
    assert {e.get("product_key") for e in parsed["entities"]} == {"group:162037"}
    assert parsed["normalized"] == normalize(query)
    excluded = {e["target"] for e in constraints["excluded_entities"]}
    assert excluded == ({"group:162090", "group:162110"} if query.count("кроме") == 2
                        else {"group:162090"})
    if "results" in response:
        card = response["results"][0]
        assert card["product_key"] == "group:162037" and card["relevant"]
        assert card["constraint_status"] == {"year": "match", "duration_months": "unknown"}
        assert not excluded.intersection(c["product_key"] for c in response["results"])
    assert catalog == before


@pytest.mark.parametrize(("selector", "kind", "target"), [
    ("анидеск", "product", "group:306539"),
    ("AnyDesk", "product", "group:306539"),
    ("КриптоПро", "vendor", "КриптоПро"),
    ("Microsoft", "vendor", "Microsoft Corporation"),
    ("антивирус", "category", None),
])
def test_a2_native_translit_and_scoped_source_selectors(entry, catalog, selector, kind, target):
    response = entry("Microsoft Office Word 2019 кроме " + selector)
    parsed = response["understanding"]
    assert {e.get("product_key") for e in parsed["entities"]} == {"group:162037"}
    assert parsed["constraints"]["year"] == 2019
    exclusions = parsed["constraints"]["excluded_entities"]
    assert len(exclusions) == 1 and exclusions[0]["kind"] == kind
    if target is not None:
        assert exclusions[0]["target"] == target
    if selector == "анидеск":
        assert any(s.get("source") == "каталог" and s.get("from") == selector
                   and s.get("to") == target for s in parsed["sources"])
    if "results" in response:
        by_key = {p.product_key: p for p in catalog}
        assert all(not is_excluded(by_key[c["product_key"]], exclusions)
                   for c in response["results"])


@pytest.mark.parametrize("clause", [
    "кроме Unlisted Orbit Basic Edition 2099",
    "кроме Micrsoft Office Excel 2021",
    "кроме",
])
def test_a2_unknown_negative_does_not_invent_selector_or_positive_year(catalog, clause):
    parsed = understand(f"Microsoft Office Word 2019 на 2 года {clause}", catalog)
    assert parsed.constraints == {"year": 2019, "duration_months": 24}
    assert {e.get("product_key") for e in parsed.entities} == {"group:162037"}


@pytest.mark.parametrize("name", ["Всё кроме Beacon Suite", "кроме Beacon Suite"])
@pytest.mark.parametrize("source", ["product", "alias"])
def test_a2_complete_positive_source_names_protect_literal_krome(tmp_path, name, source):
    # Synthetic source records test grammar, without claiming genuine catalogue names.
    products = [Product("group:literal", name if source == "product" else "Orbit Tool"),
                Product("synthetic:beacon", "Beacon Suite")]
    if source == "alias":
        (tmp_path / "aliases.yaml").write_text(json.dumps({"schema_version": 1, "entries": [{
            "type": "alias", "source": name, "target": "group:literal",
            "direction": "source_to_target", "source_url": "catalog",
            "verified_on": "2026-11-26", "verified_by": "synthetic-test",
            "evidence_status": "proposed", "scope": "Synthetic only", "note": "Literal name",
        }]}), encoding="utf-8")
    parsed = understand(name, products, tmp_path)
    assert not parsed.constraints.get("excluded_entities")
    assert {e.get("product_key") for e in parsed.entities} == {"group:literal"}


def test_a2_longest_punctuated_name_and_independent_negative(tmp_path):
    products = [Product("synthetic:literal", "Всё кроме Beacon Suite"),
                Product("synthetic:beacon", "Beacon Suite"),
                Product("synthetic:punctuated", "Amber, Series B; Revision C")]
    parsed = understand("Всё кроме Beacon Suite кроме Amber, Series B; Revision C",
                        products, tmp_path)
    assert {e.get("product_key") for e in parsed.entities} == {"synthetic:literal"}
    assert parsed.constraints["excluded_entities"] == [{
        "kind": "product", "target": "synthetic:punctuated",
        "matched": "кроме Amber, Series B; Revision C",
    }]


@pytest.mark.parametrize("query", [
    "Всё кроме Beacon Suite кроме Beacon Suite",
    "кроме Beacon Suite; Всё кроме Beacon Suite",
    "кроме Beacon Suite\nВсё кроме Beacon Suite",
    "Всё кроме Beacon Suite кроме Beacon Suite кроме Beacon Suite",
])
@pytest.mark.parametrize("fts", [False, True])
def test_a2_repeated_literal_and_negative_bytes_remove_only_explicit_span(tmp_path, query, fts):
    products = [Product("synthetic:literal", "Всё кроме Beacon Suite"),
                Product("synthetic:beacon", "Beacon Suite")]
    before = deepcopy(products)
    parsed = understand(query, products, tmp_path)
    assert {e.get("product_key") for e in parsed.entities} == {"synthetic:literal"}
    exclusions = parsed.constraints["excluded_entities"]
    assert {e["target"] for e in exclusions} == {"synthetic:beacon"}
    assert normalize(positive_query(query, exclusions)) == "все кроме beacon suite"
    for exclusion in exclusions:
        if query.count(exclusion["matched"]) > 1:
            span = exclusion["raw_span"]
            assert query[span["start"]:span["end"]] == exclusion["matched"]
        else:
            assert "raw_span" not in exclusion  # Delimiter already disambiguates the raw bytes.
    if fts:
        with sqlite3.connect(tmp_path / "search.sqlite3") as db:
            db.execute("CREATE VIRTUAL TABLE products_fts USING fts5("
                       "product_key UNINDEXED,name,vendor,aliases,category,description)")
            db.executemany("INSERT INTO products_fts VALUES (?,?,?,?,?,?)", [
                (p.product_key, p.name, "", "", "", "") for p in products
            ])
    response = search(query, products, tmp_path if fts else None, knowledge_dir=tmp_path)
    assert [c["product_key"] for c in response["results"]] == ["synthetic:literal"]
    assert response["results"][0]["relevant"]
    assert products == before


@pytest.mark.parametrize("raw_span", [None, {}, {"start": -1, "end": 2},
    {"start": True, "end": 8}, {"start": "4", "end": 8}, {"start": 30, "end": 2},
    {"start": 0, "end": 9999}, {"start": 0, "end": 16},
])
def test_a2_stale_or_mutated_offsets_never_remove_unrelated_text(raw_span):
    query = "Всё кроме Beacon Suite кроме Beacon Suite"
    selector = {"kind": "product", "target": "synthetic:beacon",
                "matched": "кроме Beacon Suite", "raw_span": raw_span}
    before = deepcopy(selector)
    assert positive_query(query, [selector]) == query
    assert selector == before


def test_a2_overlapping_validated_spans_preserve_unrelated_suffix():
    query = "α кроме Beacon Suite Ω"
    outer = {"matched": "кроме Beacon Suite", "raw_span": {"start": 2, "end": 20}}
    inner = {"matched": "Beacon", "raw_span": {"start": 8, "end": 14}}
    assert positive_query(query, [outer, inner]) == "α   Ω"
