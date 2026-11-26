# Demo check T-1041 — 2026-11-26

Started from clean main `215944d2a062d5db4db5bff51c74c972137ad766`.
The assigned evidence directory name is contractual; actual UTC timestamps are in
the JSON artifacts. Product status is [../../STATUS.md](../../STATUS.md).
No product fixes, tests, shared wiring or dependency changes were made.

## Running the product

`bash scripts/install.sh` succeeded with the committed lock. Initial
`bash scripts/check.sh` passed ruff and **362 tests in 20.15s** on Python 3.15.0.
[CLI observations](cli-observations.json) also record smoke exit 0 with landing
HTTP 200 and bad-port exit 2 with argparse explanation.

[Capture helper](capture_demo.py) starts the real
`bash scripts/demo.sh --host 127.0.0.1 --port 0`, reads its actual reported URL,
navigates Chromium, then terminates/reaps the entire server process group in
`finally`. No server is left running. The first browser attempt was denied macOS
Mach registration by the sandbox; the required outside-sandbox retry succeeded.
All browser traffic was loopback. No store search URL was automated.

## Every reachable screen

| Screenshot | Route / viewport | Observation |
| --- | --- | --- |
| [01 desktop landing](01-landing-desktop.png) | `/`, 1280×900 | Project scenario only; zero inputs/buttons/cards/toggle. |
| [02 query at root](02-root-query-ignored.png) | `/?q=сервер` | Same landing; query ignored. |
| [03 search](03-search-server-404.png) | `/search?q=сервер` | HTTP 404 error screen. |
| [04 suggestions](04-suggest-prefix-404.png) | `/suggest?q=аст` | HTTP 404 error screen. |
| [05 empty search](05-search-empty-404.png) | `/search?q=` | HTTP 404 error screen. |
| [06 wrong input](06-search-invalid-404.png) | `/search?q=жжж-91827?!` | HTTP 404 error screen. |
| [07 nonexistent route](07-unknown-route-404.png) | `/not-a-real-route` | Expected HTTP 404. |
| [08 mobile landing](08-landing-mobile.png) | `/`, 390×844, full-page | Readable wrapped landing, no search controls. |

Desktop landing, mobile landing and shared error state were visually inspected.
These are screenshots of the real demo, not mockups, synthetic API screens or
the missing genuine Softline server-before screenshot. There is no reachable
results/licence/recommendation/report screen to capture.

[Browser observations](demo-observations.json) retain **55 probes** with bodies:
all ten organiser queries; all fourteen AC-3 cases; all seven server/software
cases; laptop/switch/task; novel licence/year/count, mixed script, USB keyboard,
gibberish, recipe, empty/whitespace and HTML-like input. Suggestions cover all
six AC-8 prefixes, first letter, empty and symbols. Missing/repeated query
parameters were also tried. All search/suggest requests returned 404.

Thus exact search, selecting a licence and SKU price, four-card fallback, Astra
upsell, Office alternatives, badges and same-query site toggle cannot be completed.
Analytics/evaluation/pitch have no generated screen. These are explicit missing
flows, not successful walkthroughs or measured zero relevance.

## Components checked through actual entry points

[CLI probe](probe_cli.py) runs the fixture build successfully and records
`search.eval --split test`, `search.bench` and `search.analytics` failing with
“No module named …”. [Module inventory](module-inventory.json) distinguishes
absent modules/reports from implemented foundations.

Fixture facts independently recomputed: 2,263 offers, 337 categories, 4,213,999 bytes,
SHA256 `33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678`,
matching provenance. Frozen corpus: 635 rows, dev 466/test 169, SHA256
`c8f7c5f369a0f205c0f1249d47795555e2fd85c5c251f5383abcd9296884239c`.
The existing independent fixture audit and frozen supplemental corpus tests pass.
No frozen rows/labels were changed.

[Interpreter probe](probe_understanding.py) exercises public `understand()` on
**53** cases, including the organiser set, fourteen phenomena, seven server
intents and novel licence/category/empty/wrong inputs.
[Fixture observations](fixture-understanding.json) record exact entities,
constraints, mechanisms, sources and candidate keys. Intent and constraint
extraction work for novel 36-month/21-device/CSP4.0 renewal and
18-month/7-user/macOS/new-office requests. Empty/symbols/gibberish remain unknown.
These are interpreter observations; timings are incidental diagnostics, never a
search/suggest p95 benchmark or final ranked-quality metric.

