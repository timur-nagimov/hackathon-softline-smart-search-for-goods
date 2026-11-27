# Check performance

T-1443 profiles the complete offline test suite on main `b48db30`, then changes only
check orchestration. The baseline ran on 2026-11-27 with Python 3.14.7, pytest 9.2.0
and macOS arm64. Its 5,269 passing tests are the count the parallel check must preserve.

## Serial baseline

Command: `uv run --offline --no-sync pytest -q --durations=40`.
Exit status: **0**; **5,269 passed**, one existing Starlette deprecation warning.
Pytest reported **633.48 s**; process wall time including startup was **645.82 s**.
Peak aggregate process-tree RSS was **5,479,712 KiB (5.23 GiB)**.

Memory was sampled every 0.25 seconds using `ps -axo pid=,ppid=,rss=`. Each sample
sums RSS for the command process and all its recursive descendants. This includes
CLI children and, for the parallel check, the controller and all workers; it is
not merely the largest individual worker. RSS may count shared pages more than
once and the sampled peak can miss sub-interval spikes. The sampler itself is
outside the measured process tree.

The first two archive calls account for 259.08 s. They verify complete retained
historical bodies and hashes. Their assertions and input bytes are preserved.
Several other expensive phases already use module-scoped fixtures; introducing
shared mutable archive responses would compromise the existing independence
and corruption controls. Bounded xdist execution is the first change, as required
by the task, rather than caching verifier results or changing individual tests.

### Before: 40 slowest test phases

`setup` rows measure fixture setup; `call` rows measure the test body. These are
pytest phase durations, not a claim that every listed phase is an independent test.

