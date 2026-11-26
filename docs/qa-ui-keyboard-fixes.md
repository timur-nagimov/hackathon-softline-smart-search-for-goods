# Search keyboard and licence fixes: T-1057

Validated 2026-11-26 with Chromium 148.0.7778.96. Scope: SPEC F7/AC11,
task acceptance A1–A3. Runtime changes are confined to `web/app.js`.
No shared wiring, CSS, HTML or API changes.

`tests/test_web_keyboard_regressions.py --browser` serves the checkout's real
`index.html`, `app.js` and `style.css` on a temporary loopback HTTP server.
All search/suggest responses and licence rows are explicitly **synthetic**;
these checks make no catalogue, ranking, live API or website-baseline claims.
External browser requests are blocked. Browser and server close on completion
or failure. Browser tests are a separate one-shot command, matching the existing
UI validation workflow; the locked pytest environment does not require Playwright.

Reproduce with an existing Python containing Playwright and installed Chromium:

```sh
PLAYWRIGHT_BROWSERS_PATH=/Users/nagimov-timur/Library/Caches/ms-playwright /Users/nagimov-timur/micromamba/bin/python3 tests/test_web_keyboard_regressions.py --browser
PLAYWRIGHT_BROWSERS_PATH=/Users/nagimov-timur/Library/Caches/ms-playwright /Users/nagimov-timur/micromamba/bin/python3 tests/test_web_ui.py --browser
bash scripts/check.sh
```

The first command reproduced all three failures before the fix:

| Acceptance | Before | After |
| --- | --- | --- |
| A1 | Native `type=search` Escape cleared `ж`. | Escape cancels the default action and closes suggestions. Both `ж` and novel `резервная копия Ω` retain input value, focus, collapsed ARIA state and no active descendant. Subsequent typing, navigation and Enter selection work. |
| A2 | Editing after HTTP503 left neutral instructions with `class=error`. | Editing and clearing without submit reset the error class and status. A later HTTP503 still renders an error; successful retry renders four results and a neutral status. |
| A3 | Four selectors shared a generic accessible name. | Exact accessible-name lookup uniquely identifies each product selector, including a literal HTML attack string. Visible labels are unchanged. Selecting an actual listed variant changes only its card's price, SKU, link and badge visibility; switching back restores the original state. Other cards keep their variants and badges. No injected image/script executes. |

The existing one-shot `test_web_ui.py --browser` also passed: cancellation-independent
serial guards, stale results and suggestions, site-mode unavailable/available-empty
states, URL/text safety, recommendation deduplication, variants and 360px rendering.
After merging main, `bash scripts/check.sh` passed ruff and all 604 pytest tests
in 15.00 seconds. The full owned diff was reviewed and `git diff --check` passed.
Native macOS Chromium initially failed to launch inside the sandbox with a
Mach-port permission denial; the recorded browser checks ran with approved
execution outside that sandbox.

Implementation commits: `716d73c` adds the regression command; `2294ca2` applies
the fixes. Latest `origin/main` (`e72a99c`) was merged before final verification.
This task does not validate real API/index integration; that remains T-1014's scope.
