# Agent versus rules evaluation

Provider: **openai_record**. Git: `fdadf0f662e72bb8c7fa368278430d56114943f0`.
Verified full catalogue: **True**.
Timing order: alternating: odd queries agent/rules, even queries rules/agent.
Intent mapping: `{"category_and_comparison": "hardware_category for hardware; else software_category", "vendor_only_product": "vendor if vendors_include nonempty and family/category empty", "nonsense": "unknown", "other": "unchanged; mapping is prediction-only, independent of expected labels"}`.
Main dev sampling, when requested, is recorded in provenance with the exact selected IDs. The frozen challenge source has test rows only; diagnostic examples come from dev, never relabelled challenge rows.

Reproduce:

```sh
uv run --offline --no-sync python -m search.agent.evaluate --index data/index --feed data/feed.xml --split all --main-dev-per-phenomenon 3 --final --out reports/agent_metrics
```

| Dataset/split | System | N | Hit@1 | Recall@4 | Intent | Unsuitable | Unknown top4 |
|---|---|---:|---:|---:|---:|---:|---:|
| main/dev | agent | 51 | 0.5833333333333334 | 0.5833333333333334 | 0.8431372549019608 | n/a | n/a |
| main/dev | rules | 51 | 0.9166666666666666 | 0.9375 | 0.7450980392156863 | n/a | n/a |
| main/test | agent | 169 | 0.688622754491018 | 0.688622754491018 | 0.7988165680473372 | n/a | n/a |
| main/test | rules | 169 | 0.9760479041916168 | 0.9760479041916168 | 0.9704142011834319 | n/a | n/a |
| challenge/test | agent | 70 | 0.6774193548387096 | 0.7258064516129032 | 0.8 | n/a | n/a |
| challenge/test | rules | 70 | 0.9193548387096774 | 0.9193548387096774 | 0.9 | n/a | n/a |
| b2b/dev | agent | 25 | 0.3 | 0.3 | 0.92 | 57 | 57 |
| b2b/dev | rules | 25 | 0.2 | 0.4 | 0.24 | 77 | 88 |
| b2b/test | agent | 35 | 0.27586206896551724 | 0.3448275862068966 | 0.7714285714285715 | 52 | 68 |
| b2b/test | rules | 35 | 0.2413793103448276 | 0.27586206896551724 | 0.22857142857142856 | 112 | 123 |

B2B label metrics are lower bounds; unknown labels receive no credit.

B2B dev paired comparison: `{"metric": "suitable exact-or-analog success@4 on displayed cards", "population": 25, "shared_judged_population": 8, "shared_judged_ids": ["b2b-008", "b2b-016", "b2b-017", "b2b-020", "b2b-026", "b2b-031", "b2b-055", "b2b-059"], "shared_judged_coverage": 0.32, "agent_shared_accuracy": 0.5, "rules_shared_accuracy": 0.375, "agent_minus_rules_lower": -0.28, "agent_minus_rules_upper": 0.56, "status": "indeterminate"}`.

agent B2B coverage/shortages: `{"queries": 25, "displayed_top4_cards": 81, "unsuitable_count": 57, "conflicting_cards": 52, "unknown_requirement_cards": 22, "violations_by_rule": {"base_licence": 28, "excluded_vendor": 1, "edition:Special Edition": 3, "product_type": 11, "edition:EPP": 3, "edition:workstation": 1, "version:5.0": 2, "duration_months": 7, "license_type": 5, "devices": 9, "users": 8, "platform:Linux": 8, "platform:Astra Linux": 4, "absent_exact_claim": 5, "analog_disclosure": 4}, "unlabelled_top4": 57, "unjudged_top1": 2, "judgment_coverage_top4": 0.2962962962962963, "judgment_coverage_top1": 0.92, "displayed_hit_at_1_lower": 0.16, "displayed_hit_at_1_upper": 0.24, "suitable_success_at_4_lower": 0.2, "suitable_success_at_4_upper": 0.68, "analog_success_at_4": 0.0, "shortage_queries": 24, "four_distinct_verified_rate": 0.04, "comparison_pairs": {"queries": 5, "judged_pairs": 4, "unknown_pairs": 1, "both_named_families_shown": 2, "both_named_families_sku_verified": 2}}`.

rules B2B coverage/shortages: `{"queries": 25, "displayed_top4_cards": 100, "unsuitable_count": 77, "conflicting_cards": 68, "unknown_requirement_cards": 34, "violations_by_rule": {"base_licence": 62, "product_type": 6, "edition:Special Edition": 3, "edition:EPP": 3, "edition:workstation": 4, "version:5.0": 8, "duration_months": 15, "license_type": 8, "devices": 12, "users": 8, "platform:Linux": 8, "platform:Astra Linux": 4, "analog_disclosure": 1}, "unlabelled_top4": 88, "unjudged_top1": 7, "judgment_coverage_top4": 0.12, "judgment_coverage_top1": 0.72, "displayed_hit_at_1_lower": 0.04, "displayed_hit_at_1_upper": 0.32, "suitable_success_at_4_lower": 0.12, "suitable_success_at_4_upper": 0.48, "analog_success_at_4": 0.0, "shortage_queries": 21, "four_distinct_verified_rate": 0.16, "comparison_pairs": {"queries": 5, "judged_pairs": 4, "unknown_pairs": 1, "both_named_families_shown": 1, "both_named_families_sku_verified": 1}}`.

B2B test paired comparison: `{"metric": "suitable exact-or-analog success@4 on displayed cards", "population": 35, "shared_judged_population": 21, "shared_judged_ids": ["b2b-002", "b2b-003", "b2b-004", "b2b-006", "b2b-007", "b2b-009", "b2b-011", "b2b-014", "b2b-015", "b2b-018", "b2b-021", "b2b-025", "b2b-029", "b2b-038", "b2b-039", "b2b-040", "b2b-042", "b2b-052", "b2b-053", "b2b-057", "b2b-058"], "shared_judged_coverage": 0.6, "agent_shared_accuracy": 0.5714285714285714, "rules_shared_accuracy": 0.23809523809523808, "agent_minus_rules_lower": -0.05714285714285714, "agent_minus_rules_upper": 0.5428571428571428, "status": "indeterminate"}`.

agent B2B coverage/shortages: `{"queries": 35, "displayed_top4_cards": 100, "unsuitable_count": 52, "conflicting_cards": 39, "unknown_requirement_cards": 19, "violations_by_rule": {"product_type": 13, "excluded_vendor": 1, "excluded_product_key": 3, "complete_server": 6, "license_type": 8, "base_licence": 19, "version:2019": 1, "edition:Home and Business": 3, "version:2024": 2, "users": 2, "platform:Linux": 2, "absent_exact_claim": 6, "analog_disclosure": 3, "edition:server": 2, "version:4.0": 1}, "unlabelled_top4": 68, "unjudged_top1": 7, "judgment_coverage_top4": 0.32, "judgment_coverage_top1": 0.8, "displayed_hit_at_1_lower": 0.2, "displayed_hit_at_1_upper": 0.4, "suitable_success_at_4_lower": 0.34285714285714286, "suitable_success_at_4_upper": 0.6857142857142857, "analog_success_at_4": 0.02857142857142857, "shortage_queries": 33, "four_distinct_verified_rate": 0.05714285714285714, "comparison_pairs": {"queries": 5, "judged_pairs": 3, "unknown_pairs": 2, "both_named_families_shown": 1, "both_named_families_sku_verified": 1}}`.

rules B2B coverage/shortages: `{"queries": 35, "displayed_top4_cards": 140, "unsuitable_count": 112, "conflicting_cards": 103, "unknown_requirement_cards": 21, "violations_by_rule": {"product_type": 27, "base_licence": 71, "excluded_product_key": 2, "license_type": 13, "version:2019": 1, "complete_server": 4, "distinct_family": 1, "edition:Home and Business": 3, "version:2024": 2, "duration_months": 4, "users": 4, "platform:Linux": 3, "analog_disclosure": 5, "edition:server": 4, "version:4.0": 4}, "unlabelled_top4": 123, "unjudged_top1": 5, "judgment_coverage_top4": 0.12142857142857143, "judgment_coverage_top1": 0.8571428571428571, "displayed_hit_at_1_lower": 0.11428571428571428, "displayed_hit_at_1_upper": 0.2571428571428571, "suitable_success_at_4_lower": 0.14285714285714285, "suitable_success_at_4_upper": 0.4, "analog_success_at_4": 0.0, "shortage_queries": 32, "four_distinct_verified_rate": 0.08571428571428572, "comparison_pairs": {"queries": 5, "judged_pairs": 3, "unknown_pairs": 2, "both_named_families_shown": 0, "both_named_families_sku_verified": 0}}`.

## Targets

| Target | Status | Measured |
|---|---|---|
| main_test_agent_hit_at_1 | fail | 0.688622754491018 |
| main_test_agent_recall_at_4 | fail | 0.688622754491018 |
| challenge_agent_intent_accuracy | fail | 0.8 |
| main_test_rules_hit_at_1 | pass | 0.9760479041916168 |
| main_test_rules_recall_at_4 | pass | 0.9760479041916168 |
| challenge_rules_intent_accuracy | pass | 0.9 |
| b2b_dev_agent_better_than_rules | indeterminate | suitable exact-or-analog success@4 on displayed cards |
| b2b_dev_agent_unsuitable_zero | fail | 57 |
| b2b_dev_rules_unsuitable_zero | fail | 77 |
| b2b_test_agent_better_than_rules | indeterminate | suitable exact-or-analog success@4 on displayed cards |
| b2b_test_agent_unsuitable_zero | fail | 52 |
| b2b_test_rules_unsuitable_zero | fail | 112 |
| agent_fast_path_max_ms | fail | 6563.889416996972 |
| agent_agent_path_p95_ms | fail | 7107.254791990272 |
| rules_fast_path_max_ms | fail | 8005.136625011801 |
| rules_agent_path_p95_ms | unavailable | None |

## Latency and economics

main/dev/agent: `{"queries": 51, "fast_path_share": 0.37254901960784315, "fast_path": {"samples": 19, "p50_ms": 645.0048749975394, "p95_ms": 6563.889416996972, "max_ms": 6563.889416996972}, "agent_path": {"samples": 32, "p50_ms": 3596.0800830071094, "p95_ms": 4643.7381249998, "max_ms": 4743.337749998318}, "llm_calls": 33, "prompt_tokens": 96625, "completion_tokens": 3735, "cost_rub": 80.288, "cache_hits": 0, "cost_per_query_rub": 1.5742745098039215, "observed_provider_latency_metadata": {"samples": 33, "p50_ms": 1875.7555000047432, "p95_ms": 2255.8137500018347, "max_ms": 2281.195999996271}, "provider_errors": 5, "successful_provider_responses": 33, "uncached_provider_responses": 33, "recorded_usage_cost_rub": 80.288, "recorded_usage_cost_per_query_rub": 1.5742745098039215, "token_prices_configured": true}`.

