# Longer sourced product identities: bounded parser checkpoint

This predecessor report records its original phase. See
[the T-1436 integration checkpoint](krome-exclusions.md) for current merged
helpers and the original SCAD witness recovered unchanged after resume.

The parser now chooses `group:33800` for `scad kristall` and `group:33818`
for `scad dekor`, just as for their native catalogue names. Exact `SCAD` still
chooses `group:254115`. A second genuine family demonstrates the same mechanism:
`Kaspersky Security для почтовых серверов po podpiske` chooses subscription
`group:378860`, while the exact shorter name chooses `group:3707`.

This is a parser checkpoint, not final task acceptance. The amended T1243
contract holds final integration, full-catalogue SKU checks, 466 DEV paired
outputs, unfiltered `scripts/check.sh`, canonical and runtime-verified
actual-other-vendor/native review gates. None was run or claimed here.

## Interface and scope

`understand(query, products, knowledge_dir)` keeps its existing interface and JSON
schema. `_prefer_specific` calls the original T1378
`candidate_identities(query, identities)` helper on only the catalogue-name
candidates already admitted by the existing matcher. It accepts complete names
without correction evidence, compares mechanically transliterated prefixes, and
removes displaced shorter candidates. A longer name retains the displaced
prefix's priority so an incidental category word inside that name cannot win.
The original mechanism remains `translit`; this does not claim an exact spelling.

Alias provenance, edition/family qualification, year/version extraction, platform
clauses and polarity handling remain with the existing parser. A mention is not
SKU entitlement or compatibility evidence. No knowledge, rank, API, model,
recommendation or frozen evaluation files were edited. There is no shared wiring
line outside the owned parser. The original helper modules must be integrated
through their reviewed owner branches before final product acceptance.

## Original source custody

The task started at `b48db3049e34558dcd76aeeca7901a9d6ebcee9e`.
Original completed parser base `c0b570c8e540f6b3b38db146803377eedd010a51`
was absent locally and in the local vault. Lead messages 5243–5269 supplied a
lossless non-thin Git pack, not reconstructed source. Its 38 objects decoded to
54550 bytes, independently verified SHA-256
`df26bfa4a7892f51e291964809b93745f4e3cb776b1c0102dec5897828aeb2be`.
It was imported only into this task's Git object database with
`git index-pack --stdin`; the exact commit was verified and the task branch
fast-forwarded to it. Custody ACK 5270 preceded parser edits.

Unmerged prerequisites and witnesses are exact Git blobs in the owned ignored
`data/transliterated-product-integration-check/`, ordinary files with mode 0444:

| Original revision and path | Bytes | SHA-256 |
| --- | ---: | --- |
| `35e8e566ec84ef5d2b3e5b7c17fe920a4ca75d19:src/search/identity_candidates.py` | 7283 | `71c379f442aa46c5db02561e26ffdf06351af04f323c1763b259b7267f1e4931` |
| `7a1ece8239660e68c395d586016e9cbc7066f139:src/search/router_scope.py` | 6416 | `77620e76f59c8cde070f91dec1860a00c2ab10cae57207f442f0820c58d89ccc` |
| Same router revision, `docs/router-scope-source.json` | 283063 | `9cde5d0a13a7df84533724c5c130d1ced05bcd83db8407ee3412ce34dffe0f7c` |
| `61def6f4dc17cd70ca83d8b1b418df609a607bdb:docs/audits/dev-quality-20261126/scad-source-products.json` | 100305 | `eb141708edd8a0c694cb6c577ed4a9438102bfd6564eb9aefeddbcd1d80d935b` |
| Same audit revision, `scad-xml-witnesses.json` | 2338 | `2b0afb35f2f80afa7bfc2321782b812603628b215b69ff5cc919a98e38968691` |

The older T1209 workspace no longer exists; these original committed bytes were
recoverable locally. No missing source bytes remain for this bounded check.
The SCAD snapshot contains four unchanged complete Product dictionaries, including
all original variants and raw fields, from original full products SHA
`f59dc02ce25f843b2b735a3ab2ff0526926881ad0d3c98549cce9da64d21f4ab`.
The independent XML witness confirms IDs, group names, SKU URLs and categories.
This is limited witness custody, not independent full-feed verification here.

The four Kaspersky Product dictionaries are parsed unchanged from the committed
feed fixture (SHA-256
`33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678`).
The only invented population in the new tests is explicitly labelled synthetic
`Neubla`/`Nebula Кристалл`, testing exact-short precedence over brand typo repair.
No held-out queries or labels were inspected or tuned.

## Bounded verification

Tested source commit: `df2a77f7c2a085068b3e45fa982c853740f2b0c3`.
Parser file SHA-256:
`2ba898cda845531048cb94318d0ba95f77b0fd4c0925fe3487ee3c1789a65d38`.
Existing interpreter: Python 3.15.0. Existing dependencies only; no install.
Ruff passed on `src/search/understand.py` and the new test file.

