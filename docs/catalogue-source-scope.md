# Catalogue source scope

`create_app()` adds the following fields to the existing smart `/search` response's
`catalog` object. The landing page renders the same `catalog.label`.

| Field | Meaning |
| --- | --- |
| `source_population` | `representative_sample` for the verified committed fixture, `full_catalogue` for the frozen full-feed identity confirmed by the report, otherwise `unknown`. |
| `source_sha256` | Verified fixture SHA-256, or the syntactically valid source hash recorded by internally consistent build metadata. Null when evidence is missing, invalid, inconsistent or unverifiable. Consult `source_scope_evidence` before interpreting this hash. |
| `source_scope_evidence` | `verified_fixture`, `verified_frozen_feed`, `unverified_build_metadata` or `unavailable`. Unknown-source build metadata records a claim by the builder; its hash does not independently prove source identity or catalogue completeness. |
| `label` | Verified sample label, `Полный каталог Softline: 12 538 товаров, снимок от 25.11.2026` for the frozen full feed, or `Снимок каталога: охват источника не подтверждён`. Human labels contain no filesystem paths. |
| `fixture` | Existing loading-mode flag: true only for automatic fixture fallback; false for every built index and explicitly injected product list. |
| `count` | Existing actual number of loaded product families. Counts do not establish population scope. |

`search.catalogue_scope.catalogue_scope(products, *, product_file=None, fallback=False)`
returns the four scope/label fields. API integration passes the already resolved
`products.json` path used by `load_products`, including when FTS is unavailable.
It reads only that file's sibling `metadata.json`. Metadata resolving outside the
pinned directory is rejected. It never resolves the public `.current` pointer again,
changes generation retention, or opens the builder's recorded source path. Source
XML may be renamed or removed after publication. Startup captures scope once, so
existing apps retain their evidence after another generation is published.

The helper checks source hash syntax, byte count and loaded product/variant/type/date
consistency. Known sample identity additionally requires matching source hash and
byte count against `tests/fixtures/feed_provenance.json`, independently hashing the
original `tests/fixtures/feed_sample.xml`, and equality of the loaded products with
the original fixture's parsed products. This catches altered products even when
their counts are unchanged. Fixture bytes, expected provenance and the loaded
snapshot must agree. No source filename, index name, row count or generic valid
index establishes sample/full scope. Missing or corrupt expected fixture assets
prevent verification. Explicit product injection stays unknown even if the caller
also supplies a genuine index path or injects the fixture's actual products.

Full-feed confirmation additionally matches both `source_sha256` and `source_bytes`
against `reports/metrics.json` → `quality.artifacts["data/t1155/full/feed.xml"]`.
The report's `quality.catalogue` must identify the same hash, frozen full-feed scope
and product count. The displayed count and date come from the validated index's
`products` and `catalog_date`; none of these values is hardcoded in the helper.
A missing or malformed report, or a different hash, byte count or product count,
cannot establish full scope. The existing fixture verification remains independent
of the report. Synthetic controls exercise the matching identity through the real
landing route and differ by one hash digit or one source byte; these controls do
not claim to have loaded or measured the actual full feed.

The existing build metadata is unsigned. This is a conservative provenance label,
not authentication of arbitrary hostile index producers. It makes no
search-quality, measured-demand or performance claim. Baseline site-mode responses
retain their independent cached-observation evidence contract.

Focused verification uses `tests/test_catalogue_source_scope.py`: genuine fixture
CLI build, renamed source/index paths, removed source lifetime, root/search/product
checks, real `scripts/demo.sh --smoke`, fallback versus injection, corrupt/missing
metadata and fixture provenance, unchanged-count product corruption, cross-generation
metadata links, and pointer switches both during startup and after app retention.
The alternate source in publication controls contains the genuine fixture rows with
one additional XML whitespace byte; identical rows/counts still have unknown scope.

Integration preserves the API's optional synthetic context, agent routes and pinned
FTS validation. T-1291's final verification is the project check after merging
origin/main, as specified by its current contract. No full-feed measurement is
claimed by these fixture tests.

T-1753 verification (2026-11-28): the single worker `bash scripts/check.sh`
at `ad23a66e` reported 10,376 passes and two obsolete switch/request assertions.
`fb09ff20` updates only the navigation radio assertion and preserves explicit
`mode=smart`, leaving the category regression unchanged. The final focused run
of all web/scope/navigation/category tests and related API, provenance and agent
route controls passed 554 tests; ruff passed. Full terminal output and input
manifests are retained in the T-1753 agflow handoff. The final complete verdict
belongs to the submission runner; no second worker full check was run. Optional
Chromium commands were not executed because Playwright is absent; the required
Node DOM tests executed the actual `app.js` with real offline API responses.
