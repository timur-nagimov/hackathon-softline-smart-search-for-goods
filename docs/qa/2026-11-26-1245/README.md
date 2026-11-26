# Demo check T-1052 — 2026-11-26

Started on a clean assigned branch at main
`119766b70dedd6f21e9f992ea938b15346959fee`. The directory name is contractual;
actual capture timestamps and revisions are in each JSON file. The complete
requirement ledger is [../../STATUS.md](../../STATUS.md).

Locked `bash scripts/install.sh` passed. Initial [check.log](check.log) records
ruff plus 559 passing tests. Smoke prints HTTP 200 once and exits; invalid port
exits 2. [CLI observations](cli-observations.json) retain exact commands/output.
The genuine committed fixture builds successfully; eval/bench/analytics initially
fail because modules are absent. Bench subsequently becomes available below.

## Reachable screens and attempted flows

[Capture helper](capture_demo.py) starts the real
`bash scripts/demo.sh --host 127.0.0.1 --port 0`, reads the printed address,
visits the routes in Chromium, and stops/reaps the server process group in finally.
The sandbox denied Chromium's macOS Mach registration; the required outside-sandbox
retry succeeded. Only loopback traffic was used, with no automated store search.

| Screenshot | Route / viewport | Observation |
| --- | --- | --- |
| [01 desktop](01-landing-desktop.png) | `/`, 1280×900 | Starter scenario, no inputs/buttons/cards/toggle. |
| [02 root query](02-root-query-ignored.png) | `/?q=сервер` | Query ignored; same starter page. |
| [03 search](03-search-server-404.png) | `/search?q=сервер` | HTTP 404 error screen. |
| [04 suggestions](04-suggest-prefix-404.png) | `/suggest?q=аст` | HTTP 404 error screen. |
| [05 empty](05-search-empty-404.png) | `/search?q=` | HTTP 404 error screen. |
| [06 wrong input](06-search-invalid-404.png) | `/search?q=жжж-91827?!` | HTTP 404 error screen. |
| [07 unknown route](07-unknown-route-404.png) | `/not-a-real-route` | Expected HTTP 404. |
| [08 mobile](08-landing-mobile.png) | `/`, 390×844, full-page | Readable wrapped starter page; no search controls. |
| [09 analytics](09-analytics-route-404.png) | `/reports/analytics.html` | HTTP 404, report absent. |
| [10 static UI path](10-static-ui-route-404.png) | `/web/index.html` | HTTP 404, assets not served by demo. |

Desktop, mobile and common error states were visually inspected. These are real
local demo screens, not mocked search responses or the missing genuine Softline
before screenshot. [Browser observations](demo-observations.json) record all ten
screens and **58 endpoint probes**: ten organiser queries, fourteen AC-3 cases,
seven hardware/software server cases, laptop/switch/task, novel licence/year/count,
mixed script, USB keyboard, gibberish, recipe, empty/whitespace/HTML-like input.
Novel renewal uses 13 devices for 36 months. All six AC-8 prefixes, first character,
empty/symbol prefixes, missing/repeated q, negative limit and malformed encoding
were attempted. All search/suggest requests return 404. Server reaped=true.

Results/licence selection/SKU prices, ≥4 fallback cards, Astra upsell, Office
alternatives, commercial badges and same-query site toggle cannot be reached.
There is no generated analytics/metrics/pitch screen. A failed or missing flow is
not recorded as successful, nor as a zero-quality website observation.

## Components and merged changes

[Interpreter observations](fixture-understanding.json), from
[probe_understanding.py](probe_understanding.py), exercise 53 official, phenomenon,
hardware/software/task, novel constrained, empty and wrong inputs. Constraints
survive on 36-month/21-device/CSP4.0 renewal and 18-month/7-user/macOS/new-office
requests. Empty/nonsense are unknown. Entity resolution is not ranked top-one
evidence. Existing Astra Common→Special, Office365→F-Secure and Windows Server
scope issues belong to T-1051, whose contract was read.

[Components](components.json), from [probe_components.py](probe_components.py),
use genuine fixture products: Astra four complements in three categories,
Office→МойОфис/Р7, CSP/token, AnyDesk alternatives, backup/storage, scanner/endpoint,
unavailable FineReader→ContentReader. Incidental/empty/nonsense return no fabricated
relations. Twenty real discounted feed variants have evidence-based badges.
Catalogue audit runs with `stratified_fixture`, money CLI runs on the same fixture;
neither is represented as a fresh full-catalogue report. Money edge cases are
explicitly synthetic. An initial QA invocation used unsupported population value
`fixture` and was corrected to the documented `stratified_fixture`; final exit 0.

