# Main check recovery: T-1737

This operational record distinguishes an executor timeout from an assertion
failure. Only this document is owned by T-1737. Product code, tests, fixtures,
evaluation data, dependencies and check configuration remain unchanged.

## Retained executor provenance

Read-only inspection of the R-1002 runner journal at
`/Users/mikemoiseev/.agflow/runner/runner.db` used SQLite URI `mode=ro`.
The journal's outer `ok: true` means the command was handled; the nested
`check.status` is the actual check outcome.

| Run | Exact SHA | Check result |
| --- | --- | --- |
| T-1683 submission S-1695, command `2-R-1002-3260` | `fc5c78c6a20a7e7575873aa2d0d14d2f456addc6` | Passed; 10,029 tests, 3 warnings, pytest 393.54 s; check 394.319 s |
| Previous main, command `2-R-1002-3287` | `e9b7873cf14dbad9bf87a1c818bad3ddf86dee02` | Passed; 10,112 tests, 3 warnings, pytest 572.49 s; check 574.574 s |
| Reported main failure, command `2-R-1002-3328` | `e8375580a4817621989d03a21b5967f4902d181b` | Failed; timeout at 600.039 s; retained tail reaches 70% |

The failed main command started at `2026-11-28T00:02:15.920Z` and finished
at `00:12:32.856Z`; these journal timestamps include preparation around the
600.039-second check. Its retained tail ends with:

```text
........................................................................ [ 70%]
..................................
The check timed out after 10 min.
```

There is no assertion failure or traceback in that tail. The incomplete tail
does not prove that every test would pass. It also does not identify a product
regression or justify changing tests or the check command.

The submitted T-1683 tree is `6e7156c25440120c915833aecdc77efbf3bb4e83`;
merged main's tree is `51dd7b5d1a7f6962bf9d6565b0adab6361db1637`.
`git diff --stat fc5c78c6..e837558` shows nine files, 1,280 insertions and
15 deletions from T-1681 buyer eligibility integration: the helper and ranker,
its documentation, and six test files. Consequently, the submitted T-1683
green result is not verification of merged main.

## Controlled current-main verification

At initial inspection HEAD and `origin/main` both resolve to the exact reported
main SHA above. `git merge origin/main` reports already up to date. The worktree
was clean before this document was added.

Lead message #7501 reopened memory admission and gave this P0 check priority,
subject to immediately measuring aggregate runner process-tree RSS and fitting
the new job's expected peak within the owner's 8,000,000,000-byte budget.
At `2026-11-28T00:26:08Z`, the measured baseline was approximately
3,247,472,640 bytes, with T-1558's existing runner check still active. The first
sampler conservatively included its own tiny wrapper because its command text
matched the runner root string; subsequent measurements use the actual runner
PID and recursive descendants. Load averages were 10.015 / 13.955 / 20.859.

No local replacement check was started: a new runner-owned main check appeared
while admission was being assessed. Lead #7516 explicitly directed T-1737 to
use this existing authoritative unchanged-current-main check and avoid a local
duplicate. Historical largest-single-process RSS was not used as a substitute
for aggregate memory admission.

| Field | Observed value |
| --- | --- |
| Runner command | `2-R-1002-3385`, `check_main`, terminal state `done` |
| Exact checked main SHA | `7d225baad6b8e57e0787b940e0943d1614023774` |
| Exact checked tree | `37327f6dcb5f55836d4018ac65777e8de59281ff` |
| Command | `bash scripts/check.sh` (unfiltered, unchanged) |
| Result | `check.status: passed`; successful exit (the journal does not retain a separate numeric exit field) |
| Tests | **10,131 passed, 3 warnings**, pytest **400.30 s**; no skipped/deselected/failed category reported |
| Total check duration | **402.272 s**, 197.728 s below the 600 s executor limit |
| Journal start / finish | `2026-11-28T00:27:06.841Z` / `2026-11-28T00:34:04.190Z` |
| Workspace | `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/main-check` |
| Toolchain observed in prepared worker environment | uv 0.13.10, Python 3.14.7, Node 24.8.0, OpenSSL 4.0.3 |

The journal interval includes preparation, so it is longer than the recorded
check duration. The main-check worktree was clean during verification. No
tracked edits were made while this check was active. The canonical script runs
offline/no-sync Ruff followed by three-worker pytest with its existing grouped
scheduler; no flags, plugins, environment overrides or test filters were added
by this task.

This exact main includes T-1736 after the original e837558 timeout:
`git diff --stat e837558..7d225baa` shows only `src/search/suggest.py`,
`tests/test_suggest_layout_inner_words.py` and
`docs/suggest-layout-inner-words.md` (209 insertions, 1 deletion). The passing
run verifies that newer tree; it is not an unchanged-e837558 rerun.

