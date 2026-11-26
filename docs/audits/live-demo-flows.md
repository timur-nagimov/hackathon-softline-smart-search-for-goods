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

For reporting only, without another browser execution:

```bash
uv run --offline --no-sync python scripts/audit_live_demo.py --render-evidence docs/audits/live-demo-flows/real-run/evidence.json
```

The six synthetic report-validator controls exercise empty, failed, duplicated, unclean,
missing-phase and JavaScript-error observations. They are labelled synthetic and make no
catalogue or browser claim. The separate archived-evidence regression verifies the real
recorded product entry-point run.
