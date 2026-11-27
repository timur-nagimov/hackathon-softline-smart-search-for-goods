# Exact comparison savings (T-1420)

All prices in the dedicated regression tests are synthetic observations using
example.org URLs and an injected 2026-11-26 UTC clock. They are not real competitor
claims. No catalogue, external snapshot or frozen evaluation data changes.

The public `badges_for_variant` comparison path interprets each supported numeric
price as `Decimal(str(price))`, subtracts with enough local precision to retain
the source digits, and formats the difference in fixed-point notation. Only
fractional trailing zeros are removed; integer zeros remain significant. RUB and
RUR retain the ₽ symbol; other currencies retain their original currency code.
Integral savings use a JSON integer; fractional savings use a JSON float.
If `Decimal(str(delta_numeric))` cannot reproduce the exact savings, the
comparison is conservatively hidden. For example, own 0.1 and competitor
8325352900000000 imply 8325352899999999.9, which the existing float field cannot
represent. The label and numeric field never make conflicting claims. Exact
integer savings remain supported even above the default 28-digit Decimal context.
Local precision aligns the finite supported numeric operands, including widely
separated float exponents, without changing the caller's decimal context.

The existing SKU, article, configuration, currency, terms, freshness and source
checks precede this calculation. Source/date/store/conditions and evidence status
remain unchanged. No source files are rewritten and caller objects are unchanged.
No suggestion-label module or shared interface is modified.

Independent tests cover the reported own 100 / competitor 8325352.9 case,
ordinary fractions, tiny and subnormal values, significant integer zeros,
integers exceeding the default decimal precision, currency labels, equal/cheaper
competitors, stale/mismatched/incomplete observations, caller decimal context,
JSON serialization and byte preservation through `load_badges`.
Strict precision boundaries also cover mixed exponents, reversed offers and
positive integer controls using the same expensive operand.

Focused validation uses the installed dependencies offline:

```sh
uv run --offline --no-sync ruff check src/search/badges.py tests/test_badge_savings_precision.py
uv run --offline --no-sync pytest -q tests/test_badge_savings_precision.py tests/test_badges.py
```

The full `bash scripts/check.sh` and publication remain pending separate actual
runner serial admission from the lead; bounded focused validation is not a full
project check.

Readiness evidence: the focused command passed **146 tests** (39 dedicated
precision cases and 107 existing badge cases); owned-file ruff and
`git diff --check` passed. Before the implementation, the initial 33-case
dedicated suite reproduced 22 failures and 11 passes. `origin/main` was fetched
and merged (already up to date at 0cc3553). No full check, install or publication
was performed. Lead messages #4411/#4416 reserve actual R1002 for earlier tasks;
resume only after separate serial admission, then merge current main and run
the required guarded full check before submission.

## Author canonical validation (A-1483)

Recovered final fix `360274358d83095d1dae1c049f5ba24106cff57f`, then normally
merged main `b48db3049e34558dcd76aeeca7901a9d6ebcee9e` into frozen integrated
HEAD `6dfb5b9b88a3f07c9f83a11fedb9210f92086d73`. Whole owned diff reviewed;
no product source or test changes were needed. The earlier admission-pending
paragraphs above describe the preceding attempt, not the terminal state below.

Actual host was `nagimov-timur-x` (R1001), checkout
`/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1420-e2-a2`.
The existing Python 3.15.0 environment was used without installation or environment
changes. Under admission #4624/#4631, the host-wide preflight found no heavy job;
predecessor 60805/60809/60817 were absent. PID-deduplicated runner root 28926 had
1,198,473,216 bytes RSS at readiness and 1,282,277,376 at guard launch, below 2 GB.

Exactly one unfiltered `bash scripts/check.sh` ran in session 77865 from
2026-11-27 02:21:04.620595 to 02:30:58.524743 UTC. Ruff passed; pytest reported
**5,308 passed, one dependency deprecation warning, in 580.05 seconds**.
A1 and A2 were exercised through `badges_for_variant` and `load_badges` by all
39 dedicated precision regressions, alongside the existing 107 badge tests.
No focused repeat, full-feed measurement, retry or publication occurred.