main/dev/rules: `{"queries": 51, "fast_path_share": 1.0, "fast_path": {"samples": 51, "p50_ms": 401.4951249992009, "p95_ms": 884.6200830012094, "max_ms": 955.8964169991668}, "agent_path": {"samples": 0, "p50_ms": null, "p95_ms": null, "max_ms": null}, "llm_calls": 0, "prompt_tokens": 0, "completion_tokens": 0, "cost_rub": 0, "cache_hits": 0, "cost_per_query_rub": 0.0, "observed_provider_latency_metadata": {"samples": 0, "p50_ms": null, "p95_ms": null, "max_ms": null}, "provider_errors": 0, "successful_provider_responses": 0, "uncached_provider_responses": 0, "recorded_usage_cost_rub": 0, "recorded_usage_cost_per_query_rub": 0.0, "token_prices_configured": true}`.

main/test/agent: `{"queries": 169, "fast_path_share": 0.6035502958579881, "fast_path": {"samples": 102, "p50_ms": 546.9330839987379, "p95_ms": 1566.0404999944149, "max_ms": 3969.6752080053557}, "agent_path": {"samples": 67, "p50_ms": 3200.430958997458, "p95_ms": 4622.611625003628, "max_ms": 5819.687583993073}, "llm_calls": 69, "prompt_tokens": 202549, "completion_tokens": 7724, "cost_rub": 168.2184, "cache_hits": 0, "cost_per_query_rub": 0.9953751479289941, "observed_provider_latency_metadata": {"samples": 69, "p50_ms": 1895.0648329919204, "p95_ms": 2355.1502080081264, "max_ms": 2773.9140829944517}, "provider_errors": 1, "successful_provider_responses": 69, "uncached_provider_responses": 69, "recorded_usage_cost_rub": 168.2184, "recorded_usage_cost_per_query_rub": 0.9953751479289941, "token_prices_configured": true}`.

main/test/rules: `{"queries": 169, "fast_path_share": 1.0, "fast_path": {"samples": 169, "p50_ms": 379.9646249972284, "p95_ms": 1806.5480830118759, "max_ms": 3298.303500007023}, "agent_path": {"samples": 0, "p50_ms": null, "p95_ms": null, "max_ms": null}, "llm_calls": 0, "prompt_tokens": 0, "completion_tokens": 0, "cost_rub": 0, "cache_hits": 0, "cost_per_query_rub": 0.0, "observed_provider_latency_metadata": {"samples": 0, "p50_ms": null, "p95_ms": null, "max_ms": null}, "provider_errors": 0, "successful_provider_responses": 0, "uncached_provider_responses": 0, "recorded_usage_cost_rub": 0, "recorded_usage_cost_per_query_rub": 0.0, "token_prices_configured": true}`.

challenge/test/agent: `{"queries": 70, "fast_path_share": 0.05714285714285714, "fast_path": {"samples": 4, "p50_ms": 413.4851250128122, "p95_ms": 896.0187079937896, "max_ms": 896.0187079937896}, "agent_path": {"samples": 66, "p50_ms": 3914.0844170033233, "p95_ms": 10272.888207997312, "max_ms": 12820.554332996835}, "llm_calls": 60, "prompt_tokens": 180791, "completion_tokens": 7778, "cost_rub": 150.8552, "cache_hits": 0, "cost_per_query_rub": 2.1550742857142855, "observed_provider_latency_metadata": {"samples": 60, "p50_ms": 1929.6652079938212, "p95_ms": 2270.3277909895405, "max_ms": 2490.5640840006527}, "provider_errors": 2, "successful_provider_responses": 60, "uncached_provider_responses": 60, "recorded_usage_cost_rub": 150.8552, "recorded_usage_cost_per_query_rub": 2.1550742857142855, "token_prices_configured": true}`.

challenge/test/rules: `{"queries": 70, "fast_path_share": 1.0, "fast_path": {"samples": 70, "p50_ms": 491.8002920021536, "p95_ms": 5285.8010420022765, "max_ms": 5735.0302080012625}, "agent_path": {"samples": 0, "p50_ms": null, "p95_ms": null, "max_ms": null}, "llm_calls": 0, "prompt_tokens": 0, "completion_tokens": 0, "cost_rub": 0, "cache_hits": 0, "cost_per_query_rub": 0.0, "observed_provider_latency_metadata": {"samples": 0, "p50_ms": null, "p95_ms": null, "max_ms": null}, "provider_errors": 0, "successful_provider_responses": 0, "uncached_provider_responses": 0, "recorded_usage_cost_rub": 0, "recorded_usage_cost_per_query_rub": 0.0, "token_prices_configured": true}`.

b2b/dev/agent: `{"queries": 25, "fast_path_share": 0.0, "fast_path": {"samples": 0, "p50_ms": null, "p95_ms": null, "max_ms": null}, "agent_path": {"samples": 25, "p50_ms": 3894.226666991017, "p95_ms": 5741.678542006412, "max_ms": 6642.627666005865}, "llm_calls": 26, "prompt_tokens": 70370, "completion_tokens": 3073, "cost_rub": 53.7472, "cache_hits": 2, "cost_per_query_rub": 2.149888, "observed_provider_latency_metadata": {"samples": 26, "p50_ms": 1793.169124997803, "p95_ms": 2036.8927500094287, "max_ms": 2111.653790998389}, "provider_errors": 1, "successful_provider_responses": 26, "uncached_provider_responses": 24, "recorded_usage_cost_rub": 58.754400000000004, "recorded_usage_cost_per_query_rub": 2.3501760000000003, "token_prices_configured": true}`.

b2b/dev/rules: `{"queries": 25, "fast_path_share": 1.0, "fast_path": {"samples": 25, "p50_ms": 593.5874169954332, "p95_ms": 6669.522915995913, "max_ms": 8005.136625011801}, "agent_path": {"samples": 0, "p50_ms": null, "p95_ms": null, "max_ms": null}, "llm_calls": 0, "prompt_tokens": 0, "completion_tokens": 0, "cost_rub": 0, "cache_hits": 0, "cost_per_query_rub": 0.0, "observed_provider_latency_metadata": {"samples": 0, "p50_ms": null, "p95_ms": null, "max_ms": null}, "provider_errors": 0, "successful_provider_responses": 0, "uncached_provider_responses": 0, "recorded_usage_cost_rub": 0, "recorded_usage_cost_per_query_rub": 0.0, "token_prices_configured": true}`.

b2b/test/agent: `{"queries": 35, "fast_path_share": 0.02857142857142857, "fast_path": {"samples": 1, "p50_ms": 1112.5452919950476, "p95_ms": 1112.5452919950476, "max_ms": 1112.5452919950476}, "agent_path": {"samples": 34, "p50_ms": 3849.3258329981472, "p95_ms": 7611.197707999963, "max_ms": 7800.544792000437}, "llm_calls": 24, "prompt_tokens": 72243, "completion_tokens": 2969, "cost_rub": 60.1696, "cache_hits": 0, "cost_per_query_rub": 1.7191314285714288, "observed_provider_latency_metadata": {"samples": 24, "p50_ms": 1813.6953329958487, "p95_ms": 1916.9629170064582, "max_ms": 1960.9744589979528}, "provider_errors": 10, "successful_provider_responses": 24, "uncached_provider_responses": 24, "recorded_usage_cost_rub": 60.1696, "recorded_usage_cost_per_query_rub": 1.7191314285714288, "token_prices_configured": true}`.

b2b/test/rules: `{"queries": 35, "fast_path_share": 1.0, "fast_path": {"samples": 35, "p50_ms": 472.18770800100174, "p95_ms": 3888.956250011688, "max_ms": 3949.787000005017}, "agent_path": {"samples": 0, "p50_ms": null, "p95_ms": null, "max_ms": null}, "llm_calls": 0, "prompt_tokens": 0, "completion_tokens": 0, "cost_rub": 0, "cache_hits": 0, "cost_per_query_rub": 0.0, "observed_provider_latency_metadata": {"samples": 0, "p50_ms": null, "p95_ms": null, "max_ms": null}, "provider_errors": 0, "successful_provider_responses": 0, "uncached_provider_responses": 0, "recorded_usage_cost_rub": 0, "recorded_usage_cost_per_query_rub": 0.0, "token_prices_configured": true}`.

## Reproducible dev shortfalls (never tuning examples from test)

