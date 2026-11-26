"""Synthetic audit-oracle controls; not full-catalog quality measurements."""

import importlib
import importlib.util
import json
import re
import sys
from copy import deepcopy
from datetime import datetime
from pathlib import Path

import pytest

from search.models import Product, Variant

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "suggestion_audit", ROOT / "scripts/audit_full_suggestion_evidence.py"
)
audit_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit_module)


def synthetic_products():
    return [
        Product(
            product_key=f"synthetic:{kind}:{i}",
            name=f"Nebula {kind} Edition {i}",
            vendor=f"Vendor {i}",
            product_type=kind,
            category_ids=[f"category:{kind}"],
            category_path=[kind],
            picture=f"https://example.test/{kind}/{i}/product.png",
            variants=[
                Variant(
                    sku=f"{kind}:{i}",
                    name=f"SKU {i}",
                    url=f"https://example.test/{kind}/{i}",
                    price=None if i % 2 else 17.0,
                    available=True,
                )
            ],
        )
        for kind in ("софт", "электроника")
        for i in range(12)
    ]


def test_a1_freeze_is_deterministic_stratified_and_independent():
    products = synthetic_products()
    plan = audit_module.freeze(products)
    assert plan == audit_module.freeze(list(reversed(products)))
    assert len(plan["identities"]) == 24
    for kind in ("софт", "электроника"):
        rows = [r for r in plan["identities"] if r["stratum"] == kind]
        assert len(rows) == len({r["vendor"] for r in rows}) == 12
    assert len(plan["probes"]) == 106
    assert {p["mode"] for p in plan["probes"]} >= {
        "full_name",
        "prefix",
        "short_prefix",
        "vendor",
        "missing_layout",
        "missing_typo",
    }


def test_a1_public_entry_point_and_ambiguity_classification():
    products = synthetic_products()
    plan = {
        "probes": [
            {"query": products[-1].name, "mode": "full_name", "target": products[-1].product_key},
            {"query": "Neb", "mode": "short_prefix", "target": "absent-synthetic-target"},
        ]
    }
    observations = audit_module.audit(plan, products)
    assert observations[0]["target_present"]
    assert not observations[0]["issues"]
    assert not observations[1]["target_present"]
    assert not observations[1]["issues"]
    for row in observations:
        assert set(row["actual"]) == {"queries", "categories", "products"}
        assert row["distinct_identities"] == len(row["actual"]["products"])
        assert all(not evidence["issues"] for evidence in row["sku_evidence"])


def test_a2_unknown_prices_and_same_sku_image_evidence():
    products = synthetic_products()
    p = products[1]
    by_key = {r.product_key: r for r in products}
    card = {
        "product_key": p.product_key,
        "name": p.name,
        "url": p.variants[0].url,
        "price": None,
        "picture": p.picture,
    }
    evidence = audit_module.check_card(card, by_key)
    assert evidence["unknown_price"] and not evidence["issues"]
    assert evidence["matching_skus"] == [p.variants[0].sku]
    bad = deepcopy(card)
    bad["price"] = 0
    assert "unknown_price_as_zero" in audit_module.check_card(bad, by_key)["issues"]
    bad = dict(card, url=products[0].variants[0].url, picture=products[0].picture)
    assert (
        "cross_product_or_cross_sku_display_evidence"
        in audit_module.check_card(bad, by_key)["issues"]
    )
    p.variants.append(
        Variant(
            sku="other",
            name="Other",
            url="https://example.test/other",
            price=5,
            picture="https://example.test/other.png",
        )
    )
    bad = dict(card, price=5, picture=p.variants[1].picture)
    assert audit_module.check_card(bad, by_key)["issues"]
    missing = audit_module.check_card(dict(card, product_key="synthetic:missing"), by_key)
    assert missing["issues"] == ["unknown_product"]
    assert missing["unknown_price"]


def test_a2_source_hash_rejects_unverified_input(tmp_path):
    (tmp_path / "feed.xml").write_text("synthetic invalid source")
    with pytest.raises(ValueError, match="Unverified"):
        audit_module.verified_products(tmp_path)


