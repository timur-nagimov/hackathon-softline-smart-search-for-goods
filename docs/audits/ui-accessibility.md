# Static search UI keyboard and rendering audit — 2026-11-26

The actual `web/index.html`, `web/app.js` and `web/style.css` were exercised in
Chromium 148.0.7778.96 at 1280×900 and 360×780. All `/search` and `/suggest`
responses were explicitly **SYNTHETIC** HTTP fixtures. No real catalogue, ranking,
API integration, website cache, measured search quality or production latency is
validated by this audit. No product code was changed.

Audited main: `a9aff1d60e75309500650e0f91aa981ff1a4535f`; last web asset commit:
`f3564e5da3c559639131efb983a97160bf348f7a`. The evidence replay started at
2026-11-26 12:56:17 UTC on audit branch HEAD
`4e48c6721a386dffb61492ae78125c4e40353424`, with the additional evidence-capture
changes now committed alongside this report. Assets match that main revision.
`git fetch origin main` followed by `git merge origin/main` reported already up to date.

The prior checks in [UI validation](../ui-validation.md) and
`tests/test_web_ui.py` were read before the audit. Those already cover duplicate
cards, response races, basic suggestion arrows, SKU updates, unsafe URLs, cache
unavailability and a short-query mobile layout. The findings below add distinct
reproductions; existing integration work is linked separately.

## Reproduce and evidence

From the repository root, with Playwright and its matching Chromium installed:

```sh
PLAYWRIGHT_BROWSERS_PATH=/Users/nagimov-timur/Library/Caches/ms-playwright /Users/nagimov-timur/micromamba/bin/python3 docs/audits/ui-accessibility/replay.py
bash scripts/check.sh
```

The replay is a standalone validation tool, outside pytest's default collection;
it adds no application dependency. This runner's browser tool uses Python 3.9;
the application/check environment remains uv-managed Python 3.15. Browser launch
needed execution outside the filesystem sandbox for macOS Mach-port IPC. Initial
sandbox launch failed before opening a browser; its local server was closed.

[Replay](ui-accessibility/replay.py) serves the checkout's actual assets using a
temporary `ThreadingHTTPServer` bound only to `127.0.0.1` on an ephemeral port.
Requests outside that origin are aborted. Its API handler returns only fixtures
marked SYNTHETIC; it does not import or call the application API/search pipeline.
All user interactions use keyboard events except the explicitly identified native
select fallback. Setup navigation, viewport changes and DOM observations are automation.

[Evidence JSON](ui-accessibility/evidence.json) records browser/version/revisions,
request query/mode pairs, exact payload, observations and cleanup. The final origin
was `http://127.0.0.1:58359`; `browser_closed` and `server_closed` are true. Browser
close is in `finally`; server shutdown, socket close and thread join are in an
outer `finally`, including assertion failures. No server remains running.

Screenshots show synthetic data only:

- [Desktop results and focus](ui-accessibility/desktop.png).
- [Mobile suggestions with final option active](ui-accessibility/mobile-suggestions.png).
- [Mobile results with literal heading overflow](ui-accessibility/mobile-results.png).
- [Chromium accessibility snapshot](ui-accessibility/accessibility-tree.txt).

## A1 — Observed interaction and accessibility

| Flow | Exact action and observed outcome |
| --- | --- |
| Keyboard entry and focus | On initial load, Tab focuses brand; another Tab focuses combobox named `Что ищем?`. Computed focus outline is blue `rgb(41, 103, 172) solid 3px`, and `:focus-visible` is true. Tab subsequently reaches named `Найти` submit, checked `Наш поиск` radio and first licence select. Select also has a 3px blue outline. |
| Grouped suggestions | Type `ж`; 14 options appear in three named groups: Запросы, Категории, Продукты. ArrowUp selects last option; ArrowDown wraps to first. `aria-selected` and `aria-activedescendant` identify the active choice. Escape hides the popup; see D1 for its query-clearing side effect. |
| Suggestion selection | Type `Ω`, ArrowDown, Enter. Input becomes `SYNTHETIC query ` plus the payload below, popup closes, four cards render, and input retains focus. |
| Licence control | Tab through submit and radio to first select. Its accessible name is `Вариант лицензии / комплектации`; all four selects share that name (D4). Native End left selection at index 0 in this headless macOS run. Separate earlier ArrowDown/Enter and ArrowDown/End/Enter attempts also left it unchanged. This is an unresolved native-menu automation limit, not evidence of a product keyboard failure. A recorded `select_option("1")` fallback verified change handling: unknown price → 9,876 RUB, version → 7.1, link → `https://example.invalid/synthetic-renewal`, SKU-specific badge hidden. Physical keyboard/native-menu selection still needs a headed check. |
| Same-query toggle | Shift+Tab from select reaches radio; ArrowRight selects `Как сейчас на сайте`. Captured request keeps the identical malicious query and sends mode `site`; unavailable message includes supplied literal reason/source/date. Radio retains its accessible label and checked state. |
| Loading | Keyboard-submit `slow`; fixture delays 600ms. Live status reads `Ищем «slow»…` before four results appear. This verifies visible loading only, not latency. |
| Empty/error/clear | `empty` shows `Продукты не найдены`; `error` submit shows HTTP 503 retry text. Ctrl/Meta+A then Backspace clears results and shows `Введите запрос`; Enter on empty keeps that message. Error class persists until submit (D3). Type `error` without submitting: suggestion HTTP 503 shows `Подсказки недоступны`, preserving the usable input. |
| Saved site states | In site mode, `cache ` plus payload returns an unmapped literal observation without invented SKU selector, price or unsafe source link. `cache-empty` displays `0 наблюдений`, distinct from unavailable. These are synthetic transport states, not genuine snapshots. |
| Narrow mobile | At 360×780 type `мобильный ` plus payload; ArrowUp activates and scrolls to the last of 14 suggestions; Enter selects it and renders four one-column cards. Final option bounds are x=19, y=628.45, width=322, height=151.95. Long literal heading text increases document width to 441px (D2); cards and controls retain their narrow layout. |

