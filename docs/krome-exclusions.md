# Stacked parser integration: T-1436

## T-1601 review repair

Review of `S-1516` found that negative identity scope erased purchase and platform
clauses following the excluded name without a delimiter. Commit `6b81c80` repairs
that in `understand.py`: a real purchase/platform value recognized by the existing
constraint parser ends negative identity scope. Negative edition, version and
year qualifiers remain isolated. Complete sourced names retain precedence over
purchase-looking words inside their own names. `кроме того` / `кроме этого` are
connectives rather than exclusion markers. No public interface changed.

The original six reviewer reproductions, public ten-user API ranking and offline
agent fallback are now regression tests. The new tests also cover known, unknown
and misspelled negatives, all five markers, each purchase-clause type first,
invalid raw terms and complete literal names. No original assertions changed.
The missing owned [negative-scope](unresolved-negative-identity.md) and
[qualified-brand](qualified-brand-typo.md) documents were added.

The initial reproduction run records **66 failed** controls. After repair the
negative-scope file passes **158 tests** (92 new, 66 original), one warning,
22.99 seconds. The twelve complete acceptance/caller files pass **1,201 tests**,
one warning, 168.60 seconds. This includes all six prescribed A1/A2 files plus
unavailable retrieval, alias provenance, FTS boundaries, agent parse/tools and
suggestion-plan identity. Logs are under `data/krome-exclusion-check/`:
`review-negative-red.log`, `review-negative-green.log` and
`review-repaired-focused.log`.

After merging main `7b2068d` as `67a7e57`, the canonical check completed with
**Ruff PASS; 8,760 passed, one failed; three existing warnings; exit 1;
653.33 seconds**. The log is `review-repaired-project-check.log`. Its single
failure is the newly merged, unowned
`tests/test_suggest_category_ranking.py::test_a2_fixture_query_and_product_groups_match_pre_leaf_main`.
The exact node was reported to the lead; neither its assertions nor its frozen
snapshot was changed here.

A read-only diagnostic compared all 2,395 protected snapshot inputs. Excluding
only the independent `price_label` change being integrated by T-1419, eight
query/product groups differ, across these four exact Cyrillic inputs:

| Inputs | Query groups | Product groups |
| --- | --- | --- |
| `«Ма`, `Ма`, `ма` | Append `маршрутизатор`, `маршрутизаторов` | Append original TP-Link SKU 84937 |
| `Бэк` | Prior eight completions replaced by `router`, `routers` | Prior eight products replaced by TP-Link 84937 |

Using exact current-main knowledge as an explicit control restores all 2,395
protected outputs. Thus the differences arise from the stack's existing five
router aliases, independently of the purchase-scope repair. The original snapshot
remains unchanged. Full before/after records and the exact source knowledge
revision are in `snapshot-control.json`; `snapshot-control-summary.json` is the
compact diagnostic, and `snapshot-control.py` reproduces it.

The lead accepts the three ма additions and assigns their exact comparison
allowance to T-1419. The Бэк replacement is a regression: layout correction
compacts three Cyrillic letters into one Latin letter, while category scoping
tests the original input length and lets the new router scope displace existing
prefix matches. The production path is in unowned `suggest.py`; ownership or
coordination was requested rather than changing that file. Four strict owned
regressions now reproduce this for `Бэк` and `Бэкэ`, through `suggest()` and HTTP.
`Бэкэ` is an additional control outside the protected snapshot input set. The
prior groups are preserved as an independent oracle, without claiming that those
old fallback products establish backup relevance.

The canonical result above is a completed failing run, not a passing gate.

### Effective-prefix suggestion repair

