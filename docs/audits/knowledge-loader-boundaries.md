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

## Review follow-up (2026-11-26, S-1142 rejection)

The initial audit missed two validation boundaries. Its passing counts above are
historical observations, not proof that all malformed inputs were covered.

First, an unquoted YAML scalar `verified_on: 2026-02-30` fails inside PyYAML's
timestamp constructor, before the record date validator can attach the filename.
The new `raw-invalid-date` regression writes literal YAML, avoiding `safe_dump`'s
automatic quoting of date strings. Both files and all three public entry points
must now reject this input with a filename-specific `ValueError`. Raw syntax and
unknown-tag controls also exercise parser/construction errors, preserving their
original exceptions as causes. A subsequent valid quoted date restores loading
and public responses without clearing caches.

Second, optional fields consumed by runtime were not type checked. The new
`nonstring-mechanism`, `nonstring-vendor` and `nonlist-product-keys` controls cover
the review's list/list/integer examples. Additional empty/blank mechanism and
empty/blank/nonstring list member controls check these same boundaries. Present
`mechanism` values must be nonblank strings, `vendor` values must be strings, and
`product_keys` values must be lists of nonblank strings. Missing optional fields
remain optional; valid empty vendor strings and empty product-key lists remain
accepted. Named vendor, transliteration and custom string mechanism acceptance
controls also pass through public understanding/suggestions.

Before these fixes, the first expanded run had 54 failures and 94 passes. After
the fixes and acceptance controls, the audit plus existing understanding tests
passed all 239 cases (168 loader audit cases and 71 existing understanding cases).
The loader audit contains 156 malformed/recovery combinations, 8 valid optional
controls, the 3 existing A1 cases and 1 build compatibility case. No assertions
were weakened or skipped. Minimal fixes remain in `src/search/knowledge.py`;
public signatures, valid data, provenance copies and cache keys are unchanged.

The first merged full check after this follow-up passed 1,757 tests but failed
one unrelated current-audit prose control: its global ban on substring `497`
matched timestamp `2026-11-26T14:29:08.154977+00:00`. All loader cases passed;
the affected full-suggestion module also passed all 12 tests in isolation.
This failed full run is not recorded as a successful project check.

## Final integration verification (2026-11-26, attempt T-1145-e2-a2)

After the reviewed T-1158 timestamp assertion fix merged, this branch fetched and
merged `origin/main` in commit `90d7e45`. The required `bash scripts/check.sh`
passed ruff and all 1,817 tests in 229.63 seconds, including all 168 loader audit
cases, 71 existing understanding cases and 18 full-suggestion evidence audit
cases. One dependency deprecation warning was emitted by FastAPI's test client.
This successful run supersedes the failed integration run as the final observed
check result; both runs remain dated historical observations.

The explicit empty-selection control again exited 5 with 168 deselections, and
the missing-test-file control exited 4 with no tests run. Neither is a successful
audit. The complete owned diff was reviewed against A1/A2 and the review feedback;
only the three assigned paths differ from main, with no shared wiring changes.
