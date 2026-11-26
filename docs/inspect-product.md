# Inspect original product licence variants

Run from the installed checkout (Python 3/uv); no server, network or search ranking is used:

```bash
uv run --offline --no-sync python -m search.inspect_product --index data/index --product-key group:22268
uv run --offline --no-sync python -m search.inspect_product --index data/index --product-key group:22268 --format html --output data/csp-inspection.html
```

`--index` accepts an index directory or its `products.json`. Explicit paths are relative to
the calling directory. JSON goes to stdout by default; `--output` writes a UTF-8 file using
atomic replacement only after successful inspection and rendering. Unknown keys, invalid
JSON/model shapes, missing files and invalid limits return nonzero with a diagnostic on
stderr. Existing output survives those failures. Output cannot replace the source JSON or
canonical index companions (`metadata.json`, `search.sqlite3`, `.current`), including symlinks.

Open the standalone HTML in a browser and use native Find. All displayed variant parameters
are visible in source order, including duplicate names, conflicting values and units.
`--limit 50` is the default HTML **variant** cap: each displayed variant includes all its
parameter rows. The page states total, displayed and omitted variants. Increase the positive
limit to see more variants. JSON always includes the complete requested product, regardless
of `--limit`; nothing is silently discarded. HTML has no scripts or external assets, escapes
source text, and only makes absolute HTTP(S) source URLs clickable. Other URLs remain text.

JSON schema version 1 contains:

- `source.products_sha256`: SHA-256 of the exact `products.json` bytes decoded by this run;
  `source.product_count`: number of products in that array.
- `source.catalog_date`: the selected product's supplied `raw_fields.catalog_date`, or null
  when absent. HTML says `unknown` when unavailable. This is a source date, never today's date.
- `product`: complete `Product.to_dict()` snapshot, including raw fields, original SKU names,
  URLs, ordered `params` and their units, model prices and availability.
- `variant_count`: actual total, including unavailable variants.
- `variant_dimensions`: parameter names in first-seen order, each with an `occurrences` list.
  Each occurrence has zero-based `variant_index`, `parameter_index`, original `sku`, `value`
  and `unit`. Identical duplicates are retained; differing units are never combined.
  HTML summarizes occurrence counts across all variants and gives the original rows for
  displayed variants. Full dimension values are available in JSON.

A model price of null means unknown / «цена по запросу», not free. Availability is the source
model flag. The inspector makes no inference about licence suitability, compatibility or
the cheapest acceptable licence. Category ancestry is the catalogue's `category_path` with
`category_ids`; it is not a semantic classification. The original vendor is shown from
`raw_fields.vendor` when supplied. Per-SKU raw fields remain available in the snapshot.

## Reproducible genuine CSP example

The committed fixture contains 42 genuine variants of `group:22268`, whose product name is
«КриптоПро CSP 5.0» while original SKU names include both 4.0 and 5.0. All 42 have known
prices. The source catalogue date is `2026-11-25 14:12`. Build a local fixture index first:

```bash
uv run --offline --no-sync python -m search.build tests/fixtures/feed_sample.xml --output data/inspection-fixture
uv run --offline --no-sync python -m search.inspect_product --index data/inspection-fixture --product-key group:22268 --format html --output data/csp-inspection.html
uv run --offline --no-sync pytest -q tests/test_inspect_product.py
```

Fixture provenance is in `tests/fixtures/feed_provenance.json`: the fixture selects genuine
offers from the original feed and removes documented empty leaves and placeholder parameters.
The inspector preserves all evidence present in the supplied index; it cannot restore fields
omitted before indexing. The tests build through the real builder, invoke the module in a
subprocess, and independently compare every CSP variant's parameters, name, price, URL and
stock with the fixture XML. These checks are fixture evidence, not full-feed measurements.

## Novel synthetic repeated fields

The same test module supplies an explicitly synthetic licence with four ordered occurrences
of `Entitlement window`: `18 months`, `24 months`, another `18 months`, and `perpetual` with
null unit. JSON retains all four, including the conflicting and identical repeated values;
HTML shows four parameter rows. Its missing catalogue date and price remain explicitly
unknown. A separate 53-variant synthetic product verifies default display 50 / omitted 3,
custom caps, and full JSON despite a cap. Hostile names, parameters, units and executable or
malformed URLs test escaped text and safe links. Invalid-index and unknown-key controls verify
that an existing output is preserved.
