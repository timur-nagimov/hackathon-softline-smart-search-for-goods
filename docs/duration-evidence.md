# Selected-SKU duration evidence

`search.duration_evidence.duration_status(requested_months, fields, identity_title='')`
is a pure helper returning `match`, `conflict` or `unknown`. The request must be a
positive integer number of months; other values return `unknown`.

`fields` is an ordered sequence of **raw selected-SKU term strings**, each containing
the original value and its original unit, when present. For example, a parameter
with value `12` and unit `мес.` becomes `12 мес.`. Preserve repeated fields. Do not
pass normalized query clauses, product-family descriptions, another SKU's terms,
or inferred units. The helper does not mutate inputs, reorder fields or combine
separate values into a purchased total. T-1415 owns integration with SKU evaluation;
this task changes no ranking, query, API, model or source data files.

Nonempty fields supply positive evidence. The raw selected-SKU identity title is
the positive fallback only when all supplied fields are blank or absent. A known
contradictory title term, a title exclusion of the requested term, or a positive
perpetual title still vetoes matching fields. An unknown nonempty field cannot
gain confirmation from a matching title.

| Evidence | Result for 12 requested months |
| --- | --- |
| `12 месяцев`, `12months`, `1 year` | `match` |
| `18 months`, `2 года` | `conflict` |
| `не12месяцев`, `not12months`, `12 months not supported` | `conflict` |
| Repeated `12 months` and `not12months`, in either order | `conflict` |
| Repeated `12 months` and `24 months`, in either order | `conflict` |
| `not24months` alone | `unknown`; an excluded term proves no purchased period |
| Repeated `12 months` and `not24months` | `match` |
| `perpetual`, `бессрочная` | `conflict` for every finite request |
| `not perpetual`, `небессрочная` | `unknown`; negated perpetual proves no finite period |
| `не менее 12 месяцев`, `up to 12 months` | `unknown`, including alongside matching evidence |
| `0.9856 мес.`, `.75 months`, `1.5 years` | `unknown`, including alongside matching evidence |
| `12`, `12monthly`, `item12months`, `-12months`, `1/12months` | `unknown` |
| `unknown12months`, `неизвестно12месяцев` | `unknown`; no integer suffix is salvaged |
| `1 год 6 месяцев`, `1year+6months`, `12 or 24 months` | `unknown`; components never prove a total |

The bounded RU/EN exclusion grammar recognizes direct `не`/`not` (including compact
forms), `без`/`without`, `кроме`, `исключая`, `excluding`, `unsupported`, and selected
explicit unsupported/included/available suffixes. A qualifying clause with `не менее`,
`не более`, `not less/more`, `at least/most`, `от` or `до` does not establish equality
or a direct exclusion. Semicolons, newlines and bullet characters bound unrelated
polarity clauses. This is not general natural-language negation interpretation.

Independent known contradictions win over uncertainty. Unknown labels such as
`не определено` supply no evidence and, as in the existing evaluator, do not erase
an independent explicit field match. Recognized ambiguous numeric, fractional or
quantified assertions do prevent confirmation. Empty values are ignored. Decimal
separators, signs, fractions and word boundaries are checked before matching;
raw punctuation is never normalized into a positive integer. Only integer month
and year units from the existing evaluator are supported; no rounding, fractional
conversion, arithmetic or query-duration compound parser is used.

Multiple term mentions in one field/title are conservatively unknown unless an
explicit exclusion or perpetual conflict is independently established. Richer source
forms, including compound entitlement or support periods, need a separate source
grammar before they can prove a purchased period. Unsupported prose may remain
unknown; this helper does not claim complete interpretation of arbitrary terms.

Validation: `uv run --offline --no-sync pytest -q tests/test_duration_evidence.py`.
All cases are explicitly synthetic source assertions, not claims about feed rows.

## Author validation, 2026-11-27

Recovered clean HEAD `5dea0b6533c7d13aa3b7f277f94277c959fdbb1e` contains
implementation `bd66eb079040305592bf6fdfea7eba1ff9a9b78f`. Normal merge of approved
main `b48db3049e34558dcd76aeeca7901a9d6ebcee9e` produced frozen validation HEAD
`9cb625e5226d3d521b15e1a1e740cbec74da2e20`. Source/test bytes remained unchanged:

| Recovered file | SHA-256 |
| --- | --- |
| `src/search/duration_evidence.py` | `de55d1e96df40e0babd6378d686f8ca7a9717de84e4c19ed910d02c8c9788710` |
| `tests/test_duration_evidence.py` | `746084db041063ad8da599aeb5bd881702173caf89ee4ba2f7059a5452b35b1c` |
| This document before validation evidence | `af9296f31fe1031fa4f7db674accae23f0920b8808898706aefc39cb181706e9` |

