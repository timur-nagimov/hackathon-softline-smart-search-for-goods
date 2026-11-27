# Present FTS startup validation — T-1315

Interface: `search.api.create_app` validates a present `search.sqlite3` during
its lifespan, after resolving and loading `products.json` from one pinned
generation and before publishing application state or serving routes. Invalid
SQLite raises `ValueError("Invalid FTS index <pinned absolute path>: <cause>")`,
chaining the original SQLite or filesystem exception. Callers using TestClient
must enter its context to exercise startup. The validation is internal; no
endpoint, response shape, model or configuration interface changes.

The connection uses an escaped file URI from `Path.as_uri()` with `mode=ro` and
is explicitly closed before startup continues. One bounded projection checks
the six required retrieval columns; one bounded MATCH/BM25 query opens the FTS
index. There is no repair, database creation, write, ambient-catalogue fallback
or per-request validation. A directory at the SQLite path receives an explicit
file-type diagnostic; a dangling SQLite symlink is an invalid present choice.
An absent SQLite sibling continues to select JSON-only ranking. Explicit
injected products bypass filesystem index selection entirely.

This checks required schema and basic retrieval readability. It is not a full
SQLite integrity scan, JSON/FTS row-by-row fidelity audit or guarantee against
later mutation of an already pinned generation. Published generations must
remain immutable under the existing build/consumer contract.

## Focused evidence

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

## Independent evidence and remaining gates

Read the original T-1302 narrative and diagnostic evidence directly from
`112e25b86d681350c07965b2e5ec717f91cbee30:docs/parallel-audits/audit-index-readonly.md`.
Its exact 80,818-byte historical blob SHA-256 is
`34cc4ac12a774108bc381ab43ee438f25795302ca80ae281f37a1332f918a8da`.
It records successful startup/landing followed by SQLite exceptions and HTTP
500 search for empty/truncated FTS. This change detects those cases earlier.
The dated report is immutable. The report's later `0b38f90` revision is absent
locally and was not read or reconstructed.

This is the bounded implementation checkpoint authorized in the task contract
and lead message #5173, not a completed submission. Only the three owned paths
change; there is no shared wiring change or copied prerequisite implementation.

gap: Reviewed T-1221/T-1302 integration remains required. The shared
`tests/test_audit_index_readonly.py` timing assertion is not owned until reviewed
T-1302 merges; update only that permitted assertion then, retaining source,
read-only, no-fallback and suggestion-independence invariants.

gap: Complete and review the required T-1253/T-1291/T-1217/T-1398/T-1233 API
integration. The available exact T-1217 checkpoint is
`a860f9448bdd94c19d6c4b6d97475ca6ae00bfd2`; its optional-context phase is absent
from this base and was not copied into the bounded startup fix.

gap: Final strict/canonical/native and runtime-verified actual-other-vendor
gates remain. The bounded contract forbids full-suite runs, main integration
and submission now, so no fresh main merge or `bash scripts/check.sh` result is
claimed. Run the required current-main integration and canonical check only
when those final gates are cleared; A2's fullcheck condition is unverified.
