"""Real frozen catalogue witnesses plus explicitly synthetic audit-helper regressions."""

import copy
import importlib.util
import json
import subprocess
import sys

import pytest

from search import project_path
from search.feed import parse_feed
from search.models import Product, Variant

SCRIPT = project_path("scripts/audit_sku_constraints.py")
spec = importlib.util.spec_from_file_location("sku_audit", SCRIPT)
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


@pytest.fixture(scope="module")
def frozen():
    return audit.load_cases()


@pytest.fixture(scope="module")
def real_products():
    return parse_feed(project_path("tests/fixtures/feed_sample.xml"))


def card(product, sku):
    """Synthetic response for testing the metric, never measured rank output."""
    return {
        "product_key": product.product_key,
        "selected_sku": sku,
        "variants": [v.to_dict() for v in product.variants],
        "explanation": "Synthetic helper",
    }


def test_a1_frozen_cases_prove_coverage_and_acceptability(frozen):
    cases, manifest = frozen
    assert len(cases) == manifest["row_count"] == 30
    assert manifest["csv_sha256"] == (
        "9151ebeceda97c4aad0e6a09643c89ff0f8f609ade211de2c5646b2950b7ae8b"
    )
    assert audit.digest(audit.MANIFEST) == (
        "d86e4d834aa737cd2f98cf4c7cb839b0a677728dcbb80f8d5851d6c9ae2fe0b6"
    )
    assert {key for c in cases for key in c["constraints"]} == {
        "version",
        "year",
        "duration_months",
        "users",
        "devices",
        "os",
        "license_type",
    }
    assert len(manifest["mixed_groups"]) >= 3
    for group in manifest["mixed_groups"]:
        variants = manifest["inspection"][group]["variants"]
        key = "version" if group == "group:22268" else "year"
        assert len({v["fields"][key]["value"] for v in variants if key in v["fields"]}) >= 2
    for case in cases:
        group = manifest["inspection"][case["product_key"]]
        assert group["complete_group"]
        assert len(group["variants"]) == group["variant_count"]
        verdicts = {}
        for witness in group["variants"]:
            variant = Variant(**{k: witness[k] for k in ("sku", "name", "url", "params")})
            assert audit.sku_fields(variant) == witness["fields"]
            verdicts[witness["sku"]] = audit.combined(
                audit.match_fields(witness["fields"], case["constraints"])
            )
        assert case["acceptable_skus"] == [s for s, v in verdicts.items() if v == "satisfied"]
        if case["expectation"] == "satisfiable":
            assert case["acceptable_skus"]
        elif case["expectation"] == "unavailable":
            assert set(verdicts.values()) == {"violated"}
        else:
            assert not case["acceptable_skus"] and "unverified" in verdicts.values()


def test_a1_real_fixture_provenance_matches_frozen_full_source(frozen, real_products):
    _, manifest = frozen
    by_key = {p.product_key: p for p in real_products}
    checked = 0
    for key, group in manifest["inspection"].items():
        actual = {v.sku: v for v in by_key[key].variants}
        for witness in group["variants"]:
            if witness["sku"] in actual:
                assert audit.same_source(actual[witness["sku"]], witness)
                # Fixture drops unknown parameters, so raw parameter offsets may shift.
                assert {
                    k: v["value"] for k, v in audit.sku_fields(actual[witness["sku"]]).items()
                } == {k: v["value"] for k, v in witness["fields"].items()}
                checked += 1
    assert checked >= 140  # Genuine fixture rows, not synthetic catalogue data.
    scope = audit.validate_inspection(real_products, manifest)
    assert scope["group:22268"]["complete_frozen_group_verified"]
    assert scope["group:437421"]["complete_frozen_group_verified"]
    assert not scope["group:162090"]["complete_frozen_group_verified"]


def test_a2_wrong_year_fails_even_when_product_relevance_passes(frozen, real_products):
    cases, _ = frozen
    case = next(c for c in cases if c["query"] == "Microsoft Office Excel 2021")
    product = next(p for p in real_products if p.product_key == case["product_key"])
    assert "2021" in product.name and "2019" in product.variants[0].name
    result = audit.audit_case(case, {"results": [card(product, "1550")]}, real_products)
    assert result["product_hit_at_1"] is True
    assert result["selected_sku"] == "1550"
    assert result["status"] == "violated"
    assert result["field_verdicts"] == {"year": "violated"}
    assert result["evidence"]["year"]["value"] == 2019


def test_a2_unknown_real_sku_version_and_licence_fields_are_unverified(frozen, real_products):
    cases, _ = frozen
    product = next(p for p in real_products if p.product_key == "group:22268")
    case = next(c for c in cases if c["constraints"] == {"version": "5.0"})
    # The group is labelled5.0; this support SKU has no explicit primary numeric version.
    result = audit.audit_case(case, {"results": [card(product, "365830")]}, real_products)
    assert result["status"] == "unverified"
    assert result["field_verdicts"] == {"version": "unverified"}
    variant = next(v for v in product.variants if v.sku == "197894")
    assert audit.sku_fields(variant)["license_type"]["value"] is None  # Upgrade != renewal.


