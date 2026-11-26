"""Benchmark method and CLI checks; fixture timings are not production evidence."""

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest

import search.bench as module
from search.models import Product, Variant


@pytest.fixture
def index(tmp_path):
    # Explicitly synthetic catalogue, used only to verify reporting mechanics.
    product = Product(
        "synthetic:bench",
        "Synthetic Bench",
        variants=[Variant("sku", "Synthetic Bench", "https://example.test/bench")],
    )
    path = tmp_path / "index"
    path.mkdir()
    (path / "products.json").write_text(json.dumps([product.to_dict()]), encoding="utf-8")
    return path


def test_a3_nearest_rank_and_warmup_exclusion(monkeypatch):
    ticks = iter([0, 1_000_000, 10_000_000, 12_000_000, 20_000_000, 24_000_000])
    monkeypatch.setattr(module, "perf_counter_ns", lambda: next(ticks))
    calls = []
    report = module.measure(calls.append, ("query",), iterations=2, warmup=1)
    assert calls == ["query"] * 4
    assert report["cold_first_call_ms"] == 1
    assert report["p95_ms"] == 4
    assert report["p50_ms"] == 3
    assert report["per_query"]["query"]["samples_ms"] == [2, 4]


def test_a3_catalogue_machine_and_unavailable_search(index, monkeypatch):
    monkeypatch.setitem(sys.modules, "search.rank", None)
    report = module.benchmark(index, iterations=2, warmup=1)
    assert report["catalogue"]["products"] == report["catalogue"]["variants"] == 1
    assert (
        report["catalogue"]["sha256"]
        == hashlib.sha256((index / "products.json").read_bytes()).hexdigest()
    )
    assert report["knowledge_sha256"]["aliases.yaml"]
    assert report["machine"]["python"]
    assert report["measured_at"]
    assert report["suggest"]["samples"] == 2 * len(module.SUGGEST_QUERIES)
    assert report["suggest"]["p95_ms"] > 0
    assert report["search"]["status"] == "unavailable"
    assert "p95_ms" not in report["search"]
    json.dumps(report, allow_nan=False)


def test_a3_search_uses_real_contract_when_available(index, monkeypatch):
    # Fake timing target validates the benchmark's integration, not search performance.
    rank = ModuleType("search.rank")
    calls = []

    def search(query, products, **kwargs):
        calls.append((query, products, kwargs))
        return {"results": []}

    rank.search = search
    monkeypatch.setitem(sys.modules, "search.rank", rank)
    report = module.benchmark(index, iterations=1, warmup=1)
    assert report["search"]["status"] == "measured"
    assert report["search"]["samples"] == len(module.SEARCH_QUERIES)
    assert calls[0][1][0].product_key == "synthetic:bench"
    assert calls[0][2] == {"index_dir": index, "knowledge_dir": "knowledge", "limit": 10}


def test_a3_cli_one_shot_json(index, tmp_path):
    destination = tmp_path / "report.json"
    process = subprocess.run(
        [
            sys.executable,
            "-m",
            "search.bench",
            "--index",
            str(index),
            "--iterations",
            "1",
            "--warmup",
            "1",
            "--output",
            str(destination),
        ],
        capture_output=True,
        text=True,
        check=True,
        cwd=tmp_path,
        env=os.environ.copy(),
    )
    report = json.loads(process.stdout)
    assert report == json.loads(destination.read_text())
    assert report["catalogue"]["products"] == 1
    assert report["config"]["iterations"] == 1


@pytest.mark.parametrize(("iterations", "warmup"), [(0, 1), (1, 0), (-1, 1)])
def test_a3_invalid_sample_counts(iterations, warmup):
    with pytest.raises(ValueError, match="positive"):
        module.measure(lambda q: None, ("query",), iterations, warmup)


def test_a3_archived_genuine_full_catalogue_measurements():
    report = json.loads((Path(__file__).parents[1] / "reports/bench.json").read_text())
    assert report["catalogue"]["products"] == 12538
    assert report["catalogue"]["variants"] == 136040
    assert report["catalogue"]["build_metadata"]["source_sha256"] == (
        "27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148"
    )
    assert len(report["catalogue"]["sha256"]) == 64
    assert report["machine"]["platform"] and report["machine"]["python"]
    assert report["implementation_sha256"]["suggest.py"]
    result = report["suggest"]
    samples = [value for query in result["per_query"].values() for value in query["samples_ms"]]
    assert len(samples) == report["config"]["iterations"] * len(report["config"]["suggest_queries"])
    assert all(value > 0 for value in samples)
    assert module._stats(samples)["p95_ms"] == result["p95_ms"]
    assert 0 < result["p95_ms"] < 50
    assert result["cold_first_call_ms"] > 0
    if report["search"]["status"] == "unavailable":
        assert "p95_ms" not in report["search"]
