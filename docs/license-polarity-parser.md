# Licence clause helper

`search.license_polarity.parse_license_polarity(text: str) -> dict` is a pure,
stdlib-only query parser. Pass the original query before normalization; the helper
does not mutate it, access a catalogue, load knowledge, or establish source SKU
entitlement. T-1357 owns integration into understanding/ranking and memory, SQLite
and HTTP verification. No existing module or shared model is changed here.

The returned JSON-compatible mapping always contains all four keys:

| Key | Meaning |
| --- | --- |
| `license_type` | `"new"`, `"renewal"`, or `None`; only a consistent explicit positive requirement is returned |
| `excluded_license_types` | Deduplicated exclusions, always ordered `new`, then `renewal` |
| `ambiguous` | Both types are positive, one type is both positive and excluded, or both types are excluded |
| `spans` | Ordered, nonoverlapping `[start, end]` Python character offsets in the original string; end is exclusive |

Spans cover recognized **type phrases only**, including a noun when present.
They exclude negators, contrast/conjunction words, quotes and unrelated query text.
An elliptical adjective in `new or renewal licence` has its own `new` span.
Offsets are Unicode character indices, not UTF-8 byte indices. They are extraction
evidence, not safe instructions to delete complete clauses: callers must preserve
query identity and other constraints when integrating. Exclusion polarity is
reported in `excluded_license_types`; there is no per-span polarity subfield.
Every invocation returns fresh lists, including the nested span lists.

Examples:

```python
from search.license_polarity import parse_license_polarity

parse_license_polarity("новая лицензия без продления")
# {'license_type': 'new', 'excluded_license_types': ['renewal'],
#  'ambiguous': False, 'spans': [[0, 14], [19, 28]]}

parse_license_polarity("without renewal")
# {'license_type': None, 'excluded_license_types': ['renewal'],
#  'ambiguous': False, 'spans': [[8, 15]]}

parse_license_polarity("new or renewal licence")
# {'license_type': None, 'excluded_license_types': [],
#  'ambiguous': True, 'spans': [[0, 3], [7, 22]]}
```

An either/or is allowed by the user but cannot be represented as a single
positive type in this interface. It therefore sets `ambiguous=True`, just as an
incompatible conjunction does. Consumers must not turn either case into a
renewal-only requirement, nor assert a positive type is fulfilled. Positive versus
excluded contradictions retain their exclusion evidence and suppress the positive
type. A negative-only clause never invents the opposite positive requirement.
Unknown/unrecognized text yields `None`, `[]`, `False`, `[]` respectively.

The bounded grammar recognizes Russian new/primary/full licence adjective forms,
licence-first forms, `продление`/`продлённая` inflections, and English new/full,
license/licence plurals, renew/renewal/renewed/renewing. Matching is case insensitive
on the original text, including `ё`; no casefold/normalization changes its offsets.
Local RU `не`, `без`, `нет`, `кроме`, `исключая` and EN `not`, `no`, `without`,
`except`, `excluding`, `neither` support bounded auxiliary words. Immediate
`не нужна`/`is not required` suffixes also negate a type. Direct coordinated type
lists inherit a negation through up to four of the same auxiliary/filler words
used after a direct negator: English articles `a`, `an`, `the`, `any`, forms of
`is`, `are`, `need`, `want`, `require`, and Russian forms of `нуж…`, `требу…`,
`покупать`, `покупки`, `автоматическ…`. This also applies to shared-noun lists.
For example, both `without new licences and any renewals` and
`without the new licence or the renewal` exclude both types and return
`license_type=None`, `ambiguous=True`. Punctuation, contrast words, unrelated
words and opaque quoted identities stop that inheritance. `не только`/`not only`
do not supply an exclusion.

Quoted multiword identities/context are opaque when their entire content is not
a recognized type phrase. Thus `"Renewal Studio" new license` does not demand
renewal, and negators in an opaque quoted title cannot negate an outside type.
A quoted type alone, such as `без «продления»`, still contributes evidence.
Explicit history/information context such as `renewal history` and
`справка о продлении` is ignored. This is bounded syntax, not catalogue identity
resolution or universal language understanding: unquoted ambiguous product names,
arbitrary intervening prose, nested quotations and hypothetical/double-negation
logic require additional caller context rather than entitlement inference.

Verification uses deterministic synthetic cases through the public helper entry:

```bash
.venv/bin/python -m pytest tests/test_license_polarity_parser.py -q
.venv/bin/ruff check src/search/license_polarity.py tests/test_license_polarity_parser.py
```

The tests specify every field and independently locate expected phrase spans,
including repeats, negative-only input, reordered clauses, disjunction, conflicting
clauses, quoted identities, unknown input, and unchanged Unicode source strings.
These tests do not claim downstream SKU/API/FTS or full-catalogue verification.
The required project-wide `bash scripts/check.sh` remains subject to the lead's
actual-runner serial admission and the T-1355 verification gate.
