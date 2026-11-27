# T-1689 demo audit — 2026-11-27

Normative scope: SPEC.md §§0–7. Started from clean main `56b558fe`.
The scripts here are one-shot QA tools, not production changes or added tests.
Every browser script launches `bash scripts/demo.sh` on a temporary loopback port,
uses the actual served page/API, and terminates and reaps the child in `finally`.
Observation JSON records the checked revision, screenshot SHA-256 values, browser
errors, horizontal overflow and the final closed-port check.

No live key or live LLM was used. Default-provider, replay and configured-business
walks explicitly remove inherited `SEARCH_LLM_*` settings. Replay mode is cache-only.
External product images are blocked to keep browser observations offline; cards
therefore show their normal unavailable-image placeholder. Fixture observations
are not full-catalogue quality or speed measurements.

## Reproduction

1. `bash scripts/install.sh`, then `bash scripts/demo.sh --smoke`.
2. Build the README fixture: `uv run --offline --no-sync python -m search.build tests/fixtures/feed_sample.xml`.
3. Install the QA-only browser in ignored local storage:
   `PLAYWRIGHT_BROWSERS_PATH=data/browser uv run --offline --no-project --python /opt/homebrew/bin/python3.13 --with playwright==1.65.2 python -m playwright install chromium --only-shell`.
4. Run `uv run --offline --no-project --python /opt/homebrew/bin/python3.13 --with playwright==1.65.2 python docs/qa/2026-11-27-1801/capture_walk.py fixture`.
5. Run `capture_agent.py fixture`, `capture_agent.py replay` and `capture_agent.py events`
   with the same Python/Playwright prefix. `events` configures the deliberately
   mock-labelled `audit-events.jsonl`; it does not represent customer demand.
6. `bash scripts/fetch_data.sh`, then `uv run --offline --no-sync python docs/qa/2026-11-27-1801/build_full.py`.
   The consumer-owned regular feed file must match the independent SHA-256 in
   `docs/data-handoff.md` before any full-catalogue measurement.
7. `uv run --offline --no-sync python docs/qa/2026-11-27-1801/run_full.py` runs the
   full browser walks, evaluation, analytics, business report, warm benchmark,
   report screenshots and agent-versus-rules evaluation sequentially.
8. Merge available `origin/main`, run `bash scripts/check.sh`, inspect the entire
   task diff, and verify screenshot hashes/allowed paths before submission.

## Evidence index

- `fixture-observations.json`: main-page fixture walk, organiser queries,
  intent/slang/layout/typo/constraints, own queries, empty/wrong input, SKU changes,
  site toggle, suggestion keyboard/category selection, mobile and error recovery.
- `fixture-agent-observations.json`, `replay-agent-observations.json`:
  served agent search, task/answer/skip, profiles, kits, trace and economics.
- `events-agent-observations.json`: business navigation with mock events,
  API wrong/empty input, and agent transport failure/recovery.
- `full-observations.json`, `full-agent-observations.json`: fresh full-index walks,
  including additional new budget, category and absent-product inputs.
- `feed-verification.json`, `build-full.log`: independently verified input and
  fresh index statistics, peak RSS and elapsed build time.
- `reports.sh`, `full-metrics.*`, `full-bench.json`, `agent-metrics.*`:
  actual CLI outputs; frozen data and published reports are not edited.
- `analytics-*.html`, `business/`, `report-observations.json`: generated report
  pages and screenshots of their sections and narrow-screen view.
- `replay-committed.log`: existing committed parser recordings replayed offline.
  `replay-dry-run.log` and `replay-missing.log`: pitch CLI and honest missing-cache
  diagnostic; missing final pitch recordings are already owned by T-1647/T-1699.
- `merged-history.txt`, `task-board-*.txt`: inspected feature interactions and
  open-task coverage used to deduplicate the defect handoff.

The current requirement decisions and outstanding defects are in
[docs/STATUS.md](../../STATUS.md). Historical audit folders remain historical;
their measurements are not relabelled as this audit's measurements.

The first full walk used Chromium's single-process sandbox workaround. Its driver
exited after 49 screens, leaving the Python transport waiting. A fresh normal
Chromium browser rendered Office 2019 successfully (office2019 diagnostic files).
The interrupted partial screens/logs are retained in `interrupted-single-process/`;
`cleanup.json` verifies its temporary server port closed after explicit cleanup.
The complete replacement walk uses normal Chromium processes outside the macOS
sandbox, where process communication is permitted. It is the complete current walk.

`check-main.log`: Ruff passed; 9,670 tests passed, four existing Notion deployment
tests failed, three upstream warnings, 626.60 seconds. All failures are T-1702.
The task now depends on T-1702. After committing the completed audit, the required
next step is to declare blocked pending that merge, then resume, merge main,
recheck affected flows/rows, run the full check and submit.

The final agent browser harness uses installed Python 3.13.4. The product still
launches through scripts/demo.sh and the locked project environment. The earlier
Python 3.15 capture traceback identifies asyncio child reaping blocked in waitpid;
its checkpointed partial attempt is in interrupted-python315-reaper/. A separate
hidden-trace reader error is in interrupted-hidden-trace/ and is not a product
defect. Browser-only retries briefly overlap read-only report evaluation; observed
RSS was 1.62GB for the product plus 1.78GB for the evaluator, below the heavy-job
threshold. Latencies are reported as shared-load measurements.