## Memory and load observations

A passive observer sampled `ps` every two seconds, summing RSS (KiB × 1,024)
over recursive descendants of runner PID 58976 and, separately, check PID
29555. Each PID is counted once per tree. RSS can count shared pages in more
than one process, and sampling can miss short spikes.

The **169 samples** cover **00:28:18.897865–00:34:05.361857 UTC**. Observation
began after check startup: these are **partial-interval sampled peaks**, not
full-lifetime peaks or a guaranteed upper bound for a future check. The initial
message's approximate 00:28:10 start is superseded by the timestamp in the first
retained sample.

| Measurement | Bytes / value |
| --- | ---: |
| Sampled aggregate runner-tree peak | **5,565,972,480 B** |
| Sampled main-check-tree peak | **3,913,711,616 B** |
| Samples exceeding the owner's 8,000,000,000 B runner budget | **0** |
| First sampled runner RSS / check RSS | 4,937,498,624 / 2,819,915,776 B |
| Final sampled runner RSS / check RSS | 1,414,283,264 / 0 B |
| One-minute load, first → last | 12.146 → 8.217 |
| One-minute load, mean; min–max | 12.676; 8.217–26.140 |

At the natural exit follow-up, **00:34:47.191649 UTC**, aggregate runner-tree
RSS was **1,619,460,096 B** (headroom **6,380,539,904 B**) and there were no
active check controllers. Load was 6.073 / 10.581 / 16.180. This snapshot was
sent to the lead to coordinate subsequent admission; it does not reserve that
headroom for any future job.

The task contract reports earlier aggregate RSS of 10.78 GB at 00:06 and
9.48 GB at 00:11, above the owner's 8 GB budget, with multiple independent
pytest trees. Combined with the original timeout-only tail and this admitted
current-main green result, resource contention is a plausible diagnosis. These
observations do not prove the timeout's sole cause, rule out every regression
on historical e837558, or guarantee a green check under arbitrary load. No
product repair was justified by an actual assertion failure in this task.

## Integration and acceptance

After the existing check terminated successfully, merge commit `91bf680`
integrated the exact checked main SHA into this branch. Comparing that SHA to
the branch at that checkpoint (`15b52c7`) changes only this document. In particular:

```bash
git diff --exit-code 7d225baad6b8e57e0787b940e0943d1614023774 15b52c7 -- . ':!docs/check-main-recovery-1737.md'
git diff --check
```

During the later submission wait, main advanced to T-1291 merge
`88a4c55`. That main was merged into this branch before submission. The earlier
check above does not verify T-1291's additional changes; the refreshed branch
requires the normal runner submission check, whose result is retained by agflow.
Comparing the refreshed branch to that main still changes only this document.

- **A1:** The authoritative unfiltered `bash scripts/check.sh` passed on exact
  main `7d225baa`, merged into this documentation-only branch: 10,131 passing
  tests, 400.30 s pytest time, 402.272 s executor duration. A passing submission
  check is also required for the subsequently refreshed branch.
- **A2:** T-1737 changed no test, fixture, product code, dependency or check
  configuration. No tests were removed, weakened or marked skipped. The full
  successful executor summary contains no skipped or deselected category.

No new test was added for this operational verification, as expressly allowed
by the task contract. The existing suite supplies the real-entry-point
verification; no persistent server or live LLM call was started by T-1737.

## Retained artifacts

The runner's durable read-only journal command above is the source of the
terminal result. Its log is a **4,096-byte retained tail**, not the complete
stdout; its beginning cuts through a line. This tail is reproduced below so
the terminal evidence survives worker artifact cleanup. Raw observer artifacts
were originally saved under `.git/t1737/`, but did not survive the subsequent
worker-attempt handoff and are absent from this checkout. The historical hashes
below identify the observation used here; they do not establish that the raw
files remain available. This committed record preserves the tail and reported
sampling metadata; the runner journal remains the authoritative terminal source.
The embedded tail reproduces the original 4,096 bytes and SHA-256 below when
the newline needed before the closing Markdown fence is excluded.

| Original artifact (not retained in this checkout) | SHA-256 |
| --- | --- |
| `current-main-check-tail.log` | `161111606d4304a6c7a9dc34d0663e5f8c5ea8555b22df5b61d4a291c78d5316` |
| `current-main-journal.json` | `1d6e267d221f131c44ab511eaf2ffbb96894c325dc8e78f5f04719911755b6bd` |
| `current-main-memory.jsonl` | `f3c9685e33f8005e1378206f8bbba9184d204467acffb41c407157d392fbce2c` |
| `current-main-summary.json` | `2ae3aa80c9842f851dc8697b3d01663ac976664d2dee08853a4433374eb49833` |

