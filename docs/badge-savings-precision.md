# Exact savings on comparison badges

`badges_for_variant` shows a dated comparison when two offers have matching
articles, currencies, configurations and purchase terms. The observation must
identify the selected product and SKU, match its catalogue price, and provide
the store, source URL and a timestamp within the preceding 24 hours. If either
offer includes a source record, its URL must match that offer and the record
must confirm an authorized, successful observation within the same window.
The badge carries the source, date, store and comparison conditions.

Savings are the competitor’s price minus the catalogue price, using the decimal
spelling of each input (`Decimal(str(price))`). The calculation uses its own
decimal context with enough precision for both operands and leaves the caller’s
precision, exponent limits, traps and flags unchanged. A badge requires a
strictly positive exact difference that survives conversion to the JSON
`delta` field. Integral differences use an integer. Fractional differences
use a float whose decimal spelling reproduces the exact difference.

| Catalogue price | Competitor price | Result for RUB |
| ---: | ---: | --- |
| `100` | `8325352.9` | `delta = 8325252.9`, shown as `8325252.9 ₽` |
| `0.1` | `8325352900000000` | Badge omitted because `8325352899999999.9` cannot round-trip through a JSON float |
| `1152921504606847201` | `1.1529215046068472e+18` | Badge omitted because the exact difference is `-1` |

The label uses fixed-point notation and trims trailing fractional zeros. RUB
and RUR display as ₽. Other currencies display their original code.

## Run the regression tests

```sh
uv run --offline --no-sync pytest -q tests/test_badge_savings_edges.py tests/test_badge_savings_precision.py tests/test_badges.py
```
