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

# T-1530: archive verification off the critical path

Hub checks were again timing out at the 600 s limit (T-1509, T-1454, T-1436),
because the suite grew past the T-1443 budget. This section starts from a current
main run and changes only check orchestration, shared fixtures and the one
historical-hash test body. Product code and frozen evaluation data are unchanged.

## Measurement

All runs use the unfiltered acceptance command, `bash scripts/check.sh`, on runner
R-1001 (macOS arm64, 12 CPUs, 36 GiB RAM, Python 3.15.0, pytest 9.2.0, xdist 3.8.0).
The runner is shared with other agents, whose concurrent checks change the load.
The two runs below therefore differ by load as well as by code. The structural
change is clearest in the archive group's own phases.

The sandbox forbids `ps`, so peak RSS comes from a small libproc sampler. Every
0.25 s it lists all processes, follows parent links from the measured command to
all of its recursive descendants, and sums `proc_pidinfo(PROC_PIDTASKINFO)`
resident sizes. That covers the controller, workers, the background verifier and
CLI children. As in the T-1443 method, shared pages may be counted more than once
and a peak shorter than the sampling interval can be missed.

| Measurement | Baseline, main `d8244eb` | After, branch on main `b6e8d23` |
| --- | ---: | ---: |
| Collected (`pytest --collect-only -q`) | 6,883 | 7,081 (main `b6e8d23`: 7,075, plus 6 new) |
| Passed | 6,883 | 7,081 |
| Pytest duration | 471.69 s | 255.84 s |
| Command wall time | 472.70 s | 256.65 s |
| Sampled process-tree peak RSS | 4,052,368 KiB / 3.86 GiB | 5,659,680 KiB / 5.40 GiB |
| Workers | 3 | 3 |
| Exit status | 0 | 0 |

Before the merge of main `b6e8d23`, the same change also passed 6,889 tests in
351.96 s at 4.43 GiB, measured on a more heavily loaded runner.
On that same load, `bash scripts/check.sh -n 4` passed 6,889 in 290.59 s at
6,520,320 KiB (6.22 GiB) peak. Three workers remain the default, because AGENTS.md
documents a three-worker bound; raising it requires a curation change there.

## What took the time

In the baseline, one worker ran the grouped archive unit first. Its
`verified_review_pair` setup ran the complete `pack.verify`, which took 193.93 s.
The historical-hash test then took a further 203.33 s: it encoded each complete
1.3 GB body in pure Python, recompressed one of them, and wrote and compared a
1.3 GB on-disk cache key. Together with the second consumer (18.40 s), that worker
was busy for about 415 s, while the other two workers ran everything else.
Profiling the parts separately on the runner gave: `read_responses` 55-64 s;
`response_hashes` 51-55 s; each `encode` about 45 s; level-9 compression 8 s.
Unpickling the snapshot took 9.1 s with cyclic GC and 1.7 s without it.

## Changes

1. **Background verifier.** Under `--dist loadgroup`, the controller gives every
   worker the path of one private temporary directory. Once collection includes
   an archive test, the controller starts one child, which runs the unmodified
   `pack.verify` on the checkout's directory. The child writes the snapshot with
   the existing per-response pickle format, then atomically publishes the response
   count. Before starting the child, the controller takes an exclusive `flock` that
   only the child inherits. The worker's `verified_review_pair` takes a shared lock,
   so it waits exactly until the child exits, however the child ends. It then
   serves a fresh-object reader of the published snapshot. If the child failed,
   both consumers fail in setup and show the child's traceback. The fixture's
   project-root check still runs first. Plain `pytest`, `-n 0` and other
   distribution modes keep the in-process verification and its scratch files.
   At session end, the controller stops a still-running child and removes the
   directory.
2. **Archive hold and long-test order.** `RetainedArchiveScheduling` still groups
   both archive consumers on one worker. While the child runs, the archive unit
   stays first in the queue but is not handed out unless it is the only unit left;
   the next request after the child exits receives it. On first assignment, the
   queue is stably ordered as follows: the archive unit, then `LONG_RUNNING_TESTS`
   (the measured longest tests, matched by function for parametrized IDs), then
   collection order. Node IDs and collection are unchanged.
3. **Streaming historical digests.**
   `test_original_complete_pair_retains_exact_historical_hashes` keeps its length
   assertion and both literal hashes. It now obtains them from the verifier's
   streaming `response_hashes` rather than materializing and recompressing 1.3 GB.
   A body whose members are the very same objects as an already digested body
   (the reader preserves identity within each verified pair) reuses that digest,
   just as `pack.verify` itself reuses the base hashes for an empty delta. New
   `test_streaming_digests_equal_materialized_encoding_and_archive` proves that
   streamed digests equal `sha(encode(body))` and `sha(compress(encode(body)))` on
   a 466-response Unicode payload. That payload spans many 64 KiB chunks and
   contains string tokens longer than one chunk.
4. **Cyclic GC paused while decoding.** Verification (child or in-process) and every
   snapshot read run with `gc.disable()`, restoring the previous state afterwards.
   The decoded bodies are acyclic, so reference counting frees them as before.

New controls in `tests/test_check_parallelism.py` cover the following: the
scheduler's order; the hold and its release; holding nothing when the archive is
the last unit; and not starting a child without collected archive tests. Through
the real `scripts/check.sh` in a copied project, they also cover these points:
one controller child verifies exactly once, never on a worker; probes run on all
three workers during verification; the archive unit is requested only afterwards;
each consumer reads its own fresh copy; a failing verifier errors both consumers
with its traceback; and the temporary directory is removed. With the hold
disabled, the integration control fails.

## Integrity review

`git diff origin/main -- tests` changes three files:

- `tests/conftest.py`: the background verifier, the scheduler order and hold,
  and the GC pause.
- `tests/test_check_parallelism.py`: six new tests only. The two existing tests
  are unchanged.
- `tests/test_evidence_gzip_portability.py`: the historical test streams its
  digests (same assertions and literals), and one new control is added.

No test is deleted, skipped, xfailed or deselected, and no node ID changes.
Collection rises from 7,075 to 7,081. `src/`, `data/eval/` and the retained archive
bytes are unchanged.

## Remaining slow phases in files this task does not own

From the after run, each phase is listed with its time. These were not edited.

