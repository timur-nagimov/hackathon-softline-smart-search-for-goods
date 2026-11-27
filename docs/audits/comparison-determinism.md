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

The following scheduling note records the original focused audit checkpoint;
the admitted canonical result follows below.

The first focused invocation found no installed pytest in this checkout. Running
`uv sync --offline --frozen` installed the committed lock locally and the focused
invocation then passed. No dependency/configuration file changed.

Canonical `bash scripts/check.sh` is pending a lead-assigned serial runner slot;
no full suite has been started. Full canonical green remains required for submit.
Lead message #3274 explicitly withholds admission and directs a committed handoff
and blocked status until scheduling permits the check. Current `origin/main` is
the observed revision; merging it requires no application changes.

## Admitted canonical integration — 2026-11-27 UTC

Auditor A-1524 ran the single replacement authorized by ROOT #4958/#4959 on
actual R1002, `10.211.59.139-vpn.dhcp.yndx.net`, using existing CPython 3.14.7
(Clang 21.0.0). Frozen HEAD was
`14bd1c076af92210c5fd6e329b6293fdcabccb90`, containing original audit
`b75f28de05471381e06bac61760678c8fe2a1e06` and merged authoritative main
`b48db3049e34558dcd76aeeca7901a9d6ebcee9e`. No focused test was repeated,
dependency installed, or test/configuration/input changed in this attempt.

The earlier a3 run was externally interrupted and remains **incomplete**, never
PASS. Its terminal, full historical process cleanup and freeze evidence could
not be recovered after runner migration. The reported runner journal and
absence of its known PIDs do not establish those missing observations.

Fresh complete numeric process-table preflight at 05:35:26.823190Z measured
1,101,660,160 B across PID-deduplicated physical-runner descendants, root 27403,
with no heavy job. The exact committed T-1427 R1002 guard (4,842 B, SHA-256
`2485ada3ab865a9f6803cf28e75bb925b8b1cfe1b90ed6ecc906fd07fad80ded`)
rechecked at 05:35:36.104479Z: 1,183,563,776 B and no heavy job. Initial shell
heredoc setup was sandbox-blocked; the same setup and required process reads
succeeded with escalation. No environment or configuration change followed.

The command was unfiltered `bash scripts/check.sh`. **Ruff and all 5,275 tests
passed, exit 0**, including all six audit tests through their public API/CLI
entry points. Pytest took 610.62 s with one existing Starlette TestClient
deprecation warning. Guard wall time was 623.996692 s, from
05:35:36.104925Z to 05:46:00.102892Z. Guard PID was 54584; check PGID 54590;
uv 54599 and pytest 54600. Neither the 7e9 B job nor 8e9 B union guard fired.
Sampled peaks were 4,674,666,496 B job and 5,962,858,496 B runner union.

Polling was configured at 0.5 s, with 1,135 snapshots. Actual gaps in seconds:
min 0.537623, median 0.547927, p95 0.551070, p99 0.568086, max **3.302965**.
Exactly one gap exceeded 1 s, elapsed 540.530300 to 543.833266 s. This sampling
deviation is disclosed; sampled peaks do not prove continuous memory bounds.
No automatic rerun followed.

All 1,636 tracked file hashes and HEAD were equal before/after. Independently
reading the complete numeric host process table at 05:46:19.059431Z (762 rows)
found all 196 observed job PIDs, their surviving descendants, job PGID 54590,
and guard PID/PGID 54584 absent. This cleanup is separate from the guard's own
cleanup result. The source/test pins below match the pre-run handoff:

| File | SHA-256 |
| --- | --- |
| `src/search/compare_reports.py` | `3aa701110bf293837a6a973dbb20ba6f16f3fca3e8fd504d11728119def09947` |
| `src/search/metrics.py` | `ab6b0ff3a6dd7df1f8c1084e3beb87137a4ca6c07db598ae1e5dec6d5eb63fcb` |
| `tests/test_independent_comparison_determinism.py` | `3b33cd67a8a0379b864ed6b10404332b8af0b1ffe3696ece8197df6640b960a7` |

Ignored evidence is retained under
`data/comparison-determinism-check/canonical-a7/`:

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| `check.log` | 16879 | `3dc39406c70c7a3fb59cfe0c8c1cf6bb328a2b5b3e6d088d04c147ef2e0791d4` |
| `memory.jsonl` | 321128 | `d086b414190cfbc94a201484aa327b8d7500484fd55556ac1567a60f79940ea3` |
| `result.json` | 29657 | `c11d25dfef0b88a386c99fc0b382cd103c62239f04ff9fe0853599b8fce1a6c0` |
| `preflight.json` | 2918 | `da271fb8ec8f099e82db619a39d5a1f88f20d39734cb21cd5d134b68def15e54` |
| `frozen-before.json` / `frozen-after.json` | 204745 each | `59d090e19d31a5a56f6ba7cc26fbefaa60f52ce1d68020b5fc8f210372ea7c1d` |
| `cleanup.json` | 2270 | `ae3ae6234568f280bb362c622334968d84fc662d83ad8f1ac11e25bd1068c06e` |
| `cleanup-final.json` | 2339 | `4289a0567b8342a425265bba5d7c5a09d66dc0e4357eef51c1d8ab6833881d94` |

This final update is documentation only. Publication remains blocked pending
the required actual-Claude T-1429/account review, runtime-verified other-vendor
task review and new native placement. No submission, push or main check was
triggered. No new retrieval-quality or financial claim follows from this audit.
