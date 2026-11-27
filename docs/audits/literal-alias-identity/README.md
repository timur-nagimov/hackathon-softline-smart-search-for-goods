# Literal alias identity audit — T1438

Current contract: user-relayed amendment #5443 adopts research delivery. The active
test file now has the 11 passing controls on current main. The full original 50
strict guards and all original assertions are preserved unchanged in
`regression_cases.py` as copyable report material for T-1440/T-1441. This authorized
ownership split supersedes the earlier blocked-delivery plan described below.
No existing shared/predecessor test was changed. `cases.json` now also includes
all 50 ordinary-import observations on current main `b48db30`, with fix-task owners.

Interface: no application interface or production file changes. The owned pytest
module contains the passing audit controls. Current `run.py` uses ordinary imports
from the checked-out package. Historical audit commit `53082d9` used exact,
hash-checked originals under the authorization then in force; the lead reset
#5424 ended that overlay workflow. No further overlay runs are authorized.
`cases.json` records ten complete minimal inputs, expected contracts, baseline
parser responses and checkpoint responses from five real entry paths. `pins.json`
records source and retained log byte lengths/SHA-256. Historical unresolved runtime
findings remain research evidence and do not claim that the production fixes pass.

## Evidence and priority contract

Read AGENTS, SPEC F2/F3, shared models/architecture, `knowledge.py`, existing
knowledge scope tests, and current `aliases.yaml`. F2 requires directed sourced
knowledge and preservation of hard qualifiers. F3 says exact > alias > typo;
architecture says FTS is candidate evidence, while explicit identity and hard
constraints remain independent. Sources preserve relation, scope, evidence status,
date and verifier. The name proposal helper explicitly says proposals are mentions,
not relevance or constraint verdicts, and caller-supplied aliases assert provenance.

These contracts do **not** establish that every alias beats every product. A full
literal catalogue name equal to a conflicting alias should keep F3's exact-name
priority. An unambiguous, complete documented alias should, however, not silently
lose to an incidental shorter product embedded inside its words. Full query
coverage, actual resolved target and source scope must be considered together.
Neither a URL nor matching bytes alone verifies an alias's semantics.

Original T1436 rows are **synthetic**, `evidence_status: proposed`,
`verified_by: synthetic-test`, `source_url: catalog`, scope `Synthetic only`.
They are not verified aliases from the real feed. Their expectations are conditional
adversarial witnesses: given this unique supplied mapping and no equal full-name
competitor, preserve the complete identity and do not reinterpret literal `кроме`.
No claim that these product names exist outside the fixture is made.

The independent source-backed interference control uses the unchanged genuine
`office-home-business` knowledge row and genuine sample-feed `group:391338`, with
one explicitly invented competitor called `Office`. Its `catalog_documented` row
points to SPEC §1.2/feed-profile §7 and explicitly states 2024 preference while
preserving other years; it does not claim independent full-feed verification.
This tests documented source semantics without promoting proposed fixtures to facts.
No negation-looking real alias was found in the current knowledge rows used here.

Ambiguous equal-scope rows provide no unique identity. The strict new guard permits
both exposed hypotheses or conservative unresolved fallback, and rejects silent
first-row certification. SPEC does not define a detailed ambiguity representation;
the successor owner must choose one explicitly. This policy request is distinguished
from the concrete alias-coverage and literal-exclusion discrepancies.

## Exact original case and custody

Original inputs, without renamed IDs or normalized-source substitution:

```text
query/source: Всё кроме Beacon Suite
also preserved: кроме Beacon Suite
Product(product_key='group:literal', name='Orbit Tool')
Product(product_key='synthetic:beacon', name='Beacon Suite')
type=alias, target=group:literal, direction=source_to_target
source_url=catalog, verified_on=2026-11-26, verified_by=synthetic-test
evidence_status=proposed, scope=Synthetic only, note=Literal name
```

Expected under the conditional mapping: `group:literal`, no exclusion, retained
alias evidence. Actual on **both** exact original and repaired parsers:
`synthetic:beacon`, mechanism `exact`, `constraints={}`, `sources=[]`.
All five checkpoint entry paths retain the original raw query and normalized
query but select the shorter Beacon product. With memory/FTS/HTTP, it becomes a
relevant card despite being an incidental mention. Complete selected cards,
including empty selected SKU for the original variantless objects, are preserved
in `cases.json`. The original test and baseline log were never edited or rerun as
a predecessor suite; the new audit independently reproduces their minimal inputs.

