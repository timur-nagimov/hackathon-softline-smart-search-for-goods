# Suggestion price labels

`search.price_labels.decimal_price_text(price)` accepts the finite positive Python
`int`/`float` values supported by the shared models and returns
`format(Decimal(str(price)), "f")`. This expands scientific notation without
rounding or depending on the decimal context precision. Its decimal value equals
`Decimal(str(price))`; it does not recover precision lost before model ingestion.

Only the numeric text expression and its import change in `search.suggest`.
Selected prices remain numeric, unknown prices remain `None` with the label
`Цена по запросу`, RUR/RUB remain `₽`, and other currency strings remain plain
text in JSON. Retrieval, variant selection, response fields and ordering use the
existing implementation.

## Focused evidence

`tests/test_suggestion_price_labels.py` exercises direct `suggest` and actual
`TestClient(create_app(...))` GET `/suggest` without a lasting server.

- A1 parses the original versioned `tests/fixtures/feed_sample.xml`, filtering
  complete unmodified fixture groups `group:4143` and `group:173847`. SKU `228760`
  retains `21821.04 ₽`; SKU `205829` retains `8325252.9 ₽`. Each fixture group
  contains one SKU; this is not a claim of complete full-feed coverage.
- Independent fixture SHA-256 from A1456 message 4386, confirmed in 4389 and by
  source finder A1190 in 4387:
  `33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678`.
  Source-finder reference: commit `3fcbff85be59b33abc18f6b454e98b4e83226502`,
  Git blob `8224c606f932614c25af59fe69db6df430d0039b`, 4,213,999 bytes.
  The tests verify the hash before and after both entry points.
- A2 uses eight explicitly synthetic numeric amounts, including the smallest
  positive float, a long fractional float, scientific-notation floats and an
  exact 81-digit integer. It also checks two unknown-price controls, RUB/RUR,
  foreign currencies and inert markup currency text. Assertions preserve
  selected URL/SKU identity, numeric type/value, field and product order,
  caller/source data and independence from returned-label edits. A separate
  low-precision decimal-context check guards against accidental rounding.

On actual runner R1002 (`10.211.59.139-vpn.dhcp.yndx.net`):

```text
uv run --offline --no-sync ruff check src/search/price_labels.py src/search/suggest.py tests/test_suggestion_price_labels.py
All checks passed!
uv run --offline --no-sync pytest -q tests/test_suggestion_price_labels.py
13 passed, 1 warning in 0.68s
```

The warning is the installed Starlette/httpx TestClient deprecation. The first
test run exposed an incorrect synthetic ordering assumption; equal-length
synthetic product names now exercise the existing name ordering explicitly.
The genuine A1 cases passed on that first run as well.

Independent A1190 readback (messages 4401/4404) compared complete actual
TestClient `/suggest` responses at `55736b8` against `3fcbff8`. Both responses
were equal after removing only `price_label`; labels changed from `21821 ₽` to
`21821.04 ₽` and `8.32525e+06 ₽` to `8325252.9 ₽`. Selected SKU URLs and the
fixture were unchanged. This is attributed independent evidence, not a repeated
local run.

## Integrated author check

Recovered implementation `b624b09859c1f4e8813732ae6e862a3f7d5dc5fb` and focused
proof `55736b8b6f5378c51cd8fc175a47288704f75a89` were normally merged with green
`origin/main` `b48db3049e34558dcd76aeeca7901a9d6ebcee9e`. The clean check input
was `3691fe16a9f1626c522a8c793f23faabf37a1c5a`. The four owned files were
reviewed against main; suggestion changes remain only the import and formatting
expression. Recovered SHA-256 pins:

| File | SHA-256 |
| --- | --- |
| `src/search/price_labels.py` | `d68783949bac5814c4d42d40551a62d7fe05074e63e390acdd1a5a75b1340c58` |
| `src/search/suggest.py` | `297242b7b8f27f28d0a18862babfbe668392d770f16bf086d8ffcca9a5409c26` |
| `tests/test_suggestion_price_labels.py` | `b85d464ee95af5858ce632db452942c10b24250d050b4a9526d1a06acde85d72` |
| This document before this evidence update | `e85d4bd9b6ee5617cb113d8f6f82d898e31dba70c273ce7bb02c0ee40f411e3a` |

