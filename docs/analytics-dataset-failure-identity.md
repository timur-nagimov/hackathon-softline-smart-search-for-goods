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

At the end of that attempt, ignored evidence was under `data/analytics-identity-check/`: `start.json`,
`check.log`, `memory.jsonl`, `decimal-memory.jsonl`, `result.json`,
`decimal-result.json` and `inputs-before.json`/`inputs-after.json`.
Those raw files were absent when attempt e2-a2 resumed; the committed historical
record above remains available, but the old raw logs cannot be re-inspected here.

## Explicitly admitted retry: canonical pass

The amended contract and lead messages 3904/3910 admitted exactly one justified
retry on the same runtime/tests, frozen at report-only commit
`c78a634636f904aba873d0a2c9be53d68bcbd4fa`. `git merge origin/main` again reported
already up to date with local reviewed main `b90c404`. No installation, network,
configuration change, test modification or additional retry occurred.

Actual runner: `nagimov-timur-x` (R1001), cwd
`/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1368-e2-a2`.
The fresh start preflight measured idle runner RSS 1,116,520,448 bytes (below the
3 GB admission ceiling), and `vm_stat` measured 784,641 free 16,384-byte pages,
12,855,558,144 free bytes (above the 10 GB admission floor). The external guard
used exact decimal limits of 7,000,000,000 check-tree bytes and 10,000,000,000
total-runner bytes; the lead raised only the R1001 runner limit after reviewing
physical capacity. RSS summation retains the conservative shared-mapping caveat.

The unfiltered `bash scripts/check.sh` started at
2026-11-26 23:09:15.323251 UTC, check PID/process group 5731, external guard PID
5725, runner ancestor PID 28926, tool session 74500. **It exited 0: Ruff passed;
pytest reported 5,050 passed, one dependency deprecation warning, in 554.55s.**
The external run ended at 23:18:43.345569 UTC, elapsed 568.027972s including
monitoring and final manifest checks. Its 1,058 samples peaked at 6,554,091,520
check-tree bytes and 8,479,211,520 runner bytes, both below the admitted limits.
There was no threshold stop. The monitor found no remaining check-group PIDs;
a separate post-completion PID/PGID probe found no check or guard processes.
Post-check runner RSS was 1,953,251,328 bytes. Session 74500 completed.

All 1,586 tracked-file SHA-256 entries matched before and after the run, including
frozen evaluation files and published reports. A1/A2 and the actual CLI regression
passed within this canonical run as well as the earlier focused 61-test run.
No input or source was written during the check. The terminal commit changes
only this verification document; it does not change the tested runtime or tests.

At the end of attempt e2-a2, new ignored evidence was under
`data/analytics-identity-check/`. The compact
manifest below preserves exact sizes and hashes without committing raw logs.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| `retry-check.log` | 16163 | `5afac39375fd13dc6420d592bcf89ff37081b09b31ff24ed8ebba6ca53d2f4d2` |
| `retry-inputs-before.json` | 195228 | `b0d82f54273fccb8ff0690176feadda18f1e6d1e06ebf8fc5f8013f142385798` |
| `retry-inputs-after.json` | 195228 | `b0d82f54273fccb8ff0690176feadda18f1e6d1e06ebf8fc5f8013f142385798` |
| `retry-memory.jsonl` | 133572 | `e06fa03e20b4af0fe358a04c04a40921229c79a4de8c225e611039cf5f9f12c3` |
| `retry-preflight.json` | 1681 | `54d0728874e1ca6812189ab8925f6fd65aee179a1725bba86363f07cdca0ab8e` |
| `retry-result.json` | 383 | `a9d1ba8378e8247350abfa0eb91ed5916d56401e61ec68e0d5bfaf67f2548f5a` |
| `retry-start.json` | 1754 | `c28c176a3f4ec2a9badd66221121cd82795180c16c1888938c49378ad540b162` |
| `retry_guard.py` | 5391 | `360ebe4dd77938113a8b23fc45559888c96d0220dcb1a7a0322aaa9fbe303fc4` |

Tested source SHA-256 values:

| File | SHA-256 |
| --- | --- |
| `src/search/analytics.py` | `a333a5180d406d7ee68b684f8db7de18feadf2e4230cb7b55f829c5203b0d11a` |
| `tests/test_analytics_dataset_failure_identity.py` | `d8965dc20b781d4103b2fc09871472d1d47c85bba3974f61533f7372ba534792` |
| `scripts/check.sh` | `be3d1ba0ceb24880e5ac4edcb69d23d1f4e6707df0a03e1747dc08d46577091d` |
| `pyproject.toml` | `fcbcbe040a5597e9e1fc2699453f9a587463ac8b1ba7ef98da77d26fcac148aa` |
| `uv.lock` | `586800279ba9475ea1276fdac4a231f1fcac5dffeb5718dc7ec0886235257ead` |

## Remaining integration verification

The independent T-1365 oracle/report belongs to its assigned owner and was not
edited. Its commit `9bdbed1` is unavailable in this runner's local object store;
the unchanged oracle remains for its owner to verify after integration.
Author unfiltered canonical success is verified above. At the end of attempt
e2-a2, publication awaited authoritative current-main hub recovery after T-1355;
its author's successful check alone did not establish that gate.
T-1156 owns regeneration of the final
published analytics report after integration. This author run does not establish
the independent oracle or the later integration/hub result.

## Resumption and publication release

Attempt e2-a3 resumed on actual `nagimov-timur-x` (R1001), cwd
`/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1368-e2-a3`,
with clean HEAD `f0098603ec87b63c47753924d37d9045fa5b8fa9`.
The ignored retry logs were not carried into this attempt; the compact manifest
and terminal record above remain committed, but the raw retry logs cannot be
re-inspected here. No check was rerun or evidence recaptured.

Lead release 4109 and the amended contract report authoritative system 4104's
successful current-main recovery at `ab5141a` and admit this existing successful
submission path on actual R1001. A normal `git merge --no-edit origin/main`
created `e56cace8d93e5ebf9b95cdca54e0b1d342927534`; main added only
`docs/runner-main-check-20261126-743d1c8.md`.

`git diff --name-status c78a634..HEAD` after the merge listed only that recovery
document and this verification document. Thus every tested runtime, test,
configuration, frozen evaluation and published report byte remains identical to
the successful canonical commit. The five tested SHA-256 values above also
matched the resumed files. The complete task diff against `origin/main` was
reviewed again and `git diff --check` passed. This final amendment changes only
the owned verification document. Normal submission validation/review remains
separate from the retained author check; T-1365 and T-1156 retain their owner work.
