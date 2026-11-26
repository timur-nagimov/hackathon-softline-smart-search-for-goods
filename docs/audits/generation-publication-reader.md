# Completed-generation reader audit (T-1248)

Scope: SPEC F1/F3/AC-13, successful index publication and failed staging with
concurrent readers. This is a small fixture audit, not full-catalogue measurement
or a claim about persistence after power loss. Production files are outside this
task's ownership.

## Reproduce

Run from the checkout:

```bash
uv run --offline --no-sync pytest -q tests/test_generation_publication_reader_audit.py
uv run --offline --no-sync ruff check tests/test_generation_publication_reader_audit.py
```

## Historical finding: HTTP readers mixed generations

`test_a1_loaded_http_snapshot_survives_successful_publication` failed on the
pre-fix implementation audited in commits `d603fd7` and `5b756aa`:
build an old generation, enter `TestClient(create_app(index_dir=output))`, search
for `Adobe InCopy`, publish a different real-offer subset to the same output,
and repeat the request. The app keeps product `group:556`, SKU `504`, but its
positive FTS score becomes zero because it opens the new generation's SQLite
database. The old generation's three canonical artifact hashes remain unchanged.
Thus writer atomicity alone does not give the app a coherent immutable snapshot.
The test now coordinates concurrent requests at the publication boundary.
`test_a1_http_startup_straddles_publication` independently failed when an app
startup pauses immediately after loading old JSON, the new generation publishes,
and startup resumes. A separate fresh app started after publication returns only
new SKUs, while the paused app returns old SKUs with new FTS evidence. This
distinguishes lifetime pinning from a fix that resolves SQLite only after loading
JSON. Both regressions are active, without skips or expected-failure markers.

Reported to the lead in message #2386; minimal regression commit `d603fd7` was
sent to production-fix task T-1252 in message #2393. The reviewed T-1252 fix
was merged into main as `c90c17b` and integrated here as `fe80a05`. It resolves
the completed generation before JSON loading and retains that parent for FTS.
Both original regressions now pass unchanged. No production files or existing
tests were changed by this audit.

## Source provenance

The source is the committed `tests/fixtures/feed_sample.xml`, verified against
`tests/fixtures/feed_provenance.json` before selection. Old and new scenarios
retain the first offers of respectively the first four and last five distinct
product keys, preserving source order, all categories, and offer values. Labels
and subsets are synthetic test scenarios; SKU rows are source-derived, not
invented products or customer activity.

The original supplied feed hash is recorded by fixture provenance as
`27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148`;
this audit uses only the committed fixture, not a full-feed copy. Subset creation
uses stdlib ElementTree UTF-8 serialization with XML declaration and retains
all 337 source fixture categories. Labels are filenames, never changes to data.

| Input | Bytes | SHA-256 |
| --- | ---: | --- |
| `tests/fixtures/feed_sample.xml` | 4213999 | `33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678` |
| Generated `old-source.xml` | 36052 | `2635d170f2586ce10fa46852e4b5946f5e1ab6e32dd2659432fd6386ca2f0903` |
| Generated `new-source.xml` | 34388 | `d1fd71d8b92277e08ab53e9a2f96042ccf8e7e5cfc1dc59f5fd751a5ca35a491` |

Old SKUs: `504`, `324027`, `324029`, `525822` (four software families).
New SKUs: `205812`, `218953`, `330017`, `348527`, `539626` (five hardware products).
The two sets are disjoint. The default indexed alias source
`knowledge/aliases.yaml` had SHA-256
`9ccb3701532c0864ff9ec465b3b7dcc0a46d486f950a27012579b3e8ba11dfbf`.
No external pages or network acquisition are needed for the audit.

## Deterministic schedules and oracle

All builds call public `build_index`; readers call public `load_products` and
`search`, or HTTP `/search` through a lifespan-managed `TestClient`. There is no
listening server. Only the test monkeypatches the writer's `os.replace` call
whose destination is this test's `.current`. Every other replacement delegates
unchanged. The wrapper locates staging relative to the symlink's final location,
because the prepared pointer may be dangling before replacement.