@pytest.mark.parametrize("selected", ["missing", "real-but-not-listed"])
def test_a2_synthetic_selected_sku_integrity(selected):
    product = Product(
        "synthetic",
        "Synthetic 2021",
        variants=[
            Variant("real-but-not-listed", "Microsoft Office Excel 2021", "https://example.test/1")
        ],
    )
    case = {
        "id": "synthetic",
        "query": "Synthetic 2021",
        "product_key": "synthetic",
        "constraints": {"year": 2021},
        "acceptable_skus": ["real-but-not-listed"],
        "expectation": "satisfiable",
    }
    response = {"results": [{**card(product, selected), "variants": []}]}
    result = audit.audit_case(case, response, [product])
    assert result["status"] == "violated"
    assert not result["selected_sku_in_card"]


def test_a2_synthetic_incidental_year_and_conflicting_counts_stay_unknown():
    variant = Variant(
        "synthetic",
        "Other tool (compatible with Office 2021)",
        "synthetic",
        params=[{"name": "К-во узлов", "value": str(n), "unit": None} for n in (5, 10)],
    )
    fields = audit.sku_fields(variant)
    assert audit.match_fields(fields, {"year": 2021, "devices": 5}) == {
        "year": "unverified",
        "devices": "unverified",
    }
    assert audit.combined(audit.match_fields({}, {"license_type": "new"})) == "unverified"


def test_a2_changed_real_evidence_cannot_be_certified_from_frozen_id(frozen, real_products):
    cases, manifest = frozen
    product = copy.deepcopy(next(p for p in real_products if p.product_key == "group:22268"))
    case = next(c for c in cases if c["constraints"] == {"version": "5.0"})
    variant = next(v for v in product.variants if v.sku == "410137")
    # Synthetic alteration of a genuine witness: even a still-matching version is new evidence.
    variant.name += " altered"
    result = audit.audit_case(
        case, {"results": [card(product, variant.sku)]}, [product], manifest["inspection"]
    )
    assert result["status"] == "unverified"
    assert result["sku_match_status"] == "unverified"
    assert not result["frozen_source_evidence_verified"]

    def synthetic_search(query, products, **kwargs):
        return {"results": [card(product, variant.sku)]}

    report = audit.run_audit([case], [product], manifest, synthetic_search)
    assert report["selected_sku_counts"] == {
        "satisfied": 0, "violated": 0, "unverified": 1
    }


def test_a1_unavailable_real_group_requires_complete_scope_and_explicit_explanation(
    frozen,
    real_products,
):
    cases, manifest = frozen
    case = next(c for c in cases if c["expectation"] == "unavailable")
    product = next(p for p in real_products if p.product_key == case["product_key"])
    assert len(product.variants) == 6
    response = {"results": [card(product, product.variants[0].sku)]}
    rejected = audit.audit_case(case, response, real_products, manifest["inspection"])
    assert rejected["complete_unavailable_scope_verified"]
    assert rejected["status"] == "violated"
    response["results"][0].update(
        constraint_status={"license_type": "conflict"},
        explanation="Нет подходящей новой лицензии; ограничения не выполнены",
    )
    honest = audit.audit_case(case, response, real_products, manifest["inspection"])
    assert honest["status"] == "satisfied"  # Honest handling, never a selected-SKU match.
    assert honest["sku_match_status"] == "violated"
    assert honest["unavailable_explicitly_marked"]
    partial = copy.deepcopy(product)
    partial.variants = partial.variants[:1]
    assert (
        audit.audit_case(case, response, [partial], manifest["inspection"])["status"]
        == "unverified"
    )


def test_a2_frozen_files_and_case_tampering_rejected(frozen, tmp_path):
    _, manifest = frozen
    for path, sha256 in manifest["frozen_product_corpora"].items():
        assert audit.digest(project_path(path)) == sha256
    corrupted = tmp_path / "cases.csv"
    corrupted.write_text(audit.CASES.read_text().replace("Excel 2021", "Excel 2022"))
    with pytest.raises(ValueError, match="hash changed"):
        audit.load_cases(corrupted)


def test_a1_independent_raw_xml_verification_rejects_partial_source(frozen):
    _, manifest = frozen
    with pytest.raises(ValueError, match="source hash differs"):
        audit.verify_source(project_path("tests/fixtures/feed_sample.xml"), manifest)