- `tests/test_eval.py`: real fixture CLI round trip 7.41 s; route latency 2.25 s.
- `tests/test_bench_provenance.py`: isolated semantic dependency 5.35 s; built CLI
  hashes 1.87 s; JSON-only knowledge 1.80 s.
- `tests/test_deployed_api_root_audit.py`: external API assets 5.27 s; same-root
  fallback 4.39 s; three missing-asset cases at 2.63-2.84 s each.
- `tests/test_recommend_alternative_terms.py`: a3 second archive consumer 4.14 s,
  mostly the snapshot read.
- `tests/test_export_quantity_conditions.py`: genuine CLI 3.52 s.
- `tests/test_agent_llm.py`: stalled DNS deadline, 3.01 s per case. That is
  wall-clock waiting, not CPU.
- `tests/test_documentation.py`: pitch queries over HTTP 2.75 s.
- `tests/test_family_diversity_audit.py`: two setups at 2.28-2.43 s.

The per-file totals at four workers on the loaded runner were 40.3 s for
`test_deployed_api_root_audit.py`, 34.4 s for `test_understand_fractional_duration.py`,
26.3 s for `test_api_query_transport.py`, 23.6 s for
`test_unavailable_identity_retrieval.py` and 23.2 s for `test_cli_index_diagnostics.py`.
Most remaining time is spread across thousands of short tests rather than a few
long ones.

### Before: 40 slowest test phases (main `d8244eb`)

```text
203.33s call     tests/test_evidence_gzip_portability.py::test_original_complete_pair_retains_exact_historical_hashes
193.93s setup    tests/test_evidence_gzip_portability.py::test_original_complete_pair_retains_exact_historical_hashes
98.83s call     tests/test_ranking_properties.py::test_all_corpus_and_seeded_random_queries_have_four_honest_cards
22.79s call     tests/test_optical_range_review_retention.py::test_a1_offline_export_replays_all_corrected_bodies_and_official_metrics
21.03s call     tests/test_optical_evidence_retention.py::test_original_capture_is_complete_and_byte_exact
20.93s setup    tests/test_negation_punctuation_retention.py::test_a1_complete_retained_official_evaluations_and_source_controls
18.40s call     tests/test_recommend_alternative_terms.py::test_a3_review_pair_reconstructs_both_complete_artifacts
18.04s call     tests/test_genuine_site_evidence.py::test_committed_archive_restores_original_pages_and_real_parser
10.73s call     tests/test_eval.py::test_real_fixture_cli_twice_with_route_timings_and_report_roundtrip
7.74s call     tests/test_bench_provenance.py::test_a2_isolated_semantic_dependency_changes
6.42s call     tests/test_recommend_observation_dates.py::test_real_search_preserves_catalogue_observations[Stimulsoft PDF Forms-group:378725]
5.88s call     tests/test_deployed_api_root_audit.py::test_a2_same_root_fixture_fallback_is_labelled_and_smoke_exits
5.57s call     tests/test_export_quantity_conditions.py::test_a1_genuine_cli_quantity_terms_and_complete_payload
5.51s call     tests/test_deployed_api_root_audit.py::test_a1_external_api_assets_and_sourced_aliases_match_checkout_control
4.10s setup    tests/test_family_diversity_audit.py::test_a1_laptop_distinctness_has_explicit_source_series
4.01s call     tests/test_cli_index_diagnostics.py::test_a2_genuine_fixture_outputs[json-file-bench]
3.97s setup    tests/test_family_diversity_audit.py::test_a1_sixteen_actual_top4_responses_join_original_xml
3.91s setup    tests/test_rank_version_precision.py::test_genuine_csp_selects_requested_precision_in_memory_and_built_fts[5-True]
3.91s call     tests/test_audit_report_oracle.py::test_a1_a2_comparison_cli_valid_and_rehashed_denominator_error_preserve_inputs
3.89s call     tests/test_index_fidelity.py::test_a1_every_genuine_offer_survives_public_build_and_persistence
3.86s call     tests/test_project_root_boundaries.py::test_a2_explicit_index_bypasses_invalid_default_root[False-bench]
3.81s call     tests/test_export_session.py::test_a2_bad_sqlite_and_mismatched_catalogue_fail
3.79s call     tests/test_understand_layout_punctuation.py::test_a2_existing_native_catalog_identity
3.69s call     tests/test_eval.py::test_route_latency_uses_real_index_lifespan_not_injected_memory_mode
3.66s call     tests/test_skeleton.py::test_smoke_prints_real_landing_and_api_without_binding_socket
3.64s setup    tests/test_understand_fractional_duration.py::test_a1_a2_genuine_public_search[http-memory-AnyDesk \u043d\u0430 1,5 \u0433\u043e\u0434\u0430-18-None-group:306539]
3.59s call     tests/test_recommend_alternative_terms.py::test_a4_genuine_http_and_direct_share_original_interpretation[\u0446\u0448\u0442\u0432\u0449\u0446\u044b 10 \u0430\u0449\u043a 2 \u043d\u0443\u0444\u043a\u044b-24]
3.54s call     tests/test_unavailable_identity_retrieval.py::test_a1_genuine_absent_identity_survives_retrieval[memory- new license for 7 users on 2 years-microsfot 365 Business Premium]
3.48s call     tests/test_recommend_purchase_clauses.py::test_incidental_or_negated_search_does_not_create_the_alternative[ABBYY FineReader plugin \u0434\u043b\u044f 10 \u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u0442\u0435\u043b\u0435\u0439]
3.36s call     tests/test_documentation.py::test_pitch_queries_through_real_http
3.29s call     tests/test_build.py::test_a3_failed_first_publication_can_be_retried
3.28s call     tests/test_project_root_boundaries.py::test_a2_bench_explicit_relative_knowledge_is_rooted_at_project[knowledge]
3.27s call     tests/test_project_root_boundaries.py::test_a2_explicit_index_bypasses_invalid_default_root[True-bench]
3.22s call     tests/test_web_variant_option_labels.py::test_public_search_preserves_the_distinct_offers_behind_colliding_names
3.14s call     tests/test_deployed_api_root_audit.py::test_a2_missing_asset_returns_404_without_cwd_substitution[style.css-/style.css]
3.02s call     tests/test_agent_llm.py::test_stalled_dns_obeys_public_deadline[False]
3.02s call     tests/test_recommend_noninterference.py::test_genuine_returned_card_edits_do_not_change_catalog_or_later_calls[categories]
3.01s call     tests/test_agent_llm.py::test_stalled_dns_obeys_public_deadline[True]
3.01s call     tests/test_independent_fetch_publication.py::test_a1_a2_public_fetch_preserves_inputs[truncated-success-1-Premature end of data]
3.00s call     tests/test_project_root_boundaries.py::test_a1_public_consumers_use_alternate_default_index[bench]
```

