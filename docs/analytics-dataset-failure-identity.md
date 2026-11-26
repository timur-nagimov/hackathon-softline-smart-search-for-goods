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

## Admitted canonical attempt: incomplete

Lead messages 3836/3837 and the amended task admitted one unfiltered
`bash scripts/check.sh` on actual R1001. The checkout was clean and frozen at
`47417a48c47a02e8eb82ccf47b93f338c9cc7fe0`; `git merge origin/main` had reported
already up to date with reviewed main `b90c404`. No network or installation ran.

The check started at 2026-11-26 23:00:07.637500 UTC, PID/process group 1811,
tool session 98267, cwd `/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1368-e2-a1`.
External monitors sampled `/bin/ps` PID/parent/RSS data every 0.5 seconds, summing
each descendant PID once. The runner ancestor was PID 28926. Summed RSS is
conservative: shared mappings can appear in more than one process's RSS.

The initial monitor used binary 7/8 GiB bounds. Lead correction 3851/3853 required
decimal 7,000,000,000/8,000,000,000 bytes. A supplemental monitor enforced these
stricter bounds on the same check from 23:01:05.964215 UTC (58.33 seconds after
start); no check restart or application/input change occurred. Its 393 samples
peaked at 6,028,312,576 check-tree bytes and 8,018,395,136 runner bytes. At
23:04:31.397645 UTC it stopped the check because the runner exceeded 8 GB.
The original monitor separately observed peaks of 6,020,218,880 and 8,008,826,880
bytes; the readings differ because the monitors sampled at different instants.

The check ended by SIGTERM (`-15`) after 264.0975 seconds. Ruff passed and pytest
had reached 33%, `tests/test_evidence_gzip_portability.py`, without a reported
test failure. **This interrupted run is not a canonical pass.** The original
monitor's `stop_reason: null` reflects termination by the supplemental monitor;
`decimal-result.json` records the actual memory-limit stop. Full before/after
tracked-file SHA-256 manifests matched with zero changed files during the run.
Both monitor sessions completed; a subsequent process-group probe found no
remaining check or primary guard processes. No automatic retry was attempted.

Ignored evidence is under `data/analytics-identity-check/`: `start.json`,
`check.log`, `memory.jsonl`, `decimal-memory.jsonl`, `result.json`,
`decimal-result.json` and `inputs-before.json`/`inputs-after.json`.

## Remaining integration verification

The independent T-1365 oracle/report belongs to its assigned owner and was not
edited. Its commit `9bdbed1` is unavailable in this runner's local object store;
the unchanged oracle remains for its owner to verify after integration.
Required unfiltered canonical success remains unverified pending a new explicit
actual-runner admission. Publication also awaits authoritative T-1355/current-main
recovery. T-1156 owns regeneration of the final published analytics report after
integration. The focused pass does not establish a full-suite pass.
