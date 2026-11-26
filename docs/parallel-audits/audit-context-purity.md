# T-1306 synthetic context boundary and request independence

Bounded independent audit of SPEC F2/F3 and §7 through the public
`search.rank.search` → `search.context.apply_context` entry points. No production,
existing tests, catalogue rows, frozen labels, or historical evidence changed.
No new production defect was observed in these cases. This is fixture evidence,
not full-catalogue relevance, latency, website, or personalization certification.
T-1217 owns the future API/UI integration; its absence is not a defect here.
The pure function accepts caller-defined nonempty profile IDs. An ID string alone
is invalid input; resolving an unknown HTTP profile ID belongs to T-1217.

## Current restart: focused verification and serial-run gate

Attempt T-1306-e2-a3 resumed from clean `db13474` and merged origin/main
`c69a82bb36291627a11607fd590e5d3335612dc5` into exact tested revision
`d32cd2e5bb1b91bdc0ef45e96d263208899ba0a6`. The merge completed without conflicts.
The actual runner is R1001: hostname `nagimov-timur-x`, checkout
`/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1306-e2-a3`.
Runtime is Python `3.15.0`, uv `0.13.8`, with `PYTHONHASHSEED=0` for tests/replays.

- `bash scripts/install.sh --offline` exited 0; all 31 locked dependencies were present.
- `env PYTHONHASHSEED=0 uv run --offline --no-sync pytest tests/test_audit_context_purity.py tests/test_context.py -q`
  exited 0: **83 passed in 5.03s**, comprising the unchanged 25 audit and 58 context tests.
- `uv run --offline --no-sync ruff check .` exited 0, all checks passed.
- An in-memory `python -c` wrapper invoked the real one-shot
  `python tests/test_audit_context_purity.py` with the same interpreter and seed.
  It exited 0. All seven complete relevant records and full-response hashes exactly
  matched the retained positive-output JSON below. All three retained source variants
  matched their complete fixture dictionaries, and the fixture SHA-256 remained
  `33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678`.
- A second seed-0 in-memory `python -c` replay called public `search` and
  `apply_context` for the retained 13 rejected profiles and eight isolation/stale
  records. It exited 0: exact exception types/messages, complete relevant outputs
  and all eight full-response hashes matched. Deep snapshots confirmed unchanged
  caller/source inputs. The focused suite separately verified mutable same-ID
  dictionaries, A/B/A interleaving and three concurrent calls.

Current A1 passes on the exact integrated revision above; no new defect was observed.
Current A2 remains **unverified for the required unfiltered canonical check**.
Lead message #3466 confirms main `78b4dbb` passed on R1001, clearing the previous
global main gate. This does not establish R1002 operator remediation, nor a full
check on this newer integrated tree. Lead #3506 explicitly withheld R1001 admission:
T-1346, T-1253 and production T-1314 precede this audit in the serial queue. The lead
directed a committed handoff and blocking on that slot once bounded work was done.
No full suite was started and no submission was retried.

Next: obtain explicit admission for the actual runner, integrate main again if
needed, run `env PYTHONHASHSEED=0 bash scripts/check.sh` unfiltered, record exact
revision/count/exit, review the whole owned diff, commit and submit. Only this
report changes after the tested revision; the test, runtime and source bytes were
preserved during verification. Historical observations below remain unchanged.
No production/shared configuration/fixture edits or servers were involved.

## Previous restart verification and historical submission gate

Attempt T-1306-e2-a2 rechecked the clean branch at
`8cfae7b71e5b2b5e24e7e314f95ec7169647dbb7` (the runner's merge of
`4b8802592142202ccbb9726b068a3e3806ba2522` into the original audit).
Python is `3.14.7`, uv is `0.9.27`; the fixture hash remains the value below.

- `bash scripts/install.sh --offline` exited 0 and installed the 31 locked dependencies.
  An initial focused invocation before installation exited 2 because pytest was absent;
  that invocation was not a passing check.
- `env PYTHONHASHSEED=0 uv run --offline --no-sync pytest tests/test_audit_context_purity.py tests/test_context.py -q`
  exited 0: **83 passed in 2.89s** (25 dedicated audit and 58 existing context cases).
- `uv run --offline --no-sync ruff check .` exited 0, all checks passed.
- A seed-0 one-shot replay through `python tests/test_audit_context_purity.py` exited 0.
  All seven complete relevant output records, including full-response hashes, exactly
  equal the original recorded observations. All three recorded source variant dictionaries
  also equal their unchanged fixture records. The comparison ran in memory with `python -c`;
  the initial shell heredoc could not create its temporary file and did not execute Python.

The original evidence below remains historical. Submission S-1288 was refused after
the runner's merged-main check timed out at 10 minutes and dependency preparation
exited 101; the earlier local 4529-test success does not establish a passing current
integrated check. At this restart, T-1316 remains blocked on operator-owned executor
remediation. Lead rule #3165 and the T-1337 contract identify the latest main gate at
`d8dc7733d24b7b4d45601cdfde0d28ab91d967f9`, also failing with uv's Darwin NULL-object
panic/exit 101. T-1337 now owns the latest main-check investigation.

Current A1: the seven recorded passing observations reproduce on the pinned branch;
the 25 dedicated regressions still pass, with no new production failure observed.
Current A2: focused regressions and ruff pass, but a successful unfiltered canonical
check on the latest integrated tree remains **unverified**. No new heavy suite was
started under the lead's runner-contention restriction. After the external gate is
resolved, merge origin/main, coordinate the full run with the lead, run
`env PYTHONHASHSEED=0 bash scripts/check.sh`, record its actual exit, and review the
whole two-file diff before resubmission. No production, fixture, existing test,
shared script or runner configuration changed; no server was started.

## Historical revision and reproduction

Observed application revision: `e34b26438f4332638a120a73b070df3d977b3173`; audit test revision: `c69224360afa35e2c77ab04abb43dc831d404ee3`.
Python `3.14.7`, uv `0.9.27`, `PYTHONHASHSEED=0`.
The committed fixture SHA-256 is `33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678`.

Commands run from the checkout:

```sh
bash scripts/install.sh
env PYTHONHASHSEED=0 uv run --offline --no-sync pytest -q tests/test_audit_context_purity.py
env PYTHONHASHSEED=0 uv run --offline --no-sync python tests/test_audit_context_purity.py
git fetch origin main
git merge origin/main
env PYTHONHASHSEED=0 bash scripts/check.sh
```

The dedicated suite passed **25 tests** in 0.26s. The real one-shot command exited
0; all seven recorded observations also exactly matched an independent fresh
replay of the public entry points. The merge found origin/main already incorporated.

Canonical verification on the unchanged test/application tree at
`c69224360afa35e2c77ab04abb43dc831d404ee3` completed successfully:
`env PYTHONHASHSEED=0 bash scripts/check.sh` exited **0**, ruff passed, and
**4529 tests passed in 530.66s** on Python 3.14.7. The sole warning is the existing
upstream Starlette/httpx TestClient deprecation. The only later change is this
audit report. No checks were filtered, weakened, disabled or skipped. The complete
two-file diff was reviewed and `git diff --check` passed; no server was left running.

Acceptance A1: the seven independent combinations, thirteen rejected-input controls,
and absent/ABA/stale-binding observations match the stated expectations, with exact
source rows and complete relevant outputs below. No production repair handoff is needed.
Acceptance A2: all 25 new regressions pass, including altered controls and source/caller
isolation; the unfiltered canonical command completed with exit 0.

## Independently expected behavior

