# Exact source licence options

Inspect a product's available source options without starting a server or interpreting a
search query. Run from the installed checkout, with an existing index directory or a
`products.json` file:

```bash
uv run --offline --no-sync python -m search.variant_facets --index data/index --product-key group:3761 --output data/ksos-options.json
uv run --offline --no-sync python -m search.variant_facets --index data/index --product-key group:3761 --output data/ksos-options.html
uv run --offline --no-sync python -m search.variant_facets --index data/index --product-key group:3761 --param 'Тип лицензии' --value 'Полная версия' --output data/ksos-exact-options.html
```

The last command uses a genuine fixture value: inspect the JSON to copy the exact
source name and value you want. If that exact value is absent, the result has zero matching
rows. Case, whitespace, spelling, punctuation and Unicode are significant. Both `--param`
and `--value` must be provided together; an explicitly empty string is a literal value.
Filtering requires that name and value occur **together in one parameter occurrence**.
It accepts any unit for that value; the facet table keeps different units in separate
buckets. A missing name never matches. Product titles, categories, licence requirements,
synonyms and fuzzy matching have no role in selection.

`--output` is required. Its `.html` or `.json` suffix selects the format. Paths are relative
to the caller's current directory. Parent directories must exist. Every output must be a
**new file**: existing documents, source files, hard links, symlinks and dangling symlinks
are refused. Choose another filename for each run. All argument, source and rendering
validation happens before exclusive creation of the output. Invalid input returns nonzero
and reports the error on stderr. No existing file is opened for writing. A filesystem write
failure can leave an incomplete new output; remove that output before retrying.

The report describes the supplied catalogue snapshot. A null price remains unknown /
«цена по запросу»; the original currency stays attached even when price is unknown. Stock is
the original model availability flag. Raw `sales_notes` are quantity or sales conditions,
never evidence of a discount. No suitability, entitlement, compatibility, popularity or
current market availability is confirmed by these observations.

## Report contract, schema version 1

The pure function `search.variant_facets.variant_facets(product, *, param=None, value=None)`
returns an independent JSON-compatible snapshot and does no I/O. Mutating its output cannot
change the input `Product`. The CLI reuses the existing product inspector's strict source
validation and adds `source` provenance from the same bytes that were decoded.

- `source.products_sha256` hashes the exact input products JSON bytes. `product_count`
  counts that array's products; `catalog_date` preserves the selected product's source date,
  or null if absent. This hash identifies the supplied index, not an independently verified
  original full feed. No current timestamp substitutes for missing evidence.
- `product` preserves the product model fields except its variants, which are represented
  by `rows`. `denominators.variant_rows` counts all source variant rows in the family;
  `unique_skus` counts distinct nonempty exact SKU strings; `missing_sku_rows` counts empty
  identifiers. Counts are family-wide even after filtering.
- `rows` contains every matching row in original order, with its zero-based `variant_index`
  and complete `variant` model snapshot. This retains original SKU, name, URL, price,
  oldprice, currency, availability, ordered parameters and all raw fields. Unfiltered JSON
  contains every source variant; filtered JSON contains exactly the selected variants.
  `matched_variant_rows` and `matched_unique_skus` report the selected population separately.
- Each row has `matching_parameter_indices`, the zero-based source occurrences satisfying
  the filter (empty when no filter). `duplicate_sku` flags repeated nonempty identities;
  `missing_sku` flags empty identifiers. `duplicate_skus` lists every ambiguous duplicate
  group with its exact SKU and all source row indices, even if filtering hides some rows.
  Duplicate rows are retained, including identical duplicates. A duplicate is an ambiguity
  warning, not authorization to merge licences.
- `facets` keeps parameter names in first-seen order, and `values` keeps distinct exact
  `(value, unit)` pairs in first-seen order. Null and empty-string units are distinct.
  `occurrence_count` counts repeated occurrences; `variant_row_count` counts distinct
  source rows containing that pair; `unique_sku_count` counts their distinct nonempty SKUs.
  `occurrences` preserves every `(variant_index, parameter_index, sku)` reference.
- For each name, `missing_variant_indices` is the bucket of rows without that name;
  `empty_value_variant_indices` records rows with an explicit empty value. These buckets
  differ: an empty value can be selected literally, absence cannot. A wholly absent filter
  name gets an empty values list and a missing bucket containing every source row.
  `no_parameters_variant_indices` records rows with no parameters at all. Null units remain
  visible as JSON `null`; they never become inferred units.

Facet counts and missing buckets always describe the entire family, including variants
excluded by the filter. They are not suitability scores. Row denominators and SKU
denominators can differ because a source SKU can occur more than once.

## Bounded HTML and complete JSON

HTML defaults to 50 matching variants; `--limit 1` through `--limit 100` changes that cap.
It also caps facet buckets and missing-name rows at 100 each, parameters per displayed
variant at 100, and each text field at 1000 characters. Displayed/omitted totals and text
truncation markers are explicit. HTML retains original parameter order within that bound.
JSON is complete within the requested filter, regardless of `--limit`, and contains every
facet occurrence. Export JSON to inspect omitted HTML content.

The standalone page has no scripts, forms or external assets. Text is escaped, including
source URLs, and a restrictive content security policy is supplied. Only bounded absolute
HTTP(S) URLs with a hostname, no credentials, no backslashes and no control characters are
clickable. Other URLs stay escaped text. A clickable source link does not certify the site.

## Fixture reproduction

For a local fixture demonstration, first build a fresh fixture index through the existing
builder. This does not fetch any data or change the fixture:

```bash
uv run --offline --no-sync python -m search.build tests/fixtures/feed_sample.xml --output data/facet-fixture-index
uv run --offline --no-sync python -m search.variant_facets --index data/facet-fixture-index --product-key group:3761 --output data/facet-fixture-ksos.json
uv run --offline --no-sync python -m search.variant_facets --index data/facet-fixture-index --product-key group:3761 --output data/facet-fixture-ksos.html
uv run --offline --no-sync pytest -q tests/test_variant_facets.py
```

The genuine fixture contains 31 variants of Kaspersky Small Office Security (`group:3761`):
11 have `Тип лицензии = Полная версия`, 11 have `Продление`, and 9 have `Миграция`.
Tests independently count XML parameter triples and compare original SKU/price/currency/
stock/URL/quantity bindings through the actual module CLI. Fixture provenance remains in
`tests/fixtures/feed_provenance.json`. These checks are fixture evidence, not full-catalogue
measurements. Synthetic controls are explicitly labelled in the tests: repeated and
conflicting terms, distinct/null/empty units, missing fields, duplicate and empty SKU IDs,
literal no-match queries, hostile text/URLs, bounded output and source/output aliases.
