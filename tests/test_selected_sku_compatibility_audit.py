"""T-1246: genuine API selections and explicitly synthetic certificate controls."""

import importlib.util
import json
from datetime import date
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from search.api import create_app
from search.models import Product, Variant

ROOT = Path(__file__).resolve().parents[1]
DIRECTORY = ROOT / "docs/audits/selected-sku-compatibility"
SPEC = importlib.util.spec_from_file_location("selected_sku_audit", DIRECTORY / "replay.py")
audit = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(audit)
TODAY = date(2026, 11, 26)


@pytest.fixture(scope="module")
def observed():
    return audit.observe()


def test_a1_actual_api_cases_have_selected_skus_and_honest_scopes(observed):
    cases = observed["cases"]
    assert len(cases) >= 8
    assert len({c["relation_record"]["id"] for c in cases}) >= 8
    assert {c["relation_record"]["id"] for c in cases} == {
        r["id"] for r in observed["inventory"]["records"]
    }
    for case in cases:
        row = case["relation_record"]
        assert case["source_sku"] and case["target_sku"]
        for side in ("source", "target"):
            variant = case[f"{side}_sku"]
            assert variant["product_key"] == row[side]
            assert variant["sku"] and variant["name"] and variant["url"]
            assert isinstance(variant["params"], list)  # Retain repeats and units.
        assert case["verdict"] == "unknown"
        assert case["emitted"]["compatibility_badge_eligible"] is False
        with pytest.raises(AssertionError, match="functional complement"):
            audit.assert_supported({**case, "verdict": "verified"}, TODAY)
    csp = [c for c in cases if c["relation_record"]["id"] == "csp_token"]
    assert {c["constraints"]["version"] for c in csp} == {"4.0", "5.0"}
    assert len({c["source_sku"]["sku"] for c in csp}) == 2


def test_a2_dated_saved_report_has_checkable_hashes_and_exact_replay():
    report = json.loads((DIRECTORY / "observations.json").read_text())
    assert date.fromisoformat(report["observed_at"][:10]) == TODAY
    assert len(report["snapshot_commit"]) == 40
    assert report["command"] == audit.COMMAND
    for filename in ("tests/fixtures/feed_sample.xml", "tests/fixtures/feed_provenance.json",
                     "knowledge/relations.yaml"):
        assert report["source_hashes"][filename] == audit.digest(ROOT / filename)
    provenance = json.loads((ROOT / "tests/fixtures/feed_provenance.json").read_text())
    assert report["full_feed_sha256_from_fixture_provenance"] == provenance["source_sha256"]
    assert report["summary"] == {"unknown": 12}
    assert len(report["cases"]) >= 8
    for case in report["cases"]:
        assert audit.assess(case["relation_record"], case["source_sku"], case["target_sku"],
                            TODAY)["verdict"] == case["verdict"]


@pytest.fixture
def synthetic(tmp_path):
    """No genuine matrix exists locally; example.org is behavior-only test evidence."""
    def variant(sku, version, price):
        return Variant(
            sku, f"Synthetic Scope Host версия {version}", f"https://example.org/{sku}",
            price=price, available=True,
            params=[{"name": p, "value": v, "unit": None} for p, v in (
                ("Версия", version), ("ОС", "Linux"),
                ("Редакция", "Business"), ("Архитектура", "x86_64"),
            )],
        )

    source = Product(
        "synthetic:scope-source", "Synthetic Scope Host", available=True,
        variants=[variant("synthetic:src1", "1.0", 10),
                  variant("synthetic:src2", "2.0", 20)],
    )
    target = Product(
        "synthetic:scope-target", "Synthetic Scope Agent", available=True,
        variants=[variant("synthetic:dst", "7.0", 30)],
    )
    row = {
        "id": "synthetic:exact-matrix",
        "source": source.product_key, "target": target.product_key,
        "type": "compatible_with", "direction": "source_to_target",
        "reason": "Synthetic matrix control, not real compatibility.",
        "caveat": "Synthetic exact configuration only; never a vendor claim.",
        "source_url": "https://example.org/synthetic-evidence",
        "verified_on": "2026-11-26", "valid_until": "2099-01-01",
        "verified_by": "T-1246 explicitly synthetic control",
        "matrix_url": "https://example.org/synthetic-matrix",
        "evidence_status": "verified_matrix", "compatibility_badge_eligible": True,
    }
    for prefix, product in (("source", source), ("target", target)):
        row[f"{prefix}_sku"] = product.variants[0].sku
        for axis, param in audit.AXES.items():
            row[f"{prefix}_{axis}"] = next(
                p["value"] for p in product.variants[0].params if p["name"] == param
            )
    return [source, target], row, tmp_path


