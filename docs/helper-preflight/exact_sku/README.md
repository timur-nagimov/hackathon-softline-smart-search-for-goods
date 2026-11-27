# Exact SKU snapshot preflight

Review date: 2026-11-27 UTC. Target: T-1376 commit
`d92737da85ec1dc23e27ed0763e8b9362a78d5df`, `src/search/exact_sku.py`.
Verdict: no concrete defect found within the documented helper interface in the
bounded code and adversarial review below. Canonical check and publication are
pending explicit actual-runner admission; this is not a current-main certificate.

## Exact source custody

The archive `reviewed_source.py.txt` is the exact 2,092-byte helper, SHA-256
`d4c0460493641c3d56b46ab204c60230ad51d5cde8b3226be6219d26cc54b277`.
Lead #3986 independently supplied that pin before receipt. Broker A-1459 relayed
the helper and original tests in numbered lossless messages #4281–#4283; each
complete file was decoded and its size/full SHA verified before execution.
Original author documentation arrived in #4309 and was verified similarly.

`manifest.json` retains the independent helper pin. `author_manifest.json`
records the Git revision, original path, size and hash for all three archived
files. `author_tests.py.txt` (7,668 bytes) and `author_doc.md.txt` (3,356 bytes)
are inert exact author material, read to assess novelty and interface scope.
No author live workspace, reconstructed helper, production edit, shared wiring,
network data acquisition or frozen evaluation change was used.

## Independent cases and results

`make_cases.py` constructs complete synthetic Product/Variant inputs and
independently selected expected outputs. The first 16 expectations were committed
in `d573144` before source receipt. After reading the 68 author-test cases,
seven additional cases were added to exercise new relationships. All 23 cases
are in `cases.json`; `results.json` preserves every complete input, actual
output, expected output and caller-nonmutation result, plus three sequential
nested-mutation calls on the same mutable catalogue. All actual outputs equal
their strict expectations.

The novelty claim counts the following distinct relationships, rather than
renamed identifiers or overlapping basic rejection cases:

| Case IDs / sequence | Difference from original author tests | Independent expectation |
| --- | --- | --- |
| nfc-distinct, nfd-distinct | Both canonical spellings coexist in different families; author tests only offer one spelling and reject the other | Each literal spelling selects only its own row |
| case-sensitive-sharp-s, casefold-peer-literal | Both casefold-equivalent spellings coexist; author tests use an absent altered spelling | Each literal source identifier retains its own family |
| nested-marker-literal | Source identifier itself starts with SKU- after a separate marker | Strip exactly one marker; preserve the whole identifier |
| bare-marker-source | The source identifier itself is the word SKU | A marker requires whitespace and a following token, so the bare exact source token resolves |
| marker-lookalike-source | Marker lookalike is inside an existing identifier, rather than used as a marker | Preserve it literally after an ASCII marker |
| ordered-source-list-conflict | Repeated source fields differ only in their nested list order under repeated product keys | Preserve source order; return ambiguity |
| third-row-source-conflict | Two agreeing rows coexist with a third contradictory row | Agreement is required across all rows; no majority selection |
| explicit-year-source-conflict | Explicit year exists in contradictory source rows | Marker bypasses only the year guard, leaving source ambiguity |
| nested-mutation agree/conflict/restore | Nested provenance changes in place then is restored, without replacing the catalogue or SKU | Verdict changes unique → ambiguous → unique; no stale cache |

Supporting cases cover absent canonical spelling, marker boundaries, positive/
negative/disjunctive extra clauses, nested observation-date conflicts in both
orders, bare/explicit/absent future years and outer whitespace. Some overlap
author coverage and are not counted as novel merely because their values differ.

`tests/test_preflight_exact_sku.py` executes the exact archived public helper
through an isolated temporary module. It verifies literal expected results,
all product permutations and reversed offer order for every recorded case,
nested mutation/restoration, fresh result dictionaries, caller input preservation
and restoration of the temporary import entry.

## Controls

Two archive controls (truncation and same-size corruption) fail integrity checks
before loading. Two deliberate in-memory edits of the actual helper are compiled
separately: discarding duplicate Variant disagreement fails
`ordered-source-list-conflict`; applying NFC normalization during SKU matching
fails `nfc-distinct`. A helper returning the expected answer while changing
nested caller provenance is also rejected. The pinned archive remains unchanged.
These are expected failing controls inside passing tests, not production edits,
weakened assertions or xfails.

## Replay and observed validation

From a fresh checkout with the project's existing locked environment:

```bash
.venv/bin/python docs/helper-preflight/exact_sku/replay.py
.venv/bin/python -m pytest -q tests/test_preflight_exact_sku.py
.venv/bin/ruff check docs/helper-preflight/exact_sku/ tests/test_preflight_exact_sku.py
```

Observed bounded run: replay produced 23 matching static results and three
matching nested-mutation results; pytest reported **32 passed in 0.04s**;
focused Ruff reported **All checks passed**. The tests also compare replay
results with the committed complete result archive. No server was started.

## Scope and remaining gate

The documented interface accepts one whitespace-free literal source identifier,
with optional ASCII case-insensitive SKU marker and surrounding whitespace.
Punctuation/Unicode/case stay literal. Unsupported marker punctuation, internal
whitespace and extra clauses return None; they must continue through normal
query interpretation. Bare short numbers, 20xx years and documented release-like
tokens may be ambiguous. Those are interface limits, not defects or new grammar.

A unique identity does not establish licence/platform suitability, compatibility,
availability, a chosen price/URL, or fulfilment of SPEC F2/F3/F4 and AC-3/5/6
across the product. T-1376 owns implementation; T-1287 retains rank/API,
memory/FTS, selected commercial fields and the 466-query DEV integration work.
This synthetic preflight makes none of those integration or quality claims.

A1: bounded snapshot evidence complete: pinned helper, 23 complete static records,
three mutation records and at least six independently motivated novel relationships.

A2: focused archive/replay, corruption, semantic-control, order and nonmutation
checks pass. Required `bash scripts/check.sh` remains unrun under lead
#4307/#4312 actual-runner admission restrictions; submission is not yet permitted.