```text
163.62s call     tests/test_evidence_gzip_portability.py::test_original_complete_pair_retains_exact_historical_hashes
95.46s call     tests/test_recommend_alternative_terms.py::test_a3_review_pair_reconstructs_both_complete_artifacts
31.61s call     tests/test_ranking_properties.py::test_all_corpus_and_seeded_random_queries_have_four_honest_cards
9.28s setup    tests/test_negation_punctuation_retention.py::test_a1_complete_retained_official_evaluations_and_source_controls
8.88s call     tests/test_optical_range_review_retention.py::test_a1_offline_export_replays_all_corrected_bodies_and_official_metrics
8.61s call     tests/test_optical_evidence_retention.py::test_original_capture_is_complete_and_byte_exact
5.83s call     tests/test_eval.py::test_real_fixture_cli_twice_with_route_timings_and_report_roundtrip
4.39s call     tests/test_deployed_api_root_audit.py::test_a1_external_api_assets_and_sourced_aliases_match_checkout_control
4.02s call     tests/test_deployed_api_root_audit.py::test_a2_same_root_fixture_fallback_is_labelled_and_smoke_exits
3.69s call     tests/test_bench_provenance.py::test_a2_isolated_semantic_dependency_changes
2.27s call     tests/test_documentation.py::test_pitch_queries_through_real_http
2.23s call     tests/test_deployed_api_root_audit.py::test_a2_missing_asset_returns_404_without_cwd_substitution[app.js-/app.js]
2.16s call     tests/test_deployed_api_root_audit.py::test_a2_missing_asset_returns_404_without_cwd_substitution[style.css-/style.css]
2.14s call     tests/test_deployed_api_root_audit.py::test_a2_missing_asset_returns_404_without_cwd_substitution[index.html-/]
2.13s call     tests/test_export_quantity_conditions.py::test_a1_genuine_cli_quantity_terms_and_complete_payload
2.10s setup    tests/test_family_diversity_audit.py::test_a1_sixteen_actual_top4_responses_join_original_xml
2.05s call     tests/test_eval.py::test_route_latency_uses_real_index_lifespan_not_injected_memory_mode
1.98s call     tests/test_export_session.py::test_a2_bad_sqlite_and_mismatched_catalogue_fail
1.66s call     tests/test_build.py::test_a3_failed_first_publication_can_be_retried
1.66s call     tests/test_audit_report_oracle.py::test_a1_a2_comparison_cli_valid_and_rehashed_denominator_error_preserve_inputs
1.62s call     tests/test_api_concurrent_isolation.py::test_a1_overlapping_searches_retain_serial_identity_and_sku[edition-term]
1.59s call     tests/test_price_availability_priority_audit.py::test_genuine_csp_version_and_alternative_assembly[api]
1.55s call     tests/test_web.py::test_asset_allowlist_does_not_expose_checkout[/web/../pyproject.toml]
1.47s call     tests/test_sku_constraint_refresh.py::test_a2_original_version_year_failures_through_real_rank[4]
1.44s call     tests/test_documentation.py::test_real_fixture_documented_entry_commands
1.42s call     tests/test_deployed_api_root_audit.py::test_a2_invalid_selected_root_knowledge_does_not_use_valid_cwd_copy
1.41s setup    tests/test_deployed_api_root_audit.py::test_a1_external_api_assets_and_sourced_aliases_match_checkout_control
1.39s call     tests/test_understand_fractional_duration.py::test_b1_malformed_exponents_cannot_supply_version_or_suffix_term[http-sqlite-anydesk-1.5e-1 5]
1.38s call     tests/test_understand_fractional_duration.py::test_a1_a2_genuine_public_search[http-sqlite-AnyDesk \u043d\u04300.5\u0433\u043e\u0434\u0430-6-None-group:306539]
1.37s call     tests/test_recommend_alternative_terms.py::test_a4_genuine_http_and_direct_share_original_interpretation[Windows 10 for 2 years-24]
1.37s call     tests/test_understand_fractional_duration.py::test_a2_invalid_or_nonintegral_terms_are_unparsed[http-memory-1,,5]
1.36s setup    tests/test_understand.py::test_ac3_resolves_real_fixture_vocabulary[\u0430\u043d\u0442\u0438\u0432\u0438\u0440\u044c]
1.31s call     tests/test_deployed_api_root_audit.py::test_a2_wrong_root_or_index_never_uses_cwd_catalogue[missing]
1.30s call     tests/test_unavailable_identity_retrieval.py::test_a5_numbers_before_genuine_edition_label[memory-False-editiom-version 1.7-1.7-expected1]
1.30s call     tests/test_deployed_api_root_audit.py::test_a2_wrong_root_or_index_never_uses_cwd_catalogue[missing-index]
1.30s call     tests/test_deployed_api_root_audit.py::test_a2_wrong_root_or_index_never_uses_cwd_catalogue[corrupt-index]
1.30s call     tests/test_deployed_api_root_audit.py::test_a2_explicit_missing_index_fails_even_with_valid_default
1.29s call     tests/test_recommend_purchase_clauses.py::test_search_keeps_the_sourced_alternative_and_its_licence_caveat[ABBYY FineReader \u0434\u043b\u044f Windows \u043d\u0430 2 \u0433\u043e\u0434\u0430 \u0434\u043b\u044f 10 \u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u0442\u0435\u043b\u0435\u0439-requirements4]
1.28s call     tests/test_deployed_api_root_audit.py::test_a2_wrong_root_or_index_never_uses_cwd_catalogue[file]
1.28s call     tests/test_deployed_api_root_audit.py::test_a2_wrong_root_or_index_never_uses_cwd_catalogue[empty]
```

## Parallel scheduling and memory control

The first four-worker trial used ordinary load scheduling. `time bash scripts/check.sh`
passed all **5,271 tests** in **209.395 s** (`pytest`: **208.75 s**), but aggregate
RSS reached **9,162,032 KiB (8.74 GiB)** when the two complete archive checks overlapped.
That trial met the time target but exceeded the intended memory budget.

A second four-worker trial attempted marker-based archive grouping. The new
integration control caught that grouping was ineffective: xdist 3.8 writes the
private `_nodeid` attribute, while pytest 9.2 reads its new `_id` representation.
The suite exited 1 with **5,270 passed and one failed new grouping regression** in
**220.366 s** (pytest **219.78 s**), with **9,038,656 KiB (8.62 GiB)** peak aggregate RSS.
All original tests passed. This trial is not acceptance evidence.

