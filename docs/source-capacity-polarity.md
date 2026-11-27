# Selected-SKU source capacity integration

Interface: `search.rank._constraint_status(variant, constraints)` delegates only
`users` and `devices` to `search.capacity_evidence.capacity_status(requested,
kind=key, params=variant.params, title=variant.name,
description=variant.description)`. It passes the actual selected SKU's original
ordered parameters, units, title and description. No product-family or sibling
fields supply proof. Existing search selection, `/variant-badges?q=...` and
`apply_context` consume this shared validator without interface changes.
The legacy `_capacity(variant, key)` signature and implementation remain intact;
other constraint branches, ranking, query interpretation, API and context code
are unchanged.

This is a bounded implementation checkpoint, **not accepted integration**. The
exact original helper is not merged into this checkout. The repaired dependency
passes the single authorized unchanged 265-case consumer replay documented below;
final integration and acceptance gates still block completion. No replacement
parser or fallback was introduced here. The following original baseline evidence
is preserved separately from the repaired-helper result.

## Historical dependency custody

Original helper recovered from Git
`367dcfea960a55d16a967d71778da6a9c8bfe58e:src/search/capacity_evidence.py`:
8,358 bytes, SHA-256
`bec0549ccf766253dcb0ac1f756312d878e59fa5a017a53e711408d1b6348b01`.
This matches T-1416's final source pin. The later documentation-only commit
`fe696d6a7452269f51b362520127822325a9da27` is unavailable locally.
Original T-1416 tests were read from the same available Git commit, SHA-256
`6c822c5228754e17607cc0ba44889e928e2eceb2a18507f7af06029bac1d12ec`.
The original task contract and documentation were also read.

Exact helper/test bytes reside only in the owned ignored directory
`data/source-capacity-integration-check/`, mode `0444`. Their hashes and lengths
were independently verified before and after the diagnostic. The helper was
imported through an appended `search.__path__` entry for that process only.
It was not copied into tracked application source, reconstructed or modified;
the original 322 helper cases were not rerun. Lead custody acknowledgment is
message #5166; actual compatibility report is #5176.

## Historical focused evidence

Implementation commit: `1bb5ee9`. Actual host:
`10.211.59.139-vpn.dhcp.yndx.net`; existing environment Python 3.14.
No dependency installation or server process was needed.

`ruff check src/search/rank.py tests/test_source_capacity_polarity.py` passed.
One pytest process used the read-only original helper overlay and selected:

- `tests/test_source_capacity_polarity.py` (26 new cases).
- `tests/test_repeated_capacity_evidence.py` (unchanged).
- Three unchanged controls from `tests/test_rank_term_capacity_evidence.py`:
  `test_synthetic_nonnumeric_parameters_do_not_hide_title_seats`,
  `test_synthetic_customer_metadata_and_nodes_never_replace_title_proof`, and
  `test_synthetic_nodes_and_customer_type_alone_do_not_prove_users`.

Result: **261 passed, 4 failed**, 4.00 seconds, exit 1; one existing FastAPI/
Starlette dependency deprecation warning. No retry, skips, xfails or changed
original expectations. All 1,635 tracked file hashes were equal across the run,
including the frozen evaluation inputs and existing regression tests.

Of the new cases, 24 passed through real YML ingestion/index publication,
in-memory search, freshly built SQLite FTS search, actual FastAPI `/search`,
cached and direct `/variant-badges` query interpretation, and `apply_context`.
They cover both dimensions, excluded 10-user/5-device titles, unsupported 7–17
ranges, no positive inference outside an exclusion, explicit positive ranges,
title fallback from customer metadata, unknown units, contradictory repeated
parameters in either order, overlapping range intersection, raw decimal/signed
boundaries, uncertainty, unavailable positive variants, and explicit selection
of negative/unknown/positive sibling SKUs. Cards retain their selected SKU's
price, URL, stock and full original source fields, including repeated params.
All synthetic products are explicitly named Synthetic and use example.test URLs.

## Historical dependency conflict requiring repair

The two new placeholder-title cases fail at their first in-memory assertion;
their later entry points were therefore not verified. The two other failures
are original immutable title-fallback controls. Minimal existing witness:

```python
requested = {"users": 13}
title = "Synthetic Ledger на 13 пользователей"
params = [{"name": "Пользователь", "value": "не определено", "unit": None}]
# Existing contract: {"users": "match"}
# Exact original helper integration: {"users": "unknown"}
```

The same regression occurs with parameter name `К-во пользователей до`.
Novel count-23 title controls reproduce it for both `users` and `devices`.
The original helper interprets this nonnumeric placeholder as uncertain negative
evidence and suppresses the independent explicit title count. Its owner must
repair the conflict while preserving genuine uncertain or excluded capacities.
This task has no ownership to alter that helper or weaken the existing tests.

Diagnostic artifacts remain in the ignored owned directory:
`focused.log` SHA-256
`3616d701219fc952b149b2cd945ebea84013223f7596b6bf6c182b7f3bf218d3`;
`tracked-before.json` and `tracked-after.json` both SHA-256
`b293964ce7fbecbaebafbe2ee9be57d046a692f57db672a79cb5a4e3106d572e`.

evidence A1: 24 new passing public-entry cases demonstrate exclusion handling,
positive/range controls and selected-versus-sibling proof; placeholder-title
compatibility remains failing, so A1 is not fully verified.

