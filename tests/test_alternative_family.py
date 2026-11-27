"""Family proposal entry-point regressions: genuine feed and labelled synthetic data."""

from copy import deepcopy
from pathlib import Path

import pytest
import yaml

from search.alternative_family import resolve_alternative_families
from search.feed import parse_feed
from search.knowledge import load_knowledge
from search.models import Product, QueryUnderstanding
from search.normalize import normalize
from search.understand import understand

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def genuine():
    products = parse_feed(ROOT / "tests/fixtures/feed_sample.xml")
    knowledge = {
        "aliases": load_knowledge(ROOT / "knowledge"),
        "relations": yaml.safe_load((ROOT / "knowledge/relations.yaml").read_text()),
    }
    return products, knowledge


@pytest.mark.parametrize("query,absent", [
    ("Microsoft Office 2021 для дома и бизнеса", True),
    ("Microsoft Office для дома и бизнеса 2021", True),
    ("Microsoft Office 2024 для дома и бизнеса", False),
    ("Microsoft Office", False),
])
def test_a1_genuine_office_keeps_identity_and_sourced_alternatives(genuine, query, absent):
    products, knowledge = genuine
    understanding = understand(query, products)
    before = deepcopy((understanding, products, knowledge))
    if absent:
        assert understanding.constraints["unavailable_identity"] == normalize(query)
        assert understanding.entities == []
    else:
        assert "unavailable_identity" not in understanding.constraints
    proposals = resolve_alternative_families(query, understanding, products, knowledge)
    assert {p["target_product_key"] for p in proposals} == {"group:344604", "group:222227"}
    assert len(proposals) == 2
    for proposal in proposals:
        assert proposal["source_family"] == "family:Microsoft Office"
        assert proposal["source_product_keys"] == ["group:391338"]
        row = proposal["evidence"]["alternative"]
        assert row in knowledge["relations"]["entries"]
        assert proposal["source"] == row["source_url"]
        assert proposal["date"] == row["verified_on"]
        assert proposal["reason"] == row["reason"]
        assert proposal["caveat"] == row["caveat"]
        assert proposal["evidence"]["family_alias"] in knowledge["aliases"]
    assert (understanding, products, knowledge) == before


@pytest.fixture
def synthetic(tmp_path):
    """Invented names/evidence for tests, never added to verified knowledge."""
    products = [
        Product("group:synthetic-ledger", "Helio Ledger Basic 2025"),
        Product("group:synthetic-replacement", "Lumen Accounts"),
    ]
    alias = {
        "type": "alias", "source": "Helio Ledger", "target": "family:Helio Ledger",
        "direction": "source_to_target", "source_url": "https://example.org/helio",
        "verified_on": "2026-11-20", "verified_by": "synthetic fixture",
        "evidence_status": "official_observed", "scope": "Synthetic family identity only",
        "note": "Invented sourced family for regression testing",
    }
    relation = {
        "type": "alternative", "source": products[0].product_key,
        "target": products[1].product_key, "direction": "source_to_target",
        "source_url": "https://example.org/functional-alternative",
        "verified_on": "2026-11-21", "verified_by": "synthetic fixture",
        "evidence_status": "functional_alternative", "reason": "Synthetic accounting option",
        "caveat": "Check functions and platform independently",
    }
    knowledge = {"aliases": [alias], "relations": {"entries": [relation]}}
    (tmp_path / "aliases.yaml").write_text(yaml.safe_dump({
        "schema_version": 1, "entries": [alias],
    }))
    return products, knowledge, tmp_path


@pytest.mark.parametrize("identity", [
    "Helio Ledger Basic 2022", "Helio Ledger 2022 Basic", "Helio Ledger Enterprise Edition",
])
def test_a1_novel_missing_release_or_edition_uses_same_rule(synthetic, identity):
    products, knowledge, directory = synthetic
    query = identity + " для 7 устройств на 2 года продление"
    understanding = understand(query, products, directory)
    assert understanding.constraints["unavailable_identity"] == normalize(identity)
    before = deepcopy(understanding)
    proposals = resolve_alternative_families(query, understanding, products, knowledge)
    assert len(proposals) == 1
    assert proposals[0]["source_family"] == "family:Helio Ledger"
    assert proposals[0]["target_product_key"] == "group:synthetic-replacement"
    assert understanding == before
    assert understanding.constraints["devices"] == 7
    assert understanding.constraints["duration_months"] == 24
    assert understanding.constraints["license_type"] == "renewal"


def request(query):
    return QueryUnderstanding(
        normalize(query), constraints={"unavailable_identity": normalize(query)},
    )


@pytest.mark.parametrize("query", [
    "Unknown Ledger 2022", "Helio LedgerX 2022", "Helio 2022 Ledger", "Lumen Accounts 2022",
    "plugin for Helio Ledger 2022", "не Helio Ledger", "", "Helio Ledgre 2022",
])
def test_a2_unknown_unrelated_and_fuzzy_names_cannot_propose(synthetic, query):
    products, knowledge, _ = synthetic
    assert resolve_alternative_families(query, request(query), products, knowledge) == []


