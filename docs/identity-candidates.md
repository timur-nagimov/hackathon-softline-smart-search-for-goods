# Supplied identity candidates

`search.identity_candidates.candidate_identities(query, identities) -> list[dict]`
is a pure proposal helper for the query owners. It is not yet called by
`understand`, ranking or HTTP. T-1235/T-1243 own that integration and its selection,
exclusion and constraint behavior.

Each supplied mapping requires nonempty string `product_key` and `name` and may
include `aliases`, a list/tuple of explicitly sourced nonempty strings. The caller
is responsible for retaining and validating alias provenance. The helper never
loads knowledge, a catalogue, a cache or external sources. Other record fields
are ignored; caller records and their nested values remain unchanged. Invalid
input raises `TypeError` or `ValueError`, including when the query is empty.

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

Only the first alphabetic token can receive one Damerau–Levenshtein edit. Its
source comparison spelling must have at least five characters; the query spelling
must have at least four (allowing a single deletion). Both are at most 64
characters. At least one subsequent token must match exactly after the same
mechanical transform. Numeric, version, edition and plan tokens after the brand
are never edited. A single-token identity receives no spelling repair.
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

Offset recovery normalizes successive query prefixes to preserve Unicode/NFKC
expansions, composed characters and joined word/version boundaries. Its worst-case
cost is quadratic in query length, appropriate for short search text. No new
mutable state or cache is retained; matching cost also scales with supplied
identities. Callers should supply their bounded identity set, not represent this
fixture check as a full-feed performance benchmark.

Run the focused synthetic controls with
`.venv/bin/python -m pytest -q tests/test_identity_candidates.py` and lint the two
owned Python paths with the existing ruff binary. The controls cover the required
Astra/SCAD cases, a separate Veeam family, exact precedence, unknown qualifiers,
versions/years, malformed input, raw offsets, aliases, ordering and mutation.
