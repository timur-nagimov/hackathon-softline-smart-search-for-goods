"""Validate the serialized final evidence without loading the full catalogue."""

import hashlib
import json
import math
from copy import deepcopy
from pathlib import Path

import pytest

from search import project_path
from search.eval import corpus, render_markdown, thresholds
from search.metrics import METRICS, QUALITY, percentile95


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


def test_a1_repeat_provenance_preserves_original_evaluator_quality(report):
    final = report["final_evaluation"]
    assert final["implementation_revision"] == "1d213d3e405c764afcfa9a4e2f91bcb8a03a4ebe"
    repeat = final["reproducibility"]
    assert repeat["whole_quality_equal"] is True
    assert len(repeat["runs"]) == 2
    assert len(set(repeat["input_manifest_sha256s"])) == 1
    assert len(repeat["input_manifest_sha256s"]) == 4
    expected_path = project_path("docs/audits/catalogue-name-sample/expected.json")
    expected = json.loads(expected_path.read_text())
    verified = final["input_verification"]
    assert verified["expected_manifest_sha256"] == hashlib.sha256(
        expected_path.read_bytes()
    ).hexdigest()
    for name, digest in expected.items():
        assert verified["files"][name]["sha256"] == digest
        assert final["source_manifest"]["data/t1155/full/" + name] == digest
    original_notes = report["quality"]["limitations"][:-len(final["publication_notes"])]
    raw_quality = {**report["quality"], "limitations": original_notes}
    serialized = json.dumps(raw_quality, ensure_ascii=False, sort_keys=True, allow_nan=False)
    assert hashlib.sha256(serialized.encode()).hexdigest() == repeat["raw_quality_sha256"]
    for run in repeat["runs"]:
        terminal = run["terminal"]
        assert terminal["exit_code"] == 0 and terminal["inputs_unchanged"] is True
        assert terminal["source_revision"] == final["implementation_revision"]
        assert terminal["peak_runner_rss_bytes"] < 8_000_000_000
        assert run["quality_sha256"] == repeat["raw_quality_sha256"]
        for block in ("engine_search", "engine_suggest", "route_search", "route_suggest"):
            timing = run["latency"][block]
            assert timing["p95_ms"] == percentile95(timing["samples_ms"])
            assert len(timing["samples_ms"]) == timing["sample_count"] == 100
        assert run["retention"][run["name"] + ".json"]["sha256"]


def test_a2_observed_cohort_has_same_denominators_and_source_attribution(report):
    final = report["final_evaluation"]
    cohort = final["observed_cohort"]
    source = final["website_source"]
    manifest_path = project_path("docs/evidence/site_results_manifest.json")
    manifest = json.loads(manifest_path.read_text())
    assert source["manifest_sha256"] == hashlib.sha256(manifest_path.read_bytes()).hexdigest()
    assert source["authorization"] == manifest["authorization"]
    assert source["authorization"]["reference"] == "person:3210"
    assert source["mapped_rows"] == 541 and source["unmapped_rows"] == 24
    assert source["genuine_empty_observed"] is False
    split = report["quality"]["datasets"]["v1"]["splits"]["test"]
    observed = {case["query_id"] for case in split["cases"]
                if case["systems"]["website"]["results"] is not None}
    redirects = {row["query_id"] for row in manifest["unavailable_redirects"]}
    assert len(observed) == 155 and len(redirects) == 14
    assert set(cohort["query_ids"]) == observed
    assert set(cohort["excluded_query_ids"]) == redirects
    assert observed.isdisjoint(redirects)
    assert_website_cohort(report)
    for name in ("engine", "naive", "website"):
        measured = cohort["systems"][name]
        assert measured["population"] == 155 and measured["answerable"] == 153
        for metric in METRICS:
            values = [split["systems"][name]["per_query"][qid][metric] for qid in observed]
            values = [value for value in values if value is not None]
            assert measured["denominators"][metric] == len(values)
            assert measured[metric] == (math.fsum(values) / len(values) if values else None)
    assert split["comparisons"]["website"]["superiority_established"] is False


def assert_website_cohort(report):
    """Bind observations to independent retained captures, never just report flags."""
    rows, _ = corpus(project_path("data/eval/queries.csv"))
    frozen = {row["query"]: row["query_id"] for row in rows if row["split"] == "test"}
    captures = json.loads(project_path("docs/evidence/site_results.json").read_text())
    manifest = json.loads(
        project_path("docs/evidence/site_results_manifest.json").read_text()
    )
    observed = {frozen[row["query"]] for row in captures}
    excluded = {row["query_id"] for row in manifest["unavailable_redirects"]}
    assert len(observed) == 155 and len(excluded) == 14
    assert observed | excluded == set(frozen.values())
    for row in manifest["unavailable_redirects"]:
        assert frozen[row["query"]] == row["query_id"]
    split = report["quality"]["datasets"]["v1"]["splits"]["test"]
    for case in split["cases"]:
        qid = case["query_id"]
        assert frozen[case["query"]] == qid
        measured = split["systems"]["website"]["per_query"][qid]
        assert measured["observed"] == (qid in observed)
        assert (case["systems"]["website"]["results"] is not None) == (qid in observed)
        evidence = split["website_evidence"]["per_query"][qid]
        assert (evidence["status"] == "ok") == (qid in observed)
        if qid in observed:
            source = next(row for row in captures if row["query"] == case["query"])
            assert [card["name"] for card in case["systems"]["website"]["results"]] == [
                card["name"] for card in source["results"]
            ]
            assert evidence["raw_sha256"] == source["sha256"]
            assert evidence["source_url"] == source["source_url"]
            assert evidence["fetched_at"] == source["fetched_at"]
        else:
            assert all(measured[metric] is None for metric in METRICS)


