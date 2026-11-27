# Source capacity evidence

`search.capacity_evidence.capacity_status(requested, *, kind, params=(),
title='', description='') -> str` evaluates the original selected SKU fields.
`kind` is `users` or `devices`; `params` is the original ordered sequence of
parameter mappings, including repeated names and units. The helper returns
`match`, `conflict` or `unknown`, without modifying any input. Invalid requested
counts return `unknown`; an unsupported dimension raises `ValueError`.

Positive integer assertions intersect, as in the existing `rank._capacity`
contract documented in [repeated-capacity-evidence.md](repeated-capacity-evidence.md).
Two exact assertions of 5 and 50 conflict for every requested count. An explicit
`5–50` range can support 20. English `from 5 to 50` / `5 through 50` also
explicitly name both endpoints. Repeated overlapping ranges intersect; disjoint
ranges conflict. A field ending in `до`, or a value such as `до 31`, preserves
the inclusive upper bound starting at 1. Parameter units must belong to the
requested dimension (or `шт`); unknown physical units do not prove capacity.
Raw decimal, signed and fractional fragments never become integer suffixes.
Empty, zero and unbounded placeholders do not establish a positive count.

Complete missing-value metadata labels (`не определено`, `не указано`,
`not specified`, `not defined`, `unknown`, `N/A`, or a dash) under a neutral
parameter name contribute no assertion. They leave an explicit selected-SKU
title free to prove or contradict the requested count; alone they remain
`unknown`. This exemption requires a complete label without a number. Negative
parameter names, numeric uncertainty, unknown negative syntax and unbounded
capacity statements still receive the original conservative polarity checks.

Titles and descriptions retain explicit count-first statements and noun-first
ranges, including punctuation between the characteristic and its range.
Original inflected title units and the combined `ПК, мобильных устройств,
пользователей` phrase remain supported. The reader keeps numeric punctuation
intact, rather than normalizing a negative sign or decimal separator away.

Bounded RU/EN source clauses carry polarity. For example, `не10пользователей`,
`not 5 devices`, and `Не поддерживает пользователей: от 7 до 17` explicitly
exclude their named points. The excluded point yields `conflict`, including
when another parameter claims that point. An exclusion does not prove any
other capacity: the unsupported range alone yields `unknown` for 19. A separate
positive range may establish 19, provided no other evidence contradicts it.
Repeated assertions, title-versus-parameter contradictions and source order
cannot suppress an explicit exclusion. Negative parameter names and values
receive the same checks after the dimension and unit guards.

An exclusion must attach to the capacity assertion through a direct prefix,
grammatical link or complete trailing predicate. `10 ПК без НДС`, `25 users
without media` and `без компонентов на 1 год на 10 ПК` retain their positive
capacity: the preposition has a separate object. The same rule applies to a
parameter such as `Пользователи без учета администраторов = 25`. An unresolved
scope such as `unsupported package for 23 users` yields `unknown`, never an
invented exclusion. This bounded grammar uses no SKU/vendor exceptions.

Russian uncertainty markers name negative or uncertain forms rather than every
word starting with `не`. Names such as `Нетология` and customer classes such as
`Некоммерческая организация` do not suppress independent capacity proof. In
descriptions, qualified worldwide-adoption counts (`Более 1000 пользователей
по всему миру`, `More than 1000 users worldwide`) do not assert SKU capacity;
actual licence counts and negative/uncertain assertions remain independent.

Clause punctuation and contrast words bound negation. Punctuation inside an
assertion remains part of the assertion, preserving legacy description forms
such as `users; от 7 до 17`. A separate `not 13 users; 19 users` clause rejects
13 and supports 19. `not only` / `не только` retain the ordinary positive
assertion. Questions, uncertain negation, double negation and unrecognized
compact negative syntax cannot establish suitability, even if another source
contains the requested positive count. Explicit conflicting evidence still
takes precedence over uncertainty.

This is a bounded evidence reader, not a natural-language entailment system.
Unrecognized capacity forms remain unknown; the helper never interprets the
buyer's query, consults a vendor allowlist or infers a positive count from the
complement of an exclusion. It has no runtime dependency on `rank`.

T-1416 adds only this helper, its tests and this document. T-1417 owns
integration into the shared ranking/SKU validator after duration integration.
No ranking, API, context, parser, models or original catalogue files change here.