def test_a2_specificity_failures_retain_exact_public_output(monkeypatch):
    products = synthetic_products()
    wrong = products[1]
    result = {
        "queries": [],
        "categories": [],
        "products": [
            {
                "product_key": wrong.product_key,
                "name": wrong.name,
                "url": wrong.variants[0].url,
                "price": None,
                "picture": wrong.picture,
            }
        ],
    }
    monkeypatch.setattr(importlib.import_module("search.suggest"), "suggest", lambda *a: result)
    observations = audit_module.audit(
        {
            "probes": [
                {"mode": "full_name", "query": products[0].name},
                {
                    "mode": "missing_typo",
                    "query": "Synthetic Missing Edtiion",
                    "intended_name": "Synthetic Missing Edition",
                },
            ]
        },
        products,
    )
    assert observations[0]["issues"] == ["specific_full_name_failure"]
    assert observations[1]["issues"] == ["explicit_missing_identity_returned_products_review"]
    assert all(row["actual"] == result for row in observations)


def test_a1_a2_committed_plan_integrity_and_real_strata():
    text = (ROOT / "docs/audits/full-suggestion-evidence.md").read_text()
    payload = text.split("```json\n", 1)[1].split("```", 1)[0]
    sha = audit_module.hashlib.sha256(payload.encode()).hexdigest()
    assert f"Plan SHA-256: `{sha}`" in text
    plan = json.loads(payload)
    assert len({p["product_key"] for p in plan["identities"]}) == 24
    assert plan["source_hashes"]["products.json"] == audit_module.PRODUCTS_SHA
    assert {p["stratum"] for p in plan["identities"]} == {"софт", "электроника"}
    # Evidence is committed, so acceptance remains reviewable without ignored full data.
    observations = json.loads(text.split("```json\n")[3].split("```", 1)[0])
    assert [row["probe"] for row in observations] == plan["probes"]
    assert all(not row["issues"] for row in observations)
    assert all(
        not e["issues"] and e["matching_skus"] for row in observations for e in row["sku_evidence"]
    )
    assert any(e["unknown_price"] for row in observations for e in row["sku_evidence"])


def assert_current_prose(current, summary):
    """Check evidence claims without treating timestamp/hash digits as card counts."""
    assert not re.search(r"\b497 cards\b|\b133 null prices\b", current)
    assert "No new actionable defect" not in current
    cards = summary["product_cards"]
    nulls = summary["unknown_prices"]
    probe_issues = sum(len(row["issues"]) for row in summary["probe_issues"])
    card_issues = sum(len(row["issues"]) for row in summary["card_issues"])
    assert f"{cards} displayed cards, {nulls} null prices" in current
    assert f"{probe_issues} probe issues, {card_issues} card issues" in current
    if probe_issues or card_issues:
        assert "Current checks found issues" in current
        assert "No automated audit issues" not in current
    elif not cards:
        assert "cannot establish card correctness" in current
        assert "No automated audit issues" not in current
    else:
        assert "No automated audit issues" in current
        assert "Manual specificity review has not been performed" in current


