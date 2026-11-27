# Licence query polarity integration

`understand()` consumes T-1375's `parse_license_polarity(original_text)` helper.
The helper interprets query clauses only; it cannot establish source entitlement.
Public dataclasses are unchanged. Additional JSON constraint keys are:

* `excluded_license_types`: a nonempty list in canonical `new`, `renewal` order.
  A negative-only request excludes those types without implying the other type.
* `license_type_ambiguous`: `true` when positive requirements cannot be reduced
  to one supported type (including either/or, contradiction, or both exclusions).
  Omit `license_type` in that case; absence does not certify fulfilment.

`license_type` retains its existing `new`/`renewal` contract for an unambiguous
positive request. Omit empty exclusions and false ambiguity. Consumers must
enforce exclusions and ambiguity conservatively on actual selected SKU evidence.
Unknown source metadata must remain unknown. An explicit exclusion must never
produce a relevant or matching SKU. Disjunction must not become renewal-only.

## Bounded implementation phase

HUMAN4939/4961 allows only the licence-query part of `understand.py`, this doc,
and `tests/test_license_type_polarity.py`. `rank.py` currently belongs to T-1397.
The source-entitlement repair for A3 and rank enforcement of the additive keys
remain required later; they are not implemented or certified by parser tests.
The final reviewed prerequisites are T-1232, T-1350, T-1375. There is no helper
fallback or duplicate grammar. Diagnostic injection of exact original helper
bytes is not a reviewed merge or ordinary-runtime acceptance.

## Tests-first evidence

On unchanged base `b48db3049e34558dcd76aeeca7901a9d6ebcee9e`, ran:

```
.venv/bin/python -m pytest tests/test_license_type_polarity.py -q --tb=short
41 failed, 4 passed, 1 warning in 5.17s
```

The cases use a clearly synthetic four-family catalogue, distinct new/renewal/
unknown SKUs, original price/URL binding, RU/EN polarity and punctuation,
disjunction/contradiction/opaque quoted identities, source immutability,
memory/fresh SQLite FTS/real TestClient `/search`, entity exclusions and existing
version/year/term/users/platform constraints. Independent expected results are
literal test inputs, not outputs computed by the helper. The dedicated tests
do not yet establish full negative-only/ambiguity/source-SKU enforcement.

## Remaining final gates

* Reviewed prerequisite merges and ordinary-runtime replay without injection.
* Later formally owned rank integration, including source-side A3 and explicit
  negative-only/ambiguous/unknown enforcement on search and variant selection.
* Own durable full-feed/index custody with independently verified hashes; fixed
  466 DEV complete before/after responses and official metrics without regression.
* Explicit actual-host admission for the required unfiltered
  `bash scripts/check.sh`, canonical/native validation and actual other-vendor review.

This phase permits no full suite, feed/DEV run, install, native push or submit.
