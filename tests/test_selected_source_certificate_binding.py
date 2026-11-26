"""Selected-source binding controls; example.org matrices are explicitly synthetic."""

from copy import deepcopy
from datetime import UTC, datetime

import pytest
import yaml
from fastapi.testclient import TestClient

from search.api import create_app
from search.models import Product, Variant
from search.recommend import recommend

NOW = datetime(2026, 11, 26, tzinfo=UTC)
AXES = {"version": "Версия", "platform": "ОС", "edition": "Редакция",
        "architecture": "Архитектура"}


@pytest.fixture
def synthetic(tmp_path):
    def variant(sku, version, price):
        return Variant(
            sku, f"Neutral Quill Host версия {version}", f"https://example.org/{sku}",
            price=price, available=True,
            params=[{"name": name, "value": value, "unit": None} for name, value in (
                ("Версия", version), ("ОС", "Linux"), ("Редакция", "Business"),
                ("Архитектура", "x86_64"),
            )],
        )

    products = [
        Product("synthetic:host", "Neutral Quill Host", available=True,
                variants=[variant("src1", "1.0", 10), variant("src2", "2.0", 20)]),
        Product("synthetic:agent", "Neutral Quill Agent", available=True,
                variants=[variant("dst", "7.0", 30)]),
    ]
    row = {
        "id": "synthetic:exact-matrix", "source": products[0].product_key,
        "target": products[1].product_key, "type": "compatible_with",
        "direction": "source_to_target", "reason": "Synthetic matrix behavior control.",
        "caveat": "Synthetic configuration only; no vendor certification asserted.",
        "source_url": "https://example.org/synthetic-evidence", "verified_on": "2026-11-26",
        "valid_until": "2099-01-01", "verified_by": "T1253 synthetic control",
        "matrix_url": "https://example.org/synthetic-matrix", "evidence_status": "verified_matrix",
        "compatibility_badge_eligible": True,
    }
    for side, product in zip(("source", "target"), products, strict=True):
        row[f"{side}_sku"] = product.variants[0].sku
        for axis, parameter in AXES.items():
            row[f"{side}_{axis}"] = next(
                p["value"] for p in product.variants[0].params if p["name"] == parameter
            )
    return products, row, tmp_path


def write(synthetic):
    products, row, directory = synthetic
    (directory / "relations.yaml").write_text(yaml.safe_dump({"entries": [row]}))
    return products, row, directory


def related(synthetic, bindings):
    products, row, directory = write(synthetic)
    return recommend("Neutral Quill Host", products, [row["source"]], directory,
                     now=NOW, selected_sources=bindings)


@pytest.mark.parametrize("name", ["Neutral Quill Host", "Novel Cedar Engine"])
def test_a1_api_uses_actual_selected_source_in_interleaved_requests(synthetic, name):
    products, row, directory = write(synthetic)
    products[0].name = name
    for variant in products[0].variants:
        variant.name = variant.name.replace("Neutral Quill Host", name)
    with TestClient(create_app(products=products, knowledge_dir=directory)) as client:
        for version, sku in [("1.0", "src1"), ("2.0", "src2"), ("1.0", "src1")]:
            response = client.get("/search", params={"q": f"{name} версия {version}"})
            assert response.status_code == 200
            payload = response.json()
            source = next(c for c in payload["results"] if c["product_key"] == row["source"])
            assert source["relevant"] and source["selected_sku"] == sku
            assert source["url"] == f"https://example.org/{sku}"
            if sku == "src2":
                assert payload["recommendations"] == []
            else:
                (card,) = payload["recommendations"]
                assert card["selected_sku"] == "dst"
                assert card["compatibility_badge_eligible"] is True
                assert card["badges"][0]["conditions"]["source_sku"] == sku
                assert card["badges"][0]["conditions"]["target_sku"] == card["selected_sku"]


def test_a2_omitted_binding_cannot_certify_even_single_source_sku(synthetic):
    products, row, directory = write(synthetic)
    products[0].variants.pop()
    assert recommend("Neutral Quill Host", products, [row["source"]], directory, now=NOW) == []


@pytest.mark.parametrize("binding", [None, {}, {"synthetic:host": None},
                                    {"synthetic:host": "unknown"}, {"synthetic:host": "dst"},
                                    {"synthetic:other": "src1"}, {"synthetic:host": "src2"}])
def test_a2_missing_cross_product_or_wrong_selection_cannot_certify(synthetic, binding):
    assert related(synthetic, binding) == []


def test_a1_explicit_source_and_emitted_target_match_matrix(synthetic):
    products, row, _ = synthetic
    (card,) = related(synthetic, {row["source"]: "src1"})
    assert card["relation"] == "compatible_with"
    assert (card["selected_sku"], card["price"], card["url"]) == (
        "dst", 30, products[1].variants[0].url,
    )
    assert card["source"] == row["source_url"] and card["date"] == row["verified_on"]
    assert card["provenance"] == row


@pytest.mark.parametrize("side", ["source", "target"])
@pytest.mark.parametrize("axis", list(AXES))
@pytest.mark.parametrize("defect", ["missing", "changed", "contradictory"])
def test_a1_both_selected_skus_require_exact_scope(synthetic, side, axis, defect):
    products, row, _ = synthetic
    variant = products[side == "target"].variants[0]
    parameter = next(p for p in variant.params if p["name"] == AXES[axis])
    if defect == "missing":
        variant.params.remove(parameter)
    elif defect == "changed":
        parameter["value"] = "unsupported"
    else:
        variant.params.append({**parameter, "value": "unsupported"})
    assert related(synthetic, {row["source"]: "src1"}) == []


def test_a1_matrix_cannot_replace_actual_target_selection(synthetic):
    products, row, _ = synthetic
    other = deepcopy(products[1].variants[0])
    other.sku, other.price = "other-target", 1
    products[1].variants.append(other)
    assert related(synthetic, {row["source"]: "src1"}) == []


def test_a2_bindings_and_certificate_containers_are_request_local(synthetic):
    products, row, _ = synthetic
    before = deepcopy(products)
    bindings = {row["source"]: "src1"}
    expected = related(synthetic, bindings)
    assert len(expected) == 1
    cards = related(synthetic, bindings)
    bindings[row["source"]] = "src2"
    cards[0]["badges"][0]["conditions"]["source_version"] = "caller edit"
    cards[0]["provenance"]["source_sku"] = "caller edit"
    cards[0]["variants"][0]["params"][0]["value"] = "caller edit"
    assert related(synthetic, bindings) == []
    assert related(synthetic, {row["source"]: "src1"}) == expected
    assert products == before


@pytest.mark.parametrize("query,key", [("astra linux", "group:121231"),
                                       ("microsoft office", "group:391338")])
def test_a2_genuine_relations_keep_own_selected_commercial_evidence(products, query, key):
    before = deepcopy(products)
    original = recommend(query, products, [key], now=NOW)
    assert original
    bound = recommend(query, products, [key], now=NOW, selected_sources={key: "unknown"})
    assert bound == original
    by_key = {p.product_key: p for p in products}
    for card in bound:
        variant = next(v for v in by_key[card["product_key"]].variants
                       if v.sku == card["selected_sku"])
        assert (card["price"], card["url"]) == (variant.price, variant.url)
        assert card["date"] == card["provenance"]["verified_on"]
        assert card["source"] == card["provenance"]["source_url"]
        assert card["relation"] in {"complements", "alternative"}
        assert card["compatibility_badge_eligible"] is False
    assert products == before
