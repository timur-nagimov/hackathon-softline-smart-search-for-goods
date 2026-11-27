# Catalogue source scope

`create_app()` adds the following fields to the existing smart `/search` response's
`catalog` object. The landing page renders the same `catalog.label`.

| Field | Meaning |
| --- | --- |
| `source_population` | `representative_sample` only for the verified committed feed fixture; otherwise `unknown`. There is no inferred full-catalogue value. |
| `source_sha256` | Verified fixture SHA-256, or the syntactically valid source hash recorded by internally consistent build metadata. Null when evidence is missing, invalid, inconsistent or unverifiable. Consult `source_scope_evidence` before interpreting this hash. |
| `source_scope_evidence` | `verified_fixture`, `unverified_build_metadata` or `unavailable`. Unknown-source build metadata records a claim by the builder; its hash does not independently prove source identity or catalogue completeness. |
| `label` | `Репрезентативная выборка фида (не полный каталог)` or `Снимок каталога: охват источника не подтверждён`. Human labels contain no filesystem paths. |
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

The existing build metadata is unsigned. This is a conservative provenance label,
not authentication of arbitrary hostile index producers. It makes no full-feed,
search-quality, measured-demand or performance claim. Baseline site-mode responses
retain their independent cached-observation evidence contract.

Focused verification uses `tests/test_catalogue_source_scope.py`: genuine fixture
CLI build, renamed source/index paths, removed source lifetime, root/search/product
checks, real `scripts/demo.sh --smoke`, fallback versus injection, corrupt/missing
metadata and fixture provenance, unchanged-count product corruption, cross-generation
metadata links, and pointer switches both during startup and after app retention.
The alternate source in publication controls contains the genuine fixture rows with
one additional XML whitespace byte; identical rows/counts still have unknown scope.

This bounded implementation checkpoint does not replace final integration gates:
reviewed T-1253/T-1338 prerequisites, architecture refresh by the assigned owner,
canonical/native and actual-other-vendor review, integration with the completed API
phases, merge of origin/main and the project check remain for the authorized final
integration phase. No full-suite or full-feed result is claimed here.
