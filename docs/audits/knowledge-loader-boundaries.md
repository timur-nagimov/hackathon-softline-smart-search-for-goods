# Knowledge loader boundary audit

Archived observation: 2026-11-26, task T-1145. This is a dated audit note,
not a generated current-health report. Synthetic products, aliases, verifier names
and `.invalid` URLs are test fixtures; none represents externally verified facts.
No network access or full-feed measurement was used.

Reproduce from the checkout:

```sh
uv run --offline --no-sync pytest -q tests/test_knowledge_loader_boundaries.py
bash scripts/check.sh
```

Use each new run's collected counts, exit status and failures as its result.
An empty selection (pytest exit 5), collection error or assertion failure is not a
successful rerun and must never inherit the archived success below. For explicit
empty and failing controls, run the following separately; both must exit nonzero:

```sh
uv run --offline --no-sync pytest -q tests/test_knowledge_loader_boundaries.py -k nonexistent_audit_control
uv run --offline --no-sync pytest -q tests/nonexistent_knowledge_audit_control.py
```

## Scope and observations

A1: Two temporary roots define the identical invented alias `quartzbridge` with
different category targets, product memberships, source URLs, dates and scopes.
Repeated alternating calls to `load_knowledge`, `understand` and `suggest` retain
the selected root's provenance and membership. Edits to returned nested metadata,
membership lists, understanding sources, suggestion sources and category names
do not contaminate later calls or the original product objects. Direct `evidence`
translation retains every expected shared provenance field and returns a fresh
mapping. Required evidence fields are strings; nested mutation exercises their
containing response dictionaries/lists, rather than introducing unsupported
structured values into those fields.

Both `aliases.yaml` and `intents.yaml` refresh on valid rewrites with an observed
natural size/mtime change. Tests neither forge stat values nor clear caches.
Atomic hot reload, simultaneous readers/writers and content-hash invalidation
under artificially unchanged size/mtime are outside this audit.

A2: Fifteen malformed document/record cases run through each of three public
entry points for each filename. Cases cover entries-only runtime input,
nonmapping documents/entries, nonlist entries, unknown or nonstring relations,
reversed or nonstring directions, invalid or nonstring dates, and untyped,
nonstring, missing-separator, empty or whitespace-only target identities.
Every case requires a `ValueError` naming the actual source file. A `finally`
control rewrites valid data with a different target/date and verifies successful
scoped loading and public responses, even if the rejection assertion fails.

The separate build compatibility control calls `build_index` on the genuine
committed feed fixture with an explicitly synthetic entries-only alias file.
The builder reports one indexed association; runtime rejects that same file for
missing schema version. Build compatibility does not relax the runtime schema.

## Defects reproduced and fixed

Before the fix, the initial audit run had 25 passes and 12 failures: four malformed
record classes failed at each of the three entry points. Minimal reproducers are
the `nonstring-relation`, `invalid-date`, `missing-target-separator` and
`empty-target-identity` parameter selections in the audit test module.

| Input change from a valid synthetic row | Previous behavior | Corrected boundary |
| --- | --- | --- |
| `type: []` | Unhashable-list `TypeError` | Check required string fields before relation membership |
| `verified_on: '2026-02-30'` | Date error without source file | Wrap invalid date with filename and preserve cause |
| `target: group` | Loader accepts; consumer unpack fails | Require typed namespace, colon and nonblank identity |
| `target: 'group:'` | Loader and consumers accept missing identity | Reject before consumer resolution |

After the fix and expanded controls, the targeted command collected and passed
94 cases (3 A1 cases, 90 malformed/recovery combinations, 1 build compatibility
case). Public signatures, accepted valid knowledge, provenance translation and
stat-keyed deep-copy cache behavior remain intact. Runtime edits are confined to
the validator in `src/search/knowledge.py`, authorized by contract amendment #1638.

The archived full `bash scripts/check.sh` run passed ruff and all 1,463 tests in
136.67 seconds after fetching and merging `origin/main` (already up to date).
The empty-selection control exited 5 with 94 deselections; the missing-file error
control exited 4 with no tests run. These controls are failures, not audit passes.
