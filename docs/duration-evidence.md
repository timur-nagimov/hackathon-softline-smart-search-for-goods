# Selected-SKU duration evidence

`search.duration_evidence.duration_status(requested_months, fields, identity_title='')`
is a pure helper returning `match`, `conflict` or `unknown`. The request must be a
positive integer number of months; other values return `unknown`.

`fields` is an ordered sequence of **raw selected-SKU term strings**, each containing
the original value and its original unit, when present. For example, a parameter
with value `12` and unit `мес.` becomes `12 мес.`. Preserve repeated fields. Do not
pass normalized query clauses, product-family descriptions, another SKU's terms,
or inferred units. The helper does not mutate inputs, reorder fields or combine
separate values into a purchased total. T-1415 owns integration with SKU evaluation;
this task changes no ranking, query, API, model or source data files.

Nonempty fields supply positive evidence. The raw selected-SKU identity title is
the positive fallback only when all supplied fields are blank or absent. A known
contradictory title term, a title exclusion of the requested term, or a positive
perpetual title still vetoes matching fields. An unknown nonempty field cannot
gain confirmation from a matching title.

| Evidence | Result for 12 requested months |
| --- | --- |
| `12 месяцев`, `12months`, `1 year` | `match` |
| `18 months`, `2 года` | `conflict` |
| `не12месяцев`, `not12months`, `12 months not supported` | `conflict` |
| Repeated `12 months` and `not12months`, in either order | `conflict` |
| Repeated `12 months` and `24 months`, in either order | `conflict` |
| `not24months` alone | `unknown`; an excluded term proves no purchased period |
| Repeated `12 months` and `not24months` | `match` |
| `perpetual`, `бессрочная` | `conflict` for every finite request |
| `not perpetual`, `небессрочная` | `unknown`; negated perpetual proves no finite period |
| `не менее 12 месяцев`, `up to 12 months` | `unknown`, including alongside matching evidence |
| `0.9856 мес.`, `.75 months`, `1.5 years` | `unknown`, including alongside matching evidence |
| `12`, `12monthly`, `item12months`, `-12months`, `1/12months` | `unknown` |
| `unknown12months`, `неизвестно12месяцев` | `unknown`; no integer suffix is salvaged |
| `1 год 6 месяцев`, `1year+6months`, `12 or 24 months` | `unknown`; components never prove a total |

The bounded RU/EN exclusion grammar recognizes direct `не`/`not` (including compact
forms), `без`/`without`, `кроме`, `исключая`, `excluding`, `unsupported`, and selected
explicit unsupported/included/available suffixes. A qualifying clause with `не менее`,
`не более`, `not less/more`, `at least/most`, `от` or `до` does not establish equality
or a direct exclusion. Semicolons, newlines and bullet characters bound unrelated
polarity clauses. This is not general natural-language negation interpretation.

Independent known contradictions win over uncertainty. Unknown labels such as
`не определено` supply no evidence and, as in the existing evaluator, do not erase
an independent explicit field match. Recognized ambiguous numeric, fractional or
quantified assertions do prevent confirmation. Empty values are ignored. Decimal
separators, signs, fractions and word boundaries are checked before matching;
raw punctuation is never normalized into a positive integer. Only integer month
and year units from the existing evaluator are supported; no rounding, fractional
conversion, arithmetic or query-duration compound parser is used.

Multiple term mentions in one field/title are conservatively unknown unless an
explicit exclusion or perpetual conflict is independently established. Richer source
forms, including compound entitlement or support periods, need a separate source
grammar before they can prove a purchased period. Unsupported prose may remain
unknown; this helper does not claim complete interpretation of arbitrary terms.

Validation: `uv run --offline --no-sync pytest -q tests/test_duration_evidence.py`.
All cases are explicitly synthetic source assertions, not claims about feed rows.
