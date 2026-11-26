# Exact source SKU lookup

`search.exact_sku.resolve_exact_sku(query: str, products: Sequence[Product])`
is a pure helper for T-1287's ranking integration. It imports only the standard
library and the existing Product model. It does not perform ranking or choose a
price, URL, licence or stock status.

The helper accepts one complete original `Variant.sku` token, optionally preceded
by the ASCII marker `SKU` and whitespace. Only the marker is case insensitive.
Outer query whitespace is trimmed; identifier case, leading zeros, punctuation,
Unicode spelling and normalization form are preserved. Unicode whitespace may
surround the query or separate the marker and identifier. Internal whitespace,
extra words, purchase constraints and exclusions are rejected. There is no
substring, fuzzy, vendor-code or product-key matching.

The result is `None` for an empty, longer or absent identifier. An existing token
returns a fresh dictionary:

```python
{
    "product_key": "group:121231",  # None when ambiguous
    "sku": "487941",              # original, literal source SKU
    "explicit": True,             # query included the SKU marker
    "ambiguous": False,
}
```

An ambiguous result always has `product_key=None`. Ambiguity includes the same
SKU under different product keys, or different source offer evidence for the
same SKU under one key. Duplicate rows retain identity only when every Variant
field agrees, including ordered parameters and `raw_fields`; even a difference
in raw price spelling is treated conservatively. Product or variant order,
availability and price cannot break ties.

Bare tokens of one to three digits (including `365`), years `20xx`, dotted or
comma-separated numeric releases (optionally prefixed with `v`/`V`), and `v`/`V`
followed by digits remain ambiguous when they exist in the catalogue. A release
may include a suffix introduced by `-` or `+`. The explicit marker bypasses only
this bare-token guard; it cannot override conflicting source rows. Tokens that
do not exist still return `None`. This policy declines an identity shortcut;
it does not parse or redefine the query interpreter's years or versions.

Every call scans the supplied current products and leaves all models, fields
and list order unchanged. It retains no cache or references between calls. Callers
may mutate the catalogue between calls without stale lookup results.

T-1287 owns use of this helper in rank, HTTP/API, memory/FTS parity, selected SKU
price/URL and 466-query DEV validation after T-1269. It must use only an
unambiguous result as identity evidence and retain the original query and hard
constraints. A rejected longer request must continue through normal query
interpretation. No rank/API integration is included in T-1376's owned paths.

Focused validation uses the original feed fixture (without renumbering offers)
and explicitly synthetic catalogues:

```bash
.venv/bin/ruff check src/search/exact_sku.py tests/test_exact_sku_lookup.py
.venv/bin/python -m pytest -q tests/test_exact_sku_lookup.py
```

These exercise original SKUs `487941`, `487942`, `197905`, `3574` and `503657`,
novel identifiers, conflicting duplicates, ordering, Unicode and case controls,
constraint/exclusion rejection, and catalogue mutation without stale results.
They do not establish complete application integration or full-suite success.
