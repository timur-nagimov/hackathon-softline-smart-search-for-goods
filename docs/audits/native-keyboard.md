# Native licence keyboard audit — 2026-11-26

**Headed native type-ahead selection worked.** In Chromium 148.0.7778.96 on
macOS 26.6.2 arm64, automated keyboard `b` and `c` changed the real HTML select
to the second and third synthetic licence options, respectively. The visible SKU,
price and outgoing link changed together. Arrow/End attempts did not change the
selection. This is browser-generated keyboard event testing, not physical human
keyboard testing or a guarantee about OS popup navigation.

**Screen-reader announcements remain unavailable.** No actual spoken output was
measured. Visible status text, ARIA attributes and trusted browser events are not
substitutes for listening to a screen reader.

## Scope and reproduction

This audit serves unchanged `web/index.html`, `web/app.js` and `web/style.css` from
the checkout. Every `/search` and `/suggest` response is explicitly SYNTHETIC.
There is no real catalogue, API/search implementation, ranking, baseline or demo
integration claim. No application code, settings or dependencies were changed.

Run from the repository root with an installed Playwright Chromium revision 1223
and a macOS session permitting a headed window:

```sh
PLAYWRIGHT_BROWSERS_PATH=/Users/nagimov-timur/Library/Caches/ms-playwright uv run --offline --no-project --python 3.13 --with playwright==1.60.0 python docs/audits/native-keyboard/replay.py
bash scripts/check.sh
```

Python 3.13.4 and Playwright 1.60.0 are isolated validation tools managed by uv;
the application remains in its committed uv environment (Python 3.15.0 here).
The runner already had the matching browser. Playwright was acquired into uv's
cache using `uv run --no-project --python 3.13 --with playwright==1.60.0 python
-c "import sys, playwright; print(sys.version); print(playwright.__file__)"`.
No project manifest or lockfile edits were needed. Other machines must prepare
that isolated tool environment/browser before the offline replay.

Final replay: **2026-11-26 13:18:13 UTC**, HEAD
`e3afdfe4f11b262373e13b0d58c4f464b6ae800b`, after merging origin/main
`e72a99c8a2d21433cbd82163a62c9893c2c1eb55` (merge commit `1d647da`). Exact asset
SHA-256 values, browser/OS, synthetic variants and per-key observations are in
[evidence.json](native-keyboard/evidence.json). The replay uses
`chromium.launch(headless=False)` with a fresh temporary browser profile and
1280×900 viewport. Screenshots show synthetic data only.

[replay.py](native-keyboard/replay.py) binds an ephemeral `127.0.0.1` port and
aborts page requests outside that origin. Navigation is setup automation;
interaction uses `page.keyboard` exclusively. No click, scripted focus,
`select_option`, value assignment or synthetic DOM change dispatch is used.
Application initialization naturally sets its own default selection. Audit
JavaScript only reads DOM state and installs event observers. No global
accessibility tool or desktop setting was enabled.

## A1 — Headed native selection outcomes

For **each row** below, navigate afresh, Tab to the brand, Tab to `Что ищем?`,
type `synthetic-keyboard`, Enter, wait for four fixture cards, then Tab three
times through submit and checked search-mode radio to the first native select.
The replay asserts select focus before sending the listed keys. All rows start
at option 0: `Alpha SYNTHETIC new`, SKU `synthetic-new`, `Цена по запросу`, link
`https://example.invalid/synthetic-new`.

| Keys after focus | Final option / SKU | Visible price | Final link path | Observed outcome |
| --- | --- | --- | --- | --- |
| ArrowDown, Enter | 0 / synthetic-new | Цена по запросу | /synthetic-new | Unchanged |
| Space, ArrowDown, Enter | 0 / synthetic-new | Цена по запросу | /synthetic-new | Unchanged |
| Alt+ArrowDown, End, Enter | 0 / synthetic-new | Цена по запросу | /synthetic-new | Unchanged |
| End, Enter | 0 / synthetic-new | Цена по запросу | /synthetic-new | Unchanged |
| `c`, Enter | 2 / synthetic-team | 12 345 ₽ | /synthetic-team | Changed on `c`; Enter retained selection |
| `b`, Enter | 1 / synthetic-renew | 9 876 ₽ | /synthetic-renew | Changed on `b`; Enter retained selection |
| `c`, Enter, `a`, Enter | 2 / synthetic-team | 12 345 ₽ | /synthetic-team | `c` changed selection; immediate `a` did not return to option 0 |
| Space, ArrowDown, ArrowDown, Enter | 0 / synthetic-new | Цена по запросу | /synthetic-new | Unchanged |