The owned ignored runner appends the exact read-only helper overlay to
`search.__path__`, sets `SEARCH_SCAD_WITNESS` and `SEARCH_ROUTER_WITNESS`, then
calls `pytest.main` once per recorded diagnostic. Tests default to the original
producer documentation paths when those reviewed branches are integrated.
The final corrected command was:

```sh
.venv/bin/python data/transliterated-product-integration-check/run-focused.py corrected \
  tests/test_transliterated_product_specificity.py \
  tests/test_qualified_brand_typo.py \
  tests/test_unresolved_negative_identity.py \
  tests/test_understand_plan_identity.py \
  tests/test_understand_switch_identity.py \
  tests/test_router_intent.py \
  tests/test_negation_retrieval.py \
  tests/test_understand.py::test_real_fixture_hardware_and_software_scopes \
  tests/test_understand.py::test_real_fixture_semantic_membership_excludes_incidental_and_conflicting_identity \
  tests/test_official_queries.py::test_complete_servers_and_real_feed_contradiction \
  tests/test_official_queries.py::test_explicit_server_software \
  tests/test_rank.py::test_synthetic_novel_accessory_query_overrides_generic_server_entity
```

Terminal result: **510 passed in 11.78 seconds**, one existing Starlette/httpx
deprecation warning. This includes 63 new strict controls and 447 unchanged
inherited controls. The new checks exercise public `understand`, in-memory
`search`, fresh SQLite FTS, injected-product HTTP, and disk-product/FTS HTTP.
Every TestClient closes; no lasting server was started. Source dictionaries,
selected SKU payloads, URLs and prices remain exact. The source comparison keys
variant dictionaries by SKU because ranking intentionally orders variants.

Failed diagnostics are retained without changing any inherited tests:

- `before.log`: 21 passed, 19 failed, 23 deselected, 3.05 seconds. Fifteen failures
  reproduce short exact identity suppression across five entry paths for two
  SCAD names and the new Kaspersky case. Four failures were a new control's
  incorrect assumption that rank preserves source variant order; the corrected
  assertion still compares every complete variant dictionary by SKU.
- `after.log`: 505 passed, 5 failed, 11.89 seconds. All SCAD and inherited guards
  passed. Kaspersky exposed incidental exact hardware-category priority after
  removal of its shorter product. Retaining the displaced prefix priority fixed
  these five cases without rank changes or relaxed identity assertions.

All 1644 tracked/source file hashes matched before and after the final process,
including immutable original tests, knowledge, frozen evaluation bytes and the
read-only prerequisites/witnesses. Hashes cover file contents; no aggregate
evaluation quality or full catalogue performance claim follows from this run.

| Retained ignored artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| `before.log` | 16623 | `4e53f7172536d8bdb42b3ed94bf6aecbaa53d04ebe81141821cc42a18d0afb04` |
| `after.log` | 5115 | `216041465f6796c8bf2b0722590e3c15b083d5cae28bd628c8f23f12b10c7efb` |
| `corrected.log` | 1212 | `a088255eb9bc22927fe1bea430f02a6460e9e99a8afc750a3a2900014bef35a6` |
| Each `corrected-before.json`, `corrected-after.json` | 202435 | `96ab12dcbeb173a3654e555b45c2c9a75947d5aa54754371a11163c24ee045a6` |
| `unknown-release-response.json` | 101951 | `bc2c1359804521d1eb4129c5b0ea5bfe2610d021465dcc9187eada6f93e8a9da` |

## Remaining rank result and final gates

Actual public search on the genuine four-product SCAD witness for
`scad kristall версия 5.0 2099 на 2 года для 7 пользователей продление`
keeps all five requirements and identifies `group:33800`, SKU `525221`.
The current ranker still sets `relevant=true`, with version/year/users `unknown`
and duration/licence type `conflict`. Its explanation says verification is
required. The complete response is retained above and reported to the lead.
This is not evidence of SKU satisfaction. Further rank behavior requires formal
rank ownership and integrated validation; this task did not alter its evaluator.

Evidence A1: the 510-pass bounded run verifies both requested SCAD identities,
native and exact-short controls, a second genuine family, and real tiny
memory/FTS/API results with original selected SKU data. Full-catalogue acceptance
and runtime review remain unverified.

Evidence A2: the same run preserves explicit unknown-edition abstention,
year/version/purchase extraction, exact exclusions, and the original selected
strict absence/qualification/negative controls. Frozen inputs are unchanged.
The required complete 466 DEV before/after bodies, actual official quality
differences and full-SKU gates are **not verified**; their admission remains held.

gap: Integrate reviewed T1236/T1378/T1432/current-main parser/query prerequisites
and the other required completed rank checkpoints under formal ownership.

gap: Review the reported unknown/conflicting SCAD SKU result under later rank
ownership; a longer name is not source entitlement.

gap: After admission, verify durable independently pinned full catalogue,
original full-public SKU/memory/FTS/API gates, 466 DEV paired bodies and quality,
unfiltered `scripts/check.sh`, canonical and actual-other-vendor/native gates.
