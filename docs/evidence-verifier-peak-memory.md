# Retained verifier memory investigation (T-1427)

Status: bounded investigation, **no historical-node or full-suite admission/pass**.
Actual runner: `10.211.59.139-vpn.dhcp.yndx.net` (R1002). Interpreter:
CPython 3.14.7, Clang 21.0.0, existing `.venv/bin/python`; no dependency,
environment, runner, original test, archive, manifest, or catalogue changes.

The previous T1367 check at frozen `64340dc` stopped after 276.651 s at
sampled job RSS 7,294,484,480 B (>7e9), runner union 7,923,253,248 B (<8e9).
Its 0.5 s configured monitor observed a maximum 0.597446 s snapshot gap;
all 1,634 tracked hashes and HEAD were unchanged, and cleanup was confirmed
in messages 4494/4498. This does not establish a cause in T1367's redaction.
T1323's earlier CPython 3.12 measurements and successful historical/full
checks are historical controls, not results for the current interpreter/tree.

## Independent genuine input and measurement boundary

Untouched baseline: `84a1054:docs/alternative-purchase-terms/review-fix/pack.py`,
SHA-256 `1d24da323303305b98f5af89c5392763fcb3b969814d565e8a89c24f9a0adcca`.
Independently checked original gzip SHA-256:
`c004c14ecbf3a7c6641f0323ff09998e80c9d8c7f7af7efa8386cc153d3ab6b1`.
The original historical expected raw SHA remains
`d15303486c7c0363a7b37e5958988c57f816ab9a937854b14b45a3cc93c70f54`.

A separate stdlib JSONDecoder extracts genuine consecutive indices 0–15;
there are 16 distinct query strings, not repetitions of one response. The
canonical prefix is 40,313,639 B, SHA-256
`ceb5fe56a08427328d9256822e0b2fcafa31e7a6d92bf4dc9bc46d04df04b6c2`.
Its baseline reachable object graph is 71,721,370 B (<128 MiB target).
The earlier four-row prefix was 7,993,485 B, SHA-256
`ae64945c451e2426a9bd06969afede4bdc966217769d469db83f138f977f9b56`.
Generated input, source copies, and working logs remain ignored.

Each RSS comparison uses fresh alternating subprocesses of the same
interpreter. `resource.getrusage(resource.RUSAGE_SELF).ru_maxrss` reports
process high-water RSS in bytes on this macOS runner, not a polling sample.
CPU uses `time.process_time`, wall uses `time.perf_counter`. No forced GC,
allocator pressure relief, cache clearing, or settings changes were used.
Raw source text is not retained. Parsed rows remain alive throughout;
the repeated shape also retains a previous complete encoded bytes result
while constructing the next. Reference JSON, SHA and equality validation
happen **after** the timed/high-water boundary. The shape prototype times
parse plus both encodes; the encoder alternatives time only the second encode.
Neither this prefix nor a high-water report proves a full-run memory bound.

## Rejected candidates (preserved negative evidence)

Cross-row immutable string pooling reduced the four-row reachable graph
13,807,546→13,593,726 B (1.55%). On 16 distinct rows a 16 MiB/65,536-entry
pool reduced the graph 71,721,370→71,011,993 B, but increased median fresh
parse RSS 164,855,808→166,379,520 B (five alternating pairs). A smaller
1 MiB/4,096-entry pool reduced traced retained allocation
71,720,643→71,262,733 B and traced peak 106,542,766→106,198,798 B,
but fresh RSS was 167,821,312 B. Key-string sharing added little saving
and more CPU. These do not support adopting a cross-row pool.

Exact encoder preallocation counted canonical chunks, then used
`out.seek(size - 1); out.write(b'\0'); out.seek(0)` before a second traversal.
It used no giant zero initializer. On this genuine prefix traced peak fell
44,836,160→41,067,369 B, but repeated-encode RSS increased approximately
220.94→249.14 MB and CPU 0.88→1.75 s. A second traversal also complicates
stateful container-subclass semantics. This candidate was rejected.

One-pass `SpooledTemporaryFile(max_size=1 MiB)` followed by `read(exact_size)`
also preserved bytes but increased RSS. Three alternating pairs:

