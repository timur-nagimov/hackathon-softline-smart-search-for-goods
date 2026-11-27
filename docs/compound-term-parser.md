# Compound licence duration helper

`search.compound_terms.parse_compound_duration(text: str) -> dict | None` is a
pure helper. It does not import or modify query understanding, rank, API, source
SKU evidence, knowledge, or evaluation data. T-1350 owns its integration after
the preceding parser task T-1232 and this helper have been reviewed.

The three outcomes are:

| Outcome | Return value |
| --- | --- |
| No recognized mixed year/month region | `None` |
| One supported additive compound | `{"duration_months": 18, "spans": [[start, end]], "ambiguous": False}` |
| Recognized unsupported/ambiguous compound | `{"duration_months": None, "spans": [[start, end]], "ambiguous": True}` |

Offsets are half-open Python string indices into the **original supplied text**.
No normalization, NFKC or casefolded copy supplies offsets. Spans include a local
purchase/range prefix (`на`, `for`, `from`, etc.), internal connectors, numbers
and units. They exclude unrelated product/version/year/capacity text. Each
recognized compound contributes one span; disconnected compounds contribute
separate spans and are conservatively ambiguous, even if their totals agree.
Results use fresh dictionaries/lists on every call.

For example, `"Lumen CSP5.0 на1год и6месяцев 9 users"` returns 18 months with
span `[13, 29]`: slicing the original string with that span yields precisely
`"на1год и6месяцев"`. Both accepted and rejected spans should be excluded from
product-version/year extraction by the integration owner. A recognized rejected
compound must suppress fallback to the first single-unit duration. `None` leaves
single-unit parsing to the existing parser. This module does not itself handle
query clause polarity, identities, source entitlements or SKU selection.

The supported grammar is deliberately bounded: exactly two adjacent or conjoined
components, one year and one month, in either order. Russian unit inflections and
`мес`/`мес.`, English year(s)/month(s), case differences, compact syntax,
Unicode whitespace, `и`/`and`, `&` and additive `+` are supported. Decimal comma
and dot use exact rational arithmetic: each component must independently express
whole months, and the total must be positive. Zero is allowed as one component.
`6months+1year` is additive; a leading sign or a sign following `и`/`and` is
unsupported. Arbitrary words and sentence punctuation end a region; this is not
a general natural-language grammar.

Disjunctions, symbolic/word ranges, signed values, scientific notation (including
repeated/whitespace-split exponent tails), fractional glyphs, malformed decimal
syntax, missing quantities and extra connected components yield rejected spans.
Number-like regions are consumed before strict decimal validation, following
T-1183's protection against numeric suffix extraction. Separately bounded native
version numbers remain outside those regions. Python's integer-string conversion
limit is respected: an oversized recognized numeric region is rejected whole if
exact conversion raises `ValueError`; no process setting is changed.

Locally introduced numeric chains stay together before validation: `на 1 2 года
и 6 месяцев` is rejected with the complete purchase span, and `from 2 to 3 years
and 7 months` retains both range bounds. Range/conjunction words can connect
quantities before a unit. A new purchase/range introducer starts its own local
region, preserving an unrelated version or year immediately before it.

Validation uses the public helper directly in
`tests/test_compound_term_parser.py`, with independently computed original-offset
and rational-arithmetic expectations, product-prefix controls, reversed/decimal
forms, malformed regions, conflicting compounds and long numeric inputs. Run:

```sh
uv run --offline --no-sync pytest -q tests/test_compound_term_parser.py
uv run --offline --no-sync ruff check src/search/compound_terms.py tests/test_compound_term_parser.py
```

These checks establish the helper contract only. T-1350 must prove actual
understand/search/recommend/HTTP selected-SKU behavior and complete 466 DEV parity
on its reviewed merged runtime; no such product-level evidence is claimed here.

## Author validation, 2026-11-27

Recovered Git commit `12ac292b6f09ea1c8ac66486e836350b5b8e509c` and normally
merged main `b48db3049e34558dcd76aeeca7901a9d6ebcee9e`, producing frozen
validation HEAD `327a8e0c1a206ddc5ed46c1fa7d082e8b51597d9`. The helper and tests
were unchanged: SHA-256 respectively
`16fe91dbd2a8b5d5ad3133eef410110acbc617274007797f26ffd1bf0b55bdd7` and
`8f6e725e8620b3154a5e6560ab83453ff076784df16614f748328235fab15ac6`.
T-1382's independent preflight reviewed the same helper bytes; it reported no
concrete defect and preserved the documented caller limits.