These combinations go beyond existing `tests/test_context.py` examples. The seven
named observations below contain the actual profile, complete understanding,
complete context metadata, all added card fields, selected SKU/URL/exact price,
and a SHA-256 of the complete output. Tests compare every original response/card
field, including variants, badges, explanations and source evidence, for equality;
these unchanged fields are not repeated in every observation. Each case uses one
intact genuine one-SKU family from the committed fixture, without editing a row.
A one-family input cannot demonstrate the four-family catalogue guarantee.

| Case | Expected independently from fixture source | Observed |
| --- | --- | --- |
| metadata-only | Valid synthetic metadata with no preferences adds no suitability verdict/evidence | Empty status/evidence |
| all-platforms-required | Windows-only Office, one PC: Windows AND Linux conflicts; two devices conflicts; user count unknown | conflict/conflict/unknown |
| genuine-multiplatform | Mail row supports Windows and Linux, 17 users and 17 PCs | All match |
| partial-explicit-override | Explicit Windows/one device wins over macOS/99 devices; additional user hint cannot gain evidence | OS/devices ignored; users unknown |
| users-do-not-override-devices | Explicit 17 users ignores profile 99 users; separate 17-device and Linux hints use selected Mail SKU | users ignored; devices/OS match |
| platform-is-not-capacity | Security row supports Windows, supplies no count evidence | OS match; users/devices unknown |
| agreeing-explicit-still-wins | Agreeing profile still cannot replace explicit Windows/one-device interpretation | Both hints ignored; empty status/evidence |

`match` describes catalogue suitability only; it is not a compatibility certificate.
The source Mail family name and selected raw SKU name differ; both are retained
exactly as supplied. Missing capacity is not zero or confirmed suitability.
The Security row has sales_notes quantity 10–14 units; those ordering conditions
do not establish a licensed user/device count and must not fill missing evidence.

Additional independent controls:

- Absent profile returns a deeply independent, exactly equal snapshot. Editing its
  query constraints, nested SKU parameters and recommendations leaves input intact.
- Empty/unrecognized/malformed profiles raise `ValueError` before touching response,
  catalogue or profile. Reusing a corrected copy of the same dictionary succeeds;
  the no-profile request still returns the original payload. Complete exceptions below.
- Same profile ID reused with Linux/17 → Windows+Linux/99 → Linux/17 preserves
  the earlier ignored OS list. Three bounded concurrent A/B/A calls on two genuine
  responses return independent correct outputs. Mutating returned evidence/preferences
  cannot affect source objects, the shared dictionary, or another result.
- Synthetic tampering changes only serialized `currency`, `description`, or
  `available` on a copied Office variant. Valid control gives `{os: match, devices:
  match}`. Each altered control gives `{os: unknown, devices: unknown}`, empty
  evidence, and no positive suitability claim. This proves that family/SKU labels
  alone cannot certify a stale displayed row. Genuine catalogue rows stay unchanged.

All these controls assert the input response and catalogue remain equal to their
pre-call deep snapshots. Invalid-input controls distinguish rejection from a valid
unknown verdict; no unavailable external evidence is replaced with a positive claim.
No retrieval/validator implementation is reproduced in this audit.

## Genuine selected-source rows

The exact variants below supply URLs, ordered parameters, raw names/descriptions,
amounts/currency and date provenance. They are fixture observations from the
2026-11-25 catalogue snapshot, not observations of current website conditions.

```json
[
  {
    "product_key": "group:124091",
    "variant": {
      "sku": "130063",
      "name": "Kaspersky Security для Microsoft Office 365 лицензия на 1 год. Количество почтовых ящиков",
      "url": "https://store.softline.ru/kaspersky/kl4312rakfs-130063/",
      "price": 2829.6,
      "oldprice": null,
      "currency": "RUR",
      "available": true,
      "params": [
        {
          "name": "Срок действия",
          "value": "12 мес.",
          "unit": null
        },
        {
          "name": "Способ доставки",
          "value": "Электронный",
          "unit": null
        },
        {
          "name": "Тип лицензии",
          "value": "Полная версия",
          "unit": null
        },
        {
          "name": "Тип организации",
          "value": "Коммерческая",
          "unit": null
        },
        {
          "name": "Пользователь",
          "value": "Юрлицо",
          "unit": null
        },
        {
          "name": "Пользователь",
          "value": "Физлицо",
          "unit": null
        },
        {
          "name": "Тип продукта",
          "value": "софт",
          "unit": null
        },
        {
          "name": "Тип поставки",
          "value": "электронная",
          "unit": null
        }
      ],
      "picture": "https://img.softline.com/mcf/5c86cf152f34a582c3d3c38d9b10a78c/51a96660ce61b51a9a02/scale-dec-168x168.png",
      "vendor_code": "KL4312RAKFS",
      "description": "Срок действия: 12 мес. • Платформа: Windows • Тип лицензии: полная версия • Тип клиента: физлицо, юрлицо",
      "raw_fields": {
        "attributes": {
          "id": "130063",
          "group_id": "124091",
          "available": "true"
        },
        "fields": {
          "name": [
            "Kaspersky Security для Microsoft Office 365 лицензия на 1 год. Количество почтовых ящиков"
          ],
          "vendor": [
            "«Лаборатория Касперского»"
          ],
          "vendorUrl": [
            "https://store.softline.ru/kaspersky/"
          ],
          "vendorCode": [
            "KL4312RAKFS"
          ],
          "url": [
            "https://store.softline.ru/kaspersky/kl4312rakfs-130063/"
          ],
          "price": [
            "2829.60"
          ],
          "currencyId": [
            "RUR"
          ],
          "categoryId": [
            "650"
          ],
          "picture": [
            "https://img.softline.com/mcf/5c86cf152f34a582c3d3c38d9b10a78c/51a96660ce61b51a9a02/scale-dec-168x168.png"
          ],
          "delivery": [
            "false"
          ],
          "pickup": [
            "false"
          ],
          "description": [
            "Срок действия: 12 мес. • Платформа: Windows • Тип лицензии: полная версия • Тип клиента: физлицо, юрлицо"
          ],
          "sales_notes": [
            "Кол-во от 10 до 14 шт. "
          ],
          "group_id": [
            "124091"
          ]
        }
      }
    },
    "catalogue_date": "2026-11-25 14:12"
  },
  {
    "product_key": "group:4115",
    "variant": {
      "sku": "228712",
      "name": "Доктор Веб Антивирус + Центр Управления лицензия на 1 год на 1 год на 17 ПК",
      "url": "https://store.softline.ru/drweb/lbp-ac-12m-17-a3-228712/",
      "price": 23684.3,
      "oldprice": null,
      "currency": "RUR",
      "available": true,
      "params": [
        {
          "name": "Способ доставки",
          "value": "Электронный",
          "unit": null
        },
        {
          "name": "К-во пользователей до",
          "value": "17",
          "unit": null
        },
        {
          "name": "Пользователь",
          "value": "Юрлицо",
          "unit": null
        },
        {
          "name": "Срок действия",
          "value": "12 мес.",
          "unit": null
        },
        {
          "name": "Тип лицензии",
          "value": "Базовая",
          "unit": null
        },
        {
          "name": "Тип организации",
          "value": "Коммерческая",
          "unit": null
        },
        {
          "name": "Тип продукта",
          "value": "софт",
          "unit": null
        },
        {
          "name": "Тип поставки",
          "value": "электронная",
          "unit": null
        }
      ],
      "picture": "https://img.softline.com/mcf/8686f1eefbfa17e22bf74ee016403294/49132663a1f754913501/scale-dec-168x168.jpg",
      "vendor_code": "LBP-AC-12M-17-A3",
      "description": "Срок действия: 12 мес. • Платформа: CentOS/FreeBSD/Linux/MS Windows Server 2008/MS Windows Server 2008 R2/Red Hat Enterprise Linux/Windows Server 2012/Windows Server 2012 R2/Windows Server 2016/Windows Server 2019 • Тип лицензии: базовая • Тип клиента: юрлицо",
      "raw_fields": {
        "attributes": {
          "id": "228712",
          "group_id": "4115",
          "available": "true"
        },
        "fields": {
          "name": [
            "Доктор Веб Антивирус + Центр Управления лицензия на 1 год на 1 год на 17 ПК"
          ],
          "vendor": [
            "Доктор Веб"
          ],
          "vendorUrl": [
            "https://store.softline.ru/drweb/"
          ],
          "vendorCode": [
            "LBP-AC-12M-17-A3"
          ],
          "url": [
            "https://store.softline.ru/drweb/lbp-ac-12m-17-a3-228712/"
          ],
          "price": [
            "23684.30"
          ],
          "currencyId": [
            "RUR"
          ],
          "categoryId": [
            "650"
          ],
          "picture": [
            "https://img.softline.com/mcf/8686f1eefbfa17e22bf74ee016403294/49132663a1f754913501/scale-dec-168x168.jpg"
          ],
          "delivery": [
            "false"
          ],
          "pickup": [
            "false"
          ],
          "description": [
            "Срок действия: 12 мес. • Платформа: CentOS/FreeBSD/Linux/MS Windows Server 2008/MS Windows Server 2008 R2/Red Hat Enterprise Linux/Windows Server 2012/Windows Server 2012 R2/Windows Server 2016/Windows Server 2019 • Тип лицензии: базовая • Тип клиента: юрлицо"
          ],
          "sales_notes": [
            "Кол-во от 1 до 1 шт. "
          ],
          "group_id": [
            "4115"
          ]
        }
      }
    },
    "catalogue_date": "2026-11-25 14:12"
  },
  {
    "product_key": "group:391338",
    "variant": {
      "sku": "473582",
      "name": "Microsoft Office для дома и бизнеса 2024, Электронная лицензия на 1 ПК, бессрочная",
      "url": "https://store.softline.ru/microsoft/ep2-06605-473582/",
      "price": 36584.0,
      "oldprice": null,
      "currency": "RUR",
      "available": true,
      "params": [
        {
          "name": "Способ доставки",
          "value": "Электронный",
          "unit": null
        },
        {
          "name": "Язык интерфейса",
          "value": "Русская версия",
          "unit": null
        },
        {
          "name": "Тип лицензии",
          "value": "Full",
          "unit": null
        },
        {
          "name": "Тип продукта",
          "value": "софт",
          "unit": null
        },
        {
          "name": "Тип поставки",
          "value": "электронная",
          "unit": null
        }
      ],
      "picture": "https://img.softline.com/mcf/9750454e02f952df82b7e776ce69c4a1/c7e8967111894c7e8d01/scale-dec-168x168.jpg",
      "vendor_code": "EP2-06605",
      "description": "Язык интерфейса: русская версия • Платформа: Windows • Минимальная покупка: от 1 шт.",
      "raw_fields": {
        "attributes": {
          "id": "473582",
          "group_id": "391338",
          "available": "true"
        },
        "fields": {
          "name": [
            "Microsoft Office для дома и бизнеса 2024, Электронная лицензия на 1 ПК, бессрочная"
          ],
          "vendor": [
            "Программы и лицензии Microsoft Corporation"
          ],
          "vendorUrl": [
            "https://store.softline.ru/microsoft/"
          ],
          "vendorCode": [
            "EP2-06605"
          ],
          "url": [
            "https://store.softline.ru/microsoft/ep2-06605-473582/"
          ],
          "price": [
            "36584"
          ],
          "currencyId": [
            "RUR"
          ],
          "categoryId": [
            "1145"
          ],
          "picture": [
            "https://img.softline.com/mcf/9750454e02f952df82b7e776ce69c4a1/c7e8967111894c7e8d01/scale-dec-168x168.jpg"
          ],
          "delivery": [
            "false"
          ],
          "pickup": [
            "false"
          ],
          "description": [
            "Язык интерфейса: русская версия • Платформа: Windows • Минимальная покупка: от 1 шт."
          ],
          "group_id": [
            "391338"
          ]
        }
      }
    },
    "catalogue_date": "2026-11-25 14:12"
  }
]
```