Independently decoded producer messages #5403/#5404 and #5406–#5412; verified byte
lengths and SHA-256 before any runtime probe. Custody remains read-only under
`data/literal-alias-identity/custody/`, separate original and repaired filenames:

| Original | Bytes | SHA-256 |
| --- | ---: | --- |
| T1436 parser, checkpoint `9dac9470d5085556fea085235d13d12f4324630e`, unchanged at final `08ae9db268fdabd6ad3aefd58b5c4c75acda80d5` | 72692 | `1baebfd8ef751f07fc360371dc84dc90835b24bd2e77ba89d1f62ae2b6669473` |
| T1270 baseline parser, `a9058cfd28163b105abbb97c2a7ce578a1735184` | 70217 | `bf16cc8f586aa490a6ba8494dba0ad6d557e8778bf3ddaea32535679e0928129` |
| Original T1436 `tests/test_krome_exclusions.py` | 8610 | `f8958ba5ee1a7cf5b2c9efed2399464c2f945bac1367b6940495d2f8db21c802` |
| Original T1436 `docs/krome-exclusions.md` | 8253 | `109b3a2b2c2d939c2f18ee36fd3c03dbd89ee1bec0fb20721e81d9897b047c72` |
| Producer's baseline log (reported original 2 FAIL / 2 PASS) | 4893 | `b5a7bf797273733e3abf115263ba925a39da65476d67bb0e914e88054df51962` |
| Original identity helper `35e8e566ec84ef5d2b3e5b7c17fe920a4ca75d19` | 7283 | `71c379f442aa46c5db02561e26ffdf06351af04f323c1763b259b7267f1e4931` |
| Original router helper `7a1ece8239660e68c395d586016e9cbc7066f139` | 6416 | `77620e76f59c8cde070f91dec1860a00c2ab10cae57207f442f0820c58d89ccc` |

No source was recreated, stubbed or copied into tracked application paths. These
original Git objects are absent in this checkout; relayed exact bytes were used.
The historical runner failed on absent, writable or hash-mismatched originals.
Future verification uses ordinary imports after formal dependencies merge.

## Runtime boundaries

Both parser snapshots use their exact original helper dependencies. Everything
else stays at checkout base `b48db3049e34558dcd76aeeca7901a9d6ebcee9e`, including:

- API SHA-256 `6283ed17200c9a752f75a33052c52c2421b96c4b0cf3cf53a7ef3dcabacfc3dd`.
- Rank SHA-256 `6cdafbdcf64661b0564009413ecb8df34b7a5db723e3db3dc844171290b672e3`.
- Knowledge loader SHA-256 `98182b1e838fd39218adf0818aebf86159af259fae8686f33d859be1c0ba04f7`.

This is explicitly a **mixed runtime**, not assembled T1436 production acceptance.
The producer used a different rank (`9e2acb16…`); its full runtime claims are not
inherited. The five paths are direct `understand`, memory `search`, fresh schema-
correct SQLite FTS `search`, injected-products HTTP `/search`, and disk-loaded
products/FTS HTTP `/search`. No rank/API entry is mocked. Clients close after
each request, source products remain unchanged, and no server is left running.
The tiny FTS fixtures include actual supplied aliases in the alias column.

## Novel strict controls and observed outcomes

Current-main evidence, collected after the amendment with ordinary package imports:
the complete original 50 guards gave **11 PASS / 39 FAIL in 2.40 s**. These are
separate from the historical mixed-runtime counts. Every input and its expected
and actual response is in `cases.json` under `current_main_b48db30`. Fix ownership:

| Current-main discrepancy | Fix owner | Failing entry paths |
| --- | --- | --- |
| Two complete Beacon aliases lose to shorter Beacon product | T-1441 | All 5 for each alias (10 failures) |
| Complete `Archive без Quartz Kit` creates a Quartz exclusion | T-1440 | All 5 |
| Complete `Studio кроме Lantern Pack` alias plus independent Quartz exclusion/term loses identity and fails to parse the independent `кроме` clause | T-1440 for syntax, T-1441 for identity | All 5 |
| Equal-scope alias targets silently depend on row order | T-1441 | Both orders through all 5 (10 failures) |
| Documented Office alias loses to synthetic embedded `Office` | T-1441 | All 5 |
| Documented Office alias plus 2031 yields year-conflict card with `relevant=true` | T-1441 source-scope triage, involving rank owner if required | Memory, FTS and both HTTP paths (4 failures) |