evidence A2: unchanged repeated-evidence controls and new source preservation,
unknown/unit/raw-boundary tests pass. Complete A2 is not verified: the helper
conflict, original strict T-1410 replay, reviewed helper/duration/current-main
integration, frozen 466-DEV before/after quality, admitted canonical check and
required runtime/native/other-vendor reviews remain outstanding. No full suite,
full feed, DEV evaluation, benchmark, publication or main trigger was run.

gap: T-1416/helper owner must repair the exact placeholder/title regression.
gap: Lead must arrange reviewed dependencies and admit remaining final checks
and publication; this checkpoint does not satisfy `bash scripts/check.sh`.

## Repaired-helper consumer replay

T-1416 repaired the placeholder/title conflict in original Git source
`0928b0e7cecbb290f7835edb20d9def7bc9049fd:src/search/capacity_evidence.py`:
8,845 bytes, SHA-256
`335b9e5f0ff200068a9cdb9383d03087bd1807289e8b24edc8a9b36fe9a93495`.
This attempt independently read those Git bytes, checked their length/hash and
staged them only as `data/source-capacity-integration-check/capacity_evidence.py`,
mode `0444`. Git verification succeeded before a staging command failed on shell
temporary-file creation; no test ran during that failure. Staging then succeeded.
Custody corrections and successful staging were reported in #5214/#5215 and
#5218/#5219 before replay. Lead #5203/#5212 authorized exactly this replay.

The only diagnostic used the exact same pytest arguments listed above, without
source/test edits or additional cases. A child of the existing `.venv/bin/python`
appended the owned overlay to `search.__path__`, printed its actual helper import
path, then called `pytest.main(['-q', '--tb=short', ...])`. `TMPDIR` pointed inside
the owned ignored directory and bytecode writes were disabled. Actual host:
`10.211.59.139-vpn.dhcp.yndx.net`; Python **3.14.7**; source/test HEAD:
`3fc4288cb1ece3b9054ced51aa8c4d8c5690d8f2`.

Result: **265 passed, 0 failed**, pytest 4.30 seconds, child wall time 4.864 seconds,
exit 0; one existing Starlette dependency deprecation warning. No retry, helper
suite, collection-only run, server, installation, merge or full check followed.
The original **261 passed / 4 failed** baseline above remains historical evidence.

All four former failures now pass their original expectations: title 13 users
with `Пользователь` or `К-во пользователей до` = `не определено` reports `match`
for requested 13 and `conflict` for requested 17; the own count-23 placeholder
controls report `match` for both users and devices across every entry point.
All 26 own cases now complete real YML/build, memory and fresh FTS search,
FastAPI `/search`, cached/direct `/variant-badges`, and synthetic `apply_context`.
Excluded title 10 users / 5 devices and requested 13 within an excluded 7–17
range report `conflict`; requested 23 outside that exclusion remains `unknown`.
Positive ranges and intersections report `match`, unknown units/raw boundaries
and uncertainty remain `unknown`, and contradictory repeated assertions remain
`conflict`. Actual selected-SKU source fields and sibling separation are preserved.

The current complete manifest contains **1,636 tracked files**, compared with
the historical attempt's reported 1,635. No old manifest was recreated or altered
to reconcile that count. All 1,636 current before/after hashes are identical,
including every application, oracle and frozen evaluation file. Helper length,
SHA-256 and mode also remain identical. Owned ignored artifacts:

| Artifact | SHA-256 |
| --- | --- |
| `repaired-tracked-before.json` and `repaired-tracked-after.json` | `aa87000df85fb24646f337ffc2286501c1d15be4537ef37d4631d67e022ad571` |
| `repaired-focused.log` | `25a3542c172a1dfdf4d3a9e547326f91f58335f4b12f13a844be5bd67b5e8b57` |
| `tests/test_source_capacity_polarity.py` | `5c20f45478914527d4ddab28e129b7d496a91d1497d53db778428b69e0211060` |
| `tests/test_repeated_capacity_evidence.py` | `eceadeadc303525df3433a7589265cd338932270325f8f362a91246e64d0f57a` |
| `tests/test_rank_term_capacity_evidence.py` | `cc64f7526fc8bd95b6fea6847faea675592621499c08abe9b6b2dcce925465c9` |

`repaired-before.json` records all 34 application-source hashes; their map,
serialized with sorted keys and compact JSON separators, has SHA-256
`7fc8321a37cd18a712ee8e6c7ef0639cfe2db9d2fe14635b2361dfda5bbaa308`.
`repaired-after.json` records exact arguments, exit/time, helper pin and equality.
Only this document changed after the diagnostic; application/tests remain intact.
No shared wiring line was added. `rank.py` is now owned by T-1236 and was read-only
throughout this replay phase.

evidence A1: the unchanged 265-case replay passes, including all 26 public-entry
integration cases and the four former positive-control failures. Final reviewed
integration and the independent T-1410 public/source-SKU audit are not verified.

evidence A2: the same replay passes conservative repeated/unknown evidence and
source-preservation assertions; all current tracked/source/oracle/helper hashes
are equal before/after. Frozen 466-DEV paired payloads and official quality/no-
regression, canonical check and runtime/native/other-vendor gates are not verified.

gap: Lead must arrange reviewed repaired-helper/duration/current-main integration
and the original strict independent T-1410 audit with all actual entry points.
gap: Durable independently verified full source/index, fixed 466-DEV paired
quality evidence, admitted `scripts/check.sh`, runtime-verified actual other-vendor
and new native review remain required; this bounded replay is not final acceptance.
