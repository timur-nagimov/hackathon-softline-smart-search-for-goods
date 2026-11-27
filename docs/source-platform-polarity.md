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

The unfiltered `bash scripts/check.sh` completed with Ruff passing and
**14 failed, 5,920 passed, 3 warnings in 565.25s**, exit 1. This is not a green
submission. The failures group as follows:

| Existing test module | Failures | Observed integration issue |
| --- | ---: | --- |
| `test_api_concurrent_isolation.py` | 1 | Genuine Astra OS evidence becomes unknown |
| `test_context.py` | 2 | Genuine profile ordering ties; Windows-only/Linux expectation is conflict rather than helper unknown |
| `test_export_session.py` | 1 | Changed Astra selection loses the expected selected-SKU discount |
| `test_price_availability_priority_audit.py` | 4 | Embedded `Synthetic Nimbus на Linux` becomes unknown; cheap Windows sibling can win |
| `test_rank.py` | 3 | Embedded SKU platform name or `Платформа Astra Linux` description becomes unknown |
| `test_rank_performance_parity.py` | 1 | Embedded positive Linux purchase description becomes unknown |
| `test_variant_discount_selection.py` | 1 | Astra selects SKU 531861 rather than expected 517991 |
| `test_web_badge_presentation.py` | 1 | Changed Astra selection has no expected discount badge |

After this run, origin main `a476fbe` (including accepted T-1470 commit
`54e1af7df74a2dc8fe60f79dd978f62d21e002fa`) was merged in `47b7b16`, and the
committed lock was installed again. A focused ordinary-import reproduction ran
the complete dedicated suite plus the three failing rank tests and the
Windows-only context test: **4 failed, 74 passed in 3.48s**, exit 1. T-1470
therefore does not resolve the semantic integration failures.

The helper requires whole fallback support clauses and treats incidental title
mentions conservatively. Existing rank tests require matches for embedded
positive SKU OS text, including `Platform Tool Linux` with architecture-only
metadata and `MaxPatrol VM 2.0 Linux на 15 пользователей на 2 года продление`.
Separately, `test_context_cannot_borrow_support_from_unselected_sibling[True]`
requires conflict for a Windows-only field requested as Linux; the helper
contract requires unknown for an unmentioned requested platform. No assertion
or helper semantics were changed to force a pass. Lead decision request #5833
records these exact examples and the need for an owner-authorized resolution.

Local complete check logs are retained in ignored
`.pytest_cache/T-1397-check.log` and
`.pytest_cache/T-1397-integration-recheck.log`.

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