The final check loads xdist explicitly (`-p xdist`), bounds it to **three workers**
(`-n 3`), and uses `--dist loadgroup`. `tests/conftest.py` implements the supported
`pytest_xdist_make_scheduler` hook with a `LoadScopeScheduling` subclass. It groups
exactly the two historical archive test IDs into one work unit, leaving every
other test independently schedulable. Placement uses the original collected IDs;
no pytest node IDs, assertions or case counts are changed. Both original archive
tests execute completely on one worker. The largest work unit starts early, and
no verifier return values, decoded responses or mutable fixtures are cached.
Three workers also limit memory retained by the other processes after earlier tests.

The new command regression runs 18 synthetic cases through the real shell entry
point from an unrelated directory, records every case exclusively, proves all three
worker processes run, and proves both archive-shaped probes share one process.
It also checks offline/no-sync flags and argument forwarding. The unchanged
`tests/test_skeleton.py` controls still prove Ruff failures, assertion failures and
empty collection produce nonzero exits, even with plugin autoload disabled.

## Final acceptance run

Measured from a clean tracked working tree at `7f1d93f`, after fetching and merging
`origin/main` (`b48db30`, already up to date). The only subsequent change is this
results documentation. Command: **`time bash scripts/check.sh`**; exit status **0**.
Ruff passed, followed by **5,271 passed** (all **5,269** original tests plus two new
command regressions). The existing Starlette warning appeared once per worker.

| Measurement | Main serial baseline | Final three-worker check |
| --- | ---: | ---: |
| Passed tests | 5,269 | 5,271 |
| Pytest duration | 633.48 s | 258.62 s |
| Command wall time | 645.82 s | 259.270 s |
| Sampled process-tree peak RSS | 5,479,712 KiB / 5.23 GiB | 7,335,792 KiB / 7.00 GiB |
| Exit status | 0 | 0 |

The final wall time leaves **140.73 s** below the 400 s target and **340.73 s** below
the hub timeout. The outer sampler reported 259.50 s including its final poll;
the table uses the shell `time` result for the acceptance command. The baseline
wall measurement includes command startup and its final sample poll.

Integrity review: `git diff --name-status origin/main -- tests` lists only the new
`tests/conftest.py` and `tests/test_check_parallelism.py`. Every existing test file
is byte-identical to main, so no original function, assertion or parameter count
was removed or changed. The scheduler does not alter node IDs or filter collection.
No skip, xfail or deselection is added. `src/` and frozen `data/eval/` are unchanged.
The focused distributed command controls passed **29 tests** before the full run.
No existing fixture scopes, verifier implementation or retained historical bytes
were changed, and no external feed/index or worker workspace is needed by this fix.

### After: 40 slowest test phases

