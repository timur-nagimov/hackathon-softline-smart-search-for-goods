# Selected source release polarity audit (T-1403)

Interface: `tests/test_source_release_negative_evidence.py` supplies strict public-entry
regressions for the source release evaluator integrated by T-1408. It changes no production
code, shared interface, original feed, frozen queries, labels or knowledge. These inputs are
explicitly **synthetic**; this report does not claim they occur in the original feed.

The audit is red, awaiting T-1407/T-1408. Do not merge the red tests into main before the
production repair, mark them xfail, or replace the independent expected results with observed
results. The task now formally depends on T-1408.

## Reproduce and inspect

Runtime revision: `4b4babd09649192d7b04230ab827edb9ead5c774` (production inherited from
`ab5141a`). Actual host: `nagimov-timur-x`, Python 3.15.0. Existing offline dependencies only.

```bash
uv run --offline --no-sync pytest tests/test_source_release_negative_evidence.py -q --tb=short
uv run --offline --no-sync ruff check tests/test_source_release_negative_evidence.py docs/qa/source_release_negative_evidence/capture.py
uv run --offline --no-sync python docs/qa/source_release_negative_evidence/capture.py docs/qa/source_release_negative_evidence/after.json
```

The first command returned **48 failed, 52 passed** in 0.62 seconds. The linter passed.
The recorder independently returned exit 1 with 100 checks, 52 passed and 48 failed.
It refuses to overwrite an existing record. Keep `before.json` and `before-pytest.log` intact;
use a new output filename for the repair verification. No server is left running. FastAPI
requests use the real routes with TestClient, without patching rank or the evaluator.

`before.json` contains all 24 source cases with independent allowed verdicts and reasoning,
96 complete observations, and four sibling-selection observations. Each observation includes
the full source Product/Variant parameters in original order, selected card/evidence response,
and full ranked response where applicable. Recommendation records include the complete
synthetic source product, relation and query. Prices and URLs are bound to the actual SKU.
Runtime revision, production module SHA-256s, exact test and capture hashes, and the canonical
case-input hash are recorded in that file. Every observation checks source nonmutation.

The strict test file at capture has SHA-256
`5bac922f7f7398e4c66b9f75d50456bcb4ac5c5304a25c1fd22ad5c89bcb3dd3`;
the recorder has SHA-256
`4069cbd28feb42b7d1e343774cd105d4ac9ad14a22fb5ae294a700dfc8b3a4e6`.

## Independent expected result

SPEC F2/F3 requires preserving the requested release and selecting a suitable actual SKU.
Shared architecture defines missing metadata as unknown and requires per-SKU evidence.
An explicitly excluded release, a qualified compatibility target, or contradictory positive
and negative statements cannot prove the purchased release. For those source grammars this
audit accepts **conflict or unknown**; it does not require a universal negation parser.
Bare positive `Version=5.0` / `Year=2024` independently require match. Nonnumeric placeholders
and unrelated platform fields alone require unknown. A placeholder followed by an independent
positive release field still requires match. No expectation is derived from rank's own verdict.

These cases extend the prior work read before implementation:

- `tests/test_rank_version_precision.py`: major/dotted precision, positive contradictions,
  and title compatibility qualifiers; no explicit negative version/year source fields.
- `tests/test_sku_constraint_audit.py`, `tests/test_sku_constraint_refresh.py`: genuine frozen
  mixed-year/version witnesses and careful uncertainty for C360 mixed/range metadata.
- `docs/qa/2026-11-26-1404/README.md`: historical major-only CSP selection defect and
  Office year/suite evidence. This audit does not reopen that repaired precision defect.

## Actual cases

Each row was run through public `search`, direct `/variant-badges?q=...`, cached evidence after
`/search?q=...`, and `apply_context` on the search result. All four paths agreed on each row.
Version requests are `Synthetic Meridian version 5.0`; year requests are
`Synthetic Meridian 2024`. The only SKU title is `Synthetic Meridian`; it contains no release.

