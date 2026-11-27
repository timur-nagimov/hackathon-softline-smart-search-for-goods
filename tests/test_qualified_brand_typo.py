"""Qualified identity parser controls; neutral catalogue and aliases are synthetic."""

from pathlib import Path

import pytest

from search.feed import parse_feed
from search.models import Product
from search.normalize import normalize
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
@pytest.mark.parametrize("suffix", ["common edition", "unknown plan", "special edition 2099 unknown"])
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
    result = understand(typo + " " + suffix + " version 5.0 new license for 7 users "
                         "on 2 years for 3 devices on Windows without Independent", products,
                         knowledge)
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
    assert "without Independent" not in positive_query(result.normalized, exclusions)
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
