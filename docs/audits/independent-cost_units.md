# Independent operating-cost units audit — 2026-11-26

Task T-1322. Initially observed revision:
`b230867101a4912bcc44d483bac540d4174ac8a2`. Before final verification,
merged origin/main at `4dc5c05cedf5ceaf95afaa83e78efdb1f897f3cc` (fast-forward).
The production module and retained profile were unchanged across that merge.
Only the dedicated test and this report are audit changes.

## Inputs and dimensional oracle (A1)

All new CPU observations are **synthetic arithmetic controls**, not timings:
`[0.125, 0.375, 0.375, 1.125]` process CPU milliseconds. Their sum is 2 ms;
four observations give mean 0.5 ms = 0.0005 CPU core-seconds/request.
Nearest-rank median is 0.375 ms; p95 and maximum are 1.125 ms.

All prices and monthly loads are hypothetical: P = 72 CU/core-hour,
F = 11 CU/month, Q = 80,000 requests/month. No market quote or business
measurement is introduced. 72 / 3600 = 0.02 CU/core-second, so mean compute
cost/request = 0.0005 × 0.02 = 0.00001 CU. Fixed allocation/request is
11 / 80,000 = 0.0001375 CU. Total/request is 0.0001475 CU.

| Statistic | CPU seconds/request | Compute CU/1000 | Fixed CU/1000 | Total CU/1000 | Monthly compute CU | Monthly total CU |
| --- | --- | --- | --- | --- | --- | --- |
| mean | 0.0005 | 0.01 | 0.1375 | 0.1475 | 0.8 | 11.8 |
| p50 | 0.000375 | 0.0075 | 0.1375 | 0.145 | 0.6 | 11.6 |
| p95/max | 0.001125 | 0.0225 | 0.1375 | 0.16 | 1.8 | 12.8 |

Tests independently assert every row. Permuting observations changes nothing;
repeating the cohort seven times changes count from 4 to 28 without changing
allocations. Doubling P doubles compute terms only; doubling F doubles fixed
terms only; doubling Q doubles monthly compute and halves fixed allocation per
1000. Totals retain the correct sums and CPU resource estimates stay constant.
The input list and assumption mapping stay unchanged, and JSON rejects nonfinite
output. Named ValueErrors reject boolean, missing, nonnumeric, negative and
nonfinite assumptions/observations. A positive finite Q of `1e-320` produces
unrepresentable fixed allocation and is rejected with a named finite-value error.
Observed zero CPU with zero fixed allocation yields modeled zero; missing samples
yield unavailable estimates; zero monthly load is invalid.

The public interface has no CPU-count, utilization or concurrency argument.
Its priced core-hour allocation cannot establish purchased CPU capacity,
throughput, latency, SLA or required host count. No such parameter was invented.

## Retained profile and entry points (A2)

The existing reviewed `reports/search-profile.json` is genuine retained historical
measurement input, not a new observation made by this audit. Its historical
environment/population limits remain those in its provenance; this audit does not
revalidate the underlying measurement or historical feed. `profile_cost` selects
`cpu.after.samples_ms` (70 observations); the test independently sums those values,
without using stored summary means or wall times. All monetary assumptions remain
synthetic. At the chosen price/load, monthly compute equals CPU seconds/request
times 1600, as independently checked.

Public calls exercised by `tests/test_independent_cost_units.py`:

- `estimate_cost(samples, assumptions)` for every cohort/assumption case above.
- `profile_cost(PROFILE, assumptions)` for the retained profile.
- `render_markdown(result)` for exact CLI report comparison, using float assumptions
  to match argparse's declared float representation.
- From a separate temporary cwd:
  `python -m search.operating_cost --profile <absolute reports/search-profile.json> --core-hour-price 72 --monthly-fixed 11 --queries-per-month 80000 --output <temporary scenario.md>`.
  Exit 0, stdout `Wrote modeled scenario to <destination>`, report equals the API rendering.
- The same CLI with monthly fixed `inf`, core-hour price `-0.125`, queries/month
  `nan` or `0`: each exits 2, names the invalid assumption and preserves an existing
  destination containing `prior report` byte-for-byte.

The rendered report explicitly says assumptions are hypothetical, not an actual
bill or hardware/cloud quote; CPU time is not wall latency; quantile allocations
are not monthly percentiles; observations are not capacity/HTTP latency/SLA
estimates; and there is no revenue or conversion inference. This satisfies the
modeled-versus-measured honesty boundary in SPEC §0/F6 without asserting sales uplift.

## Source preservation and verification

Before editing and after merging main, independent local SHA-256/size observations:

| Original path | Bytes | SHA-256 |
| --- | --- | --- |
| `src/search/operating_cost.py` | 8419 | `95a608fbf83332703cc1b256fa88365d4df80a316cc11fe3c8691871611ed4fc` |
| `reports/search-profile.json` | 119164 | `07578814fb7f246c70f8503cd2384775f0b9fc46f3d397424828fc92af69d33f` |

The profile digest also matches the production module's preexisting reviewed
digest. These are local source-preservation checks, not independently supplied
hash-and-size authentication of a historical evidence reconstruction. The test
pins both the profile size and digest, and compares its bytes before/after CLI calls.
No source input, published report, labels, splits, feed or production file is edited.

Environment setup: `uv sync --offline --locked --group dev` installed the committed
dev environment after the initial environment lacked pytest/ruff. Initial shell
heredoc creation was denied by sandbox temporary-file rules; applying the patch
directly succeeded. Initial targeted testing found an audit-oracle formatting
mismatch (integer API assumptions versus float argparse assumptions); the oracle
now passes equivalent float inputs to the renderer. This was not a production bug.

Verification commands and results:

- `uv run --offline --no-sync ruff check tests/test_independent_cost_units.py` — passed.
- `uv run --offline --no-sync pytest -q tests/test_independent_cost_units.py tests/test_operating_cost.py`
  — 73 passed in 0.39 s after merge (29 new audit cases plus 44 existing cases).
- `bash scripts/check.sh -q tests/test_independent_cost_units.py tests/test_operating_cost.py`
  — repository ruff passed; 73 cost tests passed in 0.35 s.
- Full canonical `bash scripts/check.sh` — **not verified**. Lead scheduling message
  #3128 holds the R1002 check slot behind T-1324/T-1323 because of shared-runner
  memory contention. No full suite was launched or represented as passed. Resume
  by obtaining the scheduled slot, merging current origin/main, running the full
  canonical command, updating this report, committing and submitting T-1322.

No new concrete production defect was uncovered in the audited units, assumptions
and ordinary distinct-output CLI cases. Export alias identity is outside this
audit's dimensional scope and is not asserted safe here.
