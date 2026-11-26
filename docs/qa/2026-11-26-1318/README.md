# Demo check T-1075 — 2026-11-26

The directory name is contractual; actual timestamps/revisions are in the JSON
artifacts. Started clean on assigned branch at main
`0cb6dac26c1b87658023be96be8ab96ce15ee37a`. Required origin/main merges received
UI fixes, identity scopes and attached-version normalization through `1817512`.
The complete requirement crosswalk is [../../STATUS.md](../../STATUS.md).

Locked install passed. [Initial check](check-initial.log): ruff and 639 tests.
[Integration check](check-after-integration.log): ruff and 683 tests before the
normalization merge. [Final check](check-final.log) records the final integrated
result: ruff and 715 tests passed in 23.01s after merging main 1817512. No test, product code, shared wiring or dependency was authored here.

## Actual demo screens and attempted flows

[Capture helper](capture_demo.py) runs the real
`bash scripts/demo.sh --host 127.0.0.1 --port 0`, reads its printed address,
visits it with Chromium and always stops/reaps its process group. The sandbox
denied Chromium's Mach-port IPC; the approved outside-sandbox retry succeeded.
Only loopback traffic was used. These are actual demo screens, with no intercepted
or synthetic API payloads. They are not the missing genuine Softline screenshot.

| Screenshot | Route / viewport | Observed state |
| --- | --- | --- |
| [01 desktop](01-landing-desktop.png) | `/`, 1280×900 | Starter scenario; no input, buttons, cards or mode toggle. |
| [02 root query](02-root-query-ignored.png) | `/?q=сервер` | Same landing; query ignored. |
| [03 search](03-search-server-404.png) | `/search?q=сервер` | HTTP 404. |
| [04 suggestions](04-suggest-prefix-404.png) | `/suggest?q=аст` | HTTP 404. |
| [05 empty search](05-search-empty-404.png) | `/search?q=` | HTTP 404. |
| [06 wrong input](06-search-invalid-404.png) | `/search?q=жжж-91827?!` | HTTP 404. |
| [07 unknown route](07-unknown-route-404.png) | `/not-a-real-route` | Expected HTTP 404. |
| [08 mobile](08-landing-mobile.png) | `/`, 390×844, full page | Readable wrapped starter page; no search controls. |
| [09 analytics](09-analytics-route-404.png) | `/reports/analytics.html` | HTTP 404; report absent. |
| [10 static UI](10-static-ui-route-404.png) | `/web/index.html` | HTTP 404; static assets are unserved. |
| [11 empty suggestion](11-suggest-empty-404.png) | `/suggest?q=` | HTTP 404. |
| [12 constrained search](12-search-licence-404.png) | CSP 5.0 / renewal / 17 devices / 3 years | HTTP 404. |

Desktop, mobile and representative error screens were visually inspected.
[Browser observations](demo-observations.json) retain all 12 captures and 59 HTTP
probes: all ten organiser cases, fourteen AC-3 phenomena, hardware/software server
intents, laptop/switch/task, licence/year/device queries, mixed script, nonsense,
recipe, empty/whitespace and HTML-like input. All six required prefixes, first
letter, empty/symbol prefix, omitted/repeated query, negative limit and malformed
encoding were attempted. Novel inputs include a 24-port switch, unavailable Common
Edition with 17 devices, and a 36-month/17-device renewal. Every search/suggest
request returned 404. Server reaped=true. No server remains running.

No results/licence selector, recommendations, commercial badges or same-query
site toggle can be reached from this actual demo. Analytics/evaluation/pitch
artifacts are absent. Missing flows are recorded as missing, never as successful
or as a zero-quality website baseline.

## One-shot CLI and component observations

[CLI observations](cli-observations.json) record smoke HTTP 200/exit 0; bad-port
exit 2; genuine fixture build and validation exit 0; bench exit 0; eval and
analytics exit 1 because their modules are absent. Baseline CLI help succeeds
but supplies no genuine website evidence. Fixture and frozen-corpus counts and
SHA hashes are recorded; neither was altered.

[Initial fixture understanding](fixture-understanding.json) and
[final full understanding](final-full-understanding.json) exercise 57 queries each
through public `understand`. Final main includes T-1051/T-1071: absent Common and
layout-corrected Common retain their edition without Special substitution;
Office365 excludes F-Secure; Windows Server has four OS keys versus 161 broader
server-software keys; attached `CSP v5.0` retains version 5.0 alongside 17 devices,
36 months and renewal. These observations do not establish ranked or HTTP quality.
Earlier initial failures remain preserved with their actual revisions.

[Components](components.json) use genuine fixture products: Astra four complements
in three categories, Office both required alternatives, CSP/token, remote access,
backup/storage, scanner/endpoint and unavailable FineReader alternative. Twenty
real discounted variants receive evidence-based badges. Catalogue/effect CLIs
succeed on the explicitly identified fixture. Money boundary inputs are synthetic.
Response-list isolation was subsequently fixed in merged T-1082; its public-entry regressions run in the final project check.

[Integration audit](integration-audit.json) inventories absent runtime modules
and artifacts, empty external promo/price arrays, and independently exercises the
merged fallback-metric correction. Explicit synthetic controls give relevance
zero/four-card rate one for an expected target only in fallback; strict and
unflagged controls give quality one; unavailable website gives null quality and
zero coverage. These are metric-algorithm checks, not measured catalogue relevance.

## Genuine full-source build and suggestions

