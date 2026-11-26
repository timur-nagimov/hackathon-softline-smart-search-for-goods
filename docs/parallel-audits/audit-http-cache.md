# HTTP validators and concurrent response isolation — T-1301

Bounded independent regression audit for SPEC F7/AC-11 and §7. No production,
existing tests, shared configuration, frozen labels or historical evidence changed.
No full-catalogue quality, performance, website coverage or browser claim follows.

## Revision, sources and reproduction

Initial reviewed main: `e34b26438f4332638a120a73b070df3d977b3173`.
The generated transcript below pins the exact observed revision, UTC time, runtime,
test SHA-256 and genuine committed fixture SHA-256. Every JSON response is recorded
in full, including rejected inputs. Asset/page bodies are checked against their
source or content type, with complete headers, byte counts and SHA-256 recorded.
Repeated identical requests must match the entire first recorded response.

```bash
uv run --offline --no-sync pytest -q tests/test_audit_http_cache.py
HTTP_AUDIT_RECORD=1 PYTHONHASHSEED=0 uv run --offline --no-sync pytest -q tests/test_audit_http_cache.py
bash scripts/check.sh
```

The optional recording command regenerates only the transcript section of this
report. Normal tests never rewrite it. All HTTP calls use actual FastAPI routes
through lifespan-managed TestClient; no listening server or network acquisition.

The input is a **fixture-derived subset**, five complete genuine variants in four
families, retaining original names, URLs, parameters, descriptions and raw fields.
Only product-level minimum price/availability aggregates are recomputed over that
subset. Tests independently compare SKU, family, URL, name, price, oldprice,
availability and every ordered parameter with the source XML. Fixture and knowledge
file hashes and original caller products must remain unchanged.

| Family | SKU | Relevant independent source evidence |
| --- | --- | --- |
| Astra Linux `group:121231` | `517989` | 12 months; Linux; available; 5100 RUR, oldprice 6150; catalogue date 2026-11-25 |
| Astra Linux `group:121231` | `482091` | 12-month technical support; Linux; no oldprice, so no discount |
| КриптоПро `group:22268` | `197894` | Title explicitly says version 5.0; no 17-device assertion |
| AnyDesk `group:306539` | `402265` | Title/parameter explicitly say one year / 12 months |
| Office `group:391338` | `473582` | Title explicitly says 2024 and one PC |

Source URLs and full selected variants are retained in the HTTP transcript's search
responses. Selection discount source is specifically
`https://store.softline.ru/astralinux/os2200x8618digsktws02-bs12msp-517989/`.
The original fixture catalogue observation date is not substituted with request time.

## Independently stated expectations and observations

Each selection below is a novel query + SKU combination relative to the prior basic
concurrency audit. The expected term/version/capacity judgments come from the source
fields above, independently of serial response equality. `os=match` for Astra is
also required because the interpreter retains the named Astra Linux platform and
these variants explicitly describe Linux. No unknown capacity is treated as a match.

| Request (`GET /variant-badges`) | Expected complete constraint status | Expected outcome |
| --- | --- | --- |
| Astra `517989`, `q=Astra Linux на 12 месяцев` | `duration_months=match, os=match` | 200; own dated discount |
| Astra `517989`, `q=Astra Linux на 37 месяцев` | `duration_months=conflict, os=match` | 200; own discount remains independent of suitability |
| Astra `482091`, `q=Astra Linux на 12 месяцев` | `duration_months=match, os=match` | 200; empty badges |
| CSP `197894`, `q=КриптоПро CSP версия 5.0 на 17 устройств` | `version=match, devices=unknown` | 200; empty badges |
| CSP `197894`, `q=КриптоПро CSP версия 4.0` | `version=conflict` | 200; empty badges |
| AnyDesk `402265`, `q=AnyDesk на 37 месяцев` | `duration_months=conflict` | 200; empty badges |

The tests require each response to equal a literal expected JSON object, before
and after an unrelated smart search. The transient failure/retry and two-app cases
likewise compare complete selection objects, not just status codes.

- Cross-family `Astra/197894`, `CSP/517989` and `Office/197894` selections must return
  404 with `{"detail":"Product or SKU not found"}`. A missing SKU, BEL in selection
  query, control character in suggestion query and invalid search mode must return
  422 with structured query-validation detail. Each serial error is followed by a
  valid conflicting Astra selection; the full correct result must survive.
- Missing `mode=site` evidence for `Astra Linux на 37 месяцев` is HTTP 200 with
  `baseline.status=unavailable_missing`, null provenance fields, and empty results
  and recommendations. This is unavailable evidence, never an observed empty
  website search or an HTTP selection failure.
- Synthetic transient control: the actual selection route's badge delegate raises
  once under a scoped patch. HTTP returns 500, `text/plain; charset=utf-8`, and
  `Internal Server Error`. Removing the patch restores the exact successful
  selection, and another product's evidence still works. This is a simulated
  failure, not a discovered current production exception.
- `/app.js` and `/style.css` must return their exact committed bytes, correct MIME,
  length, ETag, Last-Modified and declared `Accept-Ranges: bytes`. Matching and
  mismatching `If-None-Match`, plus matching `If-Modified-Since`, currently return
  complete 200 bodies. This is observed behavior; the contract adds no 304 or
  Cache-Control requirement. Matching `If-Range` with `Range: bytes=2-8` must return
  the exact seven source bytes and correct 206 Content-Range; a stale If-Range
  must return the complete 200 body. Dynamic JSON must not inherit an asset's
  validator. Neither assets, landing page nor dynamic responses declare Cache-Control.
- A barrier forces the genuine search computation for `AnyDesk на 37 месяцев` and
  genuine CSP selection badge computation to coexist, with both computed outputs
  retained before release. Two more caller threads issue 404 and 422 selections.
  Both launch orders must match whole serial JSON, statuses, and catalogue snapshots.
  This adds failed selections and licence evidence to the earlier search-only audit.
- Two independently started apps use the same Astra identity/SKU/URL. App A retains
  the genuine 12-month available SKU. **Synthetic B** changes only that copy's term
  to 37 months and availability to false. Each warms `/search` for the same query;
  concurrent selections must yield A's `conflict` with its own discount versus B's
  `match` with no discount. Mutating/clearing B's caller data after startup and
  editing decoded nested badge conditions must not change either retained app.
  The altered snapshot is explicitly a sensitivity control, not feed evidence.

No stale response reuse, cross-app evidence contamination or recovery defect was
observed within these boundaries. Initial test-author expectations omitted the
interpreter's documented Astra OS requirement; assertions were expanded to check
that requirement explicitly. This was not a product failure or a relaxed check.

## Validation record

- Focused run: 12 passed in 1.54s before the additional range assertions.
- Final focused transcript run on `6057ae1ea59cfacc1eb2f96c5ccdb97394310546`:
  `HTTP_AUDIT_RECORD=1 PYTHONHASHSEED=0 uv run --offline --no-sync pytest -q tests/test_audit_http_cache.py`
  exited 0; 12 passed, one existing deprecation warning, in 4.11s (Python 3.14.7).
  Independent transcript verification checked revision/test/feed hashes, all 41 HTTP
  objects, all 20 recorded whole search variant rows against source models or the
  explicitly stated synthetic changes, and all recorded asset body hashes/lengths.
  Status counts: 31 HTTP 200, two 206, three 404, four 422, one injected 500.
- Canonical unfiltered `bash scripts/check.sh`, started 2026-11-26 20:07:46 UTC
  on merged `6057ae1ea59cfacc1eb2f96c5ccdb97394310546`: process exit 0;
  ruff printed `All checks passed!`; pytest collected and passed all 4,592 tests,
  with one existing warning, in 624.77s. Total shell runtime was 648s.
  The sole intervening commit, `ad5373e`, updated this report only.
  Local log SHA-256:
  `74ba8e23e490fe313818efd5c57fdd10a95e7ce1c39b0947d1f1cdb4bb4e9f92`.
- Merged origin/main `955b45e63fa8896894d4091d3faa5596225176c8` as
  `6057ae1ea59cfacc1eb2f96c5ccdb97394310546`. Whole owned test/report diff reviewed;
  only the two assigned paths differ from main. No production or shared wiring changes.
- Restart continuity: the earlier check sessions and temporary logs did not survive.
  The first launch in this checkout could not spawn pytest/ruff because dependencies
  were absent. `bash scripts/install.sh` restored the committed lock successfully;
  neither failed launch is represented as a passing check.

The installed Starlette emits an existing httpx TestClient deprecation warning.
The tests use the project's committed dependencies and do not suppress it.

## Resumed integration validation — 2026-11-26 21:17 UTC

- Preserved the historical transcript below and its original observed revision.
  Merged current origin/main `78b4dbbea4f8a46827e9648e2aed73da3770defb`
  as `c6c9528959c9026d4c4a61fb57b9323fd6bf9d11`; the audit test bytes are unchanged.
- Actual runner: `10.211.59.139-vpn.dhcp.yndx.net` (R1002), checkout
  `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1301-e2-a4`.
  The first focused check exited 2 before tests because the resumed checkout lacked
  installed ruff. Standard `bash scripts/install.sh` then exited 0 using the lock.
- On `c6c9528`, `bash scripts/check.sh -q tests/test_audit_http_cache.py`
  exited 0: ruff passed; all 12 tests passed, one existing warning, in 3.17s.
  This was a focused run, not an unfiltered canonical check.
- Independently rechecked all 41 historical observations, both test/feed hashes,
  all 20 complete search variant rows against committed source models or the
  stated synthetic-B edits, and all recorded asset body hashes and byte lengths.
  Counts remain 31 HTTP 200, two 206, three 404, four 422 and one injected 500.
- Earlier submission S-1294 was refused after its runner check timed out at 600s;
  that timeout is not a pass. The successful 648s local run above remains historical
  evidence for its stated revision. Current main has a separate confirmed check
  pass on R1001, which does not validate this merged task branch on R1002.
