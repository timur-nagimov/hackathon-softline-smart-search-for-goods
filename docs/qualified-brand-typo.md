# Qualified brand identity checkpoint

Interface: `understand(query, products, knowledge_dir)` remains unchanged. The
parser consumes `search.identity_candidates.candidate_identities` from T-1378;
rank, recommendations, HTTP and shared contracts are unchanged. This checkpoint
is **incomplete and blocked**, with two strict failing negative controls retained.

Implementation commit: `ce0274d03bfe2bbef5e6d28ccd3b7de89f3f141d`.
Tests-first commit: `52b0ee3`. Baseline:
`b48db3049e34558dcd76aeeca7901a9d6ebcee9e`.

The existing fuzzy vocabulary shortlist and sourced family/group prefix resolver
supply original catalogue names and explicitly sourced aliases to the helper.
Only a proposed leading brand token is rewritten. A later clause cannot trigger
that rewrite. The parser interprets the complete corrected query again, retaining
raw numeric purchase syntax, version/year/count/licence constraints and platform
clauses. The public normalized text remains the submitted query. Successful
corrected entities carry `mechanism: typo` and `identity_correction` with the
helper proposal and corroborating source evidence. Those fields describe a name
repair; they do not establish SKU entitlement, relevance or compatibility.

Specific full unedited identities retain priority. The group-alias qualification
guard now uses an actual catalogue name prefix, preserving unknown plans, edition
labels and named years. Abbreviations retain their existing explicit alias
meaning. A complete corrected name span also cannot discard an unknown suffix.
No generated typo was added to knowledge, and no second negation parser was added.
`positive_query` and `is_excluded` remain the existing T-1232 functions.

## Exact prerequisite custody

The helper is not merged into this checkout. The original Git object is readable:

- Commit: `35e8e566ec84ef5d2b3e5b7c17fe920a4ca75d19`.
- Path: `src/search/identity_candidates.py`.
- Bytes: 7283; SHA-256:
  `71c379f442aa46c5db02561e26ffdf06351af04f323c1763b259b7267f1e4931`.

Dedicated diagnostics loaded those exact bytes from a read-only, ignored,
single-link file at `docs/__pycache__/t1235/identity_candidates.py`, using
`importlib.util.spec_from_file_location` and the module name
`search.identity_candidates`. This was an in-process diagnostic overlay, not a
tracked helper, stub, merged-prerequisite claim or ordinary installed-entry-point
validation. The final reviewed helper merge is required before normal execution
of this branch. No dependency installation, service/configuration change or full
feed access occurred.

## Focused evidence

Commands used the existing `.venv/bin/python` and `.venv/bin/ruff`.
The isolated pytest command loads the original helper as described above and
calls `pytest.main(["-q", "tests/test_qualified_brand_typo.py", "--tb=short"])`.

| Stage | Dedicated result |
| --- | --- |
| Original 30 strict controls on unchanged baseline, no overlay needed | 10 failed, 20 passed, 1.89 s |
| First integration, original 30 controls | 8 failed, 22 passed, 0.60 s |
| Platform correction, original 30 controls | 8 failed, 22 passed, 0.55 s; purchase checks passed, provenance still failed |
| Provenance/raw-term correction, 39 controls | 2 failed, 37 passed, 1.28 s |
| Final bounded shortlist change, same 39 controls | 2 failed, 37 passed, 0.48 s |

The failures were never skipped, deleted, marked expected or weakened. Nine
additional controls cover the genuine second family, invalid raw terms and
Common-edition syntax across version/year/purchase clauses. The raw-query
exclusion assertion was strengthened to use the original submitted string.

A1 parser evidence: all four independent genuine Astra edits (`atsra`, `asrta`,
`astr`, `axtra`) resolve `group:121231` with a typo explanation and no unavailable
marker. Intact Special remains unchanged. Common, unknown plan and Special with
an unknown 2099 suffix remain unavailable. The Common marker/version/year and
purchase-clause controls preserve their constraints.

A2 parser evidence: genuine Microsoft Office 2024 and missing 2021, two synthetic
families (Nebula Ledger/Cobalt Workshop), direct catalogue-name correction,
exact-name priority, unknown editions/plans/years, raw invalid terms, mutation
isolation, source provenance, and resolved vendor exclusions pass. Final scoped
Ruff and `git diff --check` passed. No actual memory/FTS ranking, HTTP selected-SKU
or official 466-DEV acceptance is claimed.

Source SHA-256:
`63ea6de1e774978ecf5752a3875f3e9430eaa0583caee5c219022795ccdfe80d`.
The exact source pin is also recoverable from implementation commit `ce0274d`.
Test SHA-256:
`005eef5596400b5fe49b61545147ff846fb8a5b71fce735ee6b6bbf0cd858967`.
Unchanged fixture SHA-256:
`33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678`;
unchanged alias knowledge SHA-256:
`9ccb3701532c0864ff9ec465b3b7dcc0a46d486f950a27012579b3e8ba11dfbf`.

## Preserved negative defect: T-1432

Both baseline and the final consumer return the same wrong interpretation for:

```text
Independent Utility without neubla Ledger Basic Edition
Independent Utility without coblat Workshop Basic Edition
```

The exact synthetic catalogue and sourced alias YAML are generated by fixture
`neutral` in `tests/test_qualified_brand_typo.py`. Expected primary product:
`synthetic:other` (`Independent Utility`). Actual public `understand` payload,
apart from normalized query text, is identical before and after:

```json
{
  "intent": "vendor",
  "entities": [{"kind": "vendor", "vendor": "Independent", "name": "Independent",
                "matched": "Independent", "mechanism": "exact"}],
  "constraints": {"edition": "basic edition"},
  "mechanisms": ["normalization", "exact"],
  "sources": []
}
```

The unresolved negative text contaminates the positive product's edition. Neither
query invents an exclusion or repairs its negative typo. Lead assigned T-1432 for
the narrow follow-up; this task does not change negative-clause grammar. The
one-shot diagnostic executed original baseline Git source in a separate module
and called both public interpreters on the exact same fixtures. Complete ignored
diagnostic JSON is 6060 bytes, SHA-256
`ebcd1fa1721908bd4feed00d05b12b3927dc9092f2e2ad3f51ebb304b2e02d6b`;
the fixture and before/after conclusions are retained here independently of that
ignored file's lifetime.

## Remaining gates

The HUMAN4961 bounded phase and current task contract forbid a full check,
feed/DEV run, submit or publication trigger. `bash scripts/check.sh` has **not**
been run for this checkpoint; the 39-case command exits 1 because of the two
preserved failures. The following remain mandatory before completion:

- T-1432 resolves the two strict negative controls without weakening them.
- Reviewed T-1232/T-1350/T-1357/T-1378 integration and compatible final merges.
- Formal rank ownership release, required T-1235 rank integration/scoring, and
  actual selected-SKU evidence checks; no sibling/family verdict inheritance.
- Genuine public memory/FTS/API controls, unchanged source/frozen-input hashes,
  official fixed 466-DEV before/after payloads and no-regression comparison.
- Current-main merge, admitted unfiltered canonical `scripts/check.sh`, actual
  other-vendor review, and native/publication clearance.