Full-source build/resource results are in [full-build-observations.json](full-build-observations.json);
the reproducible one-shot helper is [probe_full_build.py](probe_full_build.py).
Raw feed/index remain ignored, not committed. Full-source interpreter observations
are recorded separately from the fixture.

## Merged changes and integration

Reviewed first-parent history since previous checked main `2a4955c`:
T-1007 feed/build (`c45ad62`), T-1029 commercial evidence (`2d624a0`),
previous QA (`31a0ecf`), T-1008 interpreter (`1eea4a1`) and T-1038 metrics
(`215944d`). The shared JSON/FTS contract aligns; typed query categories carry
resolved keys separately from raw ancestry. Static commercial arrays remain
empty; importer rejects bad provenance/conditions/age instead of inventing badges.
Metric tests use independent hand-calculated synthetic rankings and distinguish
unavailable from observed empty responses; they do not measure product quality.

The required main merge also brings T-1037 static UI (`9f03018`) at local merge
`bd9607e`. Reviewed [UI validation](../../ui-validation.md): assets implement
the planned API contract, but its browser fixtures are synthetic and the real
demo still serves the landing. No second live search engine/UI was introduced.
T-1014 owns serving the assets and connecting live endpoints. Final capture and
check results are recorded below.

## Defect deduplication

Called `list_tasks` repeatedly; [board snapshot](task-board.txt) preserves the
checked open task inventory. Read T-1009, T-1011, T-1035 and T-1047 contracts.

Do not submit existing gaps again: rank/four cards/selected-SKU and rank-level
scope protection T-1009; runtime recommendations/commercial gating T-1010;
suggestions/full-index benchmark T-1011; adapters/evaluator T-1012; analyst report
T-1013 with catalogue T-1042/financial T-1043; API/serving static UI T-1014;
README/pitch T-1015; licence audit T-1035; genuine website data/original screenshot
T-1036 (external blocker). Relevant:false fallback contamination in pure metrics
is already assigned T-1047 and excluded. T-1037 static UI is merged; a working
standalone asset does not prove end-to-end integration.

The interpreter's family/edition scope behavior is evaluated separately from
missing ranking. T-1008 is merged and no open task owns interpreter code.
T-1009 protects ranking but explicitly owns only rank/tests and forbids changing
neighboring modules. Exact reproducible new defects are listed in the final
submission; raw observations here must not be called ranked results.

## Reproduction

No Playwright dependency was added to the Python project. This runner already
has a matching external Python/Chromium installation:

```sh
bash scripts/install.sh
PLAYWRIGHT_BROWSERS_PATH=/Users/nagimov-timur/Library/Caches/ms-playwright /Users/nagimov-timur/micromamba/bin/python3 docs/qa/2026-11-26-1225/capture_demo.py
uv run --offline --no-sync python docs/qa/2026-11-26-1225/probe_cli.py
uv run --offline --no-sync python docs/qa/2026-11-26-1225/probe_understanding.py data/index --output fixture-understanding.json
bash scripts/fetch_data.sh
uv run --offline --no-sync python docs/qa/2026-11-26-1225/probe_full_build.py
uv run --offline --no-sync python docs/qa/2026-11-26-1225/probe_understanding.py data/index --output full-understanding.json
bash scripts/check.sh
```

Use a suitable local Playwright installation on another machine. The fixture
probe must run after probe_cli, before the full build replaces the managed index.
Helpers overwrite their evidence outputs; preserve dated originals before re-running.
No denied website request, commercial observation or baseline result is fabricated.

## Final verification

See [check.log](check.log), final browser/CLI JSON revision/timestamps, and
the final full-source observations. All task changes are restricted to
`docs/STATUS.md` and `docs/qa/**`; `scripts/demo.sh` required no edit.

Full build succeeded: **31.92 seconds**, **1,599,045,632 peak RSS bytes** (<2GB),
12,538 unique loaded products, 136,040 variants, 12,538 FTS rows; software 4,413,
hardware 8,125. Original source SHA256 independently matches
`27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148`.
[Full-source interpreter observations](full-understanding.json) repeat all 53
cases on the complete catalogue. [Identity audit](family-catalog-audit.json)
confirms no Common Edition product and identifies F-Secure as a security product.
CSP's 42-variant group retains both 4.0 and 5.0.

