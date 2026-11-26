# Selected-source licence polarity audit (T-1404)

Baseline production revision: `ab5141a4559901e5c89a83eb837e9988637c30d8`.
Strict audit test commit: `41a0cde`. Actual runner: `nagimov-timur-x` / R1001.
Every product, licence clause, URL and commercial value in this audit is synthetic.
These are application regressions, not findings about genuine catalogue entitlements.

The focused check has **12 failures and 16 passes**, with 84 failing verdicts across
seven public surfaces. A normal positive renewal query is confirmed against a selected
SKU whose original licence parameter says `Новая лицензия, не продление`.
The query has no negation. This is distinct from T-1357's original query-negation bug.
Lead message #4161, responding to defect report #4156, assigns source-side repair to T-1357
(new A3),
and T-1404 now formally depends on T-1357. No production code was changed here.

## Inputs, callers and independent expectations

The test declares 14 independent source scenarios, each exercised with an ordinary
positive new query and an ordinary positive renewal query (28 observations).
The exact ordered, repeated parameters, SKU titles, product names, price, currency,
stock, URL, synthetic provenance and recommendation source are retained in
`baseline-ab5141a.json`. Each original product has its own canonical JSON SHA-256.
The canonical encoding is UTF-8 JSON, sorted mapping keys, compact separators,
unescaped Unicode and no nonfinite numbers; list order is preserved.

The source oracles are declared explicitly in `CASES`, independently of the production
parser. `N` below means either `unknown` or `conflict`; it never permits `match`.
`M` requires `match`. Each cell gives **expected / actual**, with new first and renewal
second. Both ordinary positive controls pass.

| Original licence fields or SKU title | New | Renewal |
| --- | --- | --- |
| `Новая лицензия, не продление` | M / conflict | N / match |
| `Продление, не новая лицензия` | N / conflict | M / match |
| `New licence; not a renewal` | M / conflict | N / match |
| `Renewal; not a new licence` | N / conflict | M / match |
| `Без продления` only | N / conflict | N / match |
| `Not a new licence` only | N / match | N / conflict |
| Repeated `Полная`, then `Продление` | N / conflict | N / match |
| Repeated `Продление`, then `Полная` | N / conflict | N / match |
| Parameter `Полная`, SKU title `Synthetic licence renewal` | N / match | N / conflict |
| Parameter `Продление`, SKU title `Synthetic new licence` | N / conflict | N / match |
| No licence parameter; SKU title `Synthetic new licence, not renewal` | M / conflict | N / match |
| Family `Synthetic Ledger Full`, neutral SKU, no licence parameter | N / unknown | N / unknown |
| Ordinary parameter `Полная` | M / match | N / conflict |
| Ordinary parameter `Продление` | N / conflict | M / match |

All seven paths return the same licence verdict for each observation:

1. `search()` selecting the actual SKU from memory.
2. `apply_context()` over that search response.
3. `recommend()` selecting an alternative to an explicitly unavailable synthetic source.
4. `apply_context()` over that recommendation.
5. HTTP `GET /search` through `TestClient(create_app(...))`.
6. HTTP `GET /variant-badges` before search, interpreting the original positive query.
7. The same HTTP selection after search, reusing cached constraints.

HTTP requests return 200. The tests verify the interpreted positive request, actual selected
SKU, price and URL, original parameter order, source nonmutation and context evidence.
The context profile asks only for seven users: context supports no licence preference.
It must preserve the selected SKU and its licence verdict; it cannot repair inherited
false confirmation. The complete recorded search cards also retain `relevant=true`,
including those with a licence conflict; this audit does not change that existing policy.
No alternate SKU can accidentally supply evidence: every tested target has one SKU.

## Reproduction and retained evidence

Use the already installed environment, without installing or fetching anything:

```sh
mkdir -p .agflow/run/tmp
TMPDIR="$PWD/.agflow/run/tmp" .venv/bin/python -m pytest \
  tests/test_source_licence_negative_evidence.py -q --tb=short \
  --basetemp=.agflow/run/tmp/pytest-source-licence-final
```

The result is intentionally red on the pinned baseline: `12 failed, 16 passed`.
`pytest.txt` is the exact final output. No test is skipped, weakened or marked xfail.
The initial run had the same 12/16 result; the final fixture uses neutral family names
and a separate `Full` family control to keep both queries unambiguously positive.

The recorder evaluates the same actual entry points without asserting a false success:

```sh
TMPDIR="$PWD/.agflow/run/tmp" .venv/bin/python \
  tests/test_source_licence_negative_evidence.py \
  --record docs/qa/source_licence_negative_evidence/baseline-ab5141a.json \
  > docs/qa/source_licence_negative_evidence/summary.json
```

Its zero exit status means recording completed, not that acceptance passed.
Preserve these baseline files; use a new output filename when recording a repaired runtime.
`summary.json` lists every failing surface and its independent allowed/actual verdict.
`baseline-ab5141a.json` includes all complete response bodies and hashes of the test
and six runtime modules. `manifest.json` additionally pins environment versions,
specification/contracts, lockfile and evidence file bytes. Fixture values are encoded
in the committed test and repeated in the recorded original source snapshots.

## Boundaries and remaining work

Read AGENTS.md, SPEC F2/F3/F4 and AC5/6, models/architecture, T-1357/T-1375 contracts,
and existing rank licence/variant identity, recommendation purchase-term and context tests.
`tests/test_license_type_polarity.py` was not yet delivered by blocked T-1357.
T-1375's `tests/test_license_polarity_parser.py` at `bf3ad715` was unavailable in this
runner's unrelated WIP namespace. Lead #4163 confirmed both limitations and instructed
this distinct source audit to proceed without reconstructing predecessor tests.

Owned-path Ruff and whitespace checks pass. No feed, frozen labels, shared files,
knowledge, parser or production code changed; no wiring line was needed.
There was no installation, full-feed run, benchmark or server left running.
Lead #4154 reserves R1001 for T-1368 and forbids this task's canonical check/publication.
Accordingly `bash scripts/check.sh` and the pre-submission main merge were not run;
the task is handed off blocked, not submitted as a successful implementation.

- A1: verified a defect, not acceptance success: mixed new/not-renewal source falsely
  confirms renewal and rejects new across all seven callers; inverse and plain controls
  retain the stated expected verdicts.
- A2: verified reproducible RU/EN, negative-only, repeated-field and title/parameter
  contradictions, plus family-only unknown controls; exact inputs/responses/hashes retained.
  Product correctness remains blocked on T-1357 repair.

gap: T-1357 must repair selected-SKU source polarity and retain these strict expectations.
gap: Obtain actual-runner serial admission, merge current origin/main, and pass
`bash scripts/check.sh` before submitting this task.