def test_a1_raw_xml_verifier_on_real_complete_fixture_group(frozen, real_products):
    _, manifest = frozen
    fixture = project_path("tests/fixtures/feed_sample.xml")
    scoped = copy.deepcopy(manifest)  # Explicit fixture scope, never represented as full source.
    product = next(p for p in real_products if p.product_key == "group:22268")
    scoped["source"]["sha256"] = audit.digest(fixture)
    scoped["source"]["index_metadata"]["variants"] = 2263
    scoped["inspection"] = {
        product.product_key: {
            "variant_count": 42,
            "variants": [v.to_dict() for v in product.variants],
        }
    }
    result = audit.verify_source(fixture, scoped)
    assert result["raw_offers"] == 2263
    assert result["exact_frozen_witnesses"] == 42
    assert result["complete_group_counts"] == {"group:22268": 42}


def test_a1_synthetic_aggregate_rates_keep_three_verdicts_separate(frozen, real_products):
    cases, manifest = frozen
    product = next(p for p in real_products if p.product_key == "group:22268")
    case = next(c for c in cases if c["constraints"] == {"version": "5.0"})
    selections = iter(["410137", "25266", "365830"])

    def synthetic_search(query, products, **kwargs):
        return {"results": [card(product, next(selections))]}

    report = audit.run_audit([case] * 3, real_products, manifest, synthetic_search)
    assert report["counts"] == {"satisfied": 1, "violated": 1, "unverified": 1}
    assert report["rates"] == {k: 1 / 3 for k in report["counts"]}
    assert all(r["product_hit_at_1"] for r in report["cases"])


def test_cli_dependency_error_never_fabricates_metrics(frozen, monkeypatch, tmp_path, capsys):
    def missing_rank(name):
        error = ModuleNotFoundError("Synthetic missing rank")
        error.name = "search.rank"
        raise error

    monkeypatch.setattr(audit.importlib, "import_module", missing_rank)
    with pytest.raises(SystemExit) as error:
        audit.main(["--output", str(tmp_path / "report")])
    assert error.value.code == 2
    assert "no compliance score" in capsys.readouterr().err
    assert not (tmp_path / "report.json").exists()


def test_a1_real_rank_cli_audits_all_frozen_cases_on_genuine_fixture(
    frozen,
    real_products,
    tmp_path,
):
    cases, manifest = frozen
    output = tmp_path / "sku-audit"
    completed = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--feed",
            str(project_path("tests/fixtures/feed_sample.xml")),
            "--output",
            str(output),
        ],
        cwd=project_path("."),
        text=True,
        capture_output=True,
        check=True,
    )
    report = json.loads(output.with_suffix(".json").read_text())
    assert json.loads(completed.stdout)["case_count"] == report["case_count"] == 30
    assert [row["query"] for row in report["cases"]] == [c["query"] for c in cases]
    assert sum(report["counts"].values()) == 30
    assert sum(report["selected_sku_counts"].values()) == 30
    assert sum(report["rates"].values()) == pytest.approx(1)
    assert sum(report["selected_sku_rates"].values()) == pytest.approx(1)
    assert report["csv_sha256"] == manifest["csv_sha256"]
    assert report["rank_module_sha256"] == audit.digest(project_path("src/search/rank.py"))
    assert not report["frozen_evidence_validation"]["group:162090"][
        "complete_frozen_group_verified"
    ]
    assert report["raw_source_verification"] is None  # Fixture is not the complete raw source.
    actual = {p.product_key: {v.sku for v in p.variants} for p in real_products}
    for row in report["cases"]:
        assert row["status"] in {"satisfied", "violated", "unverified"}
        if row.get("selected_sku_in_card", False):
            assert row["selected_sku"] in actual[row["product_key"]]
            product = next(p for p in real_products if p.product_key == row["product_key"])
            variant = next(v for v in product.variants if v.sku == row["selected_sku"])
            assert row["source_sku"]["description_context_only"] == variant.description
        else:
            assert row["status"] == "violated"
    rendered = output.with_suffix(".md").read_text()
    assert "Selected-SKU field matching" in rendered
    assert "does not disprove" in rendered
    assert all(case["id"] in rendered for case in cases)


def test_a1_cli_rejects_wrong_full_source_before_rank_or_report(monkeypatch, tmp_path):
    """Genuine fixture is insufficient full-source evidence; no measurement may run."""
    from search import rank

    def forbidden_measurement(*args, **kwargs):
        pytest.fail("Ranking invoked before source verification")

    monkeypatch.setattr(rank, "search", forbidden_measurement)
    output = tmp_path / "rejected"
    fixture = project_path("tests/fixtures/feed_sample.xml")
    with pytest.raises(ValueError, match="source hash differs"):
        audit.main([
            "--feed", str(fixture), "--verify-source", str(fixture), "--output", str(output)
        ])
    assert not output.with_suffix(".json").exists()
    assert not output.with_suffix(".md").exists()
