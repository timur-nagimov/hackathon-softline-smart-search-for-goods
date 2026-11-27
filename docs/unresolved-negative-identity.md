# Negative identity scope

`understand()` separates an explicit negative identity from the positive request
before correcting brands or extracting identity qualifiers. The supported markers
are `без`, `не`, `кроме`, `without` and `not`. An unresolved or misspelled negative
name cannot supply the positive item's edition, version or year. It cannot create
an exclusion through fuzzy repair. Exclusion selectors require actual catalogue
names, vendors, categories or sourced aliases.

A negative identity ends at the next explicit clause delimiter or at a recognized
purchase/platform clause after the name. For example:

| Query | Positive requirements |
| --- | --- |
| антивирус без Kaspersky для 10 компьютеров на Astra Linux на 1 год | 10 devices, Astra Linux, 12 months; Kaspersky excluded |
| антивирус не Kaspersky на 10 пользователей | 10 users; Kaspersky excluded |
| Word 2019 кроме Excel 2021 на 2 года | positive year 2019 and 24 months; negative year 2021 stays with Excel |
| Harbor Utility without Unlisted Orbit Basic Edition version 9.8 2099 for 7 users | 7 users; no positive edition, version, year or invented exclusion |

Complete sourced names take priority over this boundary. An excluded product
literally named `Beacon for 7 users` consumes that entire name; its internal count
does not constrain the positive item. Likewise, `без продления` negates that noun
and does not request renewal; a following `на 50 пользователей` still supplies
the user count. The purchase parser validates raw numeric syntax before a clause
can end negative identity scope. Malformed terms cannot invent a valid duration
or a positive identity qualifier.

`кроме того` and `кроме этого` are connective phrases. They do not create an
exclusion or erase the following request. Existing `не только` / `not only`
controls and complete literal names containing `кроме` retain their behavior.

The public interfaces and selector shape are unchanged. `positive_query()` is a
retrieval helper that removes resolved selector spans; it does not infer unknown
exclusions. `understand()` owns the broader identity-scope interpretation and
returns the original normalized query along with independently parsed constraints.

`tests/test_unresolved_negative_identity.py` covers known, unknown and typo names,
all five markers, purchase and platform clauses without delimiters, complete
literal names, invalid raw terms, and unchanged product/source dictionaries.
The review regressions use the genuine versioned feed through parser, memory,
freshly built SQLite FTS, injected HTTP, disk-index HTTP and offline agent fallback.
Synthetic grammar controls are labelled in the test fixtures.

```sh
uv run --offline --no-sync pytest -q tests/test_unresolved_negative_identity.py
```
