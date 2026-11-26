# Retained comparison determinism audit — T-1342

Date: 2026-11-26 UTC. Observed application revision:
`b999d8d2ad4c9fec87e38d81c565ca14fb4d8adf`.
Auditor: A-1357. Runner: `10.211.59.139-vpn.dhcp.yndx.net` (R1002).

This independent check covers SPEC F6/F8/AC-13 report comparison accounting and
read-only behavior. It does not measure retrieval quality, latency or website coverage.
No retained historical report, frozen label, catalogue or production file was edited.
The only additions are this report and
`tests/test_independent_comparison_determinism.py`.

## Reproducible inputs and independent expectations

`report_pair()` constructs two tiny schema-1 reports from three synthetic labels.
It uses public `search.metrics.evaluate` to populate records and aggregates, but
the expected comparison values below are independently tabulated constants in
`assert_oracle`, rather than output from a production arithmetic helper.
Artifact hashes identify explicitly synthetic byte strings, not real catalogue
or implementation evidence. The quality digest checks internal serialization
integrity only. These reports are schema-valid controls, never genuine measurements.

The first two queries both have text `архив / archive`, but their IDs and acceptable
products differ. `é:2` starts with Latin e-acute (U+00E9); `е:2` starts with Cyrillic
ie (U+0435). The unanswered query has ID `無:0`. Families, rationale and phenomenon
metadata include Latin, Cyrillic and CJK text.

| ID | Label | Engine before | Engine after |
|---|---|---|---|
| `é:2` | `group:α`, product | β then α; correct intent | α; correct intent |
| `е:2` | `group:β`, product | observed empty; missing intent | β; incorrect vendor intent |
| `無:0` | no answer, unknown | four distinct cards; correct intent | observed empty; correct intent |

These three labels occur separately in each of `v1/dev`, `v1/test`,
`challenge/dev` and `challenge/test`. Each split has population 3; each dataset
has population 6. The challenge remains supplemental to the `v1/test` headline.

Only the two answerable rows enter relevance denominators. Empty/four-card rates
use all three observed rows. Intent excludes the missing prediction before,
giving different ID sets even though both sides have some intent observations.

| Engine metric | Before | After | n before/after | Delta/status |
|---|---:|---:|---|---|
| Hit@1 | 0 | 1 | 2/2 | +1, measured |
| Recall@4 | 1/2 | 1 | 2/2 | +1/2, measured |
| MRR | (1/2 + 0)/2 = 1/4 | 1 | 2/2 | +3/4, measured |
| nDCG@10 | 1/(2 log2(3)) = 0.31546487678572877 | 1 | 2/2 | +0.6845351232142712, measured |
| Empty rate | 1/3 | 1/3 | 3/3 | 0, measured |
| Four-card rate | 1/3 | 0 | 3/3 | −1/3, measured |
| Intent accuracy | 1 | 2/3 | 2/3 | null, different observations |

Engine coverage is 1 except intent before (2/3). Naive has no observations:
all seven metrics have null before/after/delta, denominator 0, coverage 0 and
status `unavailable`. Website observes only `é:2` before and only `е:2` after,
both as correct rank-1 hits with correct intent. Each side has quality scores 1,
empty/four-card scores 0, denominator 1, relevance coverage 1/2 and other coverage
1/3. Every website delta is null with status `different observations`; matching
numeric averages and denominators cannot justify pairing different identities.

## Public entry points and results

At the observed revision, with the new tests present:

```text
uv run --offline --no-sync pytest -q tests/test_independent_comparison_determinism.py
6 passed in 0.19s; exit 0 (initial); 6 passed in 0.18s; exit 0 (final focused run)
uv run --offline --no-sync ruff check tests/test_independent_comparison_determinism.py
All checks passed!; exit 0
```

Four parameterized cases call `search.compare_reports.compare_reports(before,
after)` three times each, covering independent reversal of either input's case
order and recursive dictionary insertion order. Ranking list order stays intact.
All derived dataset content matches the unreordered reference and the independent
oracle. Repeated calls give identical canonical output bytes, preserve caller
inputs, and return detached nested provenance and latency objects. Reordering
case lists changes quality digests legitimately; equivalence is asserted over
derived semantic metrics, not the provenance hashes of different serializations.
Caller input snapshots retain dictionary insertion order as well as values.

A negative control swaps the acceptable products attached to the two equal-text
queries, then recomputes the integrity digest. The comparison returns
`incomparable`, empty datasets and reason
`v1/test query identities or labels differ`.

The CLI test invokes this public module twice through subprocesses with 20-second
timeouts, using temporary UTF-8 filenames and differently formatted JSON inputs:

```text
<current Python> -m search.compare_reports <tmp>/до.json <tmp>/後.json \
  --output <tmp>/comparison-0.md
<current Python> -m search.compare_reports <tmp>/до.json <tmp>/後.json \
  --output <tmp>/comparison-1.md
```

Both exit 0, produce byte-identical Markdown and report `Status: comparable`.
The tests assert the MRR row `0.250000 / 1.000000 / +0.750000 / 2 / 2`, null naive
scores with zero denominators, and null website delta despite scores 1 and
denominators 1. Each input's original bytes remain exactly equal after each call;
the output includes both SHA-256 hashes calculated independently from those bytes.
Temporary outputs are not retained or presented as historical evidence.

No concrete production defect was found in this bounded audit. This finding is
limited to these novel inputs and assertions; it does not prove every malformed
report is rejected or audit CLI filesystem-error diagnostics owned by T-1313.

## Integration gate

The first focused invocation found no installed pytest in this checkout. Running
`uv sync --offline --frozen` installed the committed lock locally and the focused
invocation then passed. No dependency/configuration file changed.

Canonical `bash scripts/check.sh` is pending a lead-assigned serial runner slot;
no full suite has been started. Full canonical green remains required for submit.
Lead message #3274 explicitly withholds admission and directs a committed handoff
and blocked status until scheduling permits the check. Current `origin/main` is
the observed revision; merging it requires no application changes.