One new interpreter defect remains after deduplication:

DEFECT: High — Public understand() fails alias/family scoping independently of rank: after the fixture or full build, load_products("data/index") and call understand("Astra Linux Common Edition", products): it resolves group:121231 Special Edition although Common Edition is absent; call understand("офис 365", products): it includes group:279605 F-Secure Elements for Microsoft 365 as a Microsoft 365 family product. The first request must remain an unavailable explicit edition and the second must exclude incidental compatibility mentions. Full outputs and genuine product identities are saved above. No open task owns the merged interpreter; T-1009's downstream ranking safeguards remain a separate owned boundary.

[Metrics spot-check](metrics-integration.json) is explicitly synthetic: the expected
product is marked relevant:false in a four-card display yet quality computes 1.
This is a known integration defect already assigned T-1047, not a new submission
defect and never a catalogue-quality measurement.

Final post-merge check: ruff passed, **364 tests passed in 9.24s** at
`bd9607ee8b1eca62189afab1fb874144976b384c`, incorporating
`9f03018e4d4683433badafae3d10de14af6a1c80`. Final browser recapture at this
revision still has eight captures / 55 HTTP probes returning 404 and confirms the
server was reaped. CLI fixture observations deliberately retain their original
revision; subsequent full build and final module inventory have their own revision.

## Final merge refresh (authoritative snapshot)

After the first verification above, main additionally merged catalogue diagnostics
T-1042 (`f91227a`), recommendations/badges T-1010 (`56ba7d5`) and financial
model T-1043 (`dce2fc2`). They were incorporated at
**`beac4c3761018bf2b318aea2fe07a2ecbf9604d9`**, main
**`dce2fc272138192e55799c13d368742616c78723`**.
This is the final checked product snapshot. Earlier observations retain their
actual revision and do not claim re-execution; feed/build/interpreter/metrics
implementation is unchanged by these merges.

Final check at this snapshot: **ruff passed; 547 tests passed in 11.92s**.
Final Playwright capture again records eight real screens and 55 search/suggest
404 probes, followed by server termination/reaping. Static assets still are not
served through the demo; existing API integration T-1014 covers this.

[New component one-shot probe](probe_new_components.py) and
[results](new-components.json) verify the merged public entry points:

- Genuine fixture recommendations: Astra returns four distinct products spanning
  categories 327029, 222323 and 1033, each with dated source/reason/caveat; Office
  returns required МойОфис and Р7 alternatives. CSP returns Рутокен.
- Novel unavailable `купить ABBYY FineReader PDF 17` returns ContentReader with
  absence/caveat explanation. Incidental plugin text, empty and gibberish return no
  fabricated relationship.
- Twenty genuine fixture variants with positive oldprice discounts receive feed
  provenance badges. New runtime tests cover invalid, stale, expired and complete
  external observations using explicitly synthetic data; no current external
  promo or competitor saving is claimed.
- `python -m search.effect` succeeds against the full index: 136,040 variant rows,
  55,771 positive known prices and 80,269 unknown/excluded. Arithmetic mean
  404,346.84 RUB and median 63,100 RUB are catalogue proxies, not actual baskets.
  Assumed recovery/conversion, formulas and model limitations remain explicit.
  Empty/all-unknown price inputs produce unavailable monetary estimates; a
  negative synthetic price is rejected.
- `python -m search.catalog_audit --source-population full_catalog` succeeds
  against the verified full index with denominators, source metadata, capped
  examples and category/name/price/SKU diagnostics. No search demand or quality is
  inferred. The probe initially supplied an unsupported population label; using
  the documented `full_catalog` choice succeeded. That input mistake is not a
  product defect.

These make AC-6/AC-7 and the catalogue/financial computations working. The
five-section analytics HTML, evaluator/bench and real search API remain missing.
The interpreter scope defect reproduced above remains unchanged and unassigned;
known relevant:false metric work remains T-1047. Task-board state alone does not
add code to this fixed snapshot. All final changed paths and local artifact links
are checked in [artifact-audit.json](artifact-audit.json).
