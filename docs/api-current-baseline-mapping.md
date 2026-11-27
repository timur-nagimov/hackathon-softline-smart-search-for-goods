# Current-catalogue identities for cached site observations

Interface: `search.baseline.SiteIdentityResolver(products).resolve(name, url)`
returns a product key only when exactly one distinct current catalogue key has
that title after case folding and whitespace normalization. Otherwise it returns
the existing `unmapped-site:` SHA-256 identity of normalized title, newline and
observed URL. Editions and years are retained; aliases, partial titles and cached
product keys provide no identity evidence.

`WebsiteBaseline` uses this extracted resolver with its existing `by_name`
mapping and mapped-result counters. Its observation selection, validation and
returned cards remain unchanged. API startup builds a separate resolver from the
same deep-copied or pinned catalogue assigned to `app.state.products`. The private
`_site_response` now receives that resolver. Each app therefore owns its mapping,
including when another app starts with a different catalogue.

The HTTP response retains observed row position (rank), exact name and URL, capture
date and source. It adds no SKU, price, stock, category or compatibility claims.
Cache formats and acquisition behavior are unchanged. No shared wiring file was
edited. T-1253 can subsequently change selected-SKU compatibility separately.

## Bounded implementation evidence

Runtime: `10.211.59.139-vpn.dhcp.yndx.net` (R-1002), existing Python 3.14 environment.
Implementation and dedicated tests: `c5fa12c215c49dc5b7d7f00ef15a68bf5eb7b0b3`,
based on `b48db30`. No full suite, full feed/index loading, installation, server,
network acquisition, native submission or publication was started.

The dedicated tests use at most four synthetic catalogue products, actual
FastAPI lifespan/TestClient and the real offline manual importer for A1.

```sh
.venv/bin/python -m pytest tests/test_api_current_baseline_mapping.py -q --tb=short
```

Branch-only result: **8 passed, 4 failed in 0.67 s**, exit 1. The four failures
are deliberately retained strict integration controls: the current branch lacks
T-1349's authorized provenance mode (one case) and T-1367's generic public error
boundary (IO/query/hash cases). They are not skipped or weakened. An initial test
setup passed Product objects to the importer's dictionary interface; correcting
that setup removed its TypeError without changing application code.

A1 evidence: real offline import initially records `group:a`; after a second
normalized-title identity appears, HTTP returns the same unmapped identity as
WebsiteBaseline. Simultaneous original and changed app instances remain
independent even after the caller mutates its supplied catalogue list.

A2 evidence: forward/reversed catalogues map only supported unique titles;
missing titles and conflicting/missing editions or years remain unmapped;
multiple observations and repeated families keep exact order/name/URL/date/source.
Cards contain only the existing observation fields. Tests also check original
and cache bytes, missing-query recovery, observed-empty versus unavailable,
manual/automated/authorized provenance gates, public IO privacy and recovery
after invalid query/hash evidence. Branch-only A2 privacy and authorized-mode
integration is **not verified** pending the prerequisite merges below.

## Isolated prerequisite-source diagnostic

Allowed read-only diagnostic only; this is **not integrated main or final
acceptance**. The original prerequisite Git blobs were available locally:

| Commit | Path | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| `7fa6cb2aff4c864e777b5a1832b27b59a19ac2cd` (T-1367) | `src/search/api.py` | 9344 | `74a121d97c6590d11ad43cca9b013186ed8e9f262a2540c4876dc9892e1fb1f9` |
| `3b4d72fc770c035c41ee8c6e35691deceddbc388` (T-1349) | `src/search/baseline.py` | 8959 | `f570720498c7c903827449fbe17be228339eae35225400bf9074f4e7f776b780` |
| `3b4d72fc770c035c41ee8c6e35691deceddbc388` (T-1349) | `src/search/baseline_cache.py` | 6313 | `fa86de228aedee48ebb7b4efcfb17f5e779e7168e515111b95005cf55c133085` |

The ignored `data/api-current-baseline-mapping/` directory retains read-only
original copies, `manifest.json`, the actual committed mapping patch and
`replay.py`. The diagnostic copies those three exact original blobs into
`staged/src/search/`, transfers only the exact `PUBLIC_CACHE_ERROR_REASON`
assignment from T-1367's original baseline_cache.py, then applies
`git diff --unified=0 b48db30 c5fa12c -- src/search/api.py src/search/baseline.py`
with `git apply --unidiff-zero` under that staging directory. Ordinary patch
context initially rejected the adjacent prerequisite import change; no tests
ran in that failed setup. The zero-context patch applies only the committed
mapping changes. No parser or provenance helper was reimplemented.

The replay prepends that staged directory to `search.__path__`; every other
module, test and installed dependency comes from the checkout/environment.
Run once using:

```sh
.venv/bin/python data/api-current-baseline-mapping/replay.py
```

Initial result: **12 passed in 0.78 s**, exit 0, one existing FastAPI/httpx
deprecation warning. After the formal shared-test ownership amendment
(messages #4977/#4978), the same replay additionally selected only
`tests/test_api.py::test_site_cache_provenance_unmapped_and_same_query` (four
parameter combinations, existing feed fixture). Result: **16 passed in 1.76 s**,
exit 0. Both A1 and all A2 controls passed in this isolated configuration.
Final staged module hashes:

| Module | SHA-256 |
| --- | --- |
| `api.py` | `f9fd7b63127bf89461569a729a51c3a55dd01df42f54c7fac2cde68cdd0b2a6d` |
| `baseline.py` | `b0be77fd346d9fd7e4cf4b30babaeea23b8c660a77e1f105ca6aa5cbcd620260` |
| `baseline_cache.py` | `d0b85aeac669e0908224179169787a75cb87f28fc5986096e3ad44fd85f2d7b5` |

## Remaining integration gates

The complete owned diff was reviewed. Scoped ruff and `git diff --check` passed.
Original T-1391 independent oracle/evidence and frozen evaluation bytes were not
edited or replayed; focused execution was confined to this dedicated test file
and the one explicitly authorized shared-test function.

The previously obsolete stored-key assertion in
`tests/test_api.py::test_site_cache_provenance_unmapped_and_same_query` was
reported to the lead, who formally assigned only that function to this task.
It now requires the exact independently calculated unmapped identity for both
stored null/group-key inputs under both original provenance modes. All existing
source/date/query/name/no-price/no-variants/next-query assertions remain, with an
additional exact observed-URL assertion. No other shared-test function changed.
Dedicated tests retain positive unique-title mapping controls.

gap: Merge reviewed T-1367 and T-1349 prerequisites, preserving their exact public
privacy/provenance behavior; then rerun the dedicated HTTP tests on integrated code.

gap: Before final submission, merge origin/main, obtain actual physical-runner
canonical admission and pass unfiltered `bash scripts/check.sh`; then obtain
native/publication clearance and actual other-vendor review, including T-1391's
unchanged independent oracle as required by the lead. None is claimed here.
