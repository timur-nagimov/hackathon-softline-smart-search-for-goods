"""Absent identities retain sourced alternatives, never strict product matches."""

from copy import deepcopy
from datetime import UTC, datetime

import pytest
import yaml
from fastapi.testclient import TestClient

from search import api, project_path
from search.api import create_app
from search.feed import parse_feed
from search.models import Product, Variant
from search.normalize import normalize
from search.recommend import recommend
from search.understand import is_excluded, understand

NOW = datetime(2026, 11, 27, 12, tzinfo=UTC)
OFFICE_TARGETS = {"group:344604", "group:222227"}


@pytest.fixture(scope="module")
def genuine():
    return parse_feed(project_path("tests/fixtures/feed_sample.xml"))


def assert_bound_card(card, products):
    product = next(p for p in products if p.product_key == card["product_key"])
    selected = next(v for v in product.variants if v.sku == card["selected_sku"])
    assert (card["price"], card["url"]) == (selected.price, selected.url)
    assert card["section"] == "Альтернатива"
    assert card["evidence_status"] == "functional_alternative"
    assert card["source"].startswith("https://")
    assert card["date"] <= NOW.date().isoformat()
    assert card["caveat"] in card["explanation"]
    assert card["compatibility_badge_eligible"] is False
    assert not card.get("relevant", False)
    assert not any("совместим" in badge["label"].lower() for badge in card["badges"])


@pytest.mark.parametrize("query,absent", [
    ("Microsoft Office 2021 для дома и бизнеса", True),
    ("Microsoft Office для дома и бизнеса 2021", True),
    ("Microsoft Office 2024 для дома и бизнеса", False),
    ("Microsoft Office", False),
])
def test_a1_genuine_api_and_direct_preserve_identity_and_sourced_cards(
    genuine, query, absent, monkeypatch,
):
    def dated(*args, **kwargs):
        return recommend(*args, **kwargs, now=NOW)

    monkeypatch.setattr(api, "recommend", dated)
    before = deepcopy(genuine)
    with TestClient(create_app(products=genuine)) as client:
        response = client.get("/search", params={"q": query})
    response.raise_for_status()
    payload = response.json()
    matched = [c["product_key"] for c in payload["results"] if c["relevant"]]
    constraints = payload["understanding"]["constraints"]
    if absent:
        assert constraints["unavailable_identity"] == normalize(query)
        assert payload["understanding"]["entities"] == []
        assert payload["relevant_count"] == 0
        assert matched == []
    else:
        assert "unavailable_identity" not in constraints
        assert "group:391338" in matched
    rows = yaml.safe_load(project_path("knowledge/relations.yaml").read_text())["entries"]
    for cards in (payload["recommendations"], dated(query, genuine, matched)):
        assert OFFICE_TARGETS <= {c["product_key"] for c in cards}
        if absent:
            assert {c["product_key"] for c in cards} == OFFICE_TARGETS
        for card in (c for c in cards if c["product_key"] in OFFICE_TARGETS):
            assert_bound_card(card, genuine)
            original = next(r for r in rows if r["source"] == "group:391338"
                            and r["target"] == card["product_key"])
            assert card["source"] == original["source_url"]
            assert card["date"] == original["verified_on"]
            assert card["reason"] == original["reason"]
            if absent:
                resolution = card["provenance"]["family_resolution"]
                assert resolution["requested_identity"] == normalize(query)
                assert resolution["source_family"] == "family:Microsoft Office"
                assert resolution["source_product_keys"] == ["group:391338"]
                assert resolution["evidence"]["alternative"] == original
                assert "в каталоге не найден" in card["explanation"]
                assert (
                    "соответствие версии и редакции запроса не подтверждено"
                    in card["explanation"]
                )
            else:
                assert card["provenance"] == original
    assert genuine == before


@pytest.fixture
def synthetic(tmp_path):
    """Invented accounting products and evidence; not genuine catalogue claims."""
    def variant(sku, price, months, users, license_type):
        return Variant(
            sku, "Synthetic accounting licence", "https://example.org/" + sku,
            price=price, available=True,
            params=[{"name": name, "value": value, "unit": None} for name, value in (
                ("Срок действия", months), ("К-во пользователей до", users),
                ("Тип лицензии", license_type),
            )],
        )

    products = [
        Product("group:synthetic-ledger", "Helio Ledger Basic 2025", vendor="Helio",
                available=True, variants=[variant("source", 1, "12 мес.", "1", "Полная")]),
        Product("group:synthetic-accounts", "Lumen Accounts", vendor="Lumen", available=True,
                variants=[variant("cheap", 10, "12 мес.", "1", "Полная"),
                          variant("matching", 90, "18 мес.", "17", "Продление")]),
    ]
    alias = {
        "type": "alias", "source": "Helio Ledger", "target": "family:Helio Ledger",
        "direction": "source_to_target", "source_url": "https://example.org/helio",
        "verified_on": "2026-11-20", "verified_by": "synthetic fixture",
        "evidence_status": "official_observed", "scope": "Synthetic family identity only",
        "note": "Invented sourced family for regression testing",
    }
    row = {
        "id": "synthetic-accounts-alternative", "type": "alternative",
        "source": products[0].product_key, "target": products[1].product_key,
        "direction": "source_to_target", "source_url": "https://example.org/alternative",
        "verified_on": "2026-11-21", "verified_by": "synthetic fixture",
        "evidence_status": "functional_alternative", "reason": "Synthetic accounting option.",
        "caveat": "Проверьте функции, платформу и право на продление.",
    }
    write_knowledge(tmp_path, alias, row)
    return products, alias, row, tmp_path


