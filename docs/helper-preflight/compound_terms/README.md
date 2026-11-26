# Compound-duration helper preflight, 2026-11-27

Verdict: no helper defect found in these 18 bounded adversarial cases. This is
T-1382's independent review of **12ac292**, not a certificate for current main,
query understanding, SKU selection, HTTP behavior or evaluation quality.

The original T-1374 contract, its 82 tests and helper documentation were read
from Git. `reviewed_source.py.txt` is an inert, byte-for-byte archive obtained by
`git show 12ac292:src/search/compound_terms.py`, not an implementation copied or
reconstructed from an author's workspace. `provenance.json` pins full commit,
path, 5,668-byte length and SHA-256
`16fe91dbd2a8b5d5ad3133eef410110acbc617274007797f26ffd1bf0b55bdd7`.
The standalone runner independently hardcodes the size/hash and verifies them
before compiling those exact bytes in a temporary module. It never imports the
production `search.compound_terms` module. No production files were edited.

## Cases and expectations

`cases.json` contains complete original input strings, independently chosen
expected dictionaries (including original character offsets), literal expected
span slices and reasons. `results.json` adds every actual output and comparison
result. Expected offsets were constructed from explicitly selected literal
regions, independently of the helper's lexer. Arithmetic uses small exact values:
4 + 2×12 = 28, 5 + 2.25×12 = 32, 0 + 2.25×12 = 27, 3×12 + 11 = 47.

The case set adds quoted numeric model names without unit words, decomposed
Unicode plus astral characters, semicolon/colon separation of single terms,
separate clauses with equal totals, exponent tails missing digits, split double
signs, and a raw quoted unit-bearing identity. OR, range and reversed decimal
addition controls exercise the same boundaries with new inputs. The Unicode
case has an 8-character prefix whose UTF-8 and UTF-16 lengths differ. No
normalization, source rewriting, catalogue data or frozen labels are involved.

The expected rejection of OR/ranges/signs comes from the bounded helper contract,
not an invented purchase-language grammar. Semicolon and colon end a region;
newline and tab are supported whitespace. Two disconnected compounds remain
ambiguous even with equal totals. Every strict assertion passes on the pinned
snapshot; there are no skips, expected failures or assertions accepting known
defects.

Two records explicitly document limits rather than demand unsupported behavior:

- `quoted-unit-identity-limit`: raw `"8 months and 2 years"` produces 32 months
  with offsets inside the quotes. The helper documentation explicitly delegates
  identities to its caller. The integration must protect an opaque identity
  before calling this helper; these bytes alone do not establish that behavior.
- `word-breaks-malformed-region`: `2 years and 8e - 2x 3 months` yields `None`.
  An arbitrary word terminates the bounded numeric grammar. This is not a claim
  that a downstream first-term fallback is safe for arbitrary malformed input.

Clause polarity and entitlement/SKU suitability are also caller responsibilities
in T-1374's documentation. Unknown or conflicting source attributes cannot be
confirmed by this lexical review.

## Reproduction and controls

From a fresh checkout, using its existing installed dependencies:

```sh
.venv/bin/python docs/helper-preflight/compound_terms/replay.py
.venv/bin/python -m pytest -q tests/test_preflight_compound_terms.py
.venv/bin/ruff check docs/helper-preflight/compound_terms/replay.py tests/test_preflight_compound_terms.py
```

The first command needs only Python's standard library, emits all 18 complete
records and exits on any discrepancy. It can run from any cwd and needs neither
the original Git object nor an installed application. The pytest test also
copies the artifact directory to a temporary directory and runs it with Python
`-I` from outside the checkout, comparing the complete output to the records.

Controls verify both an appended byte and a same-length altered predicate fail
the size/hash guard. A separate deliberate **in-memory** mutation adds `or` to
the additive-connector regex: the altered actual helper returns 32 for
`2 years or 8 months`, and the strict oracle raises an assertion. The original
archive, inputs and pins remain unchanged. Another control mutates a returned
span/result and verifies a subsequent public-helper call remains independent.

On actual runner `10.211.59.139-vpn.dhcp.yndx.net` (R1002), the final focused
23-test run passed in 0.09 seconds, including detached replay, and owned Ruff
and `git diff --check` passed. Required
unfiltered `bash scripts/check.sh` has **not** run: lead message #3972 reserves
the runner for T-1355 recovery and forbids preflight full-suite/install/publication
until explicit admission. No canonical success or publication is claimed.

T-1374 retains implementation ownership; T-1350 retains integration and actual
search/recommend/HTTP selected-SKU plus complete 466 DEV acceptance. This review
does not replace either task's checks.