```text
orrected_bodies_and_official_metrics
11.05s call     tests/test_optical_evidence_retention.py::test_original_capture_is_complete_and_byte_exact
10.61s call     tests/test_eval.py::test_real_fixture_cli_twice_with_route_timings_and_report_roundtrip
9.44s call     tests/test_genuine_site_evidence.py::test_committed_archive_restores_original_pages_and_real_parser
7.68s call     tests/test_bench_provenance.py::test_a2_isolated_semantic_dependency_changes
7.53s call     tests/test_deployed_api_root_audit.py::test_a1_external_api_assets_and_sourced_aliases_match_checkout_control
6.11s call     tests/test_export_quantity_conditions.py::test_a1_genuine_cli_quantity_terms_and_complete_payload
5.35s call     tests/test_deployed_api_root_audit.py::test_a2_same_root_fixture_fallback_is_labelled_and_smoke_exits
5.22s call     tests/test_agent_deterministic_replay.py::test_a2_a_slow_recording_replays_offline_with_the_recorded_cards
4.94s call     tests/test_agent_loop.py::test_fast_path_cpu_gate_distinguishes_work_from_waiting[cpu]
4.87s call     tests/test_suggest_category_ranking.py::test_a2_fixture_query_and_product_groups_match_pre_leaf_main
4.57s call     tests/test_suggest_layout_inner_words.py::test_a3_retained_2395_input_comparison
4.38s call     tests/test_agent_evaluate.py::test_a1_a2_real_four_query_cli_outputs_metrics_and_provenance
3.89s call     tests/test_agent_evaluate.py::test_a3_final_cli_includes_main_test_challenge_and_b2b[None]
3.64s call     tests/test_agent_loop.py::test_a2_provider_sleeping_past_the_budget_still_returns_in_time[slow1]
3.61s call     tests/test_recommend_alternative_terms.py::test_a3_review_pair_reconstructs_both_complete_artifacts
3.60s call     tests/test_recommend_observation_dates.py::test_real_search_preserves_catalogue_observations[Adobe Acrobat Standard-group:437]
3.58s call     tests/test_recommend_observation_dates.py::test_real_search_preserves_catalogue_observations[Stimulsoft PDF Forms-group:378725]
3.42s call     tests/test_heap_settle.py::test_a3_probe_detects_frozen_or_cached_retention
3.42s call     tests/test_agent_loop.py::test_a2_provider_sleeping_past_the_budget_still_returns_in_time[slow0]
3.31s call     tests/test_agent_parse_prompt.py::test_recorded_future_revision_passes_committed_tree_checks
3.19s call     tests/test_recommend_observation_dates.py::test_real_search_preserves_catalogue_observations[Microsoft Office Outlook for Mac 2021-group:162269]
3.09s call     tests/test_agent_llm.py::test_overdue_streams_release_the_whole_http_budget[True]
3.08s call     tests/test_agent_llm.py::test_overdue_streams_release_the_whole_http_budget[False]
3.01s call     tests/test_agent_llm.py::test_stalled_dns_obeys_public_deadline[False]
3.01s call     tests/test_agent_llm.py::test_stalled_dns_obeys_public_deadline[True]
2.95s call     tests/test_deployed_api_root_audit.py::test_a2_missing_asset_returns_404_without_cwd_substitution[app.js-/app.js]
2.94s call     tests/test_documentation.py::test_pitch_queries_through_real_http
2.92s call     tests/test_deployed_api_root_audit.py::test_a2_missing_asset_returns_404_without_cwd_substitution[style.css-/style.css]
2.91s call     tests/test_deployed_api_root_audit.py::test_a2_missing_asset_returns_404_without_cwd_substitution[index.html-/]
2.73s setup    tests/test_fast_catalogue_load.py::test_a1_load_products_is_twice_as_fast_as_public_from_dict_at_catalogue_scale
2.73s call     tests/test_eval.py::test_route_latency_uses_real_index_lifespan_not_injected_memory_mode
2.72s call     tests/test_disjunction_queries.py::test_a2_frozen_interpretations_are_unchanged
2.71s call     tests/test_agent_evaluate.py::test_a3_final_cli_includes_main_test_challenge_and_b2b[test]
2.63s setup    tests/test_family_diversity_audit.py::test_a1_sixteen_actual_top4_responses_join_original_xml
2.60s call     tests/test_bench_provenance.py::test_a1_built_fixture_cli_hashes_and_samples
2.48s call     tests/test_heap_settle.py::test_a3_two_lifespans_free_app_and_snapshot_in_a_subprocess
================ 10131 passed, 3 warnings in 400.30s (0:06:40) =================
```