| Shape | Baseline RSS B (all runs) | Spool RSS B (all runs) |
| --- | --- | --- |
| First encode | 173735936, 173735936, 173686784 | 210894848, 211091456, 211058688 |
| Previous retained | 202915840, 202915840, 204718080 | 251248640, 251478016, 251232256 |

Median repeated CPU/wall was approximately 0.876/0.876→0.888/0.890 s;
each call wrote 40,313,639 temporary disk bytes. Direct unbuffered
`TemporaryFile(buffering=0)` also lost: first RSS 211,140,608 B, repeated
251,494,400 B. No tempfile candidate is integrated. Lower traced allocations
alone would not satisfy A2. The observed RSS difference is not attributed to
a specific allocator mechanism without further evidence.

## Ordinary split-key dictionary prototype

This differs from string-key interning: a fresh instance's exact built-in
`dict` can share CPython's key layout with sibling instances while retaining
independent value storage. The prototype copies each decoded dictionary into
a fresh instance dictionary, only for bounded repeated key schemas; it does
not share parsed mutable containers. Classes and schema lookup are read-local.
The first unbounded-by-key-bytes diagnostic capped 128 schemas and 24 keys.
Production adoption is pending independent source review and a byte bound.

Three fresh alternating pairs (all exact bytes and prefix SHA):

| Shape | Baseline RSS B (all runs) | Prototype RSS B (all runs) | Median CPU s before→after |
| --- | --- | --- | --- |
| Parse only | 169558016, 169476096, 169459712 | 145735680, 145604608, 145620992 | 1.082853→1.186483 |
| Parse + previous retained + next encode | 202145792, 202293248, 202260480 | 178438144, 178470912, 178454528 | 2.777534→2.926466 |

Median repeated RSS decreases 11.77%, CPU increases 5.36%; wall was
2.777533→2.926468 s. This is promising bounded evidence, not a projection
or a successful historical/full check. Disk usage remains zero.

Tiny diagnostic controls passed exact `type(value) is dict`, independent
containers across rows and calls, arbitrary Unicode/reserved/NUL keys,
add/delete/update/clear/nested mutation, and 300 distinct schemas including
>24-key fallback. Further cap, pop/copy, scalar/list-root, duplicate-key,
canonical error and class-lifetime controls are required before adoption.

## Reproduction code

From this checkout, materialize the untouched baseline into the ignored
owned directory using `git show 84a1054:docs/alternative-purchase-terms/review-fix/pack.py`.
Use the extractor below to generate the 16-row gzip there, then run each
probe in fresh alternating `.venv/bin/python` subprocesses. `--previous`
selects retained previous bytes. JSON result validation follows measurement.

### extract.py

```python
import gzip
import hashlib
import json
import sys
from pathlib import Path

root = Path('docs/alternative-purchase-terms/review-fix')
out = Path('data/evidence-verifier-peak-memory')
path = root / 'before.responses.json.gz'
h = hashlib.sha256(path.read_bytes()).hexdigest()
count = int(sys.argv[1]) if len(sys.argv) > 1 else 4
assert h == 'c004c14ecbf3a7c6641f0323ff09998e80c9d8c7f7af7efa8386cc153d3ab6b1'
with gzip.open(path, 'rt') as stream:
    assert stream.read(1) == '['
    text, rows = '', []
    decoder = json.JSONDecoder()
    while len(rows) < count:
        text += stream.read(65536)
        stripped = text.lstrip(' ,\n\r\t')
        try:
            row, end = decoder.raw_decode(stripped)
        except json.JSONDecodeError:
            continue
        rows.append(row)
        text = stripped[end:]
raw = json.dumps(rows, ensure_ascii=False, sort_keys=True, allow_nan=False).encode()
(out / 'four-rows.json.gz').write_bytes(gzip.compress(raw, mtime=0))
(out / 'provenance.json').write_text(json.dumps({
    'source': str(path), 'source_sha256': h, 'indices': list(range(count)),
    'queries': [r['query'] for r in rows], 'raw_bytes': len(raw),
    'raw_sha256': hashlib.sha256(raw).hexdigest(),
}, indent=2))
print((out / 'provenance.json').read_text())
```