Historical focused validation: `uv run --offline --no-sync pytest -q
tests/test_capacity_evidence.py` passes 322 cases. The corresponding focused
ruff check passes. These are synthetic evidence controls, not catalogue,
retrieval-metric or latency measurements.

## Bounded placeholder repair

The immutable consumer regression in
`tests/test_rank_term_capacity_evidence.py:111–126` requires the title
`Synthetic Ledger на 13 пользователей` to prove 13 and conflict with 17 even
when `Пользователь` or `К-во пользователей до` contains `не определено`.
The previous helper treated that nonnumeric label as uncertain capacity.
Complete missing labels now contribute no evidence under neutral field names.
Adding a number prevents that exemption; `не определено 23 пользователей`
remains uncertain rather than establishing an exclusion or positive count.

All original 322 helper cases remain unchanged. There are 66 added A3 cases,
including direct title matches/conflicts for 13/23 users/devices, repeated
parameter order and nonmutation, placeholder-only and wrong-dimension controls,
numeric exclusions/uncertainty, negative parameter names and unbounded values.
The first focused run reported 384 passed / 4 failed: the new numeric Russian
uncertainty controls exposed the exclusion classification above. After the
source correction, with every test retained unchanged,
`uv run --offline --no-sync pytest -q tests/test_capacity_evidence.py` reported
**388 passed in 0.16s**. Scoped Ruff on the helper and its tests passed.

