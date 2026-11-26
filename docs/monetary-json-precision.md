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

## Validation and continuation

Implementation commits: `568d10b` (regressions) and `3bd2b38` (decoder/readers).
The preceding attempt recorded these completed checks:

- A1/A2: `.venv/bin/python -m pytest -q tests/test_monetary_json_precision.py`
  passed all 56 tests, including actual inspector, effect and analytics CLI calls.
- Existing readers: `.venv/bin/python -m pytest -q tests/test_inspect_product.py
  tests/test_effect.py tests/test_analytics.py` passed all 89 tests.
- Owned-file ruff and `git diff --check` passed.
- The unchanged independent T-1363 oracle reproduced the original defect before
  the fix (4 failed / 5 passed). Its post-fix run remains unverified: the external
  workspace file disappeared. The independent oracle/report was not modified.

Continuation A-1458 merged `origin/main` at `dad92d310701e2f470d4b8c4b6784f3b88ca4bbc`
normally, producing `788659fbc0e2219b0de0e03e24799e2e271c1715`, and reviewed the whole
task diff against the contract. `git diff --check` remained clean. Upstream changed
analytics failure-display identities, with no monetary loading change, so completed
focused checks were not repeated.

The required unfiltered `bash scripts/check.sh` has **not run** for this task.
This continuation is on R1002 (`10.211.59.139-vpn.dhcp.yndx.net`), while the formal
task objective admits only R1001 and explicitly requires R1002 to stop before the
full check. No install, full check or publication was attempted. Submission still
requires actual-runner serial admission, the specified external process-tree RSS
guard, a successful canonical run with preserved tracked inputs, and retained
exit/test-count/timing/peak/cleanup evidence. No full-feed or benchmark claim is made.

Lead message #4260 subsequently confirmed T-1232 also occupies actual R1002;
T-1366's unused R1001 reservation is released. The next continuation must await
explicit admission after T-1232's terminal run and publication. Do not repeat
completed focused checks. The 156 tracked tests/frozen-evaluation files have
aggregate SHA-256 `5e9edbc6ebe6b061cf23a88d6008b3ab9eaa801ac56be95766fd9239943f768d`
(sorted `git ls-files -z` order; each record is path bytes, NUL, then the binary
SHA-256 digest of file contents).
