# Final agent versus rules evaluation

Keep the main page on rules: agent main-test Hit@1 0.652695, rules 0.976048; agent is worse than rules and agent is below the 0.95 target.

Frozen product: `72b7405f7eff5951898af90056fa97d8db57a5cf`. Measured 2026-11-28T05:13:06.890021+00:00 on R-1001.
Qwen3.6 35B in Yandex AI Studio, reasoning=none; provider mode openai_record. Router T-1696 is **not included** (share 0); T-1749 measures it separately. Existing rules fast-path shares are below.

Successful-response usage spend: **40.475100 RUB**, cap 115 RUB, stop-new-call guard 114 RUB. Timed-out/error billing is unknown. Known project successful spend: 62.607100 RUB; older billing is unknown.

| Test set | System | Coverage | Hit@1 | Recall@4 | Intent | Unsuitable top4 | p50 / p95 ms | RUB/query | Rules fast path |
|---|---|---|---:|---:|---:|---:|---|---:|---:|
| b2b | agent | 35/35 | 0.172414 | 0.241379 | 0.771429 | 55 | 3894.60 / 7234.50 | 0.315089 | 2.86% |
| b2b | rules | 35/35 | 0.275862 | 0.310345 | 0.228571 | 106 | 590.98 / 3523.17 | 0.000000 | 100.00% |
| main | agent | 169/169 | 0.652695 | 0.652695 | 0.798817 | not scored | 835.48 / 4097.52 | 0.088741 | 60.36% |
| main | rules | 169/169 | 0.976048 | 0.976048 | 0.970414 | not scored | 291.91 / 1517.35 | 0.000000 | 100.00% |
| challenge | agent | 70/70 | 0.435484 | 0.451613 | 0.785714 | not scored | 3644.19 / 9486.47 | 0.206426 | 5.71% |
| challenge | rules | 70/70 | 0.919355 | 0.919355 | 0.900000 | not scored | 381.85 / 4704.87 | 0.000000 | 100.00% |

Hit/Recall denominators exclude unanswerable rows; full counts and per-query scores are in JSON. B2B labels are partial; unknown relevance receives no credit. Unsuitable includes conflicting and unverifiable required SKU attributes.

| Test set | Attempts | Successes | Errors | Success rate | Parser rules fallback rows | Successful-call p50 / p95 ms |
|---|---:|---:|---:|---:|---:|---|
| b2b | 36 | 26 | 10 | 72.22% | 10 | 1335.728249992826 / 1641.46383300249 |
| main | 80 | 73 | 7 | 91.25% | 0 | 1328.1842919968767 / 1624.8870840063319 |
| challenge | 83 | 77 | 6 | 92.77% | 5 | 1330.0357919943053 / 1606.1081659863703 |

The frozen parser and judge request 3 seconds; the entire request has a 4-second wall budget. Timeouts/fallbacks and skipped judge calls are measured behavior. Successful responses are retained; timed-out attempts have no response recording and their billing is unknown.

The original 57-row sample started before owner #8182 raised the cap. The full extension retained completed rows, then measured only missing rows. Each row runs agent then rules; shared caches can benefit the rules. A lead-requested low-success checkpoint paused the process once.

| Target | Status | Measured |
|---|---|---|
| main_test_agent_hit_at_1 | fail | 0.6526946107784432 |
| main_test_agent_recall_at_4 | fail | 0.6526946107784432 |
| challenge_agent_intent_accuracy | fail | 0.7857142857142857 |
| main_test_rules_hit_at_1 | pass | 0.9760479041916168 |
| main_test_rules_recall_at_4 | pass | 0.9760479041916168 |
| challenge_rules_intent_accuracy | pass | 0.9 |
| b2b_dev_agent_better_than_rules | unavailable | not measured |
| b2b_dev_agent_unsuitable_zero | unavailable | None |
| b2b_dev_rules_unsuitable_zero | unavailable | None |
| b2b_test_agent_better_than_rules | indeterminate | suitable exact-or-analog success@4 on displayed cards |
| b2b_test_agent_unsuitable_zero | fail | 55 |
| b2b_test_rules_unsuitable_zero | fail | 106 |
| agent_fast_path_max_ms | fail | 3341.254624989233 |
| agent_agent_path_p95_ms | fail | 7203.469040992786 |
| rules_fast_path_max_ms | fail | 7178.851709002629 |
| rules_agent_path_p95_ms | unavailable | None |

All not-measured query IDs and reasons are listed in JSON; unmeasured targets are unavailable, never failures or passes.

Full feed SHA-256 `27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148` was independently verified before building and measuring. Both systems used the same durable local index (12,538 products; 136,040 SKUs). Derived index hashes differ from the older supplied manifest; lead #8181 authorized this consumer local build from the frozen builder. All expected/observed hashes are in JSON.

Replay: `knowledge/agent_replay/final_eval/`. The manifest records every successful parse/judge response hash, the harness, per-call usage ledger, plans and input manifests. No product code or frozen evaluation files changed.

Unfinished: T-1658, T-1676, T-1682, T-1685, T-1688, T-1699, T-1710. Router T-1696 was absent from this measurement and is handled separately by T-1748/T-1749.

Harness command and SHA-256 are in JSON. Use replay for reproduction; never repeat this live run.

Latency was measured on shared R-1001 alongside other admitted project checks.

Validation: `bash scripts/check.sh` exited 0; ================ 10358 passed, 3 warnings in 483.06s (0:08:03) =================. Focused report/guard tests passed; replay and credential validation passed. Terminal logs are retained in the replay evidence directory.

Post-check origin/main merge: `0ee7e6dda6d35a696a2dcf245d807dca36f71704` (T-1647 pitch evidence and vocabulary source-hash metadata). Post-merge focused result: 14 passed in 1.85s. The full check was run once on the frozen product; live evidence retains the original frozen knowledge and requests.
