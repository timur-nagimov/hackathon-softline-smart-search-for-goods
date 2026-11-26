# Browser selection error recovery audit (T-1310)

Bounded independent regression audit of SPEC F7, AC-11 and §7. No production changes or new production defect found. Ten browser observations cover six novel combinations; two pytest regressions cover public API rejection/recovery and unavailable-versus-unknown evidence. These controls do not certify full-catalogue search quality, latency or genuine website coverage.

## Scope and independent expectations

The catalogue is the committed genuine feed fixture, unchanged. All successful licence-evidence responses come from the actual FastAPI application; the browser loads the real page/app.js/CSS through the existing temporary HTTP bridge. Synthetic controls only delay successful HTTP replies or deliver 503, 404, invalid JSON or a network rejection. Abort is deliberately ignored to require serial protection. No catalogue rows, observed site rankings, labels or commercial evidence are invented. All non-loopback browser requests are aborted.

The fixture's source parameters independently distinguish 12-month Astra licences from the requested 24-month licence. The selected source SKU, URL, price, original ordered parameters, raw fields and date are retained in the JSON below. A term conflict can coexist with a valid dated feed discount; an unavailable evidence request proves neither suitability nor a discount. Missing metadata means unknown, and a missing saved website capture means unavailable rather than an observed empty website result.

| Case | Input and order beyond existing single-failure/stale controls | Expected visible boundary |
| --- | --- | --- |
| N1 | `astra linux на 2 года`: verify 517989, select 517995 with synthetic 503, restore ranked 482095, retry 517995 successfully | 503 clears SKU claims/badges while retaining current 517995 price 5600 RUR and its URL; restoration uses original ranked explanation; retry has term conflict, OS match and 517995's own feed discount |
| N2 | Same query: hold successful 517989 response; select 517995 with network rejection; release older success | 517995 remains current, product-level reason only, no claims/badges |
| N3 | Same query: hold 517989 success; return to ranked SKU; reselect the same 517989 with 404; release first 517989 success | Same query/SKU identities cannot substitute for a current request serial; price 5100 RUR, current URL, no claims/badges |
| N4 | Same query: invalid JSON for 517995; retry 517989 while editing to `аст`; open real suggestions, release old evidence, select Astra suggestion | Invalid JSON clears claims/badges; editing removes cards; delayed evidence cannot recreate them or change suggestions; choosing genuine suggestion returns an Astra card |
| N5 | Same query: hold 517995 success, toggle site then smart; release old reply; repeat three times | Site HTTP200 explicitly reports unavailable_missing with no observations; smart restores ranked 482095 at 8400 RUR and its original explanation, without old SKU conflict |
| N6 | `КриптоПро CSP на 24 месяца для 7 пользователей`: select 197905 with 503, then 365879 successfully | 365879 at 1732 RUR has unknown duration/users, no unsupported badge, and a product reason distinct from an affirmative SKU claim |

The API negative inputs add a cross-product SKU **with the original constrained query** (404), followed by recovery; and a 2001-character query attached to a valid product/SKU (422), followed by recovery. Valid HTTP200 unknown licence evidence and HTTP200 unavailable website evidence remain distinct from both rejections.

## Reproduction

Base reviewed main: `e34b26438f4332638a120a73b070df3d977b3173`.
The final browser observation revision, runtime, asset hashes, fixture SHA-256 and UTC timestamp are embedded below. The only tracked paths changed are this report and `tests/test_audit_web_errors.py`; no wiring was needed.

```sh
bash scripts/install.sh
uv run --offline --no-sync pytest -q tests/test_audit_web_errors.py
uv run --offline --no-sync --with playwright playwright install chromium
uv run --offline --no-sync --with playwright python tests/test_audit_web_errors.py --browser
bash scripts/check.sh
```

Playwright 1.65.2 is an optional one-shot runtime, already available from this runner's uv cache; no dependency/lock changes. Chromium required a sandbox exception on this macOS runner because its Mach port registration was denied. Two preliminary harness issues were corrected before recording evidence: the expected Astra response includes an OS match alongside its term conflict, and rendered suggestion text must be compared with rendered text rather than DOM textContent.

Sensitivity control (expected exit **1**, separately labelled synthetic):

```sh
uv run --offline --no-sync --with playwright python tests/test_audit_web_errors.py --browser --remove-selection-guard
```

This changes only the delivered app.js response, removing exactly `serial !== selectionSerial || `. It leaves the on-disk asset intact. It fails N2 after the older successful 517989 response arrives: expected zero visible badges for failed current 517995, actual one. Unaltered production assets pass the identical assertion. Both paths close Chromium and the temporary HTTP bridge in finally blocks; the browser success record also verifies the fixture hash is unchanged. The pytest recovery test compares all caller catalogue objects to a deep copy.

## Verification

- Targeted pytest: 2 passed (2.38 seconds on the initial targeted run).
- Final browser: exit 0, ten recorded observations, zero JavaScript errors, runtime below.
- Synthetic serial-guard control: expected exit 1 at N2, visible badge count expected 0 / actual 1.
- Canonical unfiltered check: `bash scripts/check.sh` exited **0**; Ruff passed and **4506 tests passed**, one existing FastAPI/Starlette deprecation warning, **762.32 seconds**. Started on revision `38e616366563c36059179a7d3e0ca5cf7e6dcfc0`; application and test source remained fixed throughout (final dedicated test source `6c3d9e6633c389ba093514177ca42327cebd52cb`). Subsequent changes were report-only evidence updates. `origin/main` had been fetched and merged before this check (already up to date at reviewed main `e34b264`).
- An earlier unfiltered check also exited 0 (4506 passed in 594.62 seconds), but is explicitly preliminary because the optional browser sensitivity control was added while it ran. The 762.32-second completed run above is the submission evidence. These are test-suite execution durations, not search performance measurements.

## Integrated continuation after the refused submission

The earlier S-1292 submission was refused: the runner's integrated check exceeded
600 seconds and dependency preparation exited 101. The historical successful
4506-test run above remains attributed to its original revision; it does not
establish a successful check on the subsequently integrated source.

This continuation runs on `nagimov-timur-x`, cwd prefix `/Users/nagimov-timur`
(R1001), with uv 0.13.8, Python 3.15.0, Playwright 1.65.2 and Chromium
159.0.8154.6. Fetched and merged `origin/main` at
`c69a82b` into `9a908341e52ef5df1417d07e9ddee5fba4989d66`.
No application, harness or fixture edits were made. Independently compared the
fixture against the original `e34b264` git blob and the dedicated test against
`6c3d9e6`: both are byte-identical. All three web asset hashes still match the
original browser evidence.

Commands and results at that integrated revision:

```sh
uv run --offline --no-sync pytest -q tests/test_audit_web_errors.py
uv run --offline --no-sync ruff check tests/test_audit_web_errors.py
PLAYWRIGHT_BROWSERS_PATH="$PWD/data/t1310-recovery/browsers" uv run --offline --no-sync --with playwright playwright install chromium
TMPDIR="$PWD/data/t1310-recovery" PLAYWRIGHT_BROWSERS_PATH="$PWD/data/t1310-recovery/browsers" uv run --offline --no-sync --with playwright python tests/test_audit_web_errors.py --browser
TMPDIR="$PWD/data/t1310-recovery" PLAYWRIGHT_BROWSERS_PATH="$PWD/data/t1310-recovery/browsers" uv run --offline --no-sync --with playwright python tests/test_audit_web_errors.py --browser --remove-selection-guard
```

- Dedicated pytest: exit 0, **2 passed**, one existing deprecation warning,
  **10.41 seconds**. Focused Ruff: exit 0.
- Browser: exit 0, **10 observations**, **6.335 seconds**, zero JavaScript errors,
  capture UTC `2026-11-26T21:18:44.012069+00:00`. Compared every complete case
  object and every complete request object with the original JSON below: all
  **10 cases and 30 requests are identical**. Thus the complete relevant outputs
  below also describe this replay. Fixture and asset hashes are unchanged.
- Case SHA-256 (UTF-8 `json.dumps(cases, ensure_ascii=False, sort_keys=True)`):
  `cd4519cd3181996e3dc0e3d4c8c01bc25468ea5a6d63c6656b44e24e226516e9`.
  Request SHA-256 using the same serialization:
  `8e52ada5bbc66c73687d034ebc63fc6d558d2c12842661529d51358027bd6e83`.
- Synthetic guard-removal control: expected exit 1 at N2, visible badge count
  expected 0 / actual 1. On-disk assets remain unchanged. Both browser runs
  close their browser and temporary HTTP bridge.

Chromium was initially absent in this migrated workspace. Installed it into
ignored `data/t1310-recovery/browsers`; no dependency or lockfile changes.
The sandbox then denied macOS Mach-port registration before any browser case;
the recorded browser runs used approved escalation. Neither setup failure is a
product observation. Runtime source and input bytes stayed fixed during checks;
this subsequent update changes only the report.

**Still open:** no new unfiltered canonical check was launched. Lead message
3504 requires a serial R1001 admission, with T-1346, T-1253 and T-1314 ahead of
this audit. The global main-pass gate is cleared, but A2 integrated acceptance
and resubmission wait for that slot. Preserve all strict assertions; after
admission merge current main, run `bash scripts/check.sh` unfiltered, record its
exact revision/count/runtime/exit, then commit the report and submit.

## Complete relevant browser evidence

The JSON retains every selected source variant and visible SKU details/price/URL/reasons/badges, ranked identity/explanation, every queued licence-evidence body and its exact delivered synthetic status/body, and complete unavailable-site responses. Search API bodies are projected to the relevant card fields; unrelated cards/images are not audit outputs.

