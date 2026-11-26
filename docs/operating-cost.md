# Operating-cost scenarios from retained CPU measurements

Run this standalone command from the checkout; it exits after writing the scenario:

```bash
uv run --offline --no-sync python -m search.operating_cost \
  --profile reports/search-profile.json \
  --core-hour-price 3.6 --monthly-fixed 27 --queries-per-month 9000 \
  --output data/operating-cost-example.md
```

Create the output parent directory first if needed. All three numbers are required and
explicitly hypothetical: 3.6 common currency units (CU) per CPU core-hour, 27 CU fixed
allocation/month, 9,000 queries/month. No cloud/hardware price is assumed or fetched.
Use the same currency for both price inputs; the CLI does not perform currency conversion.
The command does not read the full catalog, rerun a benchmark, call search or contact a model.

The input is the reviewed T-1132 report merged in `eb91f1f`, with exact SHA-256
`07578814fb7f246c70f8503cd2384775f0b9fc46f3d397424828fc92af69d33f`.
The CLI verifies that digest against a code-pinned expected value before consuming anything.
It deliberately accepts only that reviewed artifact; a future profile requires a reviewed
update to this pin and its tests, rather than automatic trust in a new file's claims.
Copying the report to a different location preserves its validity; reformatting changes its
hash and is rejected. This is artifact integrity verification, not a new measurement of the
current source tree. The generated scenario includes the observed input hash, candidate rank
hash, environment, complete runtime policy and catalog expected/observed hashes.

Only `cpu.after.samples_ms` is consumed: 70 actual warmed candidate calls, ten ordered manual
queries repeated seven times, one worker and concurrency one. These are process CPU
milliseconds measured with `time.process_time_ns()` divided by 1e6. The original harness in
`tests/test_rank_performance_parity.py` records CPU and wall separately. The catalog had
12,538 products and 136,040 SKU, with independently expected feed/index hashes matching the
reported observations. No catalog copy is needed to recompute this scenario from the report.
No before/after savings claim or comparison to a different measurement population is made.

For the example assumptions, recomputation from the retained values yields:

| Resource statistic | Core-seconds/query | Compute CU/1000 | Fixed CU/1000 | Total CU/1000 | Monthly compute CU | Monthly total CU |
| --- | --- | --- | --- | --- | --- | --- |
| Mean | 0.730086 | 0.730086 | 3 | 3.730086 | 6.570774 | 33.570774 |
| Nearest-rank p95 | 1.486989 | 1.486989 | 3 | 4.486989 | 13.382901 | 40.382901 |

The generated report also shows nearest-rank p50 and observed maximum. Nearest rank is
sorted observation `ceil(p × n)` (one-based), without interpolation. The mean describes this
ten-query sample mix, not measured production traffic. Quantile/max monthly rows are
illustrative allocations if every query consumed that resource amount; they are not monthly
cost percentiles or forecast bounds. An observed maximum does not bound future queries.

For any row, let `s` be core-seconds/query, `P` the assumed CU/core-hour, `F` fixed CU/month,
and `Q > 0` queries/month:

```text
allocated_compute_per_1000 = s / 3600 * P * 1000
fixed_amortization_per_1000 = F / Q * 1000
modeled_total_per_1000 = allocated_compute_per_1000 + fixed_amortization_per_1000
monthly_compute = s / 3600 * P * Q
modeled_monthly_total = monthly_compute + F
```

This is CPU resource allocation under an assumed linear billing model, not an actual bill.
The shared macOS arm64 runner had no CPU affinity or exclusive resource reservation. Warmup,
catalog loading, profiling and comparison serialization were excluded. HTTP overhead,
reserved/idle capacity, memory, storage, networking and operations were not measured here;
the fixed input is only the user's chosen allocation for such costs. Avoid double-counting
CPU already included in the fixed allocation. No HTTP latency, capacity or SLA conclusion
follows. The rule-only search path makes no external model token request; host operating
cost remains modeled. Revenue and causal conversion effects are outside this calculation.

Python callers can use the pure `estimate_cost(cpu_ms_samples, assumptions) -> dict` function.
The assumptions mapping requires `core_hour_price`, `monthly_fixed`, `queries_per_month`.
Samples must be a list/tuple of numeric process CPU milliseconds; no strings, unit-tagged
objects, booleans or wall-time substitutes are accepted. Returned statistics retain Python
numeric precision; calculated Markdown cells use 12 significant digits, with unrounded
assumptions separately recorded. Both price inputs may legitimately be zero, explicitly as
assumptions. A measured zero CPU sample remains an observation subject to clock resolution.

`None` or an empty sample collection returns `status="unavailable"`, `statistics=None`;
the renderer states that compute and total costs are unavailable while retaining the fixed
assumption. Negative/nonfinite observations or assumptions, zero/negative monthly load and
arithmetic overflow raise `ValueError`. Missing assumption keys raise `KeyError`. The CLI
rejects invalid inputs with exit status 2 before writing an output. A changed/missing CPU or
wall-only report also fails the reviewed hash check; no wall-time fallback exists.

Verification: `uv run --offline --no-sync pytest -q tests/test_operating_cost.py` checks
independent hand arithmetic (1/2/3/4-second synthetic observations), quantile boundary n=20,
the real retained profile and module CLI from another working directory. Negative controls
cover missing/empty observations, mixed units, malformed and nonfinite values, overflow,
zero load, assumed zero price with separate fixed cost, and modified/unreviewed artifacts.
These tests do not run a full-catalog benchmark or change frozen evaluation data.
