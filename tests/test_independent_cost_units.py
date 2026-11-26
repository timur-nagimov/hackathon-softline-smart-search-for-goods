"""Independent synthetic dimensional oracles; retained-profile CLI, no new timing."""

import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path

import pytest

from search.operating_cost import estimate_cost, profile_cost, render_markdown

ROOT = Path(__file__).resolve().parents[1]
PROFILE = ROOT / "reports/search-profile.json"
PROFILE_DIGEST = "07578814fb7f246c70f8503cd2384775f0b9fc46f3d397424828fc92af69d33f"
SAMPLES_MS = [0.125, 0.375, 0.375, 1.125]
ASSUMPTIONS = dict(core_hour_price=72, monthly_fixed=11, queries_per_month=80000)


def test_a1_fractional_milliseconds_and_per_request_units():
    # Sum = 2 ms, n = 4: mean = .5 ms = .0005 core-seconds/query.
    # 72 CU/core-hour = .02 CU/core-second, hence .00001 CU/query.
    expected = {
        "mean": (.0005, .01, .1475, .8, 11.8),
        "p50": (.000375, .0075, .145, .6, 11.6),
        "p95": (.001125, .0225, .16, 1.8, 12.8),
        "max": (.001125, .0225, .16, 1.8, 12.8),
    }
    samples, assumptions = list(SAMPLES_MS), dict(ASSUMPTIONS)
    result = estimate_cost(samples, assumptions)
    assert result["status"] == "modeled"
    assert result["count"] == 4
    for name, (seconds, compute, total, monthly, monthly_total) in expected.items():
        assert result["statistics"][name] == pytest.approx(dict(
            cpu_core_seconds_per_query=seconds,
            allocated_compute_per_1000=compute,
            fixed_amortization_per_1000=.1375,
            modeled_total_per_1000=total,
            monthly_compute=monthly,
            monthly_fixed=11,
            modeled_monthly_total=monthly_total,
        ))
    mean = result["statistics"]["mean"]
    assert mean["allocated_compute_per_1000"] / 1000 == pytest.approx(.00001)
    assert mean["modeled_total_per_1000"] / 1000 == pytest.approx(.0001475)
    assert samples == SAMPLES_MS
    assert assumptions == ASSUMPTIONS
    json.dumps(result, allow_nan=False)


def test_a1_permutation_and_repeated_cohort_do_not_change_allocations():
    original = estimate_cost(SAMPLES_MS, ASSUMPTIONS)
    permuted = estimate_cost([.375, 1.125, .125, .375], ASSUMPTIONS)
    assert permuted == original
    repeated = estimate_cost(tuple(SAMPLES_MS * 7), ASSUMPTIONS)
    assert repeated["count"] == 28
    assert repeated["statistics"] == original["statistics"]


@pytest.mark.parametrize("field", ASSUMPTIONS)
def test_a1_independent_assumption_changes(field):
    base = estimate_cost(SAMPLES_MS, ASSUMPTIONS)["statistics"]
    changed = estimate_cost(SAMPLES_MS, {**ASSUMPTIONS, field: ASSUMPTIONS[field] * 2})
    for name, before in base.items():
        after = changed["statistics"][name]
        assert after["cpu_core_seconds_per_query"] == before["cpu_core_seconds_per_query"]
        compute_factor = 2 if field == "core_hour_price" else 1
        monthly_factor = 2 if field in {"core_hour_price", "queries_per_month"} else 1
        fixed_factor = 2 if field == "monthly_fixed" else 1
        amortization_factor = fixed_factor / (2 if field == "queries_per_month" else 1)
        assert after["allocated_compute_per_1000"] == pytest.approx(
            before["allocated_compute_per_1000"] * compute_factor)
        assert after["monthly_compute"] == pytest.approx(before["monthly_compute"] * monthly_factor)
        assert after["monthly_fixed"] == before["monthly_fixed"] * fixed_factor
        assert after["fixed_amortization_per_1000"] == pytest.approx(
            before["fixed_amortization_per_1000"] * amortization_factor)
        assert after["modeled_total_per_1000"] == pytest.approx(
            after["allocated_compute_per_1000"] + after["fixed_amortization_per_1000"])
        assert after["modeled_monthly_total"] == pytest.approx(
            after["monthly_compute"] + after["monthly_fixed"])