### After: 40 slowest test phases (branch on main `b6e8d23`)

```text
64.34s call     tests/test_evidence_gzip_portability.py::test_original_complete_pair_retains_exact_historical_hashes
32.16s call     tests/test_ranking_properties.py::test_all_corpus_and_seeded_random_queries_have_four_honest_cards
11.12s call     tests/test_optical_range_review_retention.py::test_a1_offline_export_replays_all_corrected_bodies_and_official_metrics
11.07s call     tests/test_optical_evidence_retention.py::test_original_capture_is_complete_and_byte_exact
9.81s setup    tests/test_negation_punctuation_retention.py::test_a1_complete_retained_official_evaluations_and_source_controls
8.55s call     tests/test_genuine_site_evidence.py::test_committed_archive_restores_original_pages_and_real_parser
7.41s call     tests/test_eval.py::test_real_fixture_cli_twice_with_route_timings_and_report_roundtrip
5.35s call     tests/test_bench_provenance.py::test_a2_isolated_semantic_dependency_changes
5.27s call     tests/test_deployed_api_root_audit.py::test_a1_external_api_assets_and_sourced_aliases_match_checkout_control
4.39s call     tests/test_deployed_api_root_audit.py::test_a2_same_root_fixture_fallback_is_labelled_and_smoke_exits
4.14s call     tests/test_recommend_alternative_terms.py::test_a3_review_pair_reconstructs_both_complete_artifacts
3.52s call     tests/test_export_quantity_conditions.py::test_a1_genuine_cli_quantity_terms_and_complete_payload
3.01s call     tests/test_agent_llm.py::test_stalled_dns_obeys_public_deadline[True]
3.01s call     tests/test_agent_llm.py::test_stalled_dns_obeys_public_deadline[False]
2.84s call     tests/test_deployed_api_root_audit.py::test_a2_missing_asset_returns_404_without_cwd_substitution[app.js-/app.js]
2.75s call     tests/test_documentation.py::test_pitch_queries_through_real_http
2.70s call     tests/test_deployed_api_root_audit.py::test_a2_missing_asset_returns_404_without_cwd_substitution[style.css-/style.css]
2.63s call     tests/test_deployed_api_root_audit.py::test_a2_missing_asset_returns_404_without_cwd_substitution[index.html-/]
2.43s setup    tests/test_family_diversity_audit.py::test_a1_sixteen_actual_top4_responses_join_original_xml
2.39s call     tests/test_export_session.py::test_a2_bad_sqlite_and_mismatched_catalogue_fail
2.31s call     tests/test_build.py::test_a3_failed_first_publication_can_be_retried
2.28s setup    tests/test_family_diversity_audit.py::test_a1_laptop_distinctness_has_explicit_source_series
2.27s call     tests/test_api_concurrent_isolation.py::test_a1_overlapping_searches_retain_serial_identity_and_sku[edition-term]
2.25s call     tests/test_eval.py::test_route_latency_uses_real_index_lifespan_not_injected_memory_mode
2.12s call     tests/test_effect.py::test_cli_on_genuine_fixture_index_is_deterministic
2.02s setup    tests/test_hardware_optical_measurement_identity.py::test_a1_original_camera_public_search[sqlite-451723]
1.96s call     tests/test_documentation.py::test_real_fixture_documented_entry_commands
1.92s call     tests/test_independent_fetch_publication.py::test_a1_a2_public_fetch_preserves_inputs[complete-exit22-22-None]
1.90s call     tests/test_index_fidelity.py::test_a1_every_genuine_offer_survives_public_build_and_persistence
1.89s call     tests/test_cli_index_diagnostics.py::test_a2_genuine_fixture_outputs[built-bench]
1.87s call     tests/test_bench_provenance.py::test_a1_built_fixture_cli_hashes_and_samples
1.87s call     tests/test_cli_index_diagnostics.py::test_a2_genuine_fixture_outputs[json-directory-bench]
1.85s call     tests/test_export_session.py::test_a1_cli_matches_assembled_search_and_hashes
1.80s call     tests/test_bench_provenance.py::test_a2_json_only_and_absent_optional_knowledge
1.75s call     tests/test_agent_vocabulary.py::test_a1_fixture_cli_determinism_and_counts
1.71s call     tests/test_independent_fetch_publication.py::test_a1_a2_public_fetch_preserves_inputs[partial-sigterm-143-None]
1.68s setup    tests/test_deployed_api_root_audit.py::test_a2_wrong_root_or_index_never_uses_cwd_catalogue[missing]
1.66s call     tests/test_recommend_observation_dates.py::test_real_search_preserves_catalogue_observations[Adobe Acrobat Standard-group:437]
1.65s call     tests/test_audit_report_oracle.py::test_a1_a2_comparison_cli_valid_and_rehashed_denominator_error_preserve_inputs
1.62s call     tests/test_index_failure_isolation.py::test_a1_a2_cli_rejects_novel_corruption_and_recovers[category_cycle-Category cycle at]
```

# T-1628: build each module's shared fixtures once

The hub check of T-1419 (S-1546) hit the 600 s limit, and local full runs took
570-622 s for about 8,300 tests. The target is a full check of at most 400 s with
three workers that still runs every test. This section profiles the check, changes
only scheduling, fixture scope and one stub, and measures main against the branch
on the same runner.

## Runner and method

