"""Synthetic trace inputs exercise the actual public aggregation entry point."""

import json
from concurrent.futures import ThreadPoolExecutor

import pytest

from search.agent.telemetry import AgentTelemetry


def trace(**changes):
    return {
        "fast_path": True,
        "latency_ms": 100,
        "llm_calls": 0,
        "prompt_tokens": 0,
        "completion_tokens": 0,
        "cost_rub": 0,
        "cache_hits": 0,
        **changes,
    }


def test_a1_known_traces():
    telemetry = AgentTelemetry()
    telemetry.observe(trace())
    telemetry.observe(trace(latency_ms=200))
    telemetry.observe(trace(
        latency_ms=900, fast_path=False, cost_rub=.03, cache_hits=1,
        llm_calls=2, prompt_tokens=120, completion_tokens=35,
    ))
    snapshot = telemetry.snapshot()
    assert snapshot == {
        "requests": 3,
        "fast_path_share": 2 / 3,
        "cache_hits": 1,
        "llm_calls": 2,
        "prompt_tokens": 120,
        "completion_tokens": 35,
        "cost_rub_total": .03,
        "cost_rub_per_query": .01,
        "latency_p50_ms": 200,
        "latency_p95_ms": 900,
        "agent_latency_p95_ms": 900,
        "retained_samples": 3,
        "agent_retained_samples": 1,
        "quantile_method": "nearest_rank",
        "population": "actual_demo_requests",
        "max_samples": 1000,
    }


def test_a2_window_lifetime_isolation_and_atomic_nan_rejection():
    telemetry = AgentTelemetry(max_samples=2)
    other = AgentTelemetry(max_samples=2)
    empty = other.snapshot()
    for latency in (900, 200, 100):
        telemetry.observe(trace(latency_ms=latency, cost_rub=.01, llm_calls=1))
    before = telemetry.snapshot()
    assert before["requests"] == 3
    assert before["retained_samples"] == 2
    assert before["latency_p95_ms"] == 200
    assert before["latency_p50_ms"] == 100
    assert before["llm_calls"] == 3
    assert before["cost_rub_total"] == pytest.approx(.03)
    with pytest.raises(ValueError):
        telemetry.observe(trace(latency_ms=float("nan"), cost_rub=25, cache_hits=3))
    assert telemetry.snapshot() == before
    assert other.snapshot() == empty


def test_empty_and_zero_observations():
    telemetry = AgentTelemetry(1)
    empty = telemetry.snapshot()
    assert empty["requests"] == empty["retained_samples"] == 0
    for key in ("latency_p50_ms", "latency_p95_ms", "agent_latency_p95_ms",
                "fast_path_share", "cost_rub_per_query"):
        assert empty[key] is None
    assert empty["cost_rub_total"] == empty["cache_hits"] == 0
    telemetry.observe(trace(latency_ms=0))
    observed = telemetry.snapshot()
    assert observed["latency_p95_ms"] == observed["cost_rub_per_query"] == 0
    assert observed["fast_path_share"] == 1
    assert observed["agent_latency_p95_ms"] is None
    json.dumps(observed, allow_nan=False)


def test_nearest_rank_and_agent_subset_share_recent_window():
    telemetry = AgentTelemetry(20)
    # Reverse arrival order ensures the quantile is sorted, and p95 excludes the maximum.
    for latency in range(20, 0, -1):
        telemetry.observe(trace(latency_ms=latency, fast_path=latency % 2 == 0))
    snapshot = telemetry.snapshot()
    assert snapshot["latency_p50_ms"] == 10
    assert snapshot["latency_p95_ms"] == 19
    assert snapshot["agent_latency_p95_ms"] == 19
    assert snapshot["agent_retained_samples"] == 10
    for _ in range(20):
        telemetry.observe(trace(latency_ms=4))
    assert telemetry.snapshot()["agent_retained_samples"] == 0
    assert telemetry.snapshot()["agent_latency_p95_ms"] is None
    assert telemetry.snapshot()["fast_path_share"] == .75


