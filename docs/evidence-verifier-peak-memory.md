# Retained verifier memory investigation (T-1427)

Status: bounded split-key dictionary implementation authorized in 4542/4543;
historical isolated node and full canonical both passed below;
**native publication remains separately gated**.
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
That diagnostic preceded the reviewed explicit implementation below.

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
canonical error and class-lifetime controls were subsequently added below.

## Frozen explicit implementation and controls

Reviewed source adoption (4542/4543) replaces the rejected cross-row string
pool with `_ShapePool`, created inside each `_read_array`. It admits at most
128 schemas, 24 keys per schema, and 1 MiB of conservatively charged key,
tuple and class metadata (4,096 B per class plus full key object sizes).
Oversized/new schemas fall back to the original ordinary dict. Existing
per-response string reuse, public encoder, streamed digests and all verifier
assertions remain unchanged. No tempfile implementation is adopted.

Explicit source SHA-256:
`4364d5a3d06d8321ba264037afcb6d42049ff7d03cb591cf90af116543712ed9`.
The pool has no backreference cycle and weakrefs prove it dies on success
and errors. Dynamic classes have ordinary Python class cycles, which can
await normal GC; no global reference/cache or forced collection is added.
Returned dicts retain their independently stored values and key layout,
without retaining the shape lookup or its classes as a caller-visible cache.

Exact final-source fresh alternating repeated-shape controls:

| Pair | Baseline RSS B | Candidate RSS B | Baseline CPU/wall s | Candidate CPU/wall s |
| --- | --- | --- | --- | --- |
| 0 | 202375168 | 178323456 | 2.691143/2.691144 | 2.803018/2.803021 |
| 1 | 202620928 | 178569216 | 2.819093/2.832103 | 2.943139/2.943139 |
| 2 | 202506240 | 178585600 | 2.847306/2.847305 | 2.937981/2.937982 |

Median RSS decreases 11.82%, CPU increases 4.22%, wall increases 3.74%.
All produce the identical 40,313,639-byte prefix and expected SHA.
There is no additional temporary disk use in the adopted implementation.

Focused actual-source command:
`.venv/bin/python -m pytest tests/test_evidence_verifier_peak_memory.py tests/test_evidence_verifier_work_reuse.py -q`
gave **91 passed in 0.50 s**; scoped Ruff and `git diff --check` passed.
Controls cover changed-arm manifests/raw/gzip/body/delta/changed-path
tampering between successive calls; all dict/list identities; add/delete/
update/clear/pop/popitem/setdefault/copy/nested mutations; 300 diverse schemas
including >128 admissions and >24 keys; charged key-byte fallback; reserved,
NUL and novel Unicode keys; duplicate JSON keys, scalar/list roots, negative
zero, lone surrogates and existing canonical JSON error controls. Pool weakrefs
are dead across calls and parse errors without invoking GC. Rejected-candidate
identity/preallocation experiments were replaced with final-strategy storage
and semantic controls; no original test was modified, removed or skipped.

`git fetch origin` and `git merge origin/main` reported already up to date
at `84a1054` before freezing. Whole owned diff reviewed; existing original
tests and all archive/manifest bytes remain unchanged in Git.

## Reproduction code

From this checkout, materialize the untouched baseline into the ignored
owned directory using `git show 84a1054:docs/alternative-purchase-terms/review-fix/pack.py`.
Use the extractor below to generate the 16-row gzip there, then run each
probe in fresh alternating `.venv/bin/python` subprocesses. `--previous`
selects retained previous bytes. JSON result validation follows measurement.

## Admitted unchanged historical node

Lead admission 4550/4551 bound one isolated run to clean frozen
`4d2090872a941f1c9ab41368614b73ef86e28da0` on actual R1002. The exact command
was `bash scripts/check.sh tests/test_evidence_gzip_portability.py::test_original_complete_pair_retains_exact_historical_hashes -q`.
The guard source in the appendix has SHA-256
`2485ada3ab865a9f6803cf28e75bb925b8b1cfe1b90ed6ecc906fd07fad80ded`.
At 01:21:42.074376Z its fresh PID-deduplicated runner preflight measured
774,782,976 B, no heavy jobs, runner root 27403, guard 88786.

**Exit 0: Ruff and 1 unchanged historical test passed in 151.46 s**.
The test reconstructed 466 complete responses in both arms, then independently
encoded and checked the unchanged historical raw and gzip hashes above.
Start 2026-11-27T01:21:42.074806Z; terminal 01:24:15.424650Z;
external elapsed 153.350284 s. Exact 7e9 job/8e9 runner-union guards did not
fire. Sampled maxima were 4,584,243,200 B job and 5,282,267,136 B union.

