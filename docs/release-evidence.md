# Selected-SKU release evidence

`search.release_evidence.release_status(requested, *, kind, fields,
identity_title='') -> str` is a pure source-evidence helper. It returns `match`,
`conflict` or `unknown`. It uses only the Python standard library and does not
select products, parse queries, establish compatibility or certify relevance.
T-1408 owns integration into the selected-SKU evaluator.

Pass `kind='version'` or `kind='year'`; another kind raises `ValueError`.
`fields` is a list or tuple of original version/year parameter strings belonging
to the selected SKU, including repeated fields in their original order. Do not
collapse parameters into a dictionary or normalize away punctuation. The helper
does not mutate, reorder or rewrite the caller's evidence. A string supplied as
the entire container, a mapping or another unsupported container returns
`unknown`. Non-string elements prevent a match rather than being stringified.

`identity_title` is optional, already isolated selected-SKU identity text.
The caller must remove unrelated OS/compatibility clauses before calling it.
Do not supply a group name, description, query, another SKU's title or a broad
compatibility statement. This helper does not construct or isolate a title.

## Numeric rules

Version requests are ASCII numeric strings: `5`, `5.0`, `5.2.7`. Dotted requests
require exact string equality: `5.0` does not match `5`, `5.00` or `5.0.1`.
A major-only request `5` accepts a sole purchased release `5`, `5.0` or `5.2`,
but not `15.0`. Two distinct positive releases, including `5.0` and `5.2`,
are contradictory even for a major-only request. Identical repetitions are fine.

Year requests are an integer (excluding booleans) or an ASCII string in
`2000`–`2099`, preserving the existing year scope. Matching is exact. A dotted
version `2024.1` cannot establish year `2024`. Float requests, numeric source
values, malformed numbers, signed/decimal-comma versions and attached arbitrary
letters do not establish a match. The helper never converts source numbers to
strings. Leading zeros retain exact dotted semantics; major-only comparison
uses the integer major, consistent with the existing evaluator.

Bare numeric values are accepted in version fields. In identity titles only
dotted versions or integers immediately introduced by `version`, `release`,
`версия`/`версии`/`версию`/`версий`, or `выпуск`/`выпуска` are version evidence.
An optional colon/equal sign and `not`/`не` may intervene. Bare title integers
such as `5 устройств` cannot establish a version. Exact four-digit years are
accepted from isolated identity titles independently of version evidence.

## Bounded source grammar

Matching ignores case and folds `ё` to `е`, while preserving number boundaries
and punctuation. Plain positive fields contain release numbers, optional
version/release/year labels, `supported`, `included`, Russian
`поддержива…`/`включ…` words, `and`/`or`/`и`/`или`, whitespace and the separators
`, : = / ( ) [ ] { } « » " ' &`. Unknown prose containing a release, uncertainty
words (`maybe`, `unknown`, `possibly`, `возможно`, `неизвест…`), question marks,
or comparison operators cannot establish a match. Malformed numeric fields
also prevent a matching title from rescuing them. Nonnumeric placeholders such
as `N/A`, `не указано` or `not specified` permit independent title evidence.

Explicit negative markers are `not`, `no`, `unsupported`, `excluded`,
`excluding`, `except`, `without`, `cannot`, common `isn't`/`aren't`/`doesn't`/
`don't`/`can't` contractions, `не`, `нет`, `кроме`, `без`, and Russian words
starting `исключ`, `неподдерж` or `недоступ`. Attached forms `not5.0`, `не5.0`,
`unsupported5.0`, `excluded5.0`, `except5.0`, `без5.0` and `кроме5.0` are
recognized explicitly. These are grammar rules, without product, source or
query allowlists.

Semicolons, newlines, `|`, `but`, `however`, `но` and `однако` separate clauses.
An explicit negative marker applies conservatively to **all releases in its
clause**, including comma/slash lists. Thus `not 4.0; version 5.0` can confirm
`5.0`, but `5.0, not 4.0` cannot. This deliberate limit avoids asserting positive
scope in ambiguous prose. Negation of the requested release is a conflict,
including when positive title evidence exists. A release present in both
positive and negative evidence is also a conflict. Different positive releases
conflict. Contradiction takes precedence over uncertainty. Negative evidence
about another release alone yields `unknown`.

This is not a general natural-language parser: it does not interpret ranges,
double negation, nested exception scope, arbitrary morphology, every contraction
or unsupported languages. A source statement outside this grammar needs review;
`match` only describes supplied release evidence, never overall SKU suitability.

## Focused verification

Run `uv run --offline --no-sync pytest tests/test_release_evidence.py -q` and
`uv run --offline --no-sync ruff check src/search/release_evidence.py
tests/test_release_evidence.py` (the latter is one shell command). Synthetic
tests exercise both acceptance criteria, original attached negatives, new RU/EN
clauses, major/dotted/year rules, title contradictions/fallback, malformed input,
order invariance and caller evidence preservation. Integration tests belong to
the integration owner; this helper's tests call its public entry point directly.
