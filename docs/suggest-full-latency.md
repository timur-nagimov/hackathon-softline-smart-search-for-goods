# Full-catalogue suggest latency (T-1564)

**First-use full-index p95: 23.015 ms wall < 50 ms.** Measured on 634 previously
unseen keystroke prefixes from 40 realistic and novel queries, after vocabulary-only
prewarm. All 634 calls were below 50 ms. Repeated-query cache hits are reported
separately. This replaces the rejected cache-hit-only conclusion from S-1664.

## Review fix: first-use result

Measured 2026-11-27T22:52:47.289906+00:00 on `92d90b22cbbbcf4ffcc3d35293b0385c6bc6dac2` (includes main `41cc86b6`).
macOS arm64, Python 3.15.0, one in-process caller on R-1001; no listening server.
Full feed: 12,538 products (4,413 software / 8,125 electronics), 136,040 SKUs.
Feed SHA-256 was checked against the independent expectation before building:
`27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148`.
The fresh local build took **69.132031 s**, peak RSS **1,609,646,080 bytes**.

| Batch | Clock | p50 ms | p95 ms | p99 ms | Maximum ms | Calls ≥50 ms |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 634 unseen prefixes | wall | 4.985542 | 23.015292 | 28.265458 | 36.543084 | 0 |
| 634 unseen prefixes | thread CPU | 4.986750 | 22.956917 | 28.138708 | 36.173041 | 0 |
| 1,500 repeated calls | wall | 0.246917 | 1.945166 | 3.687833 | 5.799208 | 0 |
| 1,500 repeated calls | thread CPU | 0.242708 | 1.937500 | 3.581458 | 5.401292 | 0 |

System load (1/5/15 minutes): before [21.900390625, 44.85986328125, 45.9052734375]; after [21.427734375, 44.38037109375, 45.72998046875].
Vocabulary-only prewarm: **23.701399 s**, excluding product loading.
Wall time establishes F5; CPU time is diagnostic only. An earlier candidate-index
prototype on `e3a28712` measured first-use wall p95 **61.548458 ms: FAIL**
(CPU p95 41.311333 ms; load 61.34 → 61.50; 88/634 wall calls ≥50 ms).
After batched fuzzy scoring, CPU work also decreased, but load was lower in the
final run; the entire wall-time improvement cannot be attributed to code alone.

## Behavior and equivalence

The change is confined to `suggest.py`. It precomputes matching forms and name-word
postings, retains global fuzzy winners and complete relevant sourced memberships,
then calls the unchanged shared parser on candidates in original feed order.
Sourced families remain available for edition/absent-identity guards even outside
literal prefix matches. Batched OSA scoring reuses catalogue prefixes across
unrelated inputs while preserving the original cutoff, distance/lexical tie order
and 24-term limit. Prefix caches are bounded by catalogue term lengths and snapshot
lifetime. No measured query strings or query answers are prefilled.

On the final measured code, **635 complete full-index payloads**
match the original implementation as complete JSON payloads, including
all 12 standard queries, the 3 category queries, and the novel typing corpus.
Comparison runs outside the timed batch against the original `suggest.py` from
`bb2dc986` (SHA-256 `d227e87aacc8d976e4153becb6e45f9563a1b8842d524f7e742939cc57274fc8`), with the same parser/knowledge.
Fixture comparisons also cover all 634 prefixes, plus bounded pytest controls for
unseen parsing without query prefill, a fuzzy target outside literal candidates,
original OSA ordering/cutoffs, unknown labels and category suggestions.

The required category probes retain these real categories:

- `Принтеры и МФ`: 93995 / Принтеры и МФУ (228 priced families)
- `Ноут`: 70824 / Ноутбуки (44 priced families); category:notebooks / ноутбук (43 priced families)
- `Антив`: 3775 / Антивирусы для дома (9 priced families); 650 / Антивирусы для организаций (32 priced families); 3656 / Интернет и Сеть (29 priced families); 233731 / Межсетевые экраны (4 priced families); 4742 / Программное обеспечение для контроля доступа (11 priced families); 687 / Программы для защиты информации (132 priced families); 436294 / Техническая поддержка программного обеспечения (5 priced families); category:antivirus / антивирь (45 priced families)

## Fresh-process HTTP witnesses

A separate Python process creates the full-index application, enters its actual
TestClient lifespan (only `suggest("а", ...)` prewarm), and makes each request
once. It does not reuse query caches from the benchmark or reference comparison.
Startup readiness took 28.428283 s; load before [12.73486328125, 32.06494140625, 40.51123046875], after [12.029296875, 30.3408203125, 39.64404296875].

| Request | Status | HTTP wall ms | Suggest wall ms | Suggest CPU ms |
| --- | ---: | ---: | ---: | ---: |
| `принтер hp` | 200 | 28.779209 | 25.327583 | 25.330083 |
| `maxpatrol vm` | 200 | 9.407375 | 7.961209 | 7.963750 |

Cold vocabulary/application startup remains substantial and is tracked separately;
the first-use measurement excludes startup, while including resolution for each new input.

## Project validation

Main `77b8cb86` was merged after measurement. None of the measured suggest/parser,
normalization, ranking, API, model or knowledge files changed in that merge.
The owned production/test diff and complete report were reviewed. The rebuilt
SQLite `PRAGMA integrity_check` returned `ok`; its FTS table has 12,538 rows.
Final `bash scripts/check.sh` exited 0: Ruff passed and **9,893 tests passed**
(3 warnings) in **388.81 s**. This includes the full acceptance test files and
the unchanged suggestion identity, scope, snapshot and audit regressions. No
tests were weakened or skipped, and no live LLM calls were made. The log is
retained at `data/suggest-measurement/check-review-final.log`.

## Provenance and reproduction

The feed was freshly downloaded with `scripts/fetch_data.sh` on 2026-11-27.
Feed, pinned local index generation, raw samples, reference source and logs are
retained in this consumer checkout under `data/full-suggest/` and
`data/suggest-measurement/`, independent of other workers. The canonical index
links point to an owned local generation; no borrowed workspace links are used.

Pinned generation: `data/full-suggest/.index-3nhm57f0`.

