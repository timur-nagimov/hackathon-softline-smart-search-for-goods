# Commercial configuration boundary audit — T-1066

Audited 2026-11-26 by A-1086; integration verified by A-1110 against
SPEC F4, AC-7 and AC-13.
Only `tests/test_commercial_boundary_audit.py` and this note are owned here.
Production badge/import changes belong to their respective owners.

## Provenance and existing coverage

All competitor offers, store names, purchase conditions, tax assertions and
commercial configuration added by these tests are **synthetic controls**.
They are not observations, market measurements or verified promotions.
No network requests are made and neither published knowledge array is written.

The two configuration tests read genuine catalog identity, price and parameters
from the committed `tests/fixtures/feed_sample.xml`, using `parse_feed`.
They do not edit these genuine fields. Their added commercial conditions and
competitor price are explicitly synthetic; the fixture alone cannot establish
comparable tax or competitor conditions.

Before adding tests, inspected `tests/test_badges.py`,
`tests/test_commercial_evidence.py`, `tests/test_relation_data.py`,
`src/search/badges.py`, and `scripts/refresh_commercial_evidence.py`.
Existing tests already cover missing/null/different individual offer fields,
partial nested purchase conditions, top-level/nested tax disagreement, own
capture expiry, future competitor capture, row expiry, unavailable SKU identity,
source hashes/robots, duplicate imports and the six-observation limit.
Those cases are not reproduced as separate findings here.

## Added result-based cases

| Case | Public entry point and expected result |
| --- | --- |
| Complete controls for both raw and importer-binding runtime paths | Exactly one named-store dated saving, with supporting source and date. |
| Both observations agree on USD, selected SKU remains RUR | `badges_for_variant`: no saving. |
| Both observations agree on three users, selected SKU remains two | No saving in either runtime path; agreement cannot override catalog seats. |
| Article belongs to an existing sibling SKU with otherwise identical conditions | No saving for the selected SKU. |
| Own/competitor capture at 24h ± 1 microsecond, expressed at UTC+03:00, with fresh row timestamp | Exactly 24h and 1 microsecond inside accepted; 1 microsecond outside suppressed. |
| Both observations agree on a wrong version or licence right, while genuine selected SKU and explicit raw configuration disagree | No saving; exposed D1 below, now corrected by T-1092. |

These combinations go beyond the SPEC examples without changing the frozen
query corpus or inventing real evidence. Controls deliberately use different
seat counts (five devices, two users) so those dimensions cannot mask each other.

## D1: raw comparison path ignored explicit version/licence contradiction (resolved)

Genuine selected SKU: product `group:121231`, SKU `482091`, article
`TC1000X8600DIGSKTWS00-PR12`, price 12600 RUR, available. Its unchanged fixture
parameters contain `Версия=Орел` and `Тип лицензии=Техподдержка`.

Minimal public-entry reproduction:

```sh
uv run --offline --no-sync pytest -q tests/test_commercial_boundary_audit.py -k real_sku
```

The test builds complete synthetic purchase terms and sets explicit selected
raw commercial configuration to version `Орел`, licence type `Техподдержка`.
Both offers initially agree with that configuration; the control produces one
supported synthetic named-store claim. It then changes only both offers'
`configuration.version` to `5.0`, or only `configuration.license_type` to
`Новая лицензия`. Article, currency, price, seats, term, tax and row freshness
still match. Expected: no badge. Initially observed: the same
`На 26.11.2026 дешевле предложения Synthetic audit store на 50 ₽` badge.

The original raw branch of `_catalog_matches` checked term/seats/tax/stock/purchase
conditions but ignored version and licence rights in configuration. Agreement
between two observations therefore substituted for selected-SKU consistency.
The importer-binding branch checks its explicit bound configuration; this
finding concerns the separately supported raw runtime branch, not the importer.
Two failing parameter cases represent one missing gate, not duplicate defects.
Reported to lead in messages #1469 and #1478; no production module edited.

## Validation status

Initial public audit run: **14 passed, 2 failed** (D1's version and licence
cases). Strict expected-result assertions remain enabled; no xfail or skip.
The initial full check after merging `origin/main` at `7fc7eab` passed ruff
and reported **720 passed, 2 failed** in 25.65s, solely D1.

Also ran a one-shot Python command loading `synthetic_comparison` via
`runpy.run_path` and calling `badges_for_variant`: complete control printed the
named-store dated 50 ₽ saving; changing both offer currencies to USD printed
`Contradictory currency: []`. No server or files were left running/written.

Lead assigned production correction to **T-1092** and requested dependency
blocking (messages #1479/#1482), then confirmed the reviewed fix was merged
(#1514). Resumed by merging `origin/main` at `25f82a5`, merge commit `0580949`.
The shared configuration validator now checks claims against selected-SKU
parameters and raw configuration in both runtime paths.

Final focused command:

```sh
uv run --offline --no-sync pytest -q tests/test_commercial_boundary_audit.py
```

Result: **16 passed in 2.16s**, including both formerly failing contradictions.
Final `bash scripts/check.sh`: ruff passed; **919 passed in 29.19s**.
No test assertions were changed during integration. A separate one-shot Python
invocation loaded this test file using `runpy.run_path`, called the public
`badges_for_variant` with `synthetic_comparison()`, and invoked
`test_real_sku_configuration_is_not_overridden` for each parameter. It verified:

- Complete synthetic control: the named-store dated 50 ₽ saving.
- Both currencies changed to USD: `[]`.
- Genuine SKU482091 matching control: accepted before each mutation.
- Contradictory version `5.0`: `[]`.
- Contradictory licence `Новая лицензия`: `[]`.

A1 is verified by the strict public-entry controls and suppression tests.
A2 is verified by the provenance distinction, existing coverage inventory,
novel cases and minimal defect reproduction above. No production files or
published evidence were edited by this audit; no wiring was needed.
