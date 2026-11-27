# Supplied identity candidates

`search.identity_candidates.candidate_identities(query, identities) -> list[dict]`
is a pure proposal helper for the query owners. It is not yet called by
`understand`, ranking or HTTP. T-1436, which integrates the T-1235/T-1243 parser
stack, owns that integration, any candidate prefiltering, and its selection,
exclusion and constraint behavior.

Each supplied mapping requires nonempty string `product_key` and `name` and may
include `aliases`, a list/tuple of explicitly sourced nonempty strings. The caller
is responsible for retaining and validating alias provenance. The helper never
loads knowledge, a catalogue, a persisted cache or external sources; its only
retained state is the bounded token-form cache described below. Other record fields
are ignored; caller records and their nested values remain unchanged. Invalid
input raises `TypeError` or `ValueError`. Every record is validated in order,
and the iterable is consumed once, even when the query has no tokens. Thus an
empty query still rejects a bad record, while valid records yield `[]`.

Each result has:

| Field | Meaning |
| --- | --- |
| `product_key`, `name` | Original supplied identity and display name |
| `start`, `end`, `matched` | Half-open Python string offsets into the original query; `matched == query[start:end]` |
| `source_kind`, `source_name` | `name` or `alias`, and its original supplied string |
| `mechanism` | `exact`, `normalization`, `translit` or `typo` |
| `evidence` | Normalized matched text and source name, token/character specificity, transliteration direction and correction details |

Matching uses the existing `search.normalize.normalize` and `transliterate` in
both directions, without phonetic aliases, stemming, layout repair or a second
transform table. Complete token sequences must match the supplied full name or
alias. Separators follow the existing normalizer. For example, caller-supplied
`SCAD Кристалл` matches `scad kristall`. Cyrillic `скад` does not mechanically
match `SCAD`; that spelling requires an explicit supplied alias.

The fuzzy position is the first token of a compared window. That token may
receive one Damerau–Levenshtein edit, but only when both its query and source
spellings are alphabetic. This rule is positional, not a linguistic brand
detector. A name starting with a number, such as `2024 Office Suite` or
`Office1 Suite Pro`, gets no edit. The brand inside `Orbita Astra Linux` is
never edited either, because it is not first. The source comparison spelling must
have at least five characters; the query spelling must have at least four
(allowing a single deletion). Both are at most 64 characters. At least one
subsequent token must match exactly after the same mechanical transform.
Numeric, version, edition and plan tokens after the first are never edited. A
single-token identity receives no spelling repair.
Correction evidence records both original normalized tokens, their comparison
spellings, metric, distance and bound. There are no product/query allowlists.

Results with no edit precede edited results. Within each group, longer supplied
token sequences precede shorter ones, then longer character sequences, earlier
query spans, mechanism strength and stable source/key/name tie breakers. Thus a
longer transliterated full name survives an exact short prefix. Exact full names
precede corrected candidates. Input and alias order do not affect the result.
For a given product/span only the strongest explanation survives; separate
occurrences remain distinct for the caller's clause and polarity handling.

A candidate proves only that the named span matches a supplied identity under
these rules. It never proves that the whole query is satisfied. In
`atsra linux special edition 2099 unknown plan`, the Special Edition span can be
proposed, and the trailing text remains outside `end`. The caller must preserve
that text, parse constraints and reject unsupported qualifications. A year inside
a supplied identity must match; `2025` cannot become `2024`. The inherited
normalizer treats a sign as a separator: even a matched `-2024` is not a verdict
that the original numeric expression is valid. No entitlement, relevance,
compatibility, availability or constraint status is emitted.

## Cost and reuse

Offset recovery normalizes successive query prefixes to preserve Unicode/NFKC
expansions, composed characters and joined word/version boundaries. Its worst-case
cost is quadratic in query length, appropriate for short search text.

Matching compares three forms of each token: untransformed, `ru_to_en` and
`en_to_ru`. A dictionary created inside each call memoizes those forms for query
and identity tokens alike. Each unique token is therefore transliterated at most
once per direction per request, however many query windows and sources compare it.
Transliteration work scales with unique query and identity tokens, not with their
cross-product. Across calls, a `functools.lru_cache` of 32,768 entries retains
forms only for tokens of at most 64 characters, keyed by the immutable token
string. Records, names, aliases and product keys are never cache keys. A caller
that mutates or reuses its mappings therefore cannot receive stale matches.
Longer tokens are computed once per request and not retained.

The query is indexed by token form. Each source then compares only the windows
whose anchor token equals a query token in some form. The anchor is the sole token
of a single-token source, otherwise the second token, because only the first may
be edited. Every mechanism requires that equality, and windows are visited in the
original ascending order, so outputs, spans and order are unchanged. Sources
longer than the query are skipped. Records are still validated one by one, in
order, from a single pass over the iterable.

Callers should still supply their bounded identity set: total matching cost also
scales with the number of supplied identities.

## Controls

Run the focused synthetic controls with
`uv run --offline --no-sync pytest -q tests/test_identity_candidates.py` and lint the
two owned Python paths with `uv run --offline --no-sync ruff check`. The original
48 controls cover the required Astra/SCAD cases, a separate Veeam family, exact
precedence, unknown qualifiers, versions/years, malformed input, raw offsets,
aliases, ordering and mutation.

Seven T-1513 controls check the optimization against an independent oracle: the
pre-change T-1378 helper, copied verbatim into the test module. They require
exactly equal outputs, spans, order and error type/message over:

- all 70 original control inputs plus 10 malformed inputs;
- 150 seeded novel cases (first-token transposition, deletion, insertion and
  substitution, translit spellings, Unicode/NFKC noise, repeated mentions under
  both polarities, aliases, single-token and numeric-first names);
- a 1,532-identity catalogue with shared product vocabulary.

They also:

- count transliterations: at most two per unique query/identity token, none on a
  warm repeat, and over 20 times fewer than the oracle;
- check that long tokens are computed once per request but never retained;
- mutate the same list, dicts and `MappingProxyType` views in place between calls,
  including generator and iterator inputs, and require fresh results and unchanged
  inputs;
- show that the edit position is the first token, not a detected brand.

## Validation

T-1378 shipped the helper with 48 synthetic controls and a full
`bash scripts/check.sh` pass.

T-1513 measured the helper in one process on the same runner (Python 3.15.0),
against the oracle above. It used `_representative_catalogue()`, `_SHORT_QUERY`
and `_LONG_QUERY` from the test module, and asserted equal outputs:

| Query | Pre-change median | Optimized cold | Optimized warm | Speed-up (warm) |
| --- | --- | --- | --- | --- |
| 64 characters, 1,532 identities, 3 candidates | 0.743 s | 0.028 s | 0.0086 s | ~87x |
| 888 characters, 1,532 identities, 24 candidates | 13.99 s | 0.079 s | 0.058 s | ~240x |

The suite times only the short query and requires at least 10x, leaving room for
noise under the parallel check. Most of the remaining long-query time is
prefix normalization in offset recovery. It was left unchanged to keep exact
Unicode offsets. After merging main, `bash scripts/check.sh` passed Ruff and 6,993
tests in 421 s, including all 55 helper controls.