T-1419 merged its exact `«Ма`/`Ма`/`ма` allowance into the frozen comparison,
and the lead then assigned `src/search/suggest.py` to this task. After merging
main `8b98a9c`, `suggest()` measures both existing category-scoping thresholds
(`>= 3` characters) on the shorter of the compact input and the compact prefix
that actually matched after a layout or transliteration fix. A layout fix that
compacts to one letter, such as `Бэк` to `r`, therefore no longer narrows
completions to the router scope. A lengthening transliteration (`ш` to `sh`)
cannot make a short input scope. Category prefixes of three or
more matched letters scope as before, whether typed directly (`серв`, `роутер`)
or through a layout fix (`hjenth` to `роутер`).

The four `Бэк`/`Бэкэ` regressions and ten router/layout controls pass. The
snapshot audit (`snapshot-control.py`) re-ran all 2,395 protected inputs: only
`«Ма`, `Ма` and `ма` differ, each only by the permitted append-only
`маршрутизатор`, `маршрутизаторов` and TP-Link 84937 records. A separate
differential (`effective-prefix-differential.py`) loads the unpatched merged
`suggest.py` as a second module and compares every group, including categories,
for all 5,464 fixture inputs plus ten extra layout and category inputs. Only
`Бэк` and `Бэкэ` change, back to their prior completions; they also regain the
backup-software category. `short-input-sweep.py` compares every one- and
two-letter Cyrillic and Latin input (3,540) across the unpatched, bounded and
unbounded matched-length versions. All three return identical output.

The prescribed A1 command passes **278 tests** and A2 passes **210 tests**; no
`__path__.append` remains. The canonical check on `3ee740d` completed with
**Ruff PASS; 8,972 passed, two failed; three existing warnings; 575.14
seconds** (`effective-prefix-project-check.log`). Both failures are
`tests/test_agent_llm.py::test_overdue_streams_release_the_whole_http_budget`
(`[False]`, `[True]`): 15 and 12 of 16 concurrent fake-gateway requests arrived
within its 0.3-second deadline. This branch changes neither that test nor the
LLM provider. Run alone five times, it failed in four runs on the unmodified
origin/main `8b98a9c` worktree and in three runs on this branch. T-1633 owns
this load-sensitive test; it was not edited here.

## Resumed integration after T-1530

The previous timeout block below is historical. T-1530 merged into main as
`5072c74`; lead message #6058 explicitly resumes this task for a main merge,
focused acceptance verification and resubmission. Merge `7d3b3a7` incorporates
that main without conflicts. `bash scripts/install.sh` passes using the locked
dependencies. No production code or test assertions changed during this resume.

On that merged tree, `bash scripts/check.sh` completes successfully:
**Ruff PASS; 7,599 tests passed; three existing Starlette warnings; exit 0;
564.41 seconds (9 minutes 24 seconds).** The local log is
`data/krome-exclusion-check/resumed-project-check.log`. This is a completed local
run, distinct from the incomplete hub checks below. No further local full run
is needed for this documentation-only note.

The focused command also passes **990 tests**, one existing warning, in
78.12 seconds:

```sh
uv run --offline --no-sync pytest -q \
  tests/test_krome_exclusions.py \
  tests/test_transliterated_product_specificity.py \
  tests/test_router_intent.py \
  tests/test_office_application_year_identity.py \
  tests/test_unresolved_negative_identity.py \
  tests/test_qualified_brand_typo.py \
  tests/test_unavailable_identity_retrieval.py \
  tests/test_alias_data.py \
  tests/test_agent_tools.py \
  tests/test_fts_identity_boundaries.py \
  tests/test_suggest_plan_identity.py
```

Its log is `data/krome-exclusion-check/resumed-focused.log`. These public parser,
memory, fresh SQLite FTS and HTTP controls verify A1's original Word 2019,
24-month term and Excel exclusion; SCAD groups 33800/33818; and complete routers
in the top four with modules 473262/473263 outside complete-router relevance.
A2's qualified-brand and unresolved-negative controls also pass. A separate
public `search()` probe confirms the exact query
`Independent Utility without neubla Ledger Basic Edition` retains Utility with
an empty constraints mapping. Additional synthetic uppercase and reordered
exclusion probes preserve Utility and an independently requested 13-user count.

