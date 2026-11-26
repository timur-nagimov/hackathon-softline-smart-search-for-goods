# Component benchmark provenance

T-1199 extends the additive provenance in `python -m search.bench`. Existing
schema version, catalogue JSON SHA-256, build metadata, machine details, query
lists, limits and measurement fields remain available. This change does not
regenerate archived reports or establish full-catalogue performance.

## Stable dependency inventory

`implementation_sha256` hashes these local source files beside the executing
`bench.py`, rather than locating code through the working directory:

| Files | Scope |
| --- | --- |
| `__init__.py` | Project asset resolution |
| `bench.py`, `build.py`, `catalog_audit.py`, `feed.py` | Measurement/CLI, catalogue loading/validation and their local imports |
| `suggest.py`, `rank.py`, `understand.py`, `normalize.py`, `knowledge.py`, `models.py` | Timed component semantics, vocabulary, transformations and response models |
| `recommend.py`, `badges.py` | Broader storefront enrichment inventory |

`knowledge_sha256` hashes `aliases.yaml`, `intents.yaml`, `relations.yaml`,
`promos.json` and `prices.json` in the supplied knowledge directory (resolved
using `project_path`, as in runtime loaders). Aliases/intents supply query
understanding and suggestions; relations and commercial observations supply
storefront enrichment. Source documentation and unrelated files are excluded.
Existing hash entries keep their names and string values. Every listed missing
file now has JSON `null`, meaning absent/unavailable, never a synthetic digest.
Present empty files receive their genuine SHA-256, distinct from absence.
Read failures on present files propagate rather than manufacturing provenance.

`catalogue.sqlite` adds the resolved canonical `search.sqlite3` path, `status`
(`present` or `absent`) and `sha256` (actual bytes or `null`). This is the database
beside the loaded products file passed to ranking. Hashing follows canonical
build symlinks, reads without a SQLite connection, and never creates a database.
JSON-only catalogues continue to use the in-memory ranking path. `present`
describes availability to ranking, not proof that every query used FTS or that
the database is valid; database/query errors retain their existing behavior.

This is an explicit maintained inventory, with no third-party introspection.
When local semantic imports or knowledge loaders change, update the constants,
the independent expected-file assertions in `tests/test_bench_provenance.py`
and this scope table. Third-party package bytes, morphology dictionaries,
interpreter binaries and OS libraries are outside these local hashes; machine
metadata and the committed dependency lock remain relevant to reproduction.

## Measurement scope and limits

The benchmark still times complete `suggest()` and `rank.search()` calls.
`search.api` separately assembles recommendations and commercial badges; these
are not timed here. Recording their inventory must not be interpreted as an API
or HTTP latency measurement, or proof that all recorded knowledge influenced a
particular query. No timing thresholds, nearest-rank calculation, cold call,
warmup exclusion or measured sample counts change.

Inputs and source files must remain frozen while a run executes. Hashes describe
bytes read before timing; they do not snapshot loaded Python objects, detect
concurrent edits or pin a changing build generation. Use a durable owned copy
of a fixed generation and independently verify supplied expected hashes before
full-catalogue measurement as described in `docs/data-handoff.md`. This task
uses only repository fixtures and isolated temporary copies. T-1132 and final
T-1155 retain ownership of production performance measurements.

## Regression evidence

The fixture tests invoke the real one-shot benchmark CLI in subprocesses. They
build `tests/fixtures/feed_sample.xml` with the real builder, independently hash
every listed source/knowledge file and the SQLite bytes using SHA-256, and
recompute aggregate/per-query statistics from recorded samples. The existing
benchmark tests cover the exact cold/warmup call order and nearest-rank p95.

An isolated package and knowledge copy is benchmarked three times: unchanged,
after editing only a relation reason, and after editing only `normalize.py`.
Each edit changes exactly its corresponding fingerprint entry. The catalogue
and other provenance maps remain identical. These controls are provenance
tests and make no claim about semantic quality or timing improvements.

A JSON-only control has no optional knowledge files: all five entries are
`null`, SQLite is explicitly absent, and no database is created. Empty arrays,
non-array objects, null product rows and malformed JSON exit unsuccessfully
without a benchmark success report. No source, evaluation labels or published
reports are modified during the tests.

The existing alternate-project-root benchmark assertion in
`tests/test_project_root_boundaries.py` now independently checks all five
knowledge hashes with exact mapping equality. T-1199 ownership was formally
extended for this assertion; alternate-root and caller-directory guarantees
remain covered.