On current main, complete literal `кроме` product names and the full literal-name
collision guards pass all five paths; the genuine year-preservation parser guard
also passes (11 total). Current main lacks the new independent `кроме` grammar,
so the qualified-alias case has **no Quartz exclusion**, unlike the historical
T1436 checkpoint. It still retains duration 24 and selects the shorter Lantern.
No false `кроме` exclusion is claimed on this main snapshot. Baseline mixed-source
observations below must not be substituted for these current-main results.

Every row below was exercised through all five checkpoint paths. Exact products,
alias rows (including order), input hashes, expected outputs, parser responses,
and compact selected-card evidence are in `cases.json`.

| Control | Expected | Actual checkpoint | Original baseline parser |
| --- | --- | --- | --- |
| Original two Beacon aliases | Complete unique supplied alias, no exclusion | Short Beacon wins; no exclusions or alias evidence | Same failure, predates patch |
| Literal `Studio кроме Lantern Pack` product, shorter Lantern competitor | Complete literal product; no exclusion | PASS all 5 | PASS |
| Literal `Archive без Quartz Kit` product, shorter Quartz competitor | Complete literal product; no exclusion | Empty identity; fabricated exclusion `group:short`, matched `без Quartz Kit` | Same failure, predates patch |
| Alias `Studio кроме Lantern Pack` → Orbit Tool, query adds `на 2 года кроме Quartz Kit` | Orbit, duration 24, only Quartz excluded; full positive alias retained | Correct duration and Quartz exclusion, correct positive text; shorter Lantern selected | Alias still loses; baseline also lacks the real `кроме` exclusion |
| Full literal catalogue name identical to conflicting alias | Literal full product wins | PASS all 5 (`group:collision`) | PASS |
| Same complete alias → Orbit and Delta, equal scope/evidence; reverse rows | No uniquely certified target without disambiguation | First row wins; reversal changes target from `group:first` to `group:second`; no exclusions | Same failure, predates patch |
| Genuine Office alias + genuine target + synthetic short `Office` competitor | Documented complete alias target `group:391338` | Synthetic short `Office` wins; source evidence empty | Same failure, predates patch |
| Genuine scoped Office alias plus explicit `2031` | Preserve year; conflicting 2024 SKU cannot satisfy query | Parser preserves year/no exclusion (PASS); older rank returns `relevant=true`, section `Требует проверки ограничений`, year `conflict` (4 strict FAIL) | Parser year preservation PASS |

The last observation is a secondary older-rank issue, **not** evidence that
T1436 introduced a qualifier regression. The selected genuine SKU is `473582`;
the API honestly reports conflict, yet the relevance flag still counts it. A rank
owner must check current assembled relevance semantics before deciding a repair.

The qualified-alias guard reaches and passes the 24-month, exact Quartz exclusion
and `positive_query` assertions before failing on identity. It never asserts the
excluded product as selected. Full-name collision guards prevent resolving the
failures with a blanket alias-over-product rule. Row reversal exposes ambiguity
instead of blessing deterministic file ordering as evidence.

Static repair locations in the exact checkpoint are `search.understand`:
`_scoped_negations` builds protected literal names only for `кроме` and its
`literal_krome` rejects every other marker. `_prefer_specific` suppresses shorter
prefixes but misses embedded identities. `_understand` gives an exact product
mention 110 versus a complete alias 108, so the shorter mention wins before length
can help; a full literal product gets 118 and correctly wins the collision guard.
Equal alias candidates are stably sorted and only the first is selected. The
successor must preserve the latter full-name behavior while fixing coverage and
ambiguity; broad score increases or hardcoded alias strings are not justified.

## Focused verification

The following historical commands used only owned tiny controls and existing
locked dependencies, before the reset. Their parser-mode runner belongs to commit
`53082d9`; these are evidence provenance, not current execution instructions:

```sh
uv run --offline --no-sync python docs/audits/literal-alias-identity/run.py checkpoint -q --tb=short
uv run --offline --no-sync python docs/audits/literal-alias-identity/run.py baseline -q --tb=short -k parser
uv run --offline --no-sync python docs/audits/literal-alias-identity/run.py checkpoint -q --tb=short -k documented_complete_alias
uv run --offline --no-sync python docs/audits/literal-alias-identity/run.py baseline -q --tb=short -k 'parser and documented_complete_alias'
uv run --offline --no-sync ruff check tests/test_literal_alias_identity_audit.py docs/audits/literal-alias-identity/run.py
git diff --check
```

Chronology matters for counts: first 45-case run **11 PASS / 34 FAIL** (2.26 s).
One justified rerun after adding full evidence capture gave the identical counts
(1.11 s). The five new documented-alias controls then gave **5 FAIL / 45 deselected**
(0.89 s). Thus the final 50 guards have **11 passing, 39 active failing outcomes**,
not a fresh all-50 run. Baseline nine parser controls gave **3 PASS / 6 FAIL /
36 deselected** (0.33 s), and its one new documented-alias parser control **1 FAIL /
49 deselected** (0.31 s). No baseline multi-entry result is claimed. One existing
Starlette/httpx deprecation warning appears. Scoped ruff and diff-check pass.
No failures were skipped, weakened, deleted or converted to expected failures.
That statement describes the historical diagnostic phase. Under the later explicit
research amendment, all 50 exact guards were transferred intact into report
material; the 39 failures are assigned to fix-task regression ownership, not
claimed as green or silently discarded.

Evidence capture used `LITERAL_ALIAS_AUDIT_OBSERVATIONS=<own ignored JSONL path>`.
Retained logs: `checkpoint.log`, `checkpoint-recorded.log`, `baseline-novel.log`,
`checkpoint-additional.log`, `baseline-additional.log`; hashes are in `pins.json`.
Original producer log and all original tests remain separate, immutable custody.
The initial committed test had two 101-character lines; those formatting errors
were corrected without assertion changes before the final scoped ruff pass.
Whole owned source/report diff and every structured case were reviewed. All 56
recorded source/custody/log pins were reverified, and all 44 pinned tracked
source/knowledge/shared/fixture files compared byte-for-byte to `b48db30`.

A1 evidence under the amended contract: `cases.json` contains all ten exact minimal
queries/catalogue rows, evidence status, expected selection/exclusions and all 50
ordinary current-main observations. Each discrepancy has T-1440/T-1441 ownership;
the table above identifies every failing path. Historical original and checkpoint
parser results remain separately attributed.

A2 evidence under the amended contract: the active test module retains five full
literal-name collision controls, five complete literal `кроме` product controls,
and one genuine explicit-year preservation control (11 total). Full original red
assertions remain byte-identical in report material for the fix tasks. The final
canonical check confirms the active test outcome; this research task does not
claim that the separately reported production discrepancies have been repaired.

No shared, production, knowledge, frozen or original-test files changed; no wiring
line was necessary. The earlier bounded phase ran no full suite, install, main
merge, feed/DEV measurement, benchmark, submit or native push. Lead reset #5424
superseded the earlier lead holds: merge origin/main, run canonical check once,
and submit only when acceptance holds. Ordinary future focused verification is
`uv run --offline --no-sync python docs/audits/literal-alias-identity/run.py -q`.
Production repairs still require the owners of `understand.py` and `rank.py`;
this research task does not acquire ownership from the reset.

The first canonical check started before the contract amendment and was interrupted
when the active test scope changed: 1203 passed, then KeyboardInterrupt after
77.45 s. This is an **incomplete** run, not a passing canonical check. Its log is
retained as `canonical-check.log`. The final canonical check runs after the
amended research split: **ruff PASS; 5280 tests PASS, one existing deprecation
warning, 653.18 s**, exit 0. Its complete log is `final-canonical-check.log`.
The active audit file contributes 11 passing controls. Origin/main was fetched
and merged before this check (already up to date at `b48db30`). No filtered
replacement or second completed canonical run was used.

gap: Dedicated parser successor must protect complete literal `без` identities without erasing independent exclusions.
gap: Subsequent parser successor must resolve full alias coverage and evidence ambiguity while preserving literal full-name priority and hard qualifiers.
gap: Rank owner must assess the older mixed-base `relevant=true`/year-conflict observation against current reviewed runtime.
gap: T-1440/T-1441 must add their assigned report cases as regression tests with their production fixes; the research report does not claim those fixes are complete.
