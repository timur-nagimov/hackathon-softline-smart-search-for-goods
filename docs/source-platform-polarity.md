# Selected-SKU source platform polarity (T-1397)

## Interface and scope

`rank._constraint_status` delegates its OS branch to
`search.platform_evidence.platform_status(requested, fields, fallback_text='')`.
The list contains original selected-SKU OS/platform parameter values in source
order, including repeated names. Parameter names use the existing OS-field
selector; values retain punctuation, case and whitespace. The fallback is the
selected variant's original name, a newline, and its original description. The
newline preserves independent source clauses. Product and sibling text cannot
supply evidence for the selected SKU.

Explicit requested negatives conflict, unresolved evidence stays unknown, and
all requested platforms need positive evidence to match. Fields control positive
evidence; fallback negatives can veto it. Architecture-only fields permit
explicit fallback support clauses. An incidental title mention cannot assert
support. Generic Linux and Astra Linux remain distinct. These verdicts describe
source assertions and do not certify compatibility.

Only the helper import, OS branch, and its now-unused normalized-text temporary
changed in rank. Context and HTTP variant selection already call this evaluator,
so no shared wiring change is needed. No other source modules, supplied catalogue
bytes, frozen queries, labels, splits or independent tests were edited.

## Integrated verification

The implementation checkpoint was `70604f4`, with diagnostic documentation at
`fb3ea96`. On resumption, origin main `07af805` was merged normally in `28d00d8`.
It contains the reviewed T-1396 helper and the T-1443 check runner. The committed
lock was installed with `bash scripts/install.sh`. All current tests use ordinary
imports; no module overlay or path injection is used.

`uv run --offline --no-sync pytest -q tests/test_source_platform_polarity.py`
passed **74 tests in 4.00s**, exit 0, with one existing Starlette TestClient
deprecation warning. Test extension commit: `1162256`. Owned-path ruff and
`git diff --check` also passed.

A1 coverage, on both in-memory and real SQLite FTS backends:

- Actual `/search` requests for Linux and Windows against the same single SKU
  whose source is `Windows; Linux не поддерживается` return `conflict` and
  `match`, respectively. Both preserve the selected SKU, price `173.25`, URL
  `https://example.test/target/source-sku` and complete variant source fields.
- Broad search followed by public `apply_context` reports Linux conflict in
  result and synthetic recommendation cards, without confirmed-Linux prose.
- Explicit Linux search chooses a supported sibling when present, using that
  sibling's own SKU, price and URL. `/variant-badges` evaluates each selected
  sibling independently, for cached and direct query interpretation; a
  cross-product SKU selection returns 404.

A2 coverage:

- Twenty-five source cases exercise rank and context: six canonical platforms,
  RU/EN negatives, repeated positive/negative contradictions, questions,
  unresolved support, quotes, multiple requests, additive `not only`,
  architecture-only fields, fallback precedence and distinct Astra/Linux scope.
- New HTTP cases include `Unsupported: Linux`, `Исключен Linux`, `Linux?`,
  `Linux support is unconfirmed` and `Linux compatibility pending`. Requested
  Linux remains conflict/unknown; separately asserted Windows remains match.
- Literal expectations are independent of the helper implementation. Assertions
  preserve ordered repeated parameters, nested source data, caller inputs and
  context-independent card claims. All catalogues and recommendation relations
  in these tests are explicitly synthetic; no server persists.

Full project check: pending completion of the current unfiltered
`bash scripts/check.sh` run. Its result will be recorded before submission.

## Earlier diagnostic evidence

The original attempt used base `b48db3049e34558dcd76aeeca7901a9d6ebcee9e`.
The eight original-negative tests against that unchanged rank module failed in
2.72s (54 deselected), all with false `context_status.os = match`. Sources were
`Windows; Linux не поддерживается`, `Windows supported; Linux not supported`,
description `Linux не поддерживается; Windows`, and `Linux is not supported`,
each on memory and SQLite FTS.

Before the helper merged, a read-only in-memory diagnostic with the exact helper
blob from `2f373ee6af47b3d2b3c43efbdd553d0faa05c5fb` passed 62 tests in 0.88s.
Helper SHA-256:
`10a0d1f66a022d3977b95d899c0197831b90dd142901bf2cf42749c4fd99f61a`.
Those results are historical diagnostics; the ordinary-import results above
verify the integrated product.

Historical scheduling, full-feed/466-DEV and separate review gates in the old
handoff were superseded by the current T-1397 contract and lead message #5659:
merge the prerequisite, verify ordinary imports, run the project check and
submit; no additional gates. No full-feed quality or latency measurement is
claimed here. The historical independent oracle is outside this task's owned
paths and was not changed or injected into the current suite.