Both helper module files resolve directly under `src/search`; scans find no
package-path injection in `src` or `tests`, and no helper overlay in the owned
data directories. The original Office and кроме test files retain SHA-256
`9e0559fd222455367d84981fa6158f93faeae99f2d72b09a901417c95ea46ef7` and
`f8958ba5ee1a7cf5b2c9efed2399464c2f945bac1367b6940495d2f8db21c802`.
The SCAD witness remains exactly 100,305 bytes with SHA-256
`eb141708edd8a0c694cb6c577ed4a9438102bfd6564eb9aefeddbcd1d80d935b`.
The whole task diff was reviewed against the amended contract; every changed
path is owned, rank retains only its inherited five-line router integration,
and `git diff --check` passes. No shared wiring line or check-infrastructure
edit was introduced by this task.

Submission `S-1506` was refused in message #6177 solely for the 600-second hub
timeout, at approximately 89%, with no assertion failure reported. The runner
automatically merged newer main as `f5deda3`; the completed local 7,599-test run
above predates that merge and is not claimed as a full check of that newer tree.
The lead was asked for the applicable retry-or-block decision in message #6178,
given the two historical refusals and the explicitly authorized T-1530 resume.
No check infrastructure or assertion changes were made in response.

Lead message #6179 confirms this is a fresh cycle after T-1530 and authorizes
one retry after merging current main and rechecking A1/A2. Main `d1918db` was
merged as `f07be33`, including the newer selected-SKU platform-evidence changes.
The same eleven complete focused files above pass again: **990 passed, one
existing warning, 96.44 seconds, exit 0**. The log is
`data/krome-exclusion-check/post-s1506-focused.log`. Repository Ruff and
`git diff --check` pass. Task parser, rank, knowledge and runtime test assertions
are unchanged from the completed local full run. No second local full run was
started, following the timeout policy. If this authorized retry also times out,
the task must block on check performance for the lead to handle.

## Initial integration history

The resumed integration merged `origin/main` at `c8bad43` without conflicts
(merge commit `27088d2`). This brings the reviewed identity-candidate and
router-scope helpers into the ordinary package. `bash scripts/install.sh`
installed the committed lock. No helper overlays or package-path injections
exist in the resumed workspace; historical overlay commands below describe
the predecessor phase only.

Commit `e08fe74` aligns exactly twenty failing unavailable-identity spelling
cases with the architecture contract: raw query and normalized query retain
the submitted typo, while interpreted identity uses the sourced corrected
brand. Each affected case now also compares the complete constraints mapping,
including requested edition, year and purchase requirements. All original
cases and fallback-card assertions remain. The two affected parameterized
tests pass all 80 cases (`340 deselected`, 3.32 seconds); scoped Ruff passes.

The initial ordinary-import integration run covered the six acceptance files
plus unavailable-identity retrieval: **705 passed, 22 failed, 62 errors**.
Twenty failures were the spelling assertions now aligned. The remaining two
were the exact alias-precedence failures documented below; neither test changed.
The 62 setup errors all require the missing original SCAD source witness at
`docs/audits/dev-quality-20261126/scad-source-products.json`, SHA-256
`eb141708edd8a0c694cb6c577ed4a9438102bfd6564eb9aefeddbcd1d80d935b`.
The original object `61def6f4dc17cd70ca83d8b1b418df609a607bdb` is also absent.
Missing custody and both failing alias node IDs were reported to the lead;
no source reconstruction or test relaxation was attempted.

The amended contract authorized the bounded production correction and ownership
of that exact witness path. A complete, exactly matched sourced group alias
containing literal `кроме` now suppresses the shorter product name embedded in
the alias. A full literal catalogue-name collision retains its priority, and
other alias rules are unchanged. Both original failing assertions remain intact.