| Case | Ordered source parameters | Allowed | Actual | Result |
| --- | --- | --- | --- | --- |
| v-en-glued | Version=`not5.0` | conflict/unknown | match | defect |
| v-ru-glued | Версия=`не5.0` | conflict/unknown | match | defect |
| v-en-spaced | Version=`not 5.0` | conflict/unknown | match | defect |
| v-ru-spaced | Версия=`не 5.0` | conflict/unknown | match | defect |
| v-en-unsupported-list | Version=`unsupported releases: 5.0, 5.2` | conflict/unknown | conflict | pass |
| v-ru-unsupported-list | Версия=`не поддерживаются: 5.0, 5.2` | conflict/unknown | conflict | pass |
| v-repeated-contradiction | Version=`5.0`; Version=`not 5.0` | conflict/unknown | match | defect |
| v-reversed-contradiction | Версия=`не 5.0`; Версия=`5.0` | conflict/unknown | match | defect |
| v-qualified-target | Version=`compatible with Astra Linux 5.0` | conflict/unknown | match | defect |
| v-positive-en | Version=`5.0` | match | match | pass |
| v-positive-ru-placeholder | Версия=`не определено`; Версия=`5.0` | match | match | pass |
| v-unrelated-year-platform | Year=`2024`; Платформа=`Astra Linux 5.0` | unknown | unknown | pass |
| v-unknown-only | Версия=`не определено` | unknown | unknown | pass |
| y-en-glued | Year=`not2024` | conflict/unknown | unknown | pass |
| y-ru-glued | Год=`не2024` | conflict/unknown | unknown | pass |
| y-en-spaced | Year=`not 2024` | conflict/unknown | match | defect |
| y-ru-spaced | Год=`не 2024` | conflict/unknown | match | defect |
| y-unsupported-list | Year=`unsupported releases: 2024, 2025` | conflict/unknown | conflict | pass |
| y-repeated-contradiction | Год=`2024`; Год=`не 2024` | conflict/unknown | match | defect |
| y-qualified-target | Year=`compatible with Windows Server 2024` | conflict/unknown | match | defect |
| y-positive-en | Year=`2024` | match | match | pass |
| y-positive-ru-placeholder | Год=`не определено`; Год=`2024` | match | match | pass |
| y-unrelated-platform | Платформа=`Windows Server 2024` | unknown | unknown | pass |
| y-unknown-only | Год=`не определено` | unknown | unknown | pass |

There are 11 failing source cases × four entry paths = 44 failures. Unsupported lists already
return conflict because distinct numbers disagree; this passing result does not establish
correct polarity handling. The glued version and year asymmetry is preserved in the records.

Four additional checks cover version/year sibling selection in search and recommendations.
The negative SKU costs 1; the positive SKU costs 100. Both are available. All four incorrectly
choose `synthetic-release` (the negative SKU), instead of the independently supported
`synthetic-positive`. This proves an actual selected price/URL consequence of false confirmation.

Recommendations intentionally transfer purchase terms only. The recommendation tests request
one year from a synthetic source product and test the replacement's **own** version/year
identity. They do not demand that the requested source identity transfer to its alternative.
The returned `constraint_status` contains only `duration_months=match`; the failure is the
selected replacement SKU. Context profiles have no version/year preference. Context observations
therefore check preservation of the query verdict and source identity, not new release evidence.

## Acceptance and pending work

evidence A1: 24 cases × four public paths plus four sibling checks expose 48 false-confirmation
or selection failures; independent positive/unknown controls pass. A1 is not yet satisfied.

evidence A2: Repeated opposite assertions and compatibility targets remain strict red cases;
all source identities and ordered params are retained in exact revision records. The evidence
is complete; truthful public verdicts still require the dependency repair.

No canonical check, installation, publication or full-feed measurement was run. Lead message
4139 reserves actual R1001 for T-1368 and denies this task's canonical/publication admission.
Lead message 4151 assigns T-1407/T-1408 and requests retaining strict red tests for handoff.

gap: T-1407/T-1408 must repair bounded source-release evidence without weakening these assertions.
gap: After the repair, merge origin/main and preserve this before evidence; run focused regressions.
gap: Obtain actual-runner serial admission and pass `bash scripts/check.sh` before submission.
