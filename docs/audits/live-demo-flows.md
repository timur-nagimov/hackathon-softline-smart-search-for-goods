# Actual demo browser audit

This page preserves the T-1135 integration audit and adds the dated T-1165 follow-up below.
The original audit used the unchanged product UI served by actual
`bash scripts/demo.sh`, after the reviewed T-1014 API merge. It is separate from
the synthetic component audits in `native-keyboard/` and `ui-accessibility/`.

The [generated observations](live-demo-flows/real-run/report.md) derive their counts
and completion conclusion from that run's [raw evidence](live-demo-flows/real-run/evidence.json).
No previous conclusion is inherited by an empty or failing rerun. The dated manual
review below applies only to its recorded revision; it is not a future rerun verdict.

The consumer-owned ordinary files are `data/live-demo-full/feed.xml` and
`data/live-demo-full/products.json`. Expected hashes were independently supplied
by lead message #1647 before copying, then matched locally. The feed is the genuine
2026-11-25 catalogue from the SPEC Google Drive source. The API uses the supported
full JSON snapshot without optional SQLite FTS; this audit makes no FTS or
full-index performance claim. Raw input files remain ignored. There are no invented
catalogue rows, imported website observations, injected API responses or product edits.

Reproduce after obtaining and verifying those inputs:

```bash
AUDIT_CHROMIUM_EXECUTABLE=/path/to/cached/chrome-headless-shell uv run --offline --no-sync --with playwright python scripts/audit_live_demo.py
```

Playwright is optional audit tooling supplied by `uv --with`; no project dependency
or lock changes are required. The executable override is optional when the matching
Playwright browser is installed. On this macOS runner Chromium requires the approved
execution outside the filesystem sandbox because MachPort registration is denied
inside it. Chromium runs headlessly. Mobile evidence is a 390×844 viewport emulation,
not a physical phone or native browser test. Licence changes use Playwright's native
select control automation, not a claim of physical keyboard interaction.

Only loopback requests continue. Every attempted external request is aborted and
logged; screenshots honestly show missing-image placeholders. Source hyperlinks are
observed without navigating to vendor/store sites. No automated Softline search is
performed. The website comparison intentionally uses an empty local baseline directory
and therefore checks the explicit unavailable state for the unchanged query, never
a fabricated website result or a quality score of zero.

The harness bounds startup at 90 seconds, browser launch at 20 seconds, DOM actions at
20 seconds and observations at 30 seconds, with finite query loops. It closes browser
contexts and browser, terminates the entire demo process group, waits for exit, and
probes the listener to confirm refusal, including on failures. API response hashes and
request URLs, production source/knowledge/asset hashes, audit script hash, input hashes,
browser version, population, actual visible DOM and SKU transitions are in raw evidence.

Earlier attempts are explicitly archived:

- `failed-missing-browser.json`: no browser flows; missing default executable; server reaped.
- `failed-sandbox.json`: no browser flows; macOS process registration denied; server reaped.
- `failed-five-second-wait/`: partial desktop run ended when the original five-second
  observation timeout elapsed on a real constrained antivirus request. That API request
  subsequently returned HTTP 200. Browser and server were closed. These are not complete
  successful audits and their partial screenshots are not the final product evidence.
- `failed-observer-cache/`: the UI completed the constrained search, but its large
  genuine SKU response exceeded Chromium's inspector response cache. The observer
  could not retain it, so the attempt failed and cleaned up. The final harness increases
  only the DevTools observation buffers; it does not alter responses or the product UI.
- `failed-playwright-session-cache/`: increasing a separate DevTools session's buffer
  did not increase Playwright's own session buffer; the attempt failed and cleaned up.
- `failed-observer-event-race/`: real Office results rendered before the asynchronous
  Python response observer had finished; the attempt failed and cleaned up. The final
  observer waits explicitly for completion before reading its captured payload.

The final original large responses were read through the dedicated DevTools session.
The harness can label a supplementary real HTTP replay if both inspector reads fail;
no such replay was needed in the archived final run. Neither path injects a response
into the browser. Observed API result identities are checked against actual visible cards.

For reporting only, without another browser execution:

```bash
uv run --offline --no-sync python scripts/audit_live_demo.py --render-evidence docs/audits/live-demo-flows/real-run/evidence.json
```

