# Licence polarity preflight, 2026-11-27 MSK

Verdict: **changes required** for the unmerged helper at
`c8f431d526453c3b3842f2d29a6e50ba06403544`. A directly coordinated negative
list containing `any` or `the` incorrectly becomes a positive renewal requirement.
The lead confirmed the scoped defect and added formal dependency T-1375
(messages #3980/#3982). This is a dated source review, not current-main,
search API, selected-SKU, or full-catalogue certification.

The observation time was 2026-11-26 23:16 UTC (2026-11-27 MSK). Actual host:
`10.211.59.139-vpn.dhcp.yndx.net` (R1002); review base:
`b90c404f9b9f756b3f0a9c90e27d14eb5cc9887f`.

## Source receipt and replay

`reviewed_source.py.txt` contains the original, unmodified helper bytes obtained
with `git show <commit>:src/search/license_polarity.py`, not from an author's
working directory. Size: **6178 bytes**. SHA-256:
`a8e02601a06ff4d8dd0a58379557e2b4d9e4a8a9f54c94c0dddcad04740bacf9`.
Git blob: `a992bf6ce239421645b4f333256643c32d4bd282`.
`source_manifest.json` also pins the original 48-test file and author interface
documentation read before selecting cases. The archive and receipt were committed
first as `cc82bbb03ce47133b5b8331852bcccbc7fd11329`.

From a checkout with the existing dependencies:

```bash
.venv/bin/python docs/helper-preflight/license_polarity/replay.py
.venv/bin/python -m pytest tests/test_preflight_license_polarity.py -q
.venv/bin/ruff check docs/helper-preflight/license_polarity/replay.py tests/test_preflight_license_polarity.py
```

The replay verifies independently hard-coded size/SHA before compiling the
archived bytes into a fresh module and calling its public
`parse_license_polarity(text)` function. It imports no production `search` module,
uses no catalogue or network, and needs no original Git objects at replay time.
Paths resolve relative to the committed artifact. The CLI emits all records and
exits **1** because the pinned source fails two requirements. Strict pytest also
exits **1**; it has no xfail, skip, weakened assertion or replacement parser.

`cases.json` specifies twelve novel inputs, independent expected type/exclusion/
ambiguity values, expected original phrases, and a reason for each. The oracle
locates those phrases in order in the caller's text, including repeated mentions;
it never derives expectations from the helper's regexes. `results.json` records
every complete input, expected result, actual result, source pin and comparison.
Ten cases match and two fail. Its contents are themselves checked against replay.

## Confirmed defect D1: a negative coordinated list asserts positive renewal

Minimal public-helper reproduction 1:

```python
parse_license_polarity("without new licences and any renewals")
# Actual:
{"license_type": "renewal", "excluded_license_types": ["new"],
 "ambiguous": False, "spans": [[8, 20], [29, 37]]}
# Expected:
{"license_type": None, "excluded_license_types": ["new", "renewal"],
 "ambiguous": True, "spans": [[8, 20], [29, 37]]}
```

Minimal public-helper reproduction 2:

```python
parse_license_polarity("without the new licence or the renewal")
# Actual:
{"license_type": "renewal", "excluded_license_types": ["new"],
 "ambiguous": False, "spans": [[12, 23], [31, 38]]}
# Expected:
{"license_type": None, "excluded_license_types": ["new", "renewal"],
 "ambiguous": True, "spans": [[12, 23], [31, 38]]}
```

In both cases `without` governs the directly coordinated noun phrases. `any` and
`the` are determiners, not a clause boundary or a positive purchase instruction.
The author documents inheritance for direct coordinated type lists and already
recognizes both words in `_FILLER`. `_COORDINATION` accepts only optional `a`;
therefore it drops negative inheritance for these determiners. The second type
is then added to positives. Under the documented result contract, excluding
both types requires `ambiguous=True`, with no positive type. This is a local
bounded-grammar inconsistency, not a request for universal natural-language logic.

The bare control `without new licences and renewals` correctly excludes both
types. A deliberately corrupted **in-memory copy** of the exact helper disables
the inherited-coordination expression. The same strict oracle then rejects the
bare control, proving it detects the polarity loss. The corrupt copy is never
written over the archive. Independent one-byte and truncation controls reject
bad SHA and size before execution. Every strict case checks unchanged input
bytes, and an assertion in `finally` checks unchanged archived bytes even when
the semantic requirement fails.

D1 was reported immediately to lead and T-1375 in #3967/#3968, with exact source
SHA, size, inputs and actual/expected outputs. T-1375 owns repair; this review
changes no production source or author test. Strict defect cases remain failing
pending the repair dependency.

## Other boundaries and limits

The ten matching cases independently cover two opaque quoted identities in one
query, one nested opaque identity, repeated positive and negative mentions,
distant support negation separated by punctuation, a coordinated negative list
followed by a repeated contradictory positive, OR plus an explicit conflict,
negative-only unknown entitlement context, reordered Unicode clauses, and the
bare coordinated-negative control. These are additional cases, not copies of
the author's 48 examples.

Nested quotation is explicitly outside the author's guaranteed grammar. The
single successful mixed-quote nesting does not establish general nesting
support: `_QUOTES` uses flat regex matches and cannot balance arbitrary nested
delimiters. Unquoted ambiguous identities, arbitrary intervening prose,
hypotheticals and double-negation logic likewise require caller context. This
review makes no defect claim for those documented limits and adds no broader
grammar requirement.

The mapping deliberately conflates an allowed either/or and an impossible
conjunction as `ambiguous=True`. It supplies mention-only spans, without
per-span polarity or a distinct alternatives representation. Callers must not
interpret those spans as complete clauses to delete or claim a positive
requirement fulfilled from ambiguity. A negative-only query does not establish
the opposite positive licence type. The unknown-entitlement case verifies that
parser property only: this helper accepts text, not SKU metadata, so these tests
cannot prove unknown/conflicting source entitlement enforcement. T-1357 retains
actual selected-SKU memory/FTS/API/466DEV verification and integration ownership.

## Verification and continuation

Executed on the actual host through the archived public helper:

- Replay CLI: 12 complete records, 10 matching, 2 D1 mismatches, exit 1.
- Focused pytest: **14 passed, 2 failed in 0.05s**, exit 1. Both failures are the
  strict D1 reproductions; integrity, record replay and mutation controls pass.
- Owned-path Ruff: all checks passed. `git diff --check`: passed.

No install, full suite, benchmark, feed acquisition or publication was run.
Lead #3960/#3982 reserves R1002 canonical capacity for recovery and explicitly
withholds preflight admission. `bash scripts/check.sh` is **not verified**;
there is no project-wide success claim. The origin/main merge and canonical
check remain required before eventual submission, after explicit admission.

Next: retain this bad snapshot, source manifest, case inputs/oracles and recorded
history unchanged. After formal T-1375 repair, obtain the new committed helper
through Git, archive it separately with independently pinned size/SHA, and replay
the **same** strict cases against that separate snapshot. Preserve this original
replay as a dated failure reproduction. Do not substitute observed bad outputs,
skip tests or overwrite historical bytes to obtain a green result. Then request
actual-runner admission, merge origin/main, review the whole diff, run required
`bash scripts/check.sh`, and submit only after all required checks succeed.

## Repair continuation, 2026-11-27 MSK

The separately pinned repair and unchanged-case re-review are recorded in
[repaired/README.md](repaired/README.md). The historical source, case oracles,
recorded outputs and CLI above remain intact. The current focused pytest suite
checks the repaired helper strictly and separately reproduces both old failures.
