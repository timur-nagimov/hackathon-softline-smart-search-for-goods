# T-1622 demo audit

Started from clean main `49c03e6`, with the repository's documented install,
fixture build and `bash scripts/demo.sh --smoke`. Full-feed acquisition uses
`scripts/fetch_data.sh`; the expected SHA-256 comes from `docs/data-handoff.md`.
Raw data and browser binaries remain ignored under `data/`.

The browser driver invokes the real `scripts/demo.sh` on a temporary loopback
port and terminates/reaps the process group in `finally`. External images are
blocked. JPEG captures include every reached screen, keyboard interaction,
licence change, live suggestion, same-query site toggle, mobile and failure state.
All queries are deliberately authored QA inputs. `audit-events.jsonl` is explicitly
mock data, never observed customer demand. No live LLM calls or new site acquisition.

Commands (run from checkout root):

```bash
bash scripts/install.sh
uv run --offline --no-sync python -m search.build tests/fixtures/feed_sample.xml
bash scripts/demo.sh --smoke
PLAYWRIGHT_BROWSERS_PATH="$PWD/data/browser" uv run --no-sync --with playwright==1.65.2 playwright install chromium --only-shell
uv run --offline --no-sync --with playwright==1.65.2 python docs/qa/2026-11-27-1326/capture_walk.py fixture
uv run --offline --no-sync python docs/qa/2026-11-27-1326/exercise_agent.py --fixture
bash scripts/fetch_data.sh
uv run --offline --no-sync python -m search.build data/feed.xml
uv run --offline --no-sync --with playwright==1.65.2 python docs/qa/2026-11-27-1326/capture_walk.py full
bash scripts/check.sh
```

The walk derives from the previous audit's committed driver, with new freeform
inputs, synthetic context HTTP cases and business-report route probes. `prepare.py`
records the derivation; do not rerun it over the extended driver.

The first full browser attempt completed all 97 search flows and 121 screenshots,
then timed out trying to screenshot a raw JSON API response containing every
sibling SKU. This is a QA-harness failure, not the shop UI. Its log and projected
observations are retained as `walk-full-first-attempt.log` and
`full-first-attempt-observations.json`; the child was reaped and its port refused.
The final walk removes that unnecessary raw-JSON navigation. Context and audience
evidence retains selected-SKU/profile fields and omits unrelated sibling variants.
The completed rerun replaces the first attempt's numbered full screenshots;
the first attempt's screenshot hashes are historical and not a second manifest
for the final files.

The independent [buyer eligibility finding](audience-finding.md) is the new defect.

Final main merge: `5788f9c` (merge commit recorded in the ledger). It includes
T-1582 Office alternative filtering, T-1419 suggestion price precision, T-1420
decimal savings, and T-1602 warmed catalogue-load tests. The full walk/evaluation
remain pinned to their original revisions; `capture_post_merge.py` starts the real
demo again to check the changed Office and suggestion flows, plus explicit
commercial-organisation and ООО requests. The final unfiltered check is
`check-final.log`.

`reports.sh` successfully generated the evaluation, normal and mock-event analytics,
business report and warm benchmark. Missing event files and invalid indexes now
correctly exit 2 with a diagnostic and produce no HTML. The report capture driver
records these absent files instead of trying to navigate to them; 20 actual report
screens were captured, with no page exceptions or horizontal overflow. The
published older analytics page still lacks its business section (T-1156).

Current warm benchmark p95: suggest 14.998 ms, search 882.432 ms. The broader
evaluator measured suggest 52.163 ms, engine search 5116.586 ms and HTTP search
3769.597 ms. Loading, imports and first calls are excluded; all GC pauses remain
included. These are loaded shared-runner measurements, not an isolated-capacity
claim or a reason to retune frozen data.

Completed evidence: 317 screenshots (125 fixture, 125 full, 47 post-merge, 20 reports),
218 search flows, plus API edge/profile observations. All three managed demo
processes were reaped and their ports refused connections. `verify_artifacts.py`
checks every final screenshot hash, the 114-row ledger and the independently pinned
feed hash. The first interrupted walk's old hashes are explicitly excluded.