Configured polling was 0.5 s with 278 snapshots. Actual gaps: min 0.535159,
median 0.544327, p95 0.546211, p99 0.556763, **max 2.286115 s**. The lone
>1 s gap was elapsed 76.208642→78.494756 s. This scheduling/snapshot deviation
is disclosed; sampled maxima do not prove a continuous memory bound.
No automatic retry followed. Lead was notified in 4561.

All 1,634 tracked file hashes and HEAD were identical before/after. The
identical freeze JSON SHA is
`b744bf53599bab9a934032a98f70523f9c62427a2958ad31e78a05206fc11f08`;
canonical sorted freeze aggregate is
`2db8aaed703961ddab82b153cfd5ff60e204425ae0c09c757a0f111e6b5a850a`.
Cleanup 01:24:15.460021Z showed no remaining job PIDs 88790/88792/88796/88798
or process-group 88790. A separate complete numeric ps readback after terminal
also found those PIDs, descendants, groups and guard 88786 absent.

Ignored evidence under `data/evidence-verifier-peak-memory/isolated/`:

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| check.log | 129 | `9543f07aa0165e25ef7e3cef5692b618e8396d609924e0aa5e711007cc480834` |
| memory.jsonl | 65733 | `311112fa97dfb061a92ee6e476b035fca73182fc9b9506fc40dd896cfdc826bf` |
| result.json | 7243 | `f44fb5636f9271b1d569ed315cfa583210a6199939085f6d70caa83fad58a3b4` |
| cleanup.json | 158 | `098fbac4c95a00e12971c9113efb593fb5c6a09cb401ad4bc5308cfdef02861d` |
| preflight.json | 1670 | `9fd18b6213b66f0a922e4f531da2a41708d9c353197c0504acf084470f76ba82` |
| frozen-before.json / frozen-after.json | 204508 each | `b744bf53599bab9a934032a98f70523f9c62427a2958ad31e78a05206fc11f08` |

Full canonical and publication require separate admission. No full run or
submission had started at that isolated checkpoint; the full result follows.

## Admitted unfiltered canonical check

Formal admission 4563/4564 bound one author check to clean
`99953f7a4acde18b3c60d9bd42bf04d119a3c31d`, which differs from the isolated
head only in this evidence document. Pack/test/guard pins remained identical.
Fresh actual R1002 preflight at 01:26:06.821414Z found no heavy job and
779,288,576 B PID-deduplicated runner RSS. Guard PID 89517; check PGID 89521;
uv 89526; pytest 89527. The command was unfiltered `bash scripts/check.sh`.

**Ruff and all 5,269 tests passed, exit 0**, with one existing Starlette
TestClient deprecation warning. Pytest took 574.80 s; the complete monitored
command took 586.392848 s (2026-11-27T01:26:06.821844Z→01:35:53.215491Z).
The unchanged historical node passed within the full suite as well as isolated.
The exact 7e9 job / 8e9 runner-union guards did not fire. Sampled maxima:
job **5,634,949,120 B**, runner union **6,338,969,600 B**. These are this
frozen run's results, not an attribution of T1367's earlier stop.

Configured polling: 0.5 s; 1,069 snapshots. Actual gap distribution: min
0.533691 s, median 0.544615 s, p95 0.551699 s, p99 0.590376 s, maximum
**3.287003 s**. Exactly one gap exceeded 1 s: elapsed
411.376561→414.663563 s. The scheduling deviation was reported to the lead
in 4577; sampled maxima do not establish a continuous bound. No automatic
rerun followed either completed check.

All 1,634 tracked file hashes and HEAD were equal before/after. Freeze JSON
SHA-256: `4aeeb2a06fe6b098b008bfa64d4711e2fcbab1663aa82f58bd8ad3dd57eef3fb`;
sorted canonical freeze aggregate:
`e3ce8280dd1ce07bed8559a117a5c995b2f24bdaafc14ce372342dfdd3226155`.
Guard cleanup at 01:35:53.247790Z found no remaining sampled job PID,
descendant or process group. Independent complete numeric ps afterwards
also found every sampled PID, descendant, job group and guard 89517 absent.
The ignored `cleanup-final.json` records the complete sampled PID list and
an empty remaining set. Original tests, archives, manifests, hashes and
custody files remain byte-identical; only the three owned files changed.

