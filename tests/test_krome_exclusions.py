"""Кроме grammar: genuine source projection and labelled synthetic name guards."""

import json
from copy import deepcopy

import pytest
from test_office_application_year_identity import catalog as catalog
from test_office_application_year_identity import entry as entry
from test_office_application_year_identity import index as index

from search.models import Product
from search.normalize import normalize
from search.understand import is_excluded, understand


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
    ("Microsoft", "vendor", "Microsoft"),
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
        assert any(s.get("source") == "https://anydesk.com/ru" for s in parsed["sources"])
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
    products = [Product("synthetic:literal", name if source == "product" else "Orbit Tool"),
                Product("synthetic:beacon", "Beacon Suite")]
    if source == "alias":
        (tmp_path / "aliases.yaml").write_text(json.dumps({"schema_version": 1, "entries": [{
            "type": "alias", "source": name, "target": "family:Orbit Tool",
            "direction": "source_to_target", "source_url": "catalog",
            "verified_on": "2026-11-26", "verified_by": "synthetic-test",
            "evidence_status": "proposed", "scope": "Synthetic only", "note": "Literal name",
        }]}), encoding="utf-8")
    parsed = understand(name, products, tmp_path)
    assert not parsed.constraints.get("excluded_entities")
    assert {e.get("product_key") for e in parsed.entities} == {"synthetic:literal"}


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
