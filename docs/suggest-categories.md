# Category autocomplete

`search.suggest.suggest` and `GET /suggest?q=` return catalogue leaf categories
alongside the existing query and product groups. For example, on the genuine
fixture, `Принтеры и МФ`, `Ghbynths` (English keyboard layout) and `Принтреы`
(a transposition) all suggest:

```json
{"category_id": "93995", "name": "Принтеры и МФУ", "count": 1}
```

`count` is the number of distinct catalogue product keys belonging to that
category with at least one known positive variant price. Multiple priced SKUs
in one family count once. Stock status does not change the count. Products with
only unknown prices still establish category membership, but contribute zero;
their category may therefore have `count: 0`. Empty categories are never offered.
Counts describe the supplied catalogue snapshot, independent of query constraints.
Existing semantic category suggestions receive the same field, using the actual
members resolved by the existing sourced category rules.

Leaf names come from `Product.category_path[-1]`, paired with its first category
ID: the feed builder retains the first offer's path when grouping a family.
Additional category IDs contribute membership to categories whose names are
known from another product. Ancestor names are not indexed as leaves. No feed
file or index is loaded per keystroke.

Leaf completion uses the existing prefix, keyboard-layout, transliteration and
bounded typo matching operations over a separate cached vocabulary. Matching
leaves appear first, deduplicated by category ID, followed by existing category
suggestions, within the requested limit. When existing product/alias matching
finds no entries, a category match also supplies its actual member products and
category-name query completion. Existing product/query matches retain their
order and scope. Catalogue snapshots share
the existing cache lifecycle; call `clear_cache()` after in-place edits.

Verify with:

```sh
uv run --offline --no-sync pytest -q tests/test_suggest_categories.py tests/test_suggest.py
uv run --offline --no-sync pytest -q -s tests/test_suggest_categories.py::test_a2_fixture_benchmark_p95
```

The latency test uses the project's benchmark measurement function, warmed
in-process calls, the genuine fixture, original benchmark queries and new
category queries. It enforces p95 below 50 ms, including each query separately.
These fixture measurements do not establish full-feed latency.
