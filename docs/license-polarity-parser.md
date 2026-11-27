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
Local RU `не`, `без`, `нет`, `ни`, `кроме`, `исключая` and EN `not`, `no`, `nor`,
`without`, `except`, `excluding`, `neither` support up to four auxiliary words:
English `a`, `an`, `the`, `any`, forms of `is`, `are`, `need`, `want`, `require`,
and Russian forms of `нуж…`, `требу…`, `покупать`, `покупки`, `автоматическ…`.
Immediate `не нужна`/`is not required` suffixes also negate a type.

Direct coordinated type lists (`и`, `или`, `ни`, `and`, `or`, `nor`, `/`) inherit
a negation forward through up to four **noun-list fillers**: articles and
determiners `a`, `an`, `the`, `any`, and adjectival/participle forms `needed`,
`wanted`, `required`, `нужн(ый|ая|ую|ого|…)`, `требуем…`, `покупки`,
`автоматическ…`. This also applies to shared-noun lists. For example, both
`without new licences and any renewals` and `without the new licence or the renewal`
exclude both types and return `license_type=None`, `ambiguous=True`.

A finite predicate after the conjunction (`нужно`, `нужна`, `надо`, `требуется`,
`need`, `want`, `requires`, …) is not list filler. It opens a fresh clause with
its own polarity, so `не нужна новая лицензия и нужно продление` and
`не требуется продление и требуется новая лицензия` return the affirmed type
and exclude the other one, in either order.

A negative predicate trailing a coordinated list is shared by every item. The
suffix of one mention stops at the next mention, so the helper carries that
negation backwards through each direct coordination. Thus
`new licence and renewal are not required` and `продление и новая лицензия не нужны`
exclude both types. An item with its own adjacent affirmative predicate keeps its
polarity: `нужна новая лицензия и продление не нужно` returns `new` and excludes
`renewal`. The bounded affirmative vocabulary is `need`, `want`, `require`, `buy`,
`purchase`, `order`, `нужн(а|о|ы)`, `нужен`, `надо`, `требуется`, `хочу`, `хотим`,
`купить`, `покупаем`, `заказать`. With an unrecognized verb the shared negation
still applies, which is the conservative result: no invented positive.

Punctuation, contrast words, unrelated words and opaque quoted identities stop
inheritance in both directions. Lists that mix type mentions with other nouns
(`new licence and support are not required`) or with history/information context
(`renewal history`) are outside this coordination grammar. `не только`/`not only`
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
clauses, shared trailing negation, fresh affirmative clauses after a conjunction,
quoted identities, unknown input, and unchanged Unicode source strings.
These tests do not claim downstream SKU/API/FTS or full-catalogue verification.

## Historical author verification of revision bf3ad715

This section records the check of the earlier A3 revision. The review T-1495 fix
(shared trailing negation and fresh affirmative clauses) changed the helper and its
tests afterwards, so the source and test SHA-256 values below describe bf3ad715,
not the current files.

On 2026-11-27, the unchanged A3 repair
`bf3ad7158d4673e44efe7824f2f9e4f6e79f1933` was recovered and main
`b48db3049e34558dcd76aeeca7901a9d6ebcee9e` merged normally into frozen check
HEAD `893a16d07d0948cfc83ae4c05f1c52d4f037fc85`. Only this helper, its tests
and this document differ from that main. Whole owned diff reviewed; no shared
wiring, install, source/test change or repeated focused run was needed.

Author-only admission in task instructions and lead messages 4721/4727 followed
T-1414 terminal and process cleanup. Actual host was R1002,
`10.211.59.139-vpn.dhcp.yndx.net`, cwd task attempt `T-1375-e2-a3`, existing
Python 3.14.7. A complete numeric host preflight at 03:25:06.401798Z found
739 PIDs, no heavy job, and PID-deduplicated runner-root 27403 RSS
634,683,392 B; the guard's immediate preflight measured 716,193,792 B.

One unfiltered `bash scripts/check.sh` passed **Ruff and all 5,337 tests**,
exit 0, with one existing Starlette TestClient deprecation warning. Pytest took
593.62 s; guarded wall time was 607.292451 s, from 03:25:15.765006Z to
03:35:23.058017Z. The full run included all 68 public-helper cases:

- A1: RU/EN mixed/inverse/reordered clauses, negative-only exclusions and
  independently specified original Unicode offsets passed.
- A2: disjunction, contradictions, simple positives, unknown input, unchanged
  caller text and independent mutable results passed.
- A3: both formal coordinated-filler regressions, novel RU/EN and shared-noun
  forms, and punctuation/contrast/unrelated-word/opaque-quote controls passed.

The exact 4,842-byte guard from the appendix in
`docs/evidence-verifier-peak-memory.md` was recovered with SHA-256
`2485ada3ab865a9f6803cf28e75bb925b8b1cfe1b90ed6ecc906fd07fad80ded`.
Its 7e9 B job / 8e9 B runner-union thresholds did not fire. **Sampled** RSS
maxima were 5,639,340,032 B job and 6,283,526,144 B runner union.
Configured polling was 0.5 s, with 1,105 snapshots. Actual gaps in seconds:
min 0.534263, median 0.545763, p95 0.549941, p99 0.591179, max **3.827136**.
Exactly one exceeded 1 s, elapsed 528.336723 to 532.163860. This scheduling
gap was reported; samples do not prove a continuous memory bound. No retry ran.

All 1,637 tracked file hashes and HEAD matched before/after. Independent complete
numeric host process readback found all 182 observed job PIDs, descendants,
job PGID 19851 and guard PID/PGID 19841 absent (183 PIDs including the guard).
Both guard cleanup and independent cleanup recorded an empty remaining set.

Retained evidence under ignored `data/license-polarity-check/canonical/`:

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| check.log | 16959 | `89e60b8c0343aca407e8ffa6cec0aff54f12d6b2898744238c8d622fe8be9e12` |
| memory.jsonl | 264726 | `67b22cc730c6a13eb4e8e0530a26291fd1a64cb9e58c8b58c148a7c79cdeaaa1` |
| result.json | 28820 | `359332b81e0fc28c6131eadc5259b4e06056104014048141300af2c11172d5f4` |
| frozen-before.json / frozen-after.json | 204834 each | `12e3ac6785aee269c96961cfe429a076b11b3e991f7bfde99234cbf18910acc5` |
| preflight.json | 1560 | `a50db02f8ff387541f694a07956c6411340449e1fd09a296e4ace753c02007d9` |
| cleanup.json | 2116 | `da01db078b20491217e54d628fa0ab4d4cf79b06c75a419e067903ae093ddc40` |
| cleanup-final.json | 2174 | `43be75d35da55a18ef7a458989f586dc18c815ba34e43b1f6414e391ed8a74be` |

Frozen source SHA-256 is
`e75935b20094ea50c88d99e6965c2d3bdfa1978ddd7ae4902055aaf4ab4119d8`;
test SHA-256 is
`d044ea3e96324ec327292000a1157d1550e7c9d0207f4b1c97e4d88db4d885c3`.
This final update changes documentation only. Native publication remains blocked
by the task's independent review and new runner-placement gates; no submission,
native validation or push was triggered. T-1357 still owns selected-SKU,
memory/FTS/API and 466-DEV integration; helper verification does not establish it.