- main/agent/q-02c23a1151e3fb09: rb,th ,'rfg hfcibhtyyfz htlfrwbz — live_llm_nonsense_overrides_rules_recognition; raw=nonsense, mapped=unknown, expected=product; 2416.25 ms; guards=none; search.agent.parse/loop: preserve recognized rules identity/layout evidence before accepting a live LLM nonsense verdict.
- main/agent/q-050058a13be076d3: 4еуфь зые ьщмук — live_llm_nonsense_overrides_rules_recognition; raw=nonsense, mapped=unknown, expected=product; 1916.78 ms; guards=none; search.agent.parse/loop: preserve recognized rules identity/layout evidence before accepting a live LLM nonsense verdict.
- main/agent/q-05946525e4f79a7d: kadofis layt — live_llm_nonsense_overrides_rules_recognition; raw=nonsense, mapped=unknown, expected=product; 1904.38 ms; guards=none; search.agent.parse/loop: preserve recognized rules identity/layout evidence before accepting a live LLM nonsense verdict.
- main/agent/q-063c9b0b19a3db0d: vjqjabc cnfylfhnysq 3 — live_llm_nonsense_overrides_rules_recognition; raw=nonsense, mapped=unknown, expected=product; 2876.44 ms; guards=none; search.agent.parse/loop: preserve recognized rules identity/layout evidence before accepting a live LLM nonsense verdict.
- main/agent/q-097db5f5dc3a5364: kaspersky small office security — latency_overrun; raw=product, mapped=product, expected=product; 1091.73 ms; guards=none; search.agent.loop/tools/search.rank: bound warm tool execution within the wall budget.
- main/agent/q-0a27897719d94abd: InterCall EventConnect Plus — latency_overrun; raw=product, mapped=product, expected=product; 6563.89 ms; guards=none; search.agent.loop/tools/search.rank: bound warm tool execution within the wall budget.
- main/agent/q-0cb5176f05bd0f45: «псрутмонитор» — live_llm_nonsense_overrides_rules_recognition; raw=nonsense, mapped=unknown, expected=product; 2119.57 ms; guards=none; search.agent.parse/loop: preserve recognized rules identity/layout evidence before accepting a live LLM nonsense verdict.
- main/agent/q-11782ef028585c87: emssage-pro — label_lower_bound_miss; raw=product, mapped=product, expected=product; 3750.61 ms; guards=none; search.agent.parse/loop: inspect dev intent and family retrieval.
- main/agent/q-132b694c74a223ba: икбер бэкап старт — label_lower_bound_miss; raw=product, mapped=product, expected=product; 4743.34 ms; guards=none; search.agent.parse/loop: inspect dev intent and family retrieval.
- main/agent/q-19a8ba06e8664481: «r7-ofis» dlya yuridicheskikh lits — label_lower_bound_miss; raw=product, mapped=product, expected=product; 4118.46 ms; guards=none; search.agent.parse/loop: inspect dev intent and family retrieval.
- main/agent/q-1a924997972ca54a: Microsoft Office 2024 для дома и бизнеса — latency_overrun; raw=product, mapped=product, expected=product; 1503.70 ms; guards=none; search.agent.loop/tools/search.rank: bound warm tool execution within the wall budget.
- main/agent/q-1e5ef27f8a3d7b82: винда — intent_miss; raw=category, mapped=software_category, expected=product; 3755.50 ms; guards=none; search.agent.parse/loop: inspect dev intent and family retrieval.
- main/agent/q-225c81f4a7d20a79: ноутбук для работы — intent_miss; raw=category, mapped=hardware_category, expected=task; 3549.94 ms; guards=none; search.agent.parse/loop: inspect dev intent and family retrieval.
- main/agent/q-2a682801fc6698ab: нужно хранить резервные копии на сетевом диске — label_lower_bound_miss; raw=task, mapped=task, expected=task; 4643.74 ms; guards=none; search.agent.parse/loop: inspect dev intent and family retrieval.
- main/agent/q-3f21779ea9907ddf: серверная лицензия — label_lower_bound_miss; raw=category, mapped=software_category, expected=software_category; 3431.26 ms; guards=none; search.agent.parse/loop: inspect dev intent and family retrieval.
- main/agent/q-42a83f511fbc808a: мой офис — latency_overrun; raw=product, mapped=product, expected=product; 1640.50 ms; guards=none; search.agent.loop/tools/search.rank: bound warm tool execution within the wall budget.
- main/agent/q-4338e0419ce90e66: резервное копирование — intent_miss; raw=category, mapped=software_category, expected=task; 4587.61 ms; guards=none; search.agent.parse/loop: inspect dev intent and family retrieval.
- main/agent/q-48dffc067abb8af0: офис 365 — latency_overrun; raw=product, mapped=product, expected=product; 1167.10 ms; guards=none; search.agent.loop/tools/search.rank: bound warm tool execution within the wall budget.
- main/agent/q-6db2ad34fbb190fd: каспер — latency_overrun; raw=product, mapped=product, expected=product; 4375.34 ms; guards=none; search.agent.loop/tools/search.rank: bound warm tool execution within the wall budget.
- main/agent/q-7c2a02d1abb9074e: windows server — label_lower_bound_miss; raw=product, mapped=product, expected=product; 3756.85 ms; guards=none; search.agent.parse/loop: inspect dev intent and family retrieval.
- main/agent/q-8dc6b2cbd2f2b8f7: продление AnyDesk — label_lower_bound_miss; raw=product, mapped=product, expected=product; 841.43 ms; guards=none; search.agent.parse/loop: inspect dev intent and family retrieval.
- main/agent/q-9ef4488faf05b706: кибер бэкап — label_lower_bound_miss; raw=product, mapped=product, expected=product; 3511.39 ms; guards=none; search.agent.parse/loop: inspect dev intent and family retrieval.
- main/agent/q-d33c8ed4d25c5434: Акронис-Инфозащита — label_lower_bound_miss; raw=product, mapped=product, expected=product; 3596.08 ms; guards=none; search.agent.parse/loop: inspect dev intent and family retrieval.
- main/agent/q-da0ef5dcf6c62181: Webinar — label_lower_bound_miss; raw=product, mapped=product, expected=product; 3794.15 ms; guards=none; search.agent.parse/loop: inspect dev intent and family retrieval.
- main/agent/q-e69fac8c12800259: офис — label_lower_bound_miss; raw=category, mapped=software_category, expected=software_category; 3754.38 ms; guards=none; search.agent.parse/loop: inspect dev intent and family retrieval.
- main/agent/q-e7bd6113b0f9bc1e: кибербэкап — label_lower_bound_miss; raw=product, mapped=product, expected=product; 3785.99 ms; guards=none; search.agent.parse/loop: inspect dev intent and family retrieval.
- main/agent/q-fd894732cb323d00: Webinar.ru — label_lower_bound_miss; raw=product, mapped=product, expected=product; 3978.59 ms; guards=none; search.agent.parse/loop: inspect dev intent and family retrieval.
- main/rules/q-1e5ef27f8a3d7b82: винда — intent_miss; raw=software_category, mapped=software_category, expected=product; 220.68 ms; guards=none; search.rank/understand: enforce SKU guards; retrieve family.
- main/rules/q-225c81f4a7d20a79: ноутбук для работы — intent_miss; raw=hardware_category, mapped=hardware_category, expected=task; 276.48 ms; guards=none; search.rank/understand: enforce SKU guards; retrieve family.
- main/rules/q-2a682801fc6698ab: нужно хранить резервные копии на сетевом диске — intent_miss; raw=unknown, mapped=unknown, expected=task; 887.80 ms; guards=none; search.rank/understand: enforce SKU guards; retrieve family.
- main/rules/q-3f21779ea9907ddf: серверная лицензия — label_lower_bound_miss; raw=software_category, mapped=software_category, expected=software_category; 955.90 ms; guards=none; search.rank/understand: enforce SKU guards; retrieve family.
- main/rules/q-4338e0419ce90e66: резервное копирование — intent_miss; raw=software_category, mapped=software_category, expected=task; 679.71 ms; guards=none; search.rank/understand: enforce SKU guards; retrieve family.
- main/rules/q-6db2ad34fbb190fd: каспер — intent_miss; raw=vendor, mapped=vendor, expected=product; 308.49 ms; guards=none; search.rank/understand: enforce SKU guards; retrieve family.
- main/rules/q-7c2a02d1abb9074e: windows server — intent_miss; raw=software_category, mapped=software_category, expected=product; 298.48 ms; guards=none; search.rank/understand: enforce SKU guards; retrieve family.
- main/rules/q-883c0915e7c7ed07: крипто про — intent_miss; raw=vendor, mapped=vendor, expected=product; 444.62 ms; guards=none; search.rank/understand: enforce SKU guards; retrieve family.
- main/rules/q-9ef4488faf05b706: кибер бэкап — intent_miss; raw=software_category, mapped=software_category, expected=product; 325.25 ms; guards=none; search.rank/understand: enforce SKU guards; retrieve family.
- main/rules/q-cfa9f4cd56c6acf1: МТС Линк — intent_miss; raw=vendor, mapped=vendor, expected=product; 190.14 ms; guards=none; search.rank/understand: enforce SKU guards; retrieve family.
- main/rules/q-d33c8ed4d25c5434: Акронис-Инфозащита — intent_miss; raw=vendor, mapped=vendor, expected=product; 337.30 ms; guards=none; search.rank/understand: enforce SKU guards; retrieve family.
- main/rules/q-da0ef5dcf6c62181: Webinar — intent_miss; raw=vendor, mapped=vendor, expected=product; 245.03 ms; guards=none; search.rank/understand: enforce SKU guards; retrieve family.
- main/rules/q-e69fac8c12800259: офис — label_lower_bound_miss; raw=software_category, mapped=software_category, expected=software_category; 371.07 ms; guards=none; search.rank/understand: enforce SKU guards; retrieve family.
- main/rules/q-e7bd6113b0f9bc1e: кибербэкап — intent_miss; raw=software_category, mapped=software_category, expected=product; 344.63 ms; guards=none; search.rank/understand: enforce SKU guards; retrieve family.
- main/rules/q-fd894732cb323d00: Webinar.ru — intent_miss; raw=vendor, mapped=vendor, expected=product; 459.17 ms; guards=none; search.rank/understand: enforce SKU guards; retrieve family.
- b2b/agent/b2b-001: антивирус кроме Kaspersky — sku_guard_failure; raw=category, mapped=software_category, expected=software_category; 5734.22 ms; guards=base_licence; search.agent.verify/tools: enforce SKU guards.
- b2b/agent/b2b-008: не TeamViewer нужен удалённый доступ — sku_guard_failure; raw=task, mapped=task, expected=software_category; 6642.63 ms; guards=excluded_vendor; search.agent.verify/tools: enforce SKU guards.
- b2b/agent/b2b-012: satra linux special edition — sku_guard_failure; raw=product, mapped=product, expected=product; 5224.72 ms; guards=base_licence,edition:Special Edition; search.agent.verify/tools: enforce SKU guards.
- b2b/agent/b2b-013: макс патрол epp — sku_guard_failure; raw=product, mapped=product, expected=product; 5512.04 ms; guards=base_licence,edition:EPP,product_type; search.agent.verify/tools: enforce SKU guards.
- b2b/agent/b2b-016: КриптоПро CSP 5.0 новая лицензия на рабочее место — sku_guard_failure; raw=product, mapped=product, expected=product; 3726.36 ms; guards=edition:workstation,version:5.0; search.agent.verify/tools: enforce SKU guards.
- b2b/agent/b2b-017: КриптоПро CSP 5.0 продление на год — sku_guard_failure; raw=product, mapped=product, expected=product; 3766.09 ms; guards=duration_months,license_type,version:5.0; search.agent.verify/tools: enforce SKU guards.
- b2b/agent/b2b-019: Касперский small office новая лицензия на 10 ПК на год — sku_guard_failure; raw=product, mapped=product, expected=product; 5741.68 ms; guards=base_licence,devices,license_type; search.agent.verify/tools: enforce SKU guards.
- b2b/agent/b2b-020: Dr.Web для 10 компьютеров на два года продление — sku_guard_failure; raw=product, mapped=product, expected=product; 5023.14 ms; guards=devices,duration_months,license_type; search.agent.verify/tools: enforce SKU guards.
- b2b/agent/b2b-023: Р7 офис для Linux на 20 сотрудников на год — sku_guard_failure; raw=product, mapped=product, expected=product; 4697.65 ms; guards=base_licence,duration_months,platform:Linux,product_type,users; search.agent.verify/tools: enforce SKU guards.
- b2b/agent/b2b-026: нужно защитить 10 ПК на Astra — sku_guard_failure; raw=task, mapped=task, expected=task; 4127.14 ms; guards=base_licence,devices,platform:Astra Linux; search.agent.verify/tools: enforce SKU guards.
- b2b/agent/b2b-027: офис на 10 человек на линуксе — sku_guard_failure; raw=category, mapped=software_category, expected=task; 3756.34 ms; guards=base_licence,platform:Linux,product_type,users; search.agent.verify/tools: enforce SKU guards.
- b2b/agent/b2b-031: нужны видеовстречи для компании — sku_guard_failure; raw=task, mapped=task, expected=task; 3722.22 ms; guards=product_type; search.agent.verify/tools: enforce SKU guards.
- b2b/agent/b2b-032: ищем уязвимости в корпоративной сети — sku_guard_failure; raw=task, mapped=task, expected=task; 3894.23 ms; guards=base_licence,product_type; search.agent.verify/tools: enforce SKU guards.
- b2b/agent/b2b-034: перевести рабочие станции с Windows на российскую ОС — sku_guard_failure; raw=task, mapped=task, expected=task; 3923.54 ms; guards=base_licence; search.agent.verify/tools: enforce SKU guards.
- b2b/agent/b2b-036: хранить резервные копии на отдельном устройстве — label_lower_bound_miss; raw=task, mapped=task, expected=task; 3800.24 ms; guards=none; search.agent.parse/loop: inspect dev intent and family retrieval.
- b2b/agent/b2b-043: Astra Linux Special Edition 2099 чем заменить — sku_guard_failure; raw=product, mapped=product, expected=product; 5223.76 ms; guards=absent_exact_claim,analog_disclosure,base_licence; search.agent.verify/tools: enforce SKU guards.
- b2b/agent/b2b-046: MDaemon 2099 предложите другой почтовый сервер — sku_guard_failure; raw=product, mapped=product, expected=product; 3801.80 ms; guards=absent_exact_claim,analog_disclosure,base_licence,product_type; search.agent.verify/tools: enforce SKU guards.
- b2b/agent/b2b-047: Р7 Офис 2099 нужна альтернатива — sku_guard_failure; raw=product, mapped=product, expected=product; 3576.74 ms; guards=absent_exact_claim,base_licence; search.agent.verify/tools: enforce SKU guards.
- b2b/agent/b2b-048: МойОфис 2099 что купить вместо него — sku_guard_failure; raw=product, mapped=product, expected=product; 4187.51 ms; guards=base_licence; search.agent.verify/tools: enforce SKU guards.
- b2b/agent/b2b-050: ContentReader PDF 2099 нужен аналог для OCR — sku_guard_failure; raw=product, mapped=product, expected=product; 4186.68 ms; guards=absent_exact_claim,analog_disclosure; search.agent.verify/tools: enforce SKU guards.
- b2b/agent/b2b-051: сравнить МойОфис и Р7 для компании — sku_guard_failure; raw=comparison, mapped=software_category, expected=software_category; 3466.33 ms; guards=base_licence; search.agent.verify/tools: enforce SKU guards.
- b2b/agent/b2b-054: Касперский или Dr.Web для защиты офиса — label_lower_bound_miss; raw=comparison, mapped=software_category, expected=software_category; 3496.83 ms; guards=none; search.agent.parse/loop: inspect dev intent and family retrieval.
- b2b/agent/b2b-056: Кибер Бэкап или Veeam для резервного копирования — sku_guard_failure; raw=comparison, mapped=software_category, expected=software_category; 3678.06 ms; guards=base_licence; search.agent.verify/tools: enforce SKU guards.
- b2b/agent/b2b-059: RMS или RuDesktop для администраторов — label_lower_bound_miss; raw=comparison, mapped=software_category, expected=software_category; 3733.39 ms; guards=none; search.agent.parse/loop: inspect dev intent and family retrieval.
- b2b/rules/b2b-001: антивирус кроме Kaspersky — sku_guard_failure; raw=software_category, mapped=software_category, expected=software_category; 6669.52 ms; guards=base_licence; search.rank/understand: enforce SKU guards; retrieve family.
- b2b/rules/b2b-008: не TeamViewer нужен удалённый доступ — sku_guard_failure; raw=unknown, mapped=unknown, expected=software_category; 8005.14 ms; guards=product_type; search.rank/understand: enforce SKU guards; retrieve family.
- b2b/rules/b2b-012: satra linux special edition — sku_guard_failure; raw=product, mapped=product, expected=product; 5644.27 ms; guards=base_licence,edition:Special Edition; search.rank/understand: enforce SKU guards; retrieve family.
- b2b/rules/b2b-013: макс патрол epp — sku_guard_failure; raw=product, mapped=product, expected=product; 1695.50 ms; guards=base_licence,edition:EPP; search.rank/understand: enforce SKU guards; retrieve family.
- b2b/rules/b2b-016: КриптоПро CSP 5.0 новая лицензия на рабочее место — sku_guard_failure; raw=unknown, mapped=unknown, expected=product; 313.15 ms; guards=base_licence,edition:workstation,version:5.0; search.rank/understand: enforce SKU guards; retrieve family.
- b2b/rules/b2b-017: КриптоПро CSP 5.0 продление на год — sku_guard_failure; raw=unknown, mapped=unknown, expected=product; 455.08 ms; guards=base_licence,duration_months,license_type,version:5.0; search.rank/understand: enforce SKU guards; retrieve family.
- b2b/rules/b2b-019: Касперский small office новая лицензия на 10 ПК на год — sku_guard_failure; raw=task, mapped=task, expected=product; 456.73 ms; guards=devices,duration_months; search.rank/understand: enforce SKU guards; retrieve family.
- b2b/rules/b2b-020: Dr.Web для 10 компьютеров на два года продление — sku_guard_failure; raw=unknown, mapped=unknown, expected=product; 883.28 ms; guards=base_licence,devices,duration_months,license_type; search.rank/understand: enforce SKU guards; retrieve family.
- b2b/rules/b2b-023: Р7 офис для Linux на 20 сотрудников на год — sku_guard_failure; raw=unknown, mapped=unknown, expected=product; 593.59 ms; guards=base_licence,duration_months,platform:Linux,users; search.rank/understand: enforce SKU guards; retrieve family.
- b2b/rules/b2b-026: нужно защитить 10 ПК на Astra — sku_guard_failure; raw=unknown, mapped=unknown, expected=task; 655.72 ms; guards=base_licence,devices,platform:Astra Linux; search.rank/understand: enforce SKU guards; retrieve family.
- b2b/rules/b2b-027: офис на 10 человек на линуксе — sku_guard_failure; raw=task, mapped=task, expected=task; 266.10 ms; guards=base_licence,platform:Linux,users; search.rank/understand: enforce SKU guards; retrieve family.
- b2b/rules/b2b-031: нужны видеовстречи для компании — sku_guard_failure; raw=unknown, mapped=unknown, expected=task; 632.03 ms; guards=base_licence; search.rank/understand: enforce SKU guards; retrieve family.
- b2b/rules/b2b-032: ищем уязвимости в корпоративной сети — sku_guard_failure; raw=unknown, mapped=unknown, expected=task; 449.46 ms; guards=product_type; search.rank/understand: enforce SKU guards; retrieve family.
- b2b/rules/b2b-034: перевести рабочие станции с Windows на российскую ОС — sku_guard_failure; raw=software_category, mapped=software_category, expected=task; 344.89 ms; guards=base_licence; search.rank/understand: enforce SKU guards; retrieve family.
- b2b/rules/b2b-036: хранить резервные копии на отдельном устройстве — intent_miss; raw=unknown, mapped=unknown, expected=task; 474.38 ms; guards=none; search.rank/understand: enforce SKU guards; retrieve family.
- b2b/rules/b2b-043: Astra Linux Special Edition 2099 чем заменить — sku_guard_failure; raw=unknown, mapped=unknown, expected=product; 2261.81 ms; guards=base_licence; search.rank/understand: enforce SKU guards; retrieve family.
- b2b/rules/b2b-046: MDaemon 2099 предложите другой почтовый сервер — sku_guard_failure; raw=unknown, mapped=unknown, expected=product; 787.63 ms; guards=base_licence; search.rank/understand: enforce SKU guards; retrieve family.
- b2b/rules/b2b-047: Р7 Офис 2099 нужна альтернатива — sku_guard_failure; raw=unknown, mapped=unknown, expected=product; 704.73 ms; guards=base_licence; search.rank/understand: enforce SKU guards; retrieve family.
- b2b/rules/b2b-048: МойОфис 2099 что купить вместо него — sku_guard_failure; raw=unknown, mapped=unknown, expected=product; 597.75 ms; guards=base_licence; search.rank/understand: enforce SKU guards; retrieve family.
- b2b/rules/b2b-050: ContentReader PDF 2099 нужен аналог для OCR — sku_guard_failure; raw=unknown, mapped=unknown, expected=product; 868.25 ms; guards=base_licence; search.rank/understand: enforce SKU guards; retrieve family.
- b2b/rules/b2b-051: сравнить МойОфис и Р7 для компании — sku_guard_failure; raw=vendor, mapped=vendor, expected=software_category; 354.99 ms; guards=base_licence; search.rank/understand: enforce SKU guards; retrieve family.
- b2b/rules/b2b-054: Касперский или Dr.Web для защиты офиса — label_lower_bound_miss; raw=software_category, mapped=software_category, expected=software_category; 360.92 ms; guards=none; search.rank/understand: enforce SKU guards; retrieve family.
- b2b/rules/b2b-055: Office 2024 или Microsoft 365 для бизнеса — intent_miss; raw=product, mapped=product, expected=software_category; 545.30 ms; guards=none; search.rank/understand: enforce SKU guards; retrieve family.
- b2b/rules/b2b-056: Кибер Бэкап или Veeam для резервного копирования — sku_guard_failure; raw=software_category, mapped=software_category, expected=software_category; 353.02 ms; guards=analog_disclosure,base_licence; search.rank/understand: enforce SKU guards; retrieve family.
- b2b/rules/b2b-059: RMS или RuDesktop для администраторов — intent_miss; raw=product, mapped=product, expected=software_category; 201.15 ms; guards=none; search.rank/understand: enforce SKU guards; retrieve family.