@pytest.mark.parametrize(
    "observed_at",
    ["2026-11-26T14:29:08.154977+00:00", "2026-11-26T14:29:08.497133+00:00"],
)
@pytest.mark.parametrize("case", ["empty", "wrong", "valid", "mixed", "null", "no_probes"])
def test_a1_a2_main_reports_current_evidence_and_preserves_archive(
    case, observed_at, tmp_path, monkeypatch, capsys
):
    """Synthetic CLI controls; the full-source verifier remains tested separately."""
    class FixedDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime.fromisoformat(observed_at).astimezone(tz)

    monkeypatch.setattr(audit_module, "datetime", FixedDatetime)
    products = synthetic_products()
    plan = audit_module.freeze(products)
    if case == "no_probes":
        plan["probes"] = []
    payload = audit_module.encoded(plan)
    sha = audit_module.hashlib.sha256(payload.encode()).hexdigest()
    # Preserve genuine original observation bytes and provenance through multiple reruns.
    archive = (ROOT / "docs/audits/full-suggestion-evidence.md").read_text()
    archive = archive.split("\n## Current run", 1)[0]
    original_payload = archive.split("```json\n", 1)[1].split("```", 1)[0]
    original_sha = audit_module.hashlib.sha256(original_payload.encode()).hexdigest()
    archive = archive.replace(original_payload, payload, 1).replace(original_sha, sha)
    report = tmp_path / "report.md"
    report.write_text(archive)
    monkeypatch.setattr(audit_module, "REPORT", report)
    monkeypatch.setattr(audit_module, "revision", lambda: "synthetic-revision")
    monkeypatch.setattr(sys, "argv", ["audit", "run", "--source", "synthetic-source"])
    loaded = [] if case == "empty" else products
    monkeypatch.setattr(audit_module, "verified_products", lambda source: loaded)

    def controlled_suggest(query, catalog):
        if case == "no_probes":
            pytest.fail("No suggestion calls expected")
        if case == "empty":
            return {"queries": [], "categories": [], "products": []}
        probe = next(p for p in plan["probes"] if p["query"] == query)
        p = next((p for p in catalog if p.name == query), catalog[0])
        cards = []
        if probe["mode"] == "full_name":
            cards = [
                {
                    "product_key": p.product_key,
                    "name": p.name,
                    "url": p.variants[0].url,
                    "price": p.variants[0].price,
                    "picture": p.picture,
                }
            ]
            if case == "wrong" or (case == "mixed" and p.variants[0].price is None):
                cards[0]["product_key"] = "synthetic:nonexistent"
        return {"queries": [], "categories": [], "products": cards}

    if case not in {"null", "empty"}:
        monkeypatch.setattr(
            importlib.import_module("search.suggest"), "suggest", controlled_suggest
        )
    elif case == "null":
        # Exercise real public suggestions with an all-null-price synthetic catalogue.
        for p in products:
            p.variants[0].price = None
    for _ in range(2):
        audit_module.main()
        summary = json.loads(capsys.readouterr().out)
        text = report.read_text()
        assert text.split("\n## Current run", 1)[0] == archive
        assert report.read_bytes().split(b"\n## Current run", 1)[0] == archive.encode()
        assert text.count("\n## Current run") == 1
        current = text.split("\n## Current run", 1)[1]
        blocks = current.split("```json\n")
        assert json.loads(blocks[1].split("```", 1)[0]) == summary
        observations = json.loads(blocks[2].split("```", 1)[0])
        assert summary == audit_module.summarize(plan, observations)
        assert f"Observed at: `{observed_at}`" in current
        assert_current_prose(current, summary)
        assert "synthetic-revision" in current and "synthetic-source" in current
        cards = summary["product_cards"]
        nulls = summary["unknown_prices"]
        probe_issues = sum(len(row["issues"]) for row in summary["probe_issues"])
        card_issues = sum(len(row["issues"]) for row in summary["card_issues"])
        if case == "empty":
            assert (cards, nulls, probe_issues, card_issues) == (0, 0, 24, 0)
        elif case == "wrong":
            assert (cards, nulls, probe_issues, card_issues) == (24, 12, 24, 24)
        elif case == "mixed":
            assert (cards, nulls, probe_issues, card_issues) == (24, 12, 12, 12)
        elif case == "valid":
            assert (cards, nulls, probe_issues, card_issues) == (24, 12, 0, 0)
        elif case == "null":
            assert cards > 0 and nulls == cards
            assert probe_issues == card_issues == 0
        else:
            assert (cards, nulls, probe_issues, card_issues) == (0, 0, 0, 0)
        # Negative controls exercise the same oracle used above on genuine CLI output.
        for stale in (
            "All 497 cards have distinct identity within their response.",
            "Including the 133 null prices.",
            "No new actionable defect was identified in this sample.",
        ):
            with pytest.raises(AssertionError):
                assert_current_prose(current + "\n" + stale, summary)
        if probe_issues or card_issues or not cards:
            with pytest.raises(AssertionError):
                assert_current_prose(current + "\nNo automated audit issues.", summary)
