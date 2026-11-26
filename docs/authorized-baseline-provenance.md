# Authorized automated baseline imports

`scripts.import_baseline.import_authorized` imports an original HTML capture offline.
It never performs HTTP requests, changes acquisition policy, or bypasses a challenge.
The default `import_saved` API and CLI still represent genuine manual saves.
Default `automated` observations still require HTTP 200 and `robots.allowed=true`.

An `automated_authorized` observation requires:

- HTTP status 200 and a nonblank string identifying the actual automated collector;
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