## Provenance

```json
{
  "catalogue": {
    "index": "/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1459-e2-a5/data/.index-lrf63qc7",
    "feed": "data/feed.xml",
    "data_hashes": {
      "index/products.json": "e586e9ed239698225a0d730032a5afd7b0d995e1406eccd6bf5ccd9514d202b8",
      "index/search.sqlite3": "7b1ba7d9b205f2eeb2eca3c8065a0a1a2aeb2ceb66bb7c05dfc4a7de2dcb2e74",
      "index/metadata.json": "828c8a757f86f48c6e3faf295a8692e1691766e0bb0e32fa6b9c0cb89ebe17ec",
      "feed.xml": "27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148"
    },
    "expected_feed_sha256": "27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148",
    "feed_verified": true,
    "expected_hashes": null,
    "handoff_manifest_sha256": null,
    "build_mode": "consumer_local_build",
    "products": 12538,
    "variants": 136040,
    "verified_full_catalogue": true,
    "catalogue_date": "2026-11-25 14:12",
    "source": "/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1459-e2-a5/data/feed.xml",
    "knowledge_at_build": {
      "path": "/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1459-e2-a5/knowledge/aliases.yaml",
      "status": "loaded",
      "aliases_available": true,
      "alias_count": 26,
      "indexed_alias_count": 27
    }
  },
  "knowledge_hashes": {
    "agent_profiles.yaml": "de313347b91337589d249bfd2d6ef4f7f5439255ae6027a89817a4c422e261bb",
    "agent_replay/README.md": "87ec77f7e419f634bdca263e0a9719543dba0d49333207a752571e7a7e0fb54d",
    "agent_replay/parse_dev/baseline/00d35c3a3be8c108b7172e9f6e3979ab1e7353fe5ef0cee8280a8c268ce39469.json": "99353070c13c463bf580e06c57aad304362eac03b35e0299e941ad8038ad66b9",
    "agent_replay/parse_dev/baseline/02bc17362d9fa75448b17138df58c1ef13ea9e8ec033bed29942a5db0fe39c88.json": "21b52991bcd17c180e41e615255f133b59ee672b9e67e14dee0928510f1f2394",
    "agent_replay/parse_dev/baseline/059ca1985445ac4ce87ff4838260e32320fc9f1a250d6d7b7e76449d08ae8a3e.json": "f7d880ef14b30dfcf2634c9bf0a7240d03c1937596ea9485ee2fbf653eaa1ac5",
    "agent_replay/parse_dev/baseline/0d347756923600d15a1f2288765b1ecb438a22003ddfe6cc1a0d1d3395b58214.json": "0a41d528c4fd862f9388ee5704ce8000f836caacf494768cd2198db9b976f3ca",
    "agent_replay/parse_dev/baseline/15c4122ddbf3a9d4cf3d10806b89016fe39476a06bf4e3708252ab5b7de51090.json": "06c0474aae223fbb0375fcbcdd963ebe022df4f00b7a1c667242c8f9b45d381d",
    "agent_replay/parse_dev/baseline/182cee3af82d1f8b5f7a2b51ab80f7a8769c379112b9e921877052d28db51f87.json": "5c71e32471a4525e6084df826c8f880bca15a39d70df949813c8fe57dde26e91",
    "agent_replay/parse_dev/baseline/1c3287a123635f930d5c691dceb1b154101c4f82ecfe1bdf107021cf841d8ef8.json": "19ab6beee05d2b188e2d6a5f2354cac6ed0a90e6dc17e74ab6df7db0c8cb162b",
    "agent_replay/parse_dev/baseline/2e6d75d0bc5d8053879b19bb1ff9a0d46afddb5fc7b5e5eab8ba80f8f2299e0b.json": "9f9ab61f90a027a3cbda90dcb91028104d70713c2488defb976b5adece719d54",
    "agent_replay/parse_dev/baseline/364babee06113a09b98b72d37eb3700cd410e1e2f0674be1dcfdfb45c561a0d1.json": "b10b512f5cdf52b919e9e3412208352dfcce3cd4d562644341cf4ddf8e7be861",
    "agent_replay/parse_dev/baseline/427231b4f9c69bf978c7e003c7aaf70bbec66ad37ee0335f862459cdd392f805.json": "36a9224ec2a0d784a3250febe9f991c11252b298795f9ecbe2f5a7fde741bf8f",
    "agent_replay/parse_dev/baseline/450f3ee28b9ff5a385f30104e5d9d9004e05e992fa989c094ecaf4d155011445.json": "7fb845003574fe579e128be6f27bf2099f2f84b8dfe192e869e54938dbc2732f",
    "agent_replay/parse_dev/baseline/4ca8c3f9e369af092d7d1e09fab04f5ca25881cd4626cec32864913b118f4155.json": "c7151d9fd34d4c591ef36e853b5f564c4e2e1331d3716945f64d2ea49dddb357",
    "agent_replay/parse_dev/baseline/500ff107932d85bbf904fe03ccb75fb393475005d510d4848a62c6b05df2a060.json": "2de9501d3f1090cbe08cdb5c4b699a2a00e86a45c565a46912b41e85478268d6",
    "agent_replay/parse_dev/baseline/504d5bcb050bf321d0fdcc29834a7e54e7bb34d308677ba5da5127467ceb763f.json": "6dcf1b7f1fc9b7dc8763b76de25988b10f97d77ac2f47e27ba4908a723fd3cbd",
    "agent_replay/parse_dev/baseline/5244b5fcfa941296bf2bee2db67852d487f07e1d3a88162a743bfb2908aaa1a1.json": "fadf2eae9680ee72bad045760ab16c9bee027d9989ac9f33ab0d27cbaebd436b",
    "agent_replay/parse_dev/baseline/5a8811343a95731362406e1ed433921325ce0180a3a621c0a99289322f3f9214.json": "548df18e64c3e1076b17046c06e69b049420bf6eda5245c8370fa21a6274af11",
    "agent_replay/parse_dev/baseline/7303600548993cf500c74345b9703ead86c58d8f75493d353b5ac3a5471a784c.json": "d0bbe032a6a00c57e5c20d98344165f7c36239c0116c954d095bd5b202c00059",
    "agent_replay/parse_dev/baseline/759cb35c441c5d8e71a7ea6ca7d9a1429671e7c6ec4b8e1f955cbefcd8aa4dfa.json": "7bcd1ba4328cf3359023ec71d3ed040d8765e1330eb43b6056ecd3fb1992b661",
    "agent_replay/parse_dev/baseline/7ea320d91d6e6517afb31641abe3e4e549408243e49da1d34c7c1f8a971c5695.json": "4800f2c19622bf860da98b6547a4322db4821077e4530723645ddd11c1906fa1",
    "agent_replay/parse_dev/baseline/84d482bb1806e50804ac51d46b8fdb8ad3e752c944ea3e0c0c022ba101f6269d.json": "193a78eb76159cf3381763b1c0aaf261ea232f5821563f7190f6a1438bca5e41",
    "agent_replay/parse_dev/baseline/94f01825b3ec0d117fd84425e6d1864cfe5c7858dcc58984978ac137388ab1f1.json": "0617a7962e97a55c900153290097416c447fd17f9ea650a98333175824458c5a",
    "agent_replay/parse_dev/baseline/97ffa037b50b5c6233bc8e8de7f72c7b035e21f3e812538483f6066d85b390b0.json": "28f9190f3c9c00267f3c661b4026f8b8c848d5d5a301c39f374c57e50ec7cb34",
    "agent_replay/parse_dev/baseline/9cc064e11d079cfe657faa93a6f7de0633e884e8754dd520d52106bf4c7b2e12.json": "c0904ca392fdecfdf71f28664bb8c07919e44971a67595f8a3a996456923742b",
    "agent_replay/parse_dev/baseline/a3e0f72f882de6d59310d84e2992e6f24920e9d2aba25f48d1a97fc86c221fad.json": "3e73811cc55d3e3c0e5309681d71968bc63ddf81051787e02bacb5a85cb186b2",
    "agent_replay/parse_dev/baseline/aba8ea0d5d25f6ad9a000b9434e00780a772c031b218694d537683b45c6f65d5.json": "3b4d52800784a12cb797670bd0c23a3d4103fb90ec224d281c7aed83c9dfcf63",
    "agent_replay/parse_dev/baseline/df50e1edddbcbff6258f45c05d0fdfc566fc7b7c9902f8ad8a156d22d311d994.json": "1db294a106e7d4def80c7c0667b545c188ad4d902ed7f5875d84f5344cbc91d8",
    "agent_replay/parse_dev/baseline/eab96067dc9c2eca0a44a000fb215467c96936081e7962ef5fd2300574c742bb.json": "e562f0aaab865781597552e06cacf04028b6e0092937ce8fb83095b2b6a64c39",
    "agent_replay/parse_dev/baseline/f3e347bf08799c08f95a64c3096af4ec6ab05f04ea041e8f81fe353f4b71e97d.json": "b051e14244bdc8aeaf830c4ab20f7286dd2fdb6ea00bd0350a3f895cd20db0ef",
    "agent_replay/parse_dev/baseline/f642cef005c2e5fe2843fb9ba7a9fc39c9b367f08854bd4c56761e7aaee0b679.json": "40f2e39d8db925b0934be840256de40d0cf230cd4dc96eba56d3c60ea280803f",
    "agent_replay/parse_dev/baseline/fd3db1642f08677e1208ff4284ee023130c76253669c822c317adc0adef3dccc.json": "5f05ddb26e6044b3b15c5ef44e9d67fc331bd55921da9bac06f8a81c11503092",
    "agent_replay/parse_dev/r1/018cd90bcd901b6c3b565ee4015c3a690850ba0e58b834cbf89010c7e9469eed.json": "17b18a1b76cd128840dbbc0815baecb8cc29934bb9ee7d183acc73ee2780e409",
    "agent_replay/parse_dev/r1/06f2752e287c2f64276eaa75b73c4fec530043cb6023298fbd805a03e262c92e.json": "df41768200b57c7afe004879f5ad8470a41e60344ceff95c198809abf18286ec",
    "agent_replay/parse_dev/r1/10228fbf273345980804a16e58c5e360ae5c3a744404a9a420c4adac4c7d2c10.json": "9fbe35791f88eadf3a48a1b2fa1bc53c1deb010114c9e6c239345e8f2b6779ce",
    "agent_replay/parse_dev/r1/1167f141c908cbfa281ba29ca9065d5083dc296da76dad8ab4659413be552a94.json": "23fc59a6c62149ff3680ad1a406a6a523228f7c5af45c7df65c9e864f2f1618c",
    "agent_replay/parse_dev/r1/2257d867ec19c232426bfb995a249cbf7ad5249fd5019d94a80dcd53e9b29e1e.json": "9a982fcd4a59826db119b972fe618e9ab24513c3dda611ba37a0d56347501099",
    "agent_replay/parse_dev/r1/24f885fda81b2472e7c95d7a520feb271f5b9b5d1b3af9c33982a3b9c2f040a9.json": "ead0b98b5db852380728822df80cdf5cdaf2f3d7c11a48ad27cb99e14e810f16",
    "agent_replay/parse_dev/r1/2ef33a560332d7203e1a31c4dff112ba2be867711a7ca3568a5a52a3d9add994.json": "4610a7ab519cdf987a0d4121492dd01b4e97b5cf3ce7b0d9185acff0d1b17e68",
    "agent_replay/parse_dev/r1/30a9ede3ee67a7126e89d14cf8bedb6bf1a973e6306ac8f77fcd3f8266848c91.json": "8060acf5012dbf9d3b762e197c3295a03135a0d0c997bca0c1afc815027d624b",
    "agent_replay/parse_dev/r1/322ae8f90a24e170c97aa3275bdd00ba6ba0f5e847c6c3635248f26ecb6243b9.json": "357d82aba28ed3693525827711418a76ea31045116c3fc3473b48c27612db3e7",
    "agent_replay/parse_dev/r1/3573c299f8727ed18a7072de79ddab22a80e59afd24ca7570ac12cd0f6fb961c.json": "de6b503d30a221b21cc078a40fbfc352b45530b58ce23e88e3ad61b9ee98be54",
    "agent_replay/parse_dev/r1/37c9a6b37f2eb3233f944489d04333c356341c6a23ec84727442f0cd4dd9fd7c.json": "768a3f90f442268885ca696b7b8d244efa834994ff5dab0594e0472391285081",
    "agent_replay/parse_dev/r1/3b6ed7cc6e82aa36022b500d3402ad71d057b5ac2ddf128c85c7812d99f2ce40.json": "b1161adefd6478bbcfd36c8c44dace647c725538ee039cc8ccdde1c5edfcb3d7",
    "agent_replay/parse_dev/r1/3ef6ee796d34305ce9041961b7ed8abe9f373d830579e2f4307e6d24329d7116.json": "1fd64d44f3450d568463d5776bfad54d4fcaaa7117a802b9cb9f8cfc9ac0da91",
    "agent_replay/parse_dev/r1/432f7cf38c7db9fe37204b592a0fee32f5ce10e9da66863ebf71a9b0cc1e6832.json": "9b228f45c1bbba0b267bcdba3ad131c8ff60b5bf00f5567d724b8d21261a37a5",
    "agent_replay/parse_dev/r1/4ba977741dd06019915f3d18f68c665ea473d1521e596d5f68761cc003796b09.json": "38ac25707fcb2fba1ffdf1edc4174cfdd55e1c327a84f33625a1fcbf900395d0",
    "agent_replay/parse_dev/r1/539e400b00aa83d08c2be9f20aeaa5636fa0b687d7dee883652dd4a35a6ba042.json": "0445078845bbd878d22c6a61c173c5dbcb532b32c68d20d662609b25af6a3f46",
    "agent_replay/parse_dev/r1/5a8531cc7f658881b9d853929eb964cab2dc2a0e6b9174c60a8c660ffa16cd03.json": "c3e6e8836259d791690432146a1a097368d816d3ae94dda51e76c5c477816fe3",
    "agent_replay/parse_dev/r1/6950da45d206bd6cea9f20971954b3989b4a11515577d10c9f93f3a85521b2f2.json": "3857dbe4c5a5cda9683e198a1e39978ce43b60cf1c4b3b4b17104c848801b2d4",
    "agent_replay/parse_dev/r1/69f1c04abfcb3f1036476719739ecfac509ce4acad7350e23690e5c66a4fc478.json": "e2c66d9edce6151ba95d24e1b8abe716da53fa856396b3893b68ca0e375e5821",
    "agent_replay/parse_dev/r1/7e4992f6d03dda047affafea9e813507040248d30f75f86454c477ea42f07010.json": "0eb8ca7095299ac7f2c4948669b6ca514ecc7da0b26af5ac2078c0dcf986a03c",
    "agent_replay/parse_dev/r1/9603c711e34bdd384e91b135629e15085054b5ed24df44b67ef7f4244a1af867.json": "f64eebf2e37aaa1d35a1967f9a6e5ed21c36cde3c4d0aa2ee6a5e23bbd7dd8ec",
    "agent_replay/parse_dev/r1/a7228b72bffac9f7c9132dd6d2a6b940c822ae4303303e4dcddd99f19c8ed4f0.json": "1b4157157de399a6811601c1f2591fe1fd3c93519946a5e288252efeb603dcf2",
    "agent_replay/parse_dev/r1/a85a9e79bea117963516b942eb940b09214089030a4b316e3de71255487bf26d.json": "4f3b228130d015bc02941c637bf36fe4bca9a1a4049bdb338a209cc0fcc39418",
    "agent_replay/parse_dev/r1/a8e4d67643f59c92066d78e9c9d2246b88d6d5b8759ff9005d35295584876513.json": "721a4b3ab405d76bd092675c6a759f38bd7d6b8c625a632c362731f38f8a6524",
    "agent_replay/parse_dev/r1/a94641e4c99e61122afc673ac1cf3ceb2b4df764a26bbffe3933328c2dde59d4.json": "6599f8a61bd33ae4f80c5f496f81c2ec2655faa875fb4557560d20c478a26a30",
    "agent_replay/parse_dev/r1/b040e25d929a439eafc7e3c18a8472455e822e2d836061b09a15caaa84f1a207.json": "dc0605b140d2c5dce583e1801e2fb8379f17d47c196a1d9d49eb20d964b1cd27",
    "agent_replay/parse_dev/r1/b5c133207b1c5794421ed81ba6989ca3efa694f5b9f015d64708d986cc2ce3a5.json": "9b60eb265c432de61164e205d9809c42558df062787cf9fd61b4da20c5e0e505",
    "agent_replay/parse_dev/r1/c1b4c631a4d6d9bb3afc57ae5fb0df6a86905964f5e8c08dff095e96dce14c56.json": "5c371078ae22d98cd5147e95de0988aef4eeda37b649643b1dc1817330a14843",
    "agent_replay/parse_dev/r1/c71c173f564c0f8428b146cc02e762077febc70a4f5ce1e510d64fe441d8feff.json": "033cd642cca49cd5d2137acd49f81eb6bcfda99fd9f10fc594b12e6bda230742",
    "agent_replay/parse_dev/r1/da1e2c8b008c8b4b793f54f11bad684b7c7ae47d21cf75563a5f5934b183ee18.json": "fb82389357fb14a451a9ff67178c920acbcb4544f8b6d585fea12f2d0f1d23de",
    "agent_replay/parse_dev/r1/e575977a92001619c5674d4850ed90d6beae145fcace980bb9feda7dd33f309c.json": "aacf7554c04198a47b663fd79bb56dee5611c44bc22b54053bd9bd3e784aa13e",
    "agent_replay/parse_dev/r1/f19db0d83fbbc647c49963e869c8082ecec0992ca52e6ee96e8024e61dade53a.json": "b0cb08ea90cc2216fe29ad3e291682e7f66f0c351d150604978e65586e386a5b",
    "agent_replay/parse_dev/r1/f1eb2c671577052ece0a51f8913802f9f8365b3ebf6d771d27940f42488f4283.json": "b87f3b80913fe462e3bdb172c153b494eb5bec6a03de5711b0ace5df1ef463b1",
    "agent_replay/parse_dev/r1/f46907cb5adc406af1a1807d47feb9caf4ea6e9a0cc385561a3c78bbc0f8c321.json": "b8d01d8bc5c69249887e6eb2a1c125be7cfeeb93adb06683962c675b344ec488",
    "agent_replay/parse_dev/r1/fc90b711234f861b3dce456a41a1dfd246e90a4f4c39d3b2ce542a44a12a10e4.json": "8be9477a070b84399c72e91b0db376f9077ac4ac443452dff79758226d8c3231",
    "agent_replay/parse_dev/r1/fe8fdb98ce371d3e6cb930751d85127889912b1130de318ee98427236634b5d4.json": "d664be3d6913c64592214d68d19f49dacaf193fca38f928cdc1d8989f632a44f",
    "agent_replay/parse_dev/r2/0a9fb1c506b0dd9b1da39a047ad62498106ec0e88742e1b1b576d428f348629e.json": "1a9a8d65f18957d85bc6fad85956229391850db27613aa1e6bb0e975145a6ed3",
    "agent_replay/parse_dev/r2/0baafc50bc5326b29f2a5ba3d1fe62b362af7b87a18c1ce61aff06a82c8dda87.json": "4dc72a51207562ca24a79d212d50caad5113258ca759140509ca611fe08babca",
    "agent_replay/parse_dev/r2/1d2be8f59b33541ac31ddd12ff471bc922b6e0fd45cbd70c1911dcb1caf1ea16.json": "c4790ff1cb4be8d1bf7953ede3f7a8f93268bcbe0a039d1fb62d9c176d1d74aa",
    "agent_replay/parse_dev/r2/2487c41a8af0bde29bffb19ecdc750b5fd3082bdb4445c6e119fe76641dd46f2.json": "be7ee55025f37a2b80c6335b583d225bb3d93f6c268b61597aaddab4fcb6e5c1",
    "agent_replay/parse_dev/r2/2cb6f86ad21f83dc62ca03339d3aa3390b173cb6629d1bcab51dac15ca6afd7a.json": "284f19f25ad4142f2148197c3184a96c76bf518efbcbb544703f6ad0e0dfbf3f",
    "agent_replay/parse_dev/r2/2cc859aed9581b232618e88b5dc22d1177b8cf3c45867d2f7c29baee62d80698.json": "b7639e6517e53e44d1415557ebb3054f7d1e09075f93e6357e083f800f0f205e",
    "agent_replay/parse_dev/r2/30d07d9e35e8df50e019dc6be80f71f1da428a93dedddc79bd34e55e11cd7185.json": "6c442961628c7038110a14967be0640fe128c82593a672b67191f084eafd77ca",
    "agent_replay/parse_dev/r2/3b4a9aca735f95ede590108f24425bde2cb38762ab0d276668f005e68384b309.json": "9ad9160861ba46dc9e25aaf318862ade304d355e040b71a4ab04c9efd69ec92a",
    "agent_replay/parse_dev/r2/3ec2e34dbb7572dcead627608276e925d831aaa8427620028a280f003a0e81a4.json": "5009f7b8205a60c90602c30e543bbd626f2e185aa46fb667780821339bb11563",
    "agent_replay/parse_dev/r2/4432d1bc313f4be406fd742848deae07636e8a2e01f0c3c597be81e814bc8600.json": "cbb4e9c1e3718afa8beb0e1b7e6f0ef7e32b6f58211529f3d82801205ed679ed",
    "agent_replay/parse_dev/r2/451cacf23489635d09d3e988b940c1cad3e803bfd0751c1819edf91b0b7e6a40.json": "142f375195a5f31c1a5bc68da68b335f4cae11dbf66871cb03640d7748c7a59d",
    "agent_replay/parse_dev/r2/510f68344fe8c34dc9bcb5a1c1cca7694497cb55f8cb837d9c5694d0af0963d4.json": "b63ac3caba4cdb7683ab9575f84d920cc10404131fea5a3bf80250c9fc14b772",
    "agent_replay/parse_dev/r2/746368d022c6bd1fc8cbf4422b6929e53a7908b73d828bebe6471fe1e1268aa7.json": "55790d269d14794da6cb6812e90d497dcf16cc9a53ebd36cc5cf6d7999a6e0e2",
    "agent_replay/parse_dev/r2/755bc32ec29d6bfdce6fceda69c60bd47458b0d74b28b1ceb1daba4a0963ed6b.json": "d4f22b6ae9b0808349f0eb58a58d7ad24f9e7e8c80a6c3a57561f739c2047629",
    "agent_replay/parse_dev/r2/7b54ca180b65efa29c48ef98580896e2ef45f5b0b13c8dff8b643a333d326958.json": "d8eeb22af3a040f60d25938924fa6221874e9520a1187690d72792b16d8d808c",
    "agent_replay/parse_dev/r2/7cdacbc0851e5ed7b8417e4c08c6451190a7efce1dbb7b3fd2febdb55e229c64.json": "ace3d98de6ab077caa277c7ff766a30cc038c3bb4dfd2890ba1b0507d8273a81",
    "agent_replay/parse_dev/r2/814f4242932bef21bd652f2cc6321e5281eb9e75a100571bf65c7610a7e98e57.json": "aaa54160adfab450fc67c6ada77c2015e96ef73d7fe5f09b52d3926812aa2b4f",
    "agent_replay/parse_dev/r2/8611080378be9d9e60a574c7b8e57e342b81c24f45d6a87b1cf3e17eccf10b1d.json": "99ba90e147e371b2312e4c69052cdcb9c0994ea579dd52b681c234189b964b66",
    "agent_replay/parse_dev/r2/8c8dab6a313ae15c4170feaaca804b4255b3864da2f775b5ffafd6c92a4013ca.json": "c748a8a4eb11da9d4e357950d931750305cc84d833f80d8ee4d3ea87e1eefd73",
    "agent_replay/parse_dev/r2/90e3a7482755d662ae4294b0cd3a61ff36c6de66ad48871f7c2d7e6a4dd075e6.json": "bb7a51cf25ff647942673214efb766106228e44642b71915bb678c9d1b99f94b",
    "agent_replay/parse_dev/r2/a0fb7719796e53a49ef4321518a7c13aa2693762327a0c257ad490c56ca0ffb9.json": "b3fd9faab3bc643ddc8df8d40d038a45dea0aa5f0f4083ecefe9d6620ad873e1",
    "agent_replay/parse_dev/r2/b40bb5959f99a5c6e46b567c2f7fe6748da99aee32452ab9e9239a281c37b9e4.json": "9ed5ae75fc77c0fbb361335c5e5c5a99dd0b835d7f47b879ee50684228e9643e",
    "agent_replay/parse_dev/r2/b6edc5a9bda2e1f12eb4d7e4ffac939808859e79a7b3f744fcba2a7890427987.json": "c3b237f754878234500593da60dd312ae6fbaa5b7c38aced145ecfd777700463",
    "agent_replay/parse_dev/r2/b8a956ae905c78ff7fe0c58f366425765ba0a731181ef4ae1e1d4d79881877b9.json": "1269a7fcf804ba366b9529a51556b936af4215657d2f7b7c8f3d6700e4c6f37f",
    "agent_replay/parse_dev/r2/b9650e1fe0b1f1f00e3f1f119cdd12062c37f67170eb6ee4ecda96d75be1ecdf.json": "5153e152d85298942764d3e451e6315400a55bf488306750b03f92ed171b38d8",
    "agent_replay/parse_dev/r2/baebf4d899ba009263c60bffbe3b5099f21f9cd4f287fbe63fda75722d3d2d19.json": "18c5d71f246cccbd4c604e72c7b9bd34f2e482f0fd19bf622dc585fac6b1a053",
    "agent_replay/parse_dev/r2/ccbb89cc80f9cd370a195db0f8d316e993904ed5616c1106a9c2da0b38299071.json": "528db663083fdd5467533d7d257baf778b192ae5e1ac7c4b241fc651f6c4dde6",
    "agent_replay/parse_dev/r2/ceecb96d1fa3212f02bc192f606bfddc7ffb899e1f16086da4a28ef2b555e60e.json": "ee48df9289fe90ea49fb7afd859951c252b1c63683f3030c57e19ac6dd2c2179",
    "agent_replay/parse_dev/r2/d0c71f91953efa1202260d8f0dc920d21b95c4dfb86f705442b9018d37aba57a.json": "1d4a9518afc4ed992b57a5ee91b4127587350d5ac2d03e95642d2088d6d4f75c",
    "agent_replay/parse_dev/r2/d0dcf77c8530a88f77040cf581f7ed758ae54a80e83410384508b0a5984ea83f.json": "c2ca11f5e1204b641a03d71fe0da546b6ab5757e99100eda44b097d3d73f96c4",
    "agent_replay/parse_dev/r2/d6abd60741295b3f59120fcb59abac2e2352cfd1322e209a3cbb31d5247aa20a.json": "836b63f4a935954a426719d2b8c400b43bcab0000053e14f9932de55ce025d80",
    "agent_replay/parse_dev/r2/d9656db4db7fc59371cb5d308059042f86d84b1b59ff98e8a1966aa904ce08c8.json": "170cfe8eaa5a37c960370dbda3ba0cd23b89945ddb1ecc55aecd1cb173503b56",
    "agent_replay/parse_dev/r2/e241686ec71318a992d17c640d9a0d2d51d7bcefffe10e7396f949a9934e6d6a.json": "2e6e3c25606544d37c16cc8b5facd9e712398c0acf01f7f81564d91fc32b8bc5",
    "agent_replay/parse_dev/r2/e546cd713e6586d28c8996fad205b370086953068c88e225a29c3bbb8ef40b45.json": "b8cea944b9b3a3b4ac73daf9086f8d885a6232efc312629263f61293d80b791a",
    "agent_replay/parse_dev/r2/fdd0e442b6b5f195c274f4a52e9df367dbfbdef6eb5db7e5b649334a02287a53.json": "bdec4f3539333519bf2a0c64e4172c9ffe7c071f924737caeed8a9bf6227c35c",
    "agent_replay/parse_dev/r2/ff724c6dd98fefeec27193d6ae1ea2da0bed2fa7966fe66bc217ddaf292e9652.json": "70a7316c1e74da1fe1b1ee2fc1875345db4a1958673b0f6637b4c441d00978d9",
    "agent_replay/parse_dev/r3/089e24beeb94094306ab2a9d638a112b887f2e7787c8e353db26c41f0060130e.json": "10d8bd872b8867a37f7625f285cff6e2194a603ff9d091c90220b21ece6baf45",
    "agent_replay/parse_dev/r3/0e11653f9858ec978a096092f9adc07dbed224ab77cc5710042f5031d54496da.json": "1ed29f79e65332a153fc9ba7166762fb2b322723cbf74221cf704d8e5c99f5fc",
    "agent_replay/parse_dev/r3/116895a23a3413a066f80ab71348075f0e4e383407326b04c2d0e3a09c614af0.json": "cc05da6b2fe09d533e5e99fa4268f129a00e170939a00e6ac73fc9aaee9e0bfe",
    "agent_replay/parse_dev/r3/11f19413d6c07bbce555b1e973ed4c9e5c8500a5fc8765e2811e838ace12223a.json": "90473f4b1d46446fa9a643dd21443a6e04e68f0d933f1b79d8f992b4d721a485",
    "agent_replay/parse_dev/r3/1fb6909f8d9742b3115511ad9ca63d3dd695755eea5055bcf613b74b8e9ca1c3.json": "6658711c5ac28d3c6016a807de943de32e824dc9d9f078af64d2c6ea019e281a",
    "agent_replay/parse_dev/r3/22bde6dfc7de20ac2716201f15369a216cad1c851e753e5b6838312dd251882e.json": "85747688e8cf63e68b7e4e48f4740c153bd3404cdd457aaecfc07d1a65f076b7",
    "agent_replay/parse_dev/r3/2aa77bde4f08511b731b3ca908cded29308abde14d53491ebbe6e06f676406db.json": "bc3c74217f49163e08c10c88f4bfde7635318f44e60b4eeba15ad53df973faee",
    "agent_replay/parse_dev/r3/2bda152f8b28e585eafebed42061427ca879729da9e9b3ec80090e68574b6539.json": "0ffba87d511a99ac7129fb538e9b77cdb31baa6a4aa1853c207bc0b491ecc013",
    "agent_replay/parse_dev/r3/31512033fa2390eea616576dabe6d1f6e682d7d4539ee5580cce148130958afa.json": "6840c32a80e567079de9338020d87de09ca5e390c81cf549da19d4acccc59d19",
    "agent_replay/parse_dev/r3/4048df64ead80f954329c17e5973b57a96708119f0da2b83f00d31c4d3fc325c.json": "a9a71c394b4ba27c840bb7de106f985897d5cc07e64f03f0c2b49602542e5d20",
    "agent_replay/parse_dev/r3/407bc5ef51182fa44abe58f6460a23484a2c1fd5d51bc93d0cc663b7fe0f385a.json": "c3db9d7e285ed6e42290e3881bd9cae4499f1adbd5b857a02e393285c7bf967d",
    "agent_replay/parse_dev/r3/41ddf9eb9ebdf8ef7363159d8f3433672cf2cd280124a9fe7b7a581fc53916c4.json": "9589c3d3238b3415ac440be3d9c2a43918ddc9a2c247a2bdb8dc7c7e14e7932f",
    "agent_replay/parse_dev/r3/50847fa5b527981af847828bf932229f62cfb0803ffda70849b91036b85a4d2a.json": "fc1674d86675d132924c73661bf8a1a97b8bc7e5662b6df19c43b2222eb52405",
    "agent_replay/parse_dev/r3/8026bcc1242fbeafb88515c5073b980eec30bc3839f6700bcec54dfbbf92e073.json": "d8af63d075988529614e63080d47522fab2b75b436645043630e8ff949382558",
    "agent_replay/parse_dev/r3/81d2d715fff85d7503c06f567f69116422b76e21c2846ec490bccfa75af10464.json": "abc7879be8fe7c1192b89aa57dd45fee2192506fb602b6b769bc1ebf0abc0386",
    "agent_replay/parse_dev/r3/84e42d1ce13aa4021aff5e7e790e1f5ff2f3b8c3acf6afd65e7bef4d8a8d48a2.json": "ea2ec3d02b61e3d59b0842eeb6392d6fd02425a79dad682dbac07764e71f6185",
    "agent_replay/parse_dev/r3/8b907408cd92ad558eea7c02eb8650aee9faaedefd8a3d652e2c0dba3de69da4.json": "f6fdecee61dad01151433c4642dcc2ca8b25abd317838239deefc6fe223ff750",
    "agent_replay/parse_dev/r3/99fe15ba4646f3a35c7cfd2afb290ae1901889323f62b0322a629ea4f642732a.json": "6619c0d19499fd6ef3d17b72cfe2aff770369f77309e4ae00381878038bdb4af",
    "agent_replay/parse_dev/r3/a36bed9f9b9e2c4ae7e5468d8be8a1c22cd7c422cce11e7293a0ea30f0dd3b63.json": "b91330d31c24cfc15263718022cc45111703f65e449f46df5acfae6f926efa71",
    "agent_replay/parse_dev/r3/ac9e0e2b3384fc65ffe32268dc5f18aedc969fcac936d15275864937e4c3d5ac.json": "6afa02f2edc77c5ca4d12427607d39270fed191145d49cb81ee125459849835b",
    "agent_replay/parse_dev/r3/af1194824208abfa64167f0bc4c1b6cbcf6d900c70aec42f89a26808cc000651.json": "09f97a1c045d642e2c72c1b9989cfefcfde3f4181f6c7d2d755d72c54ecba3b0",
    "agent_replay/parse_dev/r3/b05af54c435426745e5ada0da3e3d4189fba2ca20405d5ca56cb1e0fa6e63725.json": "caf430ab15f34518142cfdf0b111ebfc863cf1396cf55b5dfdef5fe888a7d10e",
    "agent_replay/parse_dev/r3/b0af431e66e3c480a45355585b3ec87a64a01489e89b2890e8f8fc1a059ad4b9.json": "fe6e47d916c7bd3999f594f5a3d5da918b4260403a52c0be4d725f5e04e0b93d",
    "agent_replay/parse_dev/r3/b2a5e2013d22f3822b40b8e45a7a3ccd23c78dd5b657257f5ee6f88b38cc723a.json": "7a8c7e405bf02ab1ac35a3d5811fafa787d8d18d26df34ed47ab2698d5bc851a",
    "agent_replay/parse_dev/r3/b5758ee04a709584977411cd4f92a07d50346a3f67c2bf50b5c8ad85cf9c3274.json": "d7f216336b6b3e408f0be31e26b8c24345ca663d712ae755cfb1fa9825da3d61",
    "agent_replay/parse_dev/r3/bac1cfd60d564cb8b67b76e4cfbbf976385da8929c2a9ac8aabfae52fa2c2f31.json": "77efc74e3f57ceeb575ab61ece0cddd6d8d584e290aa4659f3cea4229bac95b9",
    "agent_replay/parse_dev/r3/d25656f6fd426d87477cf7331d6b1c2784ddf2095c7eb43be30107bb10fde396.json": "e838da446176c699dcf896da2a3c41bbc3a0ba4e9006f34538419afa0d4514f5",
    "agent_replay/parse_dev/r3/d472cfb8b445779c641d3e7c15262dcc452f2e4fa3e546a3a7cfde63c38e602a.json": "0cf58c28081cb6faad6222903b539b022165cae38c96031d3c93bad310794819",
    "agent_replay/parse_dev/r3/d8c8ffcaa6f4219c6c375eea98249d72a0eba433d4eae42941e0deaded6806fb.json": "e5e8938dc5a9135ed20293fced06b819106415f9040606638b911a3db0ef5eb7",
    "agent_replay/parse_dev/r3/d96a7d5cbaac7c8ba927a7a617a76f2bfb3dccc537506293a7c9aa5e4ee5a46e.json": "aa8dc4f0442f26903102f7fbf1baf9d88340ab3faa545b400c7beb6d571cde74",
    "agent_replay/parse_dev/r3/e13006df5ea75883844a4291988b56b83123519e19f9a820db9dcc1dd36999b4.json": "e86302ba8b5fe1bca6f1b4975400fe05c414c9abe9057a9556179c2bef43bcfe",
    "agent_replay/parse_dev/r3/e273d086a6864406c959bd6f365ba93de965c2e9b1ccb78ab2632b32d074b128.json": "834589c9498c93d6b473b06849a9f19fd8c4e5525774c4360cd662626c4cfe75",
    "agent_replay/parse_dev/r3/e8a43cf5cb14819e7b426aa0c69b1e91bd5cc8e657a909fd1970630a01911fb3.json": "b9a2c2150cf470bcf91a9871d17e6ad50d3c0a77f8efa5364700f05d4c94c44e",
    "agent_replay/parse_dev/r3/ecb8ee58456ba03b9a5c39c31b3ced6e3147687b5ce146b9f599b24709a8562e.json": "13de68f1a516abcda7d457636147e6b881fcd7e3d7b7f13271a58f8a67ec03eb",
    "agent_replay/parse_dev/r3/f2d1c03e295fb04e836fab67a251d1705d0cea662063dd4913c6073f00a7f947.json": "c26c48f5b9085e2882005d959876d713314e3c43ea05aecb25772d2c0962b6f4",
    "agent_replay/parse_dev/r3/f5bbcc965febcdf1f2405185d13fbcb0eeae98b19b049379112a1a4709916a41.json": "f9b9a574c253ad4dcf7147c142eea0c9c18b72028a30485b47651a4164a9c8e2",
    "agent_vendor_aliases.yaml": "3378195eef3ea1227a8fcadf018904f27f058f269a6b99f59c775651dfc41754",
    "agent_vocabulary.json": "0c62ac7ad6f02c152cec1289f30594451bbbb3dae4f8bcc8a8ce97c01fd194ee",
    "aliases.yaml": "9ccb3701532c0864ff9ec465b3b7dcc0a46d486f950a27012579b3e8ba11dfbf",
    "bundle_templates.yaml": "6fef8992ac540db3aa886b96781ac91a82a097f857e7b174aea0a40c205a811e",
    "intents.yaml": "3258d5f54a00311df62911a4e4409af8ca539a38695663b86748a8274055df9e",
    "prices.json": "37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570",
    "promos.json": "37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570",
    "relations.yaml": "470745eaa3bd94439ae566027aa0950e7a5b85cf423f587140c1c26828c715d3",
    "sources.md": "d072c7e31f4662a95ea763172c8c870893edcd5c0d7759014495358a19f8a7d1"
  },
  "datasets": {
    "main": {
      "path": "/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1459-e2-a5/data/eval/queries.csv",
      "csv_sha256": "c8f7c5f369a0f205c0f1249d47795555e2fd85c5c251f5383abcd9296884239c",
      "population": 635,
      "manifest_sha256": "fe2db0dffb5757d8ee39bdb4f2f6a9242c6c698b80f5206fe6a416a8e32ce7f3",
      "freeze": "verified",
      "split_counts": {
        "dev": 466,
        "test": 169
      },
      "metrics_contract": "Expected keys are acceptable relevant products, not a requirement to retrieve all for broad intents; no-answer rows excluded from relevance metrics but included in fallback/intent checks. Product labels do not assert SKU version/term/seat suitability.",
      "dev_sampling": {
        "rule": "first query IDs per exact phenomenon; outcome-independent",
        "per_phenomenon": 3,
        "available_population": 466,
        "selected_query_ids": [
          "q-000a8cc8bb37fc02",
          "q-0156e5c55475f98e",
          "q-021988f7375e4f05",
          "q-02c23a1151e3fb09",
          "q-0358e75ba76967df",
          "q-050058a13be076d3",
          "q-05946525e4f79a7d",
          "q-05ec0e802be01645",
          "q-063c9b0b19a3db0d",
          "q-097db5f5dc3a5364",
          "q-0a27897719d94abd",
          "q-0cb5176f05bd0f45",
          "q-0d61723b6e52176f",
          "q-11782ef028585c87",
          "q-132b694c74a223ba",
          "q-19a8ba06e8664481",
          "q-1a924997972ca54a",
          "q-1c90523adf1319fd",
          "q-1e5ef27f8a3d7b82",
          "q-225c81f4a7d20a79",
          "q-22f3722e01219919",
          "q-2a682801fc6698ab",
          "q-3bf68961646007a3",
          "q-3f21779ea9907ddf",
          "q-42a83f511fbc808a",
          "q-4338e0419ce90e66",
          "q-48dffc067abb8af0",
          "q-4a82232e20392a2c",
          "q-4c1a35524b78330e",
          "q-4e47eb5525df25f9",
          "q-53c015059f7f9ef8",
          "q-5ff0f6176af4d548",
          "q-6db2ad34fbb190fd",
          "q-7046ebeaf064a62b",
          "q-7c2a02d1abb9074e",
          "q-7fc5d474f911bee8",
          "q-84bb0bea1233a3a9",
          "q-883c0915e7c7ed07",
          "q-8dc6b2cbd2f2b8f7",
          "q-945271ea41d7a043",
          "q-97fd7489bc991909",
          "q-98f5cacdb4b8c7a2",
          "q-9ef4488faf05b706",
          "q-ada350235840fbe9",
          "q-cfa9f4cd56c6acf1",
          "q-d33c8ed4d25c5434",
          "q-da0ef5dcf6c62181",
          "q-e69fac8c12800259",
          "q-e7bd6113b0f9bc1e",
          "q-ebdc7b124db54585",
          "q-fd894732cb323d00"
        ]
      }
    },
    "challenge": {
      "path": "/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1459-e2-a5/data/eval/challenge.csv",
      "csv_sha256": "391108ea2ecbdb6d8c09268fd27f4dd5449c98bdb6bce58a28b9f6ed2866e9ac",
      "population": 70,
      "manifest_sha256": "3fb8ba97dc229872945756bd806faf708539657a2b0ec16e77944e0321ee3f5f",
      "freeze": "verified",
      "split_counts": {
        "dev": 0,
        "test": 70
      },
      "metrics_contract": null
    },
    "b2b": {
      "path": "/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1459-e2-a5/data/eval/agent_b2b",
      "dataset_version": "2",
      "manifest_sha256": "514d218fd82b8c04e271c8153b99cfebd2c8266a6f6ff278849ef654f2a31cff",
      "data_hashes": {
        "queries.csv": "f4f76da160757015bc54e2b5c2d306558608268e71901d7b1d3a15847ec4c3ae",
        "README.md": "3c7da6cedc939f0073e327bff48cc0a2cda362f9ea37104a11c50b37b7f454d6",
        "catalogue_labels.json": "e57967bd4e55a2c220c5c98eba5d73c033442d021a5016a68715be64fbd5ca10",
        "rule_evidence.json": "5a63199f2dd48c7c3109d776b86bb964e457a6c98ce08b33d5137f70759515ad"
      },
      "parent_manifest_sha256": "8482258c119651424a1a16176e044133593905f8692fa38eae3c5e68c2c4e92e",
      "parent": {
        "revision": "1",
        "manifest": "v1/manifest.json",
        "sha256": "8482258c119651424a1a16176e044133593905f8692fa38eae3c5e68c2c4e92e",
        "submission": "S-1350",
        "commit": "258ccf6"
      },
      "relevance_judgments": {
        "coverage": "partial",
        "unlabelled_family": "unknown",
        "broad_query_ids": [
          "b2b-010",
          "b2b-032",
          "b2b-058",
          "b2b-038",
          "b2b-046",
          "b2b-049",
          "b2b-036"
        ]
      },
      "catalogue_sha256": "27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148"
    }
  }
}
```

## Limits

- Frozen authored/synthetic queries are not customer demand. No held-out tuning is performed.
- B2B positive labels are partial. Label Hit/Recall are lower bounds, not complete truth.
- Unknown relevance is neither suitable nor unsuitable. Machine guards apply independently.
- Unknown required SKU evidence fails verification and is reported separately from conflicts.
- Main/challenge use metrics.py strict retrieval semantics; B2B also scores displayed top-4.
- None/fake/replay results do not establish actual live model quality or network latency.
- Warm in-process timings exclude imports, catalogue loading and first calls; no HTTP overhead.
- The warmed catalogue heap is settled before measurement, matching application startup.
- Replay provider latency/tokens are recorded metadata, separate from measured offline latency.
- Zero configured token prices mean unconfigured accounting, not a free service.
- Intent scoring maps comparison to the legacy category labels and vendor-only product records to vendor; raw and mapped predictions are retained for every query.
- System order alternates per query; the second system can benefit from shared query caches.
- Comparison pair presence is separate from relevance/SKU suitability; unresolved named sides remain unknown rather than receiving credit.
