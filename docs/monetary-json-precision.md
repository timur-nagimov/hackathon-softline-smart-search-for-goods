# Monetary JSON precision

`search.build.load_products` and `search.inspect_product` validate source numeric
tokens before constructing models or emitting a report. Their shared private
decoder checks only `Product.min_price` and `Variant.price` / `Variant.oldprice`.
It does not interpret text, parameters or `raw_fields` as prices.

The public models and JSON shapes still use ordinary `int`, `float` and `None`.
Integer tokens remain exact Python integers, including `9007199254740993`.
Fractional and exponent tokens are supported when their exact source decimal
value equals `Decimal(str(float(token)))`. This is decimal-value equality, not
exact binary float equality: `0.1`, `17.17`, `0.1000` and `1717e-2` remain valid.
Trailing zeroes and token spelling are not preserved in model output; source
bytes are never rewritten. Existing finite-positive model validation still
rejects zero (including negative zero), negative, boolean and nonfinite prices.
Missing/null prices stay unknown. Currency and RUB/RUR comparison rules are unchanged.

A token such as `9007199254740992.01`, `1.00000000000000001` or `1e-400`
cannot survive that contract. Readers raise `ValueError` with
`Unsupported monetary precision` and the monetary field location before returning
any products. Overflow is rejected through the same diagnostic. Exact Decimal
values are used only for validation; no Decimal objects enter public models.
This conservative policy also applies to old prices and product minima, even
when a financial adapter would otherwise ignore them.

`search.effect` and `search.analytics` inherit validation through `load_products`.
Their CLIs fail before printing financial results or creating/replacing an
analytics report. The inspector also validates the entire input before selecting
a product and before writing JSON/HTML, keeping existing output intact on rejection.
This check cannot recover precision already lost by another producer before
serialization, or validate raw XML prices before index building.

Small synthetic regression command:

```sh
.venv/bin/python -m pytest -q tests/test_monetary_json_precision.py
```

Tests cover literal conflicting source tokens in both orders, exponent spellings,
large fractions, overflow/underflow, all three monetary fields, ordinary decimals,
large integers, nulls, invalid prices, metadata boundaries, RUB/RUR and the actual
inspector, effect and analytics CLIs. No full catalogue or external network is used.
