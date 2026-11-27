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
exact original helper is not merged into this checkout. A compatibility defect
in that dependency blocks completion; no replacement parser or fallback was
introduced here.

## Dependency custody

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

## Focused evidence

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

## Dependency conflict requiring repair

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
