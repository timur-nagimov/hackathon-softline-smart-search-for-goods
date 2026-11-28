# Base software offers on public rules search

## Cross-grade, update and special-programme extension (T-1682)

SKU-local role evidence now includes Cross-grade/Crossgrade, competitive upgrade,
Russian обновление/перекрестное обновление, migration and ServiceCamp. A generic
full-version parameter cannot override those title cues. Renewal wording does
not establish a new base licence. Explicit renewal constraints still select
renewals before commercial role ordering; explicit updates and cross-grades
select their respective offers. No production rule uses SKU identifiers.

For unresolved software queries only, rank retries identity recognition after
removing these bounded commercial modifiers or «на новое рабочее место».
The residual must resolve to a catalogue software identity. A lexical brand
residual must occur entirely in the product's own name and have a matching
requested offer role in that family. Unknown edition words remain protected;
original version, platform, term and other constraints survive. The workplace
phrase adds a new-licence constraint. The original query still determines role
polarity and selection. This is private rank wiring; parser and API interfaces
are unchanged.

The committed fixture selects KSOS 503607 (full licence), Scanner 537495
(«Основная лицензия»), CryptoPro CSP 5.0 base 411620; explicit updates select
Scanner 487069 and CSP 197894. AnyDesk retains base 402265. Tests derive expected
offers, prices and URLs from XML titles rather than hardcoding ranking targets.
The TeamViewer fixture has only Business 11; a separate HTTP control reads the
genuine retained QA excerpt in `docs/qa/2026-11-26-1337/ranked-observations.json`,
including ServiceCamp and the base Business licence 272986.

The full feed was copied to an ordinary consumer-owned ignored `data/feed.xml`
and verified against independently supplied SHA-256
`27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148`.
This does not change the frozen evaluation corpus or assert full-feed metrics.
One-shot `TestClient(create_app(products=parse_feed("data/feed.xml")))` against
the real `/search` route confirmed TeamViewer Business 272986, KSOS base 503607,
Scanner primary 537495, CSP base 411620, explicit CSP update 197894 and new
workplace 411620. Short `kaspersky cross-grade` retained a source-labelled
cross-grade (Kaspersky Security for Microsoft Office 365, 130133). The command
exited normally and left no server running.
Dedicated regression coverage lives in `tests/test_base_sku_crossgrade_upgrade.py`;
the existing 58 T-1515 tests also remain required.

