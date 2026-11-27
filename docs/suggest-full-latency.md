# Full-catalogue suggest latency (T-1564)

Status: full feed acquisition in progress; no full-index latency claim yet.
This task has made no production code change. Tests add `Антив` to existing HTTP
category and fixture latency coverage, alongside the printer and notebook prefixes.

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
