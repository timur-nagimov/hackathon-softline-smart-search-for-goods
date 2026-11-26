# API catalogue generation lifetime

At application lifespan startup, `create_app` resolves the chosen `products.json`
to its canonical file **before** loading products. The same file's parent becomes
`app.state.index`, used for every subsequent FTS read. For a managed index this is
the completed generation directory behind `.current`, rather than the public
directory. The builder retains old completed generations, so a running app keeps
its products and FTS evidence after a successful publication. A newly started app
resolves the newly published generation. The configured index label stays unchanged.

Directory paths, a direct JSON path, directory symlinks, `SEARCH_INDEX_DIR` and the
default index follow the same rule. A flat JSON export without FTS still works in
memory. Explicit `products=` keeps its copied in-memory catalogue and ignores the
index choice, including an absent index. SKU selection, prices, URLs, catalogue
source/date fields and the selected-licence interpretation cache retain their
existing contracts. No index schema, publication, ranking or hot reload behavior
changes. Any future API metadata read must use the retained generation directory.

## Reproduction and verification

`tests/test_api_generation_pinning.py` builds two disjoint subsets of unchanged
offers from the committed source-backed fixture. It verifies the fixture against
the independently committed provenance hash
`33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678`.
All categories, document order and catalogue dates remain intact; the first four
families and last five families provide separate generations. These are fixture
regressions with synthetic scheduling/fault injection, not full-feed measurements.

The tests compare complete `/search` and `/suggest` responses across publication,
plus exact source-derived product/variant dictionaries, selected prices/URLs and
generation metadata hashes. Adobe InCopy (`group:556`, SKU `504`) retains positive
FTS evidence in the old app. Additional controls use `InCopy`, `Триммер` and
`zzunpublishedcatalogue529zz`. A fresh app serves only the new catalogue. One test
publishes after JSON loading returns but before startup completes, proving the
pin precedes the first paired read. Another intercepts the real `.current`
replacement after all three staged files exist: readers stay on the old generation
before replacement, and a deliberate failure leaves both old and fresh readers
there while cleaning the failed stage. Injected products remain independent.

Commands and observed results on Python 3.14.7:

- Before the fix, `uv run --offline --no-sync pytest -q
  tests/test_api_generation_pinning.py --tb=short`: **8 failed**, including changed
  complete responses after successful publication and during startup.
- After the fix, `uv run --offline --no-sync pytest -q
  tests/test_api_generation_pinning.py tests/test_api.py
  tests/test_api_concurrent_isolation.py --tb=short`: **66 passed**.
- The original independent audit at commit `5b756aa`,
  `tests/test_generation_publication_reader_audit.py`: **10 passed**, including
  both previously failing HTTP regressions and concurrent/failed-stage controls.
  The exact unmodified module was run from a temporary directory with a symlink to
  the committed fixture directory because the audit branch is not merged here.
  No independent audit file was edited or added to this branch.

Four existing tests that inspected `app.state.index` now assert the resolved
generation parent: API loading, concurrency isolation, route-latency integration
and deployed-root loading from an unrelated working directory. Their HTTP, FTS,
environment override, no-injection, measurement and concurrency checks remain
intact. These limited shared-test edits were assigned in formal task updates.

The first full `bash scripts/check.sh` diagnostic completed with **4,232 passed**
and two failures at the obsolete route-latency and deployed-root path assertions;
both assertions were then updated as above. The required final check is
`bash scripts/check.sh` on the complete committed change. The one-shot
`bash scripts/demo.sh --smoke` also returned HTTP 200 and exited without serving.