The first unfiltered check on code `054fc62` (with documentation-only HEAD
`6fea15b`) reported 10122 passed and 11 failed in 586.95 seconds. Lead review
independently verified the raw XML and extended task ownership (#7461/#7462)
for narrow source-witness updates, retaining the unrelated guards:

| Automatic selection witness | Previous expectation | Source-backed base expectation |
| --- | --- | --- |
| CSP 5 / 5.0 | 197894, Обновление | 411620, Полная версия |
| CSP 4.0 | 197905, Дистрибутив | 365874, Полная версия |
| Кибер Бэкап, no buyer | 530623, academic support/cross-update | 530606, academic full licence |
| Кибер Бэкап, default business buyer | 499972, commercial support/cross-update | 421471, commercial full licence |

Version precision/order, exact transport JSON, original XML price/URL, buyer
eligibility and manual selection of CSP upgrade 197894 / 4.0 SKU 197905 remain
checked. The audit's CSP arm accepts source-title `CSP 5.0` and `версии 5.0`;
new controls reject 4.0, 5.01, 5.0.1 and version evidence borrowed from description.
No archived audit response bytes or unrelated audit arms changed.
After these source-witness updates, the seven affected/base-selection suites
passed all 380 tests in 92.93 seconds (one existing Starlette warning). Latest
main `e837558` merged cleanly before the replacement full check.

Recovery in attempt T-1682-e2-a2 confirmed that the replacement check's session
37233, log and terminal result did not survive the previous attempt (#7493/#7494).
That run is unverified; it supplies no passing full-check evidence. The exact
implementation and witness commit `74a6b3ba373f5ef9cbb6845bb6cfe9db4356a8b1`
survived unchanged. Current main `88a4c55` merged cleanly as `5c99802`, preserving
both T-1291's verified catalogue-scope assertions and this task's CSP base
SKU/price/URL assertions in the transport tests. The whole task diff was reviewed.
The prior 380 affected-test and seven full-feed HTTP observations above remain
historical evidence. A fresh full check is required on this merged branch.
Its initial admission measurement found aggregate runner process-tree RSS
7,777,763,328 bytes; another expected 4.3 GB check would exceed the shared
8,000,000,000-byte budget, so no replacement was started at that measurement.

Attempt T-1682-e2-a3 verified clean inherited HEAD `0d06851`, fetched unchanged
main `88a4c55`, and reviewed all nine task paths with `git diff --check` clean.
Its fresh runner-tree measurement was 2,254,487,552 bytes; adding the expected
4.3 GB check gave 6,554,487,552 bytes. Lead #7774 nevertheless reserved the next
canonical check for T-1735 and explicitly withheld T-1682 admission; that
reservation must be included before admitting another job. No new check or
submission started. The final unfiltered check remains unverified and required.

Attempt T-1682-e2-a4 merged actual main `51888b3` cleanly as
`5dedbf10a0842b269a5ca08a89ebc9f2fa72925e`. The inherited `9b16dc9` differs from
`0d06851` only by eight documentation lines; production and transport-test bytes
remain unchanged, including both verified-fixture scope and CSP 411620 guards.
Lead #7809/#7819 admitted bounded serial base-selection tests with a complete
reserved memory envelope of 6,993,181,184 bytes (residual runner RSS plus automatic
main check, parser work and these tests), below the shared 8 GB limit.
`uv run --offline --no-sync pytest -n 0 -q tests/test_base_sku_crossgrade_upgrade.py
tests/test_base_software_sku_selection.py` exited 0: **79 passed, 1 existing
Starlette warning in 32.14 s** on that exact merged revision. The retained log
`.agflow/run/t1682-a4-bounded.log` has SHA-256
`90bc91a56b91d355bab8fc877cb9a7db245be5863ef0f5cb8b267cb0ea2833fa`.
The full check and submission remain unadmitted while higher-priority work holds
the shared capacity. This bounded result does not replace the required final
unfiltered check. No local check or submission remains running.

Attempt T-1682-e2-a8 merged actual main
`903283d6f5c6f728ad1bebe02bdfc8c9e6210000` cleanly as
`12a40162f8107a6b9f4b375461c8bb3d6b4b35de`. The complete nine-path task diff
was reviewed and `git diff --check` passed. Production rank and transport-test
bytes remain identical to `cbe9421`, preserving verified-fixture scope, CSP base
411620 and explicit manual 197894/197905 controls. Start/end input revision was
`12a40162`; the working tree stayed clean throughout the bounded run.
Lead #7951/#7952/#7956 admitted only serial fixture integration tests:
995,459,072 bytes residual + 4.3 GB automatic-check reservation + 1 GB bounded
test reservation = 6,295,459,072 bytes, below 8 GB.
The same two-suite command above exited 0: **79 passed, 1 existing Starlette
warning in 31.40 s**. Its terminal summary is retained here; the attempt-local
log `.agflow/run/t1682-a8-bounded.log` was read and hashed as SHA-256
`4811459beee122c7079259383befab30c246898fe48e5b84451d684084e7e0ad`.
Older attempt logs/full-feed files were not recovered in this checkout; their
hashes and results above are historical records, not locally verified artifacts.
The final unfiltered check remains unverified: the lead reserves the next full
slot for T-1558 and has not admitted this task's full check or submission.
No local test or submission remains running.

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
Recognize explicit additional connections, users, devices, IP addresses, workplaces,
licences, namespaces, upgrades
and add-ons with general English/Russian commercial phrases. A title stating an
add-on overrides a generic full-version parameter. Never borrow evidence from
the product title, description or another variant. Technical-support metadata
alone is neutral; it does not mark genuine Astra offers as add-ons.

Existing version/year/edition ordering and all constraint conflicts/unknowns
precede the role preference. Among equally suitable variants, a plain request
prefers an evidenced licence over an explicit add-on when both exist. Unknown
offers retain unknown evidence. Without both base and add-on evidence, the
existing commercial ordering remains. Explicit renewal uses the existing licence
constraint evaluator before applying the same base preference among equally suitable
offers. Explicit add-on
requests prefer the corresponding role; generic `дополнение` accepts any explicit
add-on role. Stock, known price, price and SKU remain the final tie breakers.

Commercial query modifiers have their own positive/negative reading: `без`, `не`,
`кроме`, `without` and `not` exclude the mentioned role rather than requesting it.
Punctuation and contrastive conjunctions end that scope; `не только` / `not only`
are not exclusions. Existing resolved product exclusions are removed first by
`positive_query`; no product-identity or new/renewal grammar is replaced here.
An excluded role loses to a non-excluded role after existing hard constraints.
If the selected SKU cannot prove the requested add-on kind, or contains an
excluded kind because no equally suitable offer avoids it, the explanation and
section explicitly require verification.

If an add-on is selected, the existing explanation field states that the SKU
does not confirm a base licence. The rule neither creates a base SKU nor asserts
base entitlement for an unknown/add-on-only family. It leaves catalogue objects,
variant parameters, selected-SKU prices and URLs intact.

## Verification and limits

`uv run --offline --no-sync pytest -q tests/test_base_software_sku_selection.py`
passes 58 tests, covering A1 and A2. Source witnesses are independently read from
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
23.86 s. Only result documentation changed between that run and submission S-1602.

## S-1602 review corrections

Review T-1663 exposed missing additional-IP vocabulary and negated add-on mentions
being read positively. Tests-first commit `29984e24` reproduced both blockers and
the related follow-ups before the correction. Additional-IP SKU 519523 is now
retained for all five reviewed explicit-IP forms across memory, persisted FTS and
HTTP. Negated AnyDesk add-on forms keep base 402265 and its exact source price/URL.
Six unseen English/Russian IP, workplace and additional-licence phrases exercise
both source and query roles, negation and separate positive clauses.

Plain `продление Сканер-ВС` now selects base renewal 487019 (7590), while explicit
additional-IP renewal selects 519524 (576), with both repeated source licence-type
parameters preserved. Review's example base renewal 486966 is a 256-asset offer
at 276000; the unconstrained renewal request can use the cheaper base renewal.
Dental4Windows 530679 remains selected when it is the only offer, with its
additional-workplace role and unconfirmed base entitlement stated honestly.
An unavailable AnyDesk user add-on is labelled as requiring verification.
These are committed fixture observations, not newly acquired live prices.

After fix `97438f95` and clean merge `4e22b920` of main `e1a6b24a`, unfiltered
`bash scripts/check.sh` passed Ruff and **9303 tests**, with three existing
Starlette deprecation warnings, in **567.27 s** (exit 0). The final dedicated
selection file passed **58 tests** in 22.44 s. Both blockers are checked against
independently parsed XML prices and URLs in all three search backends.

The paired frozen-fixture comparison was repeated against main `e1a6b24a` with
the same verified source/query hashes listed above. All official aggregate
dictionaries remained exactly equal for **466 dev + 169 test queries**, including
coverage and denominators. Top selected SKUs changed on 16 dev queries and zero
test queries. This remains fixture-only evidence, not a full-feed headline claim.
Only this validation documentation changed after the full check.