[Integration audit](integration-audit.json), from
[probe_integration.py](probe_integration.py), independently checks the newly merged
T-1047 correction with synthetic controls: an expected product present only in
relevant:false fallback gives all quality metrics zero and four-card rate one;
strict expected/unflagged baseline give quality one. Unavailable website gives
null metrics/zero coverage. These are algorithm checks, not measured search quality.

Reviewed first-parent history since previous demo checked `beac4c3`: T-1047 metrics
(`582f73c`), T-1041 QA (`119766b`) and, during required main merge, T-1011 suggestions
(`a9aff1d`). Origin/main was merged at local
`5c732201a08c1e5efd0ed56b365e1b5742b34dc1`. Suggestions use the existing public
understanding contract and immutable catalogue snapshots. Static UI is still not
served; no duplicate live search engine or UI was found.

The merged suggestion function was exercised through its public entry point on
21 fixture inputs in [suggestion-observations.json](suggestion-observations.json),
using [probe_suggestions.py](probe_suggestions.py). All six required prefixes plus
first letter and novel `асрта`/`anydsek` return groups. Explicit absent VM/Common,
empty, recipe and HTML-like text return empty groups. Windows scope remains T-1051.
Actual suggested SKU URLs, prices/unknown labels, images and provenance are retained.

The archived genuine full-index [benchmark](../../../reports/bench.json) has
12,538 products/136,040 variants, 12 queries and 240 warmed samples. Independently
sorted raw samples reproduce p95 **13.618625ms**; implementation and knowledge
hashes match. Cold startup is separately **17.894s**. Search is explicitly unavailable.
This audit did not rerun the full catalogue. The real bench CLI was additionally
run on the local genuine fixture, with [fixture-bench.json](fixture-bench.json)
and [stdout](fixture-bench.log), explicitly a fixture measurement.

Historical full-feed build/resource and full-source interpreter observations
remain in [previous QA](../2026-11-26-1225/README.md), with original population,
revision and timestamps. They were not relabelled as fresh observations.

## Defect deduplication and verification

Called list_tasks, retained [task-board.txt](task-board.txt), read T-1051 and
T-1011 contracts and compared with previous ownership mapping. Missing rank/cards/
licence selection belongs T-1009; API/static serving/suggest HTTP/prewarm T-1014;
eval/search timing T-1012; five-section analytics T-1013; README/pitch T-1015;
independent licence audit T-1035; genuine website cohort/original screenshot T-1036;
explicit edition/family/Windows scopes T-1051. T-1047 metric defect is now fixed.
These do not need duplicate defect tasks. No other uncovered defect was found.

DEFECTS: none

Final [check-final.log](check-final.log): ruff passed and **586 tests passed in
13.59s** after the origin/main merge. No test was added or changed. All authored
tracked changes are under docs/STATUS.md and docs/qa/**; scripts/demo.sh required
no edit. Upstream product files in the merge are not authored QA changes.
[Artifact verification](audit-verification.json) records 85 requirement-status
rows, ten PNG captures, 58 endpoint probes, server cleanup, valid document links
and authored-path compliance against origin/main a9aff1d.

## Reproduction

The runner's external Playwright installation requires no project dependency change:

```sh
bash scripts/install.sh
PLAYWRIGHT_BROWSERS_PATH=/Users/nagimov-timur/Library/Caches/ms-playwright /Users/nagimov-timur/micromamba/bin/python3 docs/qa/2026-11-26-1245/capture_demo.py
uv run --offline --no-sync python docs/qa/2026-11-26-1245/probe_cli.py
uv run --offline --no-sync python docs/qa/2026-11-26-1245/probe_understanding.py data/index --output fixture-understanding.json
uv run --offline --no-sync python docs/qa/2026-11-26-1245/probe_components.py
uv run --offline --no-sync python docs/qa/2026-11-26-1245/probe_integration.py
uv run --offline --no-sync python docs/qa/2026-11-26-1245/probe_suggestions.py
uv run --offline --no-sync python -m search.bench --iterations 3 --warmup 1 --output docs/qa/2026-11-26-1245/fixture-bench.json
bash scripts/check.sh
```

On another machine use a matching local Playwright/Chromium installation.
Probes overwrite their JSON files and reflect the currently checked revision;
preserve this dated evidence before rerunning. No server is left running.