| Artifact | SHA-256 |
| --- | --- |
| `data/full-suggest/feed.xml` | `27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148` |
| `data/full-suggest/index/products.json` | `e586e9ed239698225a0d730032a5afd7b0d995e1406eccd6bf5ccd9514d202b8` |
| `data/full-suggest/index/search.sqlite3` | `7b1ba7d9b205f2eeb2eca3c8065a0a1a2aeb2ceb66bb7c05dfc4a7de2dcb2e74` |
| `data/full-suggest/index/metadata.json` | `2c9f63c0950fdc9e18d75e92c85a23191dc526347a0264c154f77585027c9346` |
| `src/search/suggest.py` | `04bb33c3843103aeec02d0f9f339cd98ebf9464d91a9c09186348a9abb302950` |
| `knowledge/aliases.yaml` | `9ccb3701532c0864ff9ec465b3b7dcc0a46d486f950a27012579b3e8ba11dfbf` |
| `knowledge/intents.yaml` | `3258d5f54a00311df62911a4e4409af8ca539a38695663b86748a8274055df9e` |
| `data/suggest-measurement/typing.json` | `ce6673c67825a9bf54a14956d6fffffd71499d41d0cfd7204c26752983fcc064` |
| `data/suggest-measurement/typing-initial.json` | `647a338a849572676958442c244a472c8719e33f74e4cc58dee396d16e776dc9` |
| `data/suggest-measurement/api-first-use.json` | `d6ede1080d4719eab813b03877d177cadad518a235182ee4dcb6d869f3b0726a` |
| `data/suggest-measurement/measure_typing.py` | `45773424ec2e938cd52937da9c882afd3456043a761f51ee546f179bec343af0` |
| `data/suggest-measurement/api_probe.py` | `9e82b42bb88596f01d58d3248dd494876e1825e7a9b351cd482f0bfd6888775e` |

Commands (run build, measurements and final check sequentially):

```bash
bash scripts/fetch_data.sh data/full-suggest/feed.xml
shasum -a 256 data/full-suggest/feed.xml
uv run --offline --no-sync python -m search.build data/full-suggest/feed.xml --output data/full-suggest/index
git show bb2dc986:src/search/suggest.py > data/suggest-measurement/suggest_before.py
PYTHONHASHSEED=0 uv run --offline --no-sync python data/suggest-measurement/measure_typing.py
PYTHONHASHSEED=0 uv run --offline --no-sync python data/suggest-measurement/api_probe.py
```

Save the following standalone scripts under the indicated ignored paths.
They assert the source hash/counts and absence of timed prefixes from the
resolution cache. Every distinct prefix is timed exactly once, before the
separate repeated-query batch and reference payload comparison. Percentiles
use nearest rank; timings use `perf_counter_ns` and `thread_time_ns`.

### `measure_typing.py`

```python
import hashlib
import importlib.util
import json
import math
import os
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter_ns, thread_time_ns

import search.suggest as module
from search.bench import SUGGEST_QUERIES
from search.build import load_products

ROOT = Path('data/full-suggest')
OUT = Path('data/suggest-measurement')
QUERIES = [
    'принтер hp', 'maxpatrol vm', 'max patrol vm', 'Принтеры и МФ',
    'Ноутбуки lenovo', 'Антивирусы для организаций', 'касперский для офиса',
    'Kaspersky Endpoint Security', 'kaspersjy', 'zzqx', 'Microsoft 365 business premium',
    'Microsoft Office 2019', 'астра линукс', 'Astra Linux Special Edition',
    'криптопро csp 5.0', 'мдаемон', 'сервер dell', 'сетевой коммутатор',
    'ghbynth hp', 'fybn dbhec', 'dr web desktop security', '1с бухгалтерия',
    'мойофис стандартный', 'р7 офис профессиональный', 'windows server 2022',
    'ноутбук для работы', 'принтеры цветные', 'scanner canon', 'кибер бэкап',
    'антивирь для ноутбука', 'Veloxx Enterprise Suite', 'Honewell scanner',
    'неизвестная платформа qzxv', 'qwerty nonexistent edition',
    'Kaspersky Endpoint Securi', 'серв hp proliant',
    'Ideco NGFW', 'RedCheck сканер уязвимостей', 'Smoothwall firewall',
    'континент vpn',
]
PREFIXES = list(dict.fromkeys(q[:i] for q in QUERIES for i in range(1, len(q) + 1)))
STANDARD = [*SUGGEST_QUERIES, 'Принтеры и МФ', 'Ноут', 'Антив']


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def stats(rows, key):
    values = sorted(row[key] for row in rows)
    return {f'p{n}_ms': values[math.ceil(len(values) * n / 100) - 1]
            for n in (50, 95, 99)} | {'max_ms': max(values), 'calls_ge_50ms': sum(v >= 50 for v in values)}


def timed(query, products):
    wall, cpu = perf_counter_ns(), thread_time_ns()
    payload = module.suggest(query, products)
    return {'query': query, 'wall_ms': (perf_counter_ns() - wall) / 1e6,
            'cpu_ms': (thread_time_ns() - cpu) / 1e6}, payload


assert sha(ROOT / 'feed.xml') == '27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148'
products = load_products(ROOT / 'index')
assert len(products) == 12538 and sum(len(p.variants) for p in products) == 136040
module.clear_cache()
start = perf_counter_ns()
module.suggest('а', products)  # Actual API prewarm, no corpus input prefill.
startup = (perf_counter_ns() - start) / 1e6
vocab = module._vocabulary(products, 'knowledge')
assert not vocab.resolutions
load = os.getloadavg()
samples, payloads = [], {}
for query in PREFIXES:
    assert query not in vocab.resolutions
    sample, payloads[query] = timed(query, products)
    samples.append(sample)
result = dict(measured_at=datetime.now(UTC).isoformat(),
              revision=subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip(),
              queries=QUERIES, samples=samples, first_wall=stats(samples, 'wall_ms'),
              first_cpu=stats(samples, 'cpu_ms'), vocabulary_prewarm_ms=startup,
              load_before=load, load_after=os.getloadavg(),
              candidate_anchors=len(vocab.resolution_catalogue.anchors),
              hashes={str(path): sha(path) for path in
                      [ROOT/'feed.xml', *(ROOT/'index'/n for n in
                       ['products.json', 'search.sqlite3', 'metadata.json']),
                       Path('src/search/suggest.py'), Path('knowledge/aliases.yaml'),
                       Path('knowledge/intents.yaml')]})
print(json.dumps({k:v for k,v in result.items() if k not in {'samples','queries','hashes'}}, indent=2), flush=True)
repeats = []
for query in STANDARD:
    module.suggest(query, products)
for _ in range(100):
    for query in STANDARD:
        row, _ = timed(query, products)
        repeats.append(row)
result['repeat_samples'] = repeats
result['repeat_wall'] = stats(repeats, 'wall_ms')
result['repeat_cpu'] = stats(repeats, 'cpu_ms')
OUT.joinpath('typing.json').write_text(json.dumps(result, ensure_ascii=False, indent=2))

# Full original code reference, outside timing, including complete payloads.
spec = importlib.util.spec_from_file_location('suggest_before', OUT / 'suggest_before.py')
before = importlib.util.module_from_spec(spec)
spec.loader.exec_module(before)
differences = []
for count, query in enumerate(dict.fromkeys([*PREFIXES, *STANDARD]), 1):
    expected = before.suggest(query, products)
    actual = module.suggest(query, products)
    if expected != actual:
        differences.append({'query': query, 'before': expected, 'after': actual})
    if count % 100 == 0:
        print('compared', count, 'payloads;', len(differences), 'differences', flush=True)
result['payload_comparisons'] = len(set([*PREFIXES, *STANDARD]))
result['payload_differences'] = differences
result['baseline_sha256'] = sha(OUT / 'suggest_before.py')
result['categories'] = {q: module.suggest(q, products)['categories']
                        for q in ['Принтеры и МФ', 'Ноут', 'Антив']}
print('payload differences', len(differences), flush=True)

OUT.joinpath('typing.json').write_text(json.dumps(result, ensure_ascii=False, indent=2))
print(json.dumps({k:v for k,v in result.items() if k not in {'samples','repeat_samples','queries','hashes','payload_differences','http'}}, indent=2), flush=True)
```

