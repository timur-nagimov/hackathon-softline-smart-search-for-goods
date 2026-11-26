# SQLite identity-boundary audit

## Completed rerun: 2026-11-26 16:45 UTC

Application base `8803f7f` includes the reviewed T-1153 fix; merged into this
branch as `1eb706b`. Validation ran on committed tree `3d61570` without source,
fixture, test or measurement-input edits during the run. **Observed status:
passing.** This is a dated manual observation, not a generated status report;
future empty or failing reruns cannot inherit it.

- Focused public retrieval audit: **22 passed in 3.38 s**, exit 0.
- Required `bash scripts/check.sh`: Ruff passed; **2941 passed, 1 warning in
  276.92 s**, exit 0. The complete local log is
  `.agflow/run/fts-boundaries-resumed-check.log` (ignored).
  The warning is FastAPI/Starlette's existing `httpx` TestClient deprecation.
- Empty-selector control: **22 deselected in 0.08 s**, exit 5; no success claim.
- The same 20 distinct inputs and both independent marker-typo tests remain.
  The typo tests passed unchanged: Common Edition is retained and neither memory
  nor actual built SQLite retrieval returns a contradictory relevant identity.
- Five exact expected constraint mappings now additionally assert the documented
  `unavailable_identity` value for absent Astra Common/MaxPatrol VM/SIEM identities.
  All prior edition, OS, type, top-product and conflict assertions remain intact.
  Before that expectation update, the resumed focused run was 17 passed/5 failed
  solely on the additional metadata; it is not counted as a passing run.
- Per-query JSON/SQLite SHA-256 equality, genuine explained distinct cards,
  four-card minimum, available identity dominance, and JSON-only/missing-directory
  fallback checks all pass. There are no newly observed production defects.

The fixture SHA-256 below was rechecked. Source/test hashes also remained
identical before and after the complete check:

| File | SHA-256 |
| --- | --- |
| `src/search/understand.py` | `e03262140f577c86fd32aaa35794a0e81f4d89d589482856b6f5e07cfcbb2b6c` |
| `src/search/rank.py` | `1593078cfeaea8194e24dcbe4f3ff21a6474d805ad32b2a49dbd7204681fc58f` |
| `tests/test_fts_identity_boundaries.py` | `fea0ce8b866c1cb83006d6d6ed8775ee00faea0af73c98df5ceed428ea433037` |

The observations below are archived evidence of the original failure and its
deduplication, not the outcome of this completed rerun. No production or shared
wiring changes belong to this audit. It makes no full-catalog quality or latency
claim and does not independently read benchmark/held-out data; the required
project check executes its existing project tests.

## Archived observation before T-1153

Historical observation: 2026-11-26 14:34 UTC, application base `697ba31`,
audit tests `eb8081d`. This is a dated manual audit, not a generated current-success
report. Rerun commands below to obtain current results; an empty or failing run
cannot inherit these observations. **Historical status: failing identity boundary,
awaiting T-1153.** No production fix is included in T-1144.

## Scope and reproduction

Only `tests/fixtures/feed_sample.xml` was used: SHA-256
`33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678`.
`build_index` builds an actual SQLite FTS5 index from this genuine fixture;
`load_products` loads its 348 grouped products. Tests call public `search` twice,
with and without that index. No hand-written FTS table, mocked understanding,
full-feed measurement, benchmark, or frozen evaluation corpus is involved.

```bash
uv run --offline --no-sync pytest -q tests/test_fts_identity_boundaries.py
bash scripts/check.sh
```

The matrix contains 20 distinct inputs, with the marker-typo input tested
independently in each retrieval mode. Nineteen paired cases plus one JSON-only
check pass in the focused run: **20 passed, 2 failed in 4.38 s**, exit 1.
Ruff passes. The required whole-suite command was started (1663 collected);
at dependency handoff it had reached 79%, including both known failures.
Its complete outcome is not verified and it must not be described as passing.
Stopped this task's check with Ctrl-C (confirmed `KeyboardInterrupt`) after
lead #1777 requested handoff without waiting for the already failing run;
the required full check remains for resumption after reviewed T-1153 merges.