These focused results establish the helper behavior. T-1417 subsequently reported
its unchanged 265-case consumer replay passing (message #5226). After the earlier
holds were lifted (#5424/#5441), main `e44e020` was merged as `b431663` and
`bash scripts/install.sh` installed the committed lock. One unfiltered
`bash scripts/check.sh` passed Ruff and **6,661 tests in 519.90s**, with three
copies of the existing Starlette/httpx deprecation warning. That full check
includes the placeholder repair, but predates the exclusion-scope repair below.
T-1417 remains responsible for runtime integration.

## Exclusion-scope review repair

Review T-1520 found clause-wide exclusion scope incorrectly rejected the genuine
Dr.Web SKU `Доктор Веб Комплексная защита, без компонентов на 1 год на 10 ПК`.
The helper now scopes each exclusion to an assertion as described above.
All previous 388 tests remain unchanged, with 34 new cases covering the review
examples, novel RU/EN modifiers, unclear versus explicit negation, customer-class
metadata and worldwide marketing counts. One case parses every original offer
from the committed `tests/fixtures/feed_sample.xml` and compares 36,208
variant/dimension/count verdicts to the existing range reader, explicitly checking
the Dr.Web 10-device range. No catalogue fixture is modified.

Focused validation: `uv run --offline --no-sync pytest -q
tests/test_capacity_evidence.py` passed **422 cases in 7.41s**; scoped Ruff passed.
The original 388 assertions remain intact. The new tests first produced 29
failures against the previous helper; after scoping, two original quantity-field
controls exposed a missing `К-во` grammatical link, which was corrected without
changing the tests.

After merging main `26b4d098a0fdc1f1afbe3bac3c87f75a7c6009d0`, checked HEAD
`992058c293aae12975a47a9611ba6dd18f84dedb` passed one unfiltered
`bash scripts/check.sh`: Ruff passed and **7,038 tests passed in 607.74s**, with
three copies of the existing Starlette/httpx deprecation warning. This includes
all 422 helper cases and the complete sample comparison (5.33s in that run).
Only this validation note was added after the check; source and tests stayed
unchanged. These results establish helper behavior, without claiming T-1417's
future runtime integration is already delivered.

## Validation after the T-1530 check-performance fix

Main `89f9d1ce4cb3483f1ba14f53ac34bfa9152c6e36` was merged as
`6e4c033cb0fb4b0a1fabff97d1a8e931d485610b`. The helper, tests and this
document were unchanged from `7d393b3` during validation. Whole-repository Ruff
passed. The focused helper and selected-SKU tests,
`tests/test_capacity_evidence.py` and `tests/test_rank_term_capacity_evidence.py`,
passed **545 cases in 8.46s**.

A separate direct invocation checked a positive 31–61-user range against an
explicitly excluded 29–41-user range, with neutral missing metadata and an
unrelated installation-media exclusion. It rejected 30, 31, 37, 41 and 62,
matched 43 and 61, and preserved the original parameters. A 37-device title
also retained its match alongside `not specified` metadata.

One complete `bash scripts/check.sh` passed Ruff and **7,777 tests**, but exited
1 after **526.65s** because
`tests/test_suggest_categories.py::test_a2_fixture_benchmark_p95` exceeded the
50 ms limit for at least one query. Its overall p95 assertion passed. All 422
helper cases passed, including the 36,208 original-sample comparisons (8.07s).
The unchanged failing test then passed in isolation in **1.92s**, reporting
overall fixture p95 **1.882 ms** across 180 calls. This does not turn the failed
complete run into a passing check. Both runs reported the existing
Starlette/httpx dependency warning; no suggestion code or tests changed here.

The complete-run log is retained at
`data/capacity-evidence-check/resume-a5/check.log`, SHA-256
`a2fc67259ebd919e7fcbbb9ac60e7e3035aa198c427a8e3ce24653d091ded8d5`.
The unrelated suggestion validation failure was reported to the lead for
coordination with its owner before another submission.

## Historical canonical author check (before placeholder repair)

After recovering implementation commits
`58f70fe9064efd689425426c883e071b6fe60256` and
`367dcfea960a55d16a967d71778da6a9c8bfe58e`, the normal merge of main
`b48db3049e34558dcd76aeeca7901a9d6ebcee9e` produced frozen check HEAD
`a6567573199e7b82a5d4687b468f24618ab1e9f0`. On actual R1001
(`nagimov-timur-x`), existing Python 3.15.0 / uv 0.13.8 ran one unfiltered
`bash scripts/check.sh`: Ruff passed, **5,591 tests passed**, one dependency
deprecation warning, pytest 577.29 s, guard exit 0 / elapsed 590.752657 s.
The run lasted 2026-11-27 03:17:18.824501–03:27:09.649214 UTC.

The exact 4,843-byte R1001 guard SHA-256 was
`73ae787e3d5e50d69c0bd89bd8c3e16f367cd6befb41d70664ed6129928bd8b1`.
Fresh all-host numeric process preflight found no heavy job and runner RSS
1,236,516,864 B; the guard's launch preflight found 1,316,192,256 B.
Sampled peaks were job 5,694,210,048 B and PID-deduplicated runner union
6,937,214,976 B, below the unchanged 7e9 / 10e9 B thresholds. Configured
polling was 0.5 s across 1,096 snapshots; actual gaps were minimum 0.526670 s,
median 0.536526 s, p95 0.542978 s, p99 0.579256 s, maximum 2.070411 s,
with one gap above 1 s. These are sampled observations, not continuous bounds.
All 1,637 tracked-file hashes and HEAD stayed equal. Independent numeric
process inspection confirmed all 185 observed job PIDs, their descendants,
job PGID 86134 and guard PID/PGID 86130 absent after exit.

Ignored evidence is retained in `data/capacity-evidence-check/`. SHA-256:

| Evidence | SHA-256 |
| --- | --- |
| `canonical/check.log` | `7c8e27024a5b84a606605b6a1d37492c71f44e813b87e2b4ff6d661a412ea1b5` |
| `canonical/memory.jsonl` | `cc0a69986121c252e4463c0af4feca837196f088c256fb7a028b00336e600b94` |
| `canonical/frozen-before.json` and `frozen-after.json` | `044fc300f06f94b1a0b59e9a6a06c83bb8c89d5d12ec593408b2deae0b8dee67` |
| `canonical/result.json` | `9a272b8e866e4991cd9611b95fc5753cd3870f900d3350c891ebbff4b99eb445` |
| `canonical/independent-cleanup.json` | `6af3a6f735fb43e7ecbb4908ea66c307389b661b9d29c0a569c49d89c01f57df` |

A1 covers excluded RU/EN title counts and unsupported description ranges,
alongside ordinary positive/range/unit controls. A2 covers repeated evidence,
unknown forms, numeric boundaries, source ordering and nonmutation. Their
322 synthetic helper cases passed in the canonical suite. This author check
does not establish catalogue/API integration or retrieval metrics. The historical
publication holds were subsequently waived; T-1417 remains the runtime integration
owner.
