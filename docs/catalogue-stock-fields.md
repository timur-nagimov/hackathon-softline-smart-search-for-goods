# Supplied catalogue stock fields

`from search.catalogue_stock import validate_stock_fields`

Call `validate_stock_fields(record, *, path="product") -> None` on one decoded
Product dictionary before model construction. It accepts only exact Python
`bool` values for explicitly present product and variant `available` fields.
JSON `null`, numbers (including `0`/`1`), strings, arrays and objects are rejected;
no truthiness conversion occurs. Missing stock fields remain absent, allowing
the existing models to apply their `False` defaults.

The helper raises `ValueError` with a structural path, for example
`product.variants[2].available must be a Boolean`. A caller can set
`path="products[7]"` for catalogue-level diagnostics. Product and variant records
must be dictionaries; supplied `variants` must be a list of dictionaries.
Malformed navigation containers also raise a path-specific `ValueError`.
Validation checks product stock first, then variants in their supplied order,
and stops at the first error.

The helper reads without modifying, sorting, copying into or caching caller
containers. Repeated variant records and ordered source fields remain intact,
on success and failure. It does not traverse raw source metadata, validate
money/URLs/identity, reconcile product stock with variant stock, or compute
prices. Successful validation establishes only that supplied stock values have
the required type; it does not certify availability when stock is missing.
It validates decoded values, not original JSON tokens or duplicate JSON keys.
There are no dependencies, I/O or import-time actions.

T-1401 owns loader integration after the reviewed merge of this helper and its
other prerequisites. This task supplies no build/model/API wiring. Focused
synthetic coverage: `uv run --offline --no-sync pytest -q tests/test_catalogue_stock_fields.py`.

The tests cover exact Boolean controls, rejected explicit types (including
`0`/`1` against `False`/`True`), missing fields keeping model defaults,
malformed navigation with structural paths, product-before-variant and
first-error order, repeated shared containers, reversed variant order, and
byte-for-byte preservation of caller records and unrelated metadata.
