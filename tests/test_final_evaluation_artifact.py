"""Validate the serialized final evidence without loading the full catalogue."""

import hashlib
import json
from pathlib import Path

import pytest

from search import project_path
from search.eval import corpus, render_markdown, thresholds
from search.metrics import METRICS, percentile95


@pytest.fixture(scope="module")
def report():
    return json.loads(project_path("reports/metrics.json").read_text())


def test_a1_serialized_quality_digest_and_exact_markdown(report):
    serialized = json.dumps(
        report["quality"], sort_keys=True, ensure_ascii=False, allow_nan=False
    ).encode()
    assert hashlib.sha256(serialized).hexdigest() == report["quality_sha256"]
    assert project_path("reports/metrics.md").read_text() == render_markdown(report)


@pytest.mark.parametrize("dataset", ["v1", "challenge"])
def test_a1_frozen_population_cases_and_thresholds(report, dataset):
    filename = "queries.csv" if dataset == "v1" else "challenge.csv"
    rows, info = corpus(project_path("data/eval") / filename)
    measured = report["quality"]["datasets"][dataset]
    for field in ("csv_sha256", "manifest_sha256", "population", "split_counts", "freeze"):
        assert measured[field] == info[field]
    expected_splits = {row["split"] for row in rows}
    assert measured["splits"].keys() == expected_splits
    for split in sorted(expected_splits):
        expected = {row["query_id"]: row for row in rows if row["split"] == split}
        actual = measured["splits"][split]
        assert actual["population"] == len(expected)
        assert {case["query_id"] for case in actual["cases"]} == expected.keys()
        for case in actual["cases"]:
            for field in expected[case["query_id"]]:
                if field != "split":
                    assert case[field] == expected[case["query_id"]][field]
        assert actual["thresholds"] == thresholds(actual["systems"]["engine"]["aggregate"])


@pytest.mark.parametrize(
    "block", ["engine_search", "engine_suggest", "route_search", "route_suggest"]
)
def test_a1_four_actual_latency_blocks(report, block):
    timing = report["latency"][block]
    assert timing["status"] == "measured"
    assert len(timing["samples_ms"]) == timing["sample_count"] >= 100
    assert timing["p95_ms"] == percentile95(timing["samples_ms"])
    assert timing["max_ms"] == max(timing["samples_ms"])
    assert timing["initial_call_ms"] >= 0
    assert timing["queries"] and timing["warmup_passes"] == 2


def test_a2_unavailable_observations_are_excluded(report):
    for dataset in report["quality"]["datasets"].values():
        for split in dataset["splits"].values():
            site = split["systems"]["website"]
            observed = []
            for case in split["cases"]:
                metrics = site["per_query"][case["query_id"]]
                if case["systems"]["website"]["results"] is None:
                    assert metrics["observed"] is False
                    assert all(metrics[metric] is None for metric in METRICS)
                else:
                    observed.append(case["query_id"])
            assert site["aggregate"]["counts"]["observed"] == len(observed)
            assert split["comparisons"]["website"]["paired_queries"] == len(observed)


def test_a1_full_catalogue_independent_input_hashes(report):
    expected = json.loads(
        project_path("docs/audits/catalogue-name-sample/expected.json").read_text()
    )
    catalogue = report["quality"]["catalogue"]
    assert catalogue["products"] == 12538
    assert catalogue["variants"] == 136040
    assert catalogue["source_sha256"] == expected["feed.xml"]
    for name in ("feed.xml", "products.json", "search.sqlite3"):
        matches = [
            record for path, record in report["quality"]["artifacts"].items()
            if Path(path).name == name
        ]
        key = "feed.xml" if name == "feed.xml" else "index/" + name
        assert len(matches) == 1
        assert matches[0]["sha256"] == expected[key]