```text
162.74s call     tests/test_evidence_gzip_portability.py::test_original_complete_pair_retains_exact_historical_hashes
88.66s call     tests/test_recommend_alternative_terms.py::test_a3_review_pair_reconstructs_both_complete_artifacts
34.35s call     tests/test_ranking_properties.py::test_all_corpus_and_seeded_random_queries_have_four_honest_cards
9.59s setup    tests/test_negation_punctuation_retention.py::test_a1_complete_retained_official_evaluations_and_source_controls
8.68s call     tests/test_optical_range_review_retention.py::test_a1_offline_export_replays_all_corrected_bodies_and_official_metrics
8.59s call     tests/test_optical_evidence_retention.py::test_original_capture_is_complete_and_byte_exact
5.67s call     tests/test_eval.py::test_real_fixture_cli_twice_with_route_timings_and_report_roundtrip
4.16s call     tests/test_deployed_api_root_audit.py::test_a1_external_api_assets_and_sourced_aliases_match_checkout_control
3.84s call     tests/test_deployed_api_root_audit.py::test_a2_same_root_fixture_fallback_is_labelled_and_smoke_exits
3.66s call     tests/test_bench_provenance.py::test_a2_isolated_semantic_dependency_changes
2.45s call     tests/test_export_quantity_conditions.py::test_a1_genuine_cli_quantity_terms_and_complete_payload
2.07s call     tests/test_deployed_api_root_audit.py::test_a2_missing_asset_returns_404_without_cwd_substitution[style.css-/style.css]
2.06s call     tests/test_deployed_api_root_audit.py::test_a2_missing_asset_returns_404_without_cwd_substitution[index.html-/]
2.05s call     tests/test_deployed_api_root_audit.py::test_a2_missing_asset_returns_404_without_cwd_substitution[app.js-/app.js]
1.80s call     tests/test_recommend_observation_dates.py::test_real_search_preserves_catalogue_observations[Stimulsoft PDF Forms-group:378725]
1.78s call     tests/test_api_concurrent_isolation.py::test_a1_overlapping_searches_retain_serial_identity_and_sku[edition-term]
1.77s call     tests/test_documentation.py::test_pitch_queries_through_real_http
1.72s setup    tests/test_family_diversity_audit.py::test_a1_sixteen_actual_top4_responses_join_original_xml
1.71s setup    tests/test_web_unavailable_identity.py::test_a1_absent_identity_stays_in_api_with_honest_fallback[0]
1.66s call     tests/test_export_session.py::test_a2_bad_sqlite_and_mismatched_catalogue_fail
1.56s call     tests/test_export_session.py::test_a1_cli_matches_assembled_search_and_hashes
1.53s call     tests/test_web_site_observations.py::test_a1_a2_integrity_valid_order_duplicates_denial_and_no_genuine_coverage
1.51s call     tests/test_eval.py::test_route_latency_uses_real_index_lifespan_not_injected_memory_mode
1.48s call     tests/test_audit_report_oracle.py::test_a1_a2_comparison_cli_valid_and_rehashed_denominator_error_preserve_inputs
1.42s setup    tests/test_deployed_api_root_audit.py::test_a1_external_api_assets_and_sourced_aliases_match_checkout_control
1.41s call     tests/test_build.py::test_a3_failed_first_publication_can_be_retried
1.41s setup    tests/test_deployed_api_root_audit.py::test_a2_wrong_root_or_index_never_uses_cwd_catalogue[file]
1.39s setup    tests/test_family_diversity_audit.py::test_a1_laptop_distinctness_has_explicit_source_series
1.37s call     tests/test_deployed_api_root_audit.py::test_a2_invalid_selected_root_knowledge_does_not_use_valid_cwd_copy
1.36s call     tests/test_cli_index_diagnostics.py::test_a2_genuine_fixture_outputs[json-directory-bench]
1.32s call     tests/test_skeleton.py::test_smoke_prints_real_landing_and_api_without_binding_socket
1.30s setup    tests/test_suggest_plan_identity.py::test_a1_genuine_translated_plan_and_display_prefix[Microsoft 365 Personal-group:283494]
1.27s call     tests/test_deployed_api_root_audit.py::test_a2_wrong_root_or_index_never_uses_cwd_catalogue[corrupt-index]
1.27s call     tests/test_deployed_api_root_audit.py::test_a2_wrong_root_or_index_never_uses_cwd_catalogue[missing]
1.27s call     tests/test_deployed_api_root_audit.py::test_a2_explicit_missing_index_fails_even_with_valid_default
1.27s call     tests/test_deployed_api_root_audit.py::test_a2_wrong_root_or_index_never_uses_cwd_catalogue[file]
1.26s call     tests/test_deployed_api_root_audit.py::test_a2_wrong_root_or_index_never_uses_cwd_catalogue[missing-index]
1.26s call     tests/test_understand_fractional_duration.py::test_a2_invalid_or_nonintegral_terms_are_unparsed[http-sqlite-1,01]
1.26s call     tests/test_deployed_api_root_audit.py::test_a2_wrong_root_or_index_never_uses_cwd_catalogue[empty]
1.25s call     tests/test_replay_name_sample.py::test_a1_unrelated_cwd_copied_real_index_and_new_observations
```
