# Actual demo browser audit

This is the T-1135 integration audit of the unchanged product UI served by actual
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

The six synthetic report-validator controls exercise empty, failed, duplicated, unclean,
missing-phase and JavaScript-error observations. They are labelled synthetic and make no
catalogue or browser claim. The separate archived-evidence regression verifies the real
recorded product entry-point run. A seventh control exercises stale-summary rejection
through the actual report CLI.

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