Under admission #4617, one unfiltered `bash scripts/check.sh` ran on actual
R1001 (`nagimov-timur-x`) in
`/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1374-e2-a2`,
using the existing environment. Ruff passed; **5,351 tests passed**, including all
82 helper cases covering A1's arithmetic/original offsets and A2's bounded
rejections/single-term deferral. Pytest reported one existing FastAPI/Starlette
deprecation warning and 573.09 seconds. The guarded command exited 0 without a
guard stop, from 02:07:36.628198Z to 02:17:22.792030Z (586.161246 seconds).
All 1,637 tracked file hashes and HEAD matched before/after. No install, source
change, focused repeat, evaluation, or product integration was performed.

The all-host preflight found no heavy jobs; the physical runner root was PID
28926. Its PID-deduplicated tree measured 1,212,055,552 bytes at 02:07:23Z and
1,297,039,360 bytes at the guard preflight, below the 2 GB admission limit.
The standard guard from `docs/evidence-verifier-peak-memory.md` had SHA-256
`2485ada3ab865a9f6803cf28e75bb925b8b1cfe1b90ed6ecc906fd07fad80ded`.
Its sole approved edit changed the union stop limit from 8,000,000,000 to
10,000,000,000 bytes, yielding guard SHA-256
`73ae787e3d5e50d69c0bd89bd8c3e16f367cd6befb41d70664ed6129928bd8b1`.
The job stop limit remained 7,000,000,000 bytes and polling period 0.5 seconds.

The 1,088 snapshots measured sampled maxima of 5,792,759,808 job bytes and
7,017,824,256 runner-union bytes. Actual inter-snapshot gaps were minimum
0.526087, median 0.536431, p95 0.541364, p99 0.578789, maximum 2.089877 seconds;
one gap exceeded 1 second (percentiles use nearest rank). These are sampled
maxima, not continuous memory bounds. Guard cleanup and an independent terminal
process snapshot found all 184 observed job PIDs, their descendants, job PGID
60809 and guard PID 60805 gone. No retry or process intervention was needed.

Raw logs, complete gaps/PID lists, tracked-file freezes, guard provenance and
the exact one-line guard diff remain in ignored `data/compound-term-parser-check/`.
Selected SHA-256 pins (paths relative to that directory):

| File | SHA-256 |
| --- | --- |
| `canonical/check.log` | `5c6fab599dd3ddffb271f6037e15c72c1100e10de6713c5e0a16154ea528d4b5` |
| `canonical/memory.jsonl` | `c6a1082703cab1d73f035ff59508c2d573c5a228f881ea475b2d220d096ce874` |
| `canonical/result.json` | `fec03bced5600274c935710e4e9e52265c7c48d1d145a267755df77b22140705` |
| `canonical/frozen-before.json`, `canonical/frozen-after.json` | `6f1532697a64e8526fb7c9f86160159195926d3c74260e39209ac6796902160e` |
| `canonical/preflight.json` | `03bf3f994800b77df9f10d38acc3fe912e9560d924d7770c6e6cd55db62a444e` |
| `canonical/cleanup.json` | `563439fc39f37d36074d8c7350f65e54d5df19083784d852e63747715123c624` |
| `canonical/cleanup-independent.json` | `f87e7a5163d097a8091adc055639e53e21e4fc043d525c8de3721da84bf0bd3a` |
| `guard.diff` | `91729d7b871f23587a8bd07fecbde3f5bf374f27be09a22d26d1fb307b1c518f` |

At the time of this author check, the task contract held native submission/main
validation for resource placement and review by an actual other-vendor runtime.
Standing rule #5424 and task message #5425 subsequently waived those holds; the
current contract requires merging current main, confirming the focused tests,
running `bash scripts/check.sh` once and submitting through agflow. T-1350 still
owns product integration and complete 466 DEV evidence.

## Resumed validation, 2026-11-27

For attempt T-1374-e2-a4, `git fetch origin` followed by `git merge origin/main`
reported already up to date with main `b48db3049e34558dcd76aeeca7901a9d6ebcee9e`.
The focused public-helper command passed all 82 tests in 0.04 seconds. Additional
product-prefixed checks returned 59 months for `for 4 years and 11 months` and
`11months+4years`; `4 years or 11 months` and `4 years and 0.25 months` returned
ambiguous results with complete bounded spans. All four preserved surrounding
`CSP5.0`, year, user and device numbers outside the spans.

