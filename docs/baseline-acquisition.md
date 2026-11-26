# Genuine website evidence acquisition audit

Audited **2026-11-26** by **agent:A-1025**, starting at repository revision
`db2f0fd`. This audit covers this task's checkout, including ignored `data/`
and all HTML/JSON/image/HAR/MHTML candidates outside environment and Git files.
No external supplied-artifact directory or attachment was provided. It does not
claim that artifacts cannot exist elsewhere.

**The website comparison remains unavailable; AC-9 is not complete.** The
contract's unresolved-inventory alternative is used. No automated `/search/`
request, manual browser collection, captcha workaround or generated screenshot
was performed by this task.

| Required evidence | Observed | Outstanding |
| --- | --- | --- |
| At least 100 distinct frozen test responses | 0 supplied usable responses | Minimum shortfall 100; all 169 frozen test queries missing |
| Dated source and collector for each response | None supplied | Actual timezone-aware capture time, exact source URL, collector, raw file and SHA-256 |
| Conservative product mapping against index | 0 verified mappings; `data/index/products.json` absent | Genuine responses and full index before mapping review |
| Genuine server-before screenshot | Both original and verified paths absent | Original PNG, date, source, collector, hash and visual inspection |
| Genuine HTML selector validation | No saved genuine HTML supplied | Product and explicit-empty markup validation against original pages |

The exact missing inventory is
[`missing-test-queries.csv`](../tests/fixtures/baseline_imported/missing-test-queries.csv).
It preserves all 169 `split=test` query IDs, strings and order, with intended
source URLs and explicit `missing_not_supplied` status. It is a collection
inventory, not a baseline cache. The frozen corpus SHA-256 is
`c8f7c5f369a0f205c0f1249d47795555e2fd85c5c251f5383abcd9296884239c`;
the [machine-readable audit](../tests/fixtures/baseline_imported/audit.json)
also hashes the inventory. Do not silently change this cohort or replace blocked
queries with easier queries. `astra linux` and `max patrol` belong to test;
`сервер` and `365` belong to dev. The server screenshot is a separate demo
requirement and cannot count toward 100 test responses.

The only supplied website evidence is the genuine
[robots policy](../tests/fixtures/baseline/robots.txt), its earlier response
headers, and [server-denied record](../tests/fixtures/baseline/server-denied.json).
The latter records robots retrieval at `2026-11-26T11:56:54.302556+00:00`,
HTTP 200 for robots, `allowed: false`, `status: unavailable_robots`, and
`http_status: null` for search. The robots raw SHA-256 is
`37095455e0a2a30a6055b17aa8116509a0f80baa6452ca80b13a13c2d20c7ec1`.
Its empty results array does not mean the website returned no products.
The SPEC's 414-results observation is a supplied narrative, not a saved page
or screenshot available to this audit. No product names have been transcribed
from that narrative into website evidence.

## Manual acquisition handoff

1. A person with authorized ordinary browser access collects the frozen test
   queries from the inventory. Retain exact query strings and IDs. Follow site
   rules, stop on a challenge or rate limit, and do not automate the denied path.
   Collect at least 100 distinct test queries; collecting all 169 avoids a
   convenience sample. Report the exact acquired cohort and remaining coverage.
2. For each query, save the original page and ordered visible top ten product
   names and actual links (or all rows when fewer). Record exact source URL,
   timezone-aware actual capture time and collector. A genuine empty page needs
   the original visible empty-state evidence. Preserve originals unchanged.
3. Use T-1005's offline importer. The following is an argument template, not an
   observed capture; substitute real values and an existing catalog index:

   ```sh
   uv run --offline --no-sync python scripts/import_baseline.py SAVED_PAGE.html \
     --query 'EXACT_FROZEN_QUERY' \
     --source-url 'EXACT_HTTPS_SEARCH_URL_WITH_QUERY' \
     --fetched-at 'ACTUAL_ISO_TIMESTAMP_WITH_TIMEZONE' \
     --saved-by 'ACTUAL_COLLECTOR' \
     --catalog data/index/products.json --cache data/baseline/manual
   ```

   The importer makes no requests, preserves the raw hash and refuses overwrite.
   Keep prior denied evidence separate. Validate HTML extraction against the
   original visible ordered rows before accepting `status=ok`. Product selectors
   (`product-name`, `product-title`, `catalog-item__name`) and explicit-empty
   selectors (`search-results-empty`, `search-no-results`) currently have only
   synthetic verification. If real markup fails, send the saved input path/hash
   and exact importer command to the lead for a T-1005 code fix. An ordered JSON
   transcription of real names and HTTPS links is supported; retain its original
   page and provenance for review. Never construct missing rows.
4. Inspect mapping against the exact index used for evaluation; record its hash.
   The importer accepts only unique exact names after case/whitespace folding.
   Preserve truncated, ambiguous and unmatched names, URLs and ordering with
   `product_key: null`. Do not infer identity from URL similarity, expected test
   labels or fuzzy names. Report mapped and unmapped counts separately; unresolved
   mappings require review before product-level quality comparisons.
5. For `сервер`, separately save an actual browser screenshot showing the query
   and visible results. T-1005 owns `docs/assets/server-before.png`. Record its
   actual time, exact source, collector and SHA-256 in the acquisition audit.
   Visually inspect the supplied image before placing a verified copy at
   `docs/assets/server-before-verified.png`; record what is actually visible.
   Do not recreate, render or generate a substitute from the SPEC observation.
6. Send T-1012 the accepted manual cache root, exact query cohort, source/index
   hashes, mapping audit and remaining gaps. Only genuine `status=ok` responses
   can enter website quality comparisons. `unavailable_*` and uncollected queries
   remain missing, with coverage shown independently. Thirty manually saved
   pages mentioned as a contingency in SPEC do not meet the 100-query F8 target.

## Reproduce the audit checks

```sh
uv run --offline --no-sync pytest tests/fixtures/baseline_imported -q
bash scripts/check.sh
```

The audit tests compare the complete inventory with the frozen corpus, verify
the genuine robots hash and denied record, and run the real capture `main()`
offline for the entire test split with transport forbidden. This demonstrates
missing-evidence handling, not collection or website quality. No server is left
running. The acquisition and mapping gaps remain assigned to the lead/source
collector; importer fixes belong to T-1005 and evaluation belongs to T-1012.
