# Unknown constraints and exact-match sections

Interface: `search.rank.search()` retains its existing response shape. `relevant`
and `relevant_count` describe retrieved family identity, independently of whether
the selected SKU satisfies each requested constraint. A relevant family with an
unknown requested constraint must not receive `Точное совпадение`. Consumers must
read `constraint_status` for the selected licence's evidence.

The section rule now changes an exact section to `Требует проверки ограничений`
whenever any requested constraint is unknown or conflicting. The existing
explanation names each unverified axis and its verdict. Fully matched and
unconstrained exact identities retain their exact section. An unknown constraint
does not erase an honest successor's `Альтернатива` section or transition caveat.
Existing conflict handling is preserved.

This changes section selection only: identity relevance, constraint evaluation,
score components, ordering, selected SKU, raw variants, URL, price and badges
are not changed. No query, group or duration-specific allowlist is used. There
are no API, parser, helper, model, UI, knowledge or wiring changes.

## Baseline and custody

Commit `751fa847664b83352b6bcf69deb4298d07f3c704` restores the exact completed T1434
rank checkpoint from `1aa4d80b0d41fdf5786a81df6908317f7734282b`, preserving its
description guard and the original T1415 duration caller. This is a separate
baseline commit, not a new duration implementation. The section repair is the
subsequent commit. If integration already contains T1434/T1415, apply only the
section repair rather than replacing the whole rank module.

The original helper Git object was absent locally. The existing lossless
`T1409-DURATION-HELPER-P001` message #5337 supplied the exact helper, decoded into
read-only ignored `data/unknown-section-check/duration_evidence.py`. The runner
loads it as `search.duration_evidence` before application imports. No helper
logic, test oracle or evaluator was copied into tracked source or patched.

| Input | Bytes | SHA-256 |
| --- | ---: | --- |
| Exact T1434 rank baseline | 32006 | `a7e06d07121aae65a0b2afedca17d9fccfccad42f8b7190edf2c84106e75db6b` |
| Exact original duration helper | 4674 | `de55d1e96df40e0babd6378d686f8ca7a9717de84e4c19ed910d02c8c9788710` |
| Unchanged historical parser | 60327 | `4acd85be8d5286399a32552757e6650b7dff13250d5f52dc807be5b2f41221a8` |
| Unchanged historical API | 9293 | `6283ed17200c9a752f75a33052c52c2421b96c4b0cf3cf53a7ef3dcabacfc3dd` |
| Original T1409 test oracle | 4904 | `fd80f2ea50170bc4b79a8ba12c718bd8da8c0ffe4fec76ea86421f5ce6d7b0c3` |
| Original T1409 cases | 11202 | `cca4b277ccdb05c8ce072fe84bc67a04f2b8f1e6d7484450fe386e2018bcc44f` |
| Original T1409 synthetic feed | 10082 | `25b7099daa97afdb3a0238923087c7fbd4497414eb92099a7192827c93d8cdb6` |
| Original T1409 observations | 2728954 | `825306664e4b795a344c5a9275b43e27ac98e72abcc65d7bbf1247c8561e6e42` |
| Original T1409 remaining failures | 87167 | `e122bae9ecf4be89ca0d8fba6fe78867bb494d07abc46a3e0b123ecf793bac99` |
| Repaired rank | 32150 | `b6c7e0a6fdadcc87b03089c3a0a3c128c9b242cddae29dd26e89f1381f190fc0` |
| Final new test file | 9156 | `cc61d8e0c87521a4c1541fce9375e10b7d0ecf92f90808d7f8c77b65406e2376` |

Original audit inputs were extracted byte-for-byte from
`3252155d5f3cf39de0b56c963bc6a47d282e6c6e` into the owned ignored directory. The
runner selected exactly the 16 original `unknown-section-presentation` node IDs
from the original remaining-failures JSON. Neither assertions nor input cases
were edited. T1433 remains blocked on its prerequisites and has no completed
mixed-constraint report; its contract explicitly distinguishes family relevance
from constraint fulfillment. Its broader audit was not duplicated here.

## Bounded verification

Runtime was the preinstalled offline uv environment, Python 3.15 on macOS arm64.
No installation, server, network catalogue acquisition or benchmark was run.

