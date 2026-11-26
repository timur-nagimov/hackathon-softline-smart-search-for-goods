"""Synthetic arithmetic controls and real retained-profile integration; no new benchmark."""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

from search.operating_cost import (
    PROFILE_SHA256,
    estimate_cost,
    main,
    profile_cost,
    render_markdown,
)

ROOT = Path(__file__).resolve().parents[1]
PROFILE = ROOT / "reports/search-profile.json"
ASSUMPTIONS = dict(core_hour_price=3.6, monthly_fixed=27, queries_per_month=9000)


def test_a1_independent_arithmetic_and_nearest_rank():
    # Synthetic 1/2/3/4 CPU seconds: hand-computed mean = 2.5, p50 = 2, p95 = 4.
    result = estimate_cost([4000, 1000, 3000, 2000], ASSUMPTIONS)
    assert result["count"] == 4
    mean = result["statistics"]["mean"]
    assert mean == pytest.approx(dict(
        cpu_core_seconds_per_query=2.5,
        allocated_compute_per_1000=2.5,
        fixed_amortization_per_1000=3,
        modeled_total_per_1000=5.5,
        monthly_compute=22.5,
        monthly_fixed=27,
        modeled_monthly_total=49.5,
    ))
    assert result["statistics"]["p50"]["cpu_core_seconds_per_query"] == 2
    assert result["statistics"]["p95"]["cpu_core_seconds_per_query"] == 4
    assert result["statistics"]["max"]["monthly_compute"] == 36
    # At n=20 nearest-rank p95 is observation 19, not maximum or interpolation.
    assert estimate_cost(list(range(1, 21)), ASSUMPTIONS)["statistics"]["p95"][
        "cpu_core_seconds_per_query"
    ] == .019


def test_a1_real_reviewed_profile_recomputed_without_summary_statistics():
    raw = PROFILE.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == PROFILE_SHA256
    profile = json.loads(raw)
    samples = profile["cpu"]["after"]["samples_ms"]
    result = profile_cost(PROFILE, ASSUMPTIONS)
    assert len(samples) == result["count"] == 70
    assert result["statistics"]["mean"]["cpu_core_seconds_per_query"] == pytest.approx(.730086)
    assert result["statistics"]["p95"]["cpu_core_seconds_per_query"] == pytest.approx(1.486989)
    assert result["statistics"]["mean"]["modeled_monthly_total"] == pytest.approx(33.570774)
    provenance = result["provenance"]
    assert provenance["profile_sha256"] == hashlib.sha256(raw).hexdigest()
    assert provenance["catalog"]["expected_sha256"] == provenance["catalog"]["observed_sha256"]
    assert provenance["catalog"]["products"] == 12538
    assert provenance["catalog"]["variants"] == 136040
    assert provenance["policy"]["entry_point"] == "search.rank.search"
    assert provenance["policy"]["repetitions"] == 7
    assert len(provenance["policy"]["query_order"]) == 10
    assert provenance["sample_field"] == "cpu.after.samples_ms"


@pytest.mark.parametrize("samples", [None, [], ()])
def test_a2_missing_observations_are_unavailable(samples):
    result = estimate_cost(samples, ASSUMPTIONS)
    assert result["status"] == "unavailable"
    assert result["statistics"] is None
    assert result["assumptions"]["monthly_fixed"] == 27
    rendered = render_markdown(result)
    assert "compute and total costs unavailable" in rendered
    assert "| mean |" not in rendered


@pytest.mark.parametrize("samples", [
    [None], [True], [-1], [float("inf")], [float("nan")], [10**1000],
    [1000, "1s"], [{"value": 1, "unit": "seconds"}],
    {"samples_ms": [1]}, "1000", [1000, {"cpu_seconds": 1}],
])
def test_a2_reject_invalid_or_mixed_units(samples):
    with pytest.raises(ValueError):
        estimate_cost(samples, ASSUMPTIONS)


@pytest.mark.parametrize("field", ASSUMPTIONS)
@pytest.mark.parametrize("value", [-1, float("nan"), float("inf"), True, "1", 10**1000])
def test_a2_invalid_assumptions_even_without_observations(field, value):
    with pytest.raises(ValueError):
        estimate_cost(None, {**ASSUMPTIONS, field: value})


def test_a2_zero_load_and_arithmetic_overflow():
    with pytest.raises(ValueError):
        estimate_cost([1000], {**ASSUMPTIONS, "queries_per_month": 0})
    with pytest.raises(ValueError):
        estimate_cost([1e308], {**ASSUMPTIONS, "core_hour_price": 1e308})


def test_a2_observed_zero_and_assumed_zero_price_are_distinct_from_missing():
    assumptions = {**ASSUMPTIONS, "core_hour_price": 0}
    result = estimate_cost([1000], assumptions)
    assert result["statistics"]["mean"]["allocated_compute_per_1000"] == 0
    assert result["statistics"]["mean"]["modeled_monthly_total"] == 27
    rendered = render_markdown(result)
    assert "zero price is an explicit assumption" in rendered
    assert "Host operating cost remains modeled" in rendered
    assert estimate_cost([0], ASSUMPTIONS)["status"] == "modeled"
    assert estimate_cost([0], ASSUMPTIONS)["count"] == 1


@pytest.mark.parametrize("change", ["wall_only", "empty_cpu", "mixed_units", "tamper"])
def test_a2_cli_rejects_unreviewed_profile_without_writing_report(tmp_path, change):
    data = json.loads(PROFILE.read_bytes())
    if change == "wall_only":
        del data["cpu"]
    elif change == "empty_cpu":
        data["cpu"]["after"]["samples_ms"] = []
    elif change == "mixed_units":
        data["cpu"]["after"]["samples_ms"][0] = "1s"
    else:
        data["wall"]["after"]["mean_ms"] = 0
    path = tmp_path / "unreviewed.json"
    path.write_text(json.dumps(data))
    output = tmp_path / "report.md"
    with pytest.raises(SystemExit) as exc:
        main(["--profile", str(path), "--core-hour-price", "0", "--monthly-fixed", "27",
              "--queries-per-month", "9000", "--output", str(output)])
    assert exc.value.code == 2
    assert not output.exists()


def test_a1_real_module_cli_from_other_cwd(tmp_path):
    output = tmp_path / "scenario.md"
    process = subprocess.run([
        sys.executable, "-m", "search.operating_cost", "--profile", str(PROFILE),
        "--core-hour-price", "3.6", "--monthly-fixed", "27", "--queries-per-month", "9000",
        "--output", str(output),
    ], cwd=tmp_path, capture_output=True, text=True, check=True)
    assert "Wrote modeled scenario" in process.stdout
    report = output.read_text()
    for text in [PROFILE_SHA256, "0.730086", "1.486989", "process CPU milliseconds",
                 "query_order", "shared runner", "not a future upper bound", "not monthly",
                 "Monthly compute =", "no external model token request", "not wall latency"]:
        assert text.lower() in report.lower()


@pytest.mark.parametrize("option,value", [
    ("--queries-per-month", "0"), ("--core-hour-price", "nan"), ("--monthly-fixed", "-1"),
])
def test_a2_cli_rejects_invalid_assumptions(tmp_path, option, value):
    output = tmp_path / "scenario.md"
    arguments = ["--profile", str(PROFILE), "--core-hour-price", "0", "--monthly-fixed", "27",
                 "--queries-per-month", "9000", "--output", str(output)]
    arguments[arguments.index(option) + 1] = value
    with pytest.raises(SystemExit) as exc:
        main(arguments)
    assert exc.value.code == 2
    assert not output.exists()