```json
{
  "revision": "6c3d9e6633c389ba093514177ca42327cebd52cb",
  "utc": "2026-11-26T19:44:45.380297+00:00",
  "python": "3.14.7 (main, Aug  5 2026, 10:29:49) [Clang 21.0.0 (clang-2100.1.1.101)]",
  "fixture_sha256": "33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678",
  "cases": [
    {
      "case": "verified then 503",
      "query": "astra linux на 2 года",
      "expected": "current SKU; no claims or badges",
      "source_variant": {
        "sku": "517995",
        "name": "Astra Linux Special Edition 1.8, x86-64, «Воронеж», для рабочей станции, тип Базовая, на 12 мес. (для МСП)",
        "url": "https://store.softline.ru/astralinux/tc1100x8600dig000ws00-bs12msp-517995/",
        "price": 5600.0,
        "oldprice": 7900.0,
        "currency": "RUR",
        "available": true,
        "params": [
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Техподдержка",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "Юрлицо",
            "unit": null
          },
          {
            "name": "Язык интерфейса",
            "value": "Русская версия",
            "unit": null
          },
          {
            "name": "Номер записи в реестре отечественного ПО",
            "value": "369",
            "unit": null
          },
          {
            "name": "Назначение",
            "value": "Рабочая станция",
            "unit": null
          },
          {
            "name": "Срок действия",
            "value": "12 мес.",
            "unit": null
          },
          {
            "name": "Совместимая архитектура/платформа",
            "value": "x86-64",
            "unit": null
          },
          {
            "name": "Сертификаты и стандарты",
            "value": "Без сертификата",
            "unit": null
          },
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Версия",
            "value": "Воронеж",
            "unit": null
          },
          {
            "name": "Срок техподдержки",
            "value": "12 мес.",
            "unit": null
          },
          {
            "name": "Тип техподдержки",
            "value": "Базовая",
            "unit": null
          },
          {
            "name": "Размер организации",
            "value": "Малый и средний бизнес",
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
        "picture": "https://img.softline.com/mcf/499ac01dd028bf7333f09ee91be01323/620c95f917917620cd02/scale-dec-168x168.png",
        "vendor_code": "TC1100X8600DIG000WS00-BS12MSP",
        "description": "Язык интерфейса: русская версия • Срок действия: 12 мес. • Платформа: Linux • Тип лицензии: техподдержка • Тип клиента: юрлицо • Минимальная покупка: от 1 шт.",
        "raw_fields": {
          "attributes": {
            "id": "517995",
            "group_id": "121231",
            "available": "true"
          },
          "fields": {
            "name": [
              "Astra Linux Special Edition 1.8, x86-64, «Воронеж», для рабочей станции, тип Базовая, на 12 мес. (для МСП)"
            ],
            "vendor": [
              "Группа Астра"
            ],
            "vendorUrl": [
              "https://store.softline.ru/astralinux/"
            ],
            "vendorCode": [
              "TC1100X8600DIG000WS00-BS12MSP"
            ],
            "url": [
              "https://store.softline.ru/astralinux/tc1100x8600dig000ws00-bs12msp-517995/"
            ],
            "price": [
              "5600"
            ],
            "oldprice": [
              "7900"
            ],
            "currencyId": [
              "RUR"
            ],
            "categoryId": [
              "222320"
            ],
            "picture": [
              "https://img.softline.com/mcf/499ac01dd028bf7333f09ee91be01323/620c95f917917620cd02/scale-dec-168x168.png"
            ],
            "delivery": [
              "false"
            ],
            "pickup": [
              "false"
            ],
            "description": [
              "Язык интерфейса: русская версия • Срок действия: 12 мес. • Платформа: Linux • Тип лицензии: техподдержка • Тип клиента: юрлицо • Минимальная покупка: от 1 шт."
            ],
            "group_id": [
              "121231"
            ]
          }
        }
      },
      "ranked": {
        "product_key": "group:121231",
        "selected_sku": "482095",
        "price": 8400.0,
        "url": "https://store.softline.ru/astralinux/tc1000x8600digsktws00-st24-482095/",
        "explanation": "Найдено по алиасу «astra linux».",
        "constraint_status": {
          "duration_months": "match",
          "os": "match"
        },
        "badges": []
      },
      "actual": {
        "sku": "517995",
        "price": "5 600 ₽",
        "parameters": "Тип организации: Коммерческая\nТип лицензии: Техподдержка\nПользователь: Юрлицо\nЯзык интерфейса: Русская версия\nНомер записи в реестре отечественного ПО: 369\nНазначение: Рабочая станция\nСрок действия: 12 мес.\nСовместимая архитектура/платформа: x86-64\nСертификаты и стандарты: Без сертификата\nСпособ доставки: Электронный\nВерсия: Воронеж\nСрок техподдержки: 12 мес.\nТип техподдержки: Базовая\nРазмер организации: Малый и средний бизнес\nТип продукта: софт\nТип поставки: электронная\nSKU: 517995 · В наличии",
        "url": "https://store.softline.ru/astralinux/tc1100x8600dig000ws00-bs12msp-517995/",
        "reasons": [
          "В словаре «astra linux» указывает на товар «Astra Linux Special Edition»."
        ],
        "badges": []
      }
    },
    {
      "case": "restore and retry after 503",
      "query": "astra linux на 2 года",
      "expected": "conflict; own feed badge",
      "source_variant": {
        "sku": "517995",
        "name": "Astra Linux Special Edition 1.8, x86-64, «Воронеж», для рабочей станции, тип Базовая, на 12 мес. (для МСП)",
        "url": "https://store.softline.ru/astralinux/tc1100x8600dig000ws00-bs12msp-517995/",
        "price": 5600.0,
        "oldprice": 7900.0,
        "currency": "RUR",
        "available": true,
        "params": [
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Техподдержка",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "Юрлицо",
            "unit": null
          },
          {
            "name": "Язык интерфейса",
            "value": "Русская версия",
            "unit": null
          },
          {
            "name": "Номер записи в реестре отечественного ПО",
            "value": "369",
            "unit": null
          },
          {
            "name": "Назначение",
            "value": "Рабочая станция",
            "unit": null
          },
          {
            "name": "Срок действия",
            "value": "12 мес.",
            "unit": null
          },
          {
            "name": "Совместимая архитектура/платформа",
            "value": "x86-64",
            "unit": null
          },
          {
            "name": "Сертификаты и стандарты",
            "value": "Без сертификата",
            "unit": null
          },
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Версия",
            "value": "Воронеж",
            "unit": null
          },
          {
            "name": "Срок техподдержки",
            "value": "12 мес.",
            "unit": null
          },
          {
            "name": "Тип техподдержки",
            "value": "Базовая",
            "unit": null
          },
          {
            "name": "Размер организации",
            "value": "Малый и средний бизнес",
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
        "picture": "https://img.softline.com/mcf/499ac01dd028bf7333f09ee91be01323/620c95f917917620cd02/scale-dec-168x168.png",
        "vendor_code": "TC1100X8600DIG000WS00-BS12MSP",
        "description": "Язык интерфейса: русская версия • Срок действия: 12 мес. • Платформа: Linux • Тип лицензии: техподдержка • Тип клиента: юрлицо • Минимальная покупка: от 1 шт.",
        "raw_fields": {
          "attributes": {
            "id": "517995",
            "group_id": "121231",
            "available": "true"
          },
          "fields": {
            "name": [
              "Astra Linux Special Edition 1.8, x86-64, «Воронеж», для рабочей станции, тип Базовая, на 12 мес. (для МСП)"
            ],
            "vendor": [
              "Группа Астра"
            ],
            "vendorUrl": [
              "https://store.softline.ru/astralinux/"
            ],
            "vendorCode": [
              "TC1100X8600DIG000WS00-BS12MSP"
            ],
            "url": [
              "https://store.softline.ru/astralinux/tc1100x8600dig000ws00-bs12msp-517995/"
            ],
            "price": [
              "5600"
            ],
            "oldprice": [
              "7900"
            ],
            "currencyId": [
              "RUR"
            ],
            "categoryId": [
              "222320"
            ],
            "picture": [
              "https://img.softline.com/mcf/499ac01dd028bf7333f09ee91be01323/620c95f917917620cd02/scale-dec-168x168.png"
            ],
            "delivery": [
              "false"
            ],
            "pickup": [
              "false"
            ],
            "description": [
              "Язык интерфейса: русская версия • Срок действия: 12 мес. • Платформа: Linux • Тип лицензии: техподдержка • Тип клиента: юрлицо • Минимальная покупка: от 1 шт."
            ],
            "group_id": [
              "121231"
            ]
          }
        }
      },
      "ranked": {
        "product_key": "group:121231",
        "selected_sku": "482095",
        "price": 8400.0,
        "url": "https://store.softline.ru/astralinux/tc1000x8600digsktws00-st24-482095/",
        "explanation": "Найдено по алиасу «astra linux».",
        "constraint_status": {
          "duration_months": "match",
          "os": "match"
        },
        "badges": []
      },
      "actual": {
        "sku": "517995",
        "price": "5 600 ₽",
        "parameters": "Тип организации: Коммерческая\nТип лицензии: Техподдержка\nПользователь: Юрлицо\nЯзык интерфейса: Русская версия\nНомер записи в реестре отечественного ПО: 369\nНазначение: Рабочая станция\nСрок действия: 12 мес.\nСовместимая архитектура/платформа: x86-64\nСертификаты и стандарты: Без сертификата\nСпособ доставки: Электронный\nВерсия: Воронеж\nСрок техподдержки: 12 мес.\nТип техподдержки: Базовая\nРазмер организации: Малый и средний бизнес\nТип продукта: софт\nТип поставки: электронная\nSKU: 517995 · В наличии",
        "url": "https://store.softline.ru/astralinux/tc1100x8600dig000ws00-bs12msp-517995/",
        "reasons": [
          "В словаре «astra linux» указывает на товар «Astra Linux Special Edition».",
          "Срок, мес. «24» — выбранный вариант не соответствует запросу.",
          "ОС «Astra Linux» — выбранный вариант соответствует запросу."
        ],
        "badges": [
          "АкцияЦена снижена относительно прежней цены в каталоге.Прежняя цена: 7 900 ₽ · Экономия: 2 300 ₽https://store.softline.ru/astralinux/tc1100x8600dig000ws00-bs12msp-517995/ · 2026-11-25"
        ]
      }
    },
    {
      "case": "stale success after network error",
      "query": "astra linux на 2 года",
      "expected": "no stale evidence",
      "source_variant": {
        "sku": "517995",
        "name": "Astra Linux Special Edition 1.8, x86-64, «Воронеж», для рабочей станции, тип Базовая, на 12 мес. (для МСП)",
        "url": "https://store.softline.ru/astralinux/tc1100x8600dig000ws00-bs12msp-517995/",
        "price": 5600.0,
        "oldprice": 7900.0,
        "currency": "RUR",
        "available": true,
        "params": [
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Техподдержка",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "Юрлицо",
            "unit": null
          },
          {
            "name": "Язык интерфейса",
            "value": "Русская версия",
            "unit": null
          },
          {
            "name": "Номер записи в реестре отечественного ПО",
            "value": "369",
            "unit": null
          },
          {
            "name": "Назначение",
            "value": "Рабочая станция",
            "unit": null
          },
          {
            "name": "Срок действия",
            "value": "12 мес.",
            "unit": null
          },
          {
            "name": "Совместимая архитектура/платформа",
            "value": "x86-64",
            "unit": null
          },
          {
            "name": "Сертификаты и стандарты",
            "value": "Без сертификата",
            "unit": null
          },
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Версия",
            "value": "Воронеж",
            "unit": null
          },
          {
            "name": "Срок техподдержки",
            "value": "12 мес.",
            "unit": null
          },
          {
            "name": "Тип техподдержки",
            "value": "Базовая",
            "unit": null
          },
          {
            "name": "Размер организации",
            "value": "Малый и средний бизнес",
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
        "picture": "https://img.softline.com/mcf/499ac01dd028bf7333f09ee91be01323/620c95f917917620cd02/scale-dec-168x168.png",
        "vendor_code": "TC1100X8600DIG000WS00-BS12MSP",
        "description": "Язык интерфейса: русская версия • Срок действия: 12 мес. • Платформа: Linux • Тип лицензии: техподдержка • Тип клиента: юрлицо • Минимальная покупка: от 1 шт.",
        "raw_fields": {
          "attributes": {
            "id": "517995",
            "group_id": "121231",
            "available": "true"
          },
          "fields": {
            "name": [
              "Astra Linux Special Edition 1.8, x86-64, «Воронеж», для рабочей станции, тип Базовая, на 12 мес. (для МСП)"
            ],
            "vendor": [
              "Группа Астра"
            ],
            "vendorUrl": [
              "https://store.softline.ru/astralinux/"
            ],
            "vendorCode": [
              "TC1100X8600DIG000WS00-BS12MSP"
            ],
            "url": [
              "https://store.softline.ru/astralinux/tc1100x8600dig000ws00-bs12msp-517995/"
            ],
            "price": [
              "5600"
            ],
            "oldprice": [
              "7900"
            ],
            "currencyId": [
              "RUR"
            ],
            "categoryId": [
              "222320"
            ],
            "picture": [
              "https://img.softline.com/mcf/499ac01dd028bf7333f09ee91be01323/620c95f917917620cd02/scale-dec-168x168.png"
            ],
            "delivery": [
              "false"
            ],
            "pickup": [
              "false"
            ],
            "description": [
              "Язык интерфейса: русская версия • Срок действия: 12 мес. • Платформа: Linux • Тип лицензии: техподдержка • Тип клиента: юрлицо • Минимальная покупка: от 1 шт."
            ],
            "group_id": [
              "121231"
            ]
          }
        }
      },
      "ranked": {
        "product_key": "group:121231",
        "selected_sku": "482095",
        "price": 8400.0,
        "url": "https://store.softline.ru/astralinux/tc1000x8600digsktws00-st24-482095/",
        "explanation": "Найдено по алиасу «astra linux».",
        "constraint_status": {
          "duration_months": "match",
          "os": "match"
        },
        "badges": []
      },
      "actual": {
        "sku": "517995",
        "price": "5 600 ₽",
        "parameters": "Тип организации: Коммерческая\nТип лицензии: Техподдержка\nПользователь: Юрлицо\nЯзык интерфейса: Русская версия\nНомер записи в реестре отечественного ПО: 369\nНазначение: Рабочая станция\nСрок действия: 12 мес.\nСовместимая архитектура/платформа: x86-64\nСертификаты и стандарты: Без сертификата\nСпособ доставки: Электронный\nВерсия: Воронеж\nСрок техподдержки: 12 мес.\nТип техподдержки: Базовая\nРазмер организации: Малый и средний бизнес\nТип продукта: софт\nТип поставки: электронная\nSKU: 517995 · В наличии",
        "url": "https://store.softline.ru/astralinux/tc1100x8600dig000ws00-bs12msp-517995/",
        "reasons": [
          "В словаре «astra linux» указывает на товар «Astra Linux Special Edition»."
        ],
        "badges": []
      }
    },
    {
      "case": "same SKU reselection after 404",
      "query": "astra linux на 2 года",
      "expected": "no older evidence",
      "source_variant": {
        "sku": "517989",
        "name": "Astra Linux Special Edition 1.8, х86-64, «Орел», РУСБ.10015-10, способ передачи электронный, для рабочей станции,",
        "url": "https://store.softline.ru/astralinux/os2200x8618digsktws02-bs12msp-517989/",
        "price": 5100.0,
        "oldprice": 6150.0,
        "currency": "RUR",
        "available": true,
        "params": [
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
            "name": "Язык интерфейса",
            "value": "Русская версия",
            "unit": null
          },
          {
            "name": "Номер записи в реестре отечественного ПО",
            "value": "369",
            "unit": null
          },
          {
            "name": "Назначение",
            "value": "Рабочая станция",
            "unit": null
          },
          {
            "name": "Срок действия",
            "value": "12 мес.",
            "unit": null
          },
          {
            "name": "Совместимая архитектура/платформа",
            "value": "x86-64",
            "unit": null
          },
          {
            "name": "Сертификаты и стандарты",
            "value": "Без сертификата",
            "unit": null
          },
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Версия",
            "value": "Орел",
            "unit": null
          },
          {
            "name": "Срок техподдержки",
            "value": "12 мес.",
            "unit": null
          },
          {
            "name": "Тип техподдержки",
            "value": "Базовая",
            "unit": null
          },
          {
            "name": "Размер организации",
            "value": "Малый и средний бизнес",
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
        "picture": "https://img.softline.com/mcf/499ac01dd028bf7333f09ee91be01323/620c95f917917620cd02/scale-dec-168x168.png",
        "vendor_code": "OS2200X8618DIGSKTWS02-BS12MSP",
        "description": "Язык интерфейса: русская версия • Срок действия: 12 мес. • Платформа: Linux • Тип лицензии: полная версия • Тип клиента: юрлицо • Минимальная покупка: от 1 шт.",
        "raw_fields": {
          "attributes": {
            "id": "517989",
            "group_id": "121231",
            "available": "true"
          },
          "fields": {
            "name": [
              "Astra Linux Special Edition 1.8, х86-64, «Орел», РУСБ.10015-10, способ передачи электронный, для рабочей станции,"
            ],
            "vendor": [
              "Группа Астра"
            ],
            "vendorUrl": [
              "https://store.softline.ru/astralinux/"
            ],
            "vendorCode": [
              "OS2200X8618DIGSKTWS02-BS12MSP"
            ],
            "url": [
              "https://store.softline.ru/astralinux/os2200x8618digsktws02-bs12msp-517989/"
            ],
            "price": [
              "5100"
            ],
            "oldprice": [
              "6150"
            ],
            "currencyId": [
              "RUR"
            ],
            "categoryId": [
              "222320"
            ],
            "picture": [
              "https://img.softline.com/mcf/499ac01dd028bf7333f09ee91be01323/620c95f917917620cd02/scale-dec-168x168.png"
            ],
            "delivery": [
              "false"
            ],
            "pickup": [
              "false"
            ],
            "description": [
              "Язык интерфейса: русская версия • Срок действия: 12 мес. • Платформа: Linux • Тип лицензии: полная версия • Тип клиента: юрлицо • Минимальная покупка: от 1 шт."
            ],
            "group_id": [
              "121231"
            ]
          }
        }
      },
      "ranked": {
        "product_key": "group:121231",
        "selected_sku": "482095",
        "price": 8400.0,
        "url": "https://store.softline.ru/astralinux/tc1000x8600digsktws00-st24-482095/",
        "explanation": "Найдено по алиасу «astra linux».",
        "constraint_status": {
          "duration_months": "match",
          "os": "match"
        },
        "badges": []
      },
      "actual": {
        "sku": "517989",
        "price": "5 100 ₽",
        "parameters": "Тип лицензии: Полная версия\nТип организации: Коммерческая\nПользователь: Юрлицо\nЯзык интерфейса: Русская версия\nНомер записи в реестре отечественного ПО: 369\nНазначение: Рабочая станция\nСрок действия: 12 мес.\nСовместимая архитектура/платформа: x86-64\nСертификаты и стандарты: Без сертификата\nСпособ доставки: Электронный\nВерсия: Орел\nСрок техподдержки: 12 мес.\nТип техподдержки: Базовая\nРазмер организации: Малый и средний бизнес\nТип продукта: софт\nТип поставки: электронная\nSKU: 517989 · В наличии",
        "url": "https://store.softline.ru/astralinux/os2200x8618digsktws02-bs12msp-517989/",
        "reasons": [
          "В словаре «astra linux» указывает на товар «Astra Linux Special Edition»."
        ],
        "badges": []
      }
    },
    {
      "case": "invalid JSON",
      "query": "astra linux на 2 года",
      "expected": "no unverified evidence",
      "source_variant": {
        "sku": "517995",
        "name": "Astra Linux Special Edition 1.8, x86-64, «Воронеж», для рабочей станции, тип Базовая, на 12 мес. (для МСП)",
        "url": "https://store.softline.ru/astralinux/tc1100x8600dig000ws00-bs12msp-517995/",
        "price": 5600.0,
        "oldprice": 7900.0,
        "currency": "RUR",
        "available": true,
        "params": [
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Техподдержка",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "Юрлицо",
            "unit": null
          },
          {
            "name": "Язык интерфейса",
            "value": "Русская версия",
            "unit": null
          },
          {
            "name": "Номер записи в реестре отечественного ПО",
            "value": "369",
            "unit": null
          },
          {
            "name": "Назначение",
            "value": "Рабочая станция",
            "unit": null
          },
          {
            "name": "Срок действия",
            "value": "12 мес.",
            "unit": null
          },
          {
            "name": "Совместимая архитектура/платформа",
            "value": "x86-64",
            "unit": null
          },
          {
            "name": "Сертификаты и стандарты",
            "value": "Без сертификата",
            "unit": null
          },
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Версия",
            "value": "Воронеж",
            "unit": null
          },
          {
            "name": "Срок техподдержки",
            "value": "12 мес.",
            "unit": null
          },
          {
            "name": "Тип техподдержки",
            "value": "Базовая",
            "unit": null
          },
          {
            "name": "Размер организации",
            "value": "Малый и средний бизнес",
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
        "picture": "https://img.softline.com/mcf/499ac01dd028bf7333f09ee91be01323/620c95f917917620cd02/scale-dec-168x168.png",
        "vendor_code": "TC1100X8600DIG000WS00-BS12MSP",
        "description": "Язык интерфейса: русская версия • Срок действия: 12 мес. • Платформа: Linux • Тип лицензии: техподдержка • Тип клиента: юрлицо • Минимальная покупка: от 1 шт.",
        "raw_fields": {
          "attributes": {
            "id": "517995",
            "group_id": "121231",
            "available": "true"
          },
          "fields": {
            "name": [
              "Astra Linux Special Edition 1.8, x86-64, «Воронеж», для рабочей станции, тип Базовая, на 12 мес. (для МСП)"
            ],
            "vendor": [
              "Группа Астра"
            ],
            "vendorUrl": [
              "https://store.softline.ru/astralinux/"
            ],
            "vendorCode": [
              "TC1100X8600DIG000WS00-BS12MSP"
            ],
            "url": [
              "https://store.softline.ru/astralinux/tc1100x8600dig000ws00-bs12msp-517995/"
            ],
            "price": [
              "5600"
            ],
            "oldprice": [
              "7900"
            ],
            "currencyId": [
              "RUR"
            ],
            "categoryId": [
              "222320"
            ],
            "picture": [
              "https://img.softline.com/mcf/499ac01dd028bf7333f09ee91be01323/620c95f917917620cd02/scale-dec-168x168.png"
            ],
            "delivery": [
              "false"
            ],
            "pickup": [
              "false"
            ],
            "description": [
              "Язык интерфейса: русская версия • Срок действия: 12 мес. • Платформа: Linux • Тип лицензии: техподдержка • Тип клиента: юрлицо • Минимальная покупка: от 1 шт."
            ],
            "group_id": [
              "121231"
            ]
          }
        }
      },
      "ranked": {
        "product_key": "group:121231",
        "selected_sku": "482095",
        "price": 8400.0,
        "url": "https://store.softline.ru/astralinux/tc1000x8600digsktws00-st24-482095/",
        "explanation": "Найдено по алиасу «astra linux».",
        "constraint_status": {
          "duration_months": "match",
          "os": "match"
        },
        "badges": []
      },
      "actual": {
        "sku": "517995",
        "price": "5 600 ₽",
        "parameters": "Тип организации: Коммерческая\nТип лицензии: Техподдержка\nПользователь: Юрлицо\nЯзык интерфейса: Русская версия\nНомер записи в реестре отечественного ПО: 369\nНазначение: Рабочая станция\nСрок действия: 12 мес.\nСовместимая архитектура/платформа: x86-64\nСертификаты и стандарты: Без сертификата\nСпособ доставки: Электронный\nВерсия: Воронеж\nСрок техподдержки: 12 мес.\nТип техподдержки: Базовая\nРазмер организации: Малый и средний бизнес\nТип продукта: софт\nТип поставки: электронная\nSKU: 517995 · В наличии",
        "url": "https://store.softline.ru/astralinux/tc1100x8600dig000ws00-bs12msp-517995/",
        "reasons": [
          "В словаре «astra linux» указывает на товар «Astra Linux Special Edition»."
        ],
        "badges": []
      }
    },
    {
      "case": "suggestions during retry",
      "query": "аст",
      "expected": "no card resurrection; suggestions retained",
      "actual": {
        "cards": 0,
        "suggestions": "ЗАПРОСЫ\nастра линукс\nТранслитерация\nКАТЕГОРИИ\nРоссийские операционные системы (Импортозамещение)\nПРОДУКТЫ\nНет фото\nAstra Linux Special Edition\n294 ₽\nТранслитерация"
      }
    },
    {
      "case": "site/smart cycle 1",
      "query": "astra linux на 2 года",
      "expected": "ranked selection/reason restored; stale conflict suppressed",
      "source_variant": {
        "sku": "482095",
        "name": "Сертификат техподдержки на ОС «Astra Linux Special Edition» для 64-х разрядной платформы на базе п/а x86-64, вариант",
        "url": "https://store.softline.ru/astralinux/tc1000x8600digsktws00-st24-482095/",
        "price": 8400.0,
        "oldprice": null,
        "currency": "RUR",
        "available": true,
        "params": [
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Техподдержка",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "Юрлицо",
            "unit": null
          },
          {
            "name": "Язык интерфейса",
            "value": "Русская версия",
            "unit": null
          },
          {
            "name": "Номер записи в реестре отечественного ПО",
            "value": "369",
            "unit": null
          },
          {
            "name": "Назначение",
            "value": "Рабочая станция",
            "unit": null
          },
          {
            "name": "Срок действия",
            "value": "24 мес.",
            "unit": null
          },
          {
            "name": "Совместимая архитектура/платформа",
            "value": "x86-64",
            "unit": null
          },
          {
            "name": "Сертификаты и стандарты",
            "value": "Без сертификата",
            "unit": null
          },
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Версия",
            "value": "Орел",
            "unit": null
          },
          {
            "name": "Тип техподдержки",
            "value": "Стандартная",
            "unit": null
          },
          {
            "name": "Срок техподдержки",
            "value": "24 мес.",
            "unit": null
          },
          {
            "name": "Размер организации",
            "value": "Малый и средний бизнес",
            "unit": null
          },
          {
            "name": "Размер организации",
            "value": "Крупный бизнес",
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
        "picture": "https://img.softline.com/mcf/499ac01dd028bf7333f09ee91be01323/620c95f917917620cd02/scale-dec-168x168.png",
        "vendor_code": "TC1000X8600DIGSKTWS00-ST24",
        "description": "Язык интерфейса: русская версия • Срок действия: 24 мес. • Платформа: Linux • Тип лицензии: техподдержка • Тип клиента: юрлицо • Минимальная покупка: от 1 шт.",
        "raw_fields": {
          "attributes": {
            "id": "482095",
            "group_id": "121231",
            "available": "true"
          },
          "fields": {
            "name": [
              "Сертификат техподдержки на ОС «Astra Linux Special Edition» для 64-х разрядной платформы на базе п/а x86-64, вариант"
            ],
            "vendor": [
              "Группа Астра"
            ],
            "vendorUrl": [
              "https://store.softline.ru/astralinux/"
            ],
            "vendorCode": [
              "TC1000X8600DIGSKTWS00-ST24"
            ],
            "url": [
              "https://store.softline.ru/astralinux/tc1000x8600digsktws00-st24-482095/"
            ],
            "price": [
              "8400"
            ],
            "currencyId": [
              "RUR"
            ],
            "categoryId": [
              "222320"
            ],
            "picture": [
              "https://img.softline.com/mcf/499ac01dd028bf7333f09ee91be01323/620c95f917917620cd02/scale-dec-168x168.png"
            ],
            "delivery": [
              "false"
            ],
            "pickup": [
              "false"
            ],
            "description": [
              "Язык интерфейса: русская версия • Срок действия: 24 мес. • Платформа: Linux • Тип лицензии: техподдержка • Тип клиента: юрлицо • Минимальная покупка: от 1 шт."
            ],
            "group_id": [
              "121231"
            ]
          }
        }
      },
      "ranked": {
        "product_key": "group:121231",
        "selected_sku": "482095",
        "price": 8400.0,
        "url": "https://store.softline.ru/astralinux/tc1000x8600digsktws00-st24-482095/",
        "explanation": "Найдено по алиасу «astra linux».",
        "constraint_status": {
          "duration_months": "match",
          "os": "match"
        },
        "badges": []
      },
      "actual": {
        "sku": "482095",
        "price": "8 400 ₽",
        "parameters": "Тип организации: Коммерческая\nТип лицензии: Техподдержка\nПользователь: Юрлицо\nЯзык интерфейса: Русская версия\nНомер записи в реестре отечественного ПО: 369\nНазначение: Рабочая станция\nСрок действия: 24 мес.\nСовместимая архитектура/платформа: x86-64\nСертификаты и стандарты: Без сертификата\nСпособ доставки: Электронный\nВерсия: Орел\nТип техподдержки: Стандартная\nСрок техподдержки: 24 мес.\nРазмер организации: Малый и средний бизнес\nРазмер организации: Крупный бизнес\nТип продукта: софт\nТип поставки: электронная\nSKU: 482095 · В наличии",
        "url": "https://store.softline.ru/astralinux/tc1000x8600digsktws00-st24-482095/",
        "reasons": [
          "Найдено по алиасу «astra linux»."
        ],
        "badges": []
      },
      "site_response": {
        "query": "astra linux на 2 года",
        "understanding": {},
        "results": [],
        "recommendations": [],
        "baseline": {
          "status": "unavailable_missing",
          "reason": "Нет сохранённого снимка для этого запроса",
          "source": null,
          "date": null,
          "original_status": null
        }
      }
    },
    {
      "case": "site/smart cycle 2",
      "query": "astra linux на 2 года",
      "expected": "ranked selection/reason restored; stale conflict suppressed",
      "source_variant": {
        "sku": "482095",
        "name": "Сертификат техподдержки на ОС «Astra Linux Special Edition» для 64-х разрядной платформы на базе п/а x86-64, вариант",
        "url": "https://store.softline.ru/astralinux/tc1000x8600digsktws00-st24-482095/",
        "price": 8400.0,
        "oldprice": null,
        "currency": "RUR",
        "available": true,
        "params": [
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Техподдержка",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "Юрлицо",
            "unit": null
          },
          {
            "name": "Язык интерфейса",
            "value": "Русская версия",
            "unit": null
          },
          {
            "name": "Номер записи в реестре отечественного ПО",
            "value": "369",
            "unit": null
          },
          {
            "name": "Назначение",
            "value": "Рабочая станция",
            "unit": null
          },
          {
            "name": "Срок действия",
            "value": "24 мес.",
            "unit": null
          },
          {
            "name": "Совместимая архитектура/платформа",
            "value": "x86-64",
            "unit": null
          },
          {
            "name": "Сертификаты и стандарты",
            "value": "Без сертификата",
            "unit": null
          },
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Версия",
            "value": "Орел",
            "unit": null
          },
          {
            "name": "Тип техподдержки",
            "value": "Стандартная",
            "unit": null
          },
          {
            "name": "Срок техподдержки",
            "value": "24 мес.",
            "unit": null
          },
          {
            "name": "Размер организации",
            "value": "Малый и средний бизнес",
            "unit": null
          },
          {
            "name": "Размер организации",
            "value": "Крупный бизнес",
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
        "picture": "https://img.softline.com/mcf/499ac01dd028bf7333f09ee91be01323/620c95f917917620cd02/scale-dec-168x168.png",
        "vendor_code": "TC1000X8600DIGSKTWS00-ST24",
        "description": "Язык интерфейса: русская версия • Срок действия: 24 мес. • Платформа: Linux • Тип лицензии: техподдержка • Тип клиента: юрлицо • Минимальная покупка: от 1 шт.",
        "raw_fields": {
          "attributes": {
            "id": "482095",
            "group_id": "121231",
            "available": "true"
          },
          "fields": {
            "name": [
              "Сертификат техподдержки на ОС «Astra Linux Special Edition» для 64-х разрядной платформы на базе п/а x86-64, вариант"
            ],
            "vendor": [
              "Группа Астра"
            ],
            "vendorUrl": [
              "https://store.softline.ru/astralinux/"
            ],
            "vendorCode": [
              "TC1000X8600DIGSKTWS00-ST24"
            ],
            "url": [
              "https://store.softline.ru/astralinux/tc1000x8600digsktws00-st24-482095/"
            ],
            "price": [
              "8400"
            ],
            "currencyId": [
              "RUR"
            ],
            "categoryId": [
              "222320"
            ],
            "picture": [
              "https://img.softline.com/mcf/499ac01dd028bf7333f09ee91be01323/620c95f917917620cd02/scale-dec-168x168.png"
            ],
            "delivery": [
              "false"
            ],
            "pickup": [
              "false"
            ],
            "description": [
              "Язык интерфейса: русская версия • Срок действия: 24 мес. • Платформа: Linux • Тип лицензии: техподдержка • Тип клиента: юрлицо • Минимальная покупка: от 1 шт."
            ],
            "group_id": [
              "121231"
            ]
          }
        }
      },
      "ranked": {
        "product_key": "group:121231",
        "selected_sku": "482095",
        "price": 8400.0,
        "url": "https://store.softline.ru/astralinux/tc1000x8600digsktws00-st24-482095/",
        "explanation": "Найдено по алиасу «astra linux».",
        "constraint_status": {
          "duration_months": "match",
          "os": "match"
        },
        "badges": []
      },
      "actual": {
        "sku": "482095",
        "price": "8 400 ₽",
        "parameters": "Тип организации: Коммерческая\nТип лицензии: Техподдержка\nПользователь: Юрлицо\nЯзык интерфейса: Русская версия\nНомер записи в реестре отечественного ПО: 369\nНазначение: Рабочая станция\nСрок действия: 24 мес.\nСовместимая архитектура/платформа: x86-64\nСертификаты и стандарты: Без сертификата\nСпособ доставки: Электронный\nВерсия: Орел\nТип техподдержки: Стандартная\nСрок техподдержки: 24 мес.\nРазмер организации: Малый и средний бизнес\nРазмер организации: Крупный бизнес\nТип продукта: софт\nТип поставки: электронная\nSKU: 482095 · В наличии",
        "url": "https://store.softline.ru/astralinux/tc1000x8600digsktws00-st24-482095/",
        "reasons": [
          "Найдено по алиасу «astra linux»."
        ],
        "badges": []
      },
      "site_response": {
        "query": "astra linux на 2 года",
        "understanding": {},
        "results": [],
        "recommendations": [],
        "baseline": {
          "status": "unavailable_missing",
          "reason": "Нет сохранённого снимка для этого запроса",
          "source": null,
          "date": null,
          "original_status": null
        }
      }
    },
    {
      "case": "site/smart cycle 3",
      "query": "astra linux на 2 года",
      "expected": "ranked selection/reason restored; stale conflict suppressed",
      "source_variant": {
        "sku": "482095",
        "name": "Сертификат техподдержки на ОС «Astra Linux Special Edition» для 64-х разрядной платформы на базе п/а x86-64, вариант",
        "url": "https://store.softline.ru/astralinux/tc1000x8600digsktws00-st24-482095/",
        "price": 8400.0,
        "oldprice": null,
        "currency": "RUR",
        "available": true,
        "params": [
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Техподдержка",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "Юрлицо",
            "unit": null
          },
          {
            "name": "Язык интерфейса",
            "value": "Русская версия",
            "unit": null
          },
          {
            "name": "Номер записи в реестре отечественного ПО",
            "value": "369",
            "unit": null
          },
          {
            "name": "Назначение",
            "value": "Рабочая станция",
            "unit": null
          },
          {
            "name": "Срок действия",
            "value": "24 мес.",
            "unit": null
          },
          {
            "name": "Совместимая архитектура/платформа",
            "value": "x86-64",
            "unit": null
          },
          {
            "name": "Сертификаты и стандарты",
            "value": "Без сертификата",
            "unit": null
          },
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Версия",
            "value": "Орел",
            "unit": null
          },
          {
            "name": "Тип техподдержки",
            "value": "Стандартная",
            "unit": null
          },
          {
            "name": "Срок техподдержки",
            "value": "24 мес.",
            "unit": null
          },
          {
            "name": "Размер организации",
            "value": "Малый и средний бизнес",
            "unit": null
          },
          {
            "name": "Размер организации",
            "value": "Крупный бизнес",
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
        "picture": "https://img.softline.com/mcf/499ac01dd028bf7333f09ee91be01323/620c95f917917620cd02/scale-dec-168x168.png",
        "vendor_code": "TC1000X8600DIGSKTWS00-ST24",
        "description": "Язык интерфейса: русская версия • Срок действия: 24 мес. • Платформа: Linux • Тип лицензии: техподдержка • Тип клиента: юрлицо • Минимальная покупка: от 1 шт.",
        "raw_fields": {
          "attributes": {
            "id": "482095",
            "group_id": "121231",
            "available": "true"
          },
          "fields": {
            "name": [
              "Сертификат техподдержки на ОС «Astra Linux Special Edition» для 64-х разрядной платформы на базе п/а x86-64, вариант"
            ],
            "vendor": [
              "Группа Астра"
            ],
            "vendorUrl": [
              "https://store.softline.ru/astralinux/"
            ],
            "vendorCode": [
              "TC1000X8600DIGSKTWS00-ST24"
            ],
            "url": [
              "https://store.softline.ru/astralinux/tc1000x8600digsktws00-st24-482095/"
            ],
            "price": [
              "8400"
            ],
            "currencyId": [
              "RUR"
            ],
            "categoryId": [
              "222320"
            ],
            "picture": [
              "https://img.softline.com/mcf/499ac01dd028bf7333f09ee91be01323/620c95f917917620cd02/scale-dec-168x168.png"
            ],
            "delivery": [
              "false"
            ],
            "pickup": [
              "false"
            ],
            "description": [
              "Язык интерфейса: русская версия • Срок действия: 24 мес. • Платформа: Linux • Тип лицензии: техподдержка • Тип клиента: юрлицо • Минимальная покупка: от 1 шт."
            ],
            "group_id": [
              "121231"
            ]
          }
        }
      },
      "ranked": {
        "product_key": "group:121231",
        "selected_sku": "482095",
        "price": 8400.0,
        "url": "https://store.softline.ru/astralinux/tc1000x8600digsktws00-st24-482095/",
        "explanation": "Найдено по алиасу «astra linux».",
        "constraint_status": {
          "duration_months": "match",
          "os": "match"
        },
        "badges": []
      },
      "actual": {
        "sku": "482095",
        "price": "8 400 ₽",
        "parameters": "Тип организации: Коммерческая\nТип лицензии: Техподдержка\nПользователь: Юрлицо\nЯзык интерфейса: Русская версия\nНомер записи в реестре отечественного ПО: 369\nНазначение: Рабочая станция\nСрок действия: 24 мес.\nСовместимая архитектура/платформа: x86-64\nСертификаты и стандарты: Без сертификата\nСпособ доставки: Электронный\nВерсия: Орел\nТип техподдержки: Стандартная\nСрок техподдержки: 24 мес.\nРазмер организации: Малый и средний бизнес\nРазмер организации: Крупный бизнес\nТип продукта: софт\nТип поставки: электронная\nSKU: 482095 · В наличии",
        "url": "https://store.softline.ru/astralinux/tc1000x8600digsktws00-st24-482095/",
        "reasons": [
          "Найдено по алиасу «astra linux»."
        ],
        "badges": []
      },
      "site_response": {
        "query": "astra linux на 2 года",
        "understanding": {},
        "results": [],
        "recommendations": [],
        "baseline": {
          "status": "unavailable_missing",
          "reason": "Нет сохранённого снимка для этого запроса",
          "source": null,
          "date": null,
          "original_status": null
        }
      }
    },
    {
      "case": "503 to valid unknown",
      "query": "КриптоПро CSP на 24 месяца для 7 пользователей",
      "expected": "unknown duration/users; no badge",
      "source_variant": {
        "sku": "365879",
        "name": "КриптоПро CSP для Astra Linux SE, Сертификат на годовую техническую поддержку СКЗИ КриптоПро CSP класс КС3 на рабочем",
        "url": "https://store.softline.ru/kripto-pro/-365879/",
        "price": 1732.0,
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
            "name": "Тип лицензии",
            "value": "Техподдержка",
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
        "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
        "vendor_code": null,
        "description": "Платформа: Windows • Тип лицензии: техподдержка • Минимальная покупка: от 1 шт.",
        "raw_fields": {
          "attributes": {
            "id": "365879",
            "group_id": "22268",
            "available": "true"
          },
          "fields": {
            "name": [
              "КриптоПро CSP для Astra Linux SE, Сертификат на годовую техническую поддержку СКЗИ КриптоПро CSP класс КС3 на рабочем"
            ],
            "vendor": [
              "КриптоПро"
            ],
            "vendorUrl": [
              "https://store.softline.ru/kripto-pro/"
            ],
            "url": [
              "https://store.softline.ru/kripto-pro/-365879/"
            ],
            "price": [
              "1732"
            ],
            "currencyId": [
              "RUR"
            ],
            "categoryId": [
              "687"
            ],
            "picture": [
              "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png"
            ],
            "delivery": [
              "false"
            ],
            "pickup": [
              "false"
            ],
            "description": [
              "Платформа: Windows • Тип лицензии: техподдержка • Минимальная покупка: от 1 шт."
            ],
            "group_id": [
              "22268"
            ]
          }
        }
      },
      "ranked": {
        "product_key": "group:22268",
        "selected_sku": "413073",
        "price": 9150.0,
        "url": "https://store.softline.ru/kripto-pro/-413073/",
        "explanation": "Найдено по нормализации / алиасу «крипто про csp». Ограничения требуют проверки: users (unknown).",
        "constraint_status": {
          "duration_months": "match",
          "users": "unknown"
        },
        "badges": []
      },
      "actual": {
        "sku": "365879",
        "price": "1 732 ₽",
        "parameters": "Способ доставки: Электронный\nТип лицензии: Техподдержка\nТип организации: Коммерческая\nТип продукта: софт\nТип поставки: электронная\nSKU: 365879 · В наличии",
        "url": "https://store.softline.ru/kripto-pro/-365879/",
        "reasons": [
          "В словаре «крипто про csp» указывает на товар «Программа КриптоПро CSP 5.0».",
          "Срок, мес. «24» — соответствие выбранного варианта не подтверждено.",
          "Пользователи «7» — соответствие выбранного варианта не подтверждено."
        ],
        "badges": []
      }
    }
  ],
  "asset_sha256": {
    "index.html": "3819943ced99be45ef92876909bb6ea9cb1f2892eea5db9bfa9ec95bffec8253",
    "app.js": "4633b092916e9f4923988d20aea019a2e28aa93039614a47aad8512a66c79ba2",
    "style.css": "bfec80e143800b9cbeb1640fb4fb2ea01d807fd65200af00fc274e4f8cb7cb4d"
  },
  "chromium": "159.0.8154.6",
  "requests": [
    {
      "path": "/search",
      "params": {
        "q": "astra linux на 2 года",
        "mode": "smart"
      }
    },
    {
      "path": "/variant-badges",
      "params": {
        "product_key": "group:121231",
        "sku": "517989",
        "q": "astra linux на 2 года"
      },
      "status": 200,
      "body": {
        "product_key": "group:121231",
        "sku": "517989",
        "badges": [
          {
            "label": "Акция",
            "source": "https://store.softline.ru/astralinux/os2200x8618digsktws02-bs12msp-517989/",
            "date": "2026-11-25",
            "conditions": {
              "sku": "517989",
              "price": 5100,
              "oldprice": 6150
            },
            "evidence_status": "feed",
            "sku": "517989"
          }
        ],
        "query": "astra linux на 2 года",
        "constraint_status": {
          "duration_months": "conflict",
          "os": "match"
        }
      },
      "fault": null,
      "delivered_status": 200,
      "delivered_body": "{\"product_key\":\"group:121231\",\"sku\":\"517989\",\"badges\":[{\"label\":\"Акция\",\"source\":\"https://store.softline.ru/astralinux/os2200x8618digsktws02-bs12msp-517989/\",\"date\":\"2026-11-25\",\"conditions\":{\"sku\":\"517989\",\"price\":5100.0,\"oldprice\":6150.0},\"evidence_status\":\"feed\",\"sku\":\"517989\"}],\"query\":\"astra linux на 2 года\",\"constraint_status\":{\"duration_months\":\"conflict\",\"os\":\"match\"}}"
    },
    {
      "path": "/variant-badges",
      "params": {
        "product_key": "group:121231",
        "sku": "517995",
        "q": "astra linux на 2 года"
      },
      "status": 200,
      "body": {
        "product_key": "group:121231",
        "sku": "517995",
        "badges": [
          {
            "label": "Акция",
            "source": "https://store.softline.ru/astralinux/tc1100x8600dig000ws00-bs12msp-517995/",
            "date": "2026-11-25",
            "conditions": {
              "sku": "517995",
              "price": 5600,
              "oldprice": 7900
            },
            "evidence_status": "feed",
            "sku": "517995"
          }
        ],
        "query": "astra linux на 2 года",
        "constraint_status": {
          "duration_months": "conflict",
          "os": "match"
        }
      },
      "fault": "503",
      "delivered_status": 503,
      "delivered_body": "{\"detail\":\"SYNTHETIC transport failure\"}"
    },
    {
      "path": "/variant-badges",
      "params": {
        "product_key": "group:121231",
        "sku": "517995",
        "q": "astra linux на 2 года"
      },
      "status": 200,
      "body": {
        "product_key": "group:121231",
        "sku": "517995",
        "badges": [
          {
            "label": "Акция",
            "source": "https://store.softline.ru/astralinux/tc1100x8600dig000ws00-bs12msp-517995/",
            "date": "2026-11-25",
            "conditions": {
              "sku": "517995",
              "price": 5600,
              "oldprice": 7900
            },
            "evidence_status": "feed",
            "sku": "517995"
          }
        ],
        "query": "astra linux на 2 года",
        "constraint_status": {
          "duration_months": "conflict",
          "os": "match"
        }
      },
      "fault": null,
      "delivered_status": 200,
      "delivered_body": "{\"product_key\":\"group:121231\",\"sku\":\"517995\",\"badges\":[{\"label\":\"Акция\",\"source\":\"https://store.softline.ru/astralinux/tc1100x8600dig000ws00-bs12msp-517995/\",\"date\":\"2026-11-25\",\"conditions\":{\"sku\":\"517995\",\"price\":5600.0,\"oldprice\":7900.0},\"evidence_status\":\"feed\",\"sku\":\"517995\"}],\"query\":\"astra linux на 2 года\",\"constraint_status\":{\"duration_months\":\"conflict\",\"os\":\"match\"}}"
    },
    {
      "path": "/search",
      "params": {
        "q": "astra linux на 2 года",
        "mode": "smart"
      }
    },
    {
      "path": "/variant-badges",
      "params": {
        "product_key": "group:121231",
        "sku": "517989",
        "q": "astra linux на 2 года"
      },
      "status": 200,
      "body": {
        "product_key": "group:121231",
        "sku": "517989",
        "badges": [
          {
            "label": "Акция",
            "source": "https://store.softline.ru/astralinux/os2200x8618digsktws02-bs12msp-517989/",
            "date": "2026-11-25",
            "conditions": {
              "sku": "517989",
              "price": 5100,
              "oldprice": 6150
            },
            "evidence_status": "feed",
            "sku": "517989"
          }
        ],
        "query": "astra linux на 2 года",
        "constraint_status": {
          "duration_months": "conflict",
          "os": "match"
        }
      },
      "fault": null,
      "delivered_status": 200,
      "delivered_body": "{\"product_key\":\"group:121231\",\"sku\":\"517989\",\"badges\":[{\"label\":\"Акция\",\"source\":\"https://store.softline.ru/astralinux/os2200x8618digsktws02-bs12msp-517989/\",\"date\":\"2026-11-25\",\"conditions\":{\"sku\":\"517989\",\"price\":5100.0,\"oldprice\":6150.0},\"evidence_status\":\"feed\",\"sku\":\"517989\"}],\"query\":\"astra linux на 2 года\",\"constraint_status\":{\"duration_months\":\"conflict\",\"os\":\"match\"}}"
    },
    {
      "path": "/variant-badges",
      "params": {
        "product_key": "group:121231",
        "sku": "517995",
        "q": "astra linux на 2 года"
      },
      "status": 200,
      "body": {
        "product_key": "group:121231",
        "sku": "517995",
        "badges": [
          {
            "label": "Акция",
            "source": "https://store.softline.ru/astralinux/tc1100x8600dig000ws00-bs12msp-517995/",
            "date": "2026-11-25",
            "conditions": {
              "sku": "517995",
              "price": 5600,
              "oldprice": 7900
            },
            "evidence_status": "feed",
            "sku": "517995"
          }
        ],
        "query": "astra linux на 2 года",
        "constraint_status": {
          "duration_months": "conflict",
          "os": "match"
        }
      },
      "fault": "network"
    },
    {
      "path": "/search",
      "params": {
        "q": "astra linux на 2 года",
        "mode": "smart"
      }
    },
    {
      "path": "/variant-badges",
      "params": {
        "product_key": "group:121231",
        "sku": "517989",
        "q": "astra linux на 2 года"
      },
      "status": 200,
      "body": {
        "product_key": "group:121231",
        "sku": "517989",
        "badges": [
          {
            "label": "Акция",
            "source": "https://store.softline.ru/astralinux/os2200x8618digsktws02-bs12msp-517989/",
            "date": "2026-11-25",
            "conditions": {
              "sku": "517989",
              "price": 5100,
              "oldprice": 6150
            },
            "evidence_status": "feed",
            "sku": "517989"
          }
        ],
        "query": "astra linux на 2 года",
        "constraint_status": {
          "duration_months": "conflict",
          "os": "match"
        }
      },
      "fault": null,
      "delivered_status": 200,
      "delivered_body": "{\"product_key\":\"group:121231\",\"sku\":\"517989\",\"badges\":[{\"label\":\"Акция\",\"source\":\"https://store.softline.ru/astralinux/os2200x8618digsktws02-bs12msp-517989/\",\"date\":\"2026-11-25\",\"conditions\":{\"sku\":\"517989\",\"price\":5100.0,\"oldprice\":6150.0},\"evidence_status\":\"feed\",\"sku\":\"517989\"}],\"query\":\"astra linux на 2 года\",\"constraint_status\":{\"duration_months\":\"conflict\",\"os\":\"match\"}}"
    },
    {
      "path": "/variant-badges",
      "params": {
        "product_key": "group:121231",
        "sku": "517989",
        "q": "astra linux на 2 года"
      },
      "status": 200,
      "body": {
        "product_key": "group:121231",
        "sku": "517989",
        "badges": [
          {
            "label": "Акция",
            "source": "https://store.softline.ru/astralinux/os2200x8618digsktws02-bs12msp-517989/",
            "date": "2026-11-25",
            "conditions": {
              "sku": "517989",
              "price": 5100,
              "oldprice": 6150
            },
            "evidence_status": "feed",
            "sku": "517989"
          }
        ],
        "query": "astra linux на 2 года",
        "constraint_status": {
          "duration_months": "conflict",
          "os": "match"
        }
      },
      "fault": "404",
      "delivered_status": 404,
      "delivered_body": "{\"detail\":\"SYNTHETIC transport failure\"}"
    },
    {
      "path": "/search",
      "params": {
        "q": "astra linux на 2 года",
        "mode": "smart"
      }
    },
    {
      "path": "/variant-badges",
      "params": {
        "product_key": "group:121231",
        "sku": "517995",
        "q": "astra linux на 2 года"
      },
      "status": 200,
      "body": {
        "product_key": "group:121231",
        "sku": "517995",
        "badges": [
          {
            "label": "Акция",
            "source": "https://store.softline.ru/astralinux/tc1100x8600dig000ws00-bs12msp-517995/",
            "date": "2026-11-25",
            "conditions": {
              "sku": "517995",
              "price": 5600,
              "oldprice": 7900
            },
            "evidence_status": "feed",
            "sku": "517995"
          }
        ],
        "query": "astra linux на 2 года",
        "constraint_status": {
          "duration_months": "conflict",
          "os": "match"
        }
      },
      "fault": "json",
      "delivered_status": 200,
      "delivered_body": "{SYNTHETIC invalid JSON"
    },
    {
      "path": "/variant-badges",
      "params": {
        "product_key": "group:121231",
        "sku": "517989",
        "q": "astra linux на 2 года"
      },
      "status": 200,
      "body": {
        "product_key": "group:121231",
        "sku": "517989",
        "badges": [
          {
            "label": "Акция",
            "source": "https://store.softline.ru/astralinux/os2200x8618digsktws02-bs12msp-517989/",
            "date": "2026-11-25",
            "conditions": {
              "sku": "517989",
              "price": 5100,
              "oldprice": 6150
            },
            "evidence_status": "feed",
            "sku": "517989"
          }
        ],
        "query": "astra linux на 2 года",
        "constraint_status": {
          "duration_months": "conflict",
          "os": "match"
        }
      },
      "fault": null,
      "delivered_status": 200,
      "delivered_body": "{\"product_key\":\"group:121231\",\"sku\":\"517989\",\"badges\":[{\"label\":\"Акция\",\"source\":\"https://store.softline.ru/astralinux/os2200x8618digsktws02-bs12msp-517989/\",\"date\":\"2026-11-25\",\"conditions\":{\"sku\":\"517989\",\"price\":5100.0,\"oldprice\":6150.0},\"evidence_status\":\"feed\",\"sku\":\"517989\"}],\"query\":\"astra linux на 2 года\",\"constraint_status\":{\"duration_months\":\"conflict\",\"os\":\"match\"}}"
    },
    {
      "path": "/suggest",
      "params": {
        "q": "аст"
      }
    },
    {
      "path": "/search",
      "params": {
        "q": "Astra Linux Special Edition",
        "mode": "smart"
      }
    },
    {
      "path": "/search",
      "params": {
        "q": "astra linux на 2 года",
        "mode": "smart"
      }
    },
    {
      "path": "/variant-badges",
      "params": {
        "product_key": "group:121231",
        "sku": "517995",
        "q": "astra linux на 2 года"
      },
      "status": 200,
      "body": {
        "product_key": "group:121231",
        "sku": "517995",
        "badges": [
          {
            "label": "Акция",
            "source": "https://store.softline.ru/astralinux/tc1100x8600dig000ws00-bs12msp-517995/",
            "date": "2026-11-25",
            "conditions": {
              "sku": "517995",
              "price": 5600,
              "oldprice": 7900
            },
            "evidence_status": "feed",
            "sku": "517995"
          }
        ],
        "query": "astra linux на 2 года",
        "constraint_status": {
          "duration_months": "conflict",
          "os": "match"
        }
      },
      "fault": null,
      "delivered_status": 200,
      "delivered_body": "{\"product_key\":\"group:121231\",\"sku\":\"517995\",\"badges\":[{\"label\":\"Акция\",\"source\":\"https://store.softline.ru/astralinux/tc1100x8600dig000ws00-bs12msp-517995/\",\"date\":\"2026-11-25\",\"conditions\":{\"sku\":\"517995\",\"price\":5600.0,\"oldprice\":7900.0},\"evidence_status\":\"feed\",\"sku\":\"517995\"}],\"query\":\"astra linux на 2 года\",\"constraint_status\":{\"duration_months\":\"conflict\",\"os\":\"match\"}}"
    },
    {
      "path": "/search",
      "params": {
        "q": "astra linux на 2 года",
        "mode": "site"
      }
    },
    {
      "path": "/search",
      "params": {
        "q": "astra linux на 2 года",
        "mode": "smart"
      }
    },
    {
      "path": "/search",
      "params": {
        "q": "astra linux на 2 года",
        "mode": "smart"
      }
    },
    {
      "path": "/variant-badges",
      "params": {
        "product_key": "group:121231",
        "sku": "517995",
        "q": "astra linux на 2 года"
      },
      "status": 200,
      "body": {
        "product_key": "group:121231",
        "sku": "517995",
        "badges": [
          {
            "label": "Акция",
            "source": "https://store.softline.ru/astralinux/tc1100x8600dig000ws00-bs12msp-517995/",
            "date": "2026-11-25",
            "conditions": {
              "sku": "517995",
              "price": 5600,
              "oldprice": 7900
            },
            "evidence_status": "feed",
            "sku": "517995"
          }
        ],
        "query": "astra linux на 2 года",
        "constraint_status": {
          "duration_months": "conflict",
          "os": "match"
        }
      },
      "fault": null,
      "delivered_status": 200,
      "delivered_body": "{\"product_key\":\"group:121231\",\"sku\":\"517995\",\"badges\":[{\"label\":\"Акция\",\"source\":\"https://store.softline.ru/astralinux/tc1100x8600dig000ws00-bs12msp-517995/\",\"date\":\"2026-11-25\",\"conditions\":{\"sku\":\"517995\",\"price\":5600.0,\"oldprice\":7900.0},\"evidence_status\":\"feed\",\"sku\":\"517995\"}],\"query\":\"astra linux на 2 года\",\"constraint_status\":{\"duration_months\":\"conflict\",\"os\":\"match\"}}"
    },
    {
      "path": "/search",
      "params": {
        "q": "astra linux на 2 года",
        "mode": "site"
      }
    },
    {
      "path": "/search",
      "params": {
        "q": "astra linux на 2 года",
        "mode": "smart"
      }
    },
    {
      "path": "/search",
      "params": {
        "q": "astra linux на 2 года",
        "mode": "smart"
      }
    },
    {
      "path": "/variant-badges",
      "params": {
        "product_key": "group:121231",
        "sku": "517995",
        "q": "astra linux на 2 года"
      },
      "status": 200,
      "body": {
        "product_key": "group:121231",
        "sku": "517995",
        "badges": [
          {
            "label": "Акция",
            "source": "https://store.softline.ru/astralinux/tc1100x8600dig000ws00-bs12msp-517995/",
            "date": "2026-11-25",
            "conditions": {
              "sku": "517995",
              "price": 5600,
              "oldprice": 7900
            },
            "evidence_status": "feed",
            "sku": "517995"
          }
        ],
        "query": "astra linux на 2 года",
        "constraint_status": {
          "duration_months": "conflict",
          "os": "match"
        }
      },
      "fault": null,
      "delivered_status": 200,
      "delivered_body": "{\"product_key\":\"group:121231\",\"sku\":\"517995\",\"badges\":[{\"label\":\"Акция\",\"source\":\"https://store.softline.ru/astralinux/tc1100x8600dig000ws00-bs12msp-517995/\",\"date\":\"2026-11-25\",\"conditions\":{\"sku\":\"517995\",\"price\":5600.0,\"oldprice\":7900.0},\"evidence_status\":\"feed\",\"sku\":\"517995\"}],\"query\":\"astra linux на 2 года\",\"constraint_status\":{\"duration_months\":\"conflict\",\"os\":\"match\"}}"
    },
    {
      "path": "/search",
      "params": {
        "q": "astra linux на 2 года",
        "mode": "site"
      }
    },
    {
      "path": "/search",
      "params": {
        "q": "astra linux на 2 года",
        "mode": "smart"
      }
    },
    {
      "path": "/search",
      "params": {
        "q": "КриптоПро CSP на 24 месяца для 7 пользователей",
        "mode": "smart"
      }
    },
    {
      "path": "/variant-badges",
      "params": {
        "product_key": "group:22268",
        "sku": "197905",
        "q": "КриптоПро CSP на 24 месяца для 7 пользователей"
      },
      "status": 200,
      "body": {
        "product_key": "group:22268",
        "sku": "197905",
        "badges": [],
        "query": "КриптоПро CSP на 24 месяца для 7 пользователей",
        "constraint_status": {
          "duration_months": "conflict",
          "users": "unknown"
        }
      },
      "fault": "503",
      "delivered_status": 503,
      "delivered_body": "{\"detail\":\"SYNTHETIC transport failure\"}"
    },
    {
      "path": "/variant-badges",
      "params": {
        "product_key": "group:22268",
        "sku": "365879",
        "q": "КриптоПро CSP на 24 месяца для 7 пользователей"
      },
      "status": 200,
      "body": {
        "product_key": "group:22268",
        "sku": "365879",
        "badges": [],
        "query": "КриптоПро CSP на 24 месяца для 7 пользователей",
        "constraint_status": {
          "duration_months": "unknown",
          "users": "unknown"
        }
      },
      "fault": null,
      "delivered_status": 200,
      "delivered_body": "{\"product_key\":\"group:22268\",\"sku\":\"365879\",\"badges\":[],\"query\":\"КриптоПро CSP на 24 месяца для 7 пользователей\",\"constraint_status\":{\"duration_months\":\"unknown\",\"users\":\"unknown\"}}"
    }
  ],
  "javascript_errors": [],
  "cleanup": "Chromium disconnected; real_http server closed and thread joined",
  "seconds": 9.7
}
```

