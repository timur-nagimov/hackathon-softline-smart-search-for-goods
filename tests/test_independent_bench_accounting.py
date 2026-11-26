"""Independent public benchmark accounting; synthetic timings imply no speed claim."""

import hashlib
import json
import os
import subprocess
import sys
from collections import Counter
from fractions import Fraction

import pytest

import search.bench as bench
from search import PROJECT_ROOT
from search.models import Product, Variant


def independent_stats(samples):
    """Integer rank arithmetic, with no production statistics helpers."""
    ordered = sorted(samples)
    count = len(ordered)
    middle = count // 2
    median = ordered[middle] if count % 2 else (ordered[middle - 1] + ordered[middle]) / 2
    return {
        "samples": count,
        "mean_ms": float(sum(Fraction(value) for value in samples) / count),
        "max_ms": max(samples),
        "p50_ms": median,
        "p95_ms": ordered[(95 * count + 99) // 100 - 1],
    }


def assert_accounting(result, expected):
    assert result["status"] == "measured"
    assert set(result["per_query"]) == set(expected)
    flattened = []
    for query, values in expected.items():
        row = result["per_query"][query]
        assert row == {**independent_stats(values), "samples_ms": values}
        flattened.extend(values)
    for key, value in independent_stats(flattened).items():
        assert result[key] == value
    assert result["samples"] == sum(row["samples"] for row in result["per_query"].values())


def scripted_measure(monkeypatch, queries, iterations, warmup, durations):
    """Only the callable advances the clock; each planned call has a distinct phase."""
    assert len(durations) == iterations * len(queries)
    plan = [("cold", queries[0], 4096)]
    plan += [("warmup", query, 8192 + i) for i, query in enumerate(queries * warmup)]
    plan += [
        ("measured", query, ms)
        for query, ms in zip(queries * iterations, durations, strict=True)
    ]
    calls = []
    reads = []
    now_ns = 1 << 60  # A large monotonic epoch must cancel before conversion to ms.

    def clock():
        reads.append(len(calls))
        return now_ns

    def call(query):
        nonlocal now_ns
        phase, expected_query, duration = plan[len(calls)]
        assert query == expected_query
        now_ns += duration * 1_000_000
        calls.append((phase, query, duration))
        return {"completed": len(calls)}

    monkeypatch.setattr(bench, "perf_counter_ns", clock)
    result = bench.measure(call, queries, iterations=iterations, warmup=warmup)
    assert calls == plan
    start = 1 + len(queries) * warmup
    # No reads bracket warmup. Every measured callable has its own start/end reads.
    assert reads == [0, 1] + [n for i in range(len(durations)) for n in (start + i, start + i + 1)]
    assert result["cold_first_call_ms"] == 4096
    expected = {query: [] for query in queries}
    for query, duration in zip(queries * iterations, durations, strict=True):
        expected[query].append(duration)
    assert_accounting(result, expected)
    return result


@pytest.mark.parametrize("warmup", [1, 4])
def test_a1_twenty_one_calls_have_twentieth_order_statistic(monkeypatch, warmup):
    # Sorted population is 0..20; ceil(21 * .95) = 20, hence p95=19, not max=20.
    durations = [20, 0, 11, 3, 18, 7, 1, 15, 8, 5, 19, 2, 14, 6, 12, 4, 16, 9, 13, 17, 10]
    result = scripted_measure(monkeypatch, ("zeta", "альфа", "middle"), 7, warmup, durations)
    assert {key: result[key] for key in independent_stats(durations)} == {
        "samples": 21, "mean_ms": 10, "max_ms": 20, "p50_ms": 10, "p95_ms": 19,
    }


@pytest.mark.parametrize("warmup", [2, 5])
def test_a1_twenty_calls_rank_boundary_and_even_median(monkeypatch, warmup):
    # Sorted population is 1..20; rank 19 gives p95=19 and mean/median=10.5.
    durations = [20, 1, 19, 2, 18, 3, 17, 4, 16, 5, 15, 6, 14, 7, 13, 8, 12, 9, 11, 10]
    result = scripted_measure(monkeypatch, ("q5", "q1", "q4", "q2", "q3"), 4, warmup, durations)
    assert {key: result[key] for key in independent_stats(durations)} == {
        "samples": 20, "mean_ms": 10.5, "max_ms": 20, "p50_ms": 10.5, "p95_ms": 19,
    }


def test_a1_changing_warmup_preserves_entire_measured_report(monkeypatch):
    reports = [
        scripted_measure(monkeypatch, ("later", "first"), 3, warmup, [2, 13, 0, 8, 5, 2])
        for warmup in (1, 7)
    ]
    assert reports[0] == reports[1]
    assert reports[0]["samples"] == 6
    assert reports[0]["mean_ms"] == 5
    assert reports[0]["p95_ms"] == reports[0]["max_ms"] == 13


@pytest.mark.parametrize("queries", [("repeat", "other", "repeat"), ("repeat",) * 3])
def test_a1_duplicate_query_occurrences_are_all_counted(monkeypatch, queries):
    result = scripted_measure(monkeypatch, queries, 7, 3, list(range(21)))
    assert result["samples"] == 21
    for query, occurrences in Counter(queries).items():
        assert result["per_query"][query]["samples"] == occurrences * 7
    assert result["mean_ms"] == 10
    assert result["p95_ms"] == 19


def test_a1_single_measured_call_excludes_all_preceding_work(monkeypatch):
    result = scripted_measure(monkeypatch, ("single",), 1, 6, [0])
    assert result["samples"] == 1
    assert all(result[key] == 0 for key in ("mean_ms", "p50_ms", "p95_ms", "max_ms"))


def test_a2_tiny_public_cli_reconciles_samples_and_preserves_inputs(tmp_path):
    # Real unmocked application and clock, explicitly synthetic four-family catalogue.
    index = tmp_path / "tiny catalogue"
    index.mkdir()
    products = [
        Product(
            f"synthetic:accounting:{i}", f"Synthetic Accounting {i}",
            variants=[Variant(f"sku-{i}", f"Synthetic {i}", f"https://example.test/{i}")],
        ).to_dict()
        for i in range(4)
    ]
    source = index / "products.json"
    source.write_text(json.dumps(products), encoding="utf-8")
    knowledge = tmp_path / "empty knowledge"
    knowledge.mkdir()
    # Compare actual bytes, including original sources and genuine repository knowledge.
    originals = [source, *sorted((PROJECT_ROOT / "src/search").glob("*.py"))]
    originals += sorted(p for p in (PROJECT_ROOT / "knowledge").iterdir() if p.is_file())
    originals += [PROJECT_ROOT / "tests/fixtures/feed_sample.xml"]
    before = {path: path.read_bytes() for path in originals}
    output = tmp_path / "accounting.json"
    process = subprocess.run(
        [
            sys.executable, "-m", "search.bench", "--index", str(index),
            "--knowledge-dir", str(knowledge), "--iterations", "3", "--warmup", "2",
            "--output", str(output),
        ],
        cwd=tmp_path, env=os.environ.copy(), capture_output=True, text=True, timeout=60,
    )
    assert process.returncode == 0, process.stderr
    report = json.loads(process.stdout)
    assert report == json.loads(output.read_text())
    assert report["catalogue"]["products"] == report["catalogue"]["variants"] == 4
    assert report["catalogue"]["sha256"] == hashlib.sha256(before[source]).hexdigest()
    assert report["config"]["iterations"] == 3
    assert report["config"]["warmup_rounds"] == 2
    for component in ("suggest", "search"):
        queries = report["config"][f"{component}_queries"]
        result = report[component]
        expected = {query: row["samples_ms"] for query, row in result["per_query"].items()}
        assert_accounting(result, expected)
        assert result["samples"] == 3 * len(queries)
        assert Counter({query: len(values) for query, values in expected.items()}) == {
            query: 3 * count for query, count in Counter(queries).items()
        }
        assert result["cold_first_call_ms"] >= 0
    assert before == {path: path.read_bytes() for path in originals}
    assert list(index.iterdir()) == [source]
    assert not list(knowledge.iterdir())