@pytest.mark.parametrize("field", ASSUMPTIONS)
@pytest.mark.parametrize("bad", [False, None, float("-inf"), "72 CU", -0.125])
def test_a1_invalid_assumptions_rejected_with_named_error(field, bad):
    with pytest.raises(ValueError, match=field + " must be finite"):
        estimate_cost(SAMPLES_MS, {**ASSUMPTIONS, field: bad})


def test_a1_zero_and_unavailable_are_distinct():
    zero = estimate_cost([0, 0, 0], {**ASSUMPTIONS, "monthly_fixed": 0})
    assert zero["count"] == 3
    assert zero["status"] == "modeled"
    assert all(value == 0 for row in zero["statistics"].values() for value in row.values())
    for absent in (None, [], ()):
        result = estimate_cost(absent, ASSUMPTIONS)
        assert result["status"] == "unavailable"
        assert result["statistics"] is None
    with pytest.raises(ValueError, match="queries_per_month"):
        estimate_cost(SAMPLES_MS, {**ASSUMPTIONS, "queries_per_month": -0.0})
    with pytest.raises(ValueError, match="CPU milliseconds"):
        estimate_cost([.125, False], ASSUMPTIONS)


@pytest.mark.parametrize("bad", [True, None, float("inf"), float("nan"), -.125, "0.375"])
def test_a1_mixed_fractional_cohort_rejects_invalid_observation(bad):
    with pytest.raises(ValueError, match="CPU milliseconds"):
        estimate_cost([.125, bad, .375], ASSUMPTIONS)


def test_a1_finite_inputs_with_nonfinite_derived_cost_fail_clearly():
    # Fixed amortization would overflow despite each assumption being finite.
    with pytest.raises(ValueError, match="fixed_amortization_per_1000 must be finite"):
        estimate_cost(SAMPLES_MS, {**ASSUMPTIONS, "queries_per_month": 1e-320})


def test_a2_reviewed_profile_and_real_cli_preserve_bytes_and_honesty(tmp_path):
    raw = PROFILE.read_bytes()
    assert len(raw) == 119164
    assert hashlib.sha256(raw).hexdigest() == PROFILE_DIGEST
    # argparse declares floats, so keep its numeric representation in the render oracle.
    result = profile_cost(PROFILE, {key: float(value) for key, value in ASSUMPTIONS.items()})
    samples = json.loads(raw)["cpu"]["after"]["samples_ms"]
    # Independent summation; no use of retained summary mean or wall measurements.
    seconds = math.fsum(samples) / len(samples) / 1000
    assert result["count"] == len(samples) == 70
    assert result["statistics"]["mean"]["cpu_core_seconds_per_query"] == pytest.approx(seconds)
    assert result["statistics"]["mean"]["monthly_compute"] == pytest.approx(seconds * 1600)
    output = tmp_path / "scenario.md"
    command = [sys.executable, "-m", "search.operating_cost", "--profile", str(PROFILE),
               "--core-hour-price", "72", "--monthly-fixed", "11",
               "--queries-per-month", "80000", "--output", str(output)]
    process = subprocess.run(command, cwd=tmp_path, capture_output=True, text=True, check=True)
    assert process.stdout == f"Wrote modeled scenario to {output}\n"
    assert output.read_text() == render_markdown(result)
    for phrase in ("user-supplied hypothetical assumptions", "not a hardware/cloud quote",
                   "No revenue or conversion inference", "not capacity, HTTP latency or SLA",
                   "not monthly percentiles", "CPU time is not wall latency", PROFILE_DIGEST):
        assert phrase in output.read_text()
    # Rejected assumptions must not clobber an existing destination.
    for option, value, diagnostic in (
        ("--monthly-fixed", "inf", "monthly_fixed must be finite"),
        ("--core-hour-price", "-0.125", "core_hour_price must be finite"),
        ("--queries-per-month", "nan", "queries_per_month must be finite"),
        ("--queries-per-month", "0", "queries_per_month must be finite"),
    ):
        invalid = command.copy()
        invalid[invalid.index(option) + 1] = value
        output.write_text("prior report\n")
        rejected = subprocess.run(invalid, cwd=tmp_path, capture_output=True, text=True)
        assert rejected.returncode == 2
        assert diagnostic in rejected.stderr
        assert output.read_text() == "prior report\n"
    assert PROFILE.read_bytes() == raw
