# Suggestion price labels

`search.price_labels.decimal_price_text(price)` accepts the finite positive Python
`int`/`float` values supported by the shared models and returns
`format(Decimal(str(price)), "f")`. This expands scientific notation without
rounding or depending on the decimal context precision. Its decimal value equals
`Decimal(str(price))`; it does not recover precision lost before model ingestion.

Only the numeric text expression and its import change in `search.suggest`.
Selected prices remain numeric, unknown prices remain `None` with the label
`Цена по запросу`, RUR/RUB remain `₽`, and other currency strings remain plain
text in JSON. Retrieval, variant selection, response fields and ordering use the
existing implementation.

## Focused evidence

`tests/test_suggestion_price_labels.py` exercises direct `suggest` and actual
`TestClient(create_app(...))` GET `/suggest` without a lasting server.

- A1 parses the original versioned `tests/fixtures/feed_sample.xml`, filtering
  complete unmodified fixture groups `group:4143` and `group:173847`. SKU `228760`
  retains `21821.04 ₽`; SKU `205829` retains `8325252.9 ₽`. Each fixture group
  contains one SKU; this is not a claim of complete full-feed coverage.
- Independent fixture SHA-256 from A1456 message 4386, confirmed in 4389 and by
  source finder A1190 in 4387:
  `33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678`.
  Source-finder reference: commit `3fcbff85be59b33abc18f6b454e98b4e83226502`,
  Git blob `8224c606f932614c25af59fe69db6df430d0039b`, 4,213,999 bytes.
  The tests verify the hash before and after both entry points.
- A2 uses eight explicitly synthetic numeric amounts, including the smallest
  positive float, a long fractional float, scientific-notation floats and an
  exact 81-digit integer. It also checks two unknown-price controls, RUB/RUR,
  foreign currencies and inert markup currency text. Assertions preserve
  selected URL/SKU identity, numeric type/value, field and product order,
  caller/source data and independence from returned-label edits. A separate
  low-precision decimal-context check guards against accidental rounding.

On actual runner R1002 (`10.211.59.139-vpn.dhcp.yndx.net`):

```text
uv run --offline --no-sync ruff check src/search/price_labels.py src/search/suggest.py tests/test_suggestion_price_labels.py
All checks passed!
uv run --offline --no-sync pytest -q tests/test_suggestion_price_labels.py
13 passed, 1 warning in 0.68s
```

The warning is the installed Starlette/httpx TestClient deprecation. The first
test run exposed an incorrect synthetic ordering assumption; equal-length
synthetic product names now exercise the existing name ordering explicitly.
The genuine A1 cases passed on that first run as well.

The full `bash scripts/check.sh`, merge of current origin/main and publication
remain pending separate actual-runner admission from the lead, per task contract
and messages 4380/4386. No full-feed, DEV or benchmark run was performed.