After predecessor T1375 terminal and cleanup clearance (4740/4745), fresh
complete host numeric process snapshots on actual R1002 found no heavy jobs.
Runner root 27403's PID-deduplicated tree used 636,944,384 B at
03:38:31.025198 UTC; the guard's own preflight used 717,914,112 B.
The existing environment was used without installation. One unfiltered
`bash scripts/check.sh` passed Ruff and **5,282 tests**, with one existing
Starlette/httpx deprecation warning, in 610.37 s. The guard exited 0 after
624.226201 s, from 2026-11-27 03:38:40.529107 to 03:49:04.757103 UTC.
All 1,637 tracked-file SHA-256 values and HEAD matched before and after.

The exact committed T1427 guard was extracted into owned ignored
`data/suggestion-price-labels-check/guard.py`: 4,842 bytes, SHA-256
`2485ada3ab865a9f6803cf28e75bb925b8b1cfe1b90ed6ecc906fd07fad80ded`.
Its job/runner-union thresholds were 7,000,000,000/8,000,000,000 B.
Sampled maxima were 5,485,346,816/5,902,909,440 B; neither guard fired.
Configured polling was 0.5 s, with 1,136 snapshots and 1,135 observed gaps:
minimum 0.537045 s, median 0.547193 s, p95 0.550647 s, p99 0.567035 s,
maximum 3.821808 s, one gap above 1 s. Percentiles use inclusive interpolation.
These are sampled maxima, not proof of a continuous memory bound.

Guard cleanup and a separate complete post-terminal host snapshot found all
190 observed job PIDs, their descendants, job PGID 23473, and guard PID/PGID
23468 gone (191 observed PIDs including the guard; remaining `{}`). Retained
logs, full gap list, both input manifests, independent cleanup and complete
host snapshot are under `data/suggestion-price-labels-check/canonical/`;
`hashes.json` in its parent records their digests. Key SHA-256 values:

| Evidence | SHA-256 |
| --- | --- |
| `check.log` | `cb9405e8aff3ca88bf969d05a7d22056c469bb64d06704ec9fa9455992ac5a1d` |
| `memory.jsonl` | `369f004c772623711288430cf62870aeec14da08baacb627a003c5f1adbfd6c5` |
| `result.json` | `ff776f1b80c1890328b00838c728d4f0436e44643c86b447b18203b76d1f8b15` |
| Both `frozen-*.json` | `6c8124b1b353904a47367c4e22ceb0804ebd1ce84c2d0a878bff3e8a0ad54bf9` |
| `cleanup-independent.json` | `5bdc4b8d75fdf4e45ce07a999d9f96909a8b4b9a27facf4e129beb3213c9f2c0` |

No focused check was repeated during that attempt, and no full-feed, DEV,
benchmark, native validation or publication run was performed. That attempt
ended with a publication hold, subsequently lifted by standing rule 5424 and
lead message 5455. The current task contract requires main integration, the
full check and submission without those historical gates.

## Current main integration

Attempt a3 merged `origin/main` `7b2068d87279b31fffec7fc2d4444ae3842bc9c3`
cleanly at `c5dfa249e65dc1ba85bc55edc690d7b5fe559321`. The updated committed
lock was installed with `bash scripts/install.sh`, adding pytest-xdist/execnet.
The full `bash scripts/check.sh` passed Ruff but exited 1 with 12 failures,
8,288 passes and three existing deprecation warnings in 528.52 s. Log:
`data/suggestion-price-labels-check/attempt-a3/check.log`, SHA-256
`5c506afb557107ea9ec17345626db3ff2dc2d9ff0ca8d7fbf77f44f55290a53f`.

Ten synthetic cases expected the earlier category shape; their strict expected
mapping now includes main's documented `count: 1`. Even the unknown selected
price controls have a second, unavailable, positive-price variant; category
counts include that family regardless of availability. All original price,
shape, order and nonmutation assertions remain.

