"""Illustrative resource allocation from retained CPU samples, never an actual bill."""

import argparse
import hashlib
import json
import math
from pathlib import Path
from statistics import fmean

# Reviewed T-1132 artifact, merged in eb91f1f. A new measurement needs a new review.
PROFILE_SHA256 = "07578814fb7f246c70f8503cd2384775f0b9fc46f3d397424828fc92af69d33f"


def _number(value, name, *, positive=False):
    try:
        valid = (
            not isinstance(value, bool)
            and isinstance(value, (int, float))
            and math.isfinite(value)
            and (value > 0 if positive else value >= 0)
        )
    except OverflowError:
        valid = False
    if not valid:
        raise ValueError(f"{name} must be finite and {'positive' if positive else 'nonnegative'}")
    return value


def estimate_cost(cpu_ms_samples, assumptions) -> dict:
    """Use numeric process CPU milliseconds only; prices share one caller-chosen currency.

    Required assumptions: core_hour_price (currency/core-hour), monthly_fixed
    (currency/month), queries_per_month (>0). None/empty samples mean unavailable;
    malformed observations raise ValueError. No wall-time fallback or billing inference.
    """
    price = _number(assumptions["core_hour_price"], "core_hour_price")
    fixed = _number(assumptions["monthly_fixed"], "monthly_fixed")
    load = _number(assumptions["queries_per_month"], "queries_per_month", positive=True)
    normalized = dict(core_hour_price=price, monthly_fixed=fixed, queries_per_month=load)
    if cpu_ms_samples is None or cpu_ms_samples == []:
        return dict(status="unavailable", count=0, assumptions=normalized, statistics=None)
    if not isinstance(cpu_ms_samples, (list, tuple)):
        raise ValueError("cpu_ms_samples must contain only numeric process CPU milliseconds")
    if not cpu_ms_samples:
        return dict(status="unavailable", count=0, assumptions=normalized, statistics=None)
    samples = sorted(_number(x, "CPU milliseconds") for x in cpu_ms_samples)
    try:
        resources = {
            "mean": fmean(samples) / 1000,
            "p50": samples[math.ceil(.50 * len(samples)) - 1] / 1000,
            "p95": samples[math.ceil(.95 * len(samples)) - 1] / 1000,
            "max": samples[-1] / 1000,
        }
        statistics = {}
        for name, seconds in resources.items():
            compute = seconds / 3600 * price * 1000
            amortized = fixed / load * 1000
            monthly_compute = seconds / 3600 * price * load
            row = dict(
                cpu_core_seconds_per_query=seconds,
                allocated_compute_per_1000=compute,
                fixed_amortization_per_1000=amortized,
                modeled_total_per_1000=compute + amortized,
                monthly_compute=monthly_compute,
                monthly_fixed=fixed,
                modeled_monthly_total=monthly_compute + fixed,
            )
            for key, value in row.items():
                _number(value, key)
            statistics[name] = row
    except OverflowError as exc:
        raise ValueError("cost arithmetic overflow") from exc
    return dict(status="modeled", count=len(samples), assumptions=normalized, statistics=statistics)


def profile_cost(path, assumptions) -> dict:
    """Read the reviewed artifact byte-for-byte; do not trust summary means or wall times."""
    raw = Path(path).read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != PROFILE_SHA256:
        raise ValueError(f"profile SHA-256 mismatch: expected {PROFILE_SHA256}, observed {digest}")
    profile = json.loads(raw)
    result = estimate_cost(profile["cpu"]["after"]["samples_ms"], assumptions)
    result["provenance"] = dict(
        profile_sha256=digest,
        sample_field="cpu.after.samples_ms",
        sample_unit="process CPU milliseconds (time.process_time_ns / 1e6)",
        candidate_rank_sha256=profile["candidate_rank_sha256"],
        environment=profile["environment"],
        policy=profile["policy"],
        catalog=profile["catalog"],
        limits=profile["limits"],
    )
    return result


def render_markdown(result) -> str:
    lines = [
        "# Illustrative operating-cost scenario",
        "",
        "Prices and monthly load below are user-supplied hypothetical assumptions in one common "
        "currency unit (CU). They are not a hardware/cloud quote or an actual bill.",
        "",
        "Assumptions: `" + json.dumps(result["assumptions"], allow_nan=False) + "`.",
        "A zero price is an explicit assumption; it does not demonstrate free hosting.",
        "",
    ]
    if result["status"] == "unavailable":
        lines += ["CPU observations unavailable; compute and total costs unavailable."]
    else:
        lines += [
            f"Observed calls: {result['count']}. CPU units: core-seconds/query.",
            "Quantiles use nearest rank ceil(p × n); recomputed from retained samples.",
            "",
            "| Statistic | CPU s/query | Compute CU/1000 | Fixed CU/1000 | Total CU/1000 "
            "| Monthly compute CU | Monthly fixed CU | Monthly total CU |",
            "| --- | --- | --- | --- | --- | --- | --- | --- |",
        ]
        for name, row in result["statistics"].items():
            values = (str(v) if key == "monthly_fixed" else format(v, ".12g")
                      for key, v in row.items())
            lines.append("| " + name + " | " + " | ".join(values) + " |")
        lines += ["", "Calculated table values use 12 significant digits; assumptions "
                  "above retain their supplied numeric values. Observed zero CPU time, if present, "
                  "is subject to measurement resolution and does not imply zero host cost."]
    lines += [
        "",
        "Let s = CPU core-seconds/query, P = CU/core-hour, F = CU/month fixed, "
        "Q = assumed queries/month (>0). Compute/1000 = s/3600 × P × 1000; "
        "fixed/1000 = F/Q × 1000; total/1000 = compute/1000 + fixed/1000. "
        "Monthly compute = s/3600 × P × Q; monthly total = monthly compute + F.",
        "",
        "The mean represents this measured query mix. Quantile/max rows are illustrative "
        "allocations if every call consumed that resource amount, not monthly percentiles "
        "or predicted bills. Observed maximum is not a future upper bound.",
        "",
        "Scope: warmed in-process rule-only search; no external model token request. "
        "Host operating cost remains modeled. Shared runner, no exclusive reservation or "
        "CPU affinity: these observations are not capacity, HTTP latency or SLA estimates. "
        "CPU time is not wall latency. Loading, warmup, profiling and comparison serialization "
        "are excluded. Idle/reserved capacity, memory, storage, network, API overhead and "
        "operations require separate assumptions; F is only the caller's chosen allocation. "
        "Avoid double-counting CPU already included in F. No revenue or conversion inference.",
    ]
    if "provenance" in result:
        lines += ["", "Exact input and runtime/sample population:", "", "```json",
                  json.dumps(result["provenance"], ensure_ascii=False, indent=2), "```"]
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", required=True, type=Path)
    parser.add_argument("--core-hour-price", required=True, type=float)
    parser.add_argument("--monthly-fixed", required=True, type=float)
    parser.add_argument("--queries-per-month", required=True, type=float)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        result = profile_cost(args.profile, dict(
            core_hour_price=args.core_hour_price,
            monthly_fixed=args.monthly_fixed,
            queries_per_month=args.queries_per_month,
        ))
        report = render_markdown(result)
        if args.output.resolve() == args.profile.resolve():
            raise ValueError("output must differ from input profile")
        args.output.write_text(report, encoding="utf-8")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    print(f"Wrote {result['status']} scenario to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
