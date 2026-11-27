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