## Complete public API boundary responses

Captured on revision `6c3d9e6633c389ba093514177ca42327cebd52cb`, Python 3.14.7,
through `fastapi.testclient.TestClient(create_app(products=parse_feed(...)))`.
The two dedicated pytest tests reproduce these statuses and the independently expected
constraint verdicts, and additionally check recovery and complete caller-input preservation.

```json
[
  {
    "path": "/variant-badges",
    "params": {
      "product_key": "group:121231",
      "sku": "197905",
      "q": "astra linux на 2 года"
    },
    "expected_status": 404,
    "actual_status": 404,
    "body": {
      "detail": "Product or SKU not found"
    }
  },
  {
    "path": "/variant-badges",
    "params": {
      "product_key": "group:121231",
      "sku": "517995",
      "q": "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
    },
    "expected_status": 422,
    "actual_status": 422,
    "body": {
      "detail": [
        {
          "type": "string_too_long",
          "loc": [
            "query",
            "q"
          ],
          "msg": "String should have at most 1000 characters",
          "input": "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",
          "ctx": {
            "max_length": 1000
          }
        }
      ]
    }
  },
  {
    "path": "/variant-badges",
    "params": {
      "product_key": "group:121231",
      "sku": "517995",
      "q": "astra linux на 2 года"
    },
    "expected_status": 200,
    "actual_status": 200,
    "body": {
      "product_key": "group:121231",
      "sku": "517995",
      "badges": [
        {
          "label": "Акция",
          "source": "https://store.softline.ru/astralinux/tc1100x8600dig000ws00-bs12msp-517995/",
          "date": "2026-11-25",
          "conditions": {
            "sku": "517995",
            "price": 5600.0,
            "oldprice": 7900.0
          },
          "evidence_status": "feed",
          "sku": "517995"
        }
      ],
      "query": "astra linux на 2 года",
      "constraint_status": {
        "duration_months": "conflict",
        "os": "match"
      }
    }
  },
  {
    "path": "/search",
    "params": {
      "q": "astra linux на 2 года",
      "mode": "site"
    },
    "expected_status": 200,
    "actual_status": 200,
    "body": {
      "query": "astra linux на 2 года",
      "understanding": {},
      "results": [],
      "recommendations": [],
      "baseline": {
        "status": "unavailable_missing",
        "reason": "Нет сохранённого снимка для этого запроса",
        "source": null,
        "date": null,
        "original_status": null
      }
    }
  },
  {
    "path": "/variant-badges",
    "params": {
      "product_key": "group:22268",
      "sku": "365879",
      "q": "КриптоПро CSP на 24 месяца для 7 пользователей"
    },
    "expected_status": 200,
    "actual_status": 200,
    "body": {
      "product_key": "group:22268",
      "sku": "365879",
      "badges": [],
      "query": "КриптоПро CSP на 24 месяца для 7 пользователей",
      "constraint_status": {
        "duration_months": "unknown",
        "users": "unknown"
      }
    }
  }
]
```