### spool-probe.py

```python
"""Compare original contiguous output with a bounded one-pass disk spool."""
import hashlib
import json
import resource
import runpy
import sys
import tempfile
import time
import tracemalloc
from pathlib import Path

here = Path(__file__).parent
pack = runpy.run_path(str(here / 'baseline.py'))
rows = pack['read_responses'](here / 'four-rows.json.gz')
mode = sys.argv[1]
def spooled(value):
    factory = (lambda: tempfile.TemporaryFile(buffering=0)) if mode == 'direct' else (
        lambda: tempfile.SpooledTemporaryFile(max_size=1024 * 1024))
    with factory() as out:
        for chunk in pack['canonical_chunks'](value):
            out.write(chunk)
        size = out.tell()
        out.seek(0)
        return out.read(size)
encoder = pack['encode'] if mode == 'baseline' else spooled
previous = encoder(rows) if '--previous' in sys.argv else None
trace = '--trace' in sys.argv
if trace:
    tracemalloc.start()
cpu, wall = time.process_time(), time.perf_counter()
raw = encoder(rows)
cpu, wall = time.process_time() - cpu, time.perf_counter() - wall
retained, peak = tracemalloc.get_traced_memory() if trace else (None, None)
if trace:
    tracemalloc.stop()
rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
assert raw == json.dumps(rows, ensure_ascii=False, sort_keys=True, allow_nan=False).encode()
assert previous is None or raw == previous
print(json.dumps(dict(mode=mode, previous=previous is not None, traced=trace, cpu=cpu, wall=wall,
                     retained=retained, traced_peak=peak, rss=rss, raw_bytes=len(raw),
                     raw_sha256=hashlib.sha256(raw).hexdigest())))
```

### shape-probe.py

```python
"""Experimental ordinary split-key dictionaries; no production module change."""
import hashlib
import json
import resource
import runpy
import sys
import time
import tracemalloc
from pathlib import Path

here = Path(__file__).parent
mode = sys.argv[1]
source = (here / 'baseline.py').read_text()
if mode == 'shape':
    source = source.replace('def _decode_response(element):',
                            'def _decode_response(element, shapes):')
    source = source.replace('    responses, parts = [], []',
                            '    shapes = {}\n    responses, parts = [], []')
    source = source.replace('_decode_response(element))', '_decode_response(element, shapes))')
    source = source.replace('        return container', '''        if isinstance(container, dict) and 0 < len(container) <= 24:
            keys = tuple(container)
            shape = shapes.get(keys)
            if shape is None and len(shapes) < 128:
                shape = shapes[keys] = type("ResponseFields", (), {})
            if shape is not None:
                compact = shape().__dict__
                for key, value in container.items():
                    compact[key] = value
                return compact
        return container''')
namespace = {'__name__': 'prototype'}
exec(compile(source, str(here / 'baseline.py'), 'exec'), namespace)
trace = '--trace' in sys.argv
if trace:
    tracemalloc.start()
cpu, wall = time.process_time(), time.perf_counter()
rows = namespace['read_responses'](here / 'four-rows.json.gz')
previous = namespace['encode'](rows) if '--previous' in sys.argv else None
raw = namespace['encode'](rows) if '--previous' in sys.argv else None
cpu, wall = time.process_time() - cpu, time.perf_counter() - wall
retained, peak = tracemalloc.get_traced_memory() if trace else (None, None)
if trace:
    tracemalloc.stop()
rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
expected = json.dumps(rows, ensure_ascii=False, sort_keys=True, allow_nan=False).encode()
assert raw is None or raw == previous == expected
assert hashlib.sha256(expected).hexdigest() == json.loads((here / 'provenance.json').read_text())['raw_sha256']
print(json.dumps(dict(mode=mode, previous=previous is not None, traced=trace, cpu=cpu, wall=wall,
                     retained=retained, traced_peak=peak, rss=rss, raw_bytes=len(expected),
                     source_sha256=hashlib.sha256(source.encode()).hexdigest(),
                     raw_sha256=hashlib.sha256(expected).hexdigest())))
```
