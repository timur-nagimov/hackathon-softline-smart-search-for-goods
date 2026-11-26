# Baseline cache integrity audit

T-1067, 2026-11-26. Scope: offline `Capture.get`, capture CLI,
`import_saved`, and the public pure `search.metrics.evaluate` boundary.
All new result JSON is synthetic and exists only in pytest temporary directories.
It is neither collected website evidence nor a measurement of search quality.

The genuine committed fixture is `tests/fixtures/baseline/robots.txt` with its
dated `server-denied.json`; it proves a robots denial, not an observed empty
search response. There are no genuine imported search results in this audit.

## Existing coverage inspected

`tests/test_baseline_capture.py` already covers real robots replay, pacing,
queued captcha/429 stops, malformed HTML, hidden empty text, exact unique name
mapping, import provenance and cache immutability. The acquisition fixture audit
already verifies the 169 missing frozen test responses. `tests/test_metrics.py`
already rejects duplicate evaluation query IDs and malformed ranking cards,
and distinguishes missing observations from empty rankings. Those tests were
not duplicated. In particular, this audit adds no limiter or network tests.

## Added cases and initial results

Initial revision: `7fc7eab` (capture implementation unchanged at `4924966`).
Run `uv run --offline --no-sync pytest -q tests/test_baseline_cache_integrity.py`.
Initial result: **8 failed, 8 passed**. Ruff passed.

| Case | Public-entry result before owner fix | Required behavior |
| --- | --- | --- |
| Original deleted after successful manual import | `Capture.get` returns `ok`; CLI reports available 1 / missing 0 and exits 0 | Reject or return unavailable; never count usable evidence |
| Original overwritten with different bytes | `ok` despite SHA-256 contradiction | Reject or return unavailable |
| Another query stored under requested query's cache filename | `ok` with foreign query identity | Reject or return unavailable |
| Source URL points to another query | `ok` | Reject or return unavailable |
| Capture date contradicts dated cache folder | `ok` | Reject or return unavailable |
| Cache JSON `null` or `[]` | `Capture.get` returns a non-record object | Explicit rejection or unavailable record |
| Truncated cache JSON | JSON decoding raises `ValueError` | Pass: rejection prevents a false zero |
| Import `[`, `null`, `{}`, `[null]`, or result missing URL | `ValueError`; no observation metadata written | Pass: malformed input is not evidence |
| Explicit `[]` imported with complete synthetic provenance | `ok`, replay unchanged, metrics count an observed empty response | Pass: empty is distinguishable from unavailable |
| Nonempty import with unknown product mapping | `ok` with literal row and null key; metrics raise `ValueError` | Pass: acquisition is available, product quality requires mapping |

These novel mutations go beyond the SPEC examples without inventing a stronger
JSON contract. Duplicate *query identities* here mean a valid observation for
one query placed at another query's cache path; duplicate CSV evaluation IDs
are already covered. Duplicate JSON object members were not classified as a
defect because the documented format does not promise strict duplicate-member
rejection.

## Actionable defects and minimal reproductions

**BCI-1: unverified saved original.** Import a synthetic `[]`, remove the copied
`raw_path` original, and replay the cache through the capture command. The test
constructs that artifact through the real importer, launches the real script
once with sockets forbidden, and exits; no server is started.

```sh
uv run --offline --no-sync pytest -q tests/test_baseline_cache_integrity.py::test_a2_public_cli_rejects_missing_original_without_network
uv run --offline --no-sync pytest -q tests/test_baseline_cache_integrity.py::test_a1_missing_or_hash_contradictory_original_is_not_available
```

Observed CLI output before the fix:

```json
{"planned": 1, "recorded": 1, "available": 1, "missing": 0, "statuses": {"synthetic cache audit / сервер №17": "ok"}}
```

Exit status was 0. Changing bytes instead of deleting the original likewise
returns `ok`. Reported to lead in messages #1476/#1480 with actual one-shot
output. Required fix belongs to the capture script owner, outside audit paths.

**BCI-2: contradictory identity.** Import a valid synthetic observation, change
only `query`, `source_url`, or `fetched_at` in its cache metadata, then call
`Capture.get` for the original requested query/date with transport forbidden.

```sh
uv run --offline --no-sync pytest -q tests/test_baseline_cache_integrity.py::test_a1_duplicate_or_mismatched_cached_identity_is_not_available
```

All three mutations initially returned `status: ok`. Reported in #1483.

