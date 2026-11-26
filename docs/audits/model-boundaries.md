# Public model serialization audit (T-1097)

The audit found no loss of documented fields or source-object mutation through
`to_dict()` in the cases below. Only tests and this note changed; model interfaces,
production code, knowledge and frozen evaluation data were untouched.

## Contract and existing coverage

`docs/architecture.md` promises mutable dataclasses, deep `to_dict()` snapshots,
JSON-compatible extension values, nested Variant reconstruction, ordered repeated
parameters, nullable unknown prices and independent collection defaults.

Before this audit, `tests/test_skeleton.py` already checked synthetic repeated OS
parameters, a user-count unit, unknown price, basic category/query round trips,
positive/invalid prices, independent defaults and one product raw-list snapshot.
`tests/test_index_fidelity.py` independently compares every genuine fixture offer
against the public build/load output, including parameters, raw fields, prices,
identities and order, plus synthetic repeated units and URL identity controls.
`tests/test_understand.py` and `tests/test_understand_scope_regressions.py` also
round-trip public query-understanding results. These checks remain unchanged.

The new tests add direct model-boundary witnesses and deeper container editing;
they do not repeat the whole index or search audit.

## A1: field retention

Run `uv run --offline --no-sync pytest -q tests/test_model_boundary_audit.py`.
All 11 cases exercise public `to_dict()` / `from_dict()` boundaries. JSON encoding
uses `ensure_ascii=False, allow_nan=False`. Product reconstruction is checked for
actual Variant objects, and Variant reconstruction is also exercised directly.

The genuine witnesses come from the versioned `tests/fixtures/feed_sample.xml`
whose extraction provenance is recorded in `tests/fixtures/feed_provenance.json`.
Expected parameter order, values, units, raw attributes and raw price strings are
read independently with stdlib XML, then compared with parsed and reconstructed
models:

| SKU | Boundary witness |
| --- | --- |
| 2467 | Ordered repeated `Тип лицензии`: `Продление`, then `Подписка CSP` |
| 57805 | `Разрядность` value `32` with unit `bit`, alongside parameters with null units |
| 504 | Raw price `0.00` retained in nested raw fields; public price remains JSON null |

Explicitly synthetic model controls add Unicode category/product/SKU identities,
an unchanged Unicode URL with encoded path, repeated query parameters and fragment,
three repeated term parameters with distinct/null units, nested dict/list raw
provenance including null/false/zero, and populated optional Variant/Product fields.
Unknown price and minimum price remain null while a known oldprice survives.
Category parent identity survives. QueryUnderstanding retains every documented
constraint key, a multi-OS list, ordered mechanisms, nested entity evidence, and
optional source fields `relation`, `from`, `to`, `note` alongside source/date/verifier.
Synthetic URLs and evidence are test values, not verified catalogue claims.

## A2: source isolation and scope limits

The synthetic snapshot tests enumerate every dictionary/list path in Product,
Variant and QueryUnderstanding payloads. Each edit uses a new public `to_dict()`
result. After appending to a list or inserting into a dictionary, the source model
must still equal an independent deep copy and the next payload must equal the
unedited JSON snapshot. A separate genuine SKU 2467 test edits a parameter value,
a nested raw price list and raw SKU attributes, with the same checks. No source
mutation or lost documented field was demonstrated, so there is no defect
reproduction requiring a production-owner fix.

`from_dict()` accepts valid JSON-shaped mappings but does not promise ownership
isolation from its input mapping. The current constructors can retain references
to input lists/dicts; this is outside the documented deep-snapshot promise for
`to_dict()`, and is not asserted as a defect or frozen into a new behavioral test.
Constructor input aliasing and mutations to a reconstructed model are distinct
from editing a returned response snapshot.

No behavior is required here for sets, Decimal, datetime, Path, arbitrary objects,
malformed parameter shapes or unknown top-level fields. The audit does not infer
aggregate recomputation by Product: the builder owns availability and minimum
price aggregation. Search/recommend/suggest assembly isolation is covered by
their separate feature tests, not established merely by model snapshot tests.
No network requests or full-feed quality/performance measurements were used.

## Final verification

After merging `origin/main` at `109aa6e`, `bash scripts/check.sh` passed ruff and
all 851 tests (25.41 seconds), including all 11 new model audit cases.
The complete two-file task diff was reviewed against A1/A2; `git diff --check`
passed. No shared-file wiring or production-owner follow-up is required.