The original SCAD bytes were recovered directly from commit `61def6f` in the
original Documents checkout, verified against the exact length and SHA-256
above before and after copying, and committed unchanged as `d0bd89a`.
`tests/test_transliterated_product_specificity.py` now passes **63 tests** in
4.05 seconds with ordinary imports and its default witness path.
The other six integration/retrieval files pass **726 tests** in 61.24 seconds,
including all 420 unavailable-identity controls and both original alias cases.
Together these runs verify all **789** focused cases without changing discovery.

Additional public-search probes verify the exact contract query
`Independent Utility without neubla Ledger Basic Edition` returns Utility
with no Basic edition constraint, and an uppercase `КРОМЕ` query excludes the
separate exact Ledger identity while retaining Utility. Both use explicitly
synthetic products. A novel `Everything кроме Cedar Desk` full catalogue-name
collision also retains the complete literal product over both its alias target
and the shorter `Cedar Desk`. The canonical full check is recorded separately below.

The first full check began before the amendment, passed Ruff and collected
6,901 items. It was interrupted (exit 130) while known source setup failures
still prevented completion. Its retained `project-check.log` is an incomplete
diagnostic, never a passing check. Final validation follows the source recovery
and parser correction.

## First completed canonical check, before bounded integration repair

On `37fab4e` (with subsequent documentation-only commits), the completed
`bash scripts/check.sh` passes Ruff and finishes **6,895 passed, 6 failed**,
three existing Starlette warnings, 483.87 seconds, exit 1. The complete local
log is `data/krome-exclusion-check/final-project-check.log`. No test was skipped,
removed or relaxed. All six failures were reported to the lead as required:

- `tests/test_agent_tools.py::test_free_string_os_matches_search_endpoint[Windows 11-group:3761]`
- `tests/test_agent_tools.py::test_free_string_os_matches_search_endpoint[Windows 11 Pro-group:3761]`
- `tests/test_alias_data.py::test_a1_rows_have_typed_directed_dated_provenance[intents.yaml]`
- `tests/test_fts_identity_boundaries.py::test_built_fts_and_memory_mandatory_boundaries["AnyDesk" AND-group:306539-constraints2-product]`
- `tests/test_fts_identity_boundaries.py::test_built_fts_and_memory_mandatory_boundaries[AnyDesk OR NOT NEAR(*)-group:306539-constraints4-product]`
- `tests/test_suggest_plan_identity.py::test_a2_corrected_available_identity_keeps_complete_context[Astra Linux 2024 Special edtion]`

The Windows cases cannot find the requested Kaspersky card. The AnyDesk cases
incorrectly acquire unavailable identities `anydesk and` and `anydesk or`.
The Astra year/edition suggestion is empty. The provenance test requires every
row's verifier to equal `agent:A-1010`, while the five inherited router rows
truthfully record `agent:A-1550`; changing their provenance to satisfy this
assertion would be inaccurate. None of these six test assertions changed.

Evidence A1: the merged package passes original Word/year/term/exclusion,
SCAD Kristall/Dekor, and complete-router top-four/module-boundary controls
through parser, memory, SQLite FTS and HTTP tests.

Evidence A2: qualified brand typo and unresolved negative controls pass, the
exact Utility query passes a public-search probe, both original literal-alias
assertions pass unchanged, and direct scans find no package-path injection or
helper overlay under the four owned data directories. Final submission still
requires a passing full check.

The amended contract subsequently authorized the precise repairs below; the
six failures above remain recorded as the original diagnostic.

## Bounded integration repair

Commit `3166f2c` pins `agent:A-1550` only for the exact five inherited router IDs
in `intents.yaml`: `router-hardware`, `router-hardware-genitive-plural`,
`router-hardware-russian`, `router-hardware-english`, and
`router-hardware-english-plural`. Every original row still requires
`agent:A-1010`. All other typed, directed, dated and sourced checks remain.
The knowledge authors themselves are unchanged and match original `c0b570c8`.

Commit `631825f` repairs the three parser causes, with no rank/tool/suggestion
source changes:

- Complete Windows release/edition platform phrases leave identity matching,
  while the original query and independent purchase/version/OS constraints stay.
- Raw trailing uppercase `AND`/`OR` syntax alone does not invent an unavailable
  group plan. Complete sourced names containing those words keep precedence;
  lowercase words and unknown plan labels remain meaningful requirements.
- A matching sourced OS edition does not require a year in its group display
  name. The year remains a selected-SKU constraint. Unsupported SKU years still
  produce conflicts and cannot yield matching suggestions.

The four complete formerly failing test modules pass **188 tests** in 25.86
seconds with their original runtime assertions. The seven stacked integration
and retrieval files, including thirteen new boundary controls, pass **802 tests**
in 49.78 seconds. These include the original Word, SCAD, router, literal-alias
and unavailable-identity cases. Scoped Ruff and `git diff --check` pass.

## Final passing validation

The complete repaired tree at `631825f` passes `bash scripts/check.sh`:
**Ruff PASS; 6,914 tests passed; three existing Starlette warnings; exit 0;
683.47 seconds (11 minutes 23 seconds).** The actual local runtime is retained
without claiming a faster runner time. The log is
`data/krome-exclusion-check/repaired-project-check.log`.

Evidence A1: the passing full check includes the unchanged Word 2019 / 24-month
Excel-exclusion controls, both exact SCAD identities, complete-router top-four
results and exclusion of modules 473262/473263 from complete-router relevance.
The original SCAD witness remains exactly 100,305 bytes with SHA-256
`eb141708edd8a0c694cb6c577ed4a9438102bfd6564eb9aefeddbcd1d80d935b`.

Evidence A2: the full check includes qualified-brand and unresolved-negative
controls and both original literal-alias assertions. The exact Utility query
also passes the direct public-search probe. Ordinary merged helper imports are
used; no helper overlay or package-path injection remains. All current owned
changes were reviewed against the amended contract. No code, fixtures or source
hashes changed after this passing run; only these validation notes were added.

## Runner timeout and retry

Submission `S-1440` was refused solely because the runner's complete check hit
its 600-second limit at approximately 64%; no assertion failure was reported.
The local 6,914-test passing result above remains a completed run, distinct
from that incomplete runner check.

The runner merged newer main as `287ac80`. On that tree all six prescribed
A1/A2 acceptance files pass **382 tests** in 32.70 seconds, and the package-path
injection scan passes. Main `d8244eb` was subsequently merged as `6a617dd`,
including the accepted archive-fixture isolation and hardware-family helper.
The task-owned implementation and original runtime assertions are unchanged
during these merges. No check/test infrastructure was edited for this task.

The merged tree at `6a617dd` then completed `bash scripts/check.sh` locally:
**Ruff PASS; 7,265 tests passed; three existing Starlette warnings; exit 0;
872.81 seconds (14 minutes 32 seconds).** This covers A1/A2 alongside the newer
main tests. The log is `data/krome-exclusion-check/retry-project-check.log`.
There were no task source or assertion changes during this run; only the
validation notes changed. The timeout-only refusal is retried once under the
standing runner policy; a second timeout is owned by T-1530 check performance.