## Complete relevant positive outputs

```json
[
  {
    "case": "metadata-only",
    "query": "Microsoft Office 2024 для дома и бизнеса",
    "profile": {
      "schema_version": 1,
      "id": "synthetic-purity-audit",
      "label": "Синтетический аудит независимости запросов",
      "synthetic": true
    },
    "expected_status": {},
    "context": {
      "profile_id": "synthetic-purity-audit",
      "label": "Синтетический аудит независимости запросов",
      "synthetic": true,
      "applied_preferences": {},
      "ignored_preferences": {},
      "limits": [
        "Синтетический сценарий закупки; это не сведения о реальном клиенте или заказах.",
        "Оценивается только уже выбранный SKU; набор товаров и смысл запроса сохранены.",
        "Данные каталога об ОС не являются сертификатом совместимости."
      ]
    },
    "understanding": {
      "normalized": "microsoft office 2024 для дома и бизнеса",
      "intent": "product",
      "entities": [
        {
          "kind": "product",
          "product_key": "group:391338",
          "name": "Microsoft Office 2024 для дома и бизнеса",
          "matched": "microsoft office 2024 для дома и бизнеса",
          "mechanism": "exact"
        }
      ],
      "constraints": {
        "year": 2024
      },
      "mechanisms": [
        "normalization",
        "exact"
      ],
      "sources": []
    },
    "card": {
      "product_key": "group:391338",
      "selected_sku": "473582",
      "url": "https://store.softline.ru/microsoft/ep2-06605-473582/",
      "price": 36584.0,
      "context_status": {},
      "context_evidence": {},
      "context_explanation": "Синтетический контекст «Синтетический аудит независимости запросов». Нет дополнительных предпочтений. Оценка по каталогу, без утверждения сертифицированной совместимости."
    },
    "full_original_payload_preserved": true,
    "response_sha256": "9c99bed0e946018109287ecd196ccc7a964eef3235d752aab15c0920cf00a35c"
  },
  {
    "case": "all-platforms-required",
    "query": "Microsoft Office 2024 для дома и бизнеса",
    "profile": {
      "schema_version": 1,
      "id": "synthetic-purity-audit",
      "label": "Синтетический аудит независимости запросов",
      "synthetic": true,
      "preferred_os": [
        "Windows",
        "Linux"
      ],
      "devices": 2,
      "users": 17
    },
    "expected_status": {
      "os": "conflict",
      "devices": "conflict",
      "users": "unknown"
    },
    "context": {
      "profile_id": "synthetic-purity-audit",
      "label": "Синтетический аудит независимости запросов",
      "synthetic": true,
      "applied_preferences": {
        "os": [
          "Windows",
          "Linux"
        ],
        "users": 17,
        "devices": 2
      },
      "ignored_preferences": {},
      "limits": [
        "Синтетический сценарий закупки; это не сведения о реальном клиенте или заказах.",
        "Оценивается только уже выбранный SKU; набор товаров и смысл запроса сохранены.",
        "Данные каталога об ОС не являются сертификатом совместимости."
      ]
    },
    "understanding": {
      "normalized": "microsoft office 2024 для дома и бизнеса",
      "intent": "product",
      "entities": [
        {
          "kind": "product",
          "product_key": "group:391338",
          "name": "Microsoft Office 2024 для дома и бизнеса",
          "matched": "microsoft office 2024 для дома и бизнеса",
          "mechanism": "exact"
        }
      ],
      "constraints": {
        "year": 2024
      },
      "mechanisms": [
        "normalization",
        "exact"
      ],
      "sources": []
    },
    "card": {
      "product_key": "group:391338",
      "selected_sku": "473582",
      "url": "https://store.softline.ru/microsoft/ep2-06605-473582/",
      "price": 36584.0,
      "context_status": {
        "os": "conflict",
        "users": "unknown",
        "devices": "conflict"
      },
      "context_evidence": {
        "source": "каталог",
        "product_key": "group:391338",
        "sku": "473582",
        "name": "Microsoft Office для дома и бизнеса 2024, Электронная лицензия на 1 ПК, бессрочная",
        "description": "Язык интерфейса: русская версия • Платформа: Windows • Минимальная покупка: от 1 шт.",
        "params": [
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Язык интерфейса",
            "value": "Русская версия",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Full",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      },
      "context_explanation": "Синтетический контекст «Синтетический аудит независимости запросов». ОС: Windows, Linux — противоречит данным выбранного SKU; пользователи: 17 — данных выбранного SKU недостаточно; устройства: 2 — противоречит данным выбранного SKU. Оценка по каталогу, без утверждения сертифицированной совместимости."
    },
    "full_original_payload_preserved": true,
    "response_sha256": "a3c03ea5571b556eeef0fca50b6c7189f3e5af42aaad4d306f5eda71066d9dd6"
  },
  {
    "case": "genuine-multiplatform",
    "query": "Dr.Web Mail Security Suite",
    "profile": {
      "schema_version": 1,
      "id": "synthetic-purity-audit",
      "label": "Синтетический аудит независимости запросов",
      "synthetic": true,
      "preferred_os": [
        "Windows",
        "Linux"
      ],
      "users": 17,
      "devices": 17
    },
    "expected_status": {
      "os": "match",
      "users": "match",
      "devices": "match"
    },
    "context": {
      "profile_id": "synthetic-purity-audit",
      "label": "Синтетический аудит независимости запросов",
      "synthetic": true,
      "applied_preferences": {
        "os": [
          "Windows",
          "Linux"
        ],
        "users": 17,
        "devices": 17
      },
      "ignored_preferences": {},
      "limits": [
        "Синтетический сценарий закупки; это не сведения о реальном клиенте или заказах.",
        "Оценивается только уже выбранный SKU; набор товаров и смысл запроса сохранены.",
        "Данные каталога об ОС не являются сертификатом совместимости."
      ]
    },
    "understanding": {
      "normalized": "dr web mail security suite",
      "intent": "product",
      "entities": [
        {
          "kind": "product",
          "product_key": "group:4115",
          "name": "Dr.Web Mail Security Suite",
          "matched": "dr web mail security suite",
          "mechanism": "exact"
        }
      ],
      "constraints": {},
      "mechanisms": [
        "normalization",
        "exact"
      ],
      "sources": []
    },
    "card": {
      "product_key": "group:4115",
      "selected_sku": "228712",
      "url": "https://store.softline.ru/drweb/lbp-ac-12m-17-a3-228712/",
      "price": 23684.3,
      "context_status": {
        "os": "match",
        "users": "match",
        "devices": "match"
      },
      "context_evidence": {
        "source": "каталог",
        "product_key": "group:4115",
        "sku": "228712",
        "name": "Доктор Веб Антивирус + Центр Управления лицензия на 1 год на 1 год на 17 ПК",
        "description": "Срок действия: 12 мес. • Платформа: CentOS/FreeBSD/Linux/MS Windows Server 2008/MS Windows Server 2008 R2/Red Hat Enterprise Linux/Windows Server 2012/Windows Server 2012 R2/Windows Server 2016/Windows Server 2019 • Тип лицензии: базовая • Тип клиента: юрлицо",
        "params": [
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "К-во пользователей до",
            "value": "17",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "Юрлицо",
            "unit": null
          },
          {
            "name": "Срок действия",
            "value": "12 мес.",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Базовая",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      },
      "context_explanation": "Синтетический контекст «Синтетический аудит независимости запросов». ОС: Windows, Linux — подтверждено данными выбранного SKU; пользователи: 17 — подтверждено данными выбранного SKU; устройства: 17 — подтверждено данными выбранного SKU. Оценка по каталогу, без утверждения сертифицированной совместимости."
    },
    "full_original_payload_preserved": true,
    "response_sha256": "4c8e1c643eff69ef5862b3b4125fa2c70a77cc6d5ea9c53d3df93f1ba3a7c20f"
  },
  {
    "case": "partial-explicit-override",
    "query": "Microsoft Office 2024 для дома и бизнеса на Windows на 1 устройство",
    "profile": {
      "schema_version": 1,
      "id": "synthetic-purity-audit",
      "label": "Синтетический аудит независимости запросов",
      "synthetic": true,
      "preferred_os": [
        "macOS"
      ],
      "devices": 99,
      "users": 17
    },
    "expected_status": {
      "users": "unknown"
    },
    "context": {
      "profile_id": "synthetic-purity-audit",
      "label": "Синтетический аудит независимости запросов",
      "synthetic": true,
      "applied_preferences": {
        "users": 17
      },
      "ignored_preferences": {
        "os": {
          "value": [
            "macOS"
          ],
          "reason": "explicit_query"
        },
        "devices": {
          "value": 99,
          "reason": "explicit_query"
        }
      },
      "limits": [
        "Синтетический сценарий закупки; это не сведения о реальном клиенте или заказах.",
        "Оценивается только уже выбранный SKU; набор товаров и смысл запроса сохранены.",
        "Данные каталога об ОС не являются сертификатом совместимости."
      ]
    },
    "understanding": {
      "normalized": "microsoft office 2024 для дома и бизнеса на windows на 1 устройство",
      "intent": "product",
      "entities": [
        {
          "kind": "product",
          "product_key": "group:391338",
          "name": "Microsoft Office 2024 для дома и бизнеса",
          "matched": "microsoft office 2024 для дома и бизнеса",
          "mechanism": "exact"
        }
      ],
      "constraints": {
        "year": 2024,
        "devices": 1,
        "os": [
          "Windows"
        ]
      },
      "mechanisms": [
        "normalization",
        "exact"
      ],
      "sources": []
    },
    "card": {
      "product_key": "group:391338",
      "selected_sku": "473582",
      "url": "https://store.softline.ru/microsoft/ep2-06605-473582/",
      "price": 36584.0,
      "context_status": {
        "users": "unknown"
      },
      "context_evidence": {
        "source": "каталог",
        "product_key": "group:391338",
        "sku": "473582",
        "name": "Microsoft Office для дома и бизнеса 2024, Электронная лицензия на 1 ПК, бессрочная",
        "description": "Язык интерфейса: русская версия • Платформа: Windows • Минимальная покупка: от 1 шт.",
        "params": [
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Язык интерфейса",
            "value": "Русская версия",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Full",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      },
      "context_explanation": "Синтетический контекст «Синтетический аудит независимости запросов». пользователи: 17 — данных выбранного SKU недостаточно. Явные условия запроса имеют приоритет. Оценка по каталогу, без утверждения сертифицированной совместимости."
    },
    "full_original_payload_preserved": true,
    "response_sha256": "b87d6d630e7ad7b6a1c7876203f84b4767cda59ae2681008857ba11401296dd3"
  },
  {
    "case": "users-do-not-override-devices",
    "query": "Dr.Web Mail Security Suite на 17 пользователей",
    "profile": {
      "schema_version": 1,
      "id": "synthetic-purity-audit",
      "label": "Синтетический аудит независимости запросов",
      "synthetic": true,
      "preferred_os": [
        "Linux"
      ],
      "users": 99,
      "devices": 17
    },
    "expected_status": {
      "os": "match",
      "devices": "match"
    },
    "context": {
      "profile_id": "synthetic-purity-audit",
      "label": "Синтетический аудит независимости запросов",
      "synthetic": true,
      "applied_preferences": {
        "os": [
          "Linux"
        ],
        "devices": 17
      },
      "ignored_preferences": {
        "users": {
          "value": 99,
          "reason": "explicit_query"
        }
      },
      "limits": [
        "Синтетический сценарий закупки; это не сведения о реальном клиенте или заказах.",
        "Оценивается только уже выбранный SKU; набор товаров и смысл запроса сохранены.",
        "Данные каталога об ОС не являются сертификатом совместимости."
      ]
    },
    "understanding": {
      "normalized": "dr web mail security suite на 17 пользователей",
      "intent": "product",
      "entities": [
        {
          "kind": "product",
          "product_key": "group:4115",
          "name": "Dr.Web Mail Security Suite",
          "matched": "dr web mail security suite",
          "mechanism": "exact"
        }
      ],
      "constraints": {
        "users": 17
      },
      "mechanisms": [
        "normalization",
        "exact"
      ],
      "sources": []
    },
    "card": {
      "product_key": "group:4115",
      "selected_sku": "228712",
      "url": "https://store.softline.ru/drweb/lbp-ac-12m-17-a3-228712/",
      "price": 23684.3,
      "context_status": {
        "os": "match",
        "devices": "match"
      },
      "context_evidence": {
        "source": "каталог",
        "product_key": "group:4115",
        "sku": "228712",
        "name": "Доктор Веб Антивирус + Центр Управления лицензия на 1 год на 1 год на 17 ПК",
        "description": "Срок действия: 12 мес. • Платформа: CentOS/FreeBSD/Linux/MS Windows Server 2008/MS Windows Server 2008 R2/Red Hat Enterprise Linux/Windows Server 2012/Windows Server 2012 R2/Windows Server 2016/Windows Server 2019 • Тип лицензии: базовая • Тип клиента: юрлицо",
        "params": [
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "К-во пользователей до",
            "value": "17",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "Юрлицо",
            "unit": null
          },
          {
            "name": "Срок действия",
            "value": "12 мес.",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Базовая",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      },
      "context_explanation": "Синтетический контекст «Синтетический аудит независимости запросов». ОС: Linux — подтверждено данными выбранного SKU; устройства: 17 — подтверждено данными выбранного SKU. Явные условия запроса имеют приоритет. Оценка по каталогу, без утверждения сертифицированной совместимости."
    },
    "full_original_payload_preserved": true,
    "response_sha256": "6203c4eff232ce972c6b5b8cb1062459a054bd3b571c5b9fe78803a63e2c950e"
  },
  {
    "case": "platform-is-not-capacity",
    "query": "Kaspersky Security для Microsoft Office 365",
    "profile": {
      "schema_version": 1,
      "id": "synthetic-purity-audit",
      "label": "Синтетический аудит независимости запросов",
      "synthetic": true,
      "preferred_os": [
        "Windows"
      ],
      "users": 17,
      "devices": 17
    },
    "expected_status": {
      "os": "match",
      "users": "unknown",
      "devices": "unknown"
    },
    "context": {
      "profile_id": "synthetic-purity-audit",
      "label": "Синтетический аудит независимости запросов",
      "synthetic": true,
      "applied_preferences": {
        "os": [
          "Windows"
        ],
        "users": 17,
        "devices": 17
      },
      "ignored_preferences": {},
      "limits": [
        "Синтетический сценарий закупки; это не сведения о реальном клиенте или заказах.",
        "Оценивается только уже выбранный SKU; набор товаров и смысл запроса сохранены.",
        "Данные каталога об ОС не являются сертификатом совместимости."
      ]
    },
    "understanding": {
      "normalized": "kaspersky security для microsoft office 365",
      "intent": "product",
      "entities": [
        {
          "kind": "product",
          "product_key": "group:124091",
          "name": "Kaspersky Security для Microsoft Office 365",
          "matched": "kaspersky security для microsoft office 365",
          "mechanism": "exact"
        }
      ],
      "constraints": {},
      "mechanisms": [
        "normalization",
        "exact"
      ],
      "sources": []
    },
    "card": {
      "product_key": "group:124091",
      "selected_sku": "130063",
      "url": "https://store.softline.ru/kaspersky/kl4312rakfs-130063/",
      "price": 2829.6,
      "context_status": {
        "os": "match",
        "users": "unknown",
        "devices": "unknown"
      },
      "context_evidence": {
        "source": "каталог",
        "product_key": "group:124091",
        "sku": "130063",
        "name": "Kaspersky Security для Microsoft Office 365 лицензия на 1 год. Количество почтовых ящиков",
        "description": "Срок действия: 12 мес. • Платформа: Windows • Тип лицензии: полная версия • Тип клиента: физлицо, юрлицо",
        "params": [
          {
            "name": "Срок действия",
            "value": "12 мес.",
            "unit": null
          },
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Полная версия",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "Юрлицо",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "Физлицо",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      },
      "context_explanation": "Синтетический контекст «Синтетический аудит независимости запросов». ОС: Windows — подтверждено данными выбранного SKU; пользователи: 17 — данных выбранного SKU недостаточно; устройства: 17 — данных выбранного SKU недостаточно. Оценка по каталогу, без утверждения сертифицированной совместимости."
    },
    "full_original_payload_preserved": true,
    "response_sha256": "181411dd810ff6170ac1c64f6abc4ae5ca3265b83fbbc35d2546f27eedf5be44"
  },
  {
    "case": "agreeing-explicit-still-wins",
    "query": "Microsoft Office 2024 для дома и бизнеса на Windows на 1 устройство",
    "profile": {
      "schema_version": 1,
      "id": "synthetic-purity-audit",
      "label": "Синтетический аудит независимости запросов",
      "synthetic": true,
      "preferred_os": [
        "Windows"
      ],
      "devices": 1
    },
    "expected_status": {},
    "context": {
      "profile_id": "synthetic-purity-audit",
      "label": "Синтетический аудит независимости запросов",
      "synthetic": true,
      "applied_preferences": {},
      "ignored_preferences": {
        "os": {
          "value": [
            "Windows"
          ],
          "reason": "explicit_query"
        },
        "devices": {
          "value": 1,
          "reason": "explicit_query"
        }
      },
      "limits": [
        "Синтетический сценарий закупки; это не сведения о реальном клиенте или заказах.",
        "Оценивается только уже выбранный SKU; набор товаров и смысл запроса сохранены.",
        "Данные каталога об ОС не являются сертификатом совместимости."
      ]
    },
    "understanding": {
      "normalized": "microsoft office 2024 для дома и бизнеса на windows на 1 устройство",
      "intent": "product",
      "entities": [
        {
          "kind": "product",
          "product_key": "group:391338",
          "name": "Microsoft Office 2024 для дома и бизнеса",
          "matched": "microsoft office 2024 для дома и бизнеса",
          "mechanism": "exact"
        }
      ],
      "constraints": {
        "year": 2024,
        "devices": 1,
        "os": [
          "Windows"
        ]
      },
      "mechanisms": [
        "normalization",
        "exact"
      ],
      "sources": []
    },
    "card": {
      "product_key": "group:391338",
      "selected_sku": "473582",
      "url": "https://store.softline.ru/microsoft/ep2-06605-473582/",
      "price": 36584.0,
      "context_status": {},
      "context_evidence": {},
      "context_explanation": "Синтетический контекст «Синтетический аудит независимости запросов». Нет дополнительных предпочтений. Явные условия запроса имеют приоритет. Оценка по каталогу, без утверждения сертифицированной совместимости."
    },
    "full_original_payload_preserved": true,
    "response_sha256": "605b981991cb491a460c73b4a6e1faa8927b40c3fcbe912e2046eaec1d57390d"
  }
]
```

