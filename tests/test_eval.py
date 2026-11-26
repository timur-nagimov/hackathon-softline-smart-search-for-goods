"""Synthetic hand-calculated orchestration tests; no published quality measurements."""

import csv
import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path

import pytest

from search.baseline import WebsiteBaseline
from search.eval import (
    corpus,
    evaluate_split,
    measure_latency,
    read_queries,
    render_markdown,
    sample_latency,
    thresholds,
    validate_engine_response,
)
from search.metrics import METRICS, percentile95


def row(qid, **changes):
    return {
        "query_id": qid,
        "query": qid,
        "expected_product_keys": "a",
        "expected_category": "",
        "intent": "product",
        "phenomenon": "novel|typo",
        "split": "test",
        "rationale": "Synthetic hand-calculated fixture",
        "answerable": "true",
        "family": qid,
        **changes,
    }


class SyntheticLiteral:
    def search(self, query):
        return {"results": []}


def response(keys, intent="product"):
    return {
        "results": [
            {"product_key": key, "selected_sku": f"synthetic-sku-{i}"} for i, key in enumerate(keys)
        ],
        "understanding": {"intent": intent},
    }


def hand_calculated(tmp_path):
    products = {
        key: {"category_ids": ["cat"] if key in "ab" else [], "category_path": []} for key in "abxy"
    }
    rows = [
        row("p"),
        row("c", expected_product_keys="", expected_category="cat"),
        row(
            "n",
            answerable="false",
            expected_product_keys="",
            intent="unknown",
            phenomenon="no_answer",
        ),
    ]
    rankings = {
        "p": response(["x", "x", "a", "b", "y"]),
        "c": response(["b", "a", "x", "y"]),
        "n": response(["a", "b", "x", "y"], intent="unknown"),
    }
    return evaluate_split(
        rows, rankings, SyntheticLiteral(), WebsiteBaseline([tmp_path / "missing"], []), products
    )


def test_a1_hand_calculated_category_duplicates_no_answer_missing(tmp_path):
    report = hand_calculated(tmp_path)
    ours = report["systems"]["engine"]
    assert ours["aggregate"]["hit_at_1"] == 0.5
    assert ours["aggregate"]["recall_at_4"] == 1
    assert ours["aggregate"]["mrr"] == 0.75
    assert ours["aggregate"]["ndcg_at_10"] == pytest.approx((1 / math.log2(3) + 1) / 2)
    assert ours["per_query"]["p"]["duplicate_count"] == 1
    assert ours["aggregate"]["denominators"]["hit_at_1"] == 2
    assert ours["aggregate"]["four_card_rate"] == 1
    assert ours["aggregate"]["intent_accuracy"] == 1
    site = report["systems"]["website"]
    assert site["aggregate"]["coverage"] == 0
    assert all(site["aggregate"][metric] is None for metric in METRICS)
    assert report["website_evidence"]["statuses"] == {"unavailable_missing": 3}
    assert report["comparisons"]["website"]["status"] == "blocked"
    assert report["comparisons"]["website"]["paired_queries"] == 0


def test_a1_fallback_is_excluded_but_four_displayed_counts(tmp_path):
    cards = [{"product_key": key, "relevant": False} for key in "abxy"]
    result = evaluate_split(
        [row("p")], {"p": {"results": cards}}, SyntheticLiteral(), WebsiteBaseline([], []), {}
    )
    aggregate = result["systems"]["engine"]["aggregate"]
    assert aggregate["hit_at_1"] == 0
    assert aggregate["recall_at_4"] == 0
    assert aggregate["four_card_rate"] == 1
    assert aggregate["empty_rate"] == 0
    assert result["thresholds"]["intent_accuracy"]["passed"] is None


def test_a3_identical_quality_and_failures(tmp_path):
    first, second = hand_calculated(tmp_path), hand_calculated(tmp_path)
    assert json.dumps(first, sort_keys=True) == json.dumps(second, sort_keys=True)
    assert first["cases"][0]["systems"]["engine"]["failures"] == ["hit_at_1", "ndcg_at_10", "mrr"]
    assert first["cases"][1]["systems"]["engine"]["results"][0]["product_key"] == "b"
    assert first["systems"]["engine"]["per_phenomenon"]["alias"]["counts"]["queries"] == 0
    assert first["systems"]["engine"]["per_phenomenon"]["alias"]["hit_at_1"] is None


