# Publication retry after S-1209 timeout

The runner reported in system2308 that S-1209 remained pending for15minutes
and therefore failed publication. Work is safe in
`refs/agflow/T-1193/e2-a1`;resubmission is explicitly allowed. No acceptance
criterion or test failure was reported. The tracked tree was kept fixed while
publication was pending,with no duplicate submission.
Runner detail2316 identifies the actual transport failure:the remote push
timed out after120000ms. Lead2318 authorizes one retry after the required check;
if it repeats,the lead will inspect transport. The source screenshots/history
remain intact rather than weakening the evidence to hide a publication failure.

The runner itself merged main848ec3d as d139c7f at17:06:43UTC. Its only incoming
changes are `docs/audits/cache-audit-oracle.md` and
`tests/test_baseline_cache_integrity.py`. Application,frontend,SPEC,knowledge,
catalogue and evaluation inputs are unchanged from the recorded integration.
The added cache-integrity module was independently checked read-only:
`uv run --offline --no-sync pytest -q tests/test_baseline_cache_integrity.py`
passed23tests/0.98s. The [complete retry check](check-retry.log) records current
integrated validation;the original passing2944-test check remains preserved.
The retry passes Ruff and2951tests/316.27s,with one existing upstream warning.
[Retry validation](retry-validation.json) verifies all86requirement rows,
all220original screenshot hashes,unchanged frozen runtime inputs,resolving
audit links and the owned-path delta against exact runner-main base848ec3d.

Lead2263 assigned all three historical findings after the first submission
request:

| Finding | Assigned fix task | Original reproduction |
| --- | --- | --- |
| Qualified brand typo falsely declared absent | T-1235 | [identity-finding.md](identity-finding.md) |
| Router expansion modules treated as complete equipment | T-1236 | [router-finding.md](router-finding.md) |
| Unavailable Office year loses family alternatives | T-1237 | [alternative-finding.md](alternative-finding.md) |

The current task contracts were read and match these scopes. Assignment is not
a claim that the behavior is fixed. The retry summary uses `DEFECTS: none` to
avoid duplicating already owned defects;the original dated witnesses and metric
regression remain unchanged. Current open-task evidence is in
[the retry board](task-board-retry.txt).

No new capture,metric run or application/test fix is needed for this publication
retry. The220screens,86requirement rows and frozen source/measurement artifacts
retain their original dates and scope. The retry changes only owned audit docs.
