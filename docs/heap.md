# Long-lived catalogue heap and cyclic GC (T-1603)

With the full feed loaded, the process holds about 2.5 million GC-tracked objects. That is
the frozen count measured below, mostly products, variants, parameter dictionaries and the
warmed suggestion vocabulary, and they stay alive as long as the server runs. Before this
change, every generation-2 (full) collection traversed all of them.
An agent `search_catalog` call whose allocations triggered one stalled for
1.5–5.6 s (T-1576, #6218, #6230).

## What the server does

`src/search/heap.py`:

- `settle_long_lived()` runs `gc.collect()`, then `gc.freeze()`. Collecting first
  keeps existing garbage out of the permanent generation. Frozen objects stay alive and
  reference counted; only the cycle detector skips them. It returns the frozen count.
- `release_long_lived()` undoes one settle. The last release calls `gc.unfreeze()`,
  which moves the frozen objects back to the oldest generation. Calls are counted, so
  while another settled app is still serving, its objects stay frozen.
- `gc_pauses()` records `(generation, wall ms, thread CPU ms)` for each collection through
  `gc.callbacks`. It only observes collections.
- `python -m search.heap --index DIR [--no-settle]` is the measurement below.

`src/search/api.py` lifespan: after the snapshot is loaded and the suggestion
vocabulary is warmed (`suggest("а", …)`), it calls `settle_long_lived()` once and then
serves. At shutdown it calls `release_long_lived()` and `search.suggest.clear_cache()`.
The suggestion cache holds a reference to its snapshot, and this snapshot is being
discarded; any other live snapshot rebuilds its vocabulary lazily.

Settling costs one full collection at startup. On the full feed it took 1,028 ms of CPU
and 1,647 ms wall at a load average of 25 (`settle_ms` in the measurement report). Every
test lifespan pays it too: in eight API test files run serially, 153 lifespans spent 8.7 s
settling, 57 ms each on average, out of the 50 s those files took.

GC stays enabled with its default thresholds (`gc.get_threshold()` is unchanged;
there is no `gc.disable()`). Objects allocated after startup, including every request's
temporaries, are collected as before. Timers and traces still include every pause.
`tests/test_heap_settle.py` covers all of this.

### Freeing a discarded app (A3)

Three references would otherwise keep a shut-down app and its whole catalogue alive:

1. **Freezing.** The app is a reference cycle (app → router → routes → endpoints). The
   cycle detector never examines frozen objects, so the cycle could never be collected.
   `release_long_lived()` at shutdown fixes this.
2. **FastAPI's own caches.** This was present before T-1603, with or without freezing.
   FastAPI 0.165 keeps module-level `lru_cache(maxsize=4096)` classifiers keyed by endpoint
   callables (`fastapi.dependencies.models._is_*_callable_cached`). The endpoints were
   closures over `app`, so every app ever created stayed reachable from a module global.
   Endpoints now read state through `request.app.state` and close over only paths and
   helpers. The cache can keep a few small functions, never an app or a catalogue.
3. **The suggestion cache.** `search.suggest` keeps up to 4 snapshots' vocabularies, and
   each holds its products list. The shutdown `clear_cache()` drops them.

`test_a3_two_lifespans_free_app_and_snapshot_in_a_subprocess` runs two complete
`create_app` + `TestClient` lifespans in a fresh interpreter. After each shutdown,
`gc.collect()` leaves both `weakref(app)` and the weakrefs to every product and variant of
the served snapshot dead. The freeze count returns to the interpreter's own baseline: a
fresh CPython 3.12.11 already has 375 objects in the permanent generation, and a
collection puts them back after `gc.unfreeze()`. The pytest process's own GC state is
unchanged. A control test reruns the probe twice, first without the release and then
without the suggestion-cache clear. Both runs detect the retention: all 2,611 fixture
product and variant objects stay alive, and without the release the app does too.

## Full-feed measurement (A1)

### Data and code

| | |
|---|---|
| Feed | `scripts/fetch_data.sh data/full-feed-t1603/feed.xml`, 2026-11-27, organizer Google Drive URL from SPEC §1.1; validated 12,538 products / 136,040 SKUs; catalogue date 2026-11-25 14:12 |
| Feed SHA-256 | `27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148`, equal to the independently recorded value in `docs/data-handoff.md` and `docs/qa/2026-11-26-1225/full-build-observations.json` |
| Index | `python -m search.build data/full-feed-t1603/feed.xml --output data/full-feed-t1603/index`, generation `.index-gj03lk11` (built locally from the verified feed; no other worker's files) |
| `products.json` | `e586e9ed239698225a0d730032a5afd7b0d995e1406eccd6bf5ccd9514d202b8` |
| `search.sqlite3` | `ee5f85b60e3ad0f9653f1417112dc3541da61a3fda2230412d21b436e640c29c` |
| `metadata.json` | `a39d1ab55679c51bfd62e5ce5db549aa2a3a84f660581356106cb976dd8a5a44` |
| Code | `837e7ee`: this branch with `origin/main` `5788f9c` merged, including T-1576's `search_catalog` changes (knowledge tree `debbcbae`). CPython 3.12.11 on a macOS runner with 12 cores |

The data stays under ignored `data/` and is not committed.

### Commands

Run each state in its own process: load, 3 warm calls, then 30 consecutive measured
`CatalogTools.search_catalog("антивирус кроме Kaspersky", {"vendors_exclude": ["Kaspersky"]})`
calls. Wall latency is the tool trace's own `latency_ms`; CPU is the calling thread's
`time.thread_time()`.

```bash
uv run --offline --no-sync python -m search.heap --index data/full-feed-t1603/.index-gj03lk11 --no-settle
uv run --offline --no-sync python -m search.heap --index data/full-feed-t1603/.index-gj03lk11
```

### Results (30 calls each, 2026-11-27 17:01–17:03 MSK)

The runner is shared. Its 1-minute load average on 12 cores fell from 35 to 25 during the
before-run and from 23 to 17 during the after-run. Wall time includes any wait for a core;
the calling thread's CPU time does not, so CPU is the comparable measure.

| per call | before p50 | before p95 | before max | after p50 | after p95 | after max |
|---|---:|---:|---:|---:|---:|---:|
| CPU ms | 1,718 | 2,156 | 2,161 | **1,266** | **1,499** | **1,527** |
| wall ms | 1,764 | 2,440 | 2,640 | **1,275** | **1,505** | **1,541** |

GC pauses from `gc.callbacks`, totals over the 30 calls:

| generation | before: count | wall ms | CPU ms | max CPU ms | after: count | wall ms | CPU ms | max CPU ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 28,527 | 820 | 713 | 1.4 | 28,674 | 543 | 529 | 0.8 |
| 1 | 2,594 | 1,676 | 1,524 | 4.6 | 2,606 | 1,290 | 1,265 | 4.5 |
| 2 | 17 | 17,025 | 15,273 | **1,058** | 208 | 12,436 | 12,255 | **132** |
| all | | 19,521 | **17,510** | | | 14,268 | **14,049** | |

- **Gen2 spikes removed.** Before settling, a full collection cost up to 1,058 ms of CPU
  (1,301 ms wall) and ran on 17 of the 30 calls. Per-call CPU was bimodal: 0.85–1.18 s
  without a full collection and 1.69–2.16 s with one. After settling, no full collection
  costs more than 132 ms. Per-call CPU is 1.09–1.53 s; only the first call was lower, at
  0.88 s. Per-call CPU p50 fell 26%, p95 30% and max 29%. Wall time followed:
  p95 2,440 → 1,505 ms and max 2,640 → 1,541 ms.
- **Total GC CPU reduced by 20%**: 17.5 → 14.0 s over 30 calls, or 584 → 468 ms per call.
- **The trade-off.** Calls that used to escape a full collection now pay for six or seven
  small ones, roughly 0.4 s of CPU per call. The section below explains why. The
  1.5 s wall target was missed by 41 ms in this run, under a load average of 17–23.

An earlier pair of runs used the pre-merge code `87f4c04`, before T-1576, under a heavier
load average of 37–48 (16:53–16:58). It showed the same pattern:

| per call | before p50 | before p95 | before max | after p50 | after p95 | after max |
|---|---:|---:|---:|---:|---:|---:|
| CPU ms | 2,407 | 2,748 | 2,839 | 2,026 | 2,135 | 2,154 |
| wall ms | 3,607 | 6,260 | 7,216 | 3,692 | 4,816 | 9,771 |

In that pair, gen2 ran 17 → 199 times, with max CPU per gen2 1,107 → 140 ms and total GC
CPU 18.8 → 16.0 s (−15%). Its after-run wall max of 9.8 s came from one full collection
that took 7,276 ms wall but used at most 140 ms of CPU, so the thread was waiting for a
core, not collecting.

### Why gen2 still runs often: CPython 3.12's heuristic

A separate 12-call census (code `837e7ee`, same data, load average 10–14) records the
oldest generation's size, `len(gc.get_objects(2))`, as each full collection starts. It
shows the mechanism:

| | gen2 per call | gen2 size at start | CPU per gen2 | call CPU |
|---|---:|---:|---:|---:|
| before | 0.58 | 2.53–2.78 M | 599–637 ms | 0.60–0.68 s, or 1.30–1.40 s with a gen2 |
| after | 6.33 | 3–283 k | 0–80 ms | 0.89–1.15 s (first call 0.67 s) |

Total GC CPU in the census fell 13%, from 4,686 to 4,062 ms. At this lower load, the
average call cost stays about the same, while the slowest call fell from 1.40 to 1.15 s.
Call CPU here includes the census's own `get_objects` listing. To reproduce it, run this
with `uv run --offline --no-sync python - before|after`:

```python
import gc, sys
from time import thread_time
from search import heap, project_path
from search.agent.tools import CatalogTools
from search.build import load_products

index = project_path("data/full-feed-t1603/.index-gj03lk11")
tools = CatalogTools(load_products(index), index, project_path("knowledge"))
call = lambda: tools.search_catalog("антивирус кроме Kaspersky", {"vendors_exclude": ["Kaspersky"]})
for _ in range(3):
    call()
if sys.argv[1] == "after":
    heap.settle_long_lived()
full, started = [], {}
def census(phase, info):
    if info["generation"] == 2 and phase == "start":
        started.update(size=len(gc.get_objects(2)), cpu=thread_time())
    elif info["generation"] == 2:
        full.append((started["size"], (thread_time() - started["cpu"]) * 1000))
gc.callbacks.append(census)
for _ in range(12):
    call()
print(len(full) / 12, min(full), max(full))
```

CPython 3.12 runs a full collection only when the objects promoted since the last one
exceed a quarter of the oldest generation's size at that collection
(`long_lived_pending > long_lived_total / 4`). Frozen objects are not counted. After
settling, that size is just the unfrozen heap, so a full collection becomes cheap but
frequent. During each call the unfrozen heap grows to about 280,000 tracked objects,
because `rank.search` builds a card, score components, a status and a sorted variant list
for every eligible product (about 12,500 here) and keeps them until it returns. Those
containers survive the young generations and set the gen2 cadence.

### Remaining floor and the 1.5 s wall target: T-1631

Even without a full collection, a call costs 0.6–1.2 s of CPU, depending on host load.
Most of the remaining GC work comes from the same place as that floor: `rank.search`'s
per-product card building. Reducing both is **T-1631** (`src/search/rank.py`: build cards
only for the top candidates, with byte-identical output). The `< 1.5 s` max-wall target
moved to T-1631. Re-measure with the commands above once it lands: fewer live temporaries
mean fewer and smaller full collections in the settled heap.
