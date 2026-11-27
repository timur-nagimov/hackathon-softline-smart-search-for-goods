# Authorized automated baseline imports

`scripts.import_baseline.import_authorized` imports an original HTML capture offline.
It never performs HTTP requests, changes acquisition policy, or bypasses a challenge.
The default `import_saved` API and CLI still represent genuine manual saves.
Default `automated` observations still require HTTP 200 and `robots.allowed=true`.

An `automated_authorized` observation requires:

- an integer HTTP status in 100–599 (booleans, floats and strings are refused) and
  a nonblank string identifying the actual automated collector;
- a `robots` object with the actual boolean `allowed` decision;
- `authorization` with `kind="user_instruction"`, nonblank string `reference` and
  `authorized_by`, and exact `scope="https://store.softline.ru/search/"`;
- the exact query and matching Softline search URL, a timezone-aware capture date,
  an ordered result list, and a retained original file with its SHA-256.

The authorization object declares a user instruction. Validation checks its structure;
it does not authenticate its author or independently establish permission. In particular,
person instruction #3210 authorized automated search access despite robots disallow.
Such a capture retains `robots.allowed=false`; it never becomes a manual save or a
robots-allowed capture. Callers must supply truthful metadata from the acquisition.

For an already captured HTML response, the additive Python API is:

```python
from scripts.import_baseline import import_authorized

record = import_authorized(
    "saved-response.html",
    query="сервер",
    source_url="https://store.softline.ru/search/?query=%D1%81%D0%B5%D1%80%D0%B2%D0%B5%D1%80",
    fetched_at="2026-11-26T20:55:21.152804Z",
    collector="agent:A-1355 (authorized automated HTTP acquisition)",
    http_status=200,
    robots={"allowed": False, "source_url": "https://store.softline.ru/robots.txt"},
    authorization={
        "kind": "user_instruction",
        "reference": "person:3210",
        "authorized_by": "person:3210",
        "scope": "https://store.softline.ru/search/",
    },
    root="data/baseline/authorized-final",
)
```

This example describes metadata for a retained capture; it does not acquire the file.
Use its real date, collector, HTTP status and robots evidence. An unrecognized page or
challenge remains explicitly unavailable under the shared result parser.

For an original non-200 response, pass its actual status, for example `http_status=403`
or `http_status=429`, to the same API. It stores `status="unavailable_http_403"` or
`"unavailable_http_429"` and `results=[]`, retaining the original body bytes/hash,
query, URL, date, collector, robots decision and person instruction. All non-200
statuses in the accepted range follow this rule, including redirects and server
failures. The importer never parses these bodies into results, even if they contain
product links or an explicit empty-result marker. HTTP 200 retains the existing
parser behavior: recognized results and genuine empty pages are observations;
captcha and unrecognized pages are unavailable.

Authorized unavailable records require the same structured authorization and retained
original/hash as authorized successful observations during cache/API validation.
They cannot be promoted to successful rankings, including empty rankings, while
their HTTP status remains non-200. `WebsiteBaseline` returns no observation for
unavailable records, so evaluation cannot count their names or rankings. Its existing
unavailable path may retain a damaged record's unavailable classification; malformed
records still cannot become observations. Cache/API validation rejects malformed
metadata and tampered query, URL or bytes with the existing generic public error.
Validation is structural and hash based; it does not authenticate metadata against
an independent capture authority.

HTML input is copied byte for byte, without decoding or reserialization. `sha256` hashes
those exact HTTP body bytes. The authorized importer rejects `.json` transcriptions;
its evidence must retain the original HTML rather than a derived ranking. Existing
manual `import_saved` JSON behavior is unchanged: it accepts an ordered array with names
and absolute Softline HTTPS result URLs, retaining its original JSON bytes/hash and
declared query/source/date. A manual JSON hash identifies that input, not an upstream
HTTP body. Name mapping uses only unique exact names;
unmapped observations retain their positions. An explicit empty page/list remains an
observed empty ranking, distinct from unavailable evidence.

Existing query records are never overwritten; select a separate root for new imports.
The shared cache validator enforces provenance, query, source, date and raw-file checks
before cache/API replay. `WebsiteBaseline` uses the same provenance validator and checks
the authorized record's dated cache identity, retaining ordered names/URLs while
recomputing catalogue mappings. Malformed authorization cannot rescue a mismatched
query, URL, capture day or raw hash.

Verification: `uv run --offline --no-sync pytest -q
tests/test_authorized_baseline_provenance.py` exercises the real offline importer,
cache acquisition entry point without transport, HTTP `/search?mode=site` through
TestClient, and `WebsiteBaseline`. The committed page fixtures are synthetic controls,
never website quality measurements. They use the real #3210 instruction metadata to
test its representation.

## Completed verification (2026-11-27)

At runtime/test revision `fd8042f`, after merging main `dbb1174`, the actual retained
`сервер` HTTP response was imported and replayed offline. The original came from
T-1036 archive member `authorized-A1355/2026-11-26/server.raw` in commit
`d33dfab0e02ed418e8bced8eba137c35b9f3e71c`, relayed losslessly by the lead. The consumer
independently verified its 807,390 bytes and SHA-256
`55bcefd9687d846b642508f98d9d8001e49a92540f5b5eb4fd4f7d7e26f4e8f5` before import.
An ordinary local copy remains under ignored `data/authorized-baseline-review/server.html`.

Independent lxml extraction found 24 original product anchors. The first ten decoded
names and complete URLs, including query and position parameters, matched in order
through `import_authorized`, `validate_cached_record`, `Capture.get`, `WebsiteBaseline`,
and HTTP `/search?mode=site` via TestClient. The first name was «Альт СП 10» and the
tenth «ГосJava». Stored original bytes and SHA remained identical; HTTP 200, the declared
collector and person:3210 authorization, `automated_authorized`, and
`robots.allowed=false` survived. Socket connections, transport and rate limiting were
forbidden during this one-shot check. Its local report is
`data/authorized-baseline-review/actual-import-report.json`; no site request was made.

The integrated baseline/parser/public-error checks passed 320 tests before the added
authorized read-failure regression. The final authorization module passed all 87 tests,
including generic public errors and recovery after a transient raw-file read failure.
One unfiltered `bash scripts/check.sh` at `fd8042f` passed Ruff and all 5,686 tests in
456.96 seconds, with three upstream Starlette/httpx deprecation warnings. Runtime and
test files remained unchanged during the check; this verification record was added afterward.

## Non-200 extension verification (2026-11-27, T-1493)

At merged runtime/test revision `3ada564` (main `b6e8d23`), one unfiltered
`bash scripts/check.sh` passed Ruff and all 7,168 tests in 346.13 seconds, with
three upstream Starlette/httpx deprecation warnings. The authorized provenance module
passed 180 cases; the focused importer/baseline/cache/public-error/API/evaluation run
passed 435 cases before the main merge. Controls include original synthetic
403/429/503 bodies with product links, captcha and empty-result markers, HTTP 200
success/captcha behavior, status boundaries, promotion attempts, missing/malformed
authorization, and byte/query/URL tampering. Every failure remains unavailable through
the real replay/evaluation/API entry points. No acquisition was performed. Only this
documentation record was added after the full check.
