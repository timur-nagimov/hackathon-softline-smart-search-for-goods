# Demo check T-1106 — 2026-11-26

Started from clean main `f2f4d920303780e4ed237325fc2fa07baf88851e` on the
assigned branch. The directory name is contractual; JSON files contain actual
capture times and revisions. The requirement ledger is [../../STATUS.md](../../STATUS.md).
This audit changes documentation/evidence only, adds no tests and fixes no product code.

## Actual demo screens

[Capture helper](capture_demo.py) starts `bash scripts/demo.sh --host 127.0.0.1 --port 0`,
uses the printed address, captures real Chromium pages and stops/reaps the process
group in `finally`. No HTTP responses are mocked. Chromium's initial sandboxed
launch failed on macOS Mach-port IPC; the approved outside-sandbox retry succeeded.
The shell also required an approved retry to create its heredoc temporary file
when copying QA helpers. Neither failure is classified as a product defect.

| Screen | Route / viewport | Observed behavior |
| --- | --- | --- |
| [01 desktop](01-landing-desktop.png) | `/`, 1280×900 | Landing scenario, zero inputs/buttons, no cards or mode toggle. |
| [02 root query](02-root-query-ignored.png) | `/?q=сервер` | Same landing; query ignored. |
| [03 search](03-search-server-404.png) | `/search?q=сервер` | HTTP 404. |
| [04 suggestions](04-suggest-prefix-404.png) | `/suggest?q=аст` | HTTP 404. |
| [05 empty search](05-search-empty-404.png) | `/search?q=` | HTTP 404. |
| [06 wrong input](06-search-invalid-404.png) | `/search?q=ббб-60473?!` | HTTP 404. |
| [07 unknown route](07-unknown-route-404.png) | `/not-a-real-route` | Expected HTTP 404. |
| [08 mobile](08-landing-mobile.png) | `/`, 390×844, full page | Readable wrapped landing; no search controls. |
| [09 analytics](09-analytics-route-404.png) | `/reports/analytics.html` | HTTP 404; report absent. |
| [10 static UI](10-static-ui-route-404.png) | `/web/index.html` | HTTP 404; assets not served. |
| [11 empty suggestions](11-suggest-empty-404.png) | `/suggest?q=` | HTTP 404. |
| [12 constrained search](12-search-licence-404.png) | CSP 5.0 / renewal / 19 devices / 4 years | HTTP 404. |

All reached screen states are captured. Desktop/mobile and representative error
screens were visually inspected. [Browser observations](demo-observations.json)
record 12 screenshots, 59 requests and server cleanup. Requests cover all ten
organiser cases, fourteen AC-3 phenomena, hardware/software server distinctions,
tasks, licence constraints, all six suggestion prefixes, first letter, nonsense,
empty/whitespace, HTML-like input, repeated/omitted queries, malformed encoding
and a negative limit. Novel inputs include a 48-port switch and a CSP renewal for
19 devices over four years. Every search/suggestion request returns 404.

Results/licence selection, upsell, badge details and same-query site comparison
cannot be reached through the running product. No extra synthetic UI was served
to stand in for those missing flows. This audit made no external website requests
and supplies no genuine Softline search screenshot or baseline cohort.

## Initial verification

[Install](install.log) succeeds with the committed lock.
[Initial check](check-initial.log): ruff succeeds; **871 tests pass in 33.21s**.
[CLI observations](cli-observations.json): smoke succeeds; invalid port exits 2;
fixture build/validation and suggestion bench succeed; evaluation and analytics
exit 1 because their modules are absent. Baseline CLI help works.

Fixture SHA `33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678`:
2,263 offers, 337 categories, 4,213,999 bytes. Frozen corpus SHA
`c8f7c5f369a0f205c0f1249d47795555e2fd85c5c251f5383abcd9296884239c`:
635 rows (466 dev / 169 test), unchanged. No ranking-quality claim is made.

[Components](components.json) exercise genuine fixture recommendations: Astra
four complements across three categories; Office both required alternatives;
CSP/token, remote access, backup/storage, scanner/endpoint and unavailable
FineReader alternatives. Twenty real feed-discount variants receive badges.
Catalogue/effect CLIs succeed on the fixture. Model edge cases in that file are
explicitly synthetic arithmetic, not revenue measurements.

[Integration inventory](integration-audit.json) records absent rank/API/eval/analytics,
README/pitch/report files, existing static UI assets and empty external commercial
observation arrays. Synthetic metric controls verify fallback exclusion and null
website quality without claiming measured search relevance.

## Reproduction

```sh
bash scripts/install.sh
PLAYWRIGHT_BROWSERS_PATH=/Users/nagimov-timur/Library/Caches/ms-playwright /Users/nagimov-timur/micromamba/bin/python3 docs/qa/2026-11-26-1337/capture_demo.py
uv run --offline --no-sync python docs/qa/2026-11-26-1337/probe_cli.py
uv run --offline --no-sync python docs/qa/2026-11-26-1337/probe_components.py
uv run --offline --no-sync python docs/qa/2026-11-26-1337/probe_integration.py
bash scripts/check.sh
```

Use a matching local Playwright/Chromium installation on another host. Helpers
overwrite their own evidence and record the checked revision. CLI probing builds
the fixture at `data/index`; do it before any full-feed build/measurement.
