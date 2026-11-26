# T-1388 comparison cohort boundary audit

Interface: `tests/test_comparison_cohort_boundaries.py` calls
`python -m search.compare_reports BEFORE AFTER --output OUTPUT` in short-lived subprocesses.
Only this new test and this evidence directory are owned. No production, shared or frozen
evaluation files changed. All reports, products, source snapshots, query strings, labels and
rankings in this directory are **SYNTHETIC** controls. These are measurements of invented
observations by `search.metrics.evaluate`, never full-feed or website quality evidence.

Result: the bounded audit found no new defect. The focused test command passed **10 tests in
0.69 seconds**. Ruff passed for both new Python files. Ten separately archived CLI runs matched
their expected outcomes and retained input bytes. The required canonical check and submission
remain pending explicit actual-runner admission; this result is not a current-main certificate.

## What was checked

Existing `tests/test_compare_reports.py` and `tests/test_audit_report_oracle.py` were read first.
They cover direct dictionary mutations, genuine-report self-comparison, missing values,
observation subsets, false denominators and other integrity failures. This audit adds two-row
measured controls, individually valid replacement cohorts, and these actual CLI observations:

| Case | Independent expectation | Actual |
| --- | --- | --- |
| Comparable, reversed JSON object keys and case order | Same cohort, correct signed deltas, source attribution | exit 0, comparable |
| Coherent test-to-dev move, including split counts | Individually valid split, incomparable to original test | exit 1, incomparable |
| Complete corpus substitution with unchanged cardinality | Different dataset identity suppresses improvements | exit 1, incomparable |
| Different catalogue artifact with the same population | Equal counts cannot prove same catalogue | exit 1, incomparable |
| Source snapshot digest alone differs | Same scores/catalogue counts cannot override source mismatch | exit 1, incomparable |
| Delimiter moves between family/rationale fields | `alpha\|beta` + `gamma` differs from `alpha` + `beta\|gamma` | exit 1, incomparable |
| Missing per-query, aggregate, denominator or coverage metric key | Explicit invalid-report failure; never implicit zero | four exit 1, incomparable |

For all five identity cases, the test first compares the changed report with itself and requires
exit 0. Thus the subsequent rejection demonstrates a cross-report boundary, rather than an
accidentally malformed cohort. All rejected reports omit metric tables entirely. All comparisons
check the exact input-file bytes after CLI execution and the file SHA-256 attribution in output.

The labels also contain quotes, Cyrillic characters, embedded newlines, backticks, repeated
acceptable product keys, and exact category identifiers containing pipes. Ranked-result lists
retain their order while object keys and the case-list order are reversed independently.

## Independent metric oracle

Two answerable rows each have one relevant product. Before: first relevant ranks are 2 and
absent, one response is empty, one has four cards, one intent is correct. After: both ranks
are 1, both responses have four cards, both intents are correct. The rank-two DCG discount is
the tabulated `0.6309297535714575`; the mean before is half of that.

| Engine metric | Before | After | After minus before |
| --- | ---: | ---: | ---: |
| Hit@1 | 0 | 1 | 1 |
| Recall@4 | 0.5 | 1 | 0.5 |
| nDCG@10 | 0.31546487678572875 | 1 | 0.6845351232142712 |
| MRR | 0.25 | 1 | 0.75 |
| Empty rate | 0.5 | 0 | -0.5 |
| Four-card rate | 0.5 | 1 | 0.5 |
| Intent accuracy | 0.5 | 1 | 0.5 |

Every engine denominator is 2. Unchanged naive observations have zero deltas. Website
observations are absent: all values/deltas are unavailable with denominators 0. This synthetic
corpus never supplies a `v1/test` headline. Source attribution checks both input file hashes,
quality hashes, dataset digest and every implementation/catalogue artifact digest and byte count.
The CLI renders six decimal places; the pytest oracle permits only the corresponding rounding.

## Evidence and reproduction

- `expected.json`: manually derived expected arithmetic, exit codes and rejection reasons.
- `actual.json`: actual exit codes, stdout/stderr, rendered table cells, source-code identities,
  environment, and SHA-256/length for every input and output. Recorded at test commit `25b5c45`.
- Each case directory: complete `SYNTHETIC before.json`, reordered `SYNTHETIC after.json`, and
  actual `comparison.md`. Input reports contain complete case observations and measured scores.
- `record.py`: regenerates only this directory's synthetic evidence, without network, feed,
  installation or a listening server. It asserts expected arithmetic and failures after recording.

From the checkout using the existing environment:

```bash
.venv/bin/python -m pytest -q tests/test_comparison_cohort_boundaries.py
.venv/bin/ruff check tests/test_comparison_cohort_boundaries.py docs/qa/comparison_cohort_boundaries/record.py
.venv/bin/python docs/qa/comparison_cohort_boundaries/record.py
```

Actual runner: `10.211.59.139-vpn.dhcp.yndx.net`; base main:
`ab5141a4559901e5c89a83eb837e9988637c30d8`. `origin/main` had that same identity at final
local integration review. No fetch/network was used. Canonical `bash scripts/check.sh` has
not been run for this task because the lead reserves this actual runner for the T-1355
merged-main check (messages #4023 and #4035).

## Scope and handoff

A1 evidence: five individually valid identity controls and four omitted-key controls refuse
comparison through the real CLI without reporting quality deltas. A2 evidence: one comparable
reordered pair has all seven independently checked deltas, correct source attribution and
unchanged input bytes. These are bounded synthetic regressions, not universal schema validation.
No required fields were invented. Unknown extra metadata, source authenticity, recomputation of
metrics from recorded cards, and correctness of the full frozen evaluation remain outside this
audit. The catalogue source digest is checked for identity by comparison; the Markdown attributes
input/quality/artifact hashes and does not print the catalogue object itself.

Next: obtain explicit actual-runner serial admission, merge the then-current `origin/main`, run
the required canonical check, review any integration changes, then submit the committed audit.
Do not repeat completed focused runs just to fill a runner slot. No separate fix task is needed
for this audit's observations.

gap: Canonical `bash scripts/check.sh` and publication require later explicit actual-runner admission.
