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

## Verified full source and integration

Lead message1523 independently confirmed the active durable source at
`lead-e2-a1006/.review/full-data/feed.xml` and its expected SHA. Copied with
`cp -L` into this workspace's ignored regular `data/feed.xml`; verified
`27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148`
before use. [Full build](full-build-observations.json) invokes the actual
`python -m search.build data/feed.xml`: **31.153543 seconds**, **1,603,616,768
peak RSS bytes**, **12,538 products / 136,040 variants / 12,538 FTS rows**.
The canonical index links resolve to complete generations owned here.

[Index hashes](index-sha256.txt), independently expected in the lead handoff:
products `f59dc02ce25f843b2b735a3ab2ff0526926881ad0d3c98549cce9da64d21f4ab`,
SQLite `7b1ba7d9b205f2eeb2eca3c8065a0a1a2aeb2ceb66bb7c05dfc4a7de2dcb2e74`.
These were checked before measurement. [Initial full benchmark](full-bench.json):
240 warmed calls / 12 queries, suggestion p95 **13.613333 ms**, cold first call
**20,161.525125 ms**. Search was absent at that revision.
[Full interpreter](full-understanding.json) and
[suggestions](suggestion-observations.json) retain genuine full-catalogue output,
including novel values and empty/wrong/absent-product controls.

Origin/main through `ca84a76` was merged at `b1ab3d7` during this audit, bringing
T-1009 ranking, T-1084 named software/platform fixes, T-1064 recommendation
noninterference and commercial/model/path/offline audit regressions. The earlier
snapshots retain their original revisions; they are not rewritten as final proof.
The live demo files are unchanged, so all twelve actual screenshots remain current.
[Ranked flow helper](probe_rank.py) exercises real public `search()` with full data
and FTS: organiser cases, all AC-3 phenomena, server intents, SKU constraints,
nonsense/empty input, explicit editions and novel values. It uses manual queries,
not a replay/tuning of frozen heldout labels. Summaries retain selected SKU/price/URL,
constraints, scores, reasons, sections and first six ordered variants.

[Ranked observations](ranked-observations.json): **64 queries**, each with four
distinct explained real products; every selected price and URL agrees with its
listed SKU. All organiser destinations and required phenomenon examples succeed.
Bare-server top fours contain complete servers; explicit server-software requests
contain software. **CSP version selection fails:** both `крипто про csp 5.0`
and `КриптоПро CSP версии 5` select SKU197905, whose title explicitly says
«КриптоПро CSP версии 4.0». Its returned `constraint_status.version="unknown"`
misclassifies known contradictory evidence; this is a failed constraint, not merely
unverified support. Existing **T-1123** owns the version/year product fix.
The specific Kaspersky user/device/term examples select matching variants; they
do not establish general numeric constraint compliance. A novel 19-device/four-year renewal reports
duration conflict and unknown device coverage. Nonsense has zero relevant matches
and honest popular fallback. Office2021 HomeBusiness still ranks contradictory2024
suites and is covered by T-1105, rather than counted as a new defect.

[Post-merge check](check-after-integration.log): **ruff and 1,035 tests pass in
117.59 seconds**. [Final benchmark](final-full-bench.json), same verified full
catalogue: 60 warmed suggestion calls, p95 **15.903250 ms**, cold **34,849.140916
ms**; 70 warmed search calls, p95 **1,999.921042 ms**, first search call
**819.780459 ms** after suggestion initialization. These are component timings on
a shared runner during concurrent local checks, with five iterations and one
warmup round; no HTTP timing or frozen-test quality result is claimed.
The earlier 240-call suggestion measurement is preserved separately.

[Final interpreter](final-full-understanding.json) records post-merge understanding.
[Final identity follow-ups](final-plan-identity.json) now show the accepted
named-software/platform fix; the original full-understanding artifact retains its
earlier revision. [Final board](task-board-final.txt) captures deduplication after
ranking/audit merges. [Final history](merged-history-final.txt) identifies upstream
changes separately from this task's documentation.

[Final project check](check-final.log): ruff and **1,035 tests pass in 84.01
seconds**. [Artifact verification](audit-verification.json) confirms 86 requirement
status rows (49 working / 13 broken / 24 missing after the review correction), all thirteen acceptance rows,
twelve valid PNGs, 59 HTTP probes, all 64 ranked cases with four distinct explained
products, matching selected-SKU prices/URLs, valid document links and only owned
authored paths. The demo process was reaped; a later connection to its printed
listener returned macOS connection-refused errno61. No server was left running.
Price/URL agreement verifies that the returned fields describe the selected SKU;
it does not verify that the selected SKU satisfies the requested licence/version.
The passing check above is historical evidence, not proof that the CSP failure passes.
See [review correction](review-correction.md) for the exact witnesses, unchanged
raw-evidence hash and the separate check for this resubmission.

## Defect deduplication

Called `list_tasks`; [board](task-board.txt) records open ownership. Rank/API,
evaluation, analytics, README/pitch and genuine website evidence gaps already have
owners T-1009/T-1014/T-1012/T-1013/T-1015/T-1036. Known focus/layout/plan/switch/cache
boundaries are T-1083/T-1085/T-1105/T-1107/T-1108, respectively. The accepted
T-1092 selected-SKU commercial and T-1093 cache-original provenance fixes close
prior findings; their public regressions are included in the project check.

[Identity helper](probe_plan_identity.py) verifies the full catalogue SHA before
reproducing explicit Microsoft365 plan broadening and absent Office2021
HomeBusiness broadening, alongside positive canonical2024/Professional controls.
Lead message1534 explicitly assigned the perpetual-Office case to updated T-1105.
Named MDeamon/OPC typo and platform-clause controls now resolve the correct products
after T-1084. Punctuation-layout `ht,ec` remains unknown, already T-1085.
No additional unowned defect was confirmed.
The independently reviewed CSP version mismatch is already assigned to T-1123.
Its raw observations are retained; this correction changes the report and statuses.

DEFECTS: none

## Reproduction

```sh
bash scripts/install.sh
PLAYWRIGHT_BROWSERS_PATH=/Users/nagimov-timur/Library/Caches/ms-playwright /Users/nagimov-timur/micromamba/bin/python3 docs/qa/2026-11-26-1337/capture_demo.py
uv run --offline --no-sync python docs/qa/2026-11-26-1337/probe_cli.py
uv run --offline --no-sync python docs/qa/2026-11-26-1337/probe_components.py
uv run --offline --no-sync python docs/qa/2026-11-26-1337/probe_integration.py
# Requires a genuine complete feed whose expected SHA has been independently verified:
uv run --offline --no-sync python docs/qa/2026-11-26-1337/probe_full_build.py
uv run --offline --no-sync python docs/qa/2026-11-26-1337/probe_understanding.py data/index --output final-full-understanding.json
uv run --offline --no-sync python docs/qa/2026-11-26-1337/probe_plan_identity.py
uv run --offline --no-sync python docs/qa/2026-11-26-1337/probe_suggestions.py
uv run --offline --no-sync python docs/qa/2026-11-26-1337/probe_rank.py
uv run --offline --no-sync python -m search.bench --iterations 5 --warmup 1 --output docs/qa/2026-11-26-1337/final-full-bench.json
bash scripts/check.sh
```

Use a matching local Playwright/Chromium installation on another host. Helpers
overwrite their own evidence and record the checked revision. CLI probing builds
the fixture at `data/index`; do it before any full-feed build/measurement.
