"""Real serialized evidence plus explicitly synthetic report mutations; no measurements."""

import copy
import hashlib
import json
import math
import os
import subprocess
import sys

import pytest

from search import project_path
from search.compare_reports import compare_reports, main, render_comparison
from search.metrics import METRICS, evaluate


@pytest.fixture
def report():
    return json.loads(project_path("reports/metrics.json").read_text())


def sign(report):
    report["quality_sha256"] = hashlib.sha256(json.dumps(
        report["quality"], sort_keys=True, ensure_ascii=False, allow_nan=False
    ).encode()).hexdigest()
    return report


def system(report, dataset="v1", split="test", name="engine"):
    return report["quality"]["datasets"][dataset]["splits"][split]["systems"][name]


def synthetic_scores(report, value, *, dataset="v1", split="test"):
    """Change synthetic per-query scores and derive current aggregates from them."""
    measured = system(report, dataset, split)
    for metric in METRICS:
        for record in measured["per_query"].values():
            if record[metric] is not None:
                record[metric] = value
        values = [r[metric] for r in measured["per_query"].values() if r[metric] is not None]
        measured["aggregate"][metric] = math.fsum(values) / len(values) if values else None
    return sign(report)


def synthetic_missing_website(report):
    """An explicit missing-evidence scenario, independent of genuine captures."""
    block = report["quality"]["datasets"]["v1"]["splits"]["test"]
    block["systems"]["website"] = evaluate(block["cases"], {})
    for case in block["cases"]:
        case["systems"]["website"] = {
            "results": None, "predicted_intent": None, "relevant_count": None,
            "understanding": None, "failures": [],
        }
    return sign(report)


def test_genuine_self_comparison_preserves_denominators_and_inputs(report):
    original = copy.deepcopy(report)
    result = compare_reports(report, report)
    assert result["schema_version"] == 1
    assert result["status"] == "comparable", result["reasons"]
    assert result["headline"] == "v1/test" and result["headline_available"]
    for dataset_name, dataset in result["datasets"].items():
        for split, block in dataset.items():
            original_block = report["quality"]["datasets"][dataset_name]["splits"][split]
            assert block["population"] == original_block["population"]
            for system_name, metrics in block["systems"].items():
                for key, metric in metrics.items():
                    assert metric["denominator_before"] == metric["denominator_after"]
                    expected = 0 if metric["denominator_before"] else None
                    assert metric["delta"] == expected
                    actual = original_block["systems"][system_name]["aggregate"][key]
                    assert metric["before"] == metric["after"] == actual
                    assert metric["status"] == ("measured" if actual is not None
                                                else "unavailable")
    text = render_comparison(result)
    for dataset_name in ("v1", "challenge"):
        n = result["datasets"][dataset_name]["test"]["population"]
        assert f"{dataset_name}/test ({n} queries)" in text
    assert "+0.000000" in text
    assert "no website superiority is inferred" in text
    assert report == original
    result["provenance"]["before"]["artifacts"].clear()
    result["latency"]["before"].clear()
    assert report == original


def test_real_cli_one_shot_preserves_file_hash(tmp_path):
    path = project_path("reports/metrics.json")
    before = hashlib.sha256(path.read_bytes()).hexdigest()
    output = tmp_path / "comparison.md"
    process = subprocess.run(
        [sys.executable, "-m", "search.compare_reports", str(path), str(path),
         "--output", str(output)], capture_output=True, text=True, check=False,
    )
    assert process.returncode == 0, process.stderr
    assert "Status: comparable" in output.read_text()
    assert f"before report file SHA256: `{before}`" in output.read_text()
    assert hashlib.sha256(path.read_bytes()).hexdigest() == before


@pytest.mark.parametrize("change", ["csv", "manifest", "population", "split_counts", "query",
                                   "label", "catalogue", "products", "cohort", "definitions",
                                   "metric_implementation", "dataset", "split"])