## Rejected-input outputs

All use the Office query above on the same unchanged genuine row.

```json
[
  {
    "profile_repr": "{}",
    "exception": "ValueError",
    "message": "Profile requires schema_version=1, id, label and synthetic=true"
  },
  {
    "profile_repr": "[]",
    "exception": "ValueError",
    "message": "Profile must contain only the documented synthetic scenario fields"
  },
  {
    "profile_repr": "'synthetic-purity-audit'",
    "exception": "ValueError",
    "message": "Profile must contain only the documented synthetic scenario fields"
  },
  {
    "profile_repr": "False",
    "exception": "ValueError",
    "message": "Profile must contain only the documented synthetic scenario fields"
  },
  {
    "profile_repr": "{'schema_version': 1, 'id': ' \\t', 'label': 'Синтетический аудит независимости запросов', 'synthetic': True}",
    "exception": "ValueError",
    "message": "Profile requires schema_version=1, id, label and synthetic=true"
  },
  {
    "profile_repr": "{'schema_version': 1, 'id': 'synthetic-purity-audit', 'label': '\\n', 'synthetic': True}",
    "exception": "ValueError",
    "message": "Profile requires schema_version=1, id, label and synthetic=true"
  },
  {
    "profile_repr": "{'schema_version': 1.0, 'id': 'synthetic-purity-audit', 'label': 'Синтетический аудит независимости запросов', 'synthetic': True}",
    "exception": "ValueError",
    "message": "Profile requires schema_version=1, id, label and synthetic=true"
  },
  {
    "profile_repr": "{'schema_version': 1, 'id': 'synthetic-purity-audit', 'label': 'Синтетический аудит независимости запросов', 'synthetic': 1}",
    "exception": "ValueError",
    "message": "Profile requires schema_version=1, id, label and synthetic=true"
  },
  {
    "profile_repr": "{'schema_version': 1, 'id': 'synthetic-purity-audit', 'label': 'Синтетический аудит независимости запросов', 'synthetic': True, 'preferred_os': ('Windows',)}",
    "exception": "ValueError",
    "message": "preferred_os must be a nonempty list of supported OS names"
  },
  {
    "profile_repr": "{'schema_version': 1, 'id': 'synthetic-purity-audit', 'label': 'Синтетический аудит независимости запросов', 'synthetic': True, 'preferred_os': ['Windows', None]}",
    "exception": "ValueError",
    "message": "preferred_os must be a nonempty list of supported OS names"
  },
  {
    "profile_repr": "{'schema_version': 1, 'id': 'synthetic-purity-audit', 'label': 'Синтетический аудит независимости запросов', 'synthetic': True, 'segment': 'business'}",
    "exception": "ValueError",
    "message": "Profile must contain only the documented synthetic scenario fields"
  },
  {
    "profile_repr": "{'schema_version': 1, 'id': 'synthetic-purity-audit', 'label': 'Синтетический аудит независимости запросов', 'synthetic': True, 'devices': '17'}",
    "exception": "ValueError",
    "message": "devices must be a positive integer"
  },
  {
    "profile_repr": "{'schema_version': 1, 'id': 'synthetic-purity-audit', 'label': 'Синтетический аудит независимости запросов', 'synthetic': True, 'users': None}",
    "exception": "ValueError",
    "message": "users must be a positive integer"
  }
]
```