Final unfiltered `bash scripts/check.sh` on main `5788f9c` merged into this branch:
Ruff clean, **8478 passed**, 3 upstream deprecation warnings, **617.30 seconds**,
exit 0. Initial pre-merge unfiltered run: 8394 passed in 751.38 seconds. No tests
were skipped, weakened or added by this audit. Only `docs/STATUS.md` and this QA
folder differ from the merged main revision.

S-1568 was refused solely because the hub's full check reached its 600-second
timeout near 96%, with no assertion failure. Per standing rules #5996/#5975,
the one retry merges main `7f5f435`, runs focused acceptance/changed-flow checks,
and does **not** rerun the local full suite. Focused command:

```bash
uv run --offline --no-sync pytest -q tests/test_web_long_query.py tests/test_web_long_token_wrap.py tests/test_agent_loop.py tests/test_documentation.py tests/test_official_queries.py tests/test_api.py tests/test_site_baseline_default.py tests/test_suggestion_price_labels.py tests/test_office_alternatives.py
uv run --offline --no-sync --with playwright==1.65.2 python docs/qa/2026-11-27-1326/capture_retry.py
```

Focused result: **234 passed**, one upstream deprecation warning, **70.11s**.
The retry walk tests the fixed long-token layout and paste editing through the
real demo and DOM paste event, and rechecks the explicit commercial-buyer query.
It retains a separate `retry-` manifest; previous measurements and screenshots
keep their original revisions. T-1457's loop is now merged as a library; `/agent`
is still unregistered. A second timeout requires blocking on T-1530.

Retry result (historical, main 7f5f435): 36 additional screenshots / 16 search flows, no page exceptions,
no horizontal overflow, server reaped and port refused. The paste probe retained
`HEAD` and `tail` around 992 inserted characters, total 1000, with a trimming
notice. All **353** final screenshot hashes now verify. The ledger has **114 rows:
66 working, 28 broken, 20 missing**. The refreshed retry task board still has no
owner for academic/commercial buyer eligibility; that remains the sole DEFECT.

## Attempt a4: final main 4a01052

S-1577 also timed out in the hub queue; attempts a2/a3 were lost. Attempt a4 merged
the late a1/a2 refs and main 4a01052 (T-1436, T-1603, T-1615, T-1625, T-1585,
T-1604, T-1633, T-1639; see `merged-after-retry.txt`). Because T-1436 rewrites
query understanding, a4 re-ran **everything** on the merged revision instead of a
focused recheck:

```bash
bash scripts/fetch_data.sh            # SHA 27eaec9e…cb148, matches docs/data-handoff.md
uv run --offline --no-sync python -m search.build data/feed.xml
PLAYWRIGHT_BROWSERS_PATH="$PWD/data/browser" uv run --no-sync --with playwright==1.65.2 playwright install chromium --only-shell
bash docs/qa/2026-11-27-1326/final_reports.sh
uv run --offline --no-sync --with playwright==1.65.2 python docs/qa/2026-11-27-1326/capture_final.py
uv run --offline --no-sync python docs/qa/2026-11-27-1326/probe_final.py
uv run --offline --no-sync --with playwright==1.65.2 python docs/qa/2026-11-27-1326/capture_defects.py
uv run --offline --no-sync --with playwright==1.65.2 python docs/qa/2026-11-27-1326/capture_final_reports.py
uv run --offline --no-sync python docs/qa/2026-11-27-1326/verify_artifacts.py
bash scripts/check.sh
```

- Build: 12,538 products / 136,040 SKUs, 38.261 s, peak RSS 1.616 GB.
- `capture_final.py` repeats the complete earlier full walk (every screen: landing,
  mobile, keyboard, agent link, empty input, all query groups, licence change, site
  toggle, suggestions, category click, long tokens, transport failures, context API,
  paste, HTTP edges) and adds exclusion, router, year, platform and buyer probes:
  145 screens, 113 flows, no page exceptions, no horizontal overflow, server reaped.
  `final-vs-full-flows.txt` marks the 19 flows whose top four changed against E3.
- The walk records no JSON for task-intent responses (it did not before either);
  `probe_final.py` reads them over HTTP from the real demo, plus 17 suggestion prefixes.
