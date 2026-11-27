"""Qualified identity parser controls; neutral catalogue and aliases are synthetic."""

import json
from pathlib import Path

import pytest

from search.feed import parse_feed
from search.models import Product, Variant
from search.normalize import normalize
from search.rank import search
from search.suggest import suggest
from search.understand import is_excluded, positive_query, understand


@pytest.fixture(scope="module")
def genuine():
    return parse_feed(Path(__file__).parent / "fixtures/feed_sample.xml")


@pytest.mark.parametrize("brand", ["atsra", "asrta", "astr", "axtra"])
def test_a1_genuine_brand_repairs(genuine, brand):
    query = f"{brand} linux special edition"
    result = understand(query, genuine)
    assert "unavailable_identity" not in result.constraints
    assert result.entities[0]["product_key"] == "group:121231"
    assert result.entities[0]["mechanism"] == "typo"
    assert "typo" in result.mechanisms
    assert result.constraints["edition"] == "special edition"
    assert result.normalized == normalize(query)


@pytest.mark.parametrize("brand", ["astra", "atsra"])
@pytest.mark.parametrize("suffix", [
    "common edition", "unknown plan", "special edition 2099 unknown",
])
def test_a1_absent_qualification_stays_absent(genuine, brand, suffix):
    result = understand(f"{brand} linux {suffix}", genuine)
    assert result.entities == []
    assert result.constraints["unavailable_identity"]
    if "2099" in suffix:
        assert result.constraints["year"] == 2099


def test_a1_intact_genuine_identity(genuine):
    result = understand("astra linux special edition", genuine)
    assert result.entities[0]["product_key"] == "group:121231"
    assert "unavailable_identity" not in result.constraints
    assert "typo" not in result.mechanisms


@pytest.fixture(params=[("Nebula Ledger", "neubla"), ("Cobalt Workshop", "coblat")])
def neutral(request, tmp_path):
    family, typo = request.param
    knowledge = tmp_path / "knowledge"
    knowledge.mkdir()
    (knowledge / "aliases.yaml").write_text(
        "schema_version: 1\nentries:\n  - type: alias\n"
        f"    source: {family}\n    target: family:{family}\n"
        "    direction: source_to_target\n    source_url: catalog\n"
        "    verified_on: '2026-11-26'\n    verified_by: synthetic-test\n"
        "    evidence_status: proposed\n    scope: Synthetic fixture only\n"
        "    note: Explicit synthetic family source; typos are never knowledge\n"
    )
    products = [
        Product("synthetic:basic", family + " Basic Edition", vendor=family.split()[0]),
        Product("synthetic:year", family + " 2024 Team", vendor=family.split()[0]),
        Product("synthetic:other", "Independent Utility", vendor="Independent"),
    ]
    return products, knowledge, family, typo + " " + family.split()[1]


@pytest.mark.parametrize("suffix", ["Basic Edition", "Basic Edtion", "2024 Team"])
def test_a2_neutral_identity_and_purchase_requirements(neutral, suffix):
    products, knowledge, family, typo = neutral
    query = (typo + " " + suffix + " version 5.0 new license for 7 users "
             "on 2 years for 3 devices on Windows without Independent")
    result = understand(query, products, knowledge)
    expected = "synthetic:year" if "2024" in suffix else "synthetic:basic"
    assert result.entities[0]["product_key"] == expected
    assert result.entities[0]["mechanism"] == "typo"
    assert "unavailable_identity" not in result.constraints
    assert result.constraints.items() >= {
        "version": "5.0", "license_type": "new", "users": 7, "devices": 3,
        "duration_months": 24, "os": ["Windows"],
    }.items()
    if "2024" in suffix:
        assert result.constraints["year"] == 2024
    else:
        assert result.constraints["edition"] == "basic edition"
    exclusions = result.constraints["excluded_entities"]
    assert is_excluded(products[2], exclusions)
    assert not is_excluded(products[0], exclusions)
    assert "without Independent" not in positive_query(query, exclusions)
    assert any(source["from"] == family for source in result.sources)


@pytest.mark.parametrize("suffix", ["Unknown Edition", "Unknown Plan", "2021 Team",
                                  "Basic Edition 2099 unknown"])
def test_a2_neutral_unknown_qualifiers(neutral, suffix):
    products, knowledge, _, typo = neutral
    result = understand(typo + " " + suffix, products, knowledge)
    assert result.entities == []
    assert result.constraints["unavailable_identity"]


def test_a2_exact_identity_beats_an_edit(neutral):
    products, knowledge, _, typo = neutral
    exact = Product("synthetic:exact", typo + " Basic Edition")
    result = understand(exact.name, [*products, exact], knowledge)
    assert result.entities[0]["product_key"] == exact.product_key
    assert result.entities[0]["mechanism"] == "exact"
    assert "typo" not in result.mechanisms


def test_a2_negative_identity_is_never_repaired(neutral):
    products, knowledge, _, typo = neutral
    result = understand("Independent Utility without " + typo + " Basic Edition",
                        products, knowledge)
    assert result.entities[0]["product_key"] == "synthetic:other"
    assert "excluded_entities" not in result.constraints
    assert "typo" not in result.mechanisms


