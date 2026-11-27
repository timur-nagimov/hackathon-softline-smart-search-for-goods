# Selected-SKU description duration conflicts

Interface: `search.rank._duration_status` keeps the completed T-1415 caller of
`search.duration_evidence.duration_status(requested, fields, identity_title=...)`.
The helper's API and grammar are unchanged. Search and `/variant-badges` continue
to share `_constraint_status`; no additional API wiring is required.

An explicit contradiction in the actual selected variant's description now vetoes
an otherwise proven duration match. The ordered raw term parameters, including
repeated values and units, and SKU title remain the only positive entitlement
sources. Description evidence never upgrades `unknown` or `conflict`, and no
product-family or sibling text enters the evaluator. Only the existing helper's
recognized period/polarity grammar is used; arbitrary numbers are not extracted.

This is the bounded T-1434 implementation checkpoint, not final acceptance. The
branch deliberately does not track another owner's missing helper or integrate
other rank/parser/API checkpoints. The original helper must be integrated by its
owner before normal application/test startup on this branch. Unknown-card section
wording belongs to T-1435 and is unchanged.

## Source custody

The starting checkout was `b48db3049e34558dcd76aeeca7901a9d6ebcee9e`.
Exact completed T-1415 rank was recovered from lossless project messages
5332–5336, and the helper from message 5337. Both were decoded into ignored,
read-only `data/t1434-custody/`; only the owned rank caller was restored.
The restoration is separate commit `6913a4a`; its diff contains only the duration
import and caller. The new guard adds five lines to that completed caller.

| Input | Bytes | SHA-256 |
| --- | ---: | --- |
| Original rank `208b8318e6162fa415f826b15c608539163a9f1b` | 31710 | `ad1a2ab09ea26dd996a5fe9d71e57d3b648b092ba942e27a7d224d8b1601714a` |
| Original helper `fb823f023efca8ba4cce1ec78d20772668515f3e` | 4674 | `de55d1e96df40e0babd6378d686f8ca7a9717de84e4c19ed910d02c8c9788710` |
| Unmodified local parser, identical to checkpoint parser | 60327 | `4acd85be8d5286399a32552757e6650b7dff13250d5f52dc807be5b2f41221a8` |
| Original T-1409 oracle | 4904 | `fd80f2ea50170bc4b79a8ba12c718bd8da8c0ffe4fec76ea86421f5ce6d7b0c3` |
| Original cases | 11202 | `cca4b277ccdb05c8ce072fe84bc67a04f2b8f1e6d7484450fe386e2018bcc44f` |
| Original synthetic XML | 10082 | `25b7099daa97afdb3a0238923087c7fbd4497414eb92099a7192827c93d8cdb6` |
| Original observations | 2728954 | `825306664e4b795a344c5a9275b43e27ac98e72abcc65d7bbf1247c8561e6e42` |
| Current rank | 32006 | `a7e06d07121aae65a0b2afedca17d9fccfccad42f8b7190edf2c84106e75db6b` |

Original audit inputs were extracted byte-for-byte from available Git commit
`3252155d5f3cf39de0b56c963bc6a47d282e6c6e`. Its report identified exactly six
description-conflict failures: four search modes and two independent selection
modes. The original assertions, cases, XML and historical observations were not
edited. After both bounded invocations every retained original file was compared
again with that Git object and remained equal.

## Bounded evidence

The actual runner was macOS 26.6.2 arm64, existing offline Python 3.15.0. The
unchanged helper was loaded as `search.duration_evidence` from its ignored custody
path through `importlib.util.spec_from_file_location` before importing application
modules. No evaluator, parser, API or test function was patched or replaced.
The parser and API came from this historical checkout, not reviewed current main.
API SHA-256: `6283ed17200c9a752f75a33052c52c2421b96c4b0cf3cf53a7ef3dcabacfc3dd`.

1. `uv run --offline --no-sync python data/t1434-custody/run.py` invoked pytest
   once for the first nine novel cases in `tests/test_duration_description_conflicts.py`
   across memory, built FTS, HTTP memory and HTTP FTS, plus the unchanged original
   six `description-conflict` nodes. Result: **42 passed, 1 warning in 9.63s**.
   Both original HTTP search and independent selection assertions completed,
   including direct and cached evidence.
2. A final negative-only description case was added. Only its four new mode nodes
   ran through `data/t1434-custody/negative-only.py`: **4 passed, 1 warning in 0.34s**,
   process exit 0. No earlier product case was repeated. The manifest verified
   source and original-input hashes before/after this invocation, and recorded
   actual rank/helper/parser/API import paths and hashes.
3. `uv run --offline --no-sync ruff check src/search/rank.py
   tests/test_duration_description_conflicts.py` and `git diff --check` passed.

The first wrapper exited 1 **after** pytest had completed all 42 assertions: its
postrun custody assertion included pytest-generated `__pycache__` files absent
before the run. It did not retain its planned import manifest. The product result
is 42 passing assertions, with a separate bookkeeping failure; it is not a clean
wrapper-exit claim. No retry of those product cases was made. The later four new
cases excluded generated bytecode from custody checks and completed cleanly.
Both invocations emitted the existing Starlette/httpx deprecation warning.

Evidence A1: all six unchanged original description cases passed, along with new
Russian repeated and English exclusion cases. The selected SKU's description
cannot retain a positive 12-month match when it explicitly excludes that period.

Evidence A2: novel cases preserve missing/irrelevant-description positives,
unknown and conflicting source verdicts, repeated source contradictions and raw
ordered variant dictionaries. Positive or negative description alone cannot
create entitlement. Sibling cases select the eligible SKU and preserve its exact
URL/price while direct/cached selection of the guarded SKU retains its own verdict.
Forty novel mode cases and six original nodes passed across the two invocations.

## Remaining gates

No origin-main merge, full `scripts/check.sh`, full 124/109 audit, install,
full-feed/466-DEV measurement, benchmark or publication ran in this bounded phase.
The task contract requires a blocked handoff after the useful source checkpoint.

gap: integrate the original helper and reviewed T-1270/all rank/parser/API
checkpoints with current main; then admit the unchanged independent T-1409 clean
replay and required `scripts/check.sh`.

gap: retain the durable independently verified full catalogue/index, canonical and
complete 466-DEV evidence, runtime actual-other-vendor and Claude-account review,
and NEW native/publication gates required by the task contract.
