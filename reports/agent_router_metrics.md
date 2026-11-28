# Router + agent versus rules, default budgets

Keep the main page on rules. Router+agent main-test Hit@1 0.976048, rules 0.976048; router+agent is at least as good as rules in Hit@1, Recall@4 and intent on these identical rows; >=0.95 Hit@1 target passes.

Challenge remains worse: router+agent Hit@1 0.451613 versus rules 0.919355; intent 0.785714 versus 0.900000. B2B has 50 unsuitable/unverifiable cards against a zero target. The successful main-test comparison does not establish an overall rollout pass.

Measured main `3028cdea082af4238876e9eecf413d8b0554c578` on 2026-11-28T06:20:24.687170+00:00; configured model Qwen3.6 35B, Yandex AI Studio, reasoning off.
Provider evidence: 44 live attempts, 22 successful new live responses, 109 T-1711 replay calls.
Quality run admitted at 06:02 UTC after full-check count dropped to one (T-1157). Our deterministic route-count command was also active. The host was contended; wall timings and default-budget skips reflect this load. Earlier contended preflight/setup was stopped before any live call and excluded from final quality metrics.
At 06:02 UTC admission, one external full check (T-1157) and our deterministic routing count were active. The initial three/four-check preflight was interrupted before any live call; its rows are excluded from final quality. At 06:12 UTC, routing had completed but two newer external checks were active: main-check (parent 66935) and T-1157 (parent 70068). No extra full check was started by T-1749 during the quality run. Timings and wall-budget skips are measured under this shared-host load, not controlled isolated-host latency.
Measured search revision stays pinned to post-router main 3028cdea. Before the required final check, upstream T-1753 was merged: catalogue display label and web toggle changes only; agent, rank, interpretation, index builder, metrics and frozen datasets are unchanged.
Variant (a): default budgets, exact-request replay first; live calls only for missing recordings. Variant (b) was not measured: T-1751 budget knobs were cancelled and did not enter main.

