# Base software offers on public rules search

`search.rank.search` keeps its public signature and card fields. Its existing
`_select_variants` accepts an optional query string, while two-argument callers
remain valid. SKU-local `_software_offer_evidence(title, license_values)` returns
commercial add-on roles and a base-licence cue. It does not evaluate new/renewal
entitlement: T-1357 retains ownership of that licence-polarity integration.
No shared wiring, API, agent, knowledge, frozen evaluation or frontend changes.

## Source witnesses

The committed `tests/fixtures/feed_sample.xml` has SHA-256
`33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678`.
These are fixture observations, not a new live price acquisition:

| AnyDesk SKU | Actual title evidence | Price | Source URL |
| --- | --- | ---: | --- |
| 402265 | `(лицензия на 1 год), Solo` | 37358 | https://store.softline.ru/anydesk/-402265/ |
| 494431 | `Standard Additional Managed Devices (bundle of 100)` | 24586 | https://store.softline.ru/anydesk/-494431/ |
| 404142 | `Additional Concurrent connection), Standard` | 49362 | https://store.softline.ru/anydesk/-404142/ |
| 404144 | `Custom Namespace), Standard` | 41738 | https://store.softline.ru/anydesk/-404144/ |

Both base and add-on witnesses have `Тип лицензии=Полная версия`. The previous
commercial ordering selected 494431 for plain `AnyDesk` because it was cheaper.
The selected offer is now 402265, with that SKU's exact price and URL, across
memory search, a fresh persisted SQLite FTS index and the real `/search` route.
The unchanged demo `app.js` renders its source price, link and SKU using the
ordinary HTTP response fields. All 11 source variants remain selectable.

## Selection policy

For software, read the selected SKU's title and licence/delivery-type parameters.
Recognize explicit additional connections, users, devices, namespaces, upgrades
and add-ons with general English/Russian commercial phrases. A title stating an
add-on overrides a generic full-version parameter. Never borrow evidence from
the product title, description or another variant. Technical-support metadata
alone is neutral; it does not mark genuine Astra offers as add-ons.

Existing version/year/edition ordering and all constraint conflicts/unknowns
precede the role preference. Among equally suitable variants, a plain request
prefers an evidenced licence over an explicit add-on when both exist. Unknown
offers retain unknown evidence. Without both base and add-on evidence, the
existing commercial ordering remains. Explicit renewal uses the existing licence
constraint evaluator and bypasses this default preference. Explicit add-on
requests prefer the corresponding role; generic `дополнение` accepts any explicit
add-on role. Stock, known price, price and SKU remain the final tie breakers.

If an add-on is selected, the existing explanation field states that the SKU
does not confirm a base licence. The rule neither creates a base SKU nor asserts
base entitlement for an unknown/add-on-only family. It leaves catalogue objects,
variant parameters, selected-SKU prices and URLs intact.

## Verification and limits

`uv run --offline --no-sync pytest -q tests/test_base_software_sku_selection.py`
passes 38 tests, covering A1 and A2. Source witnesses are independently read from
the XML. Authored unseen families exercise titles and parameters, including
fresh feed build → persisted FTS → HTTP. Genuine Astra/Office controls retain
517991/473582. Individual version, capacity, platform and term constraints and a
compound edition/renewal request override the preference. Add-on-only, unknown,
sibling evidence and source immutability controls are included. The Node DOM
test executes the unchanged real demo assets with the actual HTTP response.

Paired frozen-corpus evaluation used the same committed fixture and current
interpreter/knowledge for both arms: the original `rank.py` from main `98b5b25`
and this implementation. `search.eval.corpus` verified the frozen query hash
`c8f7c5f369a0f205c0f1249d47795555e2fd85c5c251f5383abcd9296884239c`.
`search.metrics.evaluate` received every response and the product-key → JSON
catalogue mapping. All aggregate dictionaries compared exactly equal before/after,
including coverage and denominators; these displayed values are rounded only here.

| Fixture population | Queries | Hit@1 before = after | Recall@4 before = after | Empty | Four cards |
| --- | ---: | ---: | ---: | ---: | ---: |
| Frozen dev | 466 | 0.350000 | 0.358696 | 0 | 1 |
| Frozen test | 169 | 0.203593 | 0.203593 | 0 | 1 |

This fixture omits many full-catalogue targets. Its absolute scores do not measure
full-feed quality or establish SPEC headline thresholds. No labels/splits changed.

The query interpreter already recognizes prefix forms such as
`additional connection AnyDesk` and `Custom Namespace AnyDesk`. It currently
treats some equivalent suffix forms as unavailable product identities, e.g.
`AnyDesk Additional Concurrent connection`. This existing identity-parser issue
was reported to the lead; this task does not bypass its identity guard.
No full-feed quality, performance or current live-price claim is made here.

## Audit expectation correction

On the branch containing merged main `98b5b25`, unfiltered
`bash scripts/check.sh` passed Ruff and finished with **9229 passed, 2 failed,
3 warnings in 560.15 s**. Both failures are the rank/API parametrizations of
`tests/test_price_availability_priority_audit.py::test_genuine_csp_version_and_alternative_assembly`.
At that revision, line 195 required plain `AnyDesk` to have price **24586**, the additional-device
offer's source price. The corrected base SKU has source price **37358**. The CSP
assertions earlier in that test passed. No other test failed.

The lead resolved this stale oracle in messages #6566/#6568 and assigned the
audit test to this task. Only its AnyDesk expectation changes: both existing
rank/API parametrizations independently parse raw fixture XML for base SKU
402265, confirm its licence title and assert the selected SKU, source price and
source URL. No replacement price is hardcoded. All other assertions remain.

After correction `1f569898` and clean merge `2eba2f46` of main `c2c1453`,
unfiltered `bash scripts/check.sh` passed Ruff and **9280 tests**, with three
existing Starlette deprecation warnings, in **522.23 s** (exit 0).
The focused audit and base-selection files also passed all **108 tests** in
23.86 s. The final changes after the full run only record these results here.