| Input | Mandatory observation in both modes |
| --- | --- |
| `«AnyDesk»:` | First relevant key `group:306539` |
| `name:AnyDesk` | Same identity; colon is not a column selector |
| `"AnyDesk" AND` | Same identity; operator text causes no parser error |
| `AnyDesk -` | Same identity; trailing hyphen is harmless |
| `AnyDesk OR NOT NEAR(*)` | Same identity; operator/prefix syntax is treated safely |
| `[Астра—Линукс]` | First `group:121231`, Astra Linux OS retained |
| `"фыекф дштгч"` | Corrected first `group:121231`, Astra Linux OS retained |
| `«анидеск»` | Corrected first `group:306539` |
| `"крипто-про CSP 5.0":` | First `group:22268`, selected version 5.0 matches |
| `КриптоПро CSP 5.0 на 2 года для 10 устройств` | Same identity; version 5.0, 24 months, 10 devices retained |
| `КриптоПро CSP 4.0` | Same grouped product; selected version 4.0 matches |
| `сервер:` | Hardware intent, four complete servers |
| `"купить сервер"` | Hardware intent, four complete servers |
| `Windows-Server` | Software intent, Windows retained, four software products |
| `«astra linux common edition»` | Common Edition retained; no strict contradictory match |
| `"фыекф дштгч common edition"` | Corrected family retains unavailable edition; no strict match |
| `астра линукс common edition` | Transliterated family retains unavailable edition; no strict match |
| `max-patrol:VM на Linux` | Linux retained; missing VM never resolves EPP strictly |
| `"max patrol siem"` | Missing SIEM never resolves EPP strictly |
| `astra linux common edtion` | **FAIL:** Special Edition incorrectly becomes exact/relevant |

Every response is checked for at least four distinct genuine product keys,
nonempty sections/explanations, finite scores/components, original product names,
original variant dictionaries, and a real selected SKU with its actual URL/price.
`limit=1` on the paired matrix additionally exercises the four-card minimum.
`relevant_count` counts candidates before the response limit, so it may exceed
the number of displayed relevant cards.

For the combined CSP request, observed SKU `509628` has version and duration
`match`, devices `unknown`; the request still contains devices=10. This does not
claim that the fixture proves a ten-device licence exists. Unknown evidence must
not be reported as a verified match.

## Memory versus SQLite, and read-only evidence

Exact available identities, requested constraints, type boundaries, and unavailable
identity rejection are mandatory in both modes. Numeric score equality, complete
response equality, broad candidate membership equality, and order of tied broad
retrieval are intentionally not required. In the initial observation `сервер:`
ranked an Inferit server first with SQLite and a DEPO server first in memory;
`Windows-Server` likewise ordered genuine server software differently. These are
allowed differences, not failures. Available AnyDesk matrix cases require a
positive `full_text` component to show the built FTS path supplied real evidence.

SHA-256 snapshots of both `products.json` and `search.sqlite3` must be identical
before/after every paired matrix case and both typo regression modes. Successful
matrix reads satisfy this check. A dereferenced copy of genuine `products.json`
also supports public search with no database: both a JSON-only index and a missing
directory return the memory response, leave JSON bytes unchanged, create no
`search.sqlite3`, and leave the missing directory absent.

## Minimal actionable failure and deduplication

```python
from search.build import build_index, load_products
from search.rank import search

build_index("tests/fixtures/feed_sample.xml", "data/fts-audit-repro")
products = load_products("data/fts-audit-repro")
response = search(
    "astra linux common edtion", products, index_dir="data/fts-audit-repro"
)
print(response["understanding"]["constraints"])
print(response["relevant_count"])
print({k: response["results"][0][k]
       for k in ("product_key", "section", "relevant", "selected_sku")})
```

Observed in both modes:

```text
{'os': ['Astra Linux']}
1
{'product_key': 'group:121231', 'section': 'Точное совпадение',
 'relevant': True, 'selected_sku': '517991'}
```

Expected: retain Common Edition specificity after bounded correction of `edtion`;
do not mark contradictory Special Edition relevant/exact. The intact-marker
positive control already retains `edition='common edition'`, returns zero
relevant candidates, and explains Special Edition as conflicting fallback.

Deduplication: read T-1105 (Microsoft family/plan qualifiers) and T-1123 (variant
version/year evidence); task/message search for `edtion` had no hit. Reported
as message #1767. Lead independently reproduced against T-1105 `a82451f`, then
added this case and bounded correction to **existing T-1153 A3** (#1768), avoiding
a competing parser task. T-1144 now formally depends on T-1153. Regression stays
active with no skip/xfail; production edits are outside this task's ownership.

## Rerun interpretation controls

An empty selector is an explicit control:

```bash
uv run --offline --no-sync pytest -q tests/test_fts_identity_boundaries.py -k __audit_empty_control__
```

Observed: exit 5, 22 deselected in 0.10 s; this never establishes audit success. The marker-typo
regressions provide the failing control: exit 1 means the identity boundary is
still broken even when all syntax/immutability checks pass. Only a nonempty,
fully passing rerun after the reviewed production fix can establish current
success. This archived prose is not substituted for current pytest output.
