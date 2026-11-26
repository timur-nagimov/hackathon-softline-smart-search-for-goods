# Search page integration and validation

`web/index.html` loads `/app.js` and `/style.css`. The API owner serves these three
files; this task changes no routes or Python settings. No frontend build is needed.
The page fetches `/suggest?q=…` after 180 ms and `/search?q=…&mode=smart|site` on
submission, suggestion selection or mode changes. It sends the same input in both modes.
Runtime assets contain no fixture products, cached results or fallback search implementation.

Search, suggestion, variant and evidence fields follow `docs/architecture.md`.
The agreed site evidence wrapper for API integration is:

```json
{"query":"…","results":[],"recommendations":[],"baseline":{
  "status":"unavailable_no_snapshot","reason":"Нет ручного снимка",
  "source":"https://store.softline.ru/robots.txt","date":"2026-11-26",
  "original_status":"unavailable_no_snapshot"
}}
```

`baseline.status == "available"` means a genuine saved result; all other supplied
statuses display an explicit unavailable message with the supplied reason/source/date.
The API must provide this wrapper for site mode. The UI never synthesizes evidence dates.
The API normalizes a genuine cache's `ok` to `available`, retaining `original_status`,
and derives source/date from the original source_url/fetched_at. Unmapped site rows
with product_key:null appear as labelled observations with their original name and URL;
they receive no fabricated catalogue identity, price or licence selector. An available
empty cache remains a saved empty result rather than an unavailable result.
The example describes a transport contract, not a claim that a snapshot was acquired.

Product sections and explanations come from the API; results and recommendations are
deduplicated by product_key. Changing a variant updates its price, SKU link, image,
availability and repeated parameters. Badges verified for the original selected SKU
are hidden after choosing another SKU unless the badge explicitly identifies that SKU.
Unknown prices display «Цена по запросу». Source links and product/image URLs accept
absolute HTTP(S) only. Catalogue and user text is rendered through textContent.

## Repeatable checks

`bash scripts/check.sh` includes two offline pytest asset/contract checks in
`tests/test_web_ui.py`. The interaction harness in the same file is separate from
pytest because Playwright and its browser are validation tools, not application or
project dependencies. It needs a Python with Playwright installed and its matching
Chromium cache; no project dependency/lockfile changes are required.

```bash
python tests/test_web_ui.py --browser
```

On the validation runner the exact one-shot command was:

```bash
PLAYWRIGHT_BROWSERS_PATH=/Users/nagimov-timur/Library/Caches/ms-playwright /Users/nagimov-timur/micromamba/bin/python3 tests/test_web_ui.py --browser
```

The browser needs macOS process communication outside the filesystem sandbox. Every
request is intercepted by the test harness: the real page assets are served at a test
origin and explicitly synthetic fixture API responses are fulfilled locally. No server
starts and the browser closes in finally, including on assertion failure. These are UI
interaction results, not full-feed, live-site or ranking quality measurements.

Verified on 2026-11-26 with Chromium headless:

- A1: one-character input opens query/category/product groups; arrows and Enter search
  the selected query; mode changes preserve text; four distinct explained cards remain
  after duplicate input rows; recommendation reason/caveat/source/date render; selecting
  another licence changes unknown price to 1,234 RUB, 5.0 parameters to 4.0 and SKU URL;
  SKU-specific badge claims disappear; injected HTML stays literal and unsafe URL protocols
  create no executable image/link. Escape dismisses suggestions; initial ArrowUp selects
  the final suggestion.
- A2: delayed older response cannot replace a newer query, even with AbortSignal ignored;
  a delayed suggestion cannot reopen after Escape; site unavailability includes its
  evidence date; an available unmapped cached row retains its original safe text and URL
  without an invented product key, price or variants; an available empty cache is not
  labelled unavailable; HTTP errors and empty input have readable messages; at 360px cards and
  search controls remain usable without horizontal page overflow. No page errors occur.

Real API/demo/index integration remains T-1014's responsibility. The browser fixture
checks the page against the fixed API shapes; it does not replace API integration tests.