All runs used runner R-1001 (attempt T-1628-e2-a4; per the owner, R-1001 is the
project's only runner). It has macOS 26.6.2 arm64, 12 CPUs, 36 GiB RAM, Python
3.15.0, pytest 9.2.0 and xdist 3.8.0. Other agents shared the runner, and its
1-minute load average ranged from 7 to 65 during this work.

Each run executes the unmodified acceptance command, `bash scripts/check.sh`
(Ruff, then `pytest -p xdist -n 3 --dist loadgroup --durations=40`). A git-ignored
Python wrapper records the following:

- wall time on a monotonic clock;
- whole-tree CPU from `getrusage(RUSAGE_CHILDREN)`: user plus system time of every
  waited-for descendant, which covers the controller, workers, the background
  archive verifier and CLI children;
- the peak RSS of the largest single process, not a sum;
- the load average before and after.

`/usr/bin/time -l` is unavailable in the sandbox because its `sysctl` call is
denied.

"Before" checks out main `2d09da8`'s versions of the five test files this branch
changes into the same checkout and virtual environment. "After" is the branch
`6f9747ef` with main `2d09da8` merged. `src/`, data and every other file are
identical in both. The runs alternated before, after, before, after, so that load
drift affects both sides.

| Run | Order | Passed | Wall | Pytest | Tree CPU, user + sys | Largest RSS | Load, 1 min before → after |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Before (main files) | 1 | 8,667 | 392.85 s | 391.92 s | 927.8 + 69.0 = 996.8 s | 2,918 MiB | 20.6 → 19.2 |
| After (branch) | 2 | 8,669 | 230.31 s | 229.58 s | 669.4 + 45.2 = 714.6 s | 2,851 MiB | 10.4 → 9.3 |
| Before (main files) | 3 | 8,667 | 351.42 s | 350.60 s | 866.1 + 61.7 = 927.8 s | 2,878 MiB | 7.7 → 36.1 |
| After (branch) | 4 | 8,669 | 402.04 s | 401.07 s | 868.5 + 65.8 = 934.3 s | 2,598 MiB | 29.2 → 31.6 |

Every run exited 0, and every collected test passed; none was skipped or
deselected. The means are 372.1 s wall and 962.3 CPU seconds before, and
316.2 s and 824.5 CPU seconds after: 15% less wall time and 14% less CPU.

Treat the individual pairs with care. Run 2 ran at half run 1's load, and run 4
ran at a higher load than run 3, so the pairs show -41% and +14%. On this Apple
Silicon runner even CPU seconds rise under load, because work moves to efficiency
cores and contends for caches. With the same code (the branch before module
grouping), two full profiling runs took 316 s at load 43 → 15 and 462 s at load
about 33. Main `8979b5a` took 563-699 s on this runner at loads of 35-80. The
load-independent evidence for the change is the count of fixture builds below.
The acceptance runs near the end of this section are the branch's final checks.

## Where the time went

A measurement-only pytest plugin (`-p`, git-ignored, not part of the check)
recorded the following for each test: wall time, the process's own CPU,
waited-for subprocess CPU, GC pauses (`gc.callbacks`), and the time inside shared
helpers. It ran a full distributed run of the branch before module grouping (load
about 33, 462 s). Across the three workers it measured:

| Cost | Calls | Worker seconds |
| --- | ---: | ---: |
| Test phases (wall) | 8,667 tests | 1,352.0 |
| `rank.search` | 4,055 | 135.7 |
| `feed.parse_feed` | 459 | 109.4 |
| `build.build_index` | 174 | 77.9 |
| `heap.settle_long_lived` (full collection + freeze per app lifespan) | 350 | 73.8 |
| All GC pauses (including those settles) | | 176.7 |
| CPU of subprocesses (CLI tests) | | 237.6 |
| `setup` phases (`--durations=0`) | | 246.1 |

Most expensive setup repeated once per worker. `RetainedArchiveScheduling._split_scope`
returned each node ID as its own unit, so a module's tests were spread over all
three workers. Each worker that ran one of them built the module's module-scoped
catalogue, index or app fixtures again, which counted as about three builds per
module. Workers were balanced within 2 s, so the scheduler did not leave capacity
unused. Its distribution itself multiplied the setup work.

Interpreter start-up was not the problem. Importing `search.bench` takes 74 ms and
`search.api` 223 ms. The CLI tests' subprocess time is their real work at their
real entry point, so those tests were left as they are.

## Changes

1. **One unit per module with shared setup.** `SHARED_SETUP_MODULES` in
   `tests/conftest.py` lists 33 modules. For each one, the profile measured
   about a second or more of module-scoped setup repeated once per worker.
   `_split_scope` maps their tests to the module path, so each module runs on
   one worker and builds its fixtures once. The archive tests stay in
   `retained_archive`, and other modules keep one unit per test. xdist sorts
   units by size, so these modules are handed out first. A unit ranks by the best
   `LONG_RUNNING_TESTS` entry among its tests, so a module holding a measured
   long test still starts first. Node IDs, collection and the order of tests
   inside a module are unchanged. Running a module's tests consecutively in one
   process is plain pytest's behaviour.
   With grouping alone, at load about 25 (319 s), `build_index` fell from 174
   calls (77.9 worker seconds) to 149 calls (33.7 s). `parse_feed` fell from
   459 calls (109.4 s) to 422 calls (62.6 s). Setup phases fell from 246.1 s to
   124.3 s, and settles from 350 to 332.
2. **Two per-test feed parses.** `tests/test_business_agent_routes.py` (25 tests)
   and `tests/test_analytics_readability.py` (31 tests) parsed
   `feed_sample.xml` in function-scoped fixtures, which cost 14.5 and 11.8 worker
   seconds of setup. Each module now parses once and pickles the result, and every
   test unpickles its own objects (26 ms against 157 ms CPU for a parse). A copy
   equals a fresh parse field by field (all 348 products, `to_dict` and `vars`),
   and no two tests share an object. The analytics fixture writes the same
   `products.json` text as before.
3. **One curl stub per module** in `tests/test_independent_fetch_publication.py`.
   On this macOS runner, the first execution of each newly written executable
   costs 0.7-3 s. Writing the stub once per module took the file from 12-32 worker
   seconds to about 2 s (attempt a1).
4. **Tried and dropped.**
   - Raising the young-generation GC threshold to 20,000 cut GC time on a serial
     sample from 19.1 s to 6.3 s. It fails
     `test_heap_settle.py::test_a3_two_lifespans_free_app_and_snapshot_in_a_subprocess`
     (T-1603), which requires a child's default threshold to equal the worker's.
   - Clearing FastAPI's per-endpoint `lru_cache`s after each test mattered while
     endpoints closed over their app. T-1603 now reaches state through
     `request.app`, and a serial A/B on 389 app-heavy tests gave 60.9 s with the
     hook and 57.6 s without it.

New controls in `tests/test_check_parallelism.py` cover the following: a listed
module becomes one unit, a module unit holding a measured long test starts
first, unlisted modules stay one unit per test, every listed path exists, and
the archive tests never join a module unit. Before these were added,
the existing scheduler controls passed unchanged with grouping in place.

## Integrity review (A2)

`git diff origin/main -- tests` changes five files:

- `tests/conftest.py`: `SHARED_SETUP_MODULES`, `_split_scope` and the unit ranking.
- `tests/test_independent_fetch_publication.py`: module-scoped curl stub.
- `tests/test_business_agent_routes.py`, `tests/test_analytics_readability.py`:
  fixture scope only (module parse, per-test copy); test bodies are unchanged.
- `tests/test_check_parallelism.py`: two added tests; existing tests unchanged.

No test function is removed or renamed, and no skip, xfail, slow-only marker or
deselection is added. No parametrisation is reduced. The `2d09da8` row comes from
the runs' pass counts, with nothing skipped. The `f92f109b` row comes from
`pytest --collect-only -q`, with main's five files checked out and then restored.

| Tree | Main's test files | Branch's test files |
| --- | ---: | ---: |
| Main `2d09da8` (runs 1-4) | 8,667 | 8,669 |
| Main `f92f109b` (acceptance runs) | 9,279 | 9,281 |

The only difference is the two new controls. Each run's pass count equals its
collection. `src/`, `data/eval/` and the retained archive bytes are unchanged.

## Remaining costs (not changed here)

- `/search` on the fixture catalogue returns 2.7 MB of JSON for AnyDesk queries.
  FastAPI's `jsonable_encoder` takes about 75 of the 125 ms per request
  (`src/search/api.py`, product code).
- `settle_long_lived` runs `gc.collect()` over the whole worker heap for every
  app lifespan: 332-350 lifespans and 51-74 worker seconds per run.
- About 420 remaining `parse_feed` calls in other modules' function- or
  module-scoped fixtures. A shared per-worker parse with a per-test copy would
  replace most of them.
- The archive group: the background verifier uses 120-190 CPU seconds alongside
  the workers, and the historical-hash test takes 49-72 s.
- Real-time waits: the deadline tests in `test_agent_llm.py` and `test_agent_loop.py`
  wait 3-4 s each by design.

## Acceptance runs (branch with main `f92f109b` merged)

These runs used the same runner and wrapper, with the unmodified
`bash scripts/check.sh` and a clean tracked tree.

| Commit | Passed | Wall | Pytest | Tree CPU, user + sys | Largest RSS | Load, 1 min before → after |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `04630be3` | 9,281 | 518.60 s | 517.71 s | 1,100.5 + 75.9 = 1,176.4 s | 2,593 MiB | 31.8 → 20.6 (peaks of 38) |
| `a918ddca` (last full check) | 9,281 | 586.73 s | 585.31 s | 1,111.3 + 74.5 = 1,185.8 s | 2,672 MiB | 19.4 → 41.6 (45 near the end) |

Both runs exited 0, with Ruff clean and every collected test passing. In the
first run, the 40 slowest phases are the same tests as in run 2, each about twice
as slow: the archive hash test took 93.8 s against 48.7 s, and the ranking-corpus
test 77.2 s against 25.2 s. That run measured load on the shared runner, not new
expensive tests. Main grew from 8,667 to 9,279 tests between runs 1-4 and this
merge. After the last full check, the branch changed only this file and merged
main `ec8a5a79` (T-1515: `src/search/rank.py` and its own tests). After that
merge, Ruff passed, and 311 focused tests passed through the distributed
scheduler: the five changed test files, T-1515's tests and several listed
modules.

**Outcome against the 400 s target.** On this runner, the branch's full check is
within 400 s at moderate load: run 2 took 230 s at load about 10. At loads of
about 30-45 it took 402-587 s (run 4 and both acceptance runs), which is close
to the hub's 600 s limit. The changes here remove repeated fixture work and
average 14% less CPU across the paired runs. That does not make the check safe
under heavy load, which is still the dominant factor. The remaining costs listed
above are the next candidates. The largest are the per-lifespan full GC collection
in `settle_long_lived` and the 2.7 MB fixture responses, both in `src/`.

The accepted hub bound was amended to **480 s**. Submission S-1608, head
`7146fd89`, passed the hub check in **451 s**, as confirmed by review T-1667
(agflow #6641). The hub load was not recorded. This submitted-head result is
separate from the revision- and load-labelled local measurements above; it does
not establish a controlled wall-time improvement or a 400 s heavy-load bound.

### Before: 40 slowest test phases (run 1, main files)

```text
71.56s call     tests/test_evidence_gzip_portability.py::test_original_complete_pair_retains_exact_historical_hashes
59.88s call     tests/test_ranking_properties.py::test_all_corpus_and_seeded_random_queries_have_four_honest_cards
20.33s setup    tests/test_negation_punctuation_retention.py::test_a1_complete_retained_official_evaluations_and_source_controls
17.25s call     tests/test_optical_range_review_retention.py::test_a1_offline_export_replays_all_corrected_bodies_and_official_metrics
17.21s call     tests/test_optical_evidence_retention.py::test_original_capture_is_complete_and_byte_exact
16.50s call     tests/test_genuine_site_evidence.py::test_committed_archive_restores_original_pages_and_real_parser
10.66s call     tests/test_eval.py::test_real_fixture_cli_twice_with_route_timings_and_report_roundtrip
10.55s call     tests/test_suggest_category_ranking.py::test_a2_fixture_query_and_product_groups_match_pre_leaf_main
9.47s call     tests/test_bench_provenance.py::test_a2_isolated_semantic_dependency_changes
5.62s call     tests/test_deployed_api_root_audit.py::test_a1_external_api_assets_and_sourced_aliases_match_checkout_control
5.12s call     tests/test_install_node_requirement.py::test_install_succeeds_with_node_and_openssl
5.03s call     tests/test_deployed_api_root_audit.py::test_a2_same_root_fixture_fallback_is_labelled_and_smoke_exits
4.40s call     tests/test_capacity_evidence.py::test_a1_genuine_sample_capacity_ranges_preserve_all_previous_verdicts
4.06s call     tests/test_agent_loop.py::test_a2_provider_sleeping_past_the_budget_still_returns_in_time[slow1]
3.93s call     tests/test_export_quantity_conditions.py::test_a1_genuine_cli_quantity_terms_and_complete_payload
3.88s setup    tests/test_fast_catalogue_load.py::test_a1_load_products_is_twice_as_fast_as_public_from_dict_at_catalogue_scale
3.53s call     tests/test_recommend_alternative_terms.py::test_a3_review_pair_reconstructs_both_complete_artifacts
3.47s call     tests/test_agent_loop.py::test_a2_provider_sleeping_past_the_budget_still_returns_in_time[slow0]
3.27s call     tests/test_audit_report_oracle.py::test_a1_a2_comparison_cli_valid_and_rehashed_denominator_error_preserve_inputs
3.22s call     tests/test_documentation.py::test_pitch_queries_through_real_http
3.21s call     tests/test_bench_provenance.py::test_a2_json_only_and_absent_optional_knowledge
3.15s call     tests/test_agent_loop.py::test_cached_answers_are_counted_once_and_cost_nothing
3.12s call     tests/test_heap_settle.py::test_a3_probe_detects_frozen_or_cached_retention
3.12s call     tests/test_agent_llm.py::test_overdue_streams_release_the_whole_http_budget[False]
3.11s call     tests/test_agent_llm.py::test_overdue_streams_release_the_whole_http_budget[True]
3.09s call     tests/test_build.py::test_a3_failed_first_publication_can_be_retried
3.03s call     tests/test_bench_provenance.py::test_a1_built_fixture_cli_hashes_and_samples
3.02s setup    tests/test_api_concurrent_isolation.py::test_a1_overlapping_searches_retain_serial_identity_and_sku[version-year]
3.01s call     tests/test_agent_llm.py::test_stalled_dns_obeys_public_deadline[True]
3.01s call     tests/test_agent_llm.py::test_stalled_dns_obeys_public_deadline[False]
2.94s call     tests/test_recommend_observation_dates.py::test_real_search_preserves_catalogue_observations[Adobe Acrobat Standard-group:437]
2.92s setup    tests/test_api_concurrent_isolation.py::test_a1_overlapping_searches_retain_serial_identity_and_sku[edition-term]
2.85s call     tests/test_deployed_api_root_audit.py::test_a2_missing_asset_returns_404_without_cwd_substitution[index.html-/]
2.78s call     tests/test_deployed_api_root_audit.py::test_a2_missing_asset_returns_404_without_cwd_substitution[app.js-/app.js]
2.78s setup    tests/test_api_concurrent_isolation.py::test_a1_overlapping_searches_retain_serial_identity_and_sku[absent-plan]
2.73s call     tests/test_deployed_api_root_audit.py::test_a2_missing_asset_returns_404_without_cwd_substitution[style.css-/style.css]
2.72s setup    tests/test_family_diversity_audit.py::test_a1_sixteen_actual_top4_responses_join_original_xml
2.69s call     tests/test_export_session.py::test_a2_bad_sqlite_and_mismatched_catalogue_fail
2.67s setup    tests/test_family_diversity_audit.py::test_a1_laptop_distinctness_has_explicit_source_series
2.63s call     tests/test_suggest_categories.py::test_a2_fixture_benchmark_rejects_one_slow_query
```

### After: 40 slowest test phases (run 2, branch)

```text
48.74s call     tests/test_evidence_gzip_portability.py::test_original_complete_pair_retains_exact_historical_hashes
25.20s call     tests/test_ranking_properties.py::test_all_corpus_and_seeded_random_queries_have_four_honest_cards
9.36s setup    tests/test_negation_punctuation_retention.py::test_a1_complete_retained_official_evaluations_and_source_controls
8.10s call     tests/test_optical_range_review_retention.py::test_a1_offline_export_replays_all_corrected_bodies_and_official_metrics
8.05s call     tests/test_optical_evidence_retention.py::test_original_capture_is_complete_and_byte_exact
7.47s call     tests/test_suggest_category_ranking.py::test_a2_fixture_query_and_product_groups_match_pre_leaf_main
6.98s call     tests/test_genuine_site_evidence.py::test_committed_archive_restores_original_pages_and_real_parser
5.73s call     tests/test_eval.py::test_real_fixture_cli_twice_with_route_timings_and_report_roundtrip
4.96s call     tests/test_install_node_requirement.py::test_install_succeeds_with_node_and_openssl
4.49s call     tests/test_deployed_api_root_audit.py::test_a1_external_api_assets_and_sourced_aliases_match_checkout_control
4.32s call     tests/test_bench_provenance.py::test_a2_isolated_semantic_dependency_changes
4.30s call     tests/test_deployed_api_root_audit.py::test_a2_same_root_fixture_fallback_is_labelled_and_smoke_exits
3.49s call     tests/test_agent_loop.py::test_a2_provider_sleeping_past_the_budget_still_returns_in_time[slow1]
3.34s call     tests/test_agent_loop.py::test_a2_provider_sleeping_past_the_budget_still_returns_in_time[slow0]
3.12s call     tests/test_agent_llm.py::test_overdue_streams_release_the_whole_http_budget[True]
3.10s call     tests/test_agent_llm.py::test_overdue_streams_release_the_whole_http_budget[False]
3.01s call     tests/test_agent_llm.py::test_stalled_dns_obeys_public_deadline[True]
3.01s call     tests/test_agent_llm.py::test_stalled_dns_obeys_public_deadline[False]
2.64s call     tests/test_recommend_alternative_terms.py::test_a3_review_pair_reconstructs_both_complete_artifacts
2.53s call     tests/test_suggest_categories.py::test_a2_fixture_benchmark_rejects_one_slow_query
2.51s call     tests/test_skeleton.py::test_check_script_detects_failures_in_temporary_project[def test_probe():\n    assert 3 * 7 == 21\n-0-1 passed]
2.39s call     tests/test_export_quantity_conditions.py::test_a1_genuine_cli_quantity_terms_and_complete_payload
2.33s setup    tests/test_fast_catalogue_load.py::test_a1_load_products_is_twice_as_fast_as_public_from_dict_at_catalogue_scale
2.32s call     tests/test_deployed_api_root_audit.py::test_a2_missing_asset_returns_404_without_cwd_substitution[app.js-/app.js]
2.31s call     tests/test_deployed_api_root_audit.py::test_a2_missing_asset_returns_404_without_cwd_substitution[index.html-/]
2.17s call     tests/test_deployed_api_root_audit.py::test_a2_missing_asset_returns_404_without_cwd_substitution[style.css-/style.css]
2.17s call     tests/test_heap_settle.py::test_a3_probe_detects_frozen_or_cached_retention
2.14s call     tests/test_capacity_evidence.py::test_a1_genuine_sample_capacity_ranges_preserve_all_previous_verdicts
1.93s call     tests/test_documentation.py::test_pitch_queries_through_real_http
1.79s setup    tests/test_family_diversity_audit.py::test_a1_sixteen_actual_top4_responses_join_original_xml
1.78s call     tests/test_web.py::test_actual_api_and_assets_use_project_root_from_unrelated_cwd
1.76s setup    tests/test_suggest_categories.py::test_a1_printers_http_prefix_layout_typo_and_first_letter[\u041f\u0440\u0438\u043d\u0442\u0435\u0440\u044b \u0438 \u041c\u0424]
1.61s call     tests/test_independent_fetch_publication.py::test_a1_a2_public_fetch_preserves_inputs[partial-sigterm-143-None]
1.51s call     tests/test_api_concurrent_isolation.py::test_a1_overlapping_searches_retain_serial_identity_and_sku[edition-term]
1.50s call     tests/test_recommend_observation_dates.py::test_real_search_preserves_catalogue_observations[Adobe Acrobat Standard-group:437]
1.49s call     tests/test_export_session.py::test_a2_bad_sqlite_and_mismatched_catalogue_fail
1.48s call     tests/test_eval.py::test_route_latency_uses_real_index_lifespan_not_injected_memory_mode
1.46s call     tests/test_project_root_boundaries.py::test_a2_explicit_index_bypasses_invalid_default_root[True-bench]
1.46s setup    tests/test_deployed_api_root_audit.py::test_a1_external_api_assets_and_sourced_aliases_match_checkout_control
1.44s call     tests/test_heap_settle.py::test_a3_two_lifespans_free_app_and_snapshot_in_a_subprocess
```

# T-1713: remove the remaining measured duplicate module setup

Main `654a45c` hit the R-1002 check's 600 s limit at 98%, without a reported
assertion failure. This is accumulated check cost under contention, rather than
evidence that T-1702's product fix must be reverted. T-1669's cancelled work
identified additional module fixtures built on multiple workers; none of those
groups had reached main. This change extends the existing scheduler list by
49 measured modules, from 33 to 82. It changes no product code, existing test body,
fixture scope, check command, archive verification or worker count.

## Method and scope

Measurements here are from **R-1002**, macOS 26.3.1 arm64, 12 CPUs, Python
3.14.7, pytest 9.2.0 and xdist 3.8.0. They are separate from T-1669's R-1001
history and the older measurements above.

A full baseline had collected 9,684 tests when the owner's load-control rule
(agflow #6981) arrived. It was interrupted with exit 130 at about 18%; it is
neither timing nor acceptance evidence. Following that rule, subsequent local
comparisons run only the 49 affected modules; the sole final full check is
reserved for the completed branch immediately before submission.

The focused command is `bash scripts/check.sh --durations=0 -p check_profile`
followed by the 49 paths named in the table below. The measurement-only plugin
lives outside the tracked tree, under `.git/t1713/`. For the before run it
restores main `654a45c`'s 33-path `SHARED_SETUP_MODULES` through pytest's plugin
configuration hook, without editing repository files. For the after run it
leaves the branch's scheduler untouched. Both runs collect the same 2,479
tests. Around each module fixture setup it records bound references to
`time.process_time` and `time.monotonic`, its module, fixture name and worker.
Thus fixture CPU excludes waited-for subprocess CPU and teardown. The wrapper
records wall time, whole-tree user/system CPU via `RUSAGE_CHILDREN`, largest
single-process RSS, and five-second load samples.

The added integration regression in `tests/test_check_parallelism.py` invokes
the real `bash scripts/check.sh` in a temporary project, with all 49 module
paths and 200 synthetic cases. Exclusive file creation detects duplicate
fixture setup or duplicate cases; exact filename sets detect omissions. It
checks both values of a parametrized module fixture, one worker per module,
and use of all three workers. The pre-existing scheduler controls remain intact.

## Focused results

Both runs passed all **2,479 tests**, with no skips or deselections. Mean load
was similar, 22.99 before and 23.50 after. Total tree CPU fell **13.2%**, from
431.94 to 375.06 s; wall time fell only **2.3%**, from 225.56 to 220.42 s.
Whole-module scheduling can leave a longer final unit in this focused subset,
so the CPU reduction is the stronger result. These are not full-suite timings
or a guarantee against arbitrary runner contention.

| Run | Wall | Tree CPU, user + system | Largest process RSS | Load start → end; mean [min, max] |
| --- | ---: | ---: | ---: | --- |
| Main scheduler, 33 groups | 225.56 s | 410.87 + 21.08 = 431.94 s | 491.5 MiB | 22.04 → 22.51; 22.99 [19.69, 27.20] |
| Branch scheduler, 82 groups | 220.42 s | 355.72 + 19.33 = 375.06 s | 556.3 MiB | 20.96 → 25.88; 23.50 [20.53, 28.28] |

Across the affected modules, module fixture builds fell **188 → 64**, and their
setup CPU fell **68.98 → 23.86 s** (45.12 s saved). A build counts one fixture
instance, including each parameter value; modules with multiple fixtures still
have multiple builds. Each after-run fixture instance runs on one worker.
The table records the measured saving for every newly grouped module; small
CPU deltas include load and GC noise, while build counts establish reuse.

| Module (`tests/test_…py`) | Fixture builds before → after | Setup CPU before → after | CPU saved |
| --- | ---: | ---: | ---: |
| agent_absent_product_alternatives | 6 → 2 | 0.61 → 0.26 s | 0.35 s |
| agent_absent_product_server_regression | 3 → 1 | 0.81 → 0.20 s | 0.62 s |
| agent_bundle | 3 → 1 | 0.70 → 0.16 s | 0.53 s |
| agent_clarify | 3 → 1 | 0.81 → 0.24 s | 0.57 s |
| agent_evaluate | 6 → 2 | 1.67 → 0.61 s | 1.06 s |
| agent_parse | 3 → 1 | 0.76 → 0.28 s | 0.47 s |
| agent_parse_cache_identity | 3 → 1 | 0.67 → 0.26 s | 0.41 s |
| agent_parse_prompt | 3 → 1 | 0.73 → 0.27 s | 0.46 s |
| agent_parse_rules_intent | 3 → 1 | 1.04 → 0.32 s | 0.73 s |
| agent_profiles | 3 → 1 | 0.73 → 0.26 s | 0.46 s |
| agent_routes | 3 → 1 | 0.81 → 0.23 s | 0.58 s |
| agent_tools | 3 → 1 | 0.65 → 0.19 s | 0.46 s |
| agent_verify | 6 → 2 | 0.76 → 0.24 s | 0.52 s |
| agent_verify_kind | 3 → 1 | 0.95 → 0.28 s | 0.66 s |
| analytics_readability | 3 → 1 | 1.48 → 0.60 s | 0.89 s |
| api_concurrent_isolation | 3 → 1 | 2.72 → 1.04 s | 1.68 s |
| api_corrupt_fts_startup | 3 → 1 | 0.37 → 0.12 s | 0.24 s |
| api_site_default | 3 → 1 | 2.22 → 0.61 s | 1.61 s |
| audit_request_values | 3 → 1 | 1.70 → 0.40 s | 1.30 s |
| b2b_category_intents | 9 → 3 | 6.76 → 2.24 s | 4.52 s |
| base_software_sku_selection | 3 → 1 | 2.75 → 0.80 s | 1.96 s |
| bundle_declined_roles | 3 → 1 | 0.55 → 0.28 s | 0.27 s |
| business_agent_routes | 3 → 1 | 1.40 → 0.30 s | 1.10 s |
| context | 3 → 1 | 0.96 → 0.37 s | 0.60 s |
| event_lf_framing | 3 → 1 | 0.85 → 0.30 s | 0.55 s |
| events | 3 → 1 | 0.73 → 0.66 s | 0.07 s |
| exact_sku_lookup | 3 → 1 | 0.68 → 0.23 s | 0.45 s |
| export_session | 3 → 1 | 1.81 → 0.63 s | 1.19 s |
| hardware_family_diversity | 3 → 1 | 3.16 → 1.03 s | 2.13 s |
| identity_permutation_boundaries | 3 → 1 | 0.52 → 0.29 s | 0.23 s |
| known_query_regressions | 12 → 4 | 6.22 → 2.19 s | 4.04 s |
| model_boundary_audit | 3 → 1 | 0.68 → 0.24 s | 0.44 s |
| office_application_year_identity | 6 → 2 | 1.66 → 0.38 s | 1.29 s |
| price_availability_priority_audit | 6 → 2 | 0.76 → 0.21 s | 0.54 s |
| qualified_brand_typo | 3 → 1 | 0.74 → 0.33 s | 0.41 s |
| replay_name_sample | 3 → 1 | 1.82 → 0.56 s | 1.25 s |
| router_intent | 8 → 3 | 3.57 → 1.43 s | 2.14 s |
| sku_constraint_audit | 4 → 2 | 0.55 → 0.31 s | 0.24 s |
| suggest | 2 → 1 | 0.51 → 0.34 s | 0.17 s |
| suggest_generic_scope | 6 → 2 | 3.81 → 1.35 s | 2.46 s |
| suggest_plan_identity | 3 → 1 | 0.55 → 0.29 s | 0.26 s |
| transliterated_product_specificity | 6 → 2 | 0.86 → 0.28 s | 0.59 s |
| understand_layout_punctuation | 3 → 1 | 0.67 → 0.29 s | 0.38 s |
| understand_named_server_products | 3 → 1 | 0.93 → 0.17 s | 0.76 s |
| understand_plan_identity | 3 → 1 | 0.87 → 0.28 s | 0.59 s |
| understand_switch_identity | 3 → 1 | 1.17 → 0.23 s | 0.95 s |
| unresolved_negative_identity | 3 → 1 | 2.06 → 0.66 s | 1.40 s |
| variant_discount_selection | 3 → 1 | 0.61 → 0.29 s | 0.32 s |
| web | 3 → 1 | 0.56 → 0.33 s | 0.23 s |

`uv run --offline --no-sync pytest -q -n 0 tests/test_check_parallelism.py`
passed **10 tests in 5.54 s**, including the 200-case integration control. An
AST comparison against main confirms all 16 existing functions/classes and
their decorators in that file are identical; only one test was added. No test
function, parameter or assertion was removed, and no skip, xfail or slow-only
marker was added. The focused before/after pass counts are identical.

## Final full check and test integrity

With origin/main `654a45c` merged, the single final, uninstrumented
`bash scripts/check.sh` at head `747fb57` exited **0**: Ruff passed and
**9,685 tests passed**, with three warnings, in **478.09 s pytest time**
(**479.04 s total wall time**). This is 120.96 s below R-1002's 600 s limit.
Whole-tree CPU was 1,235.77 user + 88.50 system = **1,324.27 s**; largest
single-process RSS was **2,649.7 MiB**. Load was 12.53 → 13.70, mean 16.28,
range 12.53–23.15. This demonstrates a passing full run at the recorded load,
not an arbitrary heavy-load guarantee. No second full check was started after
the owner's one-check rule. After this run, only this documentation was updated.

| Check scope | Main | Branch | Difference |
| --- | ---: | ---: | --- |
| Full collection at `654a45c` | 9,684 collected before interruption | 9,685 passed in final run | One added scheduler integration test |
| Identical affected modules | 2,479 passed | 2,479 passed | None |

The final diff against the merged main touches only `tests/conftest.py`
(49 additions to the measured module list and its comment),
`tests/test_check_parallelism.py` (one added test and its module list), and this
document. Existing assertions, parametrization, fixture implementations, archive
bytes and product code are unchanged. The complete check executed every
collected test; none was skipped, deselected, xfailed or removed.