## Complete relevant isolation and stale-binding outputs

Observed on the same pinned application/test revisions above. ABA first/repeated
response hashes are identical; the tests also mutate returned nested structures
and verify fresh replay and three concurrent calls remain independent. Original
responses, profiles and genuine catalogue rows remain unchanged by these calls.

```json
[
  {
    "case": "absent-profile",
    "query": "Dr.Web Mail Security Suite на 17 пользователей",
    "profile": null,
    "understanding": {
      "normalized": "dr web mail security suite на 17 пользователей",
      "intent": "product",
      "entities": [
        {
          "kind": "product",
          "product_key": "group:4115",
          "name": "Dr.Web Mail Security Suite",
          "matched": "dr web mail security suite",
          "mechanism": "exact"
        }
      ],
      "constraints": {
        "users": 17
      },
      "mechanisms": [
        "normalization",
        "exact"
      ],
      "sources": []
    },
    "context": null,
    "cards": [
      {
        "product_key": "group:4115",
        "selected_sku": "228712",
        "url": "https://store.softline.ru/drweb/lbp-ac-12m-17-a3-228712/",
        "price": 23684.3
      }
    ],
    "response_sha256": "e2158cd59e3c74402f5d223569e3f8ec2cea9943c2643960e320354355c23e51"
  },
  {
    "case": "ABA-first-A",
    "query": "Microsoft Office 2024 для дома и бизнеса на Windows",
    "profile": {
      "schema_version": 1,
      "id": "synthetic-purity-audit",
      "label": "Синтетический аудит независимости запросов",
      "synthetic": true,
      "preferred_os": [
        "Linux"
      ],
      "users": 17
    },
    "understanding": {
      "normalized": "microsoft office 2024 для дома и бизнеса на windows",
      "intent": "product",
      "entities": [
        {
          "kind": "product",
          "product_key": "group:391338",
          "name": "Microsoft Office 2024 для дома и бизнеса",
          "matched": "microsoft office 2024 для дома и бизнеса",
          "mechanism": "exact"
        }
      ],
      "constraints": {
        "year": 2024,
        "os": [
          "Windows"
        ]
      },
      "mechanisms": [
        "normalization",
        "exact"
      ],
      "sources": []
    },
    "context": {
      "profile_id": "synthetic-purity-audit",
      "label": "Синтетический аудит независимости запросов",
      "synthetic": true,
      "applied_preferences": {
        "users": 17
      },
      "ignored_preferences": {
        "os": {
          "value": [
            "Linux"
          ],
          "reason": "explicit_query"
        }
      },
      "limits": [
        "Синтетический сценарий закупки; это не сведения о реальном клиенте или заказах.",
        "Оценивается только уже выбранный SKU; набор товаров и смысл запроса сохранены.",
        "Данные каталога об ОС не являются сертификатом совместимости."
      ]
    },
    "cards": [
      {
        "product_key": "group:391338",
        "selected_sku": "473582",
        "url": "https://store.softline.ru/microsoft/ep2-06605-473582/",
        "price": 36584.0,
        "context_status": {
          "users": "unknown"
        },
        "context_evidence": {
          "source": "каталог",
          "product_key": "group:391338",
          "sku": "473582",
          "name": "Microsoft Office для дома и бизнеса 2024, Электронная лицензия на 1 ПК, бессрочная",
          "description": "Язык интерфейса: русская версия • Платформа: Windows • Минимальная покупка: от 1 шт.",
          "params": [
            {
              "name": "Способ доставки",
              "value": "Электронный",
              "unit": null
            },
            {
              "name": "Язык интерфейса",
              "value": "Русская версия",
              "unit": null
            },
            {
              "name": "Тип лицензии",
              "value": "Full",
              "unit": null
            },
            {
              "name": "Тип продукта",
              "value": "софт",
              "unit": null
            },
            {
              "name": "Тип поставки",
              "value": "электронная",
              "unit": null
            }
          ]
        },
        "context_explanation": "Синтетический контекст «Синтетический аудит независимости запросов». пользователи: 17 — данных выбранного SKU недостаточно. Явные условия запроса имеют приоритет. Оценка по каталогу, без утверждения сертифицированной совместимости."
      }
    ],
    "response_sha256": "83e880e80591c442ac4245d8802f3f1b8a9a30d7e5933a82112f16ac7aef245a"
  },
  {
    "case": "ABA-middle-B",
    "query": "Dr.Web Mail Security Suite",
    "profile": {
      "schema_version": 1,
      "id": "synthetic-purity-audit",
      "label": "Синтетический аудит независимости запросов",
      "synthetic": true,
      "preferred_os": [
        "Windows",
        "Linux"
      ],
      "users": 99
    },
    "understanding": {
      "normalized": "dr web mail security suite",
      "intent": "product",
      "entities": [
        {
          "kind": "product",
          "product_key": "group:4115",
          "name": "Dr.Web Mail Security Suite",
          "matched": "dr web mail security suite",
          "mechanism": "exact"
        }
      ],
      "constraints": {},
      "mechanisms": [
        "normalization",
        "exact"
      ],
      "sources": []
    },
    "context": {
      "profile_id": "synthetic-purity-audit",
      "label": "Синтетический аудит независимости запросов",
      "synthetic": true,
      "applied_preferences": {
        "os": [
          "Windows",
          "Linux"
        ],
        "users": 99
      },
      "ignored_preferences": {},
      "limits": [
        "Синтетический сценарий закупки; это не сведения о реальном клиенте или заказах.",
        "Оценивается только уже выбранный SKU; набор товаров и смысл запроса сохранены.",
        "Данные каталога об ОС не являются сертификатом совместимости."
      ]
    },
    "cards": [
      {
        "product_key": "group:4115",
        "selected_sku": "228712",
        "url": "https://store.softline.ru/drweb/lbp-ac-12m-17-a3-228712/",
        "price": 23684.3,
        "context_status": {
          "os": "match",
          "users": "conflict"
        },
        "context_evidence": {
          "source": "каталог",
          "product_key": "group:4115",
          "sku": "228712",
          "name": "Доктор Веб Антивирус + Центр Управления лицензия на 1 год на 1 год на 17 ПК",
          "description": "Срок действия: 12 мес. • Платформа: CentOS/FreeBSD/Linux/MS Windows Server 2008/MS Windows Server 2008 R2/Red Hat Enterprise Linux/Windows Server 2012/Windows Server 2012 R2/Windows Server 2016/Windows Server 2019 • Тип лицензии: базовая • Тип клиента: юрлицо",
          "params": [
            {
              "name": "Способ доставки",
              "value": "Электронный",
              "unit": null
            },
            {
              "name": "К-во пользователей до",
              "value": "17",
              "unit": null
            },
            {
              "name": "Пользователь",
              "value": "Юрлицо",
              "unit": null
            },
            {
              "name": "Срок действия",
              "value": "12 мес.",
              "unit": null
            },
            {
              "name": "Тип лицензии",
              "value": "Базовая",
              "unit": null
            },
            {
              "name": "Тип организации",
              "value": "Коммерческая",
              "unit": null
            },
            {
              "name": "Тип продукта",
              "value": "софт",
              "unit": null
            },
            {
              "name": "Тип поставки",
              "value": "электронная",
              "unit": null
            }
          ]
        },
        "context_explanation": "Синтетический контекст «Синтетический аудит независимости запросов». ОС: Windows, Linux — подтверждено данными выбранного SKU; пользователи: 99 — противоречит данным выбранного SKU. Оценка по каталогу, без утверждения сертифицированной совместимости."
      }
    ],
    "response_sha256": "6dd172b08cb259eb8cdd45292117437459abbf7ae51dfb2834e00ff22528745d"
  },
  {
    "case": "ABA-repeat-A",
    "query": "Microsoft Office 2024 для дома и бизнеса на Windows",
    "profile": {
      "schema_version": 1,
      "id": "synthetic-purity-audit",
      "label": "Синтетический аудит независимости запросов",
      "synthetic": true,
      "preferred_os": [
        "Linux"
      ],
      "users": 17
    },
    "understanding": {
      "normalized": "microsoft office 2024 для дома и бизнеса на windows",
      "intent": "product",
      "entities": [
        {
          "kind": "product",
          "product_key": "group:391338",
          "name": "Microsoft Office 2024 для дома и бизнеса",
          "matched": "microsoft office 2024 для дома и бизнеса",
          "mechanism": "exact"
        }
      ],
      "constraints": {
        "year": 2024,
        "os": [
          "Windows"
        ]
      },
      "mechanisms": [
        "normalization",
        "exact"
      ],
      "sources": []
    },
    "context": {
      "profile_id": "synthetic-purity-audit",
      "label": "Синтетический аудит независимости запросов",
      "synthetic": true,
      "applied_preferences": {
        "users": 17
      },
      "ignored_preferences": {
        "os": {
          "value": [
            "Linux"
          ],
          "reason": "explicit_query"
        }
      },
      "limits": [
        "Синтетический сценарий закупки; это не сведения о реальном клиенте или заказах.",
        "Оценивается только уже выбранный SKU; набор товаров и смысл запроса сохранены.",
        "Данные каталога об ОС не являются сертификатом совместимости."
      ]
    },
    "cards": [
      {
        "product_key": "group:391338",
        "selected_sku": "473582",
        "url": "https://store.softline.ru/microsoft/ep2-06605-473582/",
        "price": 36584.0,
        "context_status": {
          "users": "unknown"
        },
        "context_evidence": {
          "source": "каталог",
          "product_key": "group:391338",
          "sku": "473582",
          "name": "Microsoft Office для дома и бизнеса 2024, Электронная лицензия на 1 ПК, бессрочная",
          "description": "Язык интерфейса: русская версия • Платформа: Windows • Минимальная покупка: от 1 шт.",
          "params": [
            {
              "name": "Способ доставки",
              "value": "Электронный",
              "unit": null
            },
            {
              "name": "Язык интерфейса",
              "value": "Русская версия",
              "unit": null
            },
            {
              "name": "Тип лицензии",
              "value": "Full",
              "unit": null
            },
            {
              "name": "Тип продукта",
              "value": "софт",
              "unit": null
            },
            {
              "name": "Тип поставки",
              "value": "электронная",
              "unit": null
            }
          ]
        },
        "context_explanation": "Синтетический контекст «Синтетический аудит независимости запросов». пользователи: 17 — данных выбранного SKU недостаточно. Явные условия запроса имеют приоритет. Оценка по каталогу, без утверждения сертифицированной совместимости."
      }
    ],
    "response_sha256": "83e880e80591c442ac4245d8802f3f1b8a9a30d7e5933a82112f16ac7aef245a"
  },
  {
    "case": "stale-binding-valid-control",
    "query": "Microsoft Office 2024 для дома и бизнеса",
    "profile": {
      "schema_version": 1,
      "id": "synthetic-purity-audit",
      "label": "Синтетический аудит независимости запросов",
      "synthetic": true,
      "preferred_os": [
        "Windows"
      ],
      "devices": 1
    },
    "understanding": {
      "normalized": "microsoft office 2024 для дома и бизнеса",
      "intent": "product",
      "entities": [
        {
          "kind": "product",
          "product_key": "group:391338",
          "name": "Microsoft Office 2024 для дома и бизнеса",
          "matched": "microsoft office 2024 для дома и бизнеса",
          "mechanism": "exact"
        }
      ],
      "constraints": {
        "year": 2024
      },
      "mechanisms": [
        "normalization",
        "exact"
      ],
      "sources": []
    },
    "context": {
      "profile_id": "synthetic-purity-audit",
      "label": "Синтетический аудит независимости запросов",
      "synthetic": true,
      "applied_preferences": {
        "os": [
          "Windows"
        ],
        "devices": 1
      },
      "ignored_preferences": {},
      "limits": [
        "Синтетический сценарий закупки; это не сведения о реальном клиенте или заказах.",
        "Оценивается только уже выбранный SKU; набор товаров и смысл запроса сохранены.",
        "Данные каталога об ОС не являются сертификатом совместимости."
      ]
    },
    "cards": [
      {
        "product_key": "group:391338",
        "selected_sku": "473582",
        "url": "https://store.softline.ru/microsoft/ep2-06605-473582/",
        "price": 36584.0,
        "context_status": {
          "os": "match",
          "devices": "match"
        },
        "context_evidence": {
          "source": "каталог",
          "product_key": "group:391338",
          "sku": "473582",
          "name": "Microsoft Office для дома и бизнеса 2024, Электронная лицензия на 1 ПК, бессрочная",
          "description": "Язык интерфейса: русская версия • Платформа: Windows • Минимальная покупка: от 1 шт.",
          "params": [
            {
              "name": "Способ доставки",
              "value": "Электронный",
              "unit": null
            },
            {
              "name": "Язык интерфейса",
              "value": "Русская версия",
              "unit": null
            },
            {
              "name": "Тип лицензии",
              "value": "Full",
              "unit": null
            },
            {
              "name": "Тип продукта",
              "value": "софт",
              "unit": null
            },
            {
              "name": "Тип поставки",
              "value": "электронная",
              "unit": null
            }
          ]
        },
        "context_explanation": "Синтетический контекст «Синтетический аудит независимости запросов». ОС: Windows — подтверждено данными выбранного SKU; устройства: 1 — подтверждено данными выбранного SKU. Оценка по каталогу, без утверждения сертифицированной совместимости."
      }
    ],
    "response_sha256": "a0d5385586236337efb1965bd234b222ec77e6af37dbee7e390b4f84dff4e749"
  },
  {
    "case": "synthetic-stale-currency",
    "query": "Microsoft Office 2024 для дома и бизнеса",
    "profile": {
      "schema_version": 1,
      "id": "synthetic-purity-audit",
      "label": "Синтетический аудит независимости запросов",
      "synthetic": true,
      "preferred_os": [
        "Windows"
      ],
      "devices": 1
    },
    "understanding": {
      "normalized": "microsoft office 2024 для дома и бизнеса",
      "intent": "product",
      "entities": [
        {
          "kind": "product",
          "product_key": "group:391338",
          "name": "Microsoft Office 2024 для дома и бизнеса",
          "matched": "microsoft office 2024 для дома и бизнеса",
          "mechanism": "exact"
        }
      ],
      "constraints": {
        "year": 2024
      },
      "mechanisms": [
        "normalization",
        "exact"
      ],
      "sources": []
    },
    "context": {
      "profile_id": "synthetic-purity-audit",
      "label": "Синтетический аудит независимости запросов",
      "synthetic": true,
      "applied_preferences": {
        "os": [
          "Windows"
        ],
        "devices": 1
      },
      "ignored_preferences": {},
      "limits": [
        "Синтетический сценарий закупки; это не сведения о реальном клиенте или заказах.",
        "Оценивается только уже выбранный SKU; набор товаров и смысл запроса сохранены.",
        "Данные каталога об ОС не являются сертификатом совместимости."
      ]
    },
    "cards": [
      {
        "product_key": "group:391338",
        "selected_sku": "473582",
        "url": "https://store.softline.ru/microsoft/ep2-06605-473582/",
        "price": 36584.0,
        "context_status": {
          "os": "unknown",
          "devices": "unknown"
        },
        "context_evidence": {},
        "context_explanation": "Синтетический контекст «Синтетический аудит независимости запросов». ОС: Windows — данных выбранного SKU недостаточно; устройства: 1 — данных выбранного SKU недостаточно. Оценка по каталогу, без утверждения сертифицированной совместимости."
      }
    ],
    "response_sha256": "3d433f0e54b0dbdde6d4e2f5d8220f56a6477cc4630961cd01f93c067a64a4fb"
  },
  {
    "case": "synthetic-stale-description",
    "query": "Microsoft Office 2024 для дома и бизнеса",
    "profile": {
      "schema_version": 1,
      "id": "synthetic-purity-audit",
      "label": "Синтетический аудит независимости запросов",
      "synthetic": true,
      "preferred_os": [
        "Windows"
      ],
      "devices": 1
    },
    "understanding": {
      "normalized": "microsoft office 2024 для дома и бизнеса",
      "intent": "product",
      "entities": [
        {
          "kind": "product",
          "product_key": "group:391338",
          "name": "Microsoft Office 2024 для дома и бизнеса",
          "matched": "microsoft office 2024 для дома и бизнеса",
          "mechanism": "exact"
        }
      ],
      "constraints": {
        "year": 2024
      },
      "mechanisms": [
        "normalization",
        "exact"
      ],
      "sources": []
    },
    "context": {
      "profile_id": "synthetic-purity-audit",
      "label": "Синтетический аудит независимости запросов",
      "synthetic": true,
      "applied_preferences": {
        "os": [
          "Windows"
        ],
        "devices": 1
      },
      "ignored_preferences": {},
      "limits": [
        "Синтетический сценарий закупки; это не сведения о реальном клиенте или заказах.",
        "Оценивается только уже выбранный SKU; набор товаров и смысл запроса сохранены.",
        "Данные каталога об ОС не являются сертификатом совместимости."
      ]
    },
    "cards": [
      {
        "product_key": "group:391338",
        "selected_sku": "473582",
        "url": "https://store.softline.ru/microsoft/ep2-06605-473582/",
        "price": 36584.0,
        "context_status": {
          "os": "unknown",
          "devices": "unknown"
        },
        "context_evidence": {},
        "context_explanation": "Синтетический контекст «Синтетический аудит независимости запросов». ОС: Windows — данных выбранного SKU недостаточно; устройства: 1 — данных выбранного SKU недостаточно. Оценка по каталогу, без утверждения сертифицированной совместимости."
      }
    ],
    "response_sha256": "b6b9035656c870619dffb3a4fa1ffcffd957548d4372aa35b854159e9461b42f"
  },
  {
    "case": "synthetic-stale-available",
    "query": "Microsoft Office 2024 для дома и бизнеса",
    "profile": {
      "schema_version": 1,
      "id": "synthetic-purity-audit",
      "label": "Синтетический аудит независимости запросов",
      "synthetic": true,
      "preferred_os": [
        "Windows"
      ],
      "devices": 1
    },
    "understanding": {
      "normalized": "microsoft office 2024 для дома и бизнеса",
      "intent": "product",
      "entities": [
        {
          "kind": "product",
          "product_key": "group:391338",
          "name": "Microsoft Office 2024 для дома и бизнеса",
          "matched": "microsoft office 2024 для дома и бизнеса",
          "mechanism": "exact"
        }
      ],
      "constraints": {
        "year": 2024
      },
      "mechanisms": [
        "normalization",
        "exact"
      ],
      "sources": []
    },
    "context": {
      "profile_id": "synthetic-purity-audit",
      "label": "Синтетический аудит независимости запросов",
      "synthetic": true,
      "applied_preferences": {
        "os": [
          "Windows"
        ],
        "devices": 1
      },
      "ignored_preferences": {},
      "limits": [
        "Синтетический сценарий закупки; это не сведения о реальном клиенте или заказах.",
        "Оценивается только уже выбранный SKU; набор товаров и смысл запроса сохранены.",
        "Данные каталога об ОС не являются сертификатом совместимости."
      ]
    },
    "cards": [
      {
        "product_key": "group:391338",
        "selected_sku": "473582",
        "url": "https://store.softline.ru/microsoft/ep2-06605-473582/",
        "price": 36584.0,
        "context_status": {
          "os": "unknown",
          "devices": "unknown"
        },
        "context_evidence": {},
        "context_explanation": "Синтетический контекст «Синтетический аудит независимости запросов». ОС: Windows — данных выбранного SKU недостаточно; устройства: 1 — данных выбранного SKU недостаточно. Оценка по каталогу, без утверждения сертифицированной совместимости."
      }
    ],
    "response_sha256": "b98bd051258d2a268db92f4cd4f0de7ddf3354931c3594a4c32b9f4f92676364"
  }
]
```
