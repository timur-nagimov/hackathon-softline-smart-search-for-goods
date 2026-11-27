# T-1587 demo check

Base: clean main d1918db. Scope: SPEC normative sections 0–7.

The refreshed audit harness runs the actual scripts/demo.sh as a child, drives it with Playwright, captures each reached screen and its API response, then terminates and reaps the child. External images are blocked for deterministic offline screenshots. Chromium 159 / Playwright headless shell 1255 is installed only in ignored data/browser.

Reproduce from the checkout root after scripts/install.sh:

```bash
bash docs/qa/2026-11-27-1215/build_and_smoke.sh
uv run --offline --no-sync --with playwright python docs/qa/2026-11-27-1215/capture_walk.py fixture
```

Full-catalogue captures use the independently hash-verified original feed, fetched and retained in this checkout, then scripts/build through build_full.sh. All report CLIs write into this owned audit directory. audit-events.jsonl contains explicitly mock-labelled audit interactions; it is never evidence of customer demand. No live LLM credential or call is used.

The requirement ledger and findings are in ../../STATUS.md. Prior audits remain historical evidence; current observations use this folder.
