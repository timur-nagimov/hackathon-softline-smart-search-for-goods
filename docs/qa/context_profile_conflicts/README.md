# T-1387 context contradiction audit

Status: **blocked on T-1397**. A1 has four strict failing regressions. The ten
other controls pass. No canonical check or publication was admitted or attempted.
Lead messages #4057/#4071 require preserving this audit and waiting for the
separately owned source-platform repair, then actual-runner serial admission.

The application base is `ab5141a4559901e5c89a83eb837e9988637c30d8`; the committed
test is `6c04c039995b9a67a605b88e624e71be235d4dd1`. The capture ran at that test
commit with the new capture script present. Later documentation/capture commits
do not change application or test bytes. Actual runner: R1001,
`nagimov-timur-x`; Python 3.15.0, uv 0.13.8, `PYTHONHASHSEED=0`.

## Defect and independent oracle

Public `search("антивирус", products)` followed by
`apply_context(response, products, synthetic_profile)` confirms Linux for a SKU
whose own platform parameter says `Windows; Linux не поддерживается`.
The resulting explanation includes
`ОС: Linux — подтверждено данными выбранного SKU`.
The same defect appears with English mixed clauses, a negative-first description,
and a negative-only English platform parameter. Both results and recommendations
receive the false confirmation. `_constraint_status` currently collects platform
name occurrences without preserving the polarity of the source statement.

SPEC F4 and A1 prohibit declaring contradictory/negative source evidence a match.
The strict tests independently require `conflict` or `unknown`, and prohibit the
positive confirmation sentence. They do not call a private validator as an oracle,
contain no xfail/skip, and are intentionally still failing until the repair lands.
The allowed unknown outcome follows SPEC's suppression/unverified policy; it is
not a relaxation allowing a false match. All four actual outcomes are `match`.

The defect was immediately reported in #4045 and deduplicated with the lead.
T-1396 owns the new source-platform helper; T-1397 owns actual rank integration.
The lead added T-1397 as this audit's formal dependency. Source-SKU polarity is
distinct from query entity exclusions (T-1232) and query entitlement polarity.

## Coverage and evidence

All products and relationship fixture metadata here are explicitly synthetic.
No catalogue rows, genuine source observations, frozen evaluation data or
production modules were edited. Search uses the existing local knowledge; its
original alias/source evidence survives unchanged. Recommendation cards are an
explicit assembled-response fixture copied from real search results and labelled
synthetic, with example.test provenance. They test context postprocessing and do
not claim execution of the recommendation generator or certified compatibility.

Existing `tests/test_context.py` and T-1306's committed test
`c692243:tests/test_audit_context_purity.py` were read before selecting new cases.
T-1306 already covers all-platform conjunctions, ordinary malformed shapes,
same-ID mutable profiles/concurrent ABA isolation, and stale SKU serialization.
This audit adds different controls:

- Four source-platform negations across RU/EN, parameter/description, mixed,
  reordered and negative-only text: strict A1 failures.
- Three composed explicit Linux + 13 users + new/renewal requests, including
  reordered purchase syntax. A Windows/99-user profile is ignored on those
  dimensions; a seven-device preference is evaluated independently. The suitable
  Linux entitlement remains first, while Windows conflicts and their warning
  sections remain intact even when the applied device preference matches.
- Four real-search peers with equal conflict counts in different dimensions.
  Stable original order holds independently in results and recommendations.
- Six nested malformed or counterfeit profile controls: nested OS lists,
  mixed string/mapping OS entries, contradictory capacity mappings, nested
  eligibility metadata, attempted explicit-constraint injection, and a Unicode
  lookalike OS. All reject with ValueError before mutating response, product or
  profile, including nested synthetic source metadata.

Complete inputs, independent expected conditions and complete actual responses
are in [observations.json](observations.json). It includes before/after source
hashes, exact commit/runtime/hostname/seed and full exception messages.
Its SHA-256 is
`eb396ec7101d6a182de3717cad5d301e43779ed346a426dc22a3413d3ded370e`.

Pinned test SHA-256:
`d95e7626fcdf817facd4e5ec06e5615a7f807a10ecca70d64b78a5aa3488c95d`.
Pinned context SHA-256:
`8d7d5639852ccba4b81a2083dec678c5121bc07995a3f2f7702cd876d8dd92fc`.
Pinned rank SHA-256:
`f42fc2de5c704fbc2ad6fe90efbe56f1a7a83a282af64e774b6b715f1080d778`.

Commands actually run:

```text
env PYTHONHASHSEED=0 .venv/bin/python -m pytest -q tests/test_context_profile_conflicts.py
=> exit 1; 4 failed, 10 passed in 0.12s
.venv/bin/ruff check tests/test_context_profile_conflicts.py docs/qa/context_profile_conflicts/capture.py
=> exit 0; All checks passed!
env PYTHONHASHSEED=0 .venv/bin/python docs/qa/context_profile_conflicts/capture.py
=> exit 0; 4 negative observations; 485792-byte complete evidence snapshot
```

Capture exit 0 means observations were collected, not that A1 passed. Its
negative records deliberately preserve actual failures; pytest contains the
strict assertions. An initial lint check caught a 101-character capture-script
line; wrapping that line resolved it before the final capture. No test was
weakened or rerun merely to occupy a slot.

## Resume handoff

First wait for T-1397's integrated repair. Reconfirm actual hostname and formally
owned paths, integrate origin/main when authorized, then run the unchanged
14-case strict audit. Preserve this original failed snapshot byte-for-byte;
record repaired observations under a new filename. Add exclusion-specific
integration coverage only after T-1232's public exclusion contract is integrated,
if needed to complete A1; this audit makes no current exclusion-pipeline claim.
The current A1 criterion is not met. A2's focused controls are verified, while
the required unfiltered `bash scripts/check.sh` remains unverified. Obtain
explicit actual-runner serial admission before canonical verification or
publication, and follow any current main gate. Do not fix production modules
from this task or substitute the observation command for the strict pytest run.