def test_a2_thresholds_and_report_labels(tmp_path):
    result = hand_calculated(tmp_path)
    checks = thresholds(result["systems"]["engine"]["aggregate"])
    assert checks["hit_at_1"] == {
        "value": 0.5,
        "target": 0.8,
        "passed": False,
        "denominator": 2,
        "coverage": 1,
    }
    report = {
        "quality": {
            "datasets": {
                name: {
                    "csv_sha256": "synthetic",
                    "manifest_sha256": None,
                    "population": 3,
                    "freeze": "custom_unfrozen",
                    "splits": {"test": result},
                }
                for name in ("v1", "challenge")
            },
            "limitations": ["Synthetic fixture"],
            "artifacts": {},
        },
        "latency": {
            "policy": "Synthetic timing test",
            **{
                name: {"status": "unavailable", "p95_ms": None}
                for name in ("engine_search", "engine_suggest", "route_search", "route_suggest")
            },
        },
        "command": "synthetic only",
    }
    rendered = render_markdown(report)
    assert render_markdown(json.loads(json.dumps(report, sort_keys=True))) == rendered
    assert rendered.index("## v1") < rendered.index("## challenge")
    assert "## v1" in rendered and "## challenge" in rendered
    assert "need >=100 actual test snapshots" in rendered
    assert "unavailable" in rendered
    assert "alias | 0 | 0 | unavailable" in rendered
    assert "passed=False" in rendered


def test_a3_nearest_rank_timing_separate_from_quality(monkeypatch):
    # Every timed call takes exactly 1ms according to the injected synthetic clock.
    ticks = iter(range(0, 100_000_000, 1_000_000))
    monkeypatch.setattr("search.eval.time.perf_counter_ns", lambda: next(ticks))
    calls = []
    timing = sample_latency(calls.append, ["new query", "other query"], 21, warmups=2)
    assert timing["sample_count"] == 21
    assert timing["p95_ms"] == 1
    assert timing["initial_call_ms"] == 1
    assert len(calls) == 1 + 4 + 21
    with pytest.raises(ValueError):
        sample_latency(calls.append, [], 0)


def write_csv(path, rows):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def test_csv_validation_and_frozen_hash(tmp_path):
    path = tmp_path / "queries.csv"
    write_csv(path, [row("novel")])
    assert read_queries(path)[0]["query"] == "novel"
    assert corpus(path)[1]["freeze"] == "custom_unfrozen"
    (tmp_path / "manifest.json").write_text('{"csv_sha256":"wrong"}')
    with pytest.raises(ValueError, match="hash mismatch"):
        corpus(path)
    write_csv(path, [row("same"), row("same")])
    with pytest.raises(ValueError, match="unique"):
        read_queries(path)
    write_csv(path, [row("invalid", answerable="perhaps")])
    with pytest.raises(ValueError, match="answerable"):
        read_queries(path)


def test_real_frozen_populations_and_cli_help():
    root = Path(__file__).resolve().parents[1]
    rows, info = corpus(root / "data/eval/queries.csv")
    assert len(rows) == 635 and info["freeze"] == "verified"
    assert sum(r["split"] == "test" for r in rows) == 169
    challenge, info = corpus(root / "data/eval/challenge.csv")
    assert len(challenge) == 70 and info["freeze"] == "verified"
    output = subprocess.run(
        [sys.executable, "-m", "search.eval", "--help"], capture_output=True, text=True, check=True
    ).stdout
    assert "--split" in output and "--index" in output and "--queries" in output
    assert "--baseline-cache" in output and "--latency-samples" in output


@pytest.mark.parametrize(
    ("count", "split", "same_snapshot", "unmapped", "status"),
    [
        (99, "test", False, False, "blocked"),
        (100, "test", False, False, "supported"),
        (100, "dev", False, False, "blocked"),
        (100, "test", True, False, "blocked"),
        (100, "test", False, True, "blocked"),
    ],
)
def test_a2_website_claim_needs_100_distinct_mapped_test_snapshots(
    count, split, same_snapshot, unmapped, status
):
    # Synthetic boundary test, not a source of published website measurements.
    rows = [row(f"synthetic-{i}", split=split) for i in range(count)]

    class SyntheticWebsite:
        def evaluate_queries(self, population):
            return (
                {r["query_id"]: response(["x"]) for r in population},
                {
                    "per_query": {
                        r["query_id"]: {"path": "same" if same_snapshot else r["query_id"]}
                        for r in population
                    },
                    "statuses": {"ok": len(population)},
                    "mapped_results": 0 if unmapped else len(population),
                    "raw_results": len(population),
                },
            )

    result = evaluate_split(
        rows,
        {r["query_id"]: response(["a"]) for r in rows},
        SyntheticLiteral(),
        SyntheticWebsite(),
        {},
    )
    comparison = result["comparisons"]["website"]
    assert comparison["status"] == status
    assert comparison["superiority_established"] is (status == "supported")


