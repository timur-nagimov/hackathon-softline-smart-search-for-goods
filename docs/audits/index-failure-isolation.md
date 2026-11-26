# Index rebuild failure isolation audit — T-1062

The five additional public CLI boundary cases passed on 2026-11-26. No actionable
defect was found in these cases; no build/feed implementation was changed.
This is fixture-based failure-isolation evidence, not a full-feed performance or
search-quality measurement.

Existing coverage was checked before adding tests:

- `tests/test_build.py`: malformed/truncated XML, injected SQLite connection
  failure, injected publication failure, unmanaged output protection and replacement
  with the same source contents.
- `tests/test_feed.py`: unsafe XML/DTDs, unknown or missing categories, NaN price
  and missing software identity.
- `tests/test_index_fidelity.py`: full genuine fixture fidelity and synthetic
  invalid rebuilds (truncation, price, category, group, name, URL), including
  published file preservation and FTS key counts.

The new file `tests/test_index_failure_isolation.py` adds different corruption
boundaries, subprocess diagnostics and observable FTS query behavior. It does not
repeat the existing missing-name/URL/category or truncated-tail regressions.

| Additional case | Deliberate corruption | Observed CLI diagnostic |
| --- | --- | --- |
| `negative_oldprice` | Last candidate offer's old price becomes `-1` | `Invalid catalogue price: '-1'` |
| `category_cycle` | Last candidate offer's category becomes its own parent | `Category cycle at` |
| `trailing_document` | A second XML element follows the complete document | `Extra content at the end of the document` |
| `invalid_utf8` | Byte `0xff` immediately before `</offers>`, after valid offers | `Invalid bytes in character encoding` |
| `malformed_aliases` | Valid candidate XML, explicit alias file containing `entries: [` | YAML `ParserError` |

Each case builds an original usable index, invokes `python -m search.build` with
the damaged candidate over that same directory, and requires a nonzero exit,
the diagnostic above and no successful statistics on stdout. It then verifies:

- `load_products` through both directory and JSON paths returns the original
  complete Product/Variant dictionaries and exact original SKU set.
- Direct read-only SQLite reads return the original six FTS columns; those rows
  agree with product names, vendors, category paths and descriptions. A real
  `MATCH` query still finds the original product, and SQLite integrity is `ok`.
- JSON, SQLite and metadata bytes and the published generation pointer stay
  unchanged.
- A subsequent valid CLI rebuild replaces the generation with the exact new SKU
  set, coherent JSON/FTS data and no old SKU leakage; the retained original
  generation's three files stay byte-for-byte intact.

Both valid inputs are deterministic subsets of the committed genuine
`tests/fixtures/feed_sample.xml` (provenance: `feed_provenance.json`). The first
input keeps the first offer from each of the first four distinct product
identities; the replacement traverses from the end and keeps four distinct
identities' offers. All source categories are retained. The two SKU sets must be
disjoint. No SKU, price, product name or URL is invented for these valid controls.
The five damaged candidates and alias YAML are explicitly artificial corruption
controls in pytest temporary directories; they are never published as measured
catalogue or website evidence.

Reproduce the public-entry audit without starting a server:

```bash
uv run --offline --no-sync pytest -q tests/test_index_failure_isolation.py
```

To isolate one boundary, append e.g. `-k invalid_utf8`. Each test runs the actual
CLI three times (initial build, failed rebuild, successful replacement), captures
its diagnostic, and inspects the resulting public index files. There are no
actionable defects requiring a separate minimal reproduction or owner fix.

Validation: focused pytest **5 passed**; focused ruff **passed**. Fetched and
merged origin/main (`0cb6dac`, already up to date), then ran
`bash scripts/check.sh`: ruff **passed**, **644 tests passed in 19.67s**.
Reviewed the complete two-file diff against origin/main; `git diff --check`
passed. No shared-file wiring or interface changes were needed.

Limits: these cases do not simulate process termination, concurrent readers
crossing a successful generation swap, disk-full errors or durability across
power loss. Existing injected storage/publication tests remain in place.
