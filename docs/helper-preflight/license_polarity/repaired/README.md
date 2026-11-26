# Repaired snapshot re-review, 2026-11-27 MSK

Verdict for the bounded public-helper review: **D1 corrected** at immutable commit
`bf3ad7158d4673e44efe7824f2f9e4f6e79f1933`. All twelve unchanged independent
preflight cases now match their original strict expected outputs. Both formerly
failing negative lists exclude `new` and `renewal`, return no positive type, and
retain `ambiguous=True` and the original character spans.

This is a dated pre-merge source review. It does not certify current main,
understanding/ranking integration, selected-SKU entitlement, memory/FTS/HTTP,
466-query development quality, or full-catalogue behavior. T-1375 retains its
canonical review and T-1357 retains integration verification.

## Exact receipt

`reviewed_source.py.txt` was obtained from the local immutable Git object using
`git show bf3ad7158d4673e44efe7824f2f9e4f6e79f1933:src/search/license_polarity.py`.
It is **6357 bytes**, SHA-256
`e75935b20094ea50c88d99e6965c2d3bdfa1978ddd7ae4902055aaf4ab4119d8`.
These independently supplied operator #4041 / task-contract pins were checked
before archiving. `source_manifest.json` also records the exact source Git blob
and independently verified author-test and interface-document pins. Receipt
commit: `b9dd5df`. No author workspace, network acquisition, source reconstruction,
production edit, or shared wiring was used.

The original sibling `reviewed_source.py.txt`, `source_manifest.json`, `cases.json`,
`results.json`, and `replay.py` remain byte-for-byte unchanged. The original dated
[report](../README.md) and ten matching/two failing records remain historical
evidence. The original CLI still exits 1; the repaired CLI exits 0.

## Reproducible evidence

From a checkout with the existing dependencies:

```bash
.venv/bin/python docs/helper-preflight/license_polarity/repaired/replay.py
.venv/bin/python -m pytest tests/test_preflight_license_polarity.py -q
.venv/bin/ruff check docs/helper-preflight/license_polarity/replay.py docs/helper-preflight/license_polarity/repaired/replay.py tests/test_preflight_license_polarity.py
```

The repaired replay imports the original declarative oracle and case loader,
verifies its own independent source size/SHA, and executes the archived public
helper in a fresh isolated module. It reads the exact same twelve cases from the
original file. `additional_cases.json` adds six independently motivated inputs
beyond the repaired author's tests. `results.json` includes all eighteen complete
inputs, reasons, expected/actual mappings, comparisons and repaired source pins.

The additional cases cover reversed type order with three fillers, exactly four
fillers, five fillers beyond the documented bound, a repeated positive after a
negative list, an opaque identity after a filler, and a positive disjunction with
a later explicit exclusion. Eighteen of eighteen match. No new in-scope defect
was found. The five-filler result documents the explicit interface limit; it is
not a claim that the helper universally understands natural-language scope.
Nested quotation, arbitrary prose and source-entitlement limits from the original
report continue to apply.

The strict pytest case assertions now execute against the repaired snapshot with
unchanged expected semantics. Historical tests additionally require that the old
snapshot still has exactly the same two mismatches and that the same strict
oracle raises on those old defect cases. They verify both original and repaired
committed records exactly. No assertion was weakened, skipped or marked xfail.

Corrupted-size and same-size corrupted-SHA controls reject both snapshots before
normal execution. One in-memory mutation disables coordination; another restores
the original coordination grammar in the repaired source. The strict oracle
rejects both mutations. Archived source bytes and caller inputs remain intact.
A detached-directory CLI test copies only the review artifact, runs both CLIs
with Python isolated mode outside the repository, and compares the full recorded
outputs and exit codes. Replay therefore needs neither Git objects nor production
modules, even though acquisition used the exact Git source.

Executed results: repaired CLI **18 matches / 18 records**, exit 0; focused pytest
**28 passed in 0.12s**; owned-path Ruff and `git diff --check` passed. The focused
suite includes the detached original CLI exit 1 and repaired CLI exit 0 checks.

## Admission and remaining work

Actual host: `10.211.59.139-vpn.dhcp.yndx.net` (R1002). Bounded replay was explicitly
admitted by lead #4047 and the amended contract. Required `bash scripts/check.sh`
and the origin/main merge remain **not verified**: full canonical checks,
installation and publication remain unadmitted pending the lead's actual-runner
slot/current-main gate. Admission was requested in #4105. No full-suite success
or current-main claim follows from the focused results.

Next: obtain explicit actual-runner admission, merge origin/main, review the whole
diff, and run the required canonical check. Submit only once the required check
is green. Keep both source archives and all historical records intact.