Every final link uses `https://example.invalid`; links were inspected, not opened.
Both successful cases log `keydown`, native `input` and `change`, then `keyup`
with `isTrusted=true` on the SELECT. The replay asserts those change events and
the expected option indices for `b`/`c`, plus matching visible SKU, price and URL
after **every key**. `isTrusted` describes browser event dispatch and does not
prove human physical interaction. Page JavaScript errors: none.

- [Third SKU screenshot](native-keyboard/headed-synthetic-team.png).
- [Second SKU screenshot](native-keyboard/headed-synthetic-renew.png).
- [Final unchanged ArrowDown case](native-keyboard/headed-final.png).

The failed Arrow/End attempts reproduce the earlier automation limitation even
in a headed window. This finite observation does not establish a product
keyboard-navigation defect. No actual OS popup selection or physical keypress
is claimed. The quick `c` → `a` sequence also stayed at option 2; type-ahead
buffer timing was not separately investigated. No programmatic fallback obscures
any of these results.

## A2 — Announcement limits, defects and cleanup

VoiceOver binaries were found read-only at
`/System/Library/CoreServices/VoiceOver.app/Contents/MacOS` (`VoiceOver` and
`VoiceOverStarter`). This runner exposes a shared macOS user desktop and no
isolated assistive-technology session or speech capture. Starting/enabling
VoiceOver there could change the user's session, outside this task's constraints.
It was not started; no global setting, permission or accessibility tool was
enabled. Availability of the binary establishes no announcement behavior.

Keyboard submission of `synthetic-slow` visibly produced
`Ищем «synthetic-slow»…`, then `«synthetic-slow» · 4 продуктов`.
Submission of `synthetic-error` visibly produced
`Не удалось выполнить поиск (HTTP 503). Попробуйте ещё раз.`
The replay asserts loading/results/error transitions and records `role=status`
and `aria-live=polite` as DOM observations only. No accessibility-tree dump,
speech transcript or announcement-success claim is supplied. Initial loading,
completion, failure and licence-change **spoken announcements are all unverified**.

No new actionable product defect was established in this scope. Prior audit
defects and their assigned T-1057/T-1058 fixes remain tracked separately in
[the UI audit](ui-accessibility.md); this report does not validate those fixes.
Do not label the unchanged native popup automation attempts as a proven product
failure without a physical or otherwise independently supported reproduction.

The first sandboxed invocation of the exact replay command above failed before
opening a page: Chromium's macOS Mach `bootstrap_check_in` returned
`Permission denied (1100)`, Crashpad could not open its settings, and the process
exited with SIGABRT. [sandbox-launch.json](native-keyboard/sandbox-launch.json)
retains the full error and attempted browser command. Playwright recorded process
exit and temporary-directory cleanup; no browser was returned to close
(`browser_closed=null`). Its loopback server closed and refused connections.
The final successful replay ran outside that filesystem sandbox to permit macOS
browser IPC; no desktop accessibility setup was changed.

Successful runs always close their owned browser in `finally`, then shut down
the server, close the socket and join the serving thread in the outer `finally`.
Final evidence records `browser_closed=true`, `server_closed=true` and
`port_refuses_connection=true`. No browser/server is intentionally left running.
No unrelated user browser or process was touched.

Project validation after the main merge: `bash scripts/check.sh` passed ruff and
**604 pytest tests**. The headed replay exited 0 with its A1 native selection and
A2 explicit speech-unavailable assertions. Audit assertions live in the owned
standalone replay, outside default pytest collection; no shared test file was
changed. The complete owned diff was reviewed. No wiring change was needed.

Remaining validation: physical keyboard/OS popup behavior and real screen-reader
speech need an authorized isolated or human-assisted session. Real API/catalogue
integration remains outside this synthetic static-asset audit.
