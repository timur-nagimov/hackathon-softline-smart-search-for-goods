# Exact comparison savings (T-1420)

All prices in the dedicated regression tests are synthetic observations using
example.org URLs and an injected 2026-11-26 UTC clock. They are not real competitor
claims. No catalogue, external snapshot or frozen evaluation data changes.

The public `badges_for_variant` comparison path interprets each supported numeric
price as `Decimal(str(price))`, subtracts with enough local precision to retain
the source digits, and formats the difference in fixed-point notation. Only
fractional trailing zeros are removed; integer zeros remain significant. RUB and
RUR retain the ₽ symbol; other currencies retain their original currency code.
Integral savings use a JSON integer; fractional savings use a JSON float.
If `Decimal(str(delta_numeric))` cannot reproduce the exact savings, the
comparison is conservatively hidden. For example, own 0.1 and competitor
8325352900000000 imply 8325352899999999.9, which the existing float field cannot
represent. The label and numeric field never make conflicting claims. Exact
integer savings remain supported even above the default 28-digit Decimal context.
Local precision aligns the finite supported numeric operands, including widely
separated float exponents, without changing the caller's decimal context.

The existing SKU, article, configuration, currency, terms, freshness and source
checks precede this calculation. Source/date/store/conditions and evidence status
remain unchanged. No source files are rewritten and caller objects are unchanged.
No suggestion-label module or shared interface is modified.

Independent tests cover the reported own 100 / competitor 8325352.9 case,
ordinary fractions, tiny and subnormal values, significant integer zeros,
integers exceeding the default decimal precision, currency labels, equal/cheaper
competitors, stale/mismatched/incomplete observations, caller decimal context,
JSON serialization and byte preservation through `load_badges`.
Strict precision boundaries also cover mixed exponents, reversed offers and
positive integer controls using the same expensive operand.

Focused validation uses the installed dependencies offline:

```sh
uv run --offline --no-sync ruff check src/search/badges.py tests/test_badge_savings_precision.py
uv run --offline --no-sync pytest -q tests/test_badge_savings_precision.py tests/test_badges.py
```

The full `bash scripts/check.sh` and publication remain pending separate actual
runner serial admission from the lead; bounded focused validation is not a full
project check.

Readiness evidence: the focused command passed **146 tests** (39 dedicated
precision cases and 107 existing badge cases); owned-file ruff and
`git diff --check` passed. Before the implementation, the initial 33-case
dedicated suite reproduced 22 failures and 11 passes. `origin/main` was fetched
and merged (already up to date at 0cc3553). No full check, install or publication
was performed. Lead messages #4411/#4416 reserve actual R1002 for earlier tasks;
resume only after separate serial admission, then merge current main and run
the required guarded full check before submission.
