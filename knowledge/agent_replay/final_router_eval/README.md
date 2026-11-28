# Router evaluation recordings

This is measurement evidence for T-1749, not product configuration. The measured search
revision is post-router main `3028cdea082af4238876e9eecf413d8b0554c578`. Default budgets
were used; the Qwen-sized-budget variant was cancelled with T-1751. The main page stays
on rules. See `reports/agent_router_metrics.json` and its generated Markdown for results,
coverage, exact replay/live counts, usage spend and target status.

The 64-character request-hash JSON files in this directory are new successful responses
from Qwen3.6 35B in Yandex AI Studio, reasoning off. They contain authored frozen
evaluation requests and public catalogue candidates. Requests and responses were reviewed
for credentials, authorization headers and non-evaluation inputs before committing.
Provider errors have no response file and unknown billing. No invented response fills a miss.

Replay first used `knowledge/agent_replay/final_eval/` with exact canonical request hashes.
Only absent requests from complex routes could make a live call. New responses use the
standard `search.agent.llm.ReplayProvider` format. Replays cost no new provider money;
modeled repeat-call costs and original provider timing metadata are labeled separately.

`evidence/` retains the measurement harness and report generator as text, acceptance-test
text, per-row results, request/usage ledger, independently supplied and observed catalogue
hashes, admission/merge/check logs, and deterministic routing counts. The earlier contended
preflight was stopped before live calls and is retained separately, excluded from final
quality results. Final quality was measured on the exact 35 B2B, 169 main and 70 challenge
test rows used by T-1711, with one consumer-owned SHA-verified full catalogue for both systems.

To repeat the acceptance checks in this checkout, restore `evidence/test-harness.txt` as
`data/t1749/test_harness.py`, `evidence/test-report.txt` as `data/t1749/test_report.py`,
`evidence/harness.txt` as `data/t1749/run.py`, and `evidence/publish.txt` as
`data/t1749/publish.py`, then run:

```
uv run --offline --no-sync pytest -q data/t1749/test_harness.py data/t1749/test_report.py
```

Do not repeat the live harness. For a fresh offline product evaluation, combine only the
request-hash response files from `final_eval/` and this directory into a new ignored replay
directory and use `SEARCH_LLM_PROVIDER=replay`, `SEARCH_LLM_REPLAY_DIR=<new directory>`
with `python -m search.agent.evaluate --index <verified-index> --feed <verified-feed>
--split test --final --out <new ignored output>`. Default wall-budget behavior depends on
host load; replay returns immediately, so offline wall timings do not establish network
latency and a repeat can reach calls that the original run skipped. Never overwrite retained
measurement evidence to reproduce a run.