The writer stops after all three staged artifacts exist, before pointer swap.
Three readers start together at a barrier and finish against old artifacts.
The writer then performs the real atomic replacement and stops again before
`build_index` returns. Three fresh readers must see the complete new generation;
three readers of a previously pinned generation must still see the old one.
After builder return, three more fresh readers must see the new generation.
The loaded HTTP app has its own concurrent cohorts before and after replacement.
Startup straddling pauses the real API loader after it has read JSON and releases
it only after publication. Events order the boundary; barriers order reader
cohorts. Fifteen-second timeouts detect deadlocks, never determine which
generation is expected. All release gates open in `finally` blocks and every
worker future is joined.

The oracle compares full Product/Variant values to the parsed unchanged source
subset, source hash/byte count, product/variant counts, and exact SQLite row
identity/name/vendor/category/description. It checks SQLite integrity and FTS
MATCH membership for every source product, and compares complete public search
responses to independent completed reference builds. Only elapsed time and peak
RSS observations may differ between new reference and actual build metadata.
Queries include `Adobe InCopy`, the hardware query `Триммер`, and a deliberately
unmatched query `zzpublicationaudit0137zz`; every response must contain at least
four real source products, with source-backed selected SKUs and variant values.
Prior artifact hashes and loaded product values must remain unchanged.

For A2, a test-only `OSError` at the completed staging boundary aborts publication.
Concurrent current-path and already-loaded HTTP readers must return the same old
responses before and after failure; the staged directory must disappear and the
old `.current` target and artifact hashes must remain unchanged.

The negative controls deliberately violate publication in two ways while readers
are released: unlink `.current` before swapping it, or point SQLite alone to the
new staged database while JSON and metadata remain old. Each fault runs three
times, with three simultaneous readers per trial (18 total reader checks).
Every gap reader must raise `FileNotFoundError`; every mixed reader must hit the
explicit `FTS/product generation mismatch` assertion. Unexpected errors or a
reader passing the oracle fail the control. These controls validate the oracle;
they do not replace the two active regressions for the real defect.

## Recorded verification

The original pre-fix run on Python 3.14.7 with locked dependencies installed
through `bash scripts/install.sh` reported **8 passed, 2 failed**.
Both failures are the real HTTP snapshot regressions described above. The
successful publication boundary, failed completed staging, and six repeated
negative-control cases pass. Ruff passes for the owned test module.

On **2026-11-26**, after the reviewed dependency merge, the independent rerun
on Python **3.15.0**, pytest **9.2.0**, with the installed locked environment:

```text
uv run --offline --no-sync pytest -q tests/test_generation_publication_reader_audit.py --tb=short
10 passed, 1 warning in 7.15s
```

The module is byte-for-byte unchanged from `5b756aa`, SHA-256
`2eca020515c041f0c2eafae75b89937a48fdad2b86111c25ab6d5564a5d6ce35`.
An independent one-shot invocation of its subset builder reverified every input
byte count, source SHA-256, alias SHA-256, and selected SKU set recorded above.
The warning is the installed Starlette TestClient's httpx deprecation notice.

- A1: passed; current and retained readers match complete source-backed
  generations around the controlled switch, with unchanged prior artifact
  hashes. Both retained-app and startup-straddling HTTP regressions pass;
  a fresh app after publication returns the disjoint new SKU set.
- A2: passed; failed staging preserves both reader kinds and cleans the staged
  generation. All 18 concurrent injected non-atomic reader controls reject the
  deliberately broken publication across six parametrized cases.

The required full `bash scripts/check.sh` on the integrated tree passed:
**Ruff: All checks passed; pytest: 4,375 passed, 1 warning in 290.11s**.
The original ten audit cases also passed within that full run. The complete
task diff against `origin/main` was reviewed: only the two owned paths differ,
with no production/shared changes, skipped tests, or weakened assertions.
`git diff --check` passed. Only this evidence note changed after the full run.

Limits: fixed small source-derived generations on this filesystem, one writer,
and controlled concurrent threads. No claim about cross-process stress, initial
publication into an empty directory, multi-writer coordination, generation
garbage collection, power-loss durability, full-feed speed, or relevance metrics.
Callers directly pairing retained `load_products` values with `search` must pass
the same pinned generation for FTS; independent calls through moving canonical
paths do not themselves form a multi-file transaction.