@pytest.mark.parametrize("which,field,value", [
    ("alias", "type", "former_name"),
    ("alias", "type", "successor"),
    ("alias", "type", "alternative"),
    ("alias", "direction", "target_to_source"),
    ("alias", "source_url", ""),
    ("alias", "verified_on", ""),
    ("alias", "verified_on", "2026-99-01"),
    ("alias", "target", "group:synthetic-ledger"),
    ("alias", "evidence_status", "unverified"),
    ("relation", "type", "former_name"),
    ("relation", "type", "successor"),
    ("relation", "type", "compatible_with"),
    ("relation", "type", "complements"),
    ("relation", "direction", "target_to_source"),
    ("relation", "source_url", ""),
    ("relation", "source_url", "file:///evidence"),
    ("relation", "verified_on", ""),
    ("relation", "verified_on", "not a date"),
    ("relation", "verified_by", ""),
    ("relation", "reason", ""),
    ("relation", "caveat", ""),
    ("relation", "evidence_status", "proposed"),
    ("relation", "source", "group:missing"),
    ("relation", "target", "group:missing"),
])
def test_a2_incomplete_or_wrongly_typed_evidence_yields_none(synthetic, which, field, value):
    products, knowledge, _ = synthetic
    row = knowledge["aliases"][0] if which == "alias" else knowledge["relations"]["entries"][0]
    row[field] = value
    query = "Helio Ledger 2022"
    assert resolve_alternative_families(query, request(query), products, knowledge) == []


@pytest.mark.parametrize("control", ["missing", "reversed", "incidental", "specific"])
def test_a2_no_edge_reversal_incidental_membership_or_generic_override(synthetic, control):
    products, knowledge, _ = synthetic
    row = knowledge["relations"]["entries"][0]
    query = "Helio Ledger Enterprise 2022"
    if control == "missing":
        knowledge["relations"]["entries"] = []
    elif control == "reversed":
        row["source"], row["target"] = row["target"], row["source"]
    elif control == "incidental":
        products[0].name = "Connector for Helio Ledger 2025"
    else:
        alias = deepcopy(knowledge["aliases"][0])
        alias.update(source="Helio Ledger Enterprise", target="family:Helio Ledger Enterprise")
        knowledge["aliases"].append(alias)
    assert resolve_alternative_families(query, request(query), products, knowledge) == []


def test_a2_outputs_are_detached_proposals_without_sku_or_suitability(synthetic):
    products, knowledge, _ = synthetic
    query = "Helio Ledger 2022"
    understanding = request(query)
    before = deepcopy((products, knowledge, understanding))
    proposal = resolve_alternative_families(query, understanding, products, knowledge)[0]
    assert set(proposal) == {
        "source_family", "source_product_keys", "target_product_key", "relation",
        "source", "date", "reason", "caveat", "evidence",
    }
    assert (products, knowledge, understanding) == before
    proposal["evidence"]["family_alias"]["scope"] = "changed by consumer"
    proposal["evidence"]["alternative"]["reason"] = "changed by consumer"
    proposal["source_product_keys"].clear()
    assert (products, knowledge, understanding) == before
    assert resolve_alternative_families("another query", understanding, products, knowledge) == []


def test_a2_number_in_sourced_family_is_never_erased(synthetic):
    products, knowledge, _ = synthetic
    alias = knowledge["aliases"][0]
    alias.update(source="Helio 365", target="family:Helio 365")
    products[0].name = "Helio 365 Basic"
    query = "Helio 2022"
    assert resolve_alternative_families(query, request(query), products, knowledge) == []
    query = "Helio 365 Enterprise 2022"
    assert len(resolve_alternative_families(query, request(query), products, knowledge)) == 1


def test_a2_uninterpreted_prefix_and_missing_alias_are_insufficient(synthetic):
    products, knowledge, _ = synthetic
    query = "Helio Ledger plugin for another product"
    assert resolve_alternative_families(
        query, QueryUnderstanding(normalize(query)), products, knowledge,
    ) == []
    knowledge["aliases"] = []
    query = "Helio Ledger 2022"
    assert resolve_alternative_families(query, request(query), products, knowledge) == []


def test_a2_snapshot_only_and_distinct_relation_evidence_survives(synthetic, monkeypatch):
    products, knowledge, _ = synthetic
    additional = deepcopy(knowledge["relations"]["entries"][0])
    additional["source_url"] = "https://example.org/independent-evidence"
    additional["verified_on"] = "2026-11-22"
    additional["audit"] = {"observations": ["synthetic nested evidence"]}
    knowledge["relations"]["entries"].append(additional)

    def forbidden(*args, **kwargs):
        pytest.fail("The helper must use the caller snapshot without file access")

    monkeypatch.setattr(Path, "open", forbidden)
    monkeypatch.setattr("builtins.open", forbidden)
    query = "Helio Ledger 2022"
    proposals = resolve_alternative_families(query, request(query), products, knowledge)
    assert len(proposals) == 2
    assert [p["evidence"]["alternative"] for p in proposals] == knowledge["relations"]["entries"]
    proposals[1]["evidence"]["alternative"]["audit"]["observations"].clear()
    assert additional["audit"]["observations"] == ["synthetic nested evidence"]
