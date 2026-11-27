# Long-lived catalogue heap and cyclic GC (T-1603)

The full catalogue is about 2.5 million GC-tracked containers: products, variants,
parameter dictionaries and the warmed suggestion vocabulary. It stays alive as long as the
server runs. Before this change, every generation-2 (full) collection traversed all of it.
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

GC stays enabled with its default thresholds (`gc.get_threshold()` is unchanged;
there is no `gc.disable()`). Objects allocated after startup, including every request's
temporaries, are collected as before. Timers and traces still include every pause.
`tests/test_heap_settle.py` covers all of this.

### Freeing a discarded app (A3)

Two references would otherwise keep a shut-down app and its whole catalogue alive:

1. **Freezing.** The app is a reference cycle (app → router → routes → endpoints). The
   cycle detector never examines frozen objects, so the cycle could never be collected.
   `release_long_lived()` at shutdown fixes this.
2. **FastAPI's own caches.** This was present before T-1603, with or without freezing.
   FastAPI 0.165 keeps module-level `lru_cache(maxsize=4096)` classifiers keyed by endpoint
   callables (`fastapi.dependencies.models._is_*_callable_cached`). The endpoints were
   closures over `app`, so every app ever created stayed reachable from a module global.
   Endpoints now read state through `request.app.state` and close over only paths and
   helpers. The cache can keep a few small functions, never an app or a catalogue.

Also, `search.suggest`'s module cache (up to 4 snapshots) retained the products list;
the shutdown `clear_cache()` covers that.

`test_a3_two_lifespans_free_app_and_snapshot_in_a_subprocess` runs two complete
`create_app` + `TestClient` lifespans in a fresh interpreter. After each shutdown,
`gc.collect()` leaves both `weakref(app)` and the weakrefs to every product and variant of
the served snapshot dead. The freeze count returns to the interpreter's own baseline: a
fresh CPython 3.12.11 already has 375 objects in the permanent generation, and a collection
puts them back after `gc.unfreeze()`. The pytest process's own GC state is unchanged. The control test reruns the
probe without the release, and then without the suggestion-cache clear. Both runs detect
the retention: all 2,611 fixture product/variant objects stay alive, and the app too
without the release.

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
| Code | `87f4c04` (knowledge tree `debbcbae`), CPython 3.12.11, macOS runner with 12 cores |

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

### Results (30 calls each, 2026-11-27 16:53–16:58 MSK)

The shared runner was heavily oversubscribed: 1-minute load average 37–48 on 12 cores
during both runs. Wall time therefore includes long waits for a core. CPU time does not,
so it is the comparable measure here.

| per call | before p50 | before p95 | before max | after p50 | after p95 | after max |
|---|---:|---:|---:|---:|---:|---:|
| CPU ms | 2,407 | 2,748 | 2,839 | **2,026** | **2,135** | **2,154** |
| wall ms | 3,607 | 6,260 | 7,216 | 3,692 | 4,816 | 9,771 |

GC pauses from `gc.callbacks`, totals over the 30 calls:

| generation | before: count | wall ms | CPU ms | max CPU ms | after: count | wall ms | CPU ms | max CPU ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 26,753 | 1,614 | 811 | 2.0 | 26,903 | 1,345 | 758 | 0.6 |
| 1 | 2,432 | 3,214 | 1,656 | 4.8 | 2,445 | 2,860 | 1,647 | 4.5 |
| 2 | 17 | 28,271 | 16,311 | **1,107** | 199 | 31,993 | 13,622 | **140** |
| all | | 33,099 | **18,778** | | | 36,197 | **16,027** | |

- **Gen2 spikes removed.** Before, a full collection took about 1 s of CPU (at most
  1.1 s), roughly every other call; on this host each affected call paused 1.2–2.9 s wall. Per-call CPU was bimodal: 1.4–1.7 s
  without a full collection and 2.3–2.8 s with one. After settling, the largest full
  collection takes 140 ms of CPU, and per-call CPU is flat at 1.64–2.15 s. Max per-call CPU
  fell 24% (2,839 → 2,154 ms) and p95 fell 22%.
- **Total GC CPU reduced** by 15%: 18.8 → 16.0 s over 30 calls, 626 → 534 ms per call.
- **Wall time on this host.** Wall p95 fell from 6.3 to 4.8 s. The after-run's wall max
  of 9.8 s came from one full collection that took 7,276 ms wall but at most 140 ms
  CPU, so the thread was waiting for a core, not collecting. No full collection in that
  run used more than 140 ms of CPU.

### Why gen2 still runs often: CPython 3.12's heuristic

A separate 12-call census (`len(gc.get_objects(2))` at each gen2 start; same data, load
around 37) shows the mechanism:

| | gen2 per call | objects traversed per gen2 | CPU per gen2 |
|---|---:|---:|---:|
| before | ≈0.6 | 2.56–2.75 M | 0.97–1.21 s |
| after | ≈6–7 | 41–274 k | 25–141 ms |

CPython 3.12 runs a full collection only when the objects promoted since the last one
exceed a quarter of the oldest generation's size at that collection
(`long_lived_pending > long_lived_total / 4`). Frozen objects are not counted. After
settling, that size is just the unfrozen heap, so a full collection becomes cheap but
frequent. During each call the unfrozen heap grows from about 45,000 to about 270,000
tracked objects, because `rank.search` builds a card, score components, a status and a
sorted variant list for every one of the 12,538 products and keeps them until it returns.
Those containers survive the young generations and set the gen2 cadence.

### Remaining floor and the 1.5 s wall target: T-1631

Without any full collection, a call still costs 1.4–1.7 s of CPU on this host, which is
above 1.5 s before any waiting for a core. That floor and the remaining GC work both come
from `rank.search`'s per-product card building, and reducing them is **T-1631**
(`src/search/rank.py`: build cards only for the top candidates, byte-identical output).
The `< 1.5 s` max-wall target moved to T-1631. Re-measure with the commands above after it
lands: fewer live temporaries mean fewer and smaller full collections in the settled heap.
