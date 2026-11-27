# Full-catalogue suggest latency (T-1564)

**Superseded cache-hit measurement; F5 is not yet satisfied.** Review T-1723 found
that the repeated-query protocol below hides first-use resolution costs. Its
verified full-index typing run (452 prefixes) measured p95 355 ms wall / 329 ms CPU,
with 133 calls at or above 50 ms. Optimization and unseen-prefix remeasurement are
required before this report can support a latency claim. The API prewarm only
builds vocabulary; it does not absorb resolution for arbitrary new input.

The original submission made no production code change. Tests add `Антив` to existing HTTP
category and fixture latency coverage, alongside the printer and notebook prefixes.

## Review fix in progress

The revised implementation precomputes catalogue name/vendor matching forms,
name-word postings, global fuzzy vocabulary, and complete sourced target
memberships inside `suggest.py`. For unseen input it selects candidates in original
feed order and calls the unchanged shared parser. Global fuzzy winners and sourced
families remain available even outside literal prefix matches. No benchmark query
answers are prefilled. The complete suggestion vocabulary/category counts still
use the full catalogue.

The revised one-shot protocol uses 634 unique keystroke prefixes of 40 queries,
including hardware, software, aliases, misspellings, wrong keyboard layout,
unavailable plans and unknown input. Only `suggest('а', products)` precedes timing,
matching API vocabulary prewarm. Each prefix is asserted absent from the query
resolution cache before timing. Wall and thread CPU samples are separate. A second
batch measures 100 repeats of the 12 standard plus 3 category queries. Full payloads
are compared with the original implementation outside timing; fresh HTTP probes
cover `принтер hp` and `maxpatrol vm`. Run with `PYTHONHASHSEED=0`.

Fixture controls on the post-T-1677 merge: all 634 prefixes produce identical full
payloads to the original implementation; 132 suggestion/scope checks and 32
specific full-catalogue-reference equivalence checks passed. These fixture results
do not establish the full-index latency requirement. Full-feed acquisition/build
and first-use timing remain pending.

## Full-index result

