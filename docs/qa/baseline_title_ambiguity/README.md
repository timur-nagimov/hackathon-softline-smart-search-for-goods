# T-1391 cached title and SKU ambiguity audit

Interface: `tests/test_baseline_title_ambiguity.py` consumes the explicitly synthetic
`inputs.json` here. It calls the existing `import_saved`, `Capture.get`,
`WebsiteBaseline.observation/evaluate_queries`, `metrics.evaluate`, and actual
`GET /search?q=…&mode=site` via TestClient. No production interface changed.

Status: **blocked; A1 HTTP regression fails strictly**. A separate production owner
must repair current-catalogue title ambiguity at site replay before this task can
pass. Lead notified immediately in agflow #4055 and assigned repair dependency
T-1398 in #4069/#4070. Do not skip, xfail or weaken the regression.
Canonical verification/publication also awaits explicit actual-runner
serial admission under lead #4035/#4039.

All names, catalogue entries, SKUs, prices, URLs and dates in these controls are
synthetic. No site request occurred; this is zero genuine website observations
and supplies no current-main quality certificate or commercial/SKU suitability claim.

## Inputs and expected behavior

`inputs.json` contains the complete six-product catalogue and ordered original
JSON observations. Models use the real Product/Variant schema; `import_saved`
creates the normal dated cache record, exact-query source URL, copied original
and SHA-256 binding. The saved timestamp includes its original `+03:00` offset.

| Acceptance | Novel control | Expected | Actual |
| --- | --- | --- | --- |
| A1 | Import Archive when unique; replay after a second product has the same case/whitespace-normalized title; both catalogue orders | Unknown identity, source untouched | Adapter passes both orders; HTTP returns stale `group:synthetic-duplicate-a` |
| A1 | Missing Pro 2023 vs available Pro 2021/2024, missing Home 2021 vs Home 2024, exact SKU URLs pointing to conflicting titles | Four unknown rows retained | Import and adapter pass |
| A1 | Variant-only Enterprise 2024 title plus exact variant URL; parent product has another name | Do not infer a product from SKU URL/name | Unknown, passes |
| A2 | Unique normalized Pro 2024 title has an unrelated URL; four unknown rows precede it | Name-only product mapping is allowed by SPEC F8, with no SKU/stock/price/relevance claim | Exactly one mapped product, original rank 5, passes adapter and HTTP |
| A2 | Source product contains available SKU, price, currency, article and category | Never enrich saved observations with those unobserved fields | Exact output key sets, source/date/hashes and bytes pass |
| A2 | Score rank-5 supported product behind four unknowns | Hit@1=0, Recall@4=0, MRR=0.2 | Passes; unknowns do not silently compress away |

The collision record was legitimately mapped at import time. No cache corruption,
injected product key or unverified original is needed to reproduce the HTTP defect.
`WebsiteBaseline` recomputes mapping against the current catalogue; API
`_site_response` copies stored `row.product_key` without that current title check.
The original dated title/URL still must survive any repair. Unknown identity may
use HTTP `null` or the adapter's `unmapped-site:` placeholder, never a real key.

Existing tests read first: `test_baseline.py` (simple duplicates, unique exact
title, invalid evidence and mixed-cache selection), `test_baseline_capture.py`
(unique mapping and import), `test_baseline_cache_integrity.py`,
`test_capture_cached_rows.py`, `test_capture_cache_provenance.py`, and
`test_web_site_observations.py` (T1289 row-order/duplicate presentation).
The new collision follows catalogue evolution after a valid unique import;
it is distinct from T1347 HTML parsing, T1349 provenance and T1367 IO privacy.

## Executed evidence

Runner hostname: `nagimov-timur-x`. Production base:
`ab5141a4559901e5c89a83eb837e9988637c30d8`. Test/input commit:
`9b73cc495ea9a2e51e2ac1d65dfb4bc90dbebef6`.

```bash
.venv/bin/python -m pytest tests/test_baseline_title_ambiguity.py -q --tb=short
# exit 1: 1 failed, 4 passed, 1 existing Starlette warning in 8.20s

.venv/bin/ruff check tests/test_baseline_title_ambiguity.py docs/qa/baseline_title_ambiguity/reproduce.py
# exit 0: All checks passed!

.venv/bin/python docs/qa/baseline_title_ambiguity/reproduce.py
# exit 0: complete import/adapter/HTTP responses and hashes; both caches unchanged
```

`focused-initial.log` retains the strict failure. A subsequent formatting-only line
wrap fixes the initial E501 lint finding; no assertion changed. `actual.json`
retains the complete one-shot responses (temporary paths omitted, original and
metadata hashes retained). The reproduction script exits after recording evidence;
pytest is the strict pass/fail oracle. This audit uses no listening server,
installation, full feed/index, frozen-data edit or full-suite run.

Canonical `bash scripts/check.sh`: **not verified**, prohibited without explicit
actual-runner serial admission. The focused failing case independently prevents
acceptance even when that admission becomes available.

## Handoff

1. Assign the production mapping repair separately; preserve the strict new oracle
   and original cached title/URL/date/order/bytes. Resolve title identity against
   the current catalogue without inferring actual SKU compatibility from a title.
2. After the repair is integrated, merge origin/main and run these focused tests.
3. Obtain actual-runner serial admission, run unfiltered `bash scripts/check.sh`,
   inspect the full owned diff, then submit all committed work if green.

gap: A1 HTTP stale identity requires a separately owned production fix.
gap: Canonical check and publication require explicit actual-runner admission.