@pytest.mark.parametrize("mutation", ["drop_observation", "redirect_to_empty"])
def test_a2_cohort_rejects_coherent_missing_or_redirect_tampering(report, mutation):
    changed = deepcopy(report)
    split = changed["quality"]["datasets"]["v1"]["splits"]["test"]
    observed = mutation == "drop_observation"
    case = next(case for case in split["cases"]
                if (case["systems"]["website"]["results"] is not None) == observed)
    qid = case["query_id"]
    split["systems"]["website"]["per_query"][qid]["observed"] = not observed
    case["systems"]["website"]["results"] = None if observed else []
    # Repairing the digest and matching case/flag cannot authorize a lost or invented capture.
    changed["quality_sha256"] = hashlib.sha256(json.dumps(
        changed["quality"], sort_keys=True, ensure_ascii=False, allow_nan=False
    ).encode()).hexdigest()
    with pytest.raises(AssertionError):
        assert_website_cohort(changed)


def test_a2_optimistic_site_bounds_keep_unknown_positions(report):
    cohort = report["final_evaluation"]["observed_cohort"]
    split = report["quality"]["datasets"]["v1"]["splits"]["test"]
    upper_rows = {row["query_id"]: row for row in cohort["per_query_upper"]}
    for case in split["cases"]:
        qid = case["query_id"]
        if qid not in upper_rows:
            continue
        unique = {}
        for card in case["systems"]["website"]["results"]:
            unique.setdefault(card["product_key"], card)
        ranks = [rank for rank, card in enumerate(unique.values(), 1)
                 if card["product_key"].startswith("unmapped-site:")]
        bound = upper_rows[qid]
        assert bound["unknown_ranks"] == ranks
        actual = split["systems"]["website"]["per_query"][qid]
        if not actual["answerable"]:
            assert all(bound[metric] is None for metric in QUALITY)
            continue
        assert bound["hit_at_1"] == max(actual["hit_at_1"], float(1 in ranks))
        assert bound["recall_at_4"] == max(
            actual["recall_at_4"], float(any(rank <= 4 for rank in ranks))
        )
        assert bound["mrr"] == max(actual["mrr"], 1 / min(ranks) if ranks else 0)
        ideal = math.fsum(1 / math.log2(rank + 1)
                         for rank in range(1, min(10, actual["relevant_set_size"]) + 1))
        assert bound["ndcg_at_10"] == min(
            1, actual["ndcg_at_10"] + math.fsum(
                1 / math.log2(rank + 1) for rank in ranks if rank <= 10
            ) / ideal
        )
    for metric in QUALITY:
        values = [row[metric] for row in upper_rows.values() if row[metric] is not None]
        upper = math.fsum(values) / len(values)
        assert cohort["website_optimistic_upper"][metric] == upper
        assert cohort["superiority_over_site_upper"][metric] == (
            cohort["systems"]["engine"][metric] > upper
        )


def test_a1_final_first_use_prefixes_and_actual_full_data_controls(report):
    final = report["final_evaluation"]
    typing = final["first_use_suggest"]
    samples = typing["samples"]
    expected = list(dict.fromkeys(
        query[:length] for query in typing["queries"] for length in range(1, len(query) + 1)
    ))
    assert [sample["query"] for sample in samples] == expected
    assert len(samples) == typing["prefixes"] == len(set(expected)) == 634
    assert typing["p95_wall_ms"] == percentile95(sample["wall_ms"] for sample in samples)
    assert typing["max_wall_ms"] == max(sample["wall_ms"] for sample in samples)
    assert typing["calls_ge50ms"] == sum(sample["wall_ms"] >= 50 for sample in samples)
    assert typing["startup_ms"] > 0
    controls = final["integration_controls"]
    assert controls["population"] == {"products": 12538, "variants": 136040}
    assert len(controls["controls"]) == 26
    by_query = {row["query"]: row for row in controls["controls"]}
    assert all(row["status"] == 200 for row in by_query.values())
    for query, fragment in (
        ("LENOVO Thinkbook 16/512", "thinkbook"), ("Acer Aspire 8/512", "aspire"),
        ("HPE Storage MSL 1/8 Gen3 0-drive Tape", "msl 1/8"),
        ("Lahey/GNU Fortran (LGF Shasta)", "lahey/gnu"), ("TP-LINK 3G/LTE", "tp-link"),
    ):
        assert fragment in by_query[query]["cards"][0]["name"].casefold()
    for query in ("Kaspersky или qzxv", "qzxv / Kaspersky"):
        relevant = [card for card in by_query[query]["cards"] if card["relevant"]]
        assert relevant and all("не распознана" in card["explanation"] for card in relevant)
    family = controls["windows_server_family"]
    assert family["commercial_eligible_skus"] == []
    assert {variant["sku"] for variant in family["variants"]} == {"235429", "235430"}
    assert all(variant["buyer_assessment"]["status"] == "restricted"
               for variant in family["variants"])
    dev = report["quality"]["datasets"]["v1"]["splits"]["dev"]["systems"]["engine"]
    assert [dev["per_query"][qid]["hit_at_1"] for qid in (
        "q-6608167fd131ae77", "q-d7fa585e1441cec2", "q-7c2a02d1abb9074e"
    )] == [1, 1, 0]