### `api_probe.py`

```python
import json
import os
from pathlib import Path
from time import perf_counter_ns, thread_time_ns

from fastapi.testclient import TestClient

import search.suggest as module
from search.api import create_app

original = module.suggest
calls = []

def observed(query, *args, **kwargs):
    wall, cpu = perf_counter_ns(), thread_time_ns()
    payload = original(query, *args, **kwargs)
    calls.append(dict(query=query, wall_ms=(perf_counter_ns()-wall)/1e6,
                      cpu_ms=(thread_time_ns()-cpu)/1e6))
    return payload

module.suggest = observed
module.clear_cache()
load = os.getloadavg()
start = perf_counter_ns()
with TestClient(create_app(index_dir='data/full-suggest/index')) as client:
    startup = (perf_counter_ns()-start)/1e6
    assert [row['query'] for row in calls] == ['а']
    requests = []
    for query in ['принтер hp', 'maxpatrol vm']:
        wall = perf_counter_ns()
        response = client.get('/suggest', params={'q':query})
        assert response.status_code == 200
        requests.append(dict(query=query, wall_ms=(perf_counter_ns()-wall)/1e6,
                             status=response.status_code, payload=response.json()))
result = dict(startup_ms=startup, load_before=load, load_after=os.getloadavg(),
              calls=calls, requests=requests)
Path('data/suggest-measurement/api-first-use.json').write_text(json.dumps(result, ensure_ascii=False, indent=2))
print(json.dumps(result | {'requests': [{k:v for k,v in row.items() if k!='payload'} for row in requests]}, indent=2))
```

## Durable first-use samples

These are all 634 final-run samples in typing order; repeated samples remain
in the hash-pinned `typing.json` above. This copy preserves the acceptance
evidence even if an ignored-data workspace is later retired.