The report-validator regressions mutate in-memory copies of the archived observations;
they never modify the original evidence or act as new browser/catalogue observations.
They cover empty/failing runs, cached flags, missing/duplicate/wrong layouts, missing
phase contents, inconsistent licence price/link/SKU/identity, suggestion selection and
site/latest-query mismatches. The CLI control rejects a stale successful summary.
The intact archived-evidence regression still supports its 30/30 conclusion.

## Archived manual review, 2026-11-26 14:37 UTC

This review applies to `f822fad5b1a48d17bfd785c24aa4ae110cffd7b9`, incorporating
origin/main `697ba31` and the reviewed T-1123 version fix. Production source/asset/knowledge
hashes and audit-script hash are recorded in the evidence. Chromium was 156.0.8078.4.
The generated table records each of the fifteen queries independently for both views.
All organiser first identities agree with SPEC. For «кибер бэкап» the first four are
173614, 173615, 442025 and 444870; for «мтс» the first three are 414326, 447242 and 447243.

Desktop and mobile each showed distinct explained cards, first-character grouped
suggestions, keyboard ArrowDown/Enter selection, Escape closure, and a stable latest
query after immediately submitting a second query. This is a natural request race;
it does not replace the deterministic synthetic response-ordering tests or prove all
possible response schedules. Same-query site mode showed `unavailable_missing` and no
cards; switching back restored real smart results.

CSP 5.0 initially selected genuine SKU 197894 at 1,850 ₽. Selecting SKU 458203 changed
the displayed parameters, price to 2,037 ₽, and actual SKU URL on both views. Both
before/after variant dictionaries and visible card observations are preserved. No
promotion badge was invented for those variants. Microsoft 365 Family showed the
genuine selected SKU 195981 promotion: price 11,250 ₽, old price 12,362 ₽, source URL
and date. Astra's separate related-solutions area rendered MyOffice, R7, Cyber Backup
and RuDesktop with reasons and visible source/date evidence. These are task complements,
not claims about joint purchases or certified compatibility.

The five novel cases have the following interpretation, identical across both views:

| Query | Observation and deduplication |
|---|---|
| крипто про csp 4.0 на 2 года | Version 4.0 and 24 months remain visible; selected SKU 197955 has unspecified term metadata. This audit does not establish a satisfying 24-month purchase. Retain as an unverified SKU case for independent T-1125; do not reopen the corrected T-1123 CSP 5.0 contradiction. |
| AnyDesk Solo на 3 пользователя | Users=3 remains visible, but SKU 494431 is Standard Additional Managed Devices (bundle of 100), not proof of the requested Solo plan. Known qualified-plan/contradictory retrieval symptom covered by T-1105/T-1153, not a new ticket. |
| антивирус на 17 устройств на 2 года | PRO32 SKU 510292 displays 17 nodes and 24 months. UI completed; original large response captured through the dedicated inspector session. Observed desktop completion was 6.457 s under this instrumented shared-runner run; this is not a latency benchmark. Existing T-1132 owns full-catalog performance. |
| офис на 13 человек на линуксе | Users=13 and Linux remain visible; selected «Р7-Офис» SKU 405988 has capacity up to 15 and unavailable/confirm-stock wording. Do not infer verified Linux compatibility from this generic task hit or unknown platform metadata. |
| межгалактический чайник из мармелада | Distinct genuine catalogue cards all use the honest «Популярное в категории» fallback, without exact-match claims. |

No additional confirmed product defect was isolated beyond those existing identity,
SKU-evidence and performance tracks. Known T-1148 fractional-term/customer-type seat
evidence, T-1149 translated plan suggestions and T-1107 switch scope were not independently
remeasured here, and are not claimed fixed. This is browser integration evidence, not
the final full-catalogue ranking/held-out evaluation owned by T-1012.

Raw screenshot examples: [desktop Astra](live-demo-flows/real-run/desktop-query-00.png),
[mobile Astra](live-demo-flows/real-run/mobile-query-00.png),
[mobile suggestions](live-demo-flows/real-run/mobile-suggestions.png),
[desktop promotion](live-demo-flows/real-run/desktop-query-09.png),
[mobile unavailable site](live-demo-flows/real-run/mobile-site-unavailable.png).
All PNGs are unedited product captures. Their hashes are in
[the artifact manifest](live-demo-flows/real-run/artifact-hashes.json).
Missing-image placeholders are intentional: every external image attempt was blocked.
Browser closed, server exited, and listener refused a fresh connection in final evidence.


## T-1165 follow-up, 2026-11-26 14:52:45 UTC