- `capture_defects.py` adds 10 screens of the new findings.
- Reports: v1/test Hit@1 0.976048, challenge intent 0.885714, suggest p95 37.991 ms
  (bench) / 12.620 ms (evaluator), search p95 1561.796 ms (bench) / 2086.654 ms
  (evaluator) / 2562.560 ms (HTTP). Load average was 20–31 on this shared host, so
  these latencies are loaded-host values. 20 report screens, no page errors.
- `verify_artifacts.py` now checks all **560** screenshot hashes (fixture, full,
  post-merge, retry, final, defects, agent-merge, preview-agent, regress, regress-t1515, both report sets),
  the ledger (**114 rows: 67 working, 27 broken, 20 missing**) and the pinned feed hash.
- `update_status.py` reproduces the ledger only up to E16; the E17–E19 rows were
  edited by hand from the observations above.

Main then moved to **e1a6b24** (T-1458 agent page and router, T-1468 replay CLI,
T-1545, T-1640, T-1646). Only agent modules, `web/agent/` and the new script changed,
so the served rules path is the one walked above. Checks on the merged branch:

```bash
bash scripts/demo.sh --smoke                                   # smoke-a4.log
uv run --offline --no-sync --with playwright==1.65.2 python docs/qa/2026-11-27-1326/capture_agent_merge.py
bash docs/qa/2026-11-27-1326/agent_cli.sh                      # agent-cli.log
uv run --offline --no-sync --with playwright==1.65.2 python docs/qa/2026-11-27-1326/preview_agent.py
```

- The real demo serves no `/agent` route (all 404) and the landing link
  «Агентский подбор» opens a 404: nothing mounts the router yet (T-1638).
- The replay CLI's dry-run works; replay without recordings exits 1 with a clear
  Russian list of unrecorded queries (recordings are T-1647).
- `preview_agent.py` mounts the router in a QA-only server exactly as
  `tests/test_agent_routes.py` does, without a key, to preview the page a jury
  will see after T-1638: 19 screens, 14 runs, no page errors or overflow.

The canonical check with e1a6b24 merged passed: Ruff clean, **9245 passed**, 3
upstream deprecation warnings, 576.92 s, exit 0 (`check-a4.log`).

Main then merged **T-1462** (f92f109, `understand.py`). `regress_t1462.py` replays all
100 walked smart-mode queries through the real demo and diffs the top four against
the final walk: only «макс патрол epp» changed, now MaxPatrol Endpoint Protection
Platform first (`regress-01.jpg`). `probe_final.py t1462-probe` re-probes every
defect query and suggestion prefix on that merge (`t1462-probes.json`): all still
reproduce. The check repeated on that merge passed: Ruff clean, **9279 passed**,
3 upstream deprecation warnings, 585.19 s, exit 0 (`check-a4-final.log`).

Main then merged **T-1515** (ec8a5a7, `rank.py` base-SKU preference).
`regress_t1462.py regress-t1515 sku` replays the same 100 queries comparing selected
SKUs too (`regress-t1515-observations.json`, 9 screens): product line-ups unchanged;
AnyDesk now defaults to its base licence, while KSOS keeps a Cross-grade, Сканер-ВС
moves to an upgrade and TeamViewer to the ServiceCamp add-on (new DEFECT). The check
on this last merge passed: Ruff clean, **9337 passed**, 3 upstream deprecation
warnings, 473.25 s, exit 0 (`check-a4-t1515.log`). Main then merged T-1628 (13654d2:
tests/ and docs/check-performance.md only, no served code); the check on that merge
passed: Ruff clean, **9339 passed**, 3 upstream deprecation warnings, 488.67 s, exit 0
(`check-a4-t1628.log`).

New uncovered defects on 4a01052–ec8a5a7 (details and steps in `docs/STATUS.md`): buyer
eligibility (still), cross-grade/upgrade default SKUs, suggestions missing in-name words and a false layout fix for
«бэк», two products joined by «и», raw «None»/English text in reports, wrong plurals
and an empty «ready» result on the agent page, and a bare «кроме» returning chairs
marked relevant.
