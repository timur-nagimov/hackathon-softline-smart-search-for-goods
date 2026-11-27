# XML catalogue monetary precision

`parse_feed` validates every `price` and `oldprice` occurrence before constructing a
variant or computing a product minimum. Blank fields and actual decimal zero remain
unknown (`None`). Negative and nonfinite amounts raise `ValueError`.

The existing JSON/model numeric contract is retained. Integral amounts are stored as
Python integers, including integers beyond binary64's consecutive integer range.
Fractional amounts are accepted only when `Decimal(str(float(source)))` equals the
source decimal value. This uses the decimal spelling emitted by Python JSON, so ordinary
values such as `0.1`, `17.17`, `1.717e1` and trailing-zero equivalents remain supported.
It does not claim that binary floating point represents every decimal fraction exactly.
Unsupported values fail with `Unsupported catalogue monetary precision`, the field name
and SKU. For example, `9007199254740992.01` and `.02` cannot collapse to one known price.

Parsing is bounded to 1,024 characters after trimming outer whitespace. Nonzero values
must have adjusted decimal exponents between -324 and 308, convert to finite nonzero
binary64, and pass the decimal spelling check (or be integral). These bounds prevent
unbounded integer expansion for adversarial exponents and preserve the existing model's
finite-number constraint. Positive underflow is rejected rather than becoming unknown.
Decimal construction uses a local context; no process precision, exponent limits, traps
or flags are changed. Original XML bytes and raw monetary strings are never rewritten.
Repeated monetary fields retain their original order and first-field selection, but every
occurrence must validate.

The existing `python -m search.build` entry point propagates parse errors before creating
an index generation. No builder changes are needed. Synthetic CLI regressions verify
that failure creates no new output and preserves every file and pointer of an existing
successful generation. They also verify exact large integer JSON output, exponent
equivalence and source SHA-256 metadata.

Bounded verification commands (existing environment, no dependency installation):

```sh
uv run --offline --no-sync ruff check src/search/feed.py tests/test_feed_monetary_precision.py
uv run --offline --no-sync pytest -q tests/test_feed_monetary_precision.py
uv run --offline --no-sync pytest -q tests/test_feed.py tests/test_feed_xml_boundaries.py tests/test_feed_nested_scalar_rejection.py
```

The new monetary suite initially passed 61 tests. The existing feed/XML suites exercise
the genuine fixture, SKU/group/category/availability preservation and XML entity/scalar
boundaries. These are focused checks, not full-feed measurement or a canonical full check.
Full `bash scripts/check.sh` and submission require separate actual-runner serial admission.