def test_valid_digest_cannot_mask_changed_provenance(report, change):
    after = copy.deepcopy(report)
    quality = after["quality"]
    dataset = quality["datasets"]["v1"]
    block = dataset["splits"]["test"]
    if change in {"csv", "manifest"}:
        dataset[change + "_sha256"] = "f" * 64
    elif change == "population":
        dataset["population"] += 1
    elif change == "split_counts":
        dataset["split_counts"]["test"] += 1
    elif change in {"query", "label", "cohort"}:
        field = {"query": "query", "label": "expected_product_keys", "cohort": "query_id"}[change]
        block["cases"][0][field] += " changed"
    elif change == "catalogue":
        quality["catalogue"]["source_sha256"] = "f" * 64
    elif change in {"products", "metric_implementation"}:
        suffix = "products.json" if change == "products" else "src/search/metrics.py"
        key = next(k for k in quality["artifacts"] if k.endswith(suffix))
        quality["artifacts"][key]["sha256"] = "f" * 64
    elif change == "definitions":
        system(after)["definitions"]["recall_at_4"] = "different metric"
    elif change == "dataset":
        del quality["datasets"]["v1"]
    else:
        del dataset["splits"]["test"]
    result = compare_reports(report, sign(after))
    assert result["status"] == "incomparable"
    assert result["reasons"] and result["datasets"] == {}
    assert "No quality deltas" in render_comparison(result)


def test_synthetic_improved_worse_and_challenge_are_separate(report):
    before = synthetic_scores(copy.deepcopy(report), 0.5)
    improved = synthetic_scores(copy.deepcopy(before), 0.75)
    worse = synthetic_scores(copy.deepcopy(before), 0.25)
    synthetic_scores(worse, 1.0, dataset="challenge")
    for after, delta in ((improved, 0.25), (worse, -0.25)):
        result = compare_reports(before, after)
        assert result["status"] == "comparable", result["reasons"]
        assert result["headline"] == "v1/test"
        for metric in METRICS:
            assert result["datasets"]["v1"]["test"]["systems"]["engine"][metric]["delta"] == delta
        assert result["datasets"]["v1"]["dev"]["systems"]["engine"]["hit_at_1"]["delta"] == 0
        assert f"{delta:+.6f}" in render_comparison(result)
    assert result["datasets"]["challenge"]["test"]["systems"]["engine"]["hit_at_1"]["delta"] > 0


def test_missing_metric_never_becomes_zero(report):
    after = copy.deepcopy(report)
    measured = system(after)
    for record in measured["per_query"].values():
        record["intent_accuracy"] = None
    measured["aggregate"]["intent_accuracy"] = None
    measured["aggregate"]["denominators"]["intent_accuracy"] = 0
    measured["aggregate"]["metric_coverage"]["intent_accuracy"] = 0
    result = compare_reports(report, sign(after))
    assert result["status"] == "comparable", result["reasons"]
    metric = result["datasets"]["v1"]["test"]["systems"]["engine"]["intent_accuracy"]
    assert metric["delta"] is metric["after"] is None
    assert metric["status"] == "unavailable"
    assert metric["denominator_after"] == 0


def test_different_observed_subset_suppresses_delta(report):
    before = copy.deepcopy(report)
    after = copy.deepcopy(report)
    for r, index in ((before, 0), (after, 1)):
        measured = system(r)
        record = list(measured["per_query"].values())[index]
        old = record["intent_accuracy"]
        record["intent_accuracy"] = None
        aggregate = measured["aggregate"]
        n = aggregate["denominators"]["intent_accuracy"]
        aggregate["intent_accuracy"] = (aggregate["intent_accuracy"] * n - old) / (n - 1)
        aggregate["denominators"]["intent_accuracy"] -= 1
        sign(r)
    metric = compare_reports(before, after)["datasets"]["v1"]["test"]["systems"]["engine"][
        "intent_accuracy"
    ]
    assert metric["delta"] is None and metric["status"] == "different observations"


def test_tampered_digest_and_valid_digest_false_denominator_rejected(report):
    after = copy.deepcopy(report)
    system(after)["aggregate"]["hit_at_1"] = 0.01
    assert "quality_sha256 mismatch" in compare_reports(report, after)["reasons"][0]
    assert compare_reports(report, sign(after))["status"] == "incomparable"