The one authorized retry, submission `S-1458`, was also refused solely for the
600-second runner timeout (message #6046), at approximately 72%, with no
assertion failure reported. The runner merged main as `68ed32c` during that
submission. This runner check is incomplete; the completed local 7,265-test
result above was on `6a617dd`, before that automatic merge. Under standing
rule #5975 and lead instruction #5992, there is no third submission attempt:
T-1436 is blocked on **T-1530 (check performance owner)**. The implementation,
test assertions and check infrastructure remain unchanged; the branch is left
clean with these results committed for the performance owner and reviewer.

## Historical bounded checkpoint

Interface: `understand`, `is_excluded` and `positive_query` keep their signatures.
Explicit Russian `кроме` uses the existing sourced product/vendor/category
selector grammar. Positive application identity, year and purchase conditions
remain outside the negative clause. Unknown negative text cannot supply positive
qualifiers or invent an exclusion. Exact complete catalogue/source names
containing the literal word `кроме` protect that occurrence from query syntax.
There is no query, group, vendor or year whitelist in the implementation.

This was a bounded **incomplete** checkpoint, not acceptance or publication.
The predecessor contract required a blocked handoff after focused verification.
No current-main merge, full suite, install, feed/DEV evaluation, benchmark,
native push or submission is admitted in this phase.

## Additive selector interface

Lead objective amendment #5391/#5392 authorizes optional
`raw_span: {start: int, end: int}` only on a `кроме` selector whose `matched`
raw text also occurs inside a protected positive literal name. Ordinary
selectors retain `{kind, target, matched}`. The coordinates are half-open
Python string **character** offsets into the exact original query; they are
neither UTF-8 byte positions nor normalized-query coordinates.

`positive_query` validates integer types (excluding booleans), bounds and
`query[start:end] == matched` before removal. It merges overlapping validated
ranges and removes them in descending position order. Invalid or stale offsets
leave text untouched; that selector never falls back to global replacement.
The existing rank caller already passes the original query. No rank, API,
model or shared architecture edits are needed. Architecture owner T1338 was
sent this exact interface in message #5394.

Example: `Всё кроме Beacon Suite кроме Beacon Suite` keeps the complete
synthetic product name `Всё кроме Beacon Suite` and excludes the separate
`Beacon Suite` selector. Both excluded occurrences in a repeated multiclause
query retain their own offsets. A raw delimiter that already distinguishes
the occurrences does not require extra metadata.

## Source custody and unchanged guards

Started at `b48db3049e34558dcd76aeeca7901a9d6ebcee9e`; fast-forwarded only to the
explicitly authorized original T1270 checkpoint
`a9058cfd28163b105abbb97c2a7ce578a1735184`.
Original parser: 70,217 bytes, SHA-256
`bf16cc8f586aa490a6ba8494dba0ad6d557e8778bf3ddaea32535679e0928129`.

The original five failing `кроме` tests and five passing `без` controls remain
unchanged in `tests/test_office_application_year_identity.py`, SHA-256
`9e0559fd222455367d84981fa6158f93faeae99f2d72b09a901417c95ea46ef7`.
Its fixture uses the genuine sample feed plus complete ordered SKU projections
from the original nine-group manifest, SHA-256
`d86e4d834aa737cd2f98cf4c7cb839b0a677728dcbb80f8d5851d6c9ae2fe0b6`.
These are tiny source-derived controls, not a new full-feed measurement.

Exact unmerged original helpers are read-only ordinary files in the owned,
ignored `data/krome-exclusion-check/overlay/`, appended to `search.__path__`:

| Git revision / source | SHA-256 |
| --- | --- |
| `35e8e566ec84ef5d2b3e5b7c17fe920a4ca75d19:src/search/identity_candidates.py` | `71c379f442aa46c5db02561e26ffdf06351af04f323c1763b259b7267f1e4931` |
| `7a1ece8239660e68c395d586016e9cbc7066f139:src/search/router_scope.py` | `77620e76f59c8cde070f91dec1860a00c2ab10cae57207f442f0820c58d89ccc` |

No helper was reconstructed, stubbed or tracked. Original parser/doc bytes
were independently read from Git and sent losslessly with lengths and hashes
to the lead and T1437; helper originals were also sent to T1437.
The baseline parser copy is separately read-only under the owned ignored
`baseline/` directory. Rank remains unchanged, SHA-256
`9e2acb16157e219a369ffa1b31659e0e321dede27753c2c30781f5a36eb3e5ff`.

## Focused evidence

Tests-first commit: `e67f105`. Parser/tests checkpoint:
`9dac9470d5085556fea085235d13d12f4324630e`.
Parser SHA-256:
`1baebfd8ef751f07fc360371dc84dc90835b24bd2e77ba89d1f62ae2b6669473`.
New tests SHA-256:
`f8958ba5ee1a7cf5b2c9efed2399464c2f945bac1367b6940495d2f8db21c802`.

Commands, using existing locked dependencies only:

```sh
uv run --offline --no-sync ruff check src/search/understand.py tests/test_krome_exclusions.py
uv run --offline --no-sync python data/krome-exclusion-check/run-focused.py -q tests/test_krome_exclusions.py tests/test_office_application_year_identity.py -k 'krome or native_identity_purchase_and_exclusion'
uv run --offline --no-sync python data/krome-exclusion-check/run-baseline.py -q tests/test_krome_exclusions.py -k complete_positive_source_names
git diff --check
```

Scoped ruff and diff checks pass. Final focused run: **83 passed, 2 failed,
78 deselected**, one existing dependency deprecation warning, 3.33 seconds.
All original 10 controls pass; the new file contributes 73 passes and the two
retained independent failures. Baseline replay: **2 passed, 2 failed**, with the
same two alias failures on exact original parser bytes.

A1 evidence: the unchanged original query
`Microsoft Office Word 2019 на 2 года кроме Microsoft Office Excel 2021`
now retains Word `group:162037`, year 2019, duration 24 months, exact Excel
exclusion and no false unavailable identity. The corresponding `без` query
continues to pass. The parser, memory, fresh SQLite FTS, injected HTTP and disk
HTTP entry paths all pass. Ranked Word has year `match`, term `unknown`; no
excluded Excel result card survives. Every HTTP client closes.

A2 evidence: novel genuine reordered, comma/newline/conjunction, uppercase,
multiclause, native/translit, vendor and category controls pass through those
same five entry paths. Unknown and misspelled selectors invent no exclusion
or positive year. Synthetic literal product names, punctuated full selectors,
repeated literal/exclusion strings, Unicode character coordinates and ordering
pass, including the existing memory and FTS rank callers. Mutation, stale
offset and overlapping-range controls preserve unrelated text. Product/source
objects remain unchanged. A2 is **not fully verified** because the independent
alias-priority failures below remain active.

## Active independent failures and retained history

The exact synthetic aliases `Всё кроме Beacon Suite` and `кроме Beacon Suite`
map to `group:literal` (`Orbit Tool`), alongside a separate product named
`Beacon Suite`. Neither original nor repaired parser creates an exclusion, but
both choose the shorter product instead of the complete alias. The same
assertions fail unchanged in the original-parser replay. General alias/product
precedence belongs to T1438 under lead #5392; no identity-priority patch was
made here. Node IDs:

- `test_a2_complete_positive_source_names_protect_literal_krome[alias-Всё кроме Beacon Suite]`
- `test_a2_complete_positive_source_names_protect_literal_krome[alias-кроме Beacon Suite]`

Ignored retained logs under `data/krome-exclusion-check/` include
`original-red.log` (original 5 FAIL / 5 PASS), `first-patch.log`,
`second-patch.log`, `third-patch.log`, `fourth-patch.log`, `final.log`, and
`alias-baseline.log`. Initial authored oracle mistakes were corrected against
actual source bytes: Microsoft is `Microsoft Corporation`, AnyDesk's supplied
translit source is `каталог`, and the synthetic exact alias uses a group target.
The semicolon order control explicitly checks omission of unnecessary span
metadata. No historical failure log or original test was removed or weakened.
`checkpoint.json` records current source/test/manifest/feed hashes.
Unrelated inherited spelling failures remain assigned to T1437 and were not
rerun or repaired here.

gap: T1438 must resolve the two retained exact-alias versus shorter-product failures under assigned ownership.
gap: Integrate reviewed T1270/current-main and completed rank/helper/API checkpoints before final acceptance.
gap: After admission, run canonical scripts/check.sh, independent original-oracle review, full verified catalogue and complete 466 DEV paired responses, and retained actual-vendor/Claude-account/NEW-native gates.