@pytest.mark.parametrize("max_samples", [0, -1, True, False, 2.0, "2", None, float("inf")])
def test_invalid_capacity(max_samples):
    with pytest.raises(ValueError):
        AgentTelemetry(max_samples)


@pytest.mark.parametrize("field", ["latency_ms", "cost_rub"])
@pytest.mark.parametrize("value", [
    -1, float("nan"), float("inf"), -float("inf"), True, None, "0", [], {}, 10**1000,
])
def test_invalid_numbers_are_atomic(field, value):
    telemetry = AgentTelemetry()
    telemetry.observe(trace())
    before = telemetry.snapshot()
    with pytest.raises(ValueError):
        telemetry.observe(trace(**{field: value}))
    assert telemetry.snapshot() == before


@pytest.mark.parametrize("field", [
    "llm_calls", "prompt_tokens", "completion_tokens", "cache_hits",
])
@pytest.mark.parametrize("value", [-1, 1.0, True, None, "1", float("nan"), float("inf")])
def test_invalid_counters_are_atomic(field, value):
    telemetry = AgentTelemetry()
    telemetry.observe(trace())
    before = telemetry.snapshot()
    with pytest.raises(ValueError):
        telemetry.observe(trace(**{field: value}))
    assert telemetry.snapshot() == before


@pytest.mark.parametrize("value", [1, 0, "false", None, []])
def test_fast_path_requires_boolean(value):
    with pytest.raises(ValueError):
        AgentTelemetry().observe(trace(fast_path=value))


@pytest.mark.parametrize("field", list(trace()))
def test_missing_required_fields(field):
    payload = trace()
    del payload[field]
    with pytest.raises(ValueError):
        AgentTelemetry().observe(payload)


@pytest.mark.parametrize("payload", [None, [], "trace", 1])
def test_trace_requires_dictionary(payload):
    with pytest.raises(ValueError):
        AgentTelemetry().observe(payload)


def test_overflow_does_not_partially_update():
    telemetry = AgentTelemetry()
    telemetry.observe(trace(cost_rub=1e308))
    before = telemetry.snapshot()
    with pytest.raises(ValueError, match="overflow"):
        telemetry.observe(trace(cost_rub=1e308, llm_calls=9))
    assert telemetry.snapshot() == before


def test_no_trace_retention_or_snapshot_aliases():
    telemetry = AgentTelemetry()
    payload = trace(understood={"query": "private query"}, notes=["secret"])
    telemetry.observe(payload)
    payload["latency_ms"] = 5000
    snapshot = telemetry.snapshot()
    snapshot["requests"] = 9000
    fresh = telemetry.snapshot()
    assert fresh["requests"] == 1
    assert fresh["latency_p95_ms"] == 100
    assert "private query" not in repr(vars(telemetry))
    assert "secret" not in repr(vars(telemetry))


def test_concurrent_observations_and_snapshots():
    telemetry = AgentTelemetry(31)

    def observe_and_read(index):
        telemetry.observe(trace(
            fast_path=index % 2 == 0, latency_ms=index,
            llm_calls=1, prompt_tokens=3, completion_tokens=2, cost_rub=.125, cache_hits=1,
        ))
        snapshot = telemetry.snapshot()
        count = snapshot["requests"]
        assert snapshot["llm_calls"] == snapshot["cache_hits"] == count
        assert snapshot["prompt_tokens"] == count * 3
        assert snapshot["completion_tokens"] == count * 2
        assert snapshot["cost_rub_total"] == count * .125
        assert snapshot["retained_samples"] == min(count, 31)

    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(observe_and_read, range(1000)))
    snapshot = telemetry.snapshot()
    assert snapshot["requests"] == 1000
    assert snapshot["fast_path_share"] == .5
    assert snapshot["cost_rub_per_query"] == .125
