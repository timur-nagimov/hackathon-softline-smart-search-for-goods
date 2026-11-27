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

T-1416 adds only this helper, its synthetic tests and this document. T-1417 owns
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

These focused results establish only the helper behavior. The historical full
check below predates this repair. Consumer T-1417 must replay its unchanged
265-case diagnostic and the strict/public-SKU integration controls. Current-main,
canonical, account/actual-other-vendor review and native/publication gates remain
outstanding; no full suite, feed, DEV, install or publication ran for this repair.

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
does not establish catalogue/API integration or retrieval metrics. Publication
still requires the separately assigned review and native-validation placement;
T-1417 remains the runtime integration owner.
