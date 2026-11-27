# Compound query duration integration — implementation handoff

Interface: `understand()` continues to expose the existing integer
`constraints.duration_months`. Its compound branch imports
`search.compound_terms.parse_compound_duration` from T-1374; no new model,
rank, recommendation, API, knowledge or shared wiring contract is introduced.

The integration consumes the helper's accepted **and rejected** original-string
spans before NFKC/casefolding and version/year extraction. An accepted compound
uses the helper's exact whole-month result. A rejected compound suppresses the
single-term fallback. When the helper returns `None`, the existing single/decimal
term branch is unchanged. The grammar is entirely the prerequisite helper's.

This is committed implementation with isolated diagnostic evidence, **not final
acceptance or publication**. HUMAN4939/task amendment/lead4940 and4943 permit
branch implementation and tiny dedicated synthetic tests while holding heavy
validation and publication. Final reviewed prerequisites remain T-1232, T-1374,
T-1397, T-1408, T-1415 and T-1417. T-1374's publication is held, and the later
rank prerequisite integrations are not present in this tested runtime. Do not
treat diagnostic injection as an integrated helper merge.

## Revisions and reproducible diagnostic

The fetched `origin/main` base is
`b48db3049e34558dcd76aeeca7901a9d6ebcee9e`; a normal merge reported already up
to date. Tests-first commit `3b1a960` records the original baseline log.
Implementation commit `a2cb1fe` adds the compound branch and diagnostic runner.
The final tests/logs are pinned by content in `diagnostic-evidence.json`.
The actual local host is `nagimov-timur-x`. No host resource/latency claim is made.

The exact prerequisite helper blob is available locally in Git:

```text
12ac292b6f09ea1c8ac66486e836350b5b8e509c:src/search/compound_terms.py
SHA256 16fe91dbd2a8b5d5ad3133eef410110acbc617274007797f26ffd1bf0b55bdd7
```

T-1374's final author head is
`412a403a60aa63e2235dc412a2b56b71e0a54d55`, documented as a docs-only change
over the same helper source. No missing helper custody was found. The helper
must arrive through its reviewed merge before ordinary integrated tests run.

From the repository root, the diagnostic can be reproduced with existing deps:

```sh
.venv/bin/python docs/compound-query-terms/diagnostic.py
```

That command verifies the exact original Git blob's SHA-256, saves a read-only
copy under this folder's already-ignored `__pycache__/`, and loads it only in the
diagnostic process as `search.compound_terms`. It then runs **only**
`tests/test_compound_query_terms.py`, one process, on tiny synthetic products.
It never writes an unowned tracked module, merges a prerequisite, installs
packages, changes refs, or runs a server. Missing/corrupt original source fails
explicitly; there is no substitute parser.

## Observed evidence

| Acceptance | Observed result and limit |
| --- | --- |
| A1 | Isolated diagnostic public understand/rank/recommend and real TestClient `/search` select source18 for adjacent/conjoined1year6months, source30 for2years6months, with duration `match` and exact source price/URL. Source6/12/18 and1.5year controls preserve their selections. `/variant-badges` agrees. Final merged-runtime acceptance remains unverified. |
| A2 | Dedicated tests cover reversed RU/EN order, inflections, compact syntax, decimal comma/dot, Unicode whitespace, additive plus, OR/ranges, signs, scientific/malformed/fractional spans, multiple compounds, CSP5.0/03.009.07, edition/year/users/devices/OS/new licences, layout, unknown/no-term inputs and original source immutability. Unicode length-changing normalization and rejected exponent year2027 preserve native year2024. Final merged-runtime acceptance remains unverified. |
| A3 | Not verified: no fullfeed/index acquisition, fixed466DEV capture, official aggregate comparison or portable closed response evidence was authorized/performed. No projected bodies or heldout tuning were substituted. |

`baseline.txt.gz` preserves the first real dedicated run on the unchanged parser:
**29 failed, 23 passed in7.04s**. `diagnostic-first.txt` preserves the first
integration result: **52 passed in0.49s**. After ten new offset/numeric-boundary
tests, `diagnostic-final.txt` records **62 passed in0.59s**. Logs retain the
existing FastAPI/Starlette TestClient deprecation warning. These are tiny
diagnostics, not performance measurements.

The original baseline contains pytest-emitted trailing spaces. A final
`git diff --check origin/main` caught them; the baseline was then retained
losslessly as gzip, with its original uncompressed SHA-256 in the evidence
manifest. Its decompressed bytes were verified equal before removing the plain
copy; the original is also retained in tests-first Git commit `3b1a960`.

Owned Ruff check passed:

```sh
.venv/bin/ruff check src/search/understand.py tests/test_compound_query_terms.py docs/compound-query-terms/diagnostic.py
git diff --check
```

No existing test, fixture, frozen input, source row, shared rank/API/recommend
file, dependency, config or command was modified. No complete neighbour suite
or `bash scripts/check.sh` was run; the current admission explicitly holds it.

## Required next work

After reviewed prerequisite integration and explicit actual-host admission,
run the dedicated tests normally without diagnostic injection. Obtain a durable
consumer-owned verified fullsource/index according to `docs/data-handoff.md`.
Capture both complete466DEV response sets on the same merged runtime with only
this parser delta, retain official aggregates/frozen/source hashes and a fresh
portable verifier losslessly within50MiB, then run the admitted unfiltered
`bash scripts/check.sh` with the required guard/freeze/cleanup evidence. Obtain
the required actual other-vendor review and canonical/native/publication
clearance. None of these remaining gates is waived by the diagnostic pass.

gap: reviewed T-1374 helper and required final rank prerequisite integration.
gap: A1/A2 ordinary merged-runtime public entry validation.
gap: A3 complete same-runtime466DEV/source custody/quality/portable evidence.
gap: admitted full project check and required review/publication clearance.
