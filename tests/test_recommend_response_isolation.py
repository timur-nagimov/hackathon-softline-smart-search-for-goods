"""Public recommendation responses own their mutable catalog and evidence data."""

from copy import deepcopy
from datetime import UTC, datetime
from pathlib import Path

import pytest
import yaml

from search.feed import parse_feed
from search.models import Product, Variant
from search.recommend import recommend

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 11, 26, tzinfo=UTC)


@pytest.fixture
def products():
    return parse_feed(ROOT / "tests/fixtures/feed_sample.xml")


def test_genuine_card_categories_and_variant_params_do_not_change_catalog(products):
    before = deepcopy(products)
    cards = recommend("workplace audit", products, ["group:286676"], now=NOW)
    expected = deepcopy(cards)
    office = next(card for card in cards if card["product_key"] == "group:391338")
    assert office["category_ids"]
    assert office["variants"][0]["params"]
    office["category_ids"].append("caller-edit")
    office["variants"][0]["params"][0]["value"] = "caller-edit"
    office["variants"][0]["raw_fields"]["caller-edit"] = ["nested"]
    assert products == before
    assert recommend("workplace audit", products, ["group:286676"], now=NOW) == expected


def test_genuine_workplace_template_edits_leave_siblings_and_later_calls_unchanged(
    products, monkeypatch
):
    path = ROOT / "knowledge/relations.yaml"
    persisted = path.read_bytes()
    data = yaml.safe_load(persisted)
    knowledge_before = deepcopy(data)
    monkeypatch.setattr("search.recommend._load", lambda directory: data)
    cards = recommend("workplace audit", products, ["group:286676"], now=NOW)
    expected = deepcopy(cards)
    assert len(cards) >= 3
    linked = [i for i, card in enumerate(cards) if card["task_templates"]]
    assert len(linked) >= 3
    assert all(cards[i]["task_templates"][0]["id"] == "workplace" for i in linked)
    edited = linked[0]
    cards[edited]["task_templates"][0]["entry_ids"].append("caller-edit")
    assert cards[:edited] + cards[edited + 1 :] == expected[:edited] + expected[edited + 1 :]
    assert recommend("workplace audit", products, ["group:286676"], now=NOW) == expected
    assert data == knowledge_before
    assert path.read_bytes() == persisted


@pytest.mark.parametrize("field", ["category", "provenance"])
def test_synthetic_unavailable_fallback_category_does_not_expose_source(tmp_path, field):
    """Synthetic catalog exercises the uncurated same-category fallback."""
    products = [
        Product(
            f"synthetic:{name}",
            name,
            category_ids=["synthetic-category"],
            available=available,
            variants=[Variant(name, name, f"https://example.org/{name}", available=available)],
        )
        for name, available in [("source", False), ("target", True)]
    ]
    before = deepcopy(products)
    cards = recommend("source", products, ["synthetic:source"], tmp_path, now=NOW)
    expected = deepcopy(cards)
    assert len(cards) == 1
    categories = cards[0]["category"] if field == "category" else cards[0]["provenance"]["category"]
    categories.append("caller-edit")
    assert products == before
    assert recommend("source", products, ["synthetic:source"], tmp_path, now=NOW) == expected


def test_nested_loaded_evidence_is_isolated(products, monkeypatch):
    """Synthetic nested metadata extends genuine evidence without changing its semantics."""
    data = yaml.safe_load((ROOT / "knowledge/relations.yaml").read_text())
    for row in data["entries"]:
        row["audit_metadata"] = {"notes": ["synthetic annotation"]}
    original = deepcopy(data)
    monkeypatch.setattr("search.recommend._load", lambda directory: data)
    cards = recommend("astra linux", products, ["group:121231"], now=NOW)
    expected = deepcopy(cards)
    assert cards
    cards[0]["provenance"]["audit_metadata"]["notes"].append("caller-edit")
    assert data == original
    assert cards[1:] == expected[1:]
    assert recommend("astra linux", products, ["group:121231"], now=NOW) == expected


def test_synthetic_nested_badge_evidence_is_owned_by_each_card(products, monkeypatch):
    """Inject a shared synthetic badge to check the card assembly boundary."""
    badges = [{"conditions": {"notes": ["synthetic badge evidence"]}}]
    before = deepcopy(badges)
    monkeypatch.setattr("search.recommend.load_badges", lambda *args, **kwargs: badges)
    cards = recommend("astra linux", products, ["group:121231"], now=NOW)
    expected = deepcopy(cards)
    assert len(cards) >= 3
    cards[0]["badges"][0]["conditions"]["notes"].append("caller-edit")
    assert badges == before
    assert cards[1:] == expected[1:]
    assert recommend("astra linux", products, ["group:121231"], now=NOW) == expected