Successful live-response usage: **5.090400 RUB**; cap 40 RUB, guard 39 RUB (owner #8214 supersedes the old A2 25 RUB). Error billing and actual invoiced spend are unknown; errors reserve 1 RUB each in the guard.

| Test set | System | n | Hit@1 | Recall@4 | Intent | Unsuitable top4 | All-path p50 / p95 ms | Agent-path p50 / p95 ms | Actual RUB/query | Modeled repeat-call RUB/query |
|---|---|---:|---:|---:|---:|---|---|---|---:|---:|
| b2b | agent | 35 | 0.275862 | 0.344828 | 0.800000 | 50 | 3760.85 / 14412.93 | 3760.85 / 14412.93 | 0.036394 | 0.323203 |
| b2b | rules | 35 | 0.275862 | 0.310345 | 0.228571 | 106 | 471.57 / 3817.45 | unavailable / unavailable | 0.000000 | 0.000000 |
| main | agent | 169 | 0.976048 | 0.976048 | 0.982249 | unavailable | 640.24 / 3754.30 | 3061.27 / 4470.35 | 0.006952 | 0.016876 |
| main | rules | 169 | 0.976048 | 0.976048 | 0.970414 | unavailable | 209.22 / 612.52 | unavailable / unavailable | 0.000000 | 0.000000 |
| challenge | agent | 70 | 0.451613 | 0.467742 | 0.785714 | unavailable | 3288.53 / 17004.64 | 3422.86 / 17004.64 | 0.037739 | 0.244164 |
| challenge | rules | 70 | 0.919355 | 0.919355 | 0.900000 | unavailable | 410.39 / 3843.01 | unavailable / unavailable | 0.000000 | 0.000000 |

Timings are measured offline/hybrid runtime timings, not a full live-service latency claim. Replay returns immediately, which can permit judge calls that the original live run skipped. Modeled cost applies recorded token usage and cached-token discounts as if responses were requested anew; actual replay calls cost zero. Missing/failed calls have no known token usage.
Agent-path latency uses trace.fast_path=false, matching T-1711's metric definition. Route counts use the route decision; actual provider calls and answer source can differ because of parser fast paths and wall-budget fallbacks.

| Test set | Routed rules | Routed agent | LLM actually called | Answer source rules | Answer source LLM | Old replay rows | Live-attempt rows | Replay-only rows | Old replay calls / requested calls | Old timeout rows |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|
| b2b | 1 (2.86%) | 34 (97.14%) | 24 | 11 (31.43%) | 24 (68.57%) | 23 | 17 | 7 | 24 / 41 | 10 |
| main | 159 (94.08%) | 10 (5.92%) | 8 | 161 (95.27%) | 8 (4.73%) | 8 | 4 | 4 | 8 / 12 | 7 |
| challenge | 0 (0.00%) | 70 (100.00%) | 62 | 8 (11.43%) | 62 (88.57%) | 61 | 23 | 39 | 77 / 100 | 6 |

| Test set | Recorded/provider-returned call p50 / p95 ms | LLM route with no provider call |
|---|---|---:|
| b2b | 1335.73 / 1727.73 | 10 |
| main | 1379.82 / 2760.47 | 2 |
| challenge | 1321.90 / 1661.60 | 8 |

Historical c2afe7be route counts: main test 159 rules / 10 agent; B2B test 1 rules / 34 agent. Current measured counts are in the table above; challenge had no historical count.

| Deterministic routing set | Split | n | Rules | Agent |
|---|---|---:|---:|---:|
| main | dev | 466 | 435 | 31 |
| main | test | 169 | 159 | 10 |
| b2b | dev | 25 | 1 | 24 |
| b2b | test | 35 | 1 | 34 |

Of T-1711's 34 empty main-test answers, 30 now contain cards; 30 are answered through the simple rules route.

Main/challenge unsuitable-in-top4 is unavailable because frozen suitability labels exist only for B2B; it is never treated as zero. B2B unsuitable includes conflicting and unverifiable required SKU attributes; unknown relevance gets no retrieval credit. Quality denominators and every row are retained in JSON.

| Target | Status | Measured | Bound |
|---|---|---|---|
| main_test_agent_hit_at_1 | pass | 0.9760479041916168 | 0.95 |
| main_test_agent_recall_at_4 | pass | 0.9760479041916168 | 0.95 |
| challenge_agent_intent_accuracy | fail | 0.7857142857142857 | 0.9 |
| main_test_rules_hit_at_1 | pass | 0.9760479041916168 | 0.95 |
| main_test_rules_recall_at_4 | pass | 0.9760479041916168 | 0.95 |
| challenge_rules_intent_accuracy | pass | 0.9 | 0.9 |
| b2b_dev_agent_better_than_rules | unavailable | unavailable | see paired comparison in JSON |
| b2b_dev_agent_unsuitable_zero | unavailable | None | 0 |
| b2b_dev_rules_unsuitable_zero | unavailable | None | 0 |
| b2b_test_agent_better_than_rules | indeterminate | suitable exact-or-analog success@4 on displayed cards | see paired comparison in JSON |
| b2b_test_agent_unsuitable_zero | fail | 50 | 0 |
| b2b_test_rules_unsuitable_zero | fail | 106 | 0 |
| agent_fast_path_max_ms | fail | 4981.373832997633 | 1000 |
| agent_agent_path_p95_ms | fail | 14412.929541998892 | 4000 |
| rules_fast_path_max_ms | fail | 7190.017582994187 | 1000 |
| rules_agent_path_p95_ms | unavailable | None | 4000 |
| main_test_agent_intent_accuracy | pass | 0.9822485207100592 | 0.9 |
| main_test_rules_intent_accuracy | pass | 0.9704142011834319 | 0.9 |
| main_llm_route_share | pass | 0.059171597633136064 | 0.1 |
| b2b_agent_route_share | pass | 0.9714285714285714 | 0.9 |
| successful_live_usage_spend_rub | pass | 5.090400000000001 | 40 |
| usage_plus_error_reserve_rub | pass | 27.090400000000002 | 40 |
| actual_invoiced_live_spend_rub | unavailable | None | 40 |
| b2b_hit_at_1_numerical_target | unavailable | unavailable | see paired comparison in JSON |
| b2b_recall_at_4_numerical_target | unavailable | unavailable | see paired comparison in JSON |
| b2b_intent_accuracy_numerical_target | unavailable | unavailable | see paired comparison in JSON |
| b2b_p50_latency_numerical_target | unavailable | unavailable | see paired comparison in JSON |
| b2b_rub_per_query_numerical_target | unavailable | unavailable | see paired comparison in JSON |
| main_unsuitable_top4_numerical_target | unavailable | unavailable | see paired comparison in JSON |
| main_p50_latency_numerical_target | unavailable | unavailable | see paired comparison in JSON |
| main_rub_per_query_numerical_target | unavailable | unavailable | see paired comparison in JSON |
| challenge_hit_at_1_numerical_target | unavailable | unavailable | see paired comparison in JSON |
| challenge_recall_at_4_numerical_target | unavailable | unavailable | see paired comparison in JSON |
| challenge_unsuitable_top4_numerical_target | unavailable | unavailable | see paired comparison in JSON |
| challenge_p50_latency_numerical_target | unavailable | unavailable | see paired comparison in JSON |
| challenge_rub_per_query_numerical_target | unavailable | unavailable | see paired comparison in JSON |

Targets without a specified numerical threshold remain unavailable. Replay p95 is tested against AC-17 only as an offline measurement; network p95 remains unavailable.

Consumer-owned retained full feed verified against independently supplied SHA-256 27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148. T-1711 workspace had been cleaned; rebuilt on post-router main per lead #8206. Products and SQLite hashes exactly match T-1711; metadata differs only in build provenance/path/timing. Both systems used this same index (12,538 products, 136,040 SKUs).

Knowledge provenance differs from T-1711: the vocabulary catalogue source pin was repaired and pitch/final recording artifacts were added. Exact request hashes were never altered to force replay. Old and current hashes are in JSON.

Evidence, request hashes, usage ledger, harness and tests are under `knowledge/agent_replay/final_router_eval/evidence/`. New successful responses are directly readable by ReplayProvider from the parent directory. Task-authored changes are limited to reports and recordings; upstream display changes are disclosed above.