def api_response(products, row, directory, query):
    (directory / "relations.yaml").write_text(yaml.safe_dump({"entries": [row]}))
    with TestClient(create_app(products=products, knowledge_dir=directory)) as client:
        response = client.get("/search", params={"q": query})
        assert response.status_code == 200
        return response.json()


def source_selection(payload, key):
    card = next(c for c in payload["results"] if c["product_key"] == key)
    assert card["relevant"], "synthetic source must be a genuine identity match"
    return audit.selected(card)


def test_a2_synthetic_positive_matrix_is_checked_through_api(synthetic):
    products, row, directory = synthetic
    payload = api_response(products, row, directory, "Synthetic Scope Host версия 1.0")
    card, = payload["recommendations"]
    source = source_selection(payload, row["source"])
    assert source["sku"] == row["source_sku"]
    verdict = audit.assert_honest_emission(card, row, source, TODAY)
    assert verdict["verdict"] == "verified"
    assert any("совместим" in b["label"].casefold() for b in card["badges"])


@pytest.mark.parametrize("defect", [
    "reverse-endpoints", "reverse-direction", "changed-version", "changed-platform",
    "missing-version", "missing-platform", "missing-edition", "missing-architecture",
    "missing-matrix", "missing-date", "empty-params", "contradictory-platform",
    "unsupported-users-scope", "unsupported-kernel-scope",
])
def test_a2_oracle_rejects_falsely_verified_mutations(synthetic, defect):
    products, row, _ = synthetic
    source = {"product_key": products[0].product_key, **products[0].variants[0].to_dict()}
    target = {"product_key": products[1].product_key, **products[1].variants[0].to_dict()}
    case = {"relation_record": row, "source_sku": source, "target_sku": target,
            "verdict": "verified"}
    audit.assert_supported(case, TODAY)  # Non-vacuous positive control first.
    if defect == "reverse-endpoints":
        row["source"], row["target"] = row["target"], row["source"]
    elif defect == "reverse-direction":
        row["direction"] = "target_to_source"
    elif defect in {"changed-version", "changed-platform"}:
        parameter = audit.AXES[defect.removeprefix("changed-")]
        next(p for p in target["params"] if p["name"] == parameter)["value"] = "unsupported"
    elif defect == "missing-matrix":
        row.pop("matrix_url")
    elif defect == "missing-date":
        row.pop("verified_on")
    elif defect == "empty-params":
        target["params"] = []
    elif defect == "contradictory-platform":
        target["params"].append({"name": "ОС", "value": "Windows", "unit": None})
    elif defect.startswith("unsupported-"):
        row["target_" + defect.split("-")[1]] = "50"
    else:
        row.pop("target_" + defect.removeprefix("missing-"))
    assert audit.assess(row, source, target, TODAY)["verdict"] != "verified"
    with pytest.raises(AssertionError):
        audit.assert_supported(case, TODAY)


@pytest.mark.parametrize("defect", ["reversed", "platform", "version", "missing-matrix"])
def test_a2_api_suppresses_invalid_synthetic_certificate(synthetic, defect):
    products, row, directory = synthetic
    if defect == "reversed":
        row["source"], row["target"] = row["target"], row["source"]
    elif defect == "missing-matrix":
        row.pop("matrix_url")
    else:
        parameter = audit.AXES[defect]
        next(p for p in products[1].variants[0].params if p["name"] == parameter)["value"] = (
            "unsupported"
        )
    payload = api_response(products, row, directory, "Synthetic Scope Host версия 1.0")
    assert payload["recommendations"] == []


def test_a2_changed_source_selection_cannot_reuse_other_sku_matrix(synthetic):
    products, row, directory = synthetic
    payload = api_response(products, row, directory, "Synthetic Scope Host версия 2.0")
    source = source_selection(payload, row["source"])
    assert source["sku"] == "synthetic:src2"
    for card in payload["recommendations"]:
        audit.assert_honest_emission(card, row, source, TODAY)


def test_a2_empty_or_missing_observation_is_unavailable(synthetic):
    products, row, _ = synthetic
    target = {"product_key": products[1].product_key, **products[1].variants[0].to_dict()}
    assert audit.assess(row, None, target, TODAY)["verdict"] == "unknown"
    case = {"relation_record": row, "source_sku": None, "target_sku": target,
            "verdict": "verified"}
    with pytest.raises(AssertionError, match="unavailable"):
        audit.assert_supported(case, TODAY)
    assert audit.assess(row, None, None, TODAY)["verdict"] == "unknown"
    assert audit.summarize([]) is None
    assert audit.summarize([{"verdict": "unknown"}]) == {"unknown": 1}