The pre-leaf frozen comparison also rejected the required exact labels: for
query `(I`, numeric `2338810` had frozen label `2.33881e+06 ₽`, while the fix
returns `2338810 ₽`. A direct one-shot comparison confirmed all other product
fields and the query group were identical. Lead message 6271 assigned
`tests/test_suggest_category_ranking.py` to this task and authorized the updated
comparison: all 2,395 retained query/product outputs still match every field
except `price_label` and the precise T1436 additions described below. Every
label is checked against
`decimal_price_text` of its numeric price and the selected source currency,
including the unknown-price wording. The frozen gzip snapshot is unchanged.

The remaining full-run failure was the warm per-query p95 assertion in
`tests/test_suggest_categories.py`. One isolated timing-only retry passed:
180 measured calls, aggregate p95 3.057 ms, all per-query bounds passing.
No timing test was changed. Scoped Ruff passed, and the two price/category
regression files passed all 25 tests in 29.43 s (one existing warning).
The lead authorized one full rerun after these integration corrections.

That rerun on committed `3e1820e` passed Ruff and **8,300 tests**, with three
existing Starlette/httpx deprecation warnings, in 600.18 s (exit 0). The log is
`data/suggestion-price-labels-check/attempt-a3/check-rerun.log`, SHA-256
`57385f77cb1a25223708c5b8150abec1746847a7cbe4a2c4f7dfe5e384cfab3e`.

While that run was active, lead messages 6287/6303/6306 requested an exact
allowlist for the forthcoming T1436 router vocabulary. T1436 supplied the
complete differential and exact records in 6308/6310. Only JSON inputs
`["«Ма", "Ма", "ма"]` (Cyrillic letters) may append exactly the queries
`маршрутизатор`, `маршрутизаторов` and product
`url:https://store.softline.ru/tp-link/tl-mr3020-84937/`. Their order and all
existing fields remain fixed. Added query metadata must equal the sourced
router alias evidence; added product fields must match the original parsed
SKU 84937 and its alias evidence. Both query additions and the product addition
must appear together; partial additions, replacements and reordering fail.
No exception exists for `Бэк`, which T1436 must preserve.

This late change affects only the regression comparison; no application code,
knowledge or frozen snapshot changed after the passing full-run input. The
final edited regression files passed all **25 tests** in 31.65 s, with one
existing warning, after the full run. Scoped Ruff and `git diff --check` passed.
The future router additions have been checked against T1436's supplied records;
the current main checkout does not yet include those aliases, so T1436 must run
its actual combined integration after this task merges.

## Submission S-1546 follow-up

The hub merged main `49c03e6` into the submitted branch at
`145961291c3a9d1a0de523f723e4476247faba94`. Its full check timed out at
600 s, around 85%, with one failure indicator but no traceback in the supplied
tail. This is a refused submission, not a passing hub check.

On that exact merged commit, all 52 tests in `test_suggestion_price_labels.py`,
`test_suggest_category_ranking.py` and `test_suggest_categories.py` passed in
44.09 s. The reported failure was not reproduced; its identity cannot be
determined from the hub's progress-only tail.

Current main `8979b5ae8ad3add4d0dba3cb9614a39e646136b5` was then merged
cleanly at `7bb9ad81bbf30c7932661bb9ff248adc678fedc1`. Scoped Ruff and all
**150 tests** in these seven files passed (73.89 s, one existing warning):

- `tests/test_suggest.py`
- `tests/test_suggest_categories.py`
- `tests/test_suggest_category_ranking.py`
- `tests/test_suggest_first_use_performance.py`
- `tests/test_suggest_snapshot_isolation.py`
- `tests/test_suggest_plan_identity.py`
- `tests/test_suggestion_price_labels.py`

No further product or test change was needed. Lead message 6350 assigns the
global check-duration problem to P0 task T1628 and requests one resubmission,
with the hub performing the next full run. The earlier local 8,300-test full
pass remains historical evidence, not a claim of a full pass on this newer
merge. If the hub times out again, report it to the lead for a T1628 dependency
instead of retrying blindly.
