# Compound licence duration helper

`search.compound_terms.parse_compound_duration(text: str) -> dict | None` is a
pure helper. It does not import or modify query understanding, rank, API, source
SKU evidence, knowledge, or evaluation data. T-1350 owns its integration after
the preceding parser task T-1232 and this helper have been reviewed.

The three outcomes are:

| Outcome | Return value |
| --- | --- |
| No recognized mixed year/month region | `None` |
| One supported additive compound | `{"duration_months": 18, "spans": [[start, end]], "ambiguous": False}` |
| Recognized unsupported/ambiguous compound | `{"duration_months": None, "spans": [[start, end]], "ambiguous": True}` |

Offsets are half-open Python string indices into the **original supplied text**.
No normalization, NFKC or casefolded copy supplies offsets. Spans include a local
purchase/range prefix (`на`, `for`, `from`, etc.), internal connectors, numbers
and units. They exclude unrelated product/version/year/capacity text. Each
recognized compound contributes one span; disconnected compounds contribute
separate spans and are conservatively ambiguous, even if their totals agree.
Results use fresh dictionaries/lists on every call.

For example, `"Lumen CSP5.0 на1год и6месяцев 9 users"` returns 18 months with
span `[13, 29]`: slicing the original string with that span yields precisely
`"на1год и6месяцев"`. Both accepted and rejected spans should be excluded from
product-version/year extraction by the integration owner. A recognized rejected
compound must suppress fallback to the first single-unit duration. `None` leaves
single-unit parsing to the existing parser. This module does not itself handle
query clause polarity, identities, source entitlements or SKU selection.

The supported grammar is deliberately bounded: exactly two adjacent or conjoined
components, one year and one month, in either order. Russian unit inflections and
`мес`/`мес.`, English year(s)/month(s), case differences, compact syntax,
Unicode whitespace, `и`/`and`, `&` and additive `+` are supported. Decimal comma
and dot use exact rational arithmetic: each component must independently express
whole months, and the total must be positive. Zero is allowed as one component.
`6months+1year` is additive; a leading sign or a sign following `и`/`and` is
unsupported. Arbitrary words and sentence punctuation end a region; this is not
a general natural-language grammar.

Disjunctions, symbolic/word ranges, signed values, scientific notation (including
repeated/whitespace-split exponent tails), fractional glyphs, malformed decimal
syntax, missing quantities and extra connected components yield rejected spans.
Number-like regions are consumed before strict decimal validation, following
T-1183's protection against numeric suffix extraction. Separately bounded native
version numbers remain outside those regions. Python's integer-string conversion
limit is respected: an oversized recognized numeric region is rejected whole if
exact conversion raises `ValueError`; no process setting is changed.

Validation uses the public helper directly in
`tests/test_compound_term_parser.py`, with independently computed original-offset
and rational-arithmetic expectations, product-prefix controls, reversed/decimal
forms, malformed regions, conflicting compounds and long numeric inputs. Run:

```sh
uv run --offline --no-sync pytest -q tests/test_compound_term_parser.py
uv run --offline --no-sync ruff check src/search/compound_terms.py tests/test_compound_term_parser.py
```

These checks establish the helper contract only. T-1350 must prove actual
understand/search/recommend/HTTP selected-SKU behavior and complete 466 DEV parity
on its reviewed merged runtime; no such product-level evidence is claimed here.
