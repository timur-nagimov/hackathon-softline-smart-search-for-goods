# Supplied source platform evidence

`search.platform_evidence.platform_status(requested, fields, fallback_text='')`
returns the string `match`, `conflict` or `unknown`. It is a pure helper: no I/O,
catalogue lookup, query interpretation, certificate lookup or entitlement inference.
T-1397 owns integration into ranking, context and API consumers.

Pass canonical requested names as a list, and original selected-SKU OS/platform
parameter values as an ordered list of strings. Preserve repeated parameters;
do not join values or convert parameters to a dictionary. The helper reads these
sequences without changing their order, content or strings. Reordering fields or
requested names produces the same result; no last-field-wins rule applies.

Canonical names are `Windows`, `Linux`, `Astra Linux`, `macOS`, `Android`, `РЕД ОС`.
Names are case insensitive in source strings, with Unicode NFKC, whitespace and
ё/е normalization. Recognized spellings include Windows/винд…, Linux/линукс…,
Astra Linux/Астра Линукс/Astra/Астра/Астре/Астру, macOS/mac OS,
Android/андроид… and РЕД ОС. Matches have word boundaries. Astra Linux is one
name; neither generic Linux nor a named distribution proves support for the other.
Unknown requested names, noncanonical request spelling and empty requests return
`unknown`. There is no vendor or query whitelist.

## Result and precedence

- `conflict`: at least one requested OS has an explicit negative assertion,
  even if another field or fallback asserts support. Contradictory positive and
  negative repeated fields therefore return `conflict`.
- `match`: every requested OS has positive evidence, without an unresolved mention
  of that OS or a detached unresolved source clause. Duplicated positives are fine.
- `unknown`: otherwise, including absent metadata, architecture alone, unsupported
  syntax, incomplete requests and an OS list that does not mention the requested OS.
  A different OS does not prove exclusion of an unmentioned OS.

Fields take priority over fallback positives. Fallback positives are considered
only when fields are absent, empty or contain only recognized architecture tokens.
An unknown platform or unresolved field blocks fallback confirmation. Fallback
negatives are always retained and can veto positive fields. A fallback bare name or
incidental title mention is not positive evidence: `Linux utility` is unknown;
`for Linux` and `Supported: Linux` are positive complete fallback clauses.
Use the original selected SKU's text, never aggregate sibling SKU evidence.

## Bounded syntax

The parser accepts complete clauses, rather than extracting a name from arbitrary
prose. Semicolons, newlines, sentence punctuation and `but`/`но`/`однако` separate
clauses. Dots inside numeric versions stay intact. A predicate applies to the
whole comma/slash/plus/ampersand/and/or/и/или list in its clause. Use a semicolon
for independently polarized lists. Optional numeric versions and x86, x86-64,
x64, 32-bit, 64-bit architecture tokens may follow names; they do not assert any
version or architecture suitability.

Accepted forms (OS means a recognized name or list):

| Form | Examples |
| --- | --- |
| Bare OS field, optional label | `Windows; Linux`, `ОС: Android / macOS` |
| Positive prefix | `Supports Linux`, `Supported platforms: Android`, `Compatible with Astra Linux`, `Works on Linux`, `Поддерживает РЕД ОС`, `Совместимо с Астра Линукс`, `Работает на Windows` |
| Positive suffix | `Windows supported`, `Linux is supported`, `Linux, macOS поддерживаются` |
| Platform preposition | `for Linux`, `on Windows`, `для Android`, `под РЕД ОС`, `на macOS` |
| Negative prefix | `Does not support Linux`, `Not supported: macOS`, `Unsupported Linux`, `Not compatible with Linux`, `Excluded Android`, `Except Linux`, `Не поддерживает Linux`, `Несовместимо с РЕД ОС`, `Кроме Linux` |
| Negative suffix | `Linux not supported`, `Linux is not supported`, `Android unsupported`, `Android excluded`, `Linux не поддерживается`, `Linux, macOS не поддерживаются` |
| Complete additive pair | `Supports not only Linux but also Windows`, `Не только Linux, но и Windows` |

An additive pair without an explicit support predicate is accepted only in a
platform field. Incomplete `not only Linux`/`не только Linux` is unknown, never
negative evidence. Quoted strings (straight, curly, guillemet or backtick quotes)
make all platform mentions in that supplied string unresolved, including quoted
lists crossing clause separators. Quotation is not treated as a support assertion.

Unrecognized words and constructions stay unknown: future/planned/conditional
support, double negatives, nested parentheses, mixed predicates within a comma
list, architecture aliases, unknown OS names and arbitrary prose. A detached
clause such as `Linux; support unknown` or `Linux. Not supported` cannot silently
confirm Linux. Negation separated into a different field is also unresolved.
This is intentionally a small assertion grammar, not a universal natural-language
parser. Unsupported grammar may lose recall; it must not create confirmation.

## Examples and checks

| Requested | Fields | Result |
| --- | --- | --- |
| Linux | `Windows; Linux не поддерживается` | conflict |
| Windows | `Windows supported; Linux not supported` | match |
| Linux | `Linux`, `Linux not supported` | conflict |
| Linux | `Linux`, `Linux support planned` | unknown |
| Linux | `x86-64` | unknown |
| Android, macOS | `Supported: Android / macOS` | match |

`tests/test_platform_evidence.py` exercises the public helper directly with small
synthetic records, covering A1 and A2 without changing frozen catalogue labels or
the independent T-1387 oracle. Run with existing dependencies:

```sh
.venv/bin/python -m pytest -q tests/test_platform_evidence.py
.venv/bin/ruff check src/search/platform_evidence.py tests/test_platform_evidence.py
```

These verdicts assess supplied platform assertions only. They do not certify
compatibility, selected product relevance, licence rights, price or stock.