## Fresh committed-source export control

Exported tracked src, knowledge, web, pyproject.toml, genuine feed fixture, existing HTTP harness and dedicated test using git archive at 38e6163. No ignored index/baseline inputs were copied. Fixture SHA-256 also matched the independently read e34b264 git blob. With PYTHONPATH and SEARCH_PROJECT_ROOT pointing to this export, targeted pytest passed 2 tests in 2.61s; the same optional browser command passed all ten cases with complete case objects identical to the original capture. This is a source-export reproducibility control using installed locked dependencies, not a claim of a new dependency installation.

The fresh browser command was:

```sh
PYTHONPATH="$PWD/.agflow/run/fresh-recovery/src" SEARCH_PROJECT_ROOT="$PWD/.agflow/run/fresh-recovery" uv run --offline --no-sync --with playwright python .agflow/run/fresh-recovery/tests/test_audit_web_errors.py --browser > .agflow/run/T1310-browser-fresh.json
```

```json
{
  "revision": "38e616366563c36059179a7d3e0ca5cf7e6dcfc0",
  "utc": "2026-11-26T19:49:27.914471+00:00",
  "python": "3.14.7 (main, Aug  5 2026, 10:29:49) [Clang 21.0.0 (clang-2100.1.1.101)]",
  "chromium": "159.0.8154.6",
  "seconds": 8.387,
  "fixture_sha256": "33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678",
  "asset_sha256": {
    "index.html": "3819943ced99be45ef92876909bb6ea9cb1f2892eea5db9bfa9ec95bffec8253",
    "app.js": "4633b092916e9f4923988d20aea019a2e28aa93039614a47aad8512a66c79ba2",
    "style.css": "bfec80e143800b9cbeb1640fb4fb2ea01d807fd65200af00fc274e4f8cb7cb4d"
  },
  "cleanup": "Chromium disconnected; real_http server closed and thread joined",
  "javascript_errors": [],
  "case_count": 10,
  "cases_sha256": "cd4519cd3181996e3dc0e3d4c8c01bc25468ea5a6d63c6656b44e24e226516e9",
  "comparison": "All ten complete case objects equal the original recorded browser evidence"
}
```
