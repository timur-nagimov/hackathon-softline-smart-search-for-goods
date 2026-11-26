# Dataset-scoped analytics failure identity (T-1368)

The report now identifies a failure by the original `(dataset, split, query_id,
query)` tuple. A local query ID in another dataset or split cannot suppress an
independently measured failure. Identity uses the source strings before HTML
escaping, without entity decoding or Unicode normalization. Repeated copies of
the same case in its original scope still produce one failure article.

The evaluator continues to require unique query IDs within each evaluated row
set. The renderer does not reinterpret the evaluator's per-query records or
change metric denominators, observation eligibility, intent evidence, ordering,
representative selection or the 20-article display limit. No shared interfaces
or wiring changed. Existing metrics remain readable; regenerated HTML can show
previously suppressed failures.

## Reproduction and validation

All new examples are synthetic and do not represent customer demand or measured
production search quality. Tests call the real `search.metrics.evaluate`, then
`search.analytics.render_report`; the CLI test runs `python -m search.analytics`
with temporary JSON inputs and an HTML output, without starting a server.

On base `b90c404`, the first new regression evaluated two observed ranking misses
with local ID `reused-local-id`, in datasets named `<b>Я & "X"</b>` and
`&lt;b&gt;Я & "X"&lt;/b&gt;`, both in `test`. Each had Hit@1 = 0, but the report
contained one failure article rather than two. The committed regression was
observed failing before changing application code.

The focused checks on actual runner `nagimov-timur-x` (R1001) were:

```sh
.venv/bin/python -m pytest -q tests/test_analytics_dataset_failure_identity.py -k original_dataset --maxfail=1
# Before fix: 1 failed (one article instead of two).
.venv/bin/python -m pytest -q tests/test_analytics_dataset_failure_identity.py tests/test_analytics.py tests/test_analytics_intent_failures.py
# After fix: 61 passed in 1.13s.
.venv/bin/ruff check src/search/analytics.py tests/test_analytics_dataset_failure_identity.py
# All checks passed.
git diff --check
# Passed.
```

- A1: Both evaluated misses remain individually attributable by their original
  dataset/split/ID and query. The matrix covers original escaped/entity labels,
  NFC/NFD labels, RTL labels, reversed dataset order, equal/different query text
  and equal/different splits. HTML contains escaped labels and no injected tags.
- A2: Repeated cases do not inflate the count; separate splits, IDs and queries
  remain visible. Observed ranking misses and intent-only errors remain eligible.
  Missing observations, null observations, correct rankings without an intent
  prediction and no-answer rows without intent errors do not create failures.
  A ranking miss without an intent prediction remains a relevance failure only.
  The 20-case limit still reserves a representative intent failure in another
  dataset even when its local ID collides with a ranking miss.
- A1/A2 CLI: Temporary metrics/index inputs, frozen evaluation files and published
  reports retain their SHA-256 bytes. The generated report preserves the quality,
  metrics-file and catalogue hashes; an unrelated index is rejected before output.

## Remaining integration verification

The independent T-1365 oracle/report belongs to its assigned owner and was not
edited. Canonical `bash scripts/check.sh`, installation and publication require
separate runner admission under standing rule 3731. At this bounded checkpoint,
canonical verification is pending admission and current-main T-1355 recovery;
the focused pass does not establish a full-suite pass. `origin/main` at the
checkpoint is `b90c404`, the branch's existing base. T-1156 owns regeneration of
the final published analytics report after integration.