One unfiltered `bash scripts/check.sh` at commit `4832b0f` exited 0: Ruff passed
and all 5,351 tests passed in 660.99 seconds, including the 82 helper cases.
The only warning was the existing Starlette TestClient/httpx deprecation.
The helper and tests are unchanged; this attempt updated only this document.
The whole three-file diff was reviewed before submission. A1 is covered by exact
arithmetic and original-offset tests; A2 by bounded rejection, unchanged-input
and single/nonterm deferral tests. Product integration remains T-1350's task.

Submission S-1338 was refused because the hub's R-1002 check exceeded its
600-second timeout, reaching approximately 76% without reporting a test failure.
The local complete pass above took 660.99 seconds. The helper is referenced only
by its own 82 tests, which took 0.04 seconds in the focused run; it is not yet
wired into the other application paths. Current main remains `b48db30`.
Lead message #5525 assigns shared check performance to T-1443 and directs tasks
with this timeout-only rejection to wait for that fix without retrying or editing
the check or other tests. Next: after T-1443 merges and the lead unblocks T-1374,
merge current main and submit again, following the updated task instructions.

## Validation after T-1443, 2026-11-27

Attempt T-1374-e2-a5 fetched and merged main `71407ba` (the T-1443 check
performance fix), producing merge commit `a0361f0`. `bash scripts/install.sh`
installed the updated committed lock, including pytest-xdist 3.8.0 and execnet
2.1.2. The focused public-helper command passed all 82 tests in 0.07 seconds.

One unfiltered `bash scripts/check.sh` then exited 0: Ruff passed and **5,353
tests passed in 418.29 seconds** using three workers. The existing Starlette
TestClient/httpx deprecation appeared once per worker (three warnings). No tests,
assertions or inputs were weakened, skipped or deleted. The helper source and
its tests remain unchanged from the previously reviewed implementation.

Nine additional one-shot assertions exercised `Nova CSP5.0 2024 13 users`
prefixes and a separate device-count suffix. `for 7 years and 8 months` and
`8months+7years` returned 92 months with exact original spans. OR, en-dash range,
negative-month, split scientific-number and fractional-month compounds returned
ambiguous results with complete bounded spans. Single-unit and nonterm inputs
returned `None`. Source strings and surrounding identity/count numbers were
preserved. The first shell heredoc invocation could not create a temporary file;
the same assertions ran successfully with Python's `-c` argument.

The entire three-file task diff was reviewed, and `git diff --check` passed.
Only this validation record changed after the full check. A1 and A2 are verified
through the public helper tests; T-1350 retains responsibility for parser/API
integration, selected-SKU behavior and complete 466 DEV evidence.

## Review correction for S-1362 / T-1481

Review identified that selecting only the last numeric token accepted the suffix
of `на 1 2 года и 6 месяцев` and truncated the rejected spans of `from 2 to 3
years and 7 months` and `от 2 до 3 лет и 7 месяцев`. The lexer now retains a
connected local numeric chain before decimal validation. Purchase and opening
range introducers reset the chain; range/conjunction continuations retain its
first bound. This preserves outside version/year numbers without allowing the
last quantity of an introduced malformed run to become a positive duration.

The focused suite now has 118 cases: the original 82 remain intact, plus 30
rejected-chain cases across plain, product/count-prefixed and adjacent
version/year-prefixed input, and six positive preservation controls. Before the
fix, the first 20 new rejection cases failed. After the fix, all 118 passed in
0.07 seconds, and focused Ruff checks passed.

The correction was committed as `71667d9`, then current main `dbb1174` merged
cleanly as `5e0e5a5`. One unfiltered `bash scripts/check.sh` on that merged tree
exited 0: Ruff passed and all **5,717 tests passed in 602.02 seconds**, with three
existing Starlette TestClient/httpx warnings (one per worker). No test inputs or
assertions were removed, weakened or skipped. The slowest phases were the
existing complete archive check (451.27 seconds), paired-artifact reconstruction
(137.29 seconds) and ranking property test (109.43 seconds).

The exact review reproductions now reject with complete spans `[0, 23]`,
`[0, 30]` and `[0, 25]`, respectively. Fifteen additional one-shot exact-span
assertions passed across these three terms and novel `for 7 8 years and 9 months`
and `from 4 to 9 years and 11 months`, with plain, product/count-prefixed and
adjacent version/year-prefixed inputs. The whole owned diff against current main
was reviewed, and `git diff --check origin/main...HEAD` passed. Only this final
validation record changed after the full check; integration remains T-1350's task.
