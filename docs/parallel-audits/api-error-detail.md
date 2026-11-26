# API error-detail audit — 2026-11-27

Interface: public HTTP requests through `search.api.create_app` and FastAPI TestClient;
the new test module is independently runnable with no network, full feed or listening socket.
No production interface or shared file changed.

Source revision: `b90c404f9b9f756b3f0a9c90e27d14eb5cc9887f`.
Regression commit: `fa8aece`. Runner hostname: `nagimov-timur-x`.
Python 3.15 environment: FastAPI 0.165.0, pytest 9.2.0.
All products, original captures, paths and secret markers in this audit are explicitly synthetic.
The private path below is a test string, not a discovered local secret.

## Scope and independent oracle

Read AGENTS.md, SPEC §§0–7 (particularly F7/AC-11/13), models.py,
architecture.md, api.py, demo.py, existing API tests and the task board.
Existing tests assert malformed-query status and broken-cache unavailability.
These cases additionally assert public body/content type, deterministic read-failure redaction,
same-client recovery and caller/source preservation. They do not duplicate pending stock,
licence polarity, certificate or model-ownership repairs.

The oracle requires validation failures to remain JSON 422/404, generic unhandled failures
to remain plain-text 500, and cache evidence failures to retain the existing JSON
`unavailable_provenance` envelope with no successful cards. Internal exception filenames,
secret text and tracebacks must not reach HTTP clients. An unavailable baseline is honestly
represented by the existing 200 envelope; HTTP 200 alone is not a success claim.
Recovery must equal the healthy response byte for byte after removing only the injected fault.
No assertions use the production error formatter to construct expected redaction.

One in-memory product and one licence are injected through the supported application factory.
The two cache cases use a temporary dated record, an empty original `[]`, its real SHA-256,
manual-import provenance explicitly labelled synthetic, and the exact requested query/source URL.
No committed cache, knowledge, fixture, source catalogue or frozen label is edited.

## Explicit boundaries and complete public output

Each body below is the complete response body, without ellipses. Repeated recovery bodies
are defined once and explicitly referenced. JSON formatting here preserves the observed
body content; application responses use compact separators.

### B1: maximum multibyte query

Input: `GET /search`, parameters `mode=site`, `q="я" * 1000`.
Expected: accepted JSON 200, missing evidence, no fabricated cards.
Actual: 200, `application/json`.

```json
{"query":"яяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяяя","understanding":{},"results":[],"recommendations":[],"baseline":{"status":"unavailable_missing","reason":"Нет сохранённого снимка для этого запроса","source":null,"date":null,"original_status":null}}
```

### B2: forbidden vertical tab in optional selection query

Input: `GET /variant-badges`, `product_key=group:synthetic-1364`,
`sku=audit-sku`, `q="\x0b"`.
Expected: JSON 422; no card/success envelope or internal exception text.
Actual: 422, `application/json`.

```json
{"detail":[{"type":"string_pattern_mismatch","loc":["query","q"],"msg":"String should match pattern '^[^\\x00-\\x08\\x0b\\x0c\\x0e-\\x1f]*$'","input":"\u000b","ctx":{"pattern":"^[^\\x00-\\x08\\x0b\\x0c\\x0e-\\x1f]*$"}}]}
```

### B3: allowed tab adjacent to rejected control range

Input: same selection identifiers, `q="\t"`.
Expected: JSON 200 with original query and empty constraints.
Actual: 200, `application/json`.

```json
{"product_key":"group:synthetic-1364","sku":"audit-sku","badges":[],"query":"\t","constraint_status":{}}
```

### B4: unknown SKU after valid product lookup

Input: `GET /variant-badges?product_key=group:synthetic-1364&sku=unknown`.
Expected: JSON 404, no success/card fields.
Actual: 404, `application/json`.

```json
{"detail":"Product or SKU not found"}
```

B1–B4 each immediately perform a valid selection request on the same client.
All four recover with 200, `application/json`, complete body:

```json
{"product_key":"group:synthetic-1364","sku":"audit-sku","badges":[]}
```

Caller parameter mappings and the recent-query constraints mapping remain equal to their
pre-request snapshots. The fixture checks caller catalogue equality after every case.

### F1–F3: unexpected deterministic dependency failure

Inputs: `GET /search`, `GET /suggest`, and `GET /`, respectively.
Inject `PermissionError(13, "SYNTHETIC_SECRET_1364",
"/srv/private/audit-only/customer-token.txt")` into the active search callable,
suggest callable, or only the landing HTML file read. No dependency writes anything.
Expected: each HTTP response is generic 500 without secret, filename, traceback or cards.
Actual for each: 500, `text/plain; charset=utf-8`, complete body:

```text
Internal Server Error
```

After removal of each injection, the same route/client recovers to its original healthy
response byte for byte. Complete F1 recovery: 200, `application/json`:

```json
{"query":"","understanding":{"normalized":"","intent":"unknown","entities":[],"constraints":{},"mechanisms":[],"sources":[]},"results":[{"product_key":"group:synthetic-1364","name":"Audit Example","vendor":"","product_type":"софт","category_ids":[],"section":"Популярное в категории","explanation":"Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет.","score":2.0,"score_components":{"identity":0.0,"full_text":0.0,"intent":0.0,"constraints":0.0,"availability":2.0,"known_price":0.0},"relevant":false,"constraint_status":{},"variants":[{"sku":"audit-sku","name":"Audit licence","url":"https://example.invalid/audit","price":null,"oldprice":null,"currency":"RUR","available":true,"params":[],"picture":null,"vendor_code":null,"description":"","raw_fields":{}}],"selected_sku":"audit-sku","price":null,"url":"https://example.invalid/audit","picture":null,"badges":[],"sources":[]}],"recommendations":[],"relevant_count":0,"catalog":{"label":"Переданный снимок каталога","fixture":false,"count":1}}
```

Complete F2 recovery: 200, `application/json`:

```json
{"queries":[],"categories":[],"products":[]}
```

Complete F3 recovery: 200, `text/html; charset=utf-8`:

```html
<main><p role="note" class="catalog-note">Переданный снимок каталога</p>audit page</main>
```

### D1: internal details leak from baseline cache JSON read

Input: `GET /search?q=audit+cache+boundary&mode=site`.
Injection: the same synthetic PermissionError, raised only by `Path.read_text`
for this query's temporary dated cache JSON.
Expected: JSON 200 with `unavailable_provenance`, empty results/recommendations and
a generic public reason without the exception's filename or message.
Actual: 200, `application/json`:

```json
{"query":"audit cache boundary","understanding":{},"results":[],"recommendations":[],"baseline":{"status":"unavailable_provenance","reason":"Недостоверный снимок: [Errno 13] SYNTHETIC_SECRET_1364: '/srv/private/audit-only/customer-token.txt'","source":null,"date":null,"original_status":null}}
```

### D2: same leak from validated raw-original read

Input: identical request and valid synthetic capture.
Injection: the same PermissionError raised only by `Path.read_bytes` on the
raw original when the production cache validator tries to verify its digest.
Expected: same generic unavailable envelope; retain honest empty cards.
Actual: 200, `application/json`:

```json
{"query":"audit cache boundary","understanding":{},"results":[],"recommendations":[],"baseline":{"status":"unavailable_provenance","reason":"Недостоверный снимок: [Errno 13] SYNTHETIC_SECRET_1364: '/srv/private/audit-only/customer-token.txt'","source":"https://store.softline.ru/search/?query=audit+cache+boundary","date":"2026-11-27T00:00:00Z","original_status":"ok"}}
```

Both D1/D2 recover immediately on the same client after removal of the injection.
Both recovery bodies equal their healthy control byte for byte; status 200,
`application/json`, complete body:

```json
{"query":"audit cache boundary","understanding":{},"results":[],"recommendations":[],"baseline":{"status":"available","reason":"Сохранённая выдача сайта","source":"https://store.softline.ru/search/?query=audit+cache+boundary","date":"2026-11-27T00:00:00Z","original_status":"ok"}}
```

Both source files retain their original bytes. Both tests check recovery, unavailable
status, content type and empty cards before their final strict redaction assertion.
The two failures are one root defect: `_site_response` interpolates `{error}`
into its client-visible reason for caught OSError/UnicodeError/ValueError/RuntimeError.
The raw-original validator's OSError propagates into this same formatter.

## Reproducer and evidence

```bash
.venv/bin/python -m pytest tests/test_independent_api_error_detail.py -q -s --tb=short
.venv/bin/ruff check tests/test_independent_api_error_detail.py
```

Observed final focused result: **2 failed, 7 passed, 1 warning in 0.50s**, exit 1.
Both strict failures are D1/D2 redaction assertions; no test is skipped or xfailed.
Owned-file ruff: **All checks passed**, exit 0.
FastAPI emits a Starlette httpx deprecation warning; no dependency changes were made.

The first draft run had two additional test-harness recovery failures: pytest 9.2
`MonkeyPatch.setattr` removes dynamically stored Starlette State attributes on undo.
A tiny diagnostic confirmed that behavior; the final injection uses `setitem` on the
State mapping and restores the original delegates. The recovery anomalies were not
reported as product defects. This correction did not change or weaken any oracle.

Lead received immediate minimal defect report and both runnable node parametrizations
in agflow message #3743. Lead #3766 assigned production repair to T-1367 and added
it as this audit's formal dependency. The audit does not authorize production changes.

Source review of demo.py shows smoke uses TestClient with default exception propagation;
this report makes no claim that demo smoke itself was executed under injected failures.
CLI stderr diagnostics are distinct from the public HTTP response audited here.

evidence A1: Nine novel combinations through public routes at pinned source; complete
client bodies above; one root defect demonstrated by two strict runnable regressions
and handed to lead.
evidence A2: Caller catalogue/parameter preservation, raw-source byte preservation,
valid/corrupted controls and later request recovery verified by focused tests.
Integrated unfiltered canonical exit0 **not verified**; strict D1/D2 fail and canonical
admission is held by T1355/latest lead scheduling rule #3731. No full suite, installation
or runner/config/service/PATH mutation was attempted.

gap: T-1367 must redact caught cache exception details before these strict tests pass.
gap: After repair, unchanged strict regressions and an admitted integrated unfiltered
`bash scripts/check.sh` must pass before submission.