Ignored canonical evidence files:

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| check.log | 16799 | `875e4693cb99112740e0af70f0c1ac52a33fcdb180cb9aafc8ec33a79beceb28` |
| memory.jsonl | 256104 | `836c9c1b310055fba72754c57cb099e3383b28cbf4ecba625541e30d11660f38` |
| result.json | 27904 | `ca7db7232c231c7332366433779c48c0d3e02cd7524746cd8c5b7f454287f6b7` |
| cleanup.json | 2072 | `6249a4ecdffdd368383b9a1e35c288c017a1b229e8f81425a3dbad33da589886` |
| preflight.json | 1567 | `a9726d86c09138461b4b9a8325aef5c4a1f9ed7747e312ecb1576b9e7a5240ec` |
| frozen-before.json / frozen-after.json | 204508 each | `4aeeb2a06fe6b098b008bfa64d4711e2fcbab1663aa82f58bd8ad3dd57eef3fb` |

The final update is documentation only. Native submission/publication remains
on hold until separate admission; no install, extra full check or manual push
was performed.

Additional rejected-candidate fresh-process RSS rows, retained durably:

| Candidate | Baseline RSS B (all runs) | Candidate RSS B (all runs) |
| --- | --- | --- |
| 16 MiB string pool, parse | 164904960, 164823040, 164855808, 164904960, 164855808 | 166313984, 166363136, 166412288, 166379520, 166395904 |
| Exact encoder preallocation, previous retained | 220938240, 221134848, 220856320 | 249135104, 249004032, 249249792 |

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

### shape_pool.py

```python
"""Bounded source prototype, not installed into the historical verifier yet."""
import sys
from pathlib import Path


class _ShapePool:
    """Own at most a bounded set of key layouts during one array read."""

    def __init__(self, max_schemas=128, max_keys=24, max_bytes=1024 * 1024):
        self.shapes = {}
        self.bytes = 0
        self.max_schemas = max_schemas
        self.max_keys = max_keys
        self.max_bytes = max_bytes

    def compact(self, container):
        if not container or len(container) > self.max_keys:
            return container
        keys = tuple(container)
        shape = self.shapes.get(keys)
        if shape is None:
            if len(self.shapes) >= self.max_schemas:
                return container
            # Charge existing key references conservatively as complete Unicode
            # objects, plus tuple and class/metadata allowance. Entry/key limits
            # bound metadata even when an input has mostly novel schemas.
            cost = sys.getsizeof(keys) + sum(sys.getsizeof(k) for k in keys) + 4096
            if self.bytes + cost > self.max_bytes:
                return container
            shape = self.shapes[keys] = type("ResponseFields", (), {})
            self.bytes += cost
        # This is an ordinary dict with its own values, not a proxy/subclass.
        compact = shape().__dict__
        for key, value in container.items():
            compact[key] = value
        return compact


def make_candidate():
    import inspect
    here = Path(__file__).parent
    source = (here / 'baseline.py').read_text()
    source = source.replace('import shutil', 'import shutil\nimport sys')
    source = source.replace('def _decode_response(element):',
                            inspect.getsource(_ShapePool) + '\n\ndef _decode_response(element, shapes):')
    source = source.replace('    responses, parts = [], []',
                            '    shapes = _ShapePool()\n    responses, parts = [], []')
    source = source.replace('_decode_response(element))', '_decode_response(element, shapes))')
    source = source.replace('        return container',
                            '        return shapes.compact(container) if isinstance(container, dict) else container')
    # Restrict the replacement to the decoder: the helper's own fallbacks must
    # return the original ordinary dict without referring to the decoder hook.
    prefix, suffix = source.split('def _decode_response(element, shapes):', 1)
    prefix = prefix.replace('        return shapes.compact(container) if isinstance(container, dict) else container',
                            '        return container')
    source = prefix + 'def _decode_response(element, shapes):' + suffix
    (here / 'candidate.py').write_text(source)
    return source


if __name__ == '__main__':
    make_candidate()
```

### final-probe.py

```python
"""Same-interpreter fresh-process comparison against untouched baseline."""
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
module = here / 'baseline.py' if mode == 'baseline' else Path(
    'docs/alternative-purchase-terms/review-fix/pack.py')
pack = runpy.run_path(str(module))
trace = '--trace' in sys.argv
if trace:
    tracemalloc.start()
cpu, wall = time.process_time(), time.perf_counter()
rows = pack['read_responses'](here / 'four-rows.json.gz')
previous = pack['encode'](rows) if '--previous' in sys.argv else None
raw = pack['encode'](rows) if '--previous' in sys.argv else None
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
                     source_sha256=hashlib.sha256(module.read_bytes()).hexdigest(),
                     raw_sha256=hashlib.sha256(expected).hexdigest())))
```

### guard.py