Measured 2026-11-27 21:08 UTC on revision `356fb087328c363ad64420403ac397b8348050db`
(main `56b558fe`, plus this task's tests and measurement documentation).
macOS 26.6.2 arm64, Python 3.15.0, R-1001. One in-process caller, no server.
System load (1/5/15 minutes): before 56.690 / 53.609 / 51.733; after
52.760 / 52.712 / 51.496. The project check had finished before this run.

| Scope | p50 ms | p95 ms | p99 ms |
| --- | ---: | ---: | ---: |
| Full index, 1,500 warm calls | 0.524479 | 29.207584 | 38.913500 |

Maximum 125.876 ms; cold first call **44,116.286 ms**. Cold startup is a material
limitation and is excluded from the repeated-query warm timing. Every individual
repeated query's cache-hit p95 remained below 50 ms; these timings do not establish
first-use typing or HTTP latency.

| Query | p50 ms | p95 ms | p99 ms |
| --- | ---: | ---: | ---: |
| аст | 0.237271 | 0.879625 | 3.760792 |
| фыек | 0.214292 | 1.063958 | 1.390458 |
| каспер | 0.193145 | 0.739125 | 0.901250 |
| криптоп | 0.219250 | 0.807083 | 3.180917 |
| мдае | 0.144729 | 0.553541 | 0.984833 |
| серв | 0.158396 | 0.522958 | 0.943333 |
| а | 0.962979 | 3.659750 | 4.827666 |
| m | 1.595604 | 8.711041 | 12.203041 |
| kaspersjy | 23.232146 | 39.988000 | 52.785583 |
| zzqx | 17.152062 | 30.559958 | 33.192167 |
| max patrol vm | 0.463792 | 2.116917 | 5.585625 |
| maxpatrol vm | 0.370417 | 1.607542 | 3.051709 |
| Принтеры и МФ | 25.858896 | 41.121792 | 48.161125 |
| Ноут | 0.331792 | 1.019959 | 1.839667 |
| Антив | 0.370250 | 2.187583 | 5.457167 |

All three category probes returned real catalogue categories: `Принтеры и МФ` →
`93995 / Принтеры и МФУ` (228 priced families); `Ноут` → `70824 / Ноутбуки` (44);
`Антив` includes `650 / Антивирусы для организаций` (32).
Additional probes `Ноутб`, `Антивирусы для`, and `Принтеры` each returned eight products
and two categories. Payloads were captured after the timed batch.

## API cold startup and first request

The 44.116 s cold component above excludes `load_products`: the product list was
already loaded, then `clear_cache()` preceded the first `suggest("аст", products)`.
It covers vocabulary creation (catalogue/vendor/knowledge entries, category membership
and counts, sorted prefix structures) and the first completion. Load at its start
was 56.690 / 53.609 / 51.733.

`search.api.create_app` calls `suggest("а", snapshot, knowledge_dir=knowledge)` in
its lifespan **before yielding**, so this initialization delays startup readiness
and is absorbed before the first request. A fresh-process full-index TestClient
probe on the T-1702 merge `75ee7fd5fe0a1b8e0c8f8ef03a882a851eb04f0e`
verified that actual path without leaving a server running:

- Total lifespan startup: 102.183428 s (includes product loading, index validation,
  application setup and suggest prewarm).
- Timed lifespan `suggest("а", ...)`: 84.808510 s.
- First HTTP `GET /suggest?q=аст`: status 200 with products; its internal
  suggest call took 0.663292 ms. This is component time, not HTTP roundtrip time.

Load (1/5/15 minutes) was 38.324 / 46.920 / 49.326 before and
77.838 / 57.880 / 53.309 after. Although this probe started at a lower load,
load rose during it; the canonical check was concurrent. It is not a controlled
quiet-machine comparison, and no claim that cold initialization improved is made.
Startup remains costly and load-sensitive; the required warm p95 passes.
Raw evidence is retained in `data/suggest-measurement/api-cold.json`.

Reproduce by saving the following as `data/suggest-measurement/api-cold.py` and running
`uv run --offline --no-sync python data/suggest-measurement/api-cold.py`:

```python
import json
import os
from pathlib import Path
from time import perf_counter

from fastapi.testclient import TestClient

import search.suggest as module
from search.api import create_app

original = module.suggest
calls = []
def timed(query, *args, **kwargs):
    start = perf_counter()
    result = original(query, *args, **kwargs)
    calls.append({'query': query, 'seconds': perf_counter() - start})
    return result
module.suggest = timed
module.clear_cache()
load = os.getloadavg()
start = perf_counter()
with TestClient(create_app(index_dir='data/full-suggest/index')) as client:
    startup = perf_counter() - start
    assert len(calls) == 1 and calls[0]['query'] == 'а'
    response = client.get('/suggest', params={'q': 'аст'})
    assert response.status_code == 200 and response.json()['products']
    result = dict(load_before=load, load_after=os.getloadavg(), startup_seconds=startup,
                  calls=calls, first_http_payload=response.json())
Path('data/suggest-measurement/api-cold.json').write_text(
    json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print(json.dumps({k:v for k,v in result.items() if k != 'first_http_payload'}, indent=2))
```

## Data and build provenance

Downloaded with the fetch command below on 2026-11-27 UTC from the script's default
Google Drive source (file ID `1l0PIJWQ6u7nwymZhp-A2tVTTkg7ugg2E`).
Catalogue date: 2026-11-25 14:12. First download attempt succeeded.
Observed feed SHA-256 exactly equals the independent expected hash below.
Observed size: 291,988,701 bytes. Full build and measurement use 12,538 products
(4,413 software, 8,125 electronics) and 136,040 SKUs.
Build revision and knowledge revision: `356fb087328c363ad64420403ac397b8348050db`.
Build elapsed **86.943524 s**, peak RSS **1,612,611,584 bytes**.
Pinned local generation: `data/full-suggest/.index-fay7nqbz`.
SQLite `PRAGMA integrity_check` returned `ok`; FTS row count was 12,538.
The canonical index links refer to that retained generation in this checkout.

| Artifact | Observed SHA-256 |
| --- | --- |
| data/full-suggest/index/products.json | `e586e9ed239698225a0d730032a5afd7b0d995e1406eccd6bf5ccd9514d202b8` |
| data/full-suggest/index/search.sqlite3 | `7b1ba7d9b205f2eeb2eca3c8065a0a1a2aeb2ceb66bb7c05dfc4a7de2dcb2e74` |
| data/full-suggest/index/metadata.json | `ab1ff3ec3cfb5f2b929a804b94b0fa3ef0da1470a27ad8d66015dfe83ada5cd4` |
| knowledge/aliases.yaml | `9ccb3701532c0864ff9ec465b3b7dcc0a46d486f950a27012579b3e8ba11dfbf` |
| knowledge/intents.yaml | `3258d5f54a00311df62911a4e4409af8ca539a38695663b86748a8274055df9e` |
| src/search/suggest.py | `d227e87aacc8d976e4153becb6e45f9563a1b8842d524f7e742939cc57274fc8` |

Index hashes describe this locally built output; they are not borrowed producer
expectations. The feed expectation was received before acquisition. Local raw JSON
is retained at `data/suggest-measurement/full.json`, with all per-query samples,
knowledge hashes and captured payloads; this report contains the reviewable results.

## Validation

Resumed attempt T-1564-e2-a3 merged main `195c3464` (including T-1712's CPU-time
gate fix) as `f8ce536b`. The measured `suggest.py`, `knowledge/aliases.yaml`, and
`knowledge/intents.yaml` are unchanged from measurement revision `356fb087`.
The ignored feed, index and raw logs described below belonged to the measurement
attempt's checkout; they were not transferred to this resumed checkout. The
committed results and reproduction scripts remain available here. Per lead #7088,
this resume does not rebuild the feed or duplicate the previous local full check;
the submission runner performs the final full check.

Final resume verification: main `91197106` (including T-1713) merged as `60bf889f`;
the acceptance command below passed all 47 tests in 9.53 s, and `ruff check .`
passed. Before that final scheduler-fixture merge, the same suggest tests plus
`tests/test_agent_loop.py` passed all 103 tests in 57.68 s. No live LLM calls ran.

`uv run --offline --no-sync pytest -q tests/test_suggest_categories.py tests/test_suggest.py`:
47 passed (9.93 s). All existing benchmark queries retain their existing payload
regressions; this task does not modify `suggest.py`, so A2's optimization equivalence
condition is not triggered. Added HTTP category coverage for `Антив` and included it
in the existing bounded fixture timing gate.

Validation after merging main `654a45c0` (T-1702) as `75ee7fd5`:
`bash scripts/check.sh` passed Ruff and 9,684 tests; one unrelated agent timing gate
failed in 1,025.47 s. The failing test was
`tests/test_agent_loop.py::test_a1_exact_title_takes_fast_path_without_any_llm_call[Astra Linux Special Edition]`:
functional assertions passed, but the minimum of three warm retries was 1,476.576 ms
against a 1,000 ms bound under shared load roughly 70–90. No suggest test failed.

The exact test then passed without edits through the canonical wrapper:
`bash scripts/check.sh -n 0 'tests/test_agent_loop.py::test_a1_exact_title_takes_fast_path_without_any_llm_call[Astra Linux Special Edition]'`:
Ruff passed, one test passed in 5.58 s. This focused retry does not claim a completely
green full-suite run. Logs remain in `data/suggest-measurement/check-final.log` and
`check-retry.log`.

The earlier full run had 9,671 passing tests and four main deployment-condition
failures (750.95 s); T-1702 repaired all four in the final full run.
No tests were weakened or skipped. Late previous-attempt commit `8fe3c91f` was merged
as `6bc22e4e`; its antivirus assertions and benchmark prefix were identical to this
attempt's coverage, so conflict resolution retained the same test contents.
The entire owned diff and generated-file ignore status were reviewed.

## Method

Call `search.suggest.suggest` directly, the implementation used by `GET /suggest`.
HTTP transport/serialization are excluded by SPEC F5's in-process budget. Use the
12 `search.bench.SUGGEST_QUERIES` plus `Принтеры и МФ`, `Ноут`, and `Антив`, limit 8,
three complete warmup rounds and 100 rounds (1,500 sequential measured calls).
Measure wall time with `perf_counter_ns`; p95/p99 use nearest rank, p50 is median.
Report the first call after `clear_cache()` separately: it includes vocabulary
creation. Loading products from disk is outside both cold and warm call timings.
Record system load before and after, implementation revision, data hashes,
per-query samples and category payloads. No full-feed workload is added to pytest.

The expected feed SHA-256, independently recorded in `docs/data-handoff.md` and
confirmed by lead message #6858, is
`27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148`.
Expected counts: 12,538 products / 136,040 SKUs. Keep the feed and generated index
in this consumer checkout, without depending on another worker's workspace.

```bash
bash scripts/fetch_data.sh data/full-suggest/feed.xml
shasum -a 256 data/full-suggest/feed.xml
uv run --offline --no-sync python -m search.build data/full-suggest/feed.xml --output data/full-suggest/index
```

## Fixture control (not full-index evidence)

Revision `dee523506ec2bb0697361c5a61fe74bd33a4d79a`; 348 products / 2,263 SKUs.
Warm p50 0.223875 ms, p95 1.759000 ms, p99 11.001250 ms. Cold first call 1447.017 ms.
The canonical project check was starting concurrently with this control; these
numbers are diagnostic only. All three requested prefixes returned categories.
The focused acceptance command passed 47 tests after adding `Антив` (46 before).

## Reproduction script

Save the following as `data/suggest-measurement/measure.py`, then run
`uv run --offline --no-sync python data/suggest-measurement/measure.py`.
The full index must exist before measuring. The fallback supports a fixture control
built with `python -m search.build tests/fixtures/feed_sample.xml --output data/suggest-measurement/fixture-index`.

```python
import hashlib
import json
import math
import os
import platform
import subprocess
from datetime import UTC, datetime
from pathlib import Path

from search.bench import SUGGEST_QUERIES, measure
from search.build import load_products
from search.suggest import clear_cache, suggest

root = Path('data/full-suggest')
index = root / 'index'
if not index.exists():
    index = Path('data/suggest-measurement/fixture-index')
queries = (*SUGGEST_QUERIES, 'Принтеры и МФ', 'Ноут', 'Антив')
products = load_products(index)
metadata = json.loads((index / 'metadata.json').read_text())
if index == root / 'index':
    assert metadata['source_sha256'] == '27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148'
    assert len(products) == 12538
    assert sum(len(p.variants) for p in products) == 136040
clear_cache()
load_before = os.getloadavg()
result = measure(lambda q: suggest(q, products), queries, iterations=100, warmup=3)
samples = sorted(x for row in result['per_query'].values() for x in row['samples_ms'])
result['p99_ms'] = samples[math.ceil(len(samples) * .99) - 1]
for row in result['per_query'].values():
    values = sorted(row['samples_ms'])
    row['p99_ms'] = values[math.ceil(len(values) * .99) - 1]
def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()
report = dict(
    measured_at=datetime.now(UTC).isoformat(),
    revision=subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip(),
    platform=platform.platform(), python=platform.python_version(),
    load_before=load_before, load_after=os.getloadavg(),
    metadata=metadata, index=str(index.resolve()),
    hashes={str(index / name): sha(index / name) for name in
            ('products.json', 'search.sqlite3', 'metadata.json')},
    knowledge_hashes={str(path): sha(path) for path in sorted(Path('knowledge').glob('*'))
                      if path.is_file()},
    suggest_sha256=sha(Path('src/search/suggest.py')),
    queries=queries, iterations=100, warmup=3, limit=8, result=result,
    category_payloads={q: suggest(q, products)['categories'] for q in queries[-3:]},
    novel_payloads={q: suggest(q, products) for q in ('Ноутб', 'Антивирусы для', 'Принтеры')},
)
destination = Path('data/suggest-measurement/full.json' if index == root / 'index'
                   else 'data/suggest-measurement/fixture.json')
destination.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
print(json.dumps({k: v for k, v in result.items() if k != 'per_query'}, indent=2))
print(json.dumps(report['category_payloads'], ensure_ascii=False, indent=2))
```
