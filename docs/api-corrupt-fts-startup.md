# Present FTS startup validation — T-1315

Interface: `search.api.create_app` validates a present `search.sqlite3` during
its lifespan, after resolving and loading `products.json` from one pinned
generation and before publishing application state or serving routes. Invalid
SQLite raises `ValueError("Invalid FTS index <pinned absolute path>: <cause>")`,
chaining the original SQLite or filesystem exception. Callers using TestClient
must enter its context to exercise startup. The validation is internal; no
endpoint, response shape, model or configuration interface changes.

The connection uses an escaped file URI from `Path.as_uri()` with `mode=ro` and
is explicitly closed before startup continues. Bounded projections check
the six required retrieval columns, FTS5 hidden columns and the five backing
tables of the builder's default contentful FTS5 schema. A sampled row's document
size must exist. Quoted phrases from that row's searchable fields drive one
MATCH/BM25 query constrained to its rowid, so ranking actually runs on matching
data. Empty indexes still receive schema checks; rows with only punctuation
receive schema/document-size checks without a meaningless MATCH.
There is no repair, database creation, write, ambient-catalogue fallback
or per-request validation. A directory at the SQLite path receives an explicit
file-type diagnostic; a dangling SQLite symlink is an invalid present choice.
An absent SQLite sibling continues to select JSON-only ranking. Explicit
injected products bypass filesystem index selection entirely.

This checks required schema and basic retrieval readability. It is not a full
SQLite integrity scan, JSON/FTS row-by-row fidelity audit or guarantee against
later mutation of an already pinned generation. Published generations must
remain immutable under the existing build/consumer contract.

## Original checkpoint evidence (superseded by review correction below)

Implementation and strict controls: `6ff08b81885333b3ec6579c610f75e7b73462f3d`,
based on `b48db30`. Python 3.14.7 / SQLite 3.53.4, using existing locked
dependencies without installation. All controls use real `create_app`
lifespans through in-process TestClient; no listening server is started.

The tiny source retains the first genuine offer of each of four distinct
families from the committed fixture, without changing offer fields. Fixture
SHA-256 is checked against its independent committed provenance:
`33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678`.
The actual build entry point creates JSON/FTS; its source hash is checked.
Damaged SQLite bytes and filesystem schedules are explicitly synthetic controls.

| Criterion | Controls and observed result |
| --- | --- |
| A1 | Zero-byte SQLite: startup raises ValueError naming the pinned database and `no such table: products_fts`. |
| A1 | Genuine SQLite truncated to 100 bytes: same diagnostic prefix with `database disk image is malformed`. Arbitrary non-SQLite bytes yield `file is not a database`. |
| A1 | Valid SQLite containing only an unrelated table: startup rejects with `no such table: products_fts`. An ordinary table with all six names rejects with `no such column: products_fts`; an FTS table missing description rejects with `no such column: description`. |
| A1 | Directory and dangling symlink controls reject with `expected a SQLite file, found a directory` and `unable to open database file`, respectively. Each error assertion preserves the complete path/cause message and chained exception. Application products are not published before failure. |
| A1/A2 | SHA-256, file names, symlink targets and file/directory modes match before/after all controls; no SQLite sidecars or replacement source appear. |
| A2 | Real FTS relocated to `каталог with spaces # ? %`, files 0444 and directory 0555: landing, search and suggestions return HTTP 200. Search retains genuine SKU dictionaries, URLs and prices, four distinct families and positive FTS contribution for InCopy. |
| A2 | SQL connection/trace observation shows exactly one read-only startup connection and one execution of each validation probe across repeated real HTTP search/suggestion requests. |
| A2 | Absent FTS and explicitly injected products beside broken SQLite both serve coherent genuine search/suggestions with zero FTS scores; a forbidden-connect assertion proves neither mode opens SQLite. |
| A2 | Publication changes to a deliberately broken next generation between JSON loading and validation. Retained app validates/serves the original generation; a fresh app rejects the next generation by its exact path. Original and next-generation hashes/modes remain unchanged. |

Reproduction (one tiny pytest process):

```bash
uv run --offline --no-sync pytest -q tests/test_api_corrupt_fts_startup.py
uv run --offline --no-sync ruff check src/search/api.py tests/test_api_corrupt_fts_startup.py
```

Observed: **12 passed in 0.60s**, one existing Starlette/httpx deprecation warning;
focused Ruff and `git diff --check` pass. An initial harness assumed `inc` was
a prefix of the whole name `Adobe InCopy`; the positive query is now `adobe`,
and the independent `inc` empty HTTP-200 result remains asserted. The initial
directory control exposed an OS-dependent `disk I/O error`; production now
provides its own deterministic directory diagnostic before opening SQLite.
No existing test or independent assertion was changed.

## Review correction — T-1547 / S-1466

The original 12-test suite and 6,998-test check did not expose the sentinel
query's blind spot. All three reported cases reproduced as failing lifespan
regressions before the correction: missing `products_fts_docsize`, deleted
document-size rows and a populated six-column FTS4 replacement all accepted
startup. The review found that subsequent search could return HTTP 500.