**BCI-3: non-object cache metadata.** Write `null` or `[]` to the requested
cache path and call `Capture.get` with transport forbidden.

```sh
uv run --offline --no-sync pytest -q tests/test_baseline_cache_integrity.py::test_a1_malformed_cache_document_does_not_become_zero_results
```

Initially these returned `None`/a list rather than rejecting the metadata or
returning an unavailable record. Truncated JSON already rejects correctly.
Reported in #1483. This shares BCI-1/2's unvalidated cache-hit boundary.

## Evidence limits

An acquired nonempty observation with null mapping is not an unavailable page.
It must retain its literal rows and await mapping review before product metrics;
it must not be transformed into an empty response. The importer-to-evaluator
regression verifies rejection rather than silently scoring a false zero.
No missing genuine evidence was supplied by these controls. HTML selectors
remain unverified against a genuine saved search page, and this audit does not
close the website baseline cohort or screenshot acquisition gaps.

## Initial handoff validation

Merged `origin/main` at `4924966`, reviewed the complete two-file diff, and ran
`bash scripts/check.sh`: ruff passed; pytest reported **717 passed, 8 failed**
in 23.99 seconds. All failures are the strict cache-integrity cases above.
No test was skipped, suppressed, or weakened. The lead assigned the application
fix to **T-1093**, which owns the capture script. After that reviewed fix merges,
merge main again, rerun this audit suite and the full check, and record the
verified result here before submission. A1 remains blocked on that owner fix;
A2 has concrete public-entry reproductions and explicitly synthetic controls.

## Verification after owner fix

Resumed T-1067 after lead message #1520 confirmed T-1093 was reviewed and
merged. Merged `origin/main` at `25f82a5` into this branch as `b4c58ba`;
the capture fix is `0e53da2`. Reviewed the complete two-file audit diff and
the capture implementation change. The 16 original strict audit cases remain
unchanged; no assertions were weakened or suppressed.

- **A1:** `uv run --offline --no-sync pytest -q
  tests/test_baseline_cache_integrity.py` reports **16 passed in 0.12s**.
  Missing/changed originals, contradictory query/source/date, and malformed
  cache documents are rejected or unavailable. The explicitly empty control
  stays observed, while unknown mapping retains its literal row and fails
  product-quality evaluation rather than becoming a false zero.
- **A2:** The same run includes the real capture-script subprocess with
  sockets forbidden. A separate one-shot call through the capture CLI's
  `main()` with the imported original deleted and socket connections forbidden
  produced the output below and returned **2**. The public-entry reproductions
  for BCI-1/2/3 above now pass. All inputs remain temporary synthetic controls;
  the genuine robots-denial fixture remains distinct from observed results.
- **Project check:** `bash scripts/check.sh` passes ruff and all **919 tests
  in 30.32s**. No server was started and no live requests were made.

```json
{"planned": 1, "recorded": 1, "available": 0, "missing": 1, "statuses": {"synthetic cache audit / сервер №17": "unavailable_provenance"}, "diagnostics": {"synthetic cache audit / сервер №17": "Cached raw original is missing or is not a regular file"}}
```

BCI-1/2/3 are resolved for this audit's provenance criteria. Reviewer-requested
row-field schema hardening is a separate owner follow-up per lead #1520.
Genuine website baseline acquisition and selector validation still require
authorized saved pages; this audit supplies no website quality measurements.

## Explicit CLI outcome follow-up (T-1118)

The public subprocess regression now requires exit **2** and unconditionally
parses stdout as JSON. It checks zero available / one missing observation,
the requested query's `unavailable_provenance` status, and its exact
missing-original diagnostic. An unrelated startup crash with exit 1 and empty
stdout therefore fails the test; a nonzero exit alone is not cache-rejection
evidence. The socket prohibition and all original provenance, observed-empty,
and unmapped-result controls remain intact. No runtime code changed.

After fetching and merging `origin/main` at `c8d99c4` (already up to date), ran:

```sh
uv run --offline --no-sync pytest -q tests/test_baseline_cache_integrity.py::test_a2_public_cli_rejects_missing_original_without_network
uv run --offline --no-sync pytest -q tests/test_baseline_cache_integrity.py
```

Results: **1 passed in 0.13s**, then **16 passed in 0.13s**. The real
subprocess returned **2** with parseable JSON matching the unavailable summary
and query diagnostic shown above. These remain synthetic offline controls.
`bash scripts/check.sh` passed ruff and **1053 tests in 92.22s**.
Reviewed the complete two-file diff; no assertions were weakened or removed.