1. `uv run --offline --no-sync python data/unknown-section-check/run.py`
   completed with **44 passed, 1 warning in 10.31s**, process exit **0**.
   This ran the unchanged original 16 section nodes: `negative-not-other`,
   `unknown`, `compound-source`, `compound-no-fragment`, each through memory,
   freshly built FTS, HTTP memory and HTTP FTS. It also ran 28 new controls:
   seven synthetic cases through the same four modes. These cover supported
   duration/users, unknown duration, unknown users, conflict/unknown together,
   unknown version with supported duration, unknown OS with supported duration,
   and ordinary unconstrained identity. The original HTTP nodes include direct
   and cached `/variant-badges` requests as well as `/search` assertions.
2. After adding a separate successor control, only those **four new nodes** ran:
   `uv run --offline --no-sync python data/unknown-section-check/alternatives.py`
   completed with **4 passed, 1 warning in 0.37s**, process exit **0**. Synthetic
   offers use the sourced Kaspersky predecessor/successor relationship; unknown
   duration leaves the successor an explained alternative. No earlier cases
   were repeated, and no production source changed between the two runs.
3. `uv run --offline --no-sync ruff check src/search/rank.py
   tests/test_unknown_constraint_sections.py` and `git diff --check` passed.
   The entire owned diff was read against the contract.

The new controls assert family relevance, independent verdict expectations,
exact versus unchecked sections, explanations, selected SKU/URL/price, complete
ordered raw variant dictionaries including repeated term fields and units,
score/component equality, honest fallback and unchanged input products. A cheap
conflicting sibling cannot donate evidence to the selected SKU.

Both runners verified source/helper/original input hashes before and after, with
equality and process exit 0 recorded in ignored `before.json`, `result.json`,
`alternatives-before.json` and `alternatives-result.json`. The first manifest
pins the initial seven-case test file; the second pins the final file after the
separate alternative test was added. Generated `__pycache__` files are excluded
from custody enumeration. No profiler or optional capture recorder was used.
The warning is the existing Starlette/httpx deprecation.

Historical evidence is retained: T1409's earlier full replay was **23 failed,
101 passed**, including 22 product assertions and one optional recorder
`KeyError`, with incomplete HTTP capture. T1434's initial 42 pytest assertions
passed before a separate postrun pycache bookkeeping exit 1; its final four new
assertions exited 0. This bounded section run does not replace either history
or claim a clean full original audit.

## Resumed checkpoint custody

Attempt T-1435-e2-a2 found the formerly staged repair, tests and this note already
saved by the runner in commit `6fcf7277424f2ba860190b8b17efe195cdc6e3b5`, directly
after baseline `751fa847664b83352b6bcf69deb4298d07f3c704`. The working tree was clean.
The complete repair diff was reviewed again; the rank, final test, historical
parser and API SHA-256 values still match the table above. Owned-file ruff and
`git diff 751fa84..HEAD --check` passed in this attempt.

Ignored `data/unknown-section-check/` did not transfer to this workspace, and
the original T1409 commit object is also absent here. The 44+4 passing product
checks above are inherited evidence from the preceding attempt's committed note
and handoff, not a new run or locally re-inspected result manifests. No product
checks were repeated. Integration must recover the exact pinned helper and
immutable audit inputs before running the outstanding checks; ordinary pytest
cannot use the preceding attempt's now-absent helper overlay.

evidence A1: All unchanged original 16 unknown-duration section nodes passed in
four public modes, retaining conservative verdicts and rejecting exact labels.
Final integrated-main verification remains outstanding.

evidence A2: 32 novel mode/case controls passed across the two nonoverlapping
runs: supported constraints retain exact sections, unknown/conflict evidence is
explained, family relevance and selected source/commerce/raw fields are
preserved, and unknown successors retain honest alternatives.

gap: Lead must integrate the exact helper and reviewed T1434/T1270/all rank,
parser and API checkpoints with current main, then admit a clean unchanged
original T1409 audit and `bash scripts/check.sh`. Full check and main merge were
explicitly withheld in this bounded contract; no final acceptance or submit.

gap: Durable independently verified full feed/index, complete 466 DEV paired
payload/quality checks, canonical/runtime catalogue checks and no-regression
measurement remain unverified here.

gap: Actual other-vendor/runtime review, Claude account review, new native
publication checks and lead clearance remain external gates. The contract
requires this committed checkpoint and handoff to finish blocked.
