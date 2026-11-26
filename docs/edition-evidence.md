# Selected-SKU edition evidence

`search.edition_evidence.edition_status(requested, fields, identity_title="")`
returns `match`, `conflict` or `unknown`. The caller supplies an already interpreted
edition label and an ordered sequence of **original selected-SKU edition parameter
strings**, including repeated values. The optional title is the selected SKU's
identity title, with compatibility targets removed by the caller. No inputs are
mutated. This helper does not interpret queries or select a SKU.

An unambiguous positive label can confirm the requirement. Comparison uses the
existing normalizer, so case, whitespace and Unicode normalization are handled
consistently. The requested label is generic; it need not be Special/Common or a
known vendor's edition. Other `<word> Edition` labels preserve the existing
bounded vocabulary and can supply conflicting evidence. No label translation,
abbreviation expansion or vendor knowledge is invented.

The helper inspects original punctuation before normalizing clauses. Bounded
RU/EN negatives such as `not`, `не`, `excluded` and `unsupported` never establish
positive evidence. Repeated positive/negative assertions and multiple positive
edition labels remain unknown. Quoted mentions, `not only` / `не только`, and
explicit upgrade/transition language also remain unknown. This is deliberately
bounded evidence parsing, not universal natural-language understanding.
Semicolons, sentence punctuation, newlines and contrast words bound clauses;
commas, colons and brackets retain attached qualifiers such as
`Special Edition (unsupported)`. A negative belonging to an independently
separated clause without an edition label does not negate a later label.

Nonempty explicit fields are authoritative: unknown fields cannot be repaired
by a positive title. Only absent or whitespace-only fields permit title fallback.
A contradictory or ambiguous edition assertion in the title vetoes a field
confirmation. A sole other positive edition or a sole explicit exclusion of the
requested edition returns conflict; ambiguity returns unknown. Both outcomes
must suppress claims that the selected SKU satisfies the edition requirement.

Synthetic regression entry point:

```bash
uv run --offline --no-sync pytest -q tests/test_edition_evidence.py
```

Integration is owned by T-1408. This task deliberately changes no ranking, query
understanding, API, shared model or existing public-oracle files. The helper's
focused tests do not demonstrate that the public API already uses it; T-1411's
independent public-entry tests verify the integration separately.