Live status has role `status`/`aria-live=polite`; query, submit and both mode
controls have accessible names in Chromium. This is a DOM/browser accessibility
audit, not a screen-reader announcement, contrast or physical touchscreen audit.

## A2 — Literal text and URL safety

Exact payload used in query/product/explanation/section/badge/parameter/evidence
and synthetic cache strings:

```text
<img src=x onerror="window.auditExecuted=1"><script>window.auditExecuted=2</script>
```

Replay actions: type `ж` to show suggestions, select first suggestion using
ArrowDown/Enter, change mode with ArrowRight, submit `cache ` plus that payload,
then repeat product selection at mobile width. Synthetic picture/source/product
URLs additionally contain `javascript:window.auditExecuted=N` and
`data:image/svg+xml,<svg onload='window.auditExecuted=4'/>`; unmapped cached URL is
`data:text/html,` plus the payload.

Observed: markup appears as literal text in headings, explanations, suggestions,
understanding and evidence. The unmapped cache heading exactly equals the payload.
Its unsafe URL yields no link; no price or licence is invented. `window.auditExecuted`
remains undefined before leaving desktop/cache flows and at mobile completion.
No injected image/script nodes appear in results/understanding; no javascript/data
anchors are created; invalid pictures become `Нет фото`. Page-error list is empty.
This finite payload set establishes safe outcomes for these tested flows; it is
not an exhaustive security assessment. D2 is a layout failure with inert text.

## A3 — New defects to assign

DEFECT D1 (medium) — `web/app.js` input keydown Escape handler and `web/index.html` search input: start fresh, Tab twice, type `ж`, wait for suggestions, ArrowUp/ArrowDown, Escape. Actual: popup closes **and query becomes empty**, recorded as `escape_query: ""`. Expected: Escape dismisses the open combobox popup while retaining the entered `ж`; query clearing remains an intentional separate action. Chromium's native `type=search` Escape default is not prevented by the handler.

DEFECT D2 (medium) — `web/style.css` `.result-section h2`: at 360×780, submit a synthetic response whose section is `SYNTHETIC section ` plus the exact payload above. Actual: section heading's unbroken literal text overflows, document scrollWidth=441 while innerWidth=360. DOM text-range inspection isolates H2; cards themselves stay within the viewport. Expected: long untrusted section text wraps within the viewport. Repro and screenshot are in the replay/mobile-results evidence.

DEFECT D3 (low) — `web/app.js` input-event status update: submit `error` to receive synthetic 503, then Ctrl/Meta+A and Backspace without another submit. Actual: neutral `Введите запрос для поиска.` retains `class="error"` and red error styling. Expected: clearing/editing the failed query resets the error presentation with the neutral status. Evidence key: `clear_after_error_status_class`.

DEFECT D4 (low, accessibility) — `web/app.js` card licence-label construction: render four named products and inspect the selects' accessible names / controls list. Actual: every name is only `Вариант лицензии / комплектации`, with no product association in that name; the accessibility snapshot shows four identical combobox labels. Expected: each select's accessible name also identifies its product so the correct licence control can be located independently of visual card context. The visible product heading provides visual context but is not referenced by the select's label.

No product fixes are authorized by this audit. Lead should assign these affected
paths to follow-up tasks. Existing T-1014 owns live API/assets/index integration
and real demo smoke; T-1052 owns STATUS and the full demo audit. Those known gaps
are not new defects here. A headed native-select check and screen-reader testing
remain unverified, with no claim that the headless fallback proves keyboard selection.

Project validation: `bash scripts/check.sh` passed: ruff clean and **586 pytest
tests passed in 21.54s**. The standalone audit replay also exited 0. No runtime,
shared manifest, existing test or wiring file changed.
