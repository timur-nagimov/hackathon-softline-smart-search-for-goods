# Long section heading regression (T-1058)

The only runtime change is `overflow-wrap:anywhere` on `.result-section h2` in
`web/style.css`. It allows an unbroken heading to wrap without truncation. Existing
font sizes, spacing, responsive card columns and focus outlines remain in place.
Both result and recommendation section headings use this selector.

`tests/test_web_overflow.py` supplies a temporary HTTP server on an ephemeral
127.0.0.1 port. It serves the actual index.html/app.js/style.css and explicitly
synthetic /search and /suggest responses. Other origins are blocked by Playwright.
The browser and server close on completion or failure. This validates rendering,
not the search pipeline, catalogue, website baseline or ranking quality.

Run the one-shot browser assertions with the runner's existing QA tools:

```bash
PLAYWRIGHT_BROWSERS_PATH=/Users/nagimov-timur/Library/Caches/ms-playwright /Users/nagimov-timur/micromamba/bin/python3 tests/test_web_overflow.py --browser
```

Playwright/Chromium are optional validation tools, following test_web_ui.py; the
project dependency files are unchanged. macOS requires permission to launch the
browser outside the filesystem sandbox for process IPC.

Verified on 2026-11-26 using headless Chromium:

| Measurement | Before | After |
| --- | --- | --- |
| Document scrollWidth at 360px, all fixtures together | 6923px | 360px |
| Document scrollWidth at 1280px, all fixtures together | 6993px | 1280px |
| Literal payload heading scrollWidth at 360px (324px content) | 423px | 324px |
| Long URL heading scrollWidth at 360px | 5114px | 324px |
| Unbroken Unicode heading scrollWidth at 360px | 6905px | 324px |

A1 uses the exact `SYNTHETIC section` literal img/script payload from the contract.
The complete heading text survives, wraps to five lines at 360px, creates no img or
script descendants, and leaves window.auditExecuted unset. A2 also uses a novel
long plain URL, repeated unbroken Cyrillic/Greek text, and a normal Russian
heading. All headings fit at both viewports, including recommendation headings.
Card, select, link, input and search button bounds/content fit the page. The normal
two-card section stacks at 360px and keeps two columns at 1280px. Keyboard Tab
reaches the SKU selector and product link; after scrolling the focused control to
the viewport center, its complete three-pixel focus outline is visible. No page
errors occur. The test does not claim that browser default Tab scrolling always
centers a focus outline next to a very tall heading.

The `--before-fix` option records the overflowing measurements against the original
CSS (commit 1e0b269); it is expected to fail with the fixed CSS. Ordinary pytest
also checks the heading wrapping/safe text contract and preserved layout/focus
rules. The browser assertions provide the actual layout evidence.
