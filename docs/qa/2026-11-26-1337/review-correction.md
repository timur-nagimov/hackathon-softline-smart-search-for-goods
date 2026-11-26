# Review correction for T-1106

The original report incorrectly claimed that full-catalogue observations validated
CSP5.0 before4.0 and generally matching numeric constraints. Review message1590
identified the contradiction in the retained [ranked observations](ranked-observations.json).
Those claims are withdrawn. AC-5, overall F3 ranking, its constraint-scoring row
and its matching-selected-SKU row are **broken** for this measured revision.

| Requested query | Extracted requirement | Selected SKU and explicit title evidence | Recorded runtime status | Correct assessment |
| --- | --- | --- | --- | --- |
| `крипто про csp 5.0` | version `5.0` | SKU197905, «КриптоПро CSP версии 4.0 Lic … Дистрибутив СКЗИ КриптоПро CSP версии 4.0» | `version: unknown` | Definite version contradiction; matching selection fails. |
| `КриптоПро CSP версии 5` | version `5` | Same SKU197905, explicitly version4.0 | `version: unknown` | Definite version contradiction; matching selection fails. |

The generic «Версия: другое или отсутствует» parameter does not erase the explicit
4.0 title evidence. The incorrect `unknown` label is part of the product failure.
The product-group name CSP5.0 and correct selected-SKU price/URL bindings do not
establish a matching variant. Specific successful Kaspersky user/device/term cases
remain bounded observations, not a general numeric-compliance result.

Existing **T-1123 — Select SKU versions and years from variant evidence** owns
the product fix, including mixed-version CSP and mixed-year Office variants.
No product code, test or duplicate product task is added here. This documentation
correction does not claim to verify T-1123's implementation or its unmerged work.

All raw observations, including screenshots, interpreter/ranking responses and
benchmarks, are retained unchanged. All 41 prior raw JSON, PNG and log files were
compared byte-for-byte against submitted revision `2f18de4`; all are identical.
Documentary artifact-verification metadata is refreshed separately.
SHA-256 of `ranked-observations.json` before
and after the correction:

`19ba1ca5912433af06c7f07e799e5bf289f8da12ffc17ff84135c1bf4a7e8ea7`

The refreshed [artifact verification](audit-verification.json) checks documentary
integrity and price/URL bindings. It does not test licence/version compliance.
Status counts are now 49 working / 13 broken / 24 missing across the same 86 rows.
The original measurements remain historical evidence at their recorded revisions.
Main was merged again for this resubmission; [resubmission check](check-resubmission.log)
records the required current repository check separately from the older logs.
`bash scripts/check.sh` passes ruff and all **1,123 tests in 100.43 seconds**.
Passing the current suite does not negate the retained full-catalogue CSP failure.
The [resubmission task board](task-board-resubmission.txt) confirms T-1123 already
owns this defect; no duplicate defect is listed for task creation.

DEFECTS: none
