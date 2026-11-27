# Selected-SKU source duration integration

Interface: `rank._duration_status(variant, requested)` delegates to
`search.duration_evidence.duration_status(requested, fields, identity_title=variant.name)`.
The dependency is the original T-1414 helper at
`fb823f023efca8ba4cce1ec78d20772668515f3e:src/search/duration_evidence.py`.
It must be merged through the prerequisite owner's reviewed integration before this
caller can run without the diagnostic overlay described below.

## Scope and evidence rules

Only the duration import and `_duration_status` change in production. Each ordered
`Срок действия` parameter supplies its original value plus original unit, separated
by a space. Repeated parameters remain separate. The selected SKU's original title
supplies fallback evidence and contradiction guards. Product-family names, sibling
SKUs, descriptions and query clauses do not supply source duration evidence.
Parameters, original units, titles, price and URL are never modified.

The helper returns `match`, `conflict` or `unknown`. Explicit RU/EN exclusion of the
requested term, a known different purchased period, and positive perpetual evidence
prevent confirmation. Matching fields cannot override a contradictory SKU title.
Absent/blank fields permit positive title fallback; a nonempty opaque field alone
cannot borrow positive title evidence. Existing opaque repeated labels do not erase
a separate explicit positive field, in either order, following T-1414's contract.
Fractional, quantified and compound source assertions remain conservative; terms
are not summed. A denied different period does not establish the requested period.
The helper documents the limits of its bounded RU/EN grammar.

This caller does not interpret queries or change release, edition, OS, capacity,
licence, API, recommendation or fallback ranking behavior. A nonrelevant fallback
card still reports duration `unknown`; explicit selection independently evaluates
that SKU and reports `conflict` when its source excludes the requested period.

## Bounded branch verification

This is an implementation checkpoint, not final acceptance. Baseline main is
`b48db3049e34558dcd76aeeca7901a9d6ebcee9e`; it does not contain T-1408's caller
checkpoint. No broad rank copy or prerequisite merge was performed. The exact
T-1414 Git blob was extracted into ignored, read-only
`data/source-duration-integration-check/overlay/duration_evidence.py`:

- Length: 4674 bytes.
- SHA-256: `de55d1e96df40e0babd6378d686f8ca7a9717de84e4c19ed910d02c8c9788710`.
- Independently checked before and after both diagnostic runs; unchanged.
- No helper copy, stub or replacement is tracked in this branch.

The dedicated `tests/test_source_duration_polarity.py` runs actual in-memory search,
fresh XML/feed/build/load/SQLite FTS search, FastAPI `/search`, and direct then cached
`/variant-badges` selection using TestClient. Generated catalogues are explicitly
synthetic, contain four real fixture families, and use genuine build entry points.
The last test uses the unchanged versioned feed fixture's CSP SKU411620, verifying
positive annual term, price1850 and original URL. No server is left running.

| Check | Exact baseline rank | Duration integration |
| --- | --- | --- |
| Initial 93 dedicated cases | 48 failed, 45 passed, 4.56s | 93 passed, 4.89s |
| Final 109 dedicated cases | 56 failed, 53 passed, 3.93s | 109 passed, 5.33s |
| Scoped Ruff, rank + dedicated test | — | Passed |
| Original 159 tracked test/eval files | Hashes recorded before | All unchanged after |

The added 16 final cases cover separate negative parameter units, equivalent
month/year repeated units, reversed opaque/positive fields, and fallback cards
with cheaper excluded/perpetual/unknown SKUs and positive siblings. Other cases
cover attached/separated RU/EN exclusions, inverse statements, contradictory order,
positive12/18/24-month controls, raw decimal boundaries, title veto/fallback,
perpetual and negated perpetual, quantified/compound uncertainty, family evidence
isolation, independent user/licence constraints, and selected SKU price/URL binding.
All assertions are strict. Independent T-1409 tests and frozen labels were not edited.

Each before/after comparison used one small existing-dependency Python process.
It appended the exact helper overlay to `search.__path__`, evaluated the exact
baseline rank source in the real rank module namespace, ran the dedicated tests,
then evaluated the tracked duration-only rank source and ran the same assertions.
Product entry points, query interpretation and the helper were unchanged. The
diagnostic is deliberately separate from proof of reviewed prerequisite merges.
One existing Starlette TestClient deprecation warning appeared in each first run.

Command used, from the checkout:

```sh
uv run --offline --no-sync python data/source-duration-integration-check/run.py
uv run --offline --no-sync ruff check src/search/rank.py tests/test_source_duration_polarity.py
```

The ignored directory retains `run.py`, the read-only baseline rank, `hashes.json`,
initial93 logs/manifest, final logs, and before/after test directories. Each final
FTS run retains 54 synthetic XML sources and their built products/FTS/metadata;
these are diagnostic source captures, not catalogue findings or official metrics.

| Artifact | SHA-256 |
| --- | --- |
| Baseline rank | `6cdafbdcf64661b0564009413ecb8df34b7a5db723e3db3dc844171290b672e3` |
| Duration-integrated rank | `ad1a2ab09ea26dd996a5fe9d71e57d3b648b092ba942e27a7d224d8b1601714a` |
| Final dedicated test | `9868ffa012a665b5a07a463434867de4ba15e78627d0110f1ddd1cd4d6938dbe` |
| Final before.log | `aeb43be02fac1fae92c89f9047b05139d935db2d7200bedef10b46068f08060a` |
| Final after.log | `aa5f7f245c5653b29ba670d46e38bb96027d6b3481040e1c17e4c6133458e365` |
| Diagnostic runner | `bab0d9b13d9b162d322863a41b30574d6d53e75a2f01154cbf237c0e4d8364fb` |

## Remaining acceptance gates

A1: bounded actual search and variant-selection evidence passes for excluded12-month
sources, genuine positive controls and selected price/URL binding. Final reviewed
T-1414/T-1408 integration and unchanged independent T-1409 strict public/source audit
remain required before final acceptance.

A2: bounded memory/FTS/API repeated, unknown, perpetual, decimal and title controls
pass, with original test/evaluation bytes unchanged. Fixed466DEV complete paired
payloads and official quality/no-regression are **not verified**. The task forbids
full-feed/DEV work without admission and a durable independently verified source/index.

gap: merge final reviewed prerequisites and run unchanged independent T-1409 strict
source/public-SKU memory/FTS/API oracles on the integrated revision.
gap: durable verified full source/index, fixed466DEV paired before/after payloads and
official quality/no-regression with frozen bytes unchanged.
gap: actual-runner admission for canonical `bash scripts/check.sh`, current-main
integration, actual other-vendor review, and native/publication clearance. No full
check, install, full feed, DEV, benchmark, submit or main trigger ran in this checkpoint.