def write_knowledge(directory, alias, row):
    (directory / "aliases.yaml").write_text(yaml.safe_dump({
        "schema_version": 1, "entries": [alias],
    }))
    (directory / "relations.yaml").write_text(yaml.safe_dump({"entries": [row]}))


@pytest.mark.parametrize("identity", [
    "Helio Ledger Basic 2022", "Helio Ledger Enterprise Edition",
])
def test_a2_novel_family_release_and_edition_transfer_only_purchase_terms(synthetic, identity):
    products, _, original, directory = synthetic
    query = identity + " for 17 users на 18 месяцев продление"
    parsed = understand(query, products, directory)
    assert parsed.constraints["unavailable_identity"] == normalize(identity)
    before = deepcopy(products)
    (card,) = recommend(query, products, [], directory, now=NOW)
    assert_bound_card(card, products)
    assert card["selected_sku"] == "matching"
    assert card["constraint_status"] == {
        "duration_months": "match", "users": "match", "license_type": "match",
    }
    assert card["provenance"]["family_resolution"]["evidence"]["alternative"] == original
    assert understand(query, products, directory) == parsed
    card["provenance"]["family_resolution"]["evidence"]["alternative"]["reason"] = "changed"
    assert products == before
    (again,) = recommend(query, products, [], directory, now=NOW)
    assert again["reason"] == original["reason"]


@pytest.mark.parametrize("suffix", ["", "без Lumen", "без Lumen Accounts"])
def test_a2_resolved_vendor_and_product_exclusions_apply_to_new_proposals(synthetic, suffix):
    products, _, _, directory = synthetic
    query = "Helio Ledger Basic 2022 " + suffix
    parsed = understand(query, products, directory)
    exclusions = parsed.constraints.get("excluded_entities", [])
    cards = recommend(query, products, [], directory, now=NOW)
    assert bool(cards) is (not bool(suffix))
    if suffix:
        assert exclusions and is_excluded(products[1], exclusions)
    assert all(not is_excluded(next(p for p in products if p.product_key == c["product_key"]),
                               exclusions) for c in cards)


@pytest.mark.parametrize("mutation", [
    "unknown", "no_relation", "reverse", "complements", "alias_future", "relation_future",
])
def test_a2_unknown_family_and_invalid_or_future_evidence_cannot_invent_cards(synthetic, mutation):
    products, alias, row, directory = synthetic
    query = "Helio Ledger Basic 2022"
    if mutation == "unknown":
        query = "Unknown Ledger Basic 2022"
    elif mutation == "no_relation":
        row["source"] = "group:missing"
    elif mutation == "reverse":
        row["source"], row["target"] = row["target"], row["source"]
    elif mutation == "complements":
        row.update(type="complements", evidence_status="task_template")
    elif mutation == "alias_future":
        alias["verified_on"] = "2027-01-01"
    elif mutation == "relation_future":
        row["verified_on"] = "2027-01-01"
    write_knowledge(directory, alias, row)
    assert recommend(query, products, [], directory, now=NOW) == []


@pytest.mark.parametrize("metadata,expected", [
    ([], "unknown"),
    ([{"name": "Срок действия", "value": "12 мес.", "unit": None}], "conflict"),
])
def test_a2_missing_or_conflicting_target_term_never_claims_fulfilment(
    synthetic, metadata, expected,
):
    products, _, _, directory = synthetic
    products[1].variants = products[1].variants[:1]
    products[1].variants[0].params = metadata
    (card,) = recommend("Helio Ledger Basic 2022 на 18 месяцев", products, [], directory, now=NOW)
    assert card["constraint_status"] == {"duration_months": expected}
    assert "Срок действия: соответствует запросу" not in card["explanation"]
    assert_bound_card(card, products)


def test_a2_recognized_family_without_sourced_alternative_stays_empty(genuine):
    query = "Microsoft 365 Imaginary Edition 2022"
    assert understand(query, genuine).constraints["unavailable_identity"]
    assert recommend(query, genuine, [], now=NOW) == []


def test_a1_relation_anchor_cannot_override_unavailable_requested_release(genuine):
    query = "Microsoft Office 2021 для дома и бизнеса"
    cards = recommend(query, genuine, ["group:391338"], now=NOW)
    assert {c["product_key"] for c in cards} == OFFICE_TARGETS
    assert all(c["provenance"]["family_resolution"]["requested_identity"] == normalize(query)
               for c in cards)


@pytest.mark.parametrize("suffix,expected", [
    ("без Microsoft", OFFICE_TARGETS),
    ("без Р7-Офис", {"group:344604"}),
    ("без офис", set()),
])
def test_a2_genuine_api_family_proposals_obey_resolved_exclusions(genuine, suffix, expected):
    query = "Microsoft Office 2021 для дома и бизнеса " + suffix
    with TestClient(create_app(products=genuine)) as client:
        response = client.get("/search", params={"q": query})
    response.raise_for_status()
    payload = response.json()
    assert payload["relevant_count"] == 0
    exclusions = payload["understanding"]["constraints"]["excluded_entities"]
    assert {c["product_key"] for c in payload["recommendations"]} == expected
    catalog = {p.product_key: p for p in genuine}
    assert all(not is_excluded(catalog[c["product_key"]], exclusions)
               for c in payload["results"] + payload["recommendations"])