The prior 123 focused tests and scoped Ruff pass were preserved without repeating
them. After lead predecessor clearance (#4704), the actual R1002 host
`10.211.59.139-vpn.dhcp.yndx.net`, checkout `T-1414-e2-a2`, existing Python 3.14.7
and uv 0.13.10 ran **one unfiltered `bash scripts/check.sh`**. Own ALL-host numeric
PID preflight at 03:12:08.834284Z found runner root 27403, no heavy job and
631,488,512 bytes in the deduplicated runner tree. The exact 4,842-byte T-1427
guard (hash below) repeated preflight, froze HEAD and all 1,637 tracked files,
and enforced 7,000,000,000-byte job / 8,000,000,000-byte runner-union thresholds.

Ruff passed; **5,392 tests passed**, including all duration regressions, with one
existing Starlette/httpx deprecation warning, in 570.22 seconds. Guard exit was 0,
wall time 582.803449 seconds, from 03:12:23.607279Z to 03:22:06.411268Z.
All tracked hashes and HEAD were equal before/after. Independent ALL-host numeric
process verification at 03:22:11.667366Z found all 174 observed job PIDs and their
descendants, job PGID 16946, and guard PID/PGID 16942 absent.

Configured polling was 0.5 seconds across 1,064 snapshots. Actual gap minimum /
median / p95 / p99 / maximum were 0.533973 / 0.545123 / 0.549701 / 0.591563 /
2.290713 seconds; one gap exceeded one second. Sampled peaks were 5,727,125,504
job bytes and 6,371,278,848 runner-union bytes. These are sampled observations,
not continuous memory bounds; no guard stop or retry occurred.

Complete local evidence remains under ignored owned `data/duration-evidence-check/`:

| Evidence path relative to that directory | SHA-256 |
| --- | --- |
| `guard.py` | `2485ada3ab865a9f6803cf28e75bb925b8b1cfe1b90ed6ecc906fd07fad80ded` |
| `preflight-all.json` | `3e862b019546c2a8d5159879daeb8072644636b87ad7975c95728e94afe61bd4` |
| `canonical/preflight.json` | `db778296f6567ae649d14fb4ece19d7a4b298171a7c5346ebd23bcc2c85f74a2` |
| `canonical/check.log` | `a8b74a382075ff8f7314421c6a2b43a7aea8033e6f2bb1221e26f7bc0eef65f9` |
| `canonical/memory.jsonl` | `7cc56ddacce77efb6a3e02228aaa13d0fbf96493e32ad357e7c97335a873f8c7` |
| `canonical/frozen-before.json` and `frozen-after.json` | `a620fecd74c0a34cba425e7ada5e45f6db452be1200362b54a0d51b7655189f3` |
| `canonical/result.json` | `e88a51ee0d41f6e5115330de338bbfbb3dc8d292c4d3ccf585d4216137c44ff0` |
| `canonical/cleanup.json` | `dff98e75569150eaa97b0cdad8cd786ed074a2d1baccbf09d0573d0116e179eb` |
| `cleanup-final.json` | `efee34b2d75f9c8448c537d48d449a1ee7e3dff1d29408ae9fe5f227de532490` |

A1 is covered by compact RU/EN exclusions, repeated/title vetoes and ordinary
integer month/year controls. A2 is covered by repeated-field order/nonmutation,
unknown/fractional/compound forms, perpetual negation, quantifiers and title
fallback. These establish helper behavior only. T-1415 still owns integration and
actual selected-SKU/API evidence. At this historical checkpoint, publication was
held for actual Claude T-1429/account review, this task's actual other-vendor
review and a new native validation placement. Standing rule #5424 and the updated
task contract subsequently waived those gates.

## Resumed validation and submission, 2026-11-27

Attempt `T-1414-e2-a4` fetched origin and merged `origin/main`; main remained at
`b48db3049e34558dcd76aeeca7901a9d6ebcee9e` and Git reported already up to date.
The whole three-file task diff was reviewed against the contract and passed
`git diff --check`.

One unfiltered `bash scripts/check.sh` on clean HEAD
`fb823f023efca8ba4cce1ec78d20772668515f3e` exited 0: Ruff passed and **5,392 tests
passed in 662.60 seconds**, including all 123 duration regressions. The only
warning was the existing Starlette/httpx TestClient deprecation warning. Source,
tests and all tracked files remained unchanged during the check; this final
documentation update records the result.

A1 verifies explicit RU/EN exclusions and ordinary positive integer month/year
controls. A2 verifies repeated fields in either order without mutation,
fractional/unknown/compound evidence, positive and negative perpetual terms,
quantifiers and title fallback/veto behavior. Production selected-SKU integration
and its API/catalogue evidence remain T-1415's responsibility.

Submission `S-1337` was subsequently refused (`check_failed`): the hub's
`bash scripts/check.sh` exceeded its 600-second limit at approximately 76%, in
`tests/test_source_evidence_archive.py`. The runner excerpt reported no assertion
failure before termination. This incomplete hub check is separate from the local
5,392-test pass above and does not establish acceptance by the hub.

Standing rule #5525 assigns the shared suite runtime repair to T-1443 and directs
timeout-only submissions to stop retrying and block until that repair merges.
No check configuration, shared code or tests were changed here. Resume by merging
the T-1443 fix from `origin/main` and following the lead's revalidation/submission
instructions; the current implementation and all 123 regression cases remain
committed unchanged.