| Prefix | Wall ms | Thread CPU ms |
| --- | ---: | ---: |
| `п` | 4.282292 | 4.225833 |
| `пр` | 1.889833 | 1.894291 |
| `при` | 0.488417 | 0.491083 |
| `прин` | 0.392416 | 0.381959 |
| `принт` | 0.436625 | 0.423875 |
| `принте` | 0.477917 | 0.394666 |
| `принтер` | 0.156916 | 0.157250 |
| `принтер ` | 0.110417 | 0.111167 |
| `принтер h` | 24.805500 | 24.413792 |
| `принтер hp` | 23.885291 | 23.743250 |
| `m` | 4.200709 | 3.954458 |
| `ma` | 1.055209 | 0.989125 |
| `max` | 0.200916 | 0.201167 |
| `maxp` | 0.088666 | 0.088834 |
| `maxpa` | 0.072750 | 0.073042 |
| `maxpat` | 0.065458 | 0.065625 |
| `maxpatr` | 0.066292 | 0.066500 |
| `maxpatro` | 0.065042 | 0.065250 |
| `maxpatrol` | 0.064125 | 0.064375 |
| `maxpatrol ` | 0.064000 | 0.064208 |
| `maxpatrol v` | 12.846000 | 12.589916 |
| `maxpatrol vm` | 7.162458 | 7.164334 |
| `max ` | 0.200708 | 0.201375 |
| `max p` | 0.090875 | 0.091208 |
| `max pa` | 0.076833 | 0.077166 |
| `max pat` | 0.082667 | 0.082792 |
| `max patr` | 0.068250 | 0.068459 |
| `max patro` | 0.072334 | 0.072542 |
| `max patrol` | 0.073542 | 0.073792 |
| `max patrol ` | 0.074042 | 0.074167 |
| `max patrol v` | 7.830917 | 7.832417 |
| `max patrol vm` | 15.267375 | 15.102458 |
| `П` | 1.613125 | 1.614000 |
| `Пр` | 0.458459 | 0.459000 |
| `При` | 0.119125 | 0.119333 |
| `Прин` | 0.105875 | 0.106125 |
| `Принт` | 0.100250 | 0.100500 |
| `Принте` | 0.098125 | 0.098459 |
| `Принтер` | 0.117917 | 0.118125 |
| `Принтеры` | 6.037125 | 6.038750 |
| `Принтеры ` | 4.985542 | 4.986750 |
| `Принтеры и` | 11.639541 | 11.456916 |
| `Принтеры и ` | 7.017167 | 7.007375 |
| `Принтеры и М` | 11.901084 | 11.893417 |
| `Принтеры и МФ` | 11.900333 | 11.903833 |
| `Н` | 0.750334 | 0.751542 |
| `Но` | 0.189000 | 0.189417 |
| `Ноу` | 0.172333 | 0.172666 |
| `Ноут` | 0.163542 | 0.163917 |
| `Ноутб` | 0.157125 | 0.157292 |
| `Ноутбу` | 0.157792 | 0.158041 |
| `Ноутбук` | 0.161541 | 0.161792 |
| `Ноутбуки` | 9.628541 | 9.459667 |
| `Ноутбуки ` | 8.435375 | 8.276083 |
| `Ноутбуки l` | 11.479334 | 11.440583 |
| `Ноутбуки le` | 10.976292 | 10.978958 |
| `Ноутбуки len` | 17.089875 | 17.005166 |
| `Ноутбуки leno` | 15.593500 | 15.579333 |
| `Ноутбуки lenov` | 20.777583 | 20.609667 |
| `Ноутбуки lenovo` | 19.698333 | 19.545125 |
| `А` | 1.314667 | 1.316417 |
| `Ан` | 0.236417 | 0.237250 |
| `Ант` | 0.401000 | 0.343792 |
| `Анти` | 0.276792 | 0.277125 |
| `Антив` | 0.219791 | 0.220083 |
| `Антиви` | 0.213083 | 0.213375 |
| `Антивир` | 0.208208 | 0.208458 |
| `Антивиру` | 0.176666 | 0.176875 |
| `Антивирус` | 0.180917 | 0.181334 |
| `Антивирусы` | 10.493500 | 10.490750 |
| `Антивирусы ` | 16.433000 | 16.066666 |
| `Антивирусы д` | 22.895042 | 22.399125 |
| `Антивирусы дл` | 12.346250 | 12.099667 |
| `Антивирусы для` | 10.596125 | 10.592125 |
| `Антивирусы для ` | 18.015958 | 17.301125 |
| `Антивирусы для о` | 20.081625 | 19.788417 |
| `Антивирусы для ор` | 16.616834 | 16.602167 |
| `Антивирусы для орг` | 14.861000 | 14.863500 |
| `Антивирусы для орга` | 16.333500 | 16.259125 |
| `Антивирусы для орган` | 15.964542 | 15.967042 |
| `Антивирусы для органи` | 16.383417 | 16.385500 |
| `Антивирусы для организ` | 22.246250 | 22.092458 |
| `Антивирусы для организа` | 22.551750 | 22.317084 |
| `Антивирусы для организац` | 19.316750 | 19.265750 |
| `Антивирусы для организаци` | 17.070542 | 17.072584 |
| `Антивирусы для организаций` | 16.513750 | 16.515500 |
| `к` | 6.040833 | 6.043584 |
| `ка` | 1.149500 | 1.150416 |
| `кас` | 0.200792 | 0.201084 |
| `касп` | 0.155791 | 0.156000 |
| `каспе` | 0.136791 | 0.137000 |
| `каспер` | 0.132917 | 0.133125 |
| `касперс` | 0.193959 | 0.194250 |
| `касперск` | 0.139625 | 0.139833 |
| `касперски` | 7.979416 | 7.884333 |
| `касперский` | 13.217834 | 13.197708 |
| `касперский ` | 6.206417 | 6.208792 |
| `касперский д` | 8.291208 | 8.292791 |
| `касперский дл` | 8.746333 | 8.748625 |
| `касперский для` | 8.942167 | 8.944167 |
| `касперский для ` | 7.604541 | 7.606250 |
| `касперский для о` | 10.165750 | 10.167958 |
| `касперский для оф` | 10.930334 | 10.608167 |
| `касперский для офи` | 11.377875 | 11.380209 |
| `касперский для офис` | 11.327583 | 11.330292 |
| `касперский для офиса` | 10.940875 | 10.943292 |
| `K` | 0.948708 | 0.949542 |
| `Ka` | 0.165708 | 0.166000 |
| `Kas` | 0.140375 | 0.140667 |
| `Kasp` | 0.131291 | 0.131542 |
| `Kaspe` | 0.130375 | 0.130625 |
| `Kasper` | 0.128958 | 0.129167 |
| `Kaspers` | 0.128542 | 0.128750 |
| `Kaspersk` | 0.128042 | 0.128375 |
| `Kaspersky` | 0.129583 | 0.129834 |
| `Kaspersky ` | 0.128708 | 0.128875 |
| `Kaspersky E` | 0.182250 | 0.182541 |
| `Kaspersky En` | 0.110416 | 0.110667 |
| `Kaspersky End` | 0.103750 | 0.103958 |
| `Kaspersky Endp` | 0.103292 | 0.103542 |
| `Kaspersky Endpo` | 0.101708 | 0.101917 |
| `Kaspersky Endpoi` | 0.104042 | 0.104250 |
| `Kaspersky Endpoin` | 0.109416 | 0.109625 |
| `Kaspersky Endpoint` | 0.108333 | 0.108500 |
| `Kaspersky Endpoint ` | 0.108875 | 0.109125 |
| `Kaspersky Endpoint S` | 0.107750 | 0.108000 |
| `Kaspersky Endpoint Se` | 0.110750 | 0.110917 |
| `Kaspersky Endpoint Sec` | 0.106208 | 0.106458 |
| `Kaspersky Endpoint Secu` | 0.106750 | 0.106958 |
| `Kaspersky Endpoint Secur` | 0.106667 | 0.106875 |
| `Kaspersky Endpoint Securi` | 0.106625 | 0.106875 |
| `Kaspersky Endpoint Securit` | 0.110209 | 0.110458 |
| `Kaspersky Endpoint Security` | 0.106666 | 0.106834 |
| `k` | 0.854583 | 0.855000 |
| `ka` | 0.151167 | 0.151375 |
| `kas` | 0.127000 | 0.127250 |
| `kasp` | 0.123333 | 0.123583 |
| `kaspe` | 0.121958 | 0.122125 |
| `kasper` | 0.266958 | 0.262250 |
| `kaspers` | 0.446125 | 0.448666 |
| `kaspersj` | 13.226125 | 13.139000 |
| `kaspersjy` | 7.649375 | 7.651250 |
| `z` | 0.759250 | 0.760458 |
| `zz` | 3.835875 | 3.837209 |
| `zzq` | 5.177250 | 5.016167 |
| `zzqx` | 16.209417 | 16.122208 |
| `M` | 1.923084 | 1.926292 |
| `Mi` | 0.731250 | 0.732042 |
| `Mic` | 0.480875 | 0.475542 |
| `Micr` | 1.112750 | 1.116000 |
| `Micro` | 1.484250 | 1.464291 |
| `Micros` | 0.525833 | 0.526833 |
| `Microso` | 0.365792 | 0.366417 |
| `Microsof` | 0.331500 | 0.332000 |
| `Microsoft` | 0.320625 | 0.320916 |
| `Microsoft ` | 0.323875 | 0.324375 |
| `Microsoft 3` | 0.118250 | 0.118500 |
| `Microsoft 36` | 0.101333 | 0.101542 |
| `Microsoft 365` | 0.096708 | 0.096917 |
| `Microsoft 365 ` | 0.101125 | 0.101375 |
| `Microsoft 365 b` | 10.420250 | 10.422125 |
| `Microsoft 365 bu` | 10.063083 | 10.065750 |
| `Microsoft 365 bus` | 10.308167 | 10.310208 |
| `Microsoft 365 busi` | 10.586958 | 10.589750 |
| `Microsoft 365 busin` | 10.693042 | 10.694791 |
| `Microsoft 365 busine` | 10.880959 | 10.882208 |
| `Microsoft 365 busines` | 10.266208 | 10.267292 |
| `Microsoft 365 business` | 9.949917 | 9.951875 |
| `Microsoft 365 business ` | 14.728958 | 14.706750 |
| `Microsoft 365 business p` | 11.937459 | 11.941375 |
| `Microsoft 365 business pr` | 11.826625 | 11.828541 |
| `Microsoft 365 business pre` | 11.556375 | 11.558041 |
| `Microsoft 365 business prem` | 12.467000 | 12.464542 |
| `Microsoft 365 business premi` | 13.143875 | 13.135708 |
| `Microsoft 365 business premiu` | 12.371584 | 12.373375 |
| `Microsoft 365 business premium` | 12.364208 | 12.366833 |
| `Microsoft O` | 0.287875 | 0.288666 |
| `Microsoft Of` | 0.195750 | 0.196000 |
| `Microsoft Off` | 0.181667 | 0.181958 |
| `Microsoft Offi` | 0.184583 | 0.184959 |
| `Microsoft Offic` | 0.181125 | 0.181416 |
| `Microsoft Office` | 0.174167 | 0.174459 |
| `Microsoft Office ` | 0.179416 | 0.179625 |
| `Microsoft Office 2` | 0.079083 | 0.079334 |
| `Microsoft Office 20` | 0.071250 | 0.071458 |
| `Microsoft Office 201` | 12.026042 | 12.026875 |
| `Microsoft Office 2019` | 22.295875 | 22.297375 |
| `а` | 0.948917 | 0.949750 |
| `ас` | 0.185792 | 0.186250 |
| `аст` | 0.212792 | 0.213042 |
| `астр` | 0.115083 | 0.115208 |
| `астра` | 36.543084 | 36.173041 |
| `астра ` | 25.019291 | 24.980041 |
| `астра л` | 26.956667 | 26.935500 |
| `астра ли` | 28.024083 | 27.934084 |
| `астра лин` | 23.015292 | 23.017125 |
| `астра лину` | 22.905667 | 22.907250 |
| `астра линук` | 33.036000 | 32.804334 |
| `астра линукс` | 22.421042 | 22.373458 |
| `A` | 2.746041 | 2.747625 |
| `As` | 0.437125 | 0.437958 |
| `Ast` | 0.253334 | 0.253750 |
| `Astr` | 0.156750 | 0.157042 |
| `Astra` | 28.166375 | 28.138708 |
| `Astra ` | 26.891584 | 26.787000 |
| `Astra L` | 27.441375 | 27.321125 |
| `Astra Li` | 22.668458 | 22.670750 |
| `Astra Lin` | 22.531375 | 22.533459 |
| `Astra Linu` | 22.579916 | 22.581459 |
| `Astra Linux` | 22.613625 | 22.615084 |
| `Astra Linux ` | 22.797959 | 22.699708 |
| `Astra Linux S` | 24.062125 | 23.992875 |
| `Astra Linux Sp` | 21.866125 | 21.868166 |
| `Astra Linux Spe` | 26.327167 | 26.250042 |
| `Astra Linux Spec` | 23.024583 | 23.019625 |
| `Astra Linux Speci` | 22.025917 | 22.013167 |
| `Astra Linux Specia` | 28.265458 | 28.058875 |
| `Astra Linux Special` | 24.512125 | 24.474042 |
| `Astra Linux Special ` | 27.650042 | 27.489750 |
| `Astra Linux Special E` | 23.470666 | 23.431959 |
| `Astra Linux Special Ed` | 26.880542 | 26.851250 |
| `Astra Linux Special Edi` | 27.980292 | 27.881416 |
| `Astra Linux Special Edit` | 21.690292 | 21.691708 |
| `Astra Linux Special Editi` | 21.675375 | 21.676834 |
| `Astra Linux Special Editio` | 27.941791 | 27.766416 |
| `Astra Linux Special Edition` | 30.769667 | 30.771625 |
| `кр` | 0.741208 | 0.742083 |
| `кри` | 0.167041 | 0.167375 |
| `крип` | 0.138875 | 0.139042 |
| `крипт` | 0.130792 | 0.131042 |
| `крипто` | 0.127709 | 0.127875 |
| `криптоп` | 0.152833 | 0.153042 |
| `криптопр` | 0.135041 | 0.135292 |
| `криптопро` | 0.137542 | 0.137708 |
| `криптопро ` | 0.129208 | 0.129375 |
| `криптопро c` | 0.077125 | 0.077375 |
| `криптопро cs` | 0.073250 | 0.073458 |
| `криптопро csp` | 0.073291 | 0.073500 |
| `криптопро csp ` | 0.070084 | 0.070250 |
| `криптопро csp 5` | 11.256583 | 11.242625 |
| `криптопро csp 5.` | 9.629000 | 9.631334 |
| `криптопро csp 5.0` | 19.417125 | 19.237750 |
| `м` | 3.876833 | 3.879541 |
| `мд` | 0.239667 | 0.240625 |
| `мда` | 0.106000 | 0.106542 |
| `мдае` | 0.108208 | 0.108416 |
| `мдаем` | 0.094375 | 0.094542 |
| `мдаемо` | 0.092667 | 0.092875 |
| `мдаемон` | 0.091875 | 0.092042 |
| `с` | 3.392250 | 3.393417 |
| `се` | 0.663000 | 0.663834 |
| `сер` | 0.141125 | 0.142208 |
| `серв` | 0.117541 | 0.117792 |
| `серве` | 0.105541 | 0.105750 |
| `сервер` | 0.102542 | 0.102750 |
| `сервер ` | 0.104834 | 0.105000 |
| `сервер d` | 12.691250 | 12.694042 |
| `сервер de` | 13.448084 | 12.618625 |
| `сервер del` | 14.020333 | 13.933292 |
| `сервер dell` | 11.972166 | 11.974917 |
| `сет` | 1.075000 | 1.076500 |
| `сете` | 0.499333 | 0.500750 |
| `сетев` | 0.376958 | 0.377500 |
| `сетево` | 0.309500 | 0.309917 |
| `сетевой` | 0.252667 | 0.253000 |
| `сетевой ` | 0.253125 | 0.253584 |
| `сетевой к` | 7.794166 | 7.795709 |
| `сетевой ко` | 15.407000 | 15.307958 |
| `сетевой ком` | 8.805209 | 8.809792 |
| `сетевой комм` | 8.960375 | 8.962750 |
| `сетевой комму` | 9.871875 | 9.797833 |
| `сетевой коммут` | 16.245958 | 16.175834 |
| `сетевой коммута` | 10.048625 | 10.051208 |
| `сетевой коммутат` | 10.400709 | 10.402333 |
| `сетевой коммутато` | 10.675583 | 10.676917 |
| `сетевой коммутатор` | 17.228083 | 17.138750 |
| `g` | 0.860041 | 0.860958 |
| `gh` | 0.689083 | 0.690125 |
| `ghb` | 0.141792 | 0.142041 |
| `ghby` | 0.112459 | 0.112750 |
| `ghbyn` | 0.107917 | 0.108250 |
| `ghbynt` | 0.106167 | 0.106375 |
| `ghbynth` | 0.104875 | 0.105166 |
| `ghbynth ` | 0.103667 | 0.103958 |
| `ghbynth h` | 5.826084 | 5.828542 |
| `ghbynth hp` | 7.533584 | 7.534750 |
| `f` | 0.905292 | 0.906708 |
| `fy` | 0.267208 | 0.267958 |
| `fyb` | 0.071583 | 0.071750 |
| `fybn` | 3.903000 | 3.903875 |
| `fybn ` | 2.493292 | 2.494625 |
| `fybn d` | 6.100791 | 6.102500 |
| `fybn db` | 6.664125 | 6.665708 |
| `fybn dbh` | 6.907875 | 6.909208 |
| `fybn dbhe` | 6.862375 | 6.863667 |
| `fybn dbhec` | 13.032167 | 13.016666 |
| `d` | 2.215000 | 2.216291 |
| `dr` | 0.203625 | 0.203958 |
| `dr ` | 0.133000 | 0.133375 |
| `dr w` | 0.585959 | 0.586500 |
| `dr we` | 0.506291 | 0.506667 |
| `dr web` | 0.455458 | 0.456000 |
| `dr web ` | 0.377500 | 0.377750 |
| `dr web d` | 0.274417 | 0.275042 |
| `dr web de` | 0.260958 | 0.261292 |
| `dr web des` | 0.261333 | 0.261625 |
| `dr web desk` | 0.263584 | 0.263875 |
| `dr web deskt` | 0.264250 | 0.264708 |
| `dr web deskto` | 0.269291 | 0.269584 |
| `dr web desktop` | 0.262750 | 0.263084 |
| `dr web desktop ` | 0.258167 | 0.258375 |
| `dr web desktop s` | 0.258750 | 0.259042 |
| `dr web desktop se` | 0.262084 | 0.262500 |
| `dr web desktop sec` | 0.264209 | 0.264542 |
| `dr web desktop secu` | 0.261833 | 0.262042 |
| `dr web desktop secur` | 1.117625 | 1.111000 |
| `dr web desktop securi` | 0.765041 | 0.759375 |
| `dr web desktop securit` | 0.362084 | 0.362750 |
| `dr web desktop security` | 0.283459 | 0.283667 |
| `1` | 0.208250 | 0.208542 |
| `1с` | 0.125083 | 0.125375 |
| `1с ` | 0.110041 | 0.110250 |
| `1с б` | 0.096833 | 0.097084 |
| `1с бу` | 5.833542 | 5.834666 |
| `1с бух` | 5.516792 | 5.458625 |
| `1с бухг` | 6.449833 | 6.451917 |
| `1с бухга` | 6.610416 | 6.611667 |
| `1с бухгал` | 6.122000 | 6.123000 |
| `1с бухгалт` | 6.219958 | 6.221791 |
| `1с бухгалте` | 6.576542 | 6.577250 |
| `1с бухгалтер` | 6.243917 | 6.245000 |
| `1с бухгалтери` | 6.375959 | 6.377292 |
| `1с бухгалтерия` | 6.824791 | 6.826667 |
| `мо` | 0.908459 | 0.909125 |
| `мой` | 0.136542 | 0.136959 |
| `мойо` | 0.102916 | 0.103167 |
| `мойоф` | 0.100417 | 0.100708 |
| `мойофи` | 0.094834 | 0.094958 |
| `мойофис` | 0.091625 | 0.091875 |
| `мойофис ` | 0.092167 | 0.092333 |
| `мойофис с` | 0.075209 | 0.075417 |
| `мойофис ст` | 0.077916 | 0.078083 |
| `мойофис ста` | 0.074834 | 0.074916 |
| `мойофис стан` | 0.076917 | 0.077125 |
| `мойофис станд` | 0.075000 | 0.075250 |
| `мойофис станда` | 0.077250 | 0.077459 |
| `мойофис стандар` | 0.077458 | 0.077625 |
| `мойофис стандарт` | 0.076041 | 0.076208 |
| `мойофис стандартн` | 0.086500 | 0.086875 |
| `мойофис стандартны` | 0.084959 | 0.085167 |
| `мойофис стандартный` | 0.078500 | 0.078708 |
| `р` | 0.773084 | 0.773375 |
| `р7` | 0.122625 | 0.122750 |
| `р7 ` | 0.090916 | 0.091375 |
| `р7 о` | 0.096875 | 0.096958 |
| `р7 оф` | 0.096375 | 0.096500 |
| `р7 офи` | 0.104542 | 0.104958 |
| `р7 офис` | 0.094958 | 0.095208 |
| `р7 офис ` | 0.103292 | 0.103583 |
| `р7 офис п` | 7.566833 | 7.567875 |
| `р7 офис пр` | 7.346958 | 7.348708 |
| `р7 офис про` | 7.787500 | 7.789834 |
| `р7 офис проф` | 8.757875 | 8.749542 |
| `р7 офис профе` | 12.231875 | 12.198250 |
| `р7 офис профес` | 8.330375 | 8.317208 |
| `р7 офис професс` | 8.005916 | 8.007625 |
| `р7 офис професси` | 8.035791 | 8.037750 |
| `р7 офис профессио` | 14.813208 | 14.745625 |
| `р7 офис профессион` | 8.350292 | 8.351833 |
| `р7 офис профессиона` | 7.999000 | 8.001125 |
| `р7 офис профессионал` | 8.052958 | 8.054875 |
| `р7 офис профессиональ` | 7.967167 | 7.968667 |
| `р7 офис профессиональн` | 8.309125 | 8.310917 |
| `р7 офис профессиональны` | 8.201625 | 8.204083 |
| `р7 офис профессиональный` | 8.473875 | 8.475583 |
| `w` | 1.681791 | 1.677625 |
| `wi` | 0.976083 | 0.978500 |
| `win` | 0.315750 | 0.316459 |
| `wind` | 0.176375 | 0.176750 |
| `windo` | 0.177750 | 0.178208 |
| `window` | 0.170875 | 0.171375 |
| `windows` | 9.908500 | 9.904459 |
| `windows ` | 2.695125 | 2.696500 |
| `windows s` | 1.972834 | 1.974125 |
| `windows se` | 1.474417 | 1.474959 |
| `windows ser` | 1.455666 | 1.455916 |
| `windows serv` | 1.657625 | 1.612750 |
| `windows serve` | 1.539375 | 1.540583 |
| `windows server` | 1.511584 | 1.511958 |
| `windows server ` | 1.471333 | 1.472209 |
| `windows server 2` | 9.224041 | 9.225750 |
| `windows server 20` | 8.902209 | 8.904208 |
| `windows server 202` | 8.759292 | 8.760750 |
| `windows server 2022` | 10.678958 | 10.680792 |
| `н` | 0.665667 | 0.666500 |
| `но` | 0.192708 | 0.193292 |
| `ноу` | 0.174458 | 0.174709 |
| `ноут` | 0.157750 | 0.158083 |
| `ноутб` | 0.154958 | 0.155209 |
| `ноутбу` | 0.154458 | 0.154709 |
| `ноутбук` | 0.150791 | 0.150958 |
| `ноутбук ` | 0.156416 | 0.156625 |
| `ноутбук д` | 8.065250 | 8.067333 |
| `ноутбук дл` | 8.945625 | 8.946791 |
| `ноутбук для` | 15.383833 | 15.275542 |
| `ноутбук для ` | 7.534166 | 7.536709 |
| `ноутбук для р` | 16.687792 | 16.591500 |
| `ноутбук для ра` | 10.194375 | 10.182417 |
| `ноутбук для раб` | 10.317583 | 10.319958 |
| `ноутбук для рабо` | 17.149333 | 17.054542 |
| `ноутбук для работ` | 11.412166 | 11.413500 |
| `ноутбук для работы` | 11.882250 | 11.884459 |
| `принтеры` | 5.293917 | 5.295083 |
| `принтеры ` | 4.506875 | 4.508834 |
| `принтеры ц` | 8.237667 | 8.239417 |
| `принтеры цв` | 8.199250 | 8.201333 |
| `принтеры цве` | 8.732458 | 8.735959 |
| `принтеры цвет` | 8.869375 | 8.844625 |
| `принтеры цветн` | 14.614458 | 14.591750 |
| `принтеры цветны` | 9.506500 | 9.509167 |
| `принтеры цветные` | 10.044125 | 10.046125 |
| `s` | 2.941583 | 2.942708 |
| `sc` | 0.197792 | 0.198209 |
| `sca` | 0.128208 | 0.128584 |
| `scan` | 0.066083 | 0.066334 |
| `scann` | 5.535458 | 5.536542 |
| `scanne` | 4.993917 | 4.995042 |
| `scanner` | 13.282625 | 13.221584 |
| `scanner ` | 5.003584 | 5.006000 |
| `scanner c` | 6.741375 | 6.743209 |
| `scanner ca` | 8.380125 | 8.382833 |
| `scanner can` | 8.647375 | 8.650708 |
| `scanner cano` | 9.944875 | 9.947375 |
| `scanner canon` | 10.036250 | 10.038583 |
| `ки` | 0.291833 | 0.293083 |
| `киб` | 0.214583 | 0.215584 |
| `кибе` | 0.162291 | 0.162625 |
| `кибер` | 0.141917 | 0.142250 |
| `кибер ` | 0.138209 | 0.138583 |
| `кибер б` | 0.136500 | 0.136791 |
| `кибер бэ` | 0.137959 | 0.138375 |
| `кибер бэк` | 0.134333 | 0.134542 |
| `кибер бэка` | 0.134833 | 0.135125 |
| `кибер бэкап` | 0.131375 | 0.131750 |
| `ан` | 0.296416 | 0.297125 |
| `ант` | 0.321500 | 0.321958 |
| `анти` | 0.218250 | 0.218833 |
| `антив` | 0.214583 | 0.214875 |
| `антиви` | 0.205625 | 0.205959 |
| `антивир` | 0.204292 | 0.204958 |
| `антивирь` | 0.187167 | 0.187417 |
| `антивирь ` | 0.181458 | 0.181667 |
| `антивирь д` | 9.712042 | 9.714417 |
| `антивирь дл` | 15.434834 | 15.392458 |
| `антивирь для` | 9.378458 | 9.380583 |
| `антивирь для ` | 14.490583 | 14.465375 |
| `антивирь для н` | 10.913584 | 10.917084 |
| `антивирь для но` | 11.296917 | 11.299917 |
| `антивирь для ноу` | 11.527250 | 11.530666 |
| `антивирь для ноут` | 15.560125 | 15.465125 |
| `антивирь для ноутб` | 12.560208 | 12.565875 |
| `антивирь для ноутбу` | 13.636417 | 13.624833 |
| `антивирь для ноутбук` | 13.344500 | 13.346292 |
| `антивирь для ноутбука` | 13.301583 | 13.303583 |
| `V` | 0.648542 | 0.649875 |
| `Ve` | 0.140416 | 0.140666 |
| `Vel` | 3.662875 | 3.663791 |
| `Velo` | 10.076041 | 10.055375 |
| `Velox` | 7.312750 | 7.305958 |
| `Veloxx` | 6.526542 | 6.528708 |
| `Veloxx ` | 4.335750 | 4.337500 |
| `Veloxx E` | 6.798708 | 6.800583 |
| `Veloxx En` | 9.391417 | 9.347375 |
| `Veloxx Ent` | 10.571333 | 10.487333 |
| `Veloxx Ente` | 11.204250 | 11.147916 |
| `Veloxx Enter` | 10.003334 | 9.896417 |
| `Veloxx Enterp` | 9.811041 | 9.758375 |
| `Veloxx Enterpr` | 10.178917 | 10.146542 |
| `Veloxx Enterpri` | 9.788959 | 9.787417 |
| `Veloxx Enterpris` | 13.798042 | 13.646000 |
| `Veloxx Enterprise` | 10.382417 | 10.380792 |
| `Veloxx Enterprise ` | 8.840625 | 8.842958 |
| `Veloxx Enterprise S` | 14.162708 | 14.033792 |
| `Veloxx Enterprise Su` | 13.216542 | 13.125125 |
| `Veloxx Enterprise Sui` | 13.102375 | 13.080834 |
| `Veloxx Enterprise Suit` | 15.195458 | 15.026083 |
| `Veloxx Enterprise Suite` | 16.064000 | 16.021041 |
| `H` | 1.246917 | 1.121583 |
| `Ho` | 0.322750 | 0.313750 |
| `Hon` | 0.171042 | 0.162875 |
| `Hone` | 0.086000 | 0.086334 |
| `Honew` | 5.643917 | 5.645417 |
| `Honewe` | 5.890625 | 5.892375 |
| `Honewel` | 10.381709 | 9.965042 |
| `Honewell` | 8.910292 | 8.684500 |
| `Honewell ` | 9.163416 | 8.923292 |
| `Honewell s` | 8.259542 | 8.257500 |
| `Honewell sc` | 9.561167 | 9.549125 |
| `Honewell sca` | 12.416666 | 12.306209 |
| `Honewell scan` | 11.769500 | 11.742834 |
| `Honewell scann` | 17.772416 | 17.452584 |
| `Honewell scanne` | 19.049500 | 18.838542 |
| `Honewell scanner` | 17.270500 | 17.128958 |
| `не` | 0.153333 | 0.154042 |
| `неи` | 3.684792 | 3.686459 |
| `неиз` | 3.818542 | 3.819791 |
| `неизв` | 5.285500 | 5.287125 |
| `неизве` | 5.303041 | 5.304750 |
| `неизвес` | 5.844166 | 5.845875 |
| `неизвест` | 5.874291 | 5.876041 |
| `неизвестн` | 6.779333 | 6.781625 |
| `неизвестна` | 11.086250 | 11.075833 |
| `неизвестная` | 10.340750 | 10.331875 |
| `неизвестная ` | 5.904542 | 5.906750 |
| `неизвестная п` | 9.415208 | 9.417625 |
| `неизвестная пл` | 11.745458 | 11.573833 |
| `неизвестная пла` | 20.757000 | 20.654917 |
| `неизвестная плат` | 10.383667 | 10.386041 |
| `неизвестная платф` | 17.469750 | 17.229125 |
| `неизвестная платфо` | 11.350500 | 11.354042 |
| `неизвестная платфор` | 12.527125 | 12.420625 |
| `неизвестная платформ` | 23.351500 | 22.956917 |
| `неизвестная платформа` | 11.885792 | 11.888667 |
| `неизвестная платформа ` | 10.657125 | 10.659416 |
| `неизвестная платформа q` | 32.575167 | 32.167792 |
| `неизвестная платформа qz` | 20.388708 | 20.391084 |
| `неизвестная платформа qzx` | 26.954417 | 26.792958 |
| `неизвестная платформа qzxv` | 22.170667 | 22.173791 |
| `q` | 0.551917 | 0.552917 |
| `qw` | 3.952917 | 3.920959 |
| `qwe` | 3.905750 | 3.908166 |
| `qwer` | 5.081375 | 5.083667 |
| `qwert` | 5.930791 | 5.932333 |
| `qwerty` | 5.655792 | 5.657375 |
| `qwerty ` | 4.130958 | 4.132125 |
| `qwerty n` | 6.423209 | 6.424833 |
| `qwerty no` | 6.602083 | 6.603708 |
| `qwerty non` | 8.177125 | 8.131583 |
| `qwerty none` | 14.180417 | 14.144583 |
| `qwerty nonex` | 9.876125 | 9.657958 |
| `qwerty nonexi` | 14.938125 | 14.905333 |
| `qwerty nonexis` | 9.766958 | 9.754958 |
| `qwerty nonexist` | 9.285042 | 9.287125 |
| `qwerty nonexiste` | 9.810875 | 9.812791 |
| `qwerty nonexisten` | 15.982042 | 15.713750 |
| `qwerty nonexistent` | 11.759666 | 11.737875 |
| `qwerty nonexistent ` | 9.854375 | 9.849875 |
| `qwerty nonexistent e` | 18.507042 | 18.454250 |
| `qwerty nonexistent ed` | 15.036792 | 14.911542 |
| `qwerty nonexistent edi` | 23.984834 | 23.792667 |
| `qwerty nonexistent edit` | 15.134084 | 15.005417 |
| `qwerty nonexistent editi` | 14.567958 | 14.520042 |
| `qwerty nonexistent editio` | 16.494834 | 16.456583 |
| `qwerty nonexistent edition` | 15.264208 | 15.259875 |
| `серв ` | 0.259292 | 0.260000 |
| `серв h` | 13.428625 | 13.294458 |
| `серв hp` | 17.377917 | 17.051542 |
| `серв hp ` | 8.494875 | 8.482083 |
| `серв hp p` | 15.418125 | 15.391041 |
| `серв hp pr` | 22.122042 | 21.675875 |
| `серв hp pro` | 23.206250 | 23.004167 |
| `серв hp prol` | 25.689542 | 25.193375 |
| `серв hp proli` | 21.297625 | 21.248542 |
| `серв hp prolia` | 19.324958 | 19.274041 |
| `серв hp prolian` | 24.121875 | 23.980041 |
| `серв hp proliant` | 28.751208 | 28.431791 |
| `I` | 2.777125 | 2.748584 |
| `Id` | 0.602375 | 0.598792 |
| `Ide` | 0.199417 | 0.200208 |
| `Idec` | 0.074000 | 0.074334 |
| `Ideco` | 0.063667 | 0.063959 |
| `Ideco ` | 0.063625 | 0.063875 |
| `Ideco N` | 0.063667 | 0.063916 |
| `Ideco NG` | 0.061250 | 0.061500 |
| `Ideco NGF` | 0.062208 | 0.062375 |
| `Ideco NGFW` | 0.060125 | 0.060375 |
| `R` | 1.272708 | 1.222542 |
| `Re` | 0.372375 | 0.372666 |
| `Red` | 0.292209 | 0.292458 |
| `RedC` | 0.067583 | 0.067750 |
| `RedCh` | 0.062542 | 0.062792 |
| `RedChe` | 0.059333 | 0.059500 |
| `RedChec` | 0.058792 | 0.059000 |
| `RedCheck` | 0.058250 | 0.058500 |
| `RedCheck ` | 0.058459 | 0.058708 |
| `RedCheck с` | 8.696542 | 8.664750 |
| `RedCheck ск` | 12.265875 | 12.055042 |
| `RedCheck ска` | 12.708083 | 12.672125 |
| `RedCheck скан` | 10.448250 | 10.450500 |
| `RedCheck скане` | 11.527709 | 11.530292 |
| `RedCheck сканер` | 11.464583 | 11.466208 |
| `RedCheck сканер ` | 10.658000 | 10.632000 |
| `RedCheck сканер у` | 19.710667 | 19.657459 |
| `RedCheck сканер уя` | 16.087750 | 16.069208 |
| `RedCheck сканер уяз` | 16.659084 | 16.655375 |
| `RedCheck сканер уязв` | 21.160416 | 21.136041 |
| `RedCheck сканер уязви` | 15.962125 | 15.964083 |
| `RedCheck сканер уязвим` | 16.479625 | 16.481541 |
| `RedCheck сканер уязвимо` | 30.864750 | 30.378500 |
| `RedCheck сканер уязвимос` | 20.641292 | 20.619667 |
| `RedCheck сканер уязвимост` | 28.176042 | 28.003833 |
| `RedCheck сканер уязвимосте` | 18.892333 | 18.895875 |
| `RedCheck сканер уязвимостей` | 21.934333 | 21.936292 |
| `S` | 3.682500 | 3.623333 |
| `Sm` | 0.774167 | 0.777459 |
| `Smo` | 0.398792 | 0.402666 |
| `Smoo` | 0.338542 | 0.339917 |
| `Smoot` | 0.269417 | 0.270500 |
| `Smooth` | 0.268125 | 0.269375 |
| `Smoothw` | 0.270084 | 0.271459 |
| `Smoothwa` | 0.271500 | 0.273083 |
| `Smoothwal` | 0.273083 | 0.274208 |
| `Smoothwall` | 0.277500 | 0.279041 |
| `Smoothwall ` | 0.268625 | 0.270375 |
| `Smoothwall f` | 11.458833 | 11.436250 |
| `Smoothwall fi` | 9.233333 | 9.235375 |
| `Smoothwall fir` | 16.584583 | 15.666292 |
| `Smoothwall fire` | 10.630875 | 10.634083 |
| `Smoothwall firew` | 17.996959 | 17.921000 |
| `Smoothwall firewa` | 11.958541 | 11.961042 |
| `Smoothwall firewal` | 11.376750 | 11.379292 |
| `Smoothwall firewall` | 11.211333 | 11.213375 |
| `ко` | 4.325459 | 4.298125 |
| `кон` | 0.285208 | 0.286833 |
| `конт` | 0.118958 | 0.119375 |
| `конти` | 6.267917 | 6.270459 |
| `контин` | 10.527625 | 10.402917 |
| `контине` | 9.279333 | 9.174417 |
| `континен` | 5.976125 | 5.978708 |
| `континент` | 7.098500 | 7.100333 |
| `континент ` | 5.040458 | 5.042084 |
| `континент v` | 11.135750 | 11.138625 |
| `континент vp` | 19.466417 | 19.323917 |
| `континент vpn` | 11.968083 | 11.970417 |

## Historical cache-hit-only measurement (not F5 evidence)

Everything below records the rejected original submission. Its workspace paths,
validation state and reproduction scripts describe that earlier attempt, not the
current first-use evidence above. The old repeated-query timings remain dated
history and do not establish F5.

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
Startup remained costly and load-sensitive; only repeated-query cache-hit p95 was measured.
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
regressions; that original submission did not modify `suggest.py`, so A2's optimization
equivalence condition was not triggered then. Added HTTP category coverage for `Антив` and included it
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
