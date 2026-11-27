# T-1587 demo check

Base: clean main d1918db. Scope: SPEC normative sections 0–7.

The refreshed audit harness runs the actual scripts/demo.sh as a child, drives it with Playwright, captures each reached screen and its API response, then terminates and reaps the child. External images are blocked for deterministic offline screenshots. Chromium 159 / Playwright headless shell 1255 is installed only in ignored data/browser.

Reproduce from the checkout root after scripts/install.sh:

```bash
bash docs/qa/2026-11-27-1215/build_and_smoke.sh
uv run --offline --no-sync --with playwright==1.65.2 python docs/qa/2026-11-27-1215/capture_walk.py fixture
```

Full-catalogue captures use the independently hash-verified original feed, fetched and retained in this checkout, then search.build through build_full.sh. All report CLIs write into this owned audit directory. audit-events.jsonl contains explicitly mock-labelled audit interactions; it is never evidence of customer demand. No live LLM credential or call is used.

The requirement ledger and findings are in ../../STATUS.md. Prior audits remain historical evidence; current observations use this folder.

The premature-attempt log records an initial build before fetch validation published data/feed.xml; it failed and was repeated only after hash verification. smoke-before-full-ready.log exercised the fixture and is not full-catalogue evidence.

Verification: unfiltered bash scripts/check.sh passed 7515 tests in 458.20 s. After merging origin/main 7a6cdfc (only independent capacity/edition evidence helpers changed), bash scripts/check.sh with tests/test_capacity_evidence.py, tests/test_edition_evidence.py, tests/test_api.py, tests/test_web.py, tests/test_documentation.py, tests/test_suggest.py, tests/test_suggest_categories.py, tests/test_agent_parse.py, tests/test_agent_profiles.py, tests/test_agent_bundle.py and tests/test_agent_verify.py passed all 1028 tests in 26.12 s. Ruff passed both times.

Interrupted capture/probe logs are retained separately and are not completed evidence. The first full capture was interrupted during Playwright readiness shutdown; its child was reaped and its port refused connections. The successful retry uses urllib readiness and the same browser/application entry point. Overlapping full-catalogue library/API probes were interrupted to relieve host memory pressure before completing HTTP probes through the already running server and rerunning library probes on the fixture.

Final validation after merging origin/main7a6cdfc: unfiltered bash scripts/check.sh passed Ruff and all 8046 tests (3 existing warnings) in 569.15 seconds. See check-final.log.

QA browser preparation (online, outside product checks): PLAYWRIGHT_BROWSERS_PATH="$PWD/data/browser" uv run --no-sync --with playwright==1.65.2 playwright install chromium --only-shell. This audit used Playwright1.65.2 / headless shell1255. Fixture library smoke: uv run --offline --no-sync python docs/qa/2026-11-27-1215/exercise_agent.py --fixture.

Completed evidence: 114 requirement rows (65 working, 28 broken, 21 missing); 265 screenshots (116 fixture, 118 full, 8 genuine site-toggle, 23 report screens). artifact-verification.json verifies image hashes and all demo child shutdowns. No product source or tests changed. New uncovered defects: selected category scope is lost; accepted unbroken queries overflow desktop/mobile layouts.
