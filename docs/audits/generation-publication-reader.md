# Completed-generation reader audit (T-1248)

Scope: SPEC F1/F3/AC-13, successful index publication and failed staging with
concurrent readers. This is a small fixture audit, not full-catalogue measurement
or a claim about persistence after power loss. Production files are outside this
task's ownership.

## Initial defect witness

Run from the checkout:

```bash
uv run --offline --no-sync pytest -q tests/test_generation_publication_reader_audit.py
```

`test_a1_loaded_http_snapshot_survives_successful_publication` currently fails:
build an old generation, enter `TestClient(create_app(index_dir=output))`, search
for `Adobe InCopy`, publish a different real-offer subset to the same output,
and repeat the request. The app keeps product `group:556`, SKU `504`, but its
positive FTS score becomes zero because it opens the new generation's SQLite
database. The old generation's three canonical artifact hashes remain unchanged.
Thus writer atomicity alone does not give the app a coherent immutable snapshot.
The regression is active (no skip or expected-failure marker).

The source is the committed `tests/fixtures/feed_sample.xml`, verified against
`tests/fixtures/feed_provenance.json` before selection. Old and new scenarios
retain the first offers of respectively the first four and last five distinct
product keys, preserving source order, all categories, and offer values. Labels
and subsets are synthetic test scenarios; SKU rows are source-derived, not
invented products or customer activity.

Next: exercise barrier-controlled concurrent cohorts, failed staging and injected
non-atomic negative controls; record subset hashes and final check results.