Copied the lead's feed backup with `cp -L` into owned `data/feed.xml`, a regular
file. [SHA verification](source-sha256.txt) matched
`27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148` before use.
[Full build helper](probe_full_build.py) verifies that SHA again before invoking
the real build CLI. [Full observations](full-build-observations.json):

- 12,538 distinct products, 136,040 variants and 12,538 FTS rows.
- 32.160630 seconds and 1,591,574,528 peak RSS bytes, within SPEC limits.
- CSP retains both 4.0 and 5.0 variants; real AnyDesk FTS lookup succeeds.

[Independent index hashes](index-sha256.txt) match the canonical full catalogue:
products `f59dc02ce25f843b2b735a3ab2ff0526926881ad0d3c98549cce9da64d21f4ab`,
SQLite `7b1ba7d9b205f2eeb2eca3c8065a0a1a2aeb2ceb66bb7c05dfc4a7de2dcb2e74`.
The build's canonical symlinks target complete generations owned in this workspace;
there are no links to a completed worker's source/index. Source and index stay ignored.

[Fresh final benchmark](final-full-bench.json) after the merged scope/normalization
fixes uses this genuine full index: 240 warmed samples across 12 queries, p95
**13.173458 ms**. Cold first call is separately **20.109 s**. Search is explicitly
unavailable. This is in-process timing, with no HTTP/prewarm claim.
[Initial fixture suggestion probes](suggestion-observations.json) and earlier full
bench/interpreter artifacts retain their original populations and revisions.

## Merged-feature review and defects

[Final merged history](merged-history-final.txt) and [artifact verification](audit-verification.json) record first-parent
changes since previous checked main a9aff1d. Reviewed field-fidelity checks,
normalization/suggestion-isolation audits, keyboard/rendering fixes, response-order
regressions and identity scopes. These extend the existing shared contracts;
no duplicate search engine or competing UI was found. Also reviewed the merged native-keyboard, rebuild-isolation and metric-boundary audits; none reports a new actionable defect. Spoken screen-reader announcements remain explicitly unverified in the native audit. The actual demo module
remains unchanged, so the screenshots above remain current across these merges.
Owner browser checks use labelled synthetic HTTP responses; they are not evidence
that the live demo now serves those controls.

Called list_tasks repeatedly; [initial board](task-board.txt), [final board](task-board-final.txt) and read contracts
deduplicate known gaps: rank/SKU/four cards T-1009; API/static serving/prewarm
T-1014; evaluator/search timing T-1012; analytics T-1013; README/pitch T-1015;
independent SKU audit T-1035; genuine website cohort/screenshot T-1036;
recommendation list isolation T-1082 (now merged); native focus edges T-1083; named-software
server/platform identity T-1084; punctuation-key layout recovery T-1085.
Accepted scope/UI/version and response-isolation fixes are not reported again. Later independent boundary findings already have open fix owners: selected-SKU price-comparison identity T-1092 and cached baseline original/hash/identity validation T-1093. Current commercial arrays remain empty, and no genuine website response is claimed.

One additional issue has no open fix owner. Agflow searches for Business Standard
and Microsoft365 found no existing plan-specific fix. The
[reproduction helper](probe_plan_identity.py) verifies the full products SHA before
calling public `understand`; [outputs](final-plan-identity.json) include canonical
name controls. English Business Standard (also with nine users) and Personal
expand to all six family plans, first Business Basic; unavailable Business Premium
also expands to these contradictory plans, with no retained plan constraint.
Russian/full canonical names resolve individually. No downstream ranked effect is
claimed, because rank/API are still absent on checked main.

DEFECT: Medium — explicit Microsoft365 plan identity is lost by public understand(): build the genuine full feed and run uv run --offline --no-sync python docs/qa/2026-11-26-1318/probe_plan_identity.py. Business Standard resolves all six plans, first group:65743 Basic, rather than requested group:169704; absent Business Premium also emits contradictory plans instead of retaining unavailable identity. Canonical full-name controls resolve individually.

## Reproduction

```sh
bash scripts/install.sh
PLAYWRIGHT_BROWSERS_PATH=/Users/nagimov-timur/Library/Caches/ms-playwright /Users/nagimov-timur/micromamba/bin/python3 docs/qa/2026-11-26-1318/capture_demo.py
uv run --offline --no-sync python docs/qa/2026-11-26-1318/probe_cli.py
uv run --offline --no-sync python docs/qa/2026-11-26-1318/probe_components.py
uv run --offline --no-sync python docs/qa/2026-11-26-1318/probe_integration.py
# Requires the genuine complete feed and its verified SHA, never the fixture:
uv run --offline --no-sync python docs/qa/2026-11-26-1318/probe_full_build.py
uv run --offline --no-sync python docs/qa/2026-11-26-1318/probe_understanding.py data/index --output final-full-understanding.json
uv run --offline --no-sync python docs/qa/2026-11-26-1318/probe_plan_identity.py
uv run --offline --no-sync python -m search.bench --iterations 20 --warmup 2 --output docs/qa/2026-11-26-1318/final-full-bench.json
bash scripts/check.sh
```

Use another matching Playwright/Python/Chromium installation on a different host.
Helpers overwrite their outputs and report the current revision. `probe_cli.py`
builds the fixture at data/index, so run it before the full build when reproducing.

Artifact verification confirms 86 requirement-status rows, all AC-1–13, 12 valid PNGs (four visually inspected equivalent screen states), 59 HTTP probes, server cleanup, valid local document links and only owned authored paths. Raw JSON evidence is retained without replacing missing website/HTTP quality with synthetic figures.
