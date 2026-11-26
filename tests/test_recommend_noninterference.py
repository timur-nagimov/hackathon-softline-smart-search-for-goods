"""Public recommendation audit with genuine feed data and synthetic controls."""

from copy import deepcopy
from datetime import UTC, datetime
from pathlib import Path

import pytest
import yaml

from search.feed import parse_feed
from search.models import Product, Variant
from search.recommend import recommend

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 11, 26, 12, tzinfo=UTC)


@pytest.fixture
def products():
    """Fresh genuine fixture products; no generated catalogue or measured quality."""
    return parse_feed(ROOT / "tests/fixtures/feed_sample.xml")


def assert_real_cards(cards, products, matched):
    catalog = {p.product_key: p for p in products}
    keys = [card["product_key"] for card in cards]
    assert len(keys) == len(set(keys))
    assert not set(keys) & set(matched)
    for card in cards:
        product = catalog[card["product_key"]]
        selected = next(v for v in product.variants if v.sku == card["selected_sku"])
        assert card["url"] == selected.url
        assert card["variants"] == [v.to_dict() for v in product.variants]
        assert card["category_ids"] == product.category_ids
        row = card["provenance"]
        assert card["source"] == row["source_url"]
        assert card["date"] == row["verified_on"]
        assert card["reason"] == row["reason"]
        assert card["reason"] and card["reason"] in card["explanation"]
        assert card["caveat"] and card["caveat"] in card["explanation"]


def test_genuine_interleaved_calls_preserve_catalog_and_previous_results(products):
    before = deepcopy(products)
    matched = ["group:121231", "group:121231"]
    astra = recommend("astra linux", products, matched, now=NOW)
    snapshot = deepcopy(astra)
    assert len(astra) >= 3
    for keys in (["group:391338"], ["group:173614"], [], matched):
        cards = recommend("unrelated audit query", products, keys, now=NOW)
        assert_real_cards(cards, products, keys)
        assert products == before
        assert astra == snapshot
    assert recommend("astra linux", products, matched, now=NOW) == snapshot
    assert matched == ["group:121231", "group:121231"]


def test_genuine_duplicate_sources_keep_one_coherent_provenance_per_target(products):
    data = yaml.safe_load((ROOT / "knowledge/relations.yaml").read_text())
    keys = ["group:121231", "group:121231", "group:391338"]
    cards = recommend("audit mixed sources", products, keys, now=NOW)
    assert {"group:344604", "group:222227"} <= {c["product_key"] for c in cards}
    assert_real_cards(cards, products, keys)
    for card in cards:
        eligible = [
            row for row in data["entries"]
            if row["source"] in keys and row["target"] == card["product_key"]
        ]
        assert card["provenance"] in eligible
        assert card["relation"] == card["provenance"]["type"]
    assert recommend("audit mixed sources", products, list(reversed(keys)), now=NOW) == cards


@pytest.mark.parametrize("mutation", ["categories", "variant_params", "templates"])
def test_genuine_returned_card_edits_do_not_change_catalog_or_later_calls(products, mutation):
    before = deepcopy(products)
    cards = recommend("workplace audit", products, ["group:286676"], now=NOW)
    expected = deepcopy(cards)
    card = next(c for c in cards if c["task_templates"] and c["variants"][0]["params"])
    if mutation == "categories":
        card["category_ids"].append("synthetic:caller-edit")
    elif mutation == "variant_params":
        card["variants"][0]["params"][0]["value"] = "synthetic:caller-edit"
    else:
        card["task_templates"][0]["entry_ids"].append("synthetic:caller-edit")
    assert products == before
    assert recommend("workplace audit", products, ["group:286676"], now=NOW) == expected