def test_a2_partial_metric_coverage_cannot_pass_threshold(tmp_path):
    summary = hand_calculated(tmp_path)["systems"]["engine"]["aggregate"]
    summary["metric_coverage"]["recall_at_4"] = 0.5
    assert summary["recall_at_4"] == 1
    assert thresholds(summary)["recall_at_4"]["passed"] is None


def test_engine_fallback_integration_evidence_is_required():
    valid = {
        "relevant_count": 1,
        "results": [
            {"product_key": "a", "relevant": True},
            {"product_key": "b", "relevant": False},
        ],
    }
    validate_engine_response(valid)
    with pytest.raises(ValueError, match="evidence"):
        validate_engine_response(response(["a"]))
    with pytest.raises(ValueError, match="contradicts"):
        validate_engine_response({**valid, "relevant_count": 0})


def test_real_fixture_cli_twice_with_route_timings_and_report_roundtrip(tmp_path):
    """Genuine fixture catalogue; custom labels are test evidence, never held-out tuning."""
    from search.build import build_index

    root = Path(__file__).resolve().parents[1]
    feed = root / "tests/fixtures/feed_sample.xml"
    index = tmp_path / "index"
    build_index(feed, index)
    queries = tmp_path / "queries.csv"
    challenge = tmp_path / "challenge.csv"
    write_csv(
        queries,
        [
            row("fixture-dev", query="AnyDesk", expected_product_keys="group:306539", split="dev"),
            row("fixture-test", query="астра линукс", expected_product_keys="group:121231"),
            row(
                "fixture-empty",
                query="Qzxv 9812?!",
                expected_product_keys="",
                answerable="false",
                intent="unknown",
                phenomenon="no_answer",
            ),
        ],
    )
    write_csv(
        challenge,
        [
            row(
                "fixture-challenge",
                query="крипто про csp 5.0",
                expected_product_keys="group:22268",
                phenomenon="version",
            )
        ],
    )
    reports = []
    for attempt in range(2):
        markdown = tmp_path / f"report-{attempt}.md"
        output = tmp_path / f"report-{attempt}.json"
        subprocess.run(
            [
                sys.executable,
                "-m",
                "search.eval",
                "--split",
                "all",
                "--index",
                str(index),
                "--feed",
                str(feed),
                "--queries",
                str(queries),
                "--challenge",
                str(challenge),
                "--baseline-cache",
                str(tmp_path / "missing"),
                "--latency-samples",
                "2",
                "--output",
                str(markdown),
                "--json-output",
                str(output),
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        report = json.loads(output.read_text())
        assert markdown.read_text() == render_markdown(report)
        canonical = json.dumps(
            report["quality"], sort_keys=True, ensure_ascii=False, allow_nan=False
        ).encode()
        assert hashlib.sha256(canonical).hexdigest() == report["quality_sha256"]
        assert report["quality"]["catalogue"]["products"] >= 4
        assert report["quality"]["catalogue"]["scope"].startswith("other catalogue")
        datasets = report["quality"]["datasets"]
        assert set(datasets["v1"]["splits"]) == {"dev", "test"}
        assert set(datasets["challenge"]["splits"]) == {"test"}
        for dataset in datasets.values():
            for split in dataset["splits"].values():
                assert split["comparisons"]["website"]["status"] == "blocked"
                assert split["systems"]["website"]["aggregate"]["hit_at_1"] is None
                assert split["systems"]["engine"]["aggregate"]["four_card_rate"] == 1
                for case in split["cases"]:
                    assert isinstance(case["systems"]["engine"]["relevant_count"], int)
        for name in ("engine_search", "engine_suggest", "route_search", "route_suggest"):
            timing = report["latency"][name]
            assert timing["status"] == "measured"
            assert timing["sample_count"] == len(timing["samples_ms"]) == 2
            assert timing["p95_ms"] > 0
        reports.append(report)
    assert reports[0]["quality"] == reports[1]["quality"]
    assert reports[0]["quality_sha256"] == reports[1]["quality_sha256"]
    assert reports[0]["latency"]["measured_at"] != reports[1]["latency"]["measured_at"]


def test_route_latency_uses_real_index_lifespan_not_injected_memory_mode(tmp_path, monkeypatch):
    from search import project_path
    from search.api import create_app
    from search.build import build_index, load_products

    index = tmp_path / "index"
    build_index(project_path("tests/fixtures/feed_sample.xml"), index)
    apps = []

    def observe_factory(**kwargs):
        assert "products" not in kwargs
        app = create_app(**kwargs)
        apps.append(app)
        return app

    monkeypatch.setattr("search.api.create_app", observe_factory)
    products = load_products(index)
    timing = measure_latency(products, index, project_path("knowledge"), ["AnyDesk"], 1)
    assert apps[0].state.index == (index / "products.json").resolve(strict=True).parent
    assert apps[0].state.catalog["fixture"] is False
    assert apps[0].state.catalog["count"] == len(products)
    assert timing["route_search"]["status"] == "measured"
    assert timing["route_suggest"]["status"] == "measured"


def test_committed_report_prose_digest_populations_and_timings_are_consistent():
    """Check generated evidence, without requiring every measured threshold to pass."""
    root = Path(__file__).resolve().parents[1]
    report = json.loads((root / "reports/metrics.json").read_text())
    assert (root / "reports/metrics.md").read_text() == render_markdown(report)
    canonical = json.dumps(
        report["quality"], sort_keys=True, ensure_ascii=False, allow_nan=False
    ).encode()
    assert hashlib.sha256(canonical).hexdigest() == report["quality_sha256"]
    for name, filename in (("v1", "queries.csv"), ("challenge", "challenge.csv")):
        rows, expected = corpus(root / "data/eval" / filename)
        dataset = report["quality"]["datasets"][name]
        assert dataset["csv_sha256"] == expected["csv_sha256"]
        assert dataset["manifest_sha256"] == expected["manifest_sha256"]
        assert dataset["population"] == len(rows)
        for split, result in dataset["splits"].items():
            ids = {row["query_id"] for row in rows if row["split"] == split}
            assert result["population"] == len(ids)
            assert {case["query_id"] for case in result["cases"]} == ids
            for system in result["systems"].values():
                assert set(system["per_query"]) == ids
                assert system["aggregate"]["counts"]["queries"] == len(ids)
            assert result["thresholds"] == thresholds(result["systems"]["engine"]["aggregate"])
    for name in ("engine_search", "engine_suggest", "route_search", "route_suggest"):
        timing = report["latency"][name]
        assert timing["status"] == "measured"
        assert timing["sample_count"] == len(timing["samples_ms"]) >= 100
        assert timing["p95_ms"] == percentile95(timing["samples_ms"])


@pytest.mark.parametrize(
    "evidence,status", [("03.009.07", "match"), ("3.9.8", "conflict"), (None, "unknown")]
)
def test_public_attached_dotted_versions_keep_full_constraint(evidence, status):
    """Real CSP fixture plus explicitly synthetic novel multi-part product control."""
    from fastapi.testclient import TestClient

    from search.api import create_app
    from search.feed import parse_feed
    from search.models import Product, Variant
    from search.rank import search

    root = Path(__file__).resolve().parents[1]
    products = parse_feed(root / "tests/fixtures/feed_sample.xml")
    synthetic = Product(
        "synthetic:attached-version",
        "Synthetic Engine",
        variants=[
            Variant(
                "synthetic:engine-sku",
                "Synthetic Engine licence",
                "https://example.test/engine",
                params=[]
                if evidence is None
                else [{"name": "Версия", "value": evidence, "unit": None}],
            )
        ],
    )
    products.append(synthetic)
    with TestClient(create_app(products=products)) as client:
        for query, key, version, expected_status in (
            ("КриптоПро CSP5.0", "group:22268", "5.0", "match"),
            ("Synthetic Engine03.009.07", synthetic.product_key, "03.009.07", status),
        ):
            engine = search(query, products)
            response = client.get("/search", params={"q": query})
            assert response.status_code == 200
            for payload in (engine, response.json()):
                assert payload["understanding"]["constraints"]["version"] == version
                card = next(c for c in payload["results"] if c["product_key"] == key)
                assert card["constraint_status"]["version"] == expected_status
                selected = next(v for v in card["variants"] if v["sku"] == card["selected_sku"])
                if key == synthetic.product_key:
                    assert selected["params"] == synthetic.variants[0].params
                else:
                    assert "5.0" in selected["name"] or any(
                        p["name"] == "Версия" and p["value"] == "5.0" for p in selected["params"]
                    )
