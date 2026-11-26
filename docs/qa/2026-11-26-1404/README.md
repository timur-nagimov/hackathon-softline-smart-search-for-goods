# Demo check T-1140, 2026-11-26

Initial clean main: `0bdaa86f129c5139c23282986764baec3106e1bd`.
The directory name is contractual; actual UTC times and revisions are in the
observations. QA documentation only: no tests, product fixes or wiring.

`capture_demo.py` starts the actual `bash scripts/demo.sh` on an ephemeral local
port, captures Chromium screens, then terminates/reaps its process group.
The sandbox denied Chromium Mach-port IPC; the approved outside-sandbox retry
succeeded. No mocked response or replacement UI is used.

Initial browser evidence: `demo-observations.json`, twelve PNGs and 59 requests.
Screens 01/02 show desktop landing/root-query behavior, 08 shows mobile landing;
03/04 show search/suggest, 05/06 empty/wrong search, 07 unknown route,
09 absent analytics, 10 unserved static UI, 11 empty suggest, 12 constrained search.
The landing has zero inputs/buttons. All search/suggest attempts return404.
All ten organiser queries, fourteen AC-3 phenomena, server/software/task forms,
six prefixes/first letter and empty/whitespace/malformed/HTML-like values were tried.
No licence selector, badge, upsell or site toggle can be reached on this revision.
Desktop/mobile/error screens were visually inspected. Server stopped and reaped.

`install.log` records a successful locked install. `cli-observations.json` records
real smoke/invalid-port/build/bench/fixture/import/capture commands. Fixture and
corpus hashes are independently recomputed there; no frozen labels are changed.
`components.json` captures real fixture recommendations and feed discounts,
plus explicitly synthetic financial boundary examples. `integration-audit.json`
records actual missing modules/artifacts and explicitly synthetic metric controls.
Full-catalogue quality and HTTP latency are not inferred from these observations.

The current requirement ledger is [../../STATUS.md](../../STATUS.md).
Further merged-feature checks and final task deduplication will be recorded below.
