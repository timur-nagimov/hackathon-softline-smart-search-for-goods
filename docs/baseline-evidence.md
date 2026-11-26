# Website baseline evidence

On **2026-11-26 at 11:56:54 UTC**, the real capture command retrieved
[`https://store.softline.ru/robots.txt`](https://store.softline.ru/robots.txt)
(HTTP 200). Its wildcard user-agent group says `Disallow: /search/`.
The dated record in `tests/fixtures/baseline/server-denied.json` retains the
source, response headers, content hash and explicit `allowed: false` decision.
`robots.txt` is the actual response; `robots-headers.txt` records an earlier
direct robots request at 11:53:55 UTC on the same date (header line endings
normalized to LF for the committed text fixture).

No `/search/` request was made. No result names, result counts, metrics or
screenshot were fabricated. `docs/assets/server-before.png` is intentionally
absent. The “414 results / first ten software” observation in SPEC is not a
newly captured baseline and must not be presented as one.

## Capture and replay

```sh
uv run python scripts/capture_baseline.py --query сервер
uv run python scripts/capture_baseline.py --queries data/eval/queries.csv --catalog data/index/products.json
```

The first command was exercised against the real site and reported
`available: 0`, `missing: 1`, `сервер: unavailable_robots` (exit code 2).
Running it again replays the dated cache, including the original capture date,
without a request. Until the policy changes, the CSV workflow records denied
queries without requesting their search pages.

Use the same default `data/baseline/` root for every capture process. Its shared
file lock and timestamp serialize network operations across processes, with
at least two seconds after the previous response, or the applicable longer
robots crawl delay. Robots is fetched once per UTC cache date. Redirects are
not followed; unknown/failed robots responses fail closed. HTTP errors,
network failures and captcha stop the batch and persist a same-day stop marker
so a later invocation does not continue through other queries. There is no
retry, proxy rotation, login or challenge bypass.

The stop check, transport call, response classification and stop-marker write
execute inside the same shared limiter lock. A queued caller rechecks the
persisted stop after acquiring that lock and returns `unavailable_stopped`
without transport, even if it queued before the challenge was observed.
Leading UTF-8 BOMs in robots policies are normalized before rule matching.

Raw HTML, robots and metadata live in dated cache folders. Records contain
`query`, `fetched_at`, `source_url`, `status`, `results`, `robots` and provenance.
Each result contains `name`, `url`, nullable `product_key`. Raw evidence has a
SHA-256 hash and relative filename. Cache metadata and raw files are not for
commit; the small genuine robots/denial fixture is the explicit offline export.

Only `status == "ok"` is usable as a website response. A confirmed empty
response is `ok` with `results: []`; every `unavailable_*` status is missing
evidence. Evaluation/UI consumers must exclude unavailable records from
quality denominators and display coverage separately. Never score them as
zero relevant results. The observed `http_status: null` means the search page
was not requested, not that it returned HTTP 200.

`--catalog` accepts the index `products.json` array with `name` and
`product_key`. Mapping allows unique exact names after case/whitespace
normalization. Ambiguous, shortened, missing or approximate matches retain
`product_key: null`; no URL or fuzzy guess is made. Unmapped actual rows require
review before product-level metrics. Existing dated cache records are immutable
replays; adding `--catalog` does not silently rewrite them.

## Import externally saved genuine results

The importer makes **no network calls**. A person with authorized access can
save a real search page as HTML, or transcribe its ordered top results into a
JSON array of `{"name": "actual visible name", "url": "absolute actual URL"}`.
Retain the original page alongside the transcription for review; empty arrays
are appropriate only for genuinely empty pages. Never import constructed test
rows into the actual evidence cache.

```sh
uv run python scripts/import_baseline.py saved-server.html \
  --query сервер \
  --source-url 'https://store.softline.ru/search/?query=%D1%81%D0%B5%D1%80%D0%B2%D0%B5%D1%80' \
  --fetched-at '2026-11-26T15:00:00+03:00' \
  --saved-by 'actual collector identity' \
  --catalog data/index/products.json \
  --cache data/baseline/manual
```

The date and identity above are argument examples, not claimed collection.
Use the real capture date with timezone. The importer validates the exact
query/source relationship, copies the raw saved file, records its hash, and
refuses to overwrite an existing record. A separate manual root preserves
earlier denied evidence. Point downstream readers explicitly to that root
when manually imported evidence is available.

Imported records say `provenance: manual_import`, retain `saved_by`, and record
`robots.decision: offline_manual_import_no_request`, `allowed: null` and
`http_status: null`. They do not claim automated permission or an observed
HTTP response. Supplied product keys are discarded and recomputed only from
the optional catalog.

The conservative HTML adapter currently recognizes product links with classes
`product-name`, `product-title` or `catalog-item__name`. These selectors are
tested synthetically, **not verified against a live Softline search page**.
Unknown/malformed HTML becomes `unavailable_parse`; save/transcribe genuine
JSON when the adapter does not recognize a real saved page. Captcha becomes
`unavailable_captcha`, never a result. Empty-result text is accepted only inside
`search-results-empty` or `search-no-results` markup; script, style, template,
noscript, hidden and aria-hidden text is excluded. Plain text or an empty-message
string embedded in an upstream-error page remains `unavailable_parse`.
These empty-result selectors also have synthetic coverage only. Verify every
HTML selector against an authorized genuine saved page before using HTML
imports as metric evidence; a successful synthetic parse is not verification.

## Frozen evaluation acquisition plan and missing evidence

Freeze the test split of `data/eval/queries.csv` before collection.
`--queries` reads `query` and optional `split`, selects only `split=test`,
preserves CSV order and deduplicates identical queries. Plan at least **100
distinct frozen test queries**; include “сервер” and organizer cases only if
assigned to that split. Do not replace blocked queries with easier examples.
The command reports planned/recorded/available/missing counts and exits 2 for
incomplete coverage. The eval dataset is owned by another task. At revision
`69a79eb`, the committed CSV contains **169 distinct test queries** (file SHA-256
`c8f7c5f369a0f205c0f1249d47795555e2fd85c5c251f5383abcd9296884239c`).
Use those rows in order as the concrete acquisition manifest; retain their
frozen identities rather than selecting replacements. T-1016 owns closing
the genuine source and screenshot acquisition gap.

Exact acquisition gap reported to the lead:

- **0 usable website query responses** captured; at least **100 distinct frozen
  test query responses** remain required for F8; all 169 test queries in the
  CSV revision identified above currently lack usable site-response evidence.
- A genuine dated “сервер” search screenshot remains required for AC-12,
  saved to `docs/assets/server-before.png` with source/date/collector recorded
  here when received. No screenshot is generated by these scripts.
- HTML selector verification against an authorized saved genuine search page
  remains outstanding. Missing data must remain visible in comparisons.

## Offline verification

`tests/test_baseline_capture.py` exercises the capture and importer entry
points without networking: actual dated robots replay, denied requests,
shared pacing, longer crawl delay, 429/403/redirect/network errors, persistent
stop after captcha/throttling, malformed HTML, conservative name mapping,
CSV test selection, JSON/HTML import and provenance rejection.
Deterministic two-caller regressions check a caller queued before captcha/429,
and a callback-boundary test checks stop persistence before the lock releases.
Parser regressions cover BOM-prefixed robots and empty-message strings in
scripts, hidden containers and upstream-error HTML.

All result HTML and JSON generated by tests are explicitly synthetic and live
only in temporary test directories. Committed baseline fixtures contain real
robots evidence and a denied record, **no synthetic site results**.