The exact 4,843-byte committed-document guard was extracted with only the union
limit changed from 8e9 to 10e9 bytes. It used 7e9 job / 10e9 runner-union limits
and 0.5-second polling. Guard/check exits were zero with no memory stop.
Across 1,101 snapshots and 593.904816417 seconds monitored wall time, sampled
maxima were 5,686,411,264 job bytes and 6,899,384,320 union bytes. Actual gaps
were minimum 0.526247834, median 0.536626583, nearest-rank p95 0.547576167,
p99 0.580007458 and maximum 2.205799375 seconds; exactly one exceeded one second.
This scheduling gap was reported in progress and #4649. These sampled maxima
do not establish continuous memory bounds or exclude unobserved peaks.

All 1,636 tracked-file hashes and HEAD matched before/after. Guard cleanup and
an independent host process scan at 02:31:32.292511 UTC found all 179 seen job
PIDs, descendants, job PGID 65904 and guard PID 65895 absent. Only this evidence
document changes after the validated revision. No shared wiring was changed.

Frozen SHA-256 pins:

| File | SHA-256 |
| --- | --- |
| `src/search/badges.py` | `e541089dd0ca42094e15d970958f4bb0d0b481c778b873d3bbdd06c7a1480a02` |
| `tests/test_badge_savings_precision.py` | `e4c43a7ef3d3bdd767817c3e83380de2c19ac53f61c26ac9ab85e688cd77ac3d` |
| This document before validation | `54dc31854e4605aa189adb6987cabf046b611289df7376ab725d6a241fa5295e` |

Original logs remain in owned ignored `data/badge-savings-precision-check/`.
`manifest.json` records every artifact's byte count and SHA-256; key records:

| Record | Bytes | SHA-256 |
| --- | ---: | --- |
| `guard.py` | 4843 | `73ae787e3d5e50d69c0bd89bd8c3e16f367cd6befb41d70664ed6129928bd8b1` |
| `canonical/check.log` | 16963 | `92c591e38605a3c1d2fb1bc317d8b4866636f44412ce0b3e82b1d17e060ce1ca` |
| `canonical/memory.jsonl` | 286889 | `89a7df2790134aeb2b45c566a829c6aa33defebe0c762bb941e7d72e8715877e` |
| `canonical/result.json` | 28685 | `14c879f165418e6341429cb84b6772733c0a31df7702a4d023a34eec8d86f8f4` |
| `canonical/frozen-before.json` and identical `frozen-after.json` | 204728 each | `f1c5c8673fecc2ff9b82203223eacfd138c6fa3bddc0b2ab318247ce90d22118` |
| `canonical/cleanup.json` | 2083 | `c48c27bf4e7244167add90cc11c74f3570cc86d5610d46eb7341d2c3f209f9b2` |
| `independent-cleanup.json` | 132 | `31af49bc25b4ab70764b48e17e0910cf83078ca4c725af258d37745b0250b0a2` |

Publication was blocked at that historical stage. Those gates were subsequently
lifted by #5424/#5456; the current contract requires merging main, the full check
and normal submission.

## Current-main validation (A-1773, 2026-11-27)

Recovered handoff merge `56f9d6698f4216bd8e8ff8745f54094afc8112ca` and merged
current main `2983d868d49e66791e5e55ec730d0e8b3af5c96d` cleanly into
`4dd208e1aadfe3cd68a739d7791b026e162c0fba`.
Reviewed the complete task diff: only the three owned source, test and documentation
files differ from main. No additional implementation or shared wiring was needed.

The initial check stopped before collection because the existing environment
lacked pytest-xdist. `bash scripts/install.sh` successfully synced the committed
lock. The subsequent unfiltered `bash scripts/check.sh` exited zero: global Ruff
passed and **8,337 tests passed, three warnings, in 539.44 seconds** with three
workers on Python 3.14.7 / pytest 9.2.0. No tests were excluded or weakened.

A1 evidence: the dedicated public-entry regressions verify exact numeric savings
8325252.9 and fixed-point labels, preserving source, date, store and conditions.
A2 evidence: the same full run covers fractional, tiny/subnormal, large integer,
RUR/RUB/USD, eligibility rejection, precision boundary, context and nonmutation
controls, including the file adapter's byte-preservation test. Only this evidence
document changes after the validated revision. The full log is retained in
`data/badge-savings-precision-check/current-check.log`, SHA-256
`a6b9fb1bc5c1d95eac3012d785ad8dc32f07b18cd381f4cc258c384923aed84e`.
The three warnings are repeated third-party Starlette/httpx deprecations.