```python
"""Run one explicitly admitted command, freezing tracked inputs and guarding RSS."""
import datetime
import hashlib
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

label = sys.argv[1]
command = sys.argv[2:]
out = Path(__file__).parent / label
out.mkdir()
def write(name, value):
    (out / name).write_text(json.dumps(value, indent=2) + '\n')
def now():
    return datetime.datetime.now(datetime.UTC).isoformat()
def frozen():
    names = subprocess.check_output(['git', 'ls-files', '-z']).split(b'\0')
    hashes = {os.fsdecode(name): hashlib.sha256(Path(os.fsdecode(name)).read_bytes()).hexdigest()
              for name in names if name}
    return {'head': subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip(),
            'hashes': hashes}
def snapshot():
    raw = subprocess.check_output(['ps', '-axo', 'pid=,ppid=,pgid=,rss=,command='], text=True)
    rows = {}
    for line in raw.splitlines():
        fields = line.split(None, 4)
        if len(fields) == 5:
            pid, ppid, pgid, rss = map(int, fields[:4])
            rows[pid] = {'ppid': ppid, 'pgid': pgid, 'rss': rss * 1024, 'command': fields[4]}
    return rows
def descendants(rows, roots):
    found = set(roots) & rows.keys()
    while True:
        added = {pid for pid, row in rows.items() if row['ppid'] in found} - found
        if not added:
            return found
        found |= added
def runner_roots(rows):
    return {pid for pid, row in rows.items() if 'agflow runner start' in row['command']}

before = frozen()
write('frozen-before.json', before)
initial = snapshot()
roots = runner_roots(initial)
assert roots, 'physical runner root not found'
scope = descendants(initial, roots)
heavy = {pid: initial[pid] for pid in scope if pid != os.getpid() and any(s in initial[pid]['command'] for s in
         ('/pytest', '-m pytest', 'bash scripts/check.sh', 'search.eval', 'search.bench'))}
idle = sum(initial[pid]['rss'] for pid in scope)
write('preflight.json', {'time': now(), 'runner_roots': sorted(roots), 'idle_rss': idle,
                         'heavy': heavy, 'scope': {pid: initial[pid] for pid in scope}})
assert not heavy and idle <= 2_000_000_000, 'preflight admission condition failed'
started = now()
start = time.monotonic()
log = (out / 'check.log').open('wb')
job = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
seen = {job.pid}
samples, reason = [], None
with (out / 'memory.jsonl').open('w') as trace:
    while True:
        rows = snapshot()
        job_pids = descendants(rows, {job.pid}) | {
            pid for pid, row in rows.items() if row['pgid'] == job.pid}
        seen |= job_pids
        union = descendants(rows, roots | runner_roots(rows)) | job_pids
        record = {'time': now(), 'elapsed': time.monotonic() - start,
                  'job': sum(rows[pid]['rss'] for pid in job_pids),
                  'union': sum(rows[pid]['rss'] for pid in union),
                  'job_pids': sorted(job_pids), 'union_pids': sorted(union)}
        samples.append(record)
        trace.write(json.dumps(record) + '\n')
        trace.flush()
        if record['job'] > 7_000_000_000 or record['union'] > 8_000_000_000:
            reason = 'job RSS' if record['job'] > 7_000_000_000 else 'runner union RSS'
            os.killpg(job.pid, signal.SIGTERM)
            break
        if job.poll() is not None:
            break
        time.sleep(0.5)
try:
    code = job.wait(timeout=10)
except subprocess.TimeoutExpired:
    os.killpg(job.pid, signal.SIGKILL)
    code = job.wait()
log.close()
after = frozen()
write('frozen-after.json', after)
gaps = [b['elapsed'] - a['elapsed'] for a, b in zip(samples, samples[1:])]
result = {'started': started, 'finished': now(), 'command': command, 'exit_code': code,
          'guard_reason': reason, 'period': 0.5, 'samples': len(samples),
          'max_gap': max(gaps, default=0), 'gaps': gaps,
          'elapsed': time.monotonic() - start, 'job_pgid': job.pid,
          'sampled_job_peak': max(s['job'] for s in samples),
          'sampled_union_peak': max(s['union'] for s in samples),
          'frozen_equal': before == after, 'seen_job_pids': sorted(seen)}
write('result.json', result)
print(json.dumps({key: value for key, value in result.items() if key != 'gaps'}), flush=True)
rows = snapshot()
remaining = descendants(rows, seen) | {pid for pid, row in rows.items() if row['pgid'] == job.pid}
write('cleanup.json', {'time': now(), 'remaining': {pid: rows[pid] for pid in remaining},
                       'seen_job_pids': sorted(seen), 'job_pgid': job.pid})
assert not remaining, 'job descendants remain; no automatic restart permitted'
assert before == after, 'tracked inputs or HEAD changed'
raise SystemExit(0 if code == 0 and reason is None else 75)
```