@pytest.fixture
def synthetic_matrix(tmp_path):
    """Synthetic certificate-shaped control; never real compatibility evidence."""
    products = []
    for side, version in (("source", "1"), ("target", "2")):
        params = [
            {"name": name, "value": value, "unit": None}
            for name, value in (
                ("Версия", version), ("ОС", "Linux"),
                ("Редакция", "Audit"), ("Архитектура", "x86_64"),
            )
        ]
        products.append(Product(
            f"synthetic:{side}", f"Synthetic {side}", available=True,
            variants=[Variant(side, side, f"https://example.org/{side}", params=params)],
        ))
    row = {
        "id": "synthetic:directed-matrix",
        "source": products[0].product_key, "target": products[1].product_key,
        "type": "compatible_with", "direction": "source_to_target",
        "reason": "Synthetic directed configuration control", "caveat": "Synthetic only",
        "source_url": "https://example.org/evidence", "verified_on": "2026-11-26",
        "verified_by": "synthetic audit", "evidence_status": "verified_matrix",
        "compatibility_badge_eligible": True, "matrix_url": "https://example.org/matrix",
        "valid_until": "2026-12-01",
    }
    for side, version in (("source", "1"), ("target", "2")):
        row.update({
            f"{side}_sku": side, f"{side}_version": version,
            f"{side}_platform": "Linux", f"{side}_edition": "Audit",
            f"{side}_architecture": "x86_64",
        })
    return products, row, tmp_path


def test_genuine_sibling_cards_have_independent_template_evidence(products):
    cards = recommend("workplace audit", products, ["group:286676"], now=NOW)
    siblings = [c for c in cards if any(t["id"] == "workplace" for t in c["task_templates"])]
    assert len(siblings) >= 2
    before = deepcopy(siblings[1:])
    siblings[0]["task_templates"][0]["entry_ids"].append("synthetic:caller-edit")
    assert siblings[1:] == before


def test_synthetic_valid_directed_matrix_does_not_create_inverse(synthetic_matrix):
    products, row, directory = synthetic_matrix
    path = directory / "relations.yaml"
    path.write_text(yaml.safe_dump({"entries": [row]}))
    before = deepcopy(products)
    forward = recommend(
        "audit", products, [products[0].product_key], directory, now=NOW,
        selected_sources={products[0].product_key: "source"},
    )
    assert len(forward) == 1
    assert_real_cards(forward, products, [products[0].product_key])
    assert forward[0]["compatibility_badge_eligible"] is True
    assert forward[0]["badges"][0]["source"] == row["matrix_url"]
    assert recommend(
        "audit", products, [products[1].product_key], directory, now=NOW,
        selected_sources={products[1].product_key: "target"},
    ) == []
    assert recommend(
        "audit", products, [products[0].product_key], directory, now=NOW,
        selected_sources={products[0].product_key: "source"},
    ) == forward
    # Swapping identities alone cannot transfer a certificate's SKU bindings.
    reversed_row = {**row, "source": row["target"], "target": row["source"]}
    path.write_text(yaml.safe_dump({"entries": [reversed_row]}))
    assert recommend(
        "audit", products, [products[1].product_key], directory, now=NOW,
        selected_sources={products[1].product_key: "target"},
    ) == []
    assert products == before


def test_synthetic_duplicate_evidence_does_not_hide_valid_source(synthetic_matrix):
    products, matrix, directory = synthetic_matrix
    valid = {
        **matrix, "id": "synthetic:task", "type": "complements",
        "evidence_status": "task_template", "compatibility_badge_eligible": False,
        "source_url": "https://example.org/task", "reason": "Synthetic task reason",
    }
    invalid = {**matrix, "verified_on": "2099-01-01"}
    (directory / "relations.yaml").write_text(yaml.safe_dump({
        "entries": [invalid, valid, deepcopy(valid), matrix],
    }))
    keys = [products[0].product_key] * 3
    cards = recommend("audit", products, keys, directory, now=NOW)
    assert len(cards) == 1
    assert_real_cards(cards, products, keys)
    assert cards[0]["provenance"] == valid
    assert cards[0]["relation"] == "complements"
    assert cards[0]["compatibility_badge_eligible"] is False
    assert cards[0]["badges"] == []