The [fresh generated report](live-demo-flows/20261126T1453Z-follow-up/report.md)
and [raw observations](live-demo-flows/20261126T1453Z-follow-up/evidence.json)
record a separate complete 30-flow run at code
`d591bb9578c95e9d85fb3720180cc724bea0123d`, with production files unchanged from
the reviewed T-1135 snapshot. Origin/main was fetched and merged before the run
(already up to date), and checked again before submission. The audit script SHA-256 is
`8511eead291342cedd274e777340a4c36ddad253aaa239f7724510d5c4feb4f2`.
The evidence records every production source/asset/knowledge hash.

Lead message #1824 independently supplied the expected feed/products hashes shown
above. Before measuring, ordinary dereferenced files were copied from the lead's
durable backup into this worker's `data/live-demo-full/`, and both SHA-256 values
matched independently. The population was exactly 12,538 products / 136,040 variants.
This run again used the supported full genuine JSON export, with optional FTS absent.

| Layout | Before card | After card | Observed SKU/price transition |
|---|---|---|---|
| Desktop | [before](live-demo-flows/20261126T1453Z-follow-up/desktop-licence-before.png) | [after](live-demo-flows/20261126T1453Z-follow-up/desktop-licence-after.png) | 197894 / 1,850 ₽ → 458203 / 2,037 ₽ |
| Mobile | [before](live-demo-flows/20261126T1453Z-follow-up/mobile-licence-before.png) | [after](live-demo-flows/20261126T1453Z-follow-up/mobile-licence-after.png) | 197894 / 1,850 ₽ → 458203 / 2,037 ₽ |

These four unedited card captures were visually inspected: the full selected card,
SKU, price and “Открыть товар” link are visible, including below the long parameter
list on mobile. The observed href changes from
`https://store.softline.ru/kripto-pro/-197894/` to
`https://store.softline.ru/kripto-pro/-458203/`.
The complete original browser response bytes are preserved for
[desktop](live-demo-flows/20261126T1453Z-follow-up/desktop-licence-response.json) and
[mobile](live-demo-flows/20261126T1453Z-follow-up/mobile-licence-response.json).
Their hashes match the response observations, and both variant dictionaries, selected
SKU and displayed numeric prices/link targets are checked by the regression test.
This demonstrates a real selector transition, without asserting that a distribution
SKU is equivalent to an update licence or suitable for a particular purchase.

The strengthened summary ignores cached `cards_ok` and `summary` values. It derives
card counts from actual distinct explained card observations, requires each expected
query/layout exactly once, checks each phase's recorded contents and layout, and
cross-checks licence observations against the same-layout initial flow and variant
SKU, price and URL. Missing/invalid observations appear explicitly in generated prose.
Intact T-1135 evidence still produces 30/30 and complete; emptied historical cards or
placeholder phase rows produce incomplete with concrete diagnostics.

The fresh run recorded 42 original API response observations, including two large
bodies read from the dedicated DevTools observation buffer. No supplementary replay,
replacement, mock or injected response supported this run. All 269 attempted external
requests were images and were aborted. Browser Chromium 156.0.8078.4 closed; the demo
process group exited; a new connection to its port was refused. Desktop was 1440×1000,
mobile was 390×844 viewport emulation. The [artifact manifest](live-demo-flows/20261126T1453Z-follow-up/artifact-hashes.json)
covers screenshots, original response bytes, raw evidence, generated report and server log.

A preceding [sandboxed attempt](live-demo-flows/20261126T1452Z-failed-sandbox/evidence.json)
recorded zero flows and explicit failure because macOS denied Chromium MachPort
registration. Its demo server exited and its listener refused connections. It is
retained as incomplete evidence; the subsequent run used approved execution outside
the sandbox. No historical screenshot or evidence file was overwritten or relabelled.

Reproduce into a fresh directory (the harness refuses to overwrite existing evidence):

```bash
AUDIT_CHROMIUM_EXECUTABLE=/path/to/cached/chrome-headless-shell uv run --offline --no-sync --with playwright python scripts/audit_live_demo.py --out docs/audits/live-demo-flows/new-dated-run
uv run --offline --no-sync pytest tests/test_live_demo_audit.py -q
```

The default output is a new UTC timestamp directory. Historical reports can be
recomputed on a temporary copy with `--render-evidence`; the original archived files
remain preserved. This follow-up is browser integration evidence only. It does not
remeasure final ranking quality, performance, purchase suitability, physical-phone
behavior, external images or genuine website results; their existing owners and
unavailable-evidence limits remain as described in the dated T-1135 review.