def test_latency_keeps_separate_samples_and_environments(report):
    after = copy.deepcopy(report)
    after["latency"]["machine"] = {"platform": "synthetic different environment"}
    after["latency"]["engine_search"]["sample_count"] = 1
    after["latency"]["engine_search"]["queries"] = ["synthetic different workload"]
    result = compare_reports(report, after)
    assert result["status"] == "comparable"
    assert result["latency"]["before"] == report["latency"]
    assert result["latency"]["after"] == after["latency"]
    assert "no causal speedup claim" in render_comparison(result)
    assert "not integrity verified" in render_comparison(result)


def test_relocated_checkout_and_changed_rank_hash_allowed(report):
    after = copy.deepcopy(report)
    artifacts = after["quality"]["artifacts"]
    rank = next(k for k in artifacts if k.endswith("src/search/rank.py"))
    artifacts[rank]["sha256"] = "f" * 64
    after["quality"]["artifacts"] = {"/relocated/" + k: v for k, v in artifacts.items()}
    result = compare_reports(report, sign(after))
    assert result["status"] == "comparable", result["reasons"]
    assert result["provenance"]["after"]["artifacts"]["src/search/rank.py"]["sha256"] == "f" * 64


@pytest.mark.parametrize("alias", ["direct", "symlink", "hardlink"])
def test_cli_refuses_input_overwrite(report, tmp_path, alias):
    path = tmp_path / "before.json"
    path.write_text(json.dumps(report))
    output = path
    if alias != "direct":
        output = tmp_path / "alias.md"
        if alias == "symlink":
            output.symlink_to(path)
        else:
            os.link(path, output)
    before = path.read_bytes()
    with pytest.raises(SystemExit, match="2"):
        main([str(path), str(path), "--output", str(output)])
    assert path.read_bytes() == before


def test_cli_incompatible_is_nonzero_with_clear_report(report, tmp_path):
    before, after = tmp_path / "before.json", tmp_path / "after.json"
    before.write_text(json.dumps(report))
    report["quality"]["datasets"]["v1"]["csv_sha256"] = "f" * 64
    after.write_text(json.dumps(sign(report)))
    output = tmp_path / "comparison.md"
    assert main([str(before), str(after), "--output", str(output)]) == 1
    assert "query/cohort provenance differs: csv_sha256" in output.read_text()
    assert "No quality deltas" in output.read_text()


def test_challenge_only_has_no_headline(report):
    del report["quality"]["datasets"]["v1"]
    sign(report)
    result = compare_reports(report, report)
    assert result["status"] == "comparable"
    assert result["headline_available"] is False
    assert "Headline: v1/test unavailable" in render_comparison(result)


@pytest.mark.parametrize("invalid", [None, [], {}, {"schema_version": 2}])
def test_malformed_reports_are_incomparable(report, invalid):
    result = compare_reports(report, invalid)
    assert result["status"] == "incomparable" and result["datasets"] == {}


def test_source_observation_dates_and_implementation_inputs_untouched(report):
    original = copy.deepcopy(report)
    result = compare_reports(report, report)
    assert result["latency"]["before"]["measured_at"] == report["latency"]["measured_at"]
    assert report == original


def synthetic_unobserved_scores(report, metrics):
    """Review reproduction: coherent zero averages, but no website observations."""
    measured = system(report, name="website")
    for metric in metrics:
        for record in measured["per_query"].values():
            assert record["observed"] is False
            record[metric] = 0.0
        measured["aggregate"][metric] = 0.0
        measured["aggregate"]["denominators"][metric] = len(measured["per_query"])
        measured["aggregate"]["metric_coverage"][metric] = 1.0
    assert measured["aggregate"]["counts"]["observed"] == 0
    return sign(report)


