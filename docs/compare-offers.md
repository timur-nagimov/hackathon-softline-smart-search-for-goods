# Compare two exact source offers

From the installed checkout, run the standalone Python module. It reads an existing index
without ranking, network requests or a server. `--index` accepts an index directory or its
`products.json`; explicit paths are relative to the caller's working directory.

```bash
uv run --offline --no-sync python -m search.compare_offers --index data/index --left-product group:22268 --left-sku 197958 --right-product group:3667 --right-sku 3622
uv run --offline --no-sync python -m search.compare_offers --index data/index --left-product group:22268 --left-sku 197958 --right-product group:3667 --right-sku 3622 --output data/offer-comparison.html
uv run --offline --no-sync python -m search.compare_offers --index data/index --left-product group:22268 --left-sku 197958 --right-product group:3667 --right-sku 3622 --json --output data/offer-comparison.json
```

Default output is a self-contained HTML evidence table, suitable for opening locally in a
browser. `--json` instead emits complete evidence for both selected offers. Without `--output`,
the result goes to stdout. With `--output`, an atomic UTF-8 replacement happens only after
successful identity validation and rendering. Failures return a nonzero exit status with a
diagnostic on stderr, preserving existing output. No shared UI or entry point is modified.

Product keys and SKU identifiers are exact and case sensitive. Both must be supplied for
each side. An unknown product, absent SKU, SKU belonging to another product, duplicate product
key, duplicate SKU anywhere in the index, duplicate JSON field or invalid model shape is an
error. The tool never substitutes a cheaper or similar offer. Comparing an offer with itself
is allowed; unknown values still remain unknown.

The table shows product metadata and offer fields, including original name, URL, currency,
price, availability, description, raw fields and quantity conditions from
`offer.raw_fields.fields.sales_notes`. Each `offer.params[N]` row contains the original
parameter name, value and unit at zero-based source position N. Repeated names, identical
duplicates, conflicting values and differing units remain in source order. Alignment is by
position, not by semantic interpretation of parameter names.

The final column labels raw values `equal`, `different` or `missing`. Absent or null values
are `missing`; false availability remains false. A null model price means
`unknown — цена по запросу`, never free. Original feed price strings, SKU attributes and
quantity notes remain in raw fields. Prices and availability describe the supplied snapshot,
not a live market observation. No currency conversion, price subtraction, savings, licence
suitability or compatibility inference is made. Field equality cannot prove that two offers
are interchangeable. Quantity notes do not prove a promotion.

HTML displays at most 200 attribute rows and 2,000 characters per cell, stating total,
displayed and omitted counts and marking truncated cells. The source SHA is always visible.
Use `--json` for complete untruncated selected evidence, including all parameters, units and
raw fields. HTML has no scripts or external assets, escapes source text and makes only
conservative absolute HTTP(S) URLs without credentials clickable. Other URLs remain text.

JSON schema version 1 contains:

- `source.products_sha256`: SHA-256 of the exact JSON bytes read and decoded by this run.
- `source.product_count`: number of product rows in that source array.
- `left.product`, `right.product`: exact selected source product objects excluding their
  variants arrays. This includes supplied catalogue dates in `raw_fields.catalog_date`;
  missing source dates remain missing. No current date is substituted.
- `left.offer`, `right.offer`: complete original selected variant objects with ordered
  parameters, units and raw fields. Other variants are excluded from the report.

Output validation rejects the source JSON and canonical companions `metadata.json`,
`search.sqlite3`, `.current` and `products.json` in the supplied and resolved source
directories, including symlink and hardlink aliases. It runs before creating an output
temporary file, and again before replacement. Sources and frozen evaluation inputs are read
only. Protection covers the canonical index evidence; it does not promise to identify every
unrelated file outside that index.

## Reproduce on the committed fixture

The example compares genuine fixture SKU 197958 (КриптоПро, `group:22268`, with repeated
parameters and units) and SKU 3622 (Kaspersky, `group:3667`, with quantity conditions).
These are two different products used to demonstrate evidence differences, not a suggested
substitution or compatible pairing. Build the small fixture index, then invoke the CLI:

```bash
uv run --offline --no-sync python -m search.build tests/fixtures/feed_sample.xml --output data/comparison-fixture
uv run --offline --no-sync python -m search.compare_offers --index data/comparison-fixture --left-product group:22268 --left-sku 197958 --right-product group:3667 --right-sku 3622 --output data/offer-comparison.html
uv run --offline --no-sync python -m search.compare_offers --index data/comparison-fixture --left-product group:22268 --left-sku 197958 --right-product group:3667 --right-sku 3622 --json
uv run --offline --no-sync pytest -q tests/test_compare_offers.py
```

The tests create canonical JSON from the genuine committed fixture via the feed parser and
invoke the actual module in subprocesses. They independently compare both selected offers
against the XML and verify source preservation. Explicitly synthetic controls exercise
duplicate and absent identities, conflicting repeated values, unknown prices, mixed
currencies, hostile text and URLs, output aliases, generation symlinks, bounded HTML and
complete JSON. These checks are fixture/synthetic evidence, not full-feed measurements.