def test_a2_unsourced_catalogue_identity_and_mutation(tmp_path):
    products = [Product("synthetic:direct", "Violet Archive Enterprise Edition")]
    before = [product.to_dict() for product in products]
    result = understand("vioelt archive enterprise edition for 9 users", products, tmp_path)
    assert result.entities[0]["product_key"] == "synthetic:direct"
    assert result.entities[0]["mechanism"] == "typo"
    assert result.constraints["users"] == 9
    assert "unavailable_identity" not in result.constraints
    assert [product.to_dict() for product in products] == before


@pytest.mark.parametrize("brand", ["microsoft", "microsfot"])
@pytest.mark.parametrize("year", [2024, 2021])
def test_a2_genuine_second_family_year(genuine, brand, year):
    result = understand(f"{brand} office {year} для дома и бизнеса на 4 устройства", genuine)
    assert result.constraints["year"] == year
    assert result.constraints["devices"] == 4
    if year == 2021:
        assert result.entities == []
        assert result.constraints["unavailable_identity"]
    else:
        assert result.entities[0]["product_key"] == "group:391338"
        assert "unavailable_identity" not in result.constraints


@pytest.mark.parametrize("clause", ["-2 years", "2/5 years", "2e3 years"])
def test_a2_brand_repair_preserves_raw_invalid_term(genuine, clause):
    result = understand("atsra linux special edition on " + clause, genuine)
    assert "duration_months" not in result.constraints


@pytest.mark.parametrize("brand", ["astra", "atsra"])
def test_a1_common_marker_with_multiclause_version_year(genuine, brand):
    result = understand(
        f"{brand} linux version 5.0 2021 common edtion on 7 devices on 2 years", genuine,
    )
    assert result.entities == []
    assert result.constraints.items() >= {
        "version": "5.0", "year": 2021, "edition": "common edition",
        "devices": 7, "duration_months": 24,
    }.items()
    assert result.constraints["unavailable_identity"]


@pytest.mark.parametrize("platform", ["Windows 11 Pro", "Windows 10 Home", "Windows 11 Enterprise"])
def test_integration_platform_release_is_not_a_product_plan(genuine, platform):
    query = ("Kaspersky Small Office Security version 5.1 new license for 7 users "
             f"on 2 years для {platform}")
    result = understand(query, genuine)
    assert result.normalized == normalize(query)
    assert {e.get("product_key") for e in result.entities} == {"group:3761"}
    assert result.constraints == {
        "version": "5.1", "license_type": "new", "users": 7,
        "duration_months": 24, "os": ["Windows"],
    }


@pytest.mark.parametrize("operator", ["AND", "OR"])
@pytest.mark.parametrize("source", ["product", "alias"])
def test_integration_complete_sourced_name_retains_operator_word(tmp_path, operator, source):
    name = f"Violet Desk {operator}"
    products = [Product("group:literal", name if source == "product" else "Orbit Tool"),
                Product("group:short", "Violet Desk")]
    if source == "alias":
        (tmp_path / "aliases.yaml").write_text(json.dumps({"schema_version": 1, "entries": [{
            "type": "alias", "source": name, "target": "group:literal",
            "direction": "source_to_target", "source_url": "catalog",
            "verified_on": "2026-11-26", "verified_by": "synthetic-test",
            "evidence_status": "proposed", "scope": "Synthetic only", "note": "Literal name",
        }]}), encoding="utf-8")
    result = understand(name, products, tmp_path)
    assert {e.get("product_key") for e in result.entities} == {"group:literal"}
    assert result.constraints == {}


@pytest.mark.parametrize("suffix", ["and", "or", "AND Unknown Plan", "OR Unknown Plan"])
def test_integration_operator_noise_never_erases_unknown_plan(genuine, suffix):
    query = "AnyDesk " + suffix
    result = understand(query, genuine)
    assert result.normalized == normalize(query)
    assert result.entities == []
    assert result.constraints == {"unavailable_identity": normalize(query)}


@pytest.mark.parametrize("year", [2024, 2099])
def test_integration_corrected_os_edition_preserves_selected_sku_year(year):
    product = Product("group:121231", "Astra Linux Special Edition", variants=[Variant(
        "synthetic:astra", "Astra Linux Special Edition", "https://example.test/astra",
        params=[{"name": "Год", "value": "2024", "unit": None}],
    )])
    query = f"Astra Linux {year} Special edtion"
    response = search(query, [product])
    assert response["query"] == query
    assert response["understanding"]["normalized"] == normalize(query)
    assert response["understanding"]["constraints"] == {
        "year": year, "edition": "special edition", "os": ["Astra Linux"],
    }
    card = response["results"][0]
    assert card["product_key"] == product.product_key
    assert card["constraint_status"]["year"] == ("match" if year == 2024 else "conflict")
    assert bool(suggest(query, [product])["products"]) is (year == 2024)