@pytest.mark.parametrize("metric", METRICS)
def test_unobserved_records_cannot_supply_any_metric(report, metric):
    report = synthetic_missing_website(report)
    after = synthetic_unobserved_scores(copy.deepcopy(report), [metric])
    for before, following in ((report, after), (after, report), (after, after)):
        result = compare_reports(before, following)
        assert result["status"] == "incomparable"
        assert result["datasets"] == {}
        assert "Unobserved record supplies metrics" in result["reasons"][0]
        assert "No quality deltas" in render_comparison(result)


def test_review_reproduction_cli_rejects_zero_metrics_without_observations(report, tmp_path):
    genuine = project_path("reports/metrics.json")
    after = synthetic_unobserved_scores(synthetic_missing_website(copy.deepcopy(report)), METRICS)
    block = after["quality"]["datasets"]["v1"]["splits"]["test"]
    assert all(case["systems"]["website"]["results"] is None for case in block["cases"])
    synthetic = tmp_path / "SYNTHETIC.json"
    synthetic.write_text(json.dumps(after, ensure_ascii=False))
    contents = [path.read_bytes() for path in (genuine, synthetic)]
    output = tmp_path / "comparison.md"
    process = subprocess.run(
        [sys.executable, "-m", "search.compare_reports", str(genuine), str(synthetic),
         "--output", str(output)], capture_output=True, text=True, check=False,
    )
    assert process.returncode == 1, process.stderr
    rendered = output.read_text()
    assert "Status: incomparable" in rendered
    assert "Unobserved record supplies metrics" in rendered
    assert "No quality deltas" in rendered
    assert "| website /" not in rendered
    assert contents == [path.read_bytes() for path in (genuine, synthetic)]


@pytest.mark.parametrize("flag", [0, 1, "false", None])
def test_observation_flag_requires_boolean(report, flag):
    measured = system(report, name="website")
    next(iter(measured["per_query"].values()))["observed"] = flag
    result = compare_reports(sign(report), report)
    assert result["status"] == "incomparable"
    assert "Observation flag must be a boolean" in result["reasons"][0]


def test_observed_flag_cannot_replace_missing_case_evidence(report):
    report = synthetic_missing_website(report)
    after = copy.deepcopy(report)
    measured = system(after, name="website")
    next(iter(measured["per_query"].values()))["observed"] = True
    measured["aggregate"]["counts"]["observed"] = 1
    result = compare_reports(report, sign(after))
    assert result["status"] == "incomparable"
    assert "Observation flag contradicts case results evidence" in result["reasons"][0]


def test_observed_empty_website_results_keep_measured_zero(report):
    report = synthetic_missing_website(report)
    after = copy.deepcopy(report)
    measured = system(after, name="website")
    query_id, record = next((q, r) for q, r in measured["per_query"].items() if r["answerable"])
    record["observed"] = True
    block = after["quality"]["datasets"]["v1"]["splits"]["test"]
    case = next(case for case in block["cases"] if case["query_id"] == query_id)
    case["systems"]["website"]["results"] = []
    for metric in METRICS:
        value = 1.0 if metric == "empty_rate" else 0.0
        record[metric] = measured["aggregate"][metric] = value
        measured["aggregate"]["denominators"][metric] = 1
        eligible = measured["aggregate"]["counts"][
            "answerable" if metric in {"hit_at_1", "recall_at_4", "mrr", "ndcg_at_10"}
            else "queries"
        ]
        measured["aggregate"]["metric_coverage"][metric] = 1 / eligible
    measured["aggregate"]["counts"]["observed"] = 1
    measured["aggregate"]["counts"]["unavailable"] -= 1
    measured["aggregate"]["counts"]["answerable_observed"] = 1
    result = compare_reports(report, sign(after))
    assert result["status"] == "comparable", result["reasons"]
    metrics = result["datasets"]["v1"]["test"]["systems"]["website"]
    assert metrics["hit_at_1"]["after"] == 0.0
    assert metrics["hit_at_1"]["denominator_after"] == 1
    assert metrics["hit_at_1"]["delta"] is None
    assert metrics["empty_rate"]["after"] == 1.0