- Current-branch unfiltered validation is pending explicit admission from the lead
  for this actual runner, under the serial heavy-check scheduling restriction.
  Lead message #3502 confirms no R1002 full check is admitted while T-1323 repairs
  the measured archive-parse memory blocker; local install success does not
  establish operator remediation. The task is ready for that validation slot.
  No production defect was observed, no oracle was changed, and no server was left
  running. Only the two owned audit paths differ from current main.

<!-- generated transcript -->

```json
{
  "metadata": {
    "revision": "6057ae1ea59cfacc1eb2f96c5ccdb97394310546",
    "utc": "2026-11-26T20:07:46.790055+00:00",
    "python": "3.14.7",
    "fastapi": "0.165.0",
    "starlette": "1.10.0",
    "httpx": "0.28.1",
    "feed_sha256": "33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678",
    "test_sha256": "a313141c97881bdbfbc2cade77be42602dd3a05975fe20f9c0a27418459b7cb0",
    "source_skus": {
      "group:22268": [
        "197894"
      ],
      "group:391338": [
        "473582"
      ],
      "group:121231": [
        "482091",
        "517989"
      ],
      "group:306539": [
        "402265"
      ]
    }
  },
  "observations": [
    {
      "snapshot": "genuine",
      "path": "/variant-badges",
      "params": {
        "product_key": "group:121231",
        "sku": "517989",
        "q": "Astra Linux на 12 месяцев"
      },
      "request_headers": null,
      "status": 200,
      "headers": {
        "content-length": "394",
        "content-type": "application/json"
      },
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
              "price": 5100.0,
              "oldprice": 6150.0
            },
            "evidence_status": "feed",
            "sku": "517989"
          }
        ],
        "query": "Astra Linux на 12 месяцев",
        "constraint_status": {
          "duration_months": "match",
          "os": "match"
        }
      }
    },
    {
      "snapshot": "genuine",
      "path": "/search",
      "params": {
        "q": "Microsoft Office 2024 на 23 пользователя"
      },
      "request_headers": null,
      "status": 200,
      "headers": {
        "content-length": "17559",
        "content-type": "application/json"
      },
      "body": {
        "query": "Microsoft Office 2024 на 23 пользователя",
        "understanding": {
          "normalized": "microsoft office 2024 на 23 пользователя",
          "intent": "product",
          "entities": [
            {
              "target": "family:Microsoft Office",
              "relation": "alias",
              "scope": "Named entity only; preserve version, edition, OS, counts, term and renewal constraints.",
              "evidence_status": "proposed",
              "kind": "product",
              "product_key": "group:391338",
              "name": "Microsoft Office 2024 для дома и бизнеса",
              "family": "Microsoft Office",
              "matched": "microsoft office",
              "requested_identity": "microsoft office 2024 на 23 пользователя",
              "mechanism": "translit"
            }
          ],
          "constraints": {
            "year": 2024,
            "users": 23
          },
          "mechanisms": [
            "normalization",
            "translit"
          ],
          "sources": [
            {
              "source": "https://www.microsoft.com/en-us/microsoft-365",
              "date": "2026-11-26",
              "verified_by": "agent:A-1010",
              "relation": "alias",
              "from": "microsoft office",
              "to": "family:Microsoft Office",
              "scope": "Named entity only; preserve version, edition, OS, counts, term and renewal constraints.",
              "evidence_status": "proposed",
              "note": "Proposed interpretation; source supports entity identity, not observed query usage."
            }
          ]
        },
        "results": [
          {
            "product_key": "group:391338",
            "name": "Microsoft Office 2024 для дома и бизнеса",
            "vendor": "Microsoft Corporation",
            "product_type": "софт",
            "category_ids": [
              "1145"
            ],
            "section": "Поиск по смыслу",
            "explanation": "Найдено по транслитерации (транслит) «microsoft office». Предложенная интерпретация; область: Named entity only; preserve version, edition, OS, counts, term and renewal constraints. Ограничения требуют проверки: users (unknown).",
            "score": 75993.0,
            "score_components": {
              "identity": 76000.0,
              "full_text": 0.0,
              "intent": 0.0,
              "constraints": -10,
              "availability": 2.0,
              "known_price": 1.0
            },
            "relevant": true,
            "constraint_status": {
              "year": "match",
              "users": "unknown"
            },
            "variants": [
              {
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
              }
            ],
            "selected_sku": "473582",
            "price": 36584.0,
            "url": "https://store.softline.ru/microsoft/ep2-06605-473582/",
            "picture": "https://img.softline.com/mcf/9750454e02f952df82b7e776ce69c4a1/c7e8967111894c7e8d01/scale-dec-168x168.jpg",
            "badges": [],
            "sources": [
              {
                "source": "https://www.microsoft.com/en-us/microsoft-365",
                "date": "2026-11-26",
                "verified_by": "agent:A-1010",
                "relation": "alias",
                "from": "microsoft office",
                "to": "family:Microsoft Office",
                "scope": "Named entity only; preserve version, edition, OS, counts, term and renewal constraints.",
                "evidence_status": "proposed",
                "note": "Proposed interpretation; source supports entity identity, not observed query usage."
              }
            ]
          },
          {
            "product_key": "group:121231",
            "name": "Astra Linux Special Edition",
            "vendor": "Группа Астра",
            "product_type": "софт",
            "category_ids": [
              "222320"
            ],
            "section": "Популярное в категории",
            "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет.",
            "score": 3.0,
            "score_components": {
              "identity": 0.0,
              "full_text": 0.0,
              "intent": 0.0,
              "constraints": 0.0,
              "availability": 2.0,
              "known_price": 1.0
            },
            "relevant": false,
            "constraint_status": {
              "year": "unknown",
              "users": "unknown"
            },
            "variants": [
              {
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
              {
                "sku": "482091",
                "name": "Сертификат техподдержки на ОС «Astra Linux Special Edition» для 64-х разрядной платформы на базе п/а x86-64, вариант",
                "url": "https://store.softline.ru/astralinux/tc1000x8600digsktws00-pr12-482091/",
                "price": 12600.0,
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
                    "name": "Номер записи в реестре отечественного ПО",
                    "value": "369",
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
                    "name": "Назначение",
                    "value": "Рабочая станция",
                    "unit": null
                  },
                  {
                    "name": "Тип техподдержки",
                    "value": "Привилегированная",
                    "unit": null
                  },
                  {
                    "name": "Срок техподдержки",
                    "value": "12 мес.",
                    "unit": null
                  },
                  {
                    "name": "Размер организации",
                    "value": "Крупный бизнес",
                    "unit": null
                  },
                  {
                    "name": "Язык интерфейса",
                    "value": "Русская версия",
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
                "vendor_code": "TC1000X8600DIGSKTWS00-PR12",
                "description": "Язык интерфейса: русская версия • Срок действия: 12 мес. • Платформа: Linux • Тип лицензии: техподдержка • Тип клиента: юрлицо • Минимальная покупка: от 1 шт.",
                "raw_fields": {
                  "attributes": {
                    "id": "482091",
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
                      "TC1000X8600DIGSKTWS00-PR12"
                    ],
                    "url": [
                      "https://store.softline.ru/astralinux/tc1000x8600digsktws00-pr12-482091/"
                    ],
                    "price": [
                      "12600"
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
              }
            ],
            "selected_sku": "517989",
            "price": 5100.0,
            "url": "https://store.softline.ru/astralinux/os2200x8618digsktws02-bs12msp-517989/",
            "picture": "https://img.softline.com/mcf/499ac01dd028bf7333f09ee91be01323/620c95f917917620cd02/scale-dec-168x168.png",
            "badges": [
              {
                "label": "Акция",
                "source": "https://store.softline.ru/astralinux/os2200x8618digsktws02-bs12msp-517989/",
                "date": "2026-11-25",
                "conditions": {
                  "sku": "517989",
                  "price": 5100.0,
                  "oldprice": 6150.0
                },
                "evidence_status": "feed"
              }
            ],
            "sources": []
          },
          {
            "product_key": "group:22268",
            "name": "Программа КриптоПро CSP 5.0",
            "vendor": "КриптоПро",
            "product_type": "софт",
            "category_ids": [
              "687"
            ],
            "section": "Популярное в категории",
            "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет.",
            "score": 3.0,
            "score_components": {
              "identity": 0.0,
              "full_text": 0.0,
              "intent": 0.0,
              "constraints": 0.0,
              "availability": 2.0,
              "known_price": 1.0
            },
            "relevant": false,
            "constraint_status": {
              "year": "unknown",
              "users": "unknown"
            },
            "variants": [
              {
                "sku": "197894",
                "name": "КриптоПро CSP версии 5.0 (Номер ЕРРП: 4332), Лицензия на обновление СКЗИ КриптоПро CSP до версии 5.0 на одном рабочем",
                "url": "https://store.softline.ru/kripto-pro/-197894/",
                "price": 1850.0,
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
                    "name": "Срок действия",
                    "value": "бессрочная",
                    "unit": null
                  },
                  {
                    "name": "Тип организации",
                    "value": "Коммерческая",
                    "unit": null
                  },
                  {
                    "name": "Тип лицензии",
                    "value": "Обновление",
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
                "description": "Срок действия: бессрочная лицензия • Платформа: Windows • Тип лицензии: обновление • Минимальная покупка: от 1 шт.",
                "raw_fields": {
                  "attributes": {
                    "id": "197894",
                    "group_id": "22268",
                    "available": "true"
                  },
                  "fields": {
                    "name": [
                      "КриптоПро CSP версии 5.0 (Номер ЕРРП: 4332), Лицензия на обновление СКЗИ КриптоПро CSP до версии 5.0 на одном рабочем"
                    ],
                    "vendor": [
                      "КриптоПро"
                    ],
                    "vendorUrl": [
                      "https://store.softline.ru/kripto-pro/"
                    ],
                    "url": [
                      "https://store.softline.ru/kripto-pro/-197894/"
                    ],
                    "price": [
                      "1850"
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
                      "Срок действия: бессрочная лицензия • Платформа: Windows • Тип лицензии: обновление • Минимальная покупка: от 1 шт."
                    ],
                    "group_id": [
                      "22268"
                    ]
                  }
                }
              }
            ],
            "selected_sku": "197894",
            "price": 1850.0,
            "url": "https://store.softline.ru/kripto-pro/-197894/",
            "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
            "badges": [],
            "sources": []
          },
          {
            "product_key": "group:306539",
            "name": "AnyDesk",
            "vendor": "AnyDesk",
            "product_type": "софт",
            "category_ids": [
              "327030"
            ],
            "section": "Популярное в категории",
            "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет.",
            "score": 3.0,
            "score_components": {
              "identity": 0.0,
              "full_text": 0.0,
              "intent": 0.0,
              "constraints": 0.0,
              "availability": 2.0,
              "known_price": 1.0
            },
            "relevant": false,
            "constraint_status": {
              "year": "unknown",
              "users": "unknown"
            },
            "variants": [
              {
                "sku": "402265",
                "name": "AnyDesk (лицензия на 1 год), Solo",
                "url": "https://store.softline.ru/anydesk/-402265/",
                "price": 37358.0,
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
                    "value": "Полная версия",
                    "unit": null
                  },
                  {
                    "name": "Способ доставки",
                    "value": "Электронный",
                    "unit": null
                  },
                  {
                    "name": "Срок действия",
                    "value": "12 мес.",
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
                "picture": "https://img.softline.com/mcf/75a5d1ac864b50385bddd2b472392dfe/8d63d64ad59e78d64302/scale-dec-168x168.png",
                "vendor_code": null,
                "description": "Срок действия: 12 мес. • Платформа: Windows • Тип лицензии: полная версия • Минимальная покупка: от 1 шт.",
                "raw_fields": {
                  "attributes": {
                    "id": "402265",
                    "group_id": "306539",
                    "available": "true"
                  },
                  "fields": {
                    "name": [
                      "AnyDesk (лицензия на 1 год), Solo"
                    ],
                    "vendor": [
                      "AnyDesk"
                    ],
                    "vendorUrl": [
                      "https://store.softline.ru/anydesk/"
                    ],
                    "url": [
                      "https://store.softline.ru/anydesk/-402265/"
                    ],
                    "price": [
                      "37358"
                    ],
                    "currencyId": [
                      "RUR"
                    ],
                    "categoryId": [
                      "327030"
                    ],
                    "picture": [
                      "https://img.softline.com/mcf/75a5d1ac864b50385bddd2b472392dfe/8d63d64ad59e78d64302/scale-dec-168x168.png"
                    ],
                    "delivery": [
                      "false"
                    ],
                    "pickup": [
                      "false"
                    ],
                    "description": [
                      "Срок действия: 12 мес. • Платформа: Windows • Тип лицензии: полная версия • Минимальная покупка: от 1 шт."
                    ],
                    "group_id": [
                      "306539"
                    ]
                  }
                }
              }
            ],
            "selected_sku": "402265",
            "price": 37358.0,
            "url": "https://store.softline.ru/anydesk/-402265/",
            "picture": "https://img.softline.com/mcf/75a5d1ac864b50385bddd2b472392dfe/8d63d64ad59e78d64302/scale-dec-168x168.png",
            "badges": [],
            "sources": []
          }
        ],
        "recommendations": [],
        "relevant_count": 1,
        "catalog": {
          "label": "Переданный снимок каталога",
          "fixture": false,
          "count": 4
        }
      }
    },
    {
      "snapshot": "genuine",
      "path": "/variant-badges",
      "params": {
        "product_key": "group:121231",
        "sku": "517989",
        "q": "Astra Linux на 37 месяцев"
      },
      "request_headers": null,
      "status": 200,
      "headers": {
        "content-length": "397",
        "content-type": "application/json"
      },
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
              "price": 5100.0,
              "oldprice": 6150.0
            },
            "evidence_status": "feed",
            "sku": "517989"
          }
        ],
        "query": "Astra Linux на 37 месяцев",
        "constraint_status": {
          "duration_months": "conflict",
          "os": "match"
        }
      }
    },
    {
      "snapshot": "genuine",
      "path": "/variant-badges",
      "params": {
        "product_key": "group:121231",
        "sku": "482091",
        "q": "Astra Linux на 12 месяцев"
      },
      "request_headers": null,
      "status": 200,
      "headers": {
        "content-length": "163",
        "content-type": "application/json"
      },
      "body": {
        "product_key": "group:121231",
        "sku": "482091",
        "badges": [],
        "query": "Astra Linux на 12 месяцев",
        "constraint_status": {
          "duration_months": "match",
          "os": "match"
        }
      }
    },
    {
      "snapshot": "genuine",
      "path": "/variant-badges",
      "params": {
        "product_key": "group:22268",
        "sku": "197894",
        "q": "КриптоПро CSP версия 5.0 на 17 устройств"
      },
      "request_headers": null,
      "status": 200,
      "headers": {
        "content-length": "193",
        "content-type": "application/json"
      },
      "body": {
        "product_key": "group:22268",
        "sku": "197894",
        "badges": [],
        "query": "КриптоПро CSP версия 5.0 на 17 устройств",
        "constraint_status": {
          "version": "match",
          "devices": "unknown"
        }
      }
    },
    {
      "snapshot": "genuine",
      "path": "/variant-badges",
      "params": {
        "product_key": "group:22268",
        "sku": "197894",
        "q": "КриптоПро CSP версия 4.0"
      },
      "request_headers": null,
      "status": 200,
      "headers": {
        "content-length": "149",
        "content-type": "application/json"
      },
      "body": {
        "product_key": "group:22268",
        "sku": "197894",
        "badges": [],
        "query": "КриптоПро CSP версия 4.0",
        "constraint_status": {
          "version": "conflict"
        }
      }
    },
    {
      "snapshot": "genuine",
      "path": "/variant-badges",
      "params": {
        "product_key": "group:306539",
        "sku": "402265",
        "q": "AnyDesk на 37 месяцев"
      },
      "request_headers": null,
      "status": 200,
      "headers": {
        "content-length": "149",
        "content-type": "application/json"
      },
      "body": {
        "product_key": "group:306539",
        "sku": "402265",
        "badges": [],
        "query": "AnyDesk на 37 месяцев",
        "constraint_status": {
          "duration_months": "conflict"
        }
      }
    },
    {
      "snapshot": "genuine",
      "path": "/app.js",
      "params": null,
      "request_headers": null,
      "status": 200,
      "headers": {
        "content-type": "text/javascript; charset=utf-8",
        "accept-ranges": "bytes",
        "content-length": "26050",
        "last-modified": "Thu, 26 Nov 2026 20:06:40 GMT",
        "etag": "\"1d130f09b5d73da3f6b08fdd9c672931\""
      },
      "body": {
        "text": null,
        "bytes": 26050,
        "sha256": "4633b092916e9f4923988d20aea019a2e28aa93039614a47aad8512a66c79ba2"
      }
    },
    {
      "snapshot": "genuine",
      "path": "/app.js",
      "params": null,
      "request_headers": {
        "If-None-Match": "\"1d130f09b5d73da3f6b08fdd9c672931\""
      },
      "status": 200,
      "headers": {
        "content-type": "text/javascript; charset=utf-8",
        "accept-ranges": "bytes",
        "content-length": "26050",
        "last-modified": "Thu, 26 Nov 2026 20:06:40 GMT",
        "etag": "\"1d130f09b5d73da3f6b08fdd9c672931\""
      },
      "body": {
        "text": null,
        "bytes": 26050,
        "sha256": "4633b092916e9f4923988d20aea019a2e28aa93039614a47aad8512a66c79ba2"
      }
    },
    {
      "snapshot": "genuine",
      "path": "/app.js",
      "params": null,
      "request_headers": {
        "If-None-Match": "\"audit-other-entity\""
      },
      "status": 200,
      "headers": {
        "content-type": "text/javascript; charset=utf-8",
        "accept-ranges": "bytes",
        "content-length": "26050",
        "last-modified": "Thu, 26 Nov 2026 20:06:40 GMT",
        "etag": "\"1d130f09b5d73da3f6b08fdd9c672931\""
      },
      "body": {
        "text": null,
        "bytes": 26050,
        "sha256": "4633b092916e9f4923988d20aea019a2e28aa93039614a47aad8512a66c79ba2"
      }
    },
    {
      "snapshot": "genuine",
      "path": "/app.js",
      "params": null,
      "request_headers": {
        "If-Modified-Since": "Thu, 26 Nov 2026 20:06:40 GMT"
      },
      "status": 200,
      "headers": {
        "content-type": "text/javascript; charset=utf-8",
        "accept-ranges": "bytes",
        "content-length": "26050",
        "last-modified": "Thu, 26 Nov 2026 20:06:40 GMT",
        "etag": "\"1d130f09b5d73da3f6b08fdd9c672931\""
      },
      "body": {
        "text": null,
        "bytes": 26050,
        "sha256": "4633b092916e9f4923988d20aea019a2e28aa93039614a47aad8512a66c79ba2"
      }
    },
    {
      "snapshot": "genuine",
      "path": "/app.js",
      "params": null,
      "request_headers": {
        "Range": "bytes=2-8",
        "If-Range": "\"1d130f09b5d73da3f6b08fdd9c672931\""
      },
      "status": 206,
      "headers": {
        "content-type": "text/javascript; charset=utf-8",
        "accept-ranges": "bytes",
        "content-length": "7",
        "last-modified": "Thu, 26 Nov 2026 20:06:40 GMT",
        "etag": "\"1d130f09b5d73da3f6b08fdd9c672931\"",
        "content-range": "bytes 2-8/26050"
      },
      "body": {
        "text": null,
        "bytes": 7,
        "sha256": "f55aaa854bf1663d647570d9909fa9f0f40a01339e8877bc06436d7da08625fb"
      }
    },
    {
      "snapshot": "genuine",
      "path": "/app.js",
      "params": null,
      "request_headers": {
        "Range": "bytes=2-8",
        "If-Range": "\"audit-other-entity\""
      },
      "status": 200,
      "headers": {
        "content-type": "text/javascript; charset=utf-8",
        "accept-ranges": "bytes",
        "content-length": "26050",
        "last-modified": "Thu, 26 Nov 2026 20:06:40 GMT",
        "etag": "\"1d130f09b5d73da3f6b08fdd9c672931\""
      },
      "body": {
        "text": null,
        "bytes": 26050,
        "sha256": "4633b092916e9f4923988d20aea019a2e28aa93039614a47aad8512a66c79ba2"
      }
    },
    {
      "snapshot": "genuine",
      "path": "/variant-badges",
      "params": {
        "product_key": "group:121231",
        "sku": "517989"
      },
      "request_headers": {
        "If-None-Match": "\"1d130f09b5d73da3f6b08fdd9c672931\""
      },
      "status": 200,
      "headers": {
        "content-length": "288",
        "content-type": "application/json"
      },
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
              "price": 5100.0,
              "oldprice": 6150.0
            },
            "evidence_status": "feed",
            "sku": "517989"
          }
        ]
      }
    },
    {
      "snapshot": "genuine",
      "path": "/suggest",
      "params": {
        "q": "AnyDesk на 37 месяцев"
      },
      "request_headers": {
        "If-None-Match": "\"1d130f09b5d73da3f6b08fdd9c672931\""
      },
      "status": 200,
      "headers": {
        "content-length": "591",
        "content-type": "application/json"
      },
      "body": {
        "queries": [
          {
            "query": "AnyDesk",
            "explanation": "Совпадение префикса",
            "mechanism": "exact",
            "sources": []
          }
        ],
        "categories": [
          {
            "category_id": "327030",
            "name": "Другие решения удаленного доступа"
          }
        ],
        "products": [
          {
            "product_key": "group:306539",
            "name": "AnyDesk",
            "price": 37358.0,
            "price_label": "37358 ₽",
            "url": "https://store.softline.ru/anydesk/-402265/",
            "picture": "https://img.softline.com/mcf/75a5d1ac864b50385bddd2b472392dfe/8d63d64ad59e78d64302/scale-dec-168x168.png",
            "explanation": "Совпадение префикса",
            "mechanism": "exact",
            "sources": []
          }
        ]
      }
    },
    {
      "snapshot": "genuine",
      "path": "/search",
      "params": {
        "q": "КриптоПро CSP версия 4.0",
        "mode": "site"
      },
      "request_headers": {
        "If-None-Match": "\"1d130f09b5d73da3f6b08fdd9c672931\""
      },
      "status": 200,
      "headers": {
        "content-length": "286",
        "content-type": "application/json"
      },
      "body": {
        "query": "КриптоПро CSP версия 4.0",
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
      "snapshot": "genuine",
      "path": "/",
      "params": null,
      "request_headers": null,
      "status": 200,
      "headers": {
        "content-length": "2329",
        "content-type": "text/html; charset=utf-8"
      },
      "body": {
        "text": null,
        "bytes": 2329,
        "sha256": "935751d9825b81009523e98f5b59380509b485d2e43253cc21440e13271bec5a"
      }
    },
    {
      "snapshot": "genuine",
      "path": "/style.css",
      "params": null,
      "request_headers": null,
      "status": 200,
      "headers": {
        "content-type": "text/css; charset=utf-8",
        "accept-ranges": "bytes",
        "content-length": "4575",
        "last-modified": "Thu, 26 Nov 2026 20:06:40 GMT",
        "etag": "\"f784cad8ec188e59e2732fcc40107d92\""
      },
      "body": {
        "text": null,
        "bytes": 4575,
        "sha256": "bfec80e143800b9cbeb1640fb4fb2ea01d807fd65200af00fc274e4f8cb7cb4d"
      }
    },
    {
      "snapshot": "genuine",
      "path": "/style.css",
      "params": null,
      "request_headers": {
        "If-None-Match": "\"f784cad8ec188e59e2732fcc40107d92\""
      },
      "status": 200,
      "headers": {
        "content-type": "text/css; charset=utf-8",
        "accept-ranges": "bytes",
        "content-length": "4575",
        "last-modified": "Thu, 26 Nov 2026 20:06:40 GMT",
        "etag": "\"f784cad8ec188e59e2732fcc40107d92\""
      },
      "body": {
        "text": null,
        "bytes": 4575,
        "sha256": "bfec80e143800b9cbeb1640fb4fb2ea01d807fd65200af00fc274e4f8cb7cb4d"
      }
    },
    {
      "snapshot": "genuine",
      "path": "/style.css",
      "params": null,
      "request_headers": {
        "If-None-Match": "\"audit-other-entity\""
      },
      "status": 200,
      "headers": {
        "content-type": "text/css; charset=utf-8",
        "accept-ranges": "bytes",
        "content-length": "4575",
        "last-modified": "Thu, 26 Nov 2026 20:06:40 GMT",
        "etag": "\"f784cad8ec188e59e2732fcc40107d92\""
      },
      "body": {
        "text": null,
        "bytes": 4575,
        "sha256": "bfec80e143800b9cbeb1640fb4fb2ea01d807fd65200af00fc274e4f8cb7cb4d"
      }
    },
    {
      "snapshot": "genuine",
      "path": "/style.css",
      "params": null,
      "request_headers": {
        "If-Modified-Since": "Thu, 26 Nov 2026 20:06:40 GMT"
      },
      "status": 200,
      "headers": {
        "content-type": "text/css; charset=utf-8",
        "accept-ranges": "bytes",
        "content-length": "4575",
        "last-modified": "Thu, 26 Nov 2026 20:06:40 GMT",
        "etag": "\"f784cad8ec188e59e2732fcc40107d92\""
      },
      "body": {
        "text": null,
        "bytes": 4575,
        "sha256": "bfec80e143800b9cbeb1640fb4fb2ea01d807fd65200af00fc274e4f8cb7cb4d"
      }
    },
    {
      "snapshot": "genuine",
      "path": "/style.css",
      "params": null,
      "request_headers": {
        "Range": "bytes=2-8",
        "If-Range": "\"f784cad8ec188e59e2732fcc40107d92\""
      },
      "status": 206,
      "headers": {
        "content-type": "text/css; charset=utf-8",
        "accept-ranges": "bytes",
        "content-length": "7",
        "last-modified": "Thu, 26 Nov 2026 20:06:40 GMT",
        "etag": "\"f784cad8ec188e59e2732fcc40107d92\"",
        "content-range": "bytes 2-8/4575"
      },
      "body": {
        "text": null,
        "bytes": 7,
        "sha256": "21de640618bd93f6782b358e472bfcc5e684581fc86d281bdb7c4ce3b52d3075"
      }
    },
    {
      "snapshot": "genuine",
      "path": "/style.css",
      "params": null,
      "request_headers": {
        "Range": "bytes=2-8",
        "If-Range": "\"audit-other-entity\""
      },
      "status": 200,
      "headers": {
        "content-type": "text/css; charset=utf-8",
        "accept-ranges": "bytes",
        "content-length": "4575",
        "last-modified": "Thu, 26 Nov 2026 20:06:40 GMT",
        "etag": "\"f784cad8ec188e59e2732fcc40107d92\""
      },
      "body": {
        "text": null,
        "bytes": 4575,
        "sha256": "bfec80e143800b9cbeb1640fb4fb2ea01d807fd65200af00fc274e4f8cb7cb4d"
      }
    },
    {
      "snapshot": "genuine",
      "path": "/variant-badges",
      "params": {
        "product_key": "group:121231",
        "sku": "517989"
      },
      "request_headers": {
        "If-None-Match": "\"f784cad8ec188e59e2732fcc40107d92\""
      },
      "status": 200,
      "headers": {
        "content-length": "288",
        "content-type": "application/json"
      },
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
              "price": 5100.0,
              "oldprice": 6150.0
            },
            "evidence_status": "feed",
            "sku": "517989"
          }
        ]
      }
    },
    {
      "snapshot": "genuine",
      "path": "/suggest",
      "params": {
        "q": "AnyDesk на 37 месяцев"
      },
      "request_headers": {
        "If-None-Match": "\"f784cad8ec188e59e2732fcc40107d92\""
      },
      "status": 200,
      "headers": {
        "content-length": "591",
        "content-type": "application/json"
      },
      "body": {
        "queries": [
          {
            "query": "AnyDesk",
            "explanation": "Совпадение префикса",
            "mechanism": "exact",
            "sources": []
          }
        ],
        "categories": [
          {
            "category_id": "327030",
            "name": "Другие решения удаленного доступа"
          }
        ],
        "products": [
          {
            "product_key": "group:306539",
            "name": "AnyDesk",
            "price": 37358.0,
            "price_label": "37358 ₽",
            "url": "https://store.softline.ru/anydesk/-402265/",
            "picture": "https://img.softline.com/mcf/75a5d1ac864b50385bddd2b472392dfe/8d63d64ad59e78d64302/scale-dec-168x168.png",
            "explanation": "Совпадение префикса",
            "mechanism": "exact",
            "sources": []
          }
        ]
      }
    },
    {
      "snapshot": "genuine",
      "path": "/search",
      "params": {
        "q": "КриптоПро CSP версия 4.0",
        "mode": "site"
      },
      "request_headers": {
        "If-None-Match": "\"f784cad8ec188e59e2732fcc40107d92\""
      },
      "status": 200,
      "headers": {
        "content-length": "286",
        "content-type": "application/json"
      },
      "body": {
        "query": "КриптоПро CSP версия 4.0",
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
      "snapshot": "genuine",
      "path": "/variant-badges",
      "params": {
        "product_key": "group:121231",
        "sku": "197894",
        "q": "Astra Linux на 37 месяцев"
      },
      "request_headers": null,
      "status": 404,
      "headers": {
        "content-length": "37",
        "content-type": "application/json"
      },
      "body": {
        "detail": "Product or SKU not found"
      }
    },
    {
      "snapshot": "genuine",
      "path": "/variant-badges",
      "params": {
        "product_key": "group:22268",
        "sku": "517989",
        "q": "Astra Linux на 37 месяцев"
      },
      "request_headers": null,
      "status": 404,
      "headers": {
        "content-length": "37",
        "content-type": "application/json"
      },
      "body": {
        "detail": "Product or SKU not found"
      }
    },
    {
      "snapshot": "genuine",
      "path": "/variant-badges",
      "params": {
        "product_key": "group:121231",
        "sku": "517989",
        "q": "\u0007audit"
      },
      "request_headers": null,
      "status": 422,
      "headers": {
        "content-length": "225",
        "content-type": "application/json"
      },
      "body": {
        "detail": [
          {
            "type": "string_pattern_mismatch",
            "loc": [
              "query",
              "q"
            ],
            "msg": "String should match pattern '^[^\\x00-\\x08\\x0b\\x0c\\x0e-\\x1f]*$'",
            "input": "\u0007audit",
            "ctx": {
              "pattern": "^[^\\x00-\\x08\\x0b\\x0c\\x0e-\\x1f]*$"
            }
          }
        ]
      }
    },
    {
      "snapshot": "genuine",
      "path": "/variant-badges",
      "params": {
        "product_key": "group:121231",
        "q": "Astra Linux на 37 месяцев"
      },
      "request_headers": null,
      "status": 422,
      "headers": {
        "content-length": "89",
        "content-type": "application/json"
      },
      "body": {
        "detail": [
          {
            "type": "missing",
            "loc": [
              "query",
              "sku"
            ],
            "msg": "Field required",
            "input": null
          }
        ]
      }
    },
    {
      "snapshot": "genuine",
      "path": "/search",
      "params": {
        "q": "Astra Linux на 37 месяцев",
        "mode": "stale"
      },
      "request_headers": null,
      "status": 422,
      "headers": {
        "content-length": "157",
        "content-type": "application/json"
      },
      "body": {
        "detail": [
          {
            "type": "literal_error",
            "loc": [
              "query",
              "mode"
            ],
            "msg": "Input should be 'smart' or 'site'",
            "input": "stale",
            "ctx": {
              "expected": "'smart' or 'site'"
            }
          }
        ]
      }
    },
    {
      "snapshot": "genuine",
      "path": "/suggest",
      "params": {
        "q": "\u000eaudit"
      },
      "request_headers": null,
      "status": 422,
      "headers": {
        "content-length": "225",
        "content-type": "application/json"
      },
      "body": {
        "detail": [
          {
            "type": "string_pattern_mismatch",
            "loc": [
              "query",
              "q"
            ],
            "msg": "String should match pattern '^[^\\x00-\\x08\\x0b\\x0c\\x0e-\\x1f]*$'",
            "input": "\u000eaudit",
            "ctx": {
              "pattern": "^[^\\x00-\\x08\\x0b\\x0c\\x0e-\\x1f]*$"
            }
          }
        ]
      }
    },
    {
      "snapshot": "genuine",
      "path": "/search",
      "params": {
        "q": "Astra Linux на 37 месяцев",
        "mode": "site"
      },
      "request_headers": null,
      "status": 200,
      "headers": {
        "content-length": "281",
        "content-type": "application/json"
      },
      "body": {
        "query": "Astra Linux на 37 месяцев",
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
      "snapshot": "synthetic-transient-error",
      "path": "/variant-badges",
      "params": {
        "product_key": "group:121231",
        "sku": "517989",
        "q": "Astra Linux на 12 месяцев"
      },
      "request_headers": null,
      "status": 500,
      "headers": {
        "content-length": "21",
        "content-type": "text/plain; charset=utf-8"
      },
      "body": {
        "text": "Internal Server Error",
        "bytes": 21,
        "sha256": "e41656eb2ba6c6293bf6dd928e5a88cdbc50535cab661c1969e0f598e497ed62"
      }
    },
    {
      "snapshot": "genuine",
      "path": "/variant-badges",
      "params": {
        "product_key": "group:22268",
        "sku": "197894"
      },
      "request_headers": null,
      "status": 200,
      "headers": {
        "content-length": "56",
        "content-type": "application/json"
      },
      "body": {
        "product_key": "group:22268",
        "sku": "197894",
        "badges": []
      }
    },
    {
      "snapshot": "genuine",
      "path": "/search",
      "params": {
        "q": "AnyDesk на 37 месяцев"
      },
      "request_headers": null,
      "status": 200,
      "headers": {
        "content-length": "16185",
        "content-type": "application/json"
      },
      "body": {
        "query": "AnyDesk на 37 месяцев",
        "understanding": {
          "normalized": "anydesk на 37 месяцев",
          "intent": "product",
          "entities": [
            {
              "kind": "product",
              "product_key": "group:306539",
              "name": "AnyDesk",
              "matched": "anydesk",
              "mechanism": "exact"
            }
          ],
          "constraints": {
            "duration_months": 37
          },
          "mechanisms": [
            "normalization",
            "exact"
          ],
          "sources": []
        },
        "results": [
          {
            "product_key": "group:306539",
            "name": "AnyDesk",
            "vendor": "AnyDesk",
            "product_type": "софт",
            "category_ids": [
              "327030"
            ],
            "section": "Требует проверки ограничений",
            "explanation": "Найдено по точному названию «anydesk». Ограничения требуют проверки: duration_months (conflict).",
            "score": 99853.0,
            "score_components": {
              "identity": 100000.0,
              "full_text": 0.0,
              "intent": 0.0,
              "constraints": -150,
              "availability": 2.0,
              "known_price": 1.0
            },
            "relevant": true,
            "constraint_status": {
              "duration_months": "conflict"
            },
            "variants": [
              {
                "sku": "402265",
                "name": "AnyDesk (лицензия на 1 год), Solo",
                "url": "https://store.softline.ru/anydesk/-402265/",
                "price": 37358.0,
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
                    "value": "Полная версия",
                    "unit": null
                  },
                  {
                    "name": "Способ доставки",
                    "value": "Электронный",
                    "unit": null
                  },
                  {
                    "name": "Срок действия",
                    "value": "12 мес.",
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
                "picture": "https://img.softline.com/mcf/75a5d1ac864b50385bddd2b472392dfe/8d63d64ad59e78d64302/scale-dec-168x168.png",
                "vendor_code": null,
                "description": "Срок действия: 12 мес. • Платформа: Windows • Тип лицензии: полная версия • Минимальная покупка: от 1 шт.",
                "raw_fields": {
                  "attributes": {
                    "id": "402265",
                    "group_id": "306539",
                    "available": "true"
                  },
                  "fields": {
                    "name": [
                      "AnyDesk (лицензия на 1 год), Solo"
                    ],
                    "vendor": [
                      "AnyDesk"
                    ],
                    "vendorUrl": [
                      "https://store.softline.ru/anydesk/"
                    ],
                    "url": [
                      "https://store.softline.ru/anydesk/-402265/"
                    ],
                    "price": [
                      "37358"
                    ],
                    "currencyId": [
                      "RUR"
                    ],
                    "categoryId": [
                      "327030"
                    ],
                    "picture": [
                      "https://img.softline.com/mcf/75a5d1ac864b50385bddd2b472392dfe/8d63d64ad59e78d64302/scale-dec-168x168.png"
                    ],
                    "delivery": [
                      "false"
                    ],
                    "pickup": [
                      "false"
                    ],
                    "description": [
                      "Срок действия: 12 мес. • Платформа: Windows • Тип лицензии: полная версия • Минимальная покупка: от 1 шт."
                    ],
                    "group_id": [
                      "306539"
                    ]
                  }
                }
              }
            ],
            "selected_sku": "402265",
            "price": 37358.0,
            "url": "https://store.softline.ru/anydesk/-402265/",
            "picture": "https://img.softline.com/mcf/75a5d1ac864b50385bddd2b472392dfe/8d63d64ad59e78d64302/scale-dec-168x168.png",
            "badges": [],
            "sources": []
          },
          {
            "product_key": "group:121231",
            "name": "Astra Linux Special Edition",
            "vendor": "Группа Астра",
            "product_type": "софт",
            "category_ids": [
              "222320"
            ],
            "section": "Популярное в категории",
            "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет.",
            "score": 3.0,
            "score_components": {
              "identity": 0.0,
              "full_text": 0.0,
              "intent": 0.0,
              "constraints": 0.0,
              "availability": 2.0,
              "known_price": 1.0
            },
            "relevant": false,
            "constraint_status": {
              "duration_months": "unknown"
            },
            "variants": [
              {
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
              {
                "sku": "482091",
                "name": "Сертификат техподдержки на ОС «Astra Linux Special Edition» для 64-х разрядной платформы на базе п/а x86-64, вариант",
                "url": "https://store.softline.ru/astralinux/tc1000x8600digsktws00-pr12-482091/",
                "price": 12600.0,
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
                    "name": "Номер записи в реестре отечественного ПО",
                    "value": "369",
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
                    "name": "Назначение",
                    "value": "Рабочая станция",
                    "unit": null
                  },
                  {
                    "name": "Тип техподдержки",
                    "value": "Привилегированная",
                    "unit": null
                  },
                  {
                    "name": "Срок техподдержки",
                    "value": "12 мес.",
                    "unit": null
                  },
                  {
                    "name": "Размер организации",
                    "value": "Крупный бизнес",
                    "unit": null
                  },
                  {
                    "name": "Язык интерфейса",
                    "value": "Русская версия",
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
                "vendor_code": "TC1000X8600DIGSKTWS00-PR12",
                "description": "Язык интерфейса: русская версия • Срок действия: 12 мес. • Платформа: Linux • Тип лицензии: техподдержка • Тип клиента: юрлицо • Минимальная покупка: от 1 шт.",
                "raw_fields": {
                  "attributes": {
                    "id": "482091",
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
                      "TC1000X8600DIGSKTWS00-PR12"
                    ],
                    "url": [
                      "https://store.softline.ru/astralinux/tc1000x8600digsktws00-pr12-482091/"
                    ],
                    "price": [
                      "12600"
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
              }
            ],
            "selected_sku": "517989",
            "price": 5100.0,
            "url": "https://store.softline.ru/astralinux/os2200x8618digsktws02-bs12msp-517989/",
            "picture": "https://img.softline.com/mcf/499ac01dd028bf7333f09ee91be01323/620c95f917917620cd02/scale-dec-168x168.png",
            "badges": [
              {
                "label": "Акция",
                "source": "https://store.softline.ru/astralinux/os2200x8618digsktws02-bs12msp-517989/",
                "date": "2026-11-25",
                "conditions": {
                  "sku": "517989",
                  "price": 5100.0,
                  "oldprice": 6150.0
                },
                "evidence_status": "feed"
              }
            ],
            "sources": []
          },
          {
            "product_key": "group:22268",
            "name": "Программа КриптоПро CSP 5.0",
            "vendor": "КриптоПро",
            "product_type": "софт",
            "category_ids": [
              "687"
            ],
            "section": "Популярное в категории",
            "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет.",
            "score": 3.0,
            "score_components": {
              "identity": 0.0,
              "full_text": 0.0,
              "intent": 0.0,
              "constraints": 0.0,
              "availability": 2.0,
              "known_price": 1.0
            },
            "relevant": false,
            "constraint_status": {
              "duration_months": "unknown"
            },
            "variants": [
              {
                "sku": "197894",
                "name": "КриптоПро CSP версии 5.0 (Номер ЕРРП: 4332), Лицензия на обновление СКЗИ КриптоПро CSP до версии 5.0 на одном рабочем",
                "url": "https://store.softline.ru/kripto-pro/-197894/",
                "price": 1850.0,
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
                    "name": "Срок действия",
                    "value": "бессрочная",
                    "unit": null
                  },
                  {
                    "name": "Тип организации",
                    "value": "Коммерческая",
                    "unit": null
                  },
                  {
                    "name": "Тип лицензии",
                    "value": "Обновление",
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
                "description": "Срок действия: бессрочная лицензия • Платформа: Windows • Тип лицензии: обновление • Минимальная покупка: от 1 шт.",
                "raw_fields": {
                  "attributes": {
                    "id": "197894",
                    "group_id": "22268",
                    "available": "true"
                  },
                  "fields": {
                    "name": [
                      "КриптоПро CSP версии 5.0 (Номер ЕРРП: 4332), Лицензия на обновление СКЗИ КриптоПро CSP до версии 5.0 на одном рабочем"
                    ],
                    "vendor": [
                      "КриптоПро"
                    ],
                    "vendorUrl": [
                      "https://store.softline.ru/kripto-pro/"
                    ],
                    "url": [
                      "https://store.softline.ru/kripto-pro/-197894/"
                    ],
                    "price": [
                      "1850"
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
                      "Срок действия: бессрочная лицензия • Платформа: Windows • Тип лицензии: обновление • Минимальная покупка: от 1 шт."
                    ],
                    "group_id": [
                      "22268"
                    ]
                  }
                }
              }
            ],
            "selected_sku": "197894",
            "price": 1850.0,
            "url": "https://store.softline.ru/kripto-pro/-197894/",
            "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
            "badges": [],
            "sources": []
          },
          {
            "product_key": "group:391338",
            "name": "Microsoft Office 2024 для дома и бизнеса",
            "vendor": "Microsoft Corporation",
            "product_type": "софт",
            "category_ids": [
              "1145"
            ],
            "section": "Популярное в категории",
            "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет.",
            "score": 3.0,
            "score_components": {
              "identity": 0.0,
              "full_text": 0.0,
              "intent": 0.0,
              "constraints": 0.0,
              "availability": 2.0,
              "known_price": 1.0
            },
            "relevant": false,
            "constraint_status": {
              "duration_months": "unknown"
            },
            "variants": [
              {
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
              }
            ],
            "selected_sku": "473582",
            "price": 36584.0,
            "url": "https://store.softline.ru/microsoft/ep2-06605-473582/",
            "picture": "https://img.softline.com/mcf/9750454e02f952df82b7e776ce69c4a1/c7e8967111894c7e8d01/scale-dec-168x168.jpg",
            "badges": [],
            "sources": []
          }
        ],
        "recommendations": [],
        "relevant_count": 1,
        "catalog": {
          "label": "Переданный снимок каталога",
          "fixture": false,
          "count": 4
        }
      }
    },
    {
      "snapshot": "genuine",
      "path": "/variant-badges",
      "params": {
        "product_key": "group:391338",
        "sku": "197894",
        "q": "Microsoft Office 2024 на 23 пользователя"
      },
      "request_headers": null,
      "status": 404,
      "headers": {
        "content-length": "37",
        "content-type": "application/json"
      },
      "body": {
        "detail": "Product or SKU not found"
      }
    },
    {
      "snapshot": "genuine",
      "path": "/variant-badges",
      "params": {
        "product_key": "group:121231",
        "sku": "517989"
      },
      "request_headers": null,
      "status": 200,
      "headers": {
        "content-length": "288",
        "content-type": "application/json"
      },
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
              "price": 5100.0,
              "oldprice": 6150.0
            },
            "evidence_status": "feed",
            "sku": "517989"
          }
        ]
      }
    },
    {
      "snapshot": "genuine",
      "path": "/search",
      "params": {
        "q": "Astra Linux на 37 месяцев"
      },
      "request_headers": null,
      "status": 200,
      "headers": {
        "content-length": "17153",
        "content-type": "application/json"
      },
      "body": {
        "query": "Astra Linux на 37 месяцев",
        "understanding": {
          "normalized": "astra linux на 37 месяцев",
          "intent": "product",
          "entities": [
            {
              "target": "group:121231",
              "relation": "alias",
              "scope": "Organiser preference for Special Edition; explicit editions remain distinct.",
              "evidence_status": "catalog_documented",
              "kind": "product",
              "product_key": "group:121231",
              "name": "Astra Linux Special Edition",
              "matched": "astra linux",
              "mechanism": "alias"
            }
          ],
          "constraints": {
            "duration_months": 37,
            "os": [
              "Astra Linux"
            ]
          },
          "mechanisms": [
            "normalization",
            "alias"
          ],
          "sources": [
            {
              "source": "каталог",
              "date": "2026-11-26",
              "verified_by": "agent:A-1010",
              "relation": "alias",
              "from": "astra linux",
              "to": "group:121231",
              "scope": "Organiser preference for Special Edition; explicit editions remain distinct.",
              "evidence_status": "catalog_documented",
              "note": "Supplied SPEC §1.2 and feed-profile §7; no independent full-feed verification."
            }
          ]
        },
        "results": [
          {
            "product_key": "group:121231",
            "name": "Astra Linux Special Edition",
            "vendor": "Группа Астра",
            "product_type": "софт",
            "category_ids": [
              "222320"
            ],
            "section": "Требует проверки ограничений",
            "explanation": "Найдено по алиасу «astra linux». Ограничения требуют проверки: duration_months (conflict).",
            "score": 79863.0,
            "score_components": {
              "identity": 80000.0,
              "full_text": 0.0,
              "intent": 0.0,
              "constraints": -140,
              "availability": 2.0,
              "known_price": 1.0
            },
            "relevant": true,
            "constraint_status": {
              "duration_months": "conflict",
              "os": "match"
            },
            "variants": [
              {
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
              {
                "sku": "482091",
                "name": "Сертификат техподдержки на ОС «Astra Linux Special Edition» для 64-х разрядной платформы на базе п/а x86-64, вариант",
                "url": "https://store.softline.ru/astralinux/tc1000x8600digsktws00-pr12-482091/",
                "price": 12600.0,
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
                    "name": "Номер записи в реестре отечественного ПО",
                    "value": "369",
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
                    "name": "Назначение",
                    "value": "Рабочая станция",
                    "unit": null
                  },
                  {
                    "name": "Тип техподдержки",
                    "value": "Привилегированная",
                    "unit": null
                  },
                  {
                    "name": "Срок техподдержки",
                    "value": "12 мес.",
                    "unit": null
                  },
                  {
                    "name": "Размер организации",
                    "value": "Крупный бизнес",
                    "unit": null
                  },
                  {
                    "name": "Язык интерфейса",
                    "value": "Русская версия",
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
                "vendor_code": "TC1000X8600DIGSKTWS00-PR12",
                "description": "Язык интерфейса: русская версия • Срок действия: 12 мес. • Платформа: Linux • Тип лицензии: техподдержка • Тип клиента: юрлицо • Минимальная покупка: от 1 шт.",
                "raw_fields": {
                  "attributes": {
                    "id": "482091",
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
                      "TC1000X8600DIGSKTWS00-PR12"
                    ],
                    "url": [
                      "https://store.softline.ru/astralinux/tc1000x8600digsktws00-pr12-482091/"
                    ],
                    "price": [
                      "12600"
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
              }
            ],
            "selected_sku": "517989",
            "price": 5100.0,
            "url": "https://store.softline.ru/astralinux/os2200x8618digsktws02-bs12msp-517989/",
            "picture": "https://img.softline.com/mcf/499ac01dd028bf7333f09ee91be01323/620c95f917917620cd02/scale-dec-168x168.png",
            "badges": [
              {
                "label": "Акция",
                "source": "https://store.softline.ru/astralinux/os2200x8618digsktws02-bs12msp-517989/",
                "date": "2026-11-25",
                "conditions": {
                  "sku": "517989",
                  "price": 5100.0,
                  "oldprice": 6150.0
                },
                "evidence_status": "feed"
              }
            ],
            "sources": [
              {
                "source": "каталог",
                "date": "2026-11-26",
                "verified_by": "agent:A-1010",
                "relation": "alias",
                "from": "astra linux",
                "to": "group:121231",
                "scope": "Organiser preference for Special Edition; explicit editions remain distinct.",
                "evidence_status": "catalog_documented",
                "note": "Supplied SPEC §1.2 and feed-profile §7; no independent full-feed verification."
              }
            ]
          },
          {
            "product_key": "group:22268",
            "name": "Программа КриптоПро CSP 5.0",
            "vendor": "КриптоПро",
            "product_type": "софт",
            "category_ids": [
              "687"
            ],
            "section": "Популярное в категории",
            "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет.",
            "score": 3.0,
            "score_components": {
              "identity": 0.0,
              "full_text": 0.0,
              "intent": 0.0,
              "constraints": 0.0,
              "availability": 2.0,
              "known_price": 1.0
            },
            "relevant": false,
            "constraint_status": {
              "duration_months": "unknown",
              "os": "unknown"
            },
            "variants": [
              {
                "sku": "197894",
                "name": "КриптоПро CSP версии 5.0 (Номер ЕРРП: 4332), Лицензия на обновление СКЗИ КриптоПро CSP до версии 5.0 на одном рабочем",
                "url": "https://store.softline.ru/kripto-pro/-197894/",
                "price": 1850.0,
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
                    "name": "Срок действия",
                    "value": "бессрочная",
                    "unit": null
                  },
                  {
                    "name": "Тип организации",
                    "value": "Коммерческая",
                    "unit": null
                  },
                  {
                    "name": "Тип лицензии",
                    "value": "Обновление",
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
                "description": "Срок действия: бессрочная лицензия • Платформа: Windows • Тип лицензии: обновление • Минимальная покупка: от 1 шт.",
                "raw_fields": {
                  "attributes": {
                    "id": "197894",
                    "group_id": "22268",
                    "available": "true"
                  },
                  "fields": {
                    "name": [
                      "КриптоПро CSP версии 5.0 (Номер ЕРРП: 4332), Лицензия на обновление СКЗИ КриптоПро CSP до версии 5.0 на одном рабочем"
                    ],
                    "vendor": [
                      "КриптоПро"
                    ],
                    "vendorUrl": [
                      "https://store.softline.ru/kripto-pro/"
                    ],
                    "url": [
                      "https://store.softline.ru/kripto-pro/-197894/"
                    ],
                    "price": [
                      "1850"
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
                      "Срок действия: бессрочная лицензия • Платформа: Windows • Тип лицензии: обновление • Минимальная покупка: от 1 шт."
                    ],
                    "group_id": [
                      "22268"
                    ]
                  }
                }
              }
            ],
            "selected_sku": "197894",
            "price": 1850.0,
            "url": "https://store.softline.ru/kripto-pro/-197894/",
            "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
            "badges": [],
            "sources": []
          },
          {
            "product_key": "group:306539",
            "name": "AnyDesk",
            "vendor": "AnyDesk",
            "product_type": "софт",
            "category_ids": [
              "327030"
            ],
            "section": "Популярное в категории",
            "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет.",
            "score": 3.0,
            "score_components": {
              "identity": 0.0,
              "full_text": 0.0,
              "intent": 0.0,
              "constraints": 0.0,
              "availability": 2.0,
              "known_price": 1.0
            },
            "relevant": false,
            "constraint_status": {
              "duration_months": "unknown",
              "os": "unknown"
            },
            "variants": [
              {
                "sku": "402265",
                "name": "AnyDesk (лицензия на 1 год), Solo",
                "url": "https://store.softline.ru/anydesk/-402265/",
                "price": 37358.0,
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
                    "value": "Полная версия",
                    "unit": null
                  },
                  {
                    "name": "Способ доставки",
                    "value": "Электронный",
                    "unit": null
                  },
                  {
                    "name": "Срок действия",
                    "value": "12 мес.",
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
                "picture": "https://img.softline.com/mcf/75a5d1ac864b50385bddd2b472392dfe/8d63d64ad59e78d64302/scale-dec-168x168.png",
                "vendor_code": null,
                "description": "Срок действия: 12 мес. • Платформа: Windows • Тип лицензии: полная версия • Минимальная покупка: от 1 шт.",
                "raw_fields": {
                  "attributes": {
                    "id": "402265",
                    "group_id": "306539",
                    "available": "true"
                  },
                  "fields": {
                    "name": [
                      "AnyDesk (лицензия на 1 год), Solo"
                    ],
                    "vendor": [
                      "AnyDesk"
                    ],
                    "vendorUrl": [
                      "https://store.softline.ru/anydesk/"
                    ],
                    "url": [
                      "https://store.softline.ru/anydesk/-402265/"
                    ],
                    "price": [
                      "37358"
                    ],
                    "currencyId": [
                      "RUR"
                    ],
                    "categoryId": [
                      "327030"
                    ],
                    "picture": [
                      "https://img.softline.com/mcf/75a5d1ac864b50385bddd2b472392dfe/8d63d64ad59e78d64302/scale-dec-168x168.png"
                    ],
                    "delivery": [
                      "false"
                    ],
                    "pickup": [
                      "false"
                    ],
                    "description": [
                      "Срок действия: 12 мес. • Платформа: Windows • Тип лицензии: полная версия • Минимальная покупка: от 1 шт."
                    ],
                    "group_id": [
                      "306539"
                    ]
                  }
                }
              }
            ],
            "selected_sku": "402265",
            "price": 37358.0,
            "url": "https://store.softline.ru/anydesk/-402265/",
            "picture": "https://img.softline.com/mcf/75a5d1ac864b50385bddd2b472392dfe/8d63d64ad59e78d64302/scale-dec-168x168.png",
            "badges": [],
            "sources": []
          },
          {
            "product_key": "group:391338",
            "name": "Microsoft Office 2024 для дома и бизнеса",
            "vendor": "Microsoft Corporation",
            "product_type": "софт",
            "category_ids": [
              "1145"
            ],
            "section": "Популярное в категории",
            "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет.",
            "score": 3.0,
            "score_components": {
              "identity": 0.0,
              "full_text": 0.0,
              "intent": 0.0,
              "constraints": 0.0,
              "availability": 2.0,
              "known_price": 1.0
            },
            "relevant": false,
            "constraint_status": {
              "duration_months": "unknown",
              "os": "unknown"
            },
            "variants": [
              {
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
              }
            ],
            "selected_sku": "473582",
            "price": 36584.0,
            "url": "https://store.softline.ru/microsoft/ep2-06605-473582/",
            "picture": "https://img.softline.com/mcf/9750454e02f952df82b7e776ce69c4a1/c7e8967111894c7e8d01/scale-dec-168x168.jpg",
            "badges": [],
            "sources": []
          }
        ],
        "recommendations": [],
        "relevant_count": 1,
        "catalog": {
          "label": "Переданный снимок каталога",
          "fixture": false,
          "count": 4
        }
      }
    },
    {
      "snapshot": "synthetic-B",
      "path": "/search",
      "params": {
        "q": "Astra Linux на 37 месяцев"
      },
      "request_headers": null,
      "status": 200,
      "headers": {
        "content-length": "17044",
        "content-type": "application/json"
      },
      "body": {
        "query": "Astra Linux на 37 месяцев",
        "understanding": {
          "normalized": "astra linux на 37 месяцев",
          "intent": "product",
          "entities": [
            {
              "target": "group:121231",
              "relation": "alias",
              "scope": "Organiser preference for Special Edition; explicit editions remain distinct.",
              "evidence_status": "catalog_documented",
              "kind": "product",
              "product_key": "group:121231",
              "name": "Astra Linux Special Edition",
              "matched": "astra linux",
              "mechanism": "alias"
            }
          ],
          "constraints": {
            "duration_months": 37,
            "os": [
              "Astra Linux"
            ]
          },
          "mechanisms": [
            "normalization",
            "alias"
          ],
          "sources": [
            {
              "source": "каталог",
              "date": "2026-11-26",
              "verified_by": "agent:A-1010",
              "relation": "alias",
              "from": "astra linux",
              "to": "group:121231",
              "scope": "Organiser preference for Special Edition; explicit editions remain distinct.",
              "evidence_status": "catalog_documented",
              "note": "Supplied SPEC §1.2 and feed-profile §7; no independent full-feed verification."
            }
          ]
        },
        "results": [
          {
            "product_key": "group:121231",
            "name": "Astra Linux Special Edition",
            "vendor": "Группа Астра",
            "product_type": "софт",
            "category_ids": [
              "222320"
            ],
            "section": "Точное совпадение",
            "explanation": "Найдено по алиасу «astra linux».",
            "score": 80021.0,
            "score_components": {
              "identity": 80000.0,
              "full_text": 0.0,
              "intent": 0.0,
              "constraints": 20,
              "availability": 0.0,
              "known_price": 1.0
            },
            "relevant": true,
            "constraint_status": {
              "duration_months": "match",
              "os": "match"
            },
            "variants": [
              {
                "sku": "517989",
                "name": "Astra Linux Special Edition 1.8, х86-64, «Орел», РУСБ.10015-10, способ передачи электронный, для рабочей станции,",
                "url": "https://store.softline.ru/astralinux/os2200x8618digsktws02-bs12msp-517989/",
                "price": 5100.0,
                "oldprice": 6150.0,
                "currency": "RUR",
                "available": false,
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
                    "value": "37 мес.",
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
                "description": "Язык интерфейса: русская версия • Срок действия: 37 мес. • Платформа: Linux • Тип лицензии: полная версия • Тип клиента: юрлицо • Минимальная покупка: от 1 шт.",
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
              {
                "sku": "482091",
                "name": "Сертификат техподдержки на ОС «Astra Linux Special Edition» для 64-х разрядной платформы на базе п/а x86-64, вариант",
                "url": "https://store.softline.ru/astralinux/tc1000x8600digsktws00-pr12-482091/",
                "price": 12600.0,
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
                    "name": "Номер записи в реестре отечественного ПО",
                    "value": "369",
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
                    "name": "Назначение",
                    "value": "Рабочая станция",
                    "unit": null
                  },
                  {
                    "name": "Тип техподдержки",
                    "value": "Привилегированная",
                    "unit": null
                  },
                  {
                    "name": "Срок техподдержки",
                    "value": "12 мес.",
                    "unit": null
                  },
                  {
                    "name": "Размер организации",
                    "value": "Крупный бизнес",
                    "unit": null
                  },
                  {
                    "name": "Язык интерфейса",
                    "value": "Русская версия",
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
                "vendor_code": "TC1000X8600DIGSKTWS00-PR12",
                "description": "Язык интерфейса: русская версия • Срок действия: 12 мес. • Платформа: Linux • Тип лицензии: техподдержка • Тип клиента: юрлицо • Минимальная покупка: от 1 шт.",
                "raw_fields": {
                  "attributes": {
                    "id": "482091",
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
                      "TC1000X8600DIGSKTWS00-PR12"
                    ],
                    "url": [
                      "https://store.softline.ru/astralinux/tc1000x8600digsktws00-pr12-482091/"
                    ],
                    "price": [
                      "12600"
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
              }
            ],
            "selected_sku": "517989",
            "price": 5100.0,
            "url": "https://store.softline.ru/astralinux/os2200x8618digsktws02-bs12msp-517989/",
            "picture": "https://img.softline.com/mcf/499ac01dd028bf7333f09ee91be01323/620c95f917917620cd02/scale-dec-168x168.png",
            "badges": [
              {
                "label": "Акция",
                "source": "https://store.softline.ru/astralinux/os2200x8618digsktws02-bs12msp-517989/",
                "date": "2026-11-25",
                "conditions": {
                  "sku": "517989",
                  "price": 5100.0,
                  "oldprice": 6150.0
                },
                "evidence_status": "feed"
              }
            ],
            "sources": [
              {
                "source": "каталог",
                "date": "2026-11-26",
                "verified_by": "agent:A-1010",
                "relation": "alias",
                "from": "astra linux",
                "to": "group:121231",
                "scope": "Organiser preference for Special Edition; explicit editions remain distinct.",
                "evidence_status": "catalog_documented",
                "note": "Supplied SPEC §1.2 and feed-profile §7; no independent full-feed verification."
              }
            ]
          },
          {
            "product_key": "group:22268",
            "name": "Программа КриптоПро CSP 5.0",
            "vendor": "КриптоПро",
            "product_type": "софт",
            "category_ids": [
              "687"
            ],
            "section": "Популярное в категории",
            "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет.",
            "score": 3.0,
            "score_components": {
              "identity": 0.0,
              "full_text": 0.0,
              "intent": 0.0,
              "constraints": 0.0,
              "availability": 2.0,
              "known_price": 1.0
            },
            "relevant": false,
            "constraint_status": {
              "duration_months": "unknown",
              "os": "unknown"
            },
            "variants": [
              {
                "sku": "197894",
                "name": "КриптоПро CSP версии 5.0 (Номер ЕРРП: 4332), Лицензия на обновление СКЗИ КриптоПро CSP до версии 5.0 на одном рабочем",
                "url": "https://store.softline.ru/kripto-pro/-197894/",
                "price": 1850.0,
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
                    "name": "Срок действия",
                    "value": "бессрочная",
                    "unit": null
                  },
                  {
                    "name": "Тип организации",
                    "value": "Коммерческая",
                    "unit": null
                  },
                  {
                    "name": "Тип лицензии",
                    "value": "Обновление",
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
                "description": "Срок действия: бессрочная лицензия • Платформа: Windows • Тип лицензии: обновление • Минимальная покупка: от 1 шт.",
                "raw_fields": {
                  "attributes": {
                    "id": "197894",
                    "group_id": "22268",
                    "available": "true"
                  },
                  "fields": {
                    "name": [
                      "КриптоПро CSP версии 5.0 (Номер ЕРРП: 4332), Лицензия на обновление СКЗИ КриптоПро CSP до версии 5.0 на одном рабочем"
                    ],
                    "vendor": [
                      "КриптоПро"
                    ],
                    "vendorUrl": [
                      "https://store.softline.ru/kripto-pro/"
                    ],
                    "url": [
                      "https://store.softline.ru/kripto-pro/-197894/"
                    ],
                    "price": [
                      "1850"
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
                      "Срок действия: бессрочная лицензия • Платформа: Windows • Тип лицензии: обновление • Минимальная покупка: от 1 шт."
                    ],
                    "group_id": [
                      "22268"
                    ]
                  }
                }
              }
            ],
            "selected_sku": "197894",
            "price": 1850.0,
            "url": "https://store.softline.ru/kripto-pro/-197894/",
            "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
            "badges": [],
            "sources": []
          },
          {
            "product_key": "group:306539",
            "name": "AnyDesk",
            "vendor": "AnyDesk",
            "product_type": "софт",
            "category_ids": [
              "327030"
            ],
            "section": "Популярное в категории",
            "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет.",
            "score": 3.0,
            "score_components": {
              "identity": 0.0,
              "full_text": 0.0,
              "intent": 0.0,
              "constraints": 0.0,
              "availability": 2.0,
              "known_price": 1.0
            },
            "relevant": false,
            "constraint_status": {
              "duration_months": "unknown",
              "os": "unknown"
            },
            "variants": [
              {
                "sku": "402265",
                "name": "AnyDesk (лицензия на 1 год), Solo",
                "url": "https://store.softline.ru/anydesk/-402265/",
                "price": 37358.0,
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
                    "value": "Полная версия",
                    "unit": null
                  },
                  {
                    "name": "Способ доставки",
                    "value": "Электронный",
                    "unit": null
                  },
                  {
                    "name": "Срок действия",
                    "value": "12 мес.",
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
                "picture": "https://img.softline.com/mcf/75a5d1ac864b50385bddd2b472392dfe/8d63d64ad59e78d64302/scale-dec-168x168.png",
                "vendor_code": null,
                "description": "Срок действия: 12 мес. • Платформа: Windows • Тип лицензии: полная версия • Минимальная покупка: от 1 шт.",
                "raw_fields": {
                  "attributes": {
                    "id": "402265",
                    "group_id": "306539",
                    "available": "true"
                  },
                  "fields": {
                    "name": [
                      "AnyDesk (лицензия на 1 год), Solo"
                    ],
                    "vendor": [
                      "AnyDesk"
                    ],
                    "vendorUrl": [
                      "https://store.softline.ru/anydesk/"
                    ],
                    "url": [
                      "https://store.softline.ru/anydesk/-402265/"
                    ],
                    "price": [
                      "37358"
                    ],
                    "currencyId": [
                      "RUR"
                    ],
                    "categoryId": [
                      "327030"
                    ],
                    "picture": [
                      "https://img.softline.com/mcf/75a5d1ac864b50385bddd2b472392dfe/8d63d64ad59e78d64302/scale-dec-168x168.png"
                    ],
                    "delivery": [
                      "false"
                    ],
                    "pickup": [
                      "false"
                    ],
                    "description": [
                      "Срок действия: 12 мес. • Платформа: Windows • Тип лицензии: полная версия • Минимальная покупка: от 1 шт."
                    ],
                    "group_id": [
                      "306539"
                    ]
                  }
                }
              }
            ],
            "selected_sku": "402265",
            "price": 37358.0,
            "url": "https://store.softline.ru/anydesk/-402265/",
            "picture": "https://img.softline.com/mcf/75a5d1ac864b50385bddd2b472392dfe/8d63d64ad59e78d64302/scale-dec-168x168.png",
            "badges": [],
            "sources": []
          },
          {
            "product_key": "group:391338",
            "name": "Microsoft Office 2024 для дома и бизнеса",
            "vendor": "Microsoft Corporation",
            "product_type": "софт",
            "category_ids": [
              "1145"
            ],
            "section": "Популярное в категории",
            "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет.",
            "score": 3.0,
            "score_components": {
              "identity": 0.0,
              "full_text": 0.0,
              "intent": 0.0,
              "constraints": 0.0,
              "availability": 2.0,
              "known_price": 1.0
            },
            "relevant": false,
            "constraint_status": {
              "duration_months": "unknown",
              "os": "unknown"
            },
            "variants": [
              {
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
              }
            ],
            "selected_sku": "473582",
            "price": 36584.0,
            "url": "https://store.softline.ru/microsoft/ep2-06605-473582/",
            "picture": "https://img.softline.com/mcf/9750454e02f952df82b7e776ce69c4a1/c7e8967111894c7e8d01/scale-dec-168x168.jpg",
            "badges": [],
            "sources": []
          }
        ],
        "recommendations": [],
        "relevant_count": 1,
        "catalog": {
          "label": "Переданный снимок каталога",
          "fixture": false,
          "count": 4
        }
      }
    },
    {
      "snapshot": "synthetic-B",
      "path": "/variant-badges",
      "params": {
        "product_key": "group:121231",
        "sku": "517989",
        "q": "Astra Linux на 37 месяцев"
      },
      "request_headers": null,
      "status": 200,
      "headers": {
        "content-length": "163",
        "content-type": "application/json"
      },
      "body": {
        "product_key": "group:121231",
        "sku": "517989",
        "badges": [],
        "query": "Astra Linux на 37 месяцев",
        "constraint_status": {
          "duration_months": "match",
          "os": "match"
        }
      }
    }
  ]
}
```