The validator now checks FTS5's hidden columns and bounded projections of its
`data`, `idx`, `config`, `docsize` and `content` tables, including empty indexes.
It requires the sampled row's document-size entry and evaluates BM25 on that
row using safely quoted actual content. A missing sampled-content match also
rejects startup. SQLite documents the shadow tables and the dependency of BM25
on document sizes in its [FTS5 reference](https://www.sqlite.org/fts5.html#the_columnsize_option).
All projections return at most one row; the implementation adds no integrity
scan, writes, temporary tables or per-request validation.

The expanded focused suite contains 24 real-lifespan controls:

- The original eight invalid-file/schema controls remain unchanged.
- Nine ranking-schema controls cover all five missing shadow tables, deleted
  complete/sampled document-size rows and populated/empty FTS4 replacements.
- The original four valid-mode/pinning controls retain all source, HTTP,
  selected-SKU, price and suggestion assertions.
- Three additional synthetic controls accept empty FTS5/catalogue, quoted
  Unicode FTS text containing query syntax, and punctuation-only sampled text.

The read-only control also proves the startup connection is closed before
requests, each top-level startup SQL statement is a bounded SELECT, and only
one sample projection/ranking query occurs across repeated HTTP requests.
Every new control compares source hash/mode manifests before and after startup.

After merging `origin/main` at `5a4b03d` in `68095fc`, focused validation passed:

```bash
uv run --offline --no-sync ruff check src/search/api.py tests/test_api_corrupt_fts_startup.py
uv run --offline --no-sync pytest -q tests/test_api_corrupt_fts_startup.py tests/test_api.py tests/test_api_generation_pinning.py tests/test_api_concurrent_isolation.py tests/test_api_query_transport.py
```

Ruff passed; **186 tests passed in 74.93s**, with one existing Starlette/httpx
warning. This includes all 24 startup controls and the direct API, pinning,
concurrency and transport regressions. The connection-close observer runs in
the SQLite-owning thread; the issued-query observer excludes SQLite's internal
configuration reads from the application-query bound assertion.

The subsequent unfiltered `bash scripts/check.sh` passed at `87cd700`: Ruff
passed and **7,209 tests passed in 568.72s**, with three existing Starlette/httpx
warnings. Only this validation record changed after the run. The complete
three-owned-file diff against merged main was reviewed; `git diff --check`
passed. No tests were skipped, deselected, deleted or weakened to obtain that
result. No shared wiring changes are needed.

A1 evidence: all 17 corrupt-file/schema/ranking controls reject actual
lifespan before application state/routes, preserve the complete pinned FTS
path and chained cause, and leave source manifests unchanged.

A2 evidence: all seven valid-mode/quoted-text/empty/pinning controls retain
real HTTP responses and unchanged manifests. The genuine read-only mode still
preserves SKU prices/URLs and performs exactly one startup validation and one
actual-data ranking probe across repeated requests. JSON-only and injected
products do not open SQLite. The 186-test focused run and full check above pass.

## Original integration evidence

Read the original T-1302 narrative and diagnostic evidence directly from
`112e25b86d681350c07965b2e5ec717f91cbee30:docs/parallel-audits/audit-index-readonly.md`.
Its exact 80,818-byte historical blob SHA-256 is
`34cc4ac12a774108bc381ab43ee438f25795302ca80ae281f37a1332f918a8da`.
It records successful startup/landing followed by SQLite exceptions and HTTP
500 search for empty/truncated FTS. This change detects those cases earlier.
The dated report is immutable. The report's later `0b38f90` revision is absent
locally and was not read or reconstructed.

The current task contract and standing rule #5424 supersede the bounded
checkpoint's former integration gates. T-1367 is merged; this task now precedes
T-1217 in the serialized API chain. Later API features belong to their own tasks.
The independent T-1302 report/tests remain untouched; its test file is absent
from the merged main branch.

Merged `origin/main` at `ec53bc9` without conflicts in commit `e7ccd6c`.
The API diff against main still contains only the startup validation helper,
imports and invocation, preserving T-1367's generic public baseline errors.
Installed the updated committed lock with `bash scripts/install.sh`.
The required focused command above passed again: **12 passed in 3.32s**, with
one existing Starlette/httpx deprecation warning. This was the original
checkpoint's entry-point evidence; the review correction above extends A1 to
missing internal ranking schema.

Only the three owned paths differ from main; no shared wiring is needed.
Canonical `bash scripts/check.sh` passed at `517a115`: Ruff passed and
**6,998 tests passed in 536.14s**, with three existing Starlette/httpx
deprecation warnings. This was one unfiltered run using the project's three
workers. No tests were changed, skipped or deselected. The final change after
that run records this result only. The complete three-file diff was reviewed
against the contract and `git diff --check` passed.

A1 evidence at the original checkpoint: eight corruption controls reject real app
startup with the full pinned-path/cause diagnostic before app state is
published, and the source manifests remain equal.

A2 evidence at the original checkpoint: four valid-mode/pinning controls serve real
landing/search/suggestion responses with preserved SKU values and manifests,
and observe one startup probe pair with no per-request validation. The full
project check above passed on the integrated branch.
