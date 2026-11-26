# T-1302: relocated and read-only index consumer audit

Product code observed: `e34b26438f4332638a120a73b070df3d977b3173`.
Audit capture revision and exact test-content SHA-256 are in the evidence below.
This is bounded fixture evidence for SPEC F1/F7, AC-11/AC-13; it is not full-catalogue
quality, performance, website coverage or final readiness certification.

Only the dedicated new test/report paths change. The shared models and architecture,
data-handoff contract, existing generation-pinning/publication tests and API/FTS boundary
tests were read first. No publication scheduling or generation-race audit is repeated.
All four products derive from unchanged, hash-verified committed fixture rows: Adobe
InCopy SKU 504, AnyDesk SKU 402265, the fixture's first CSP row and Deko SKU 348527.
The complete source-derived loader output, including URLs, prices, currencies, parameters
and raw fields, is included below. Selection/subsetting, filesystem relocation, modes
and byte damage are synthetic controls, not invented catalogue offers.

Expected boundaries were stated independently of relocated results: copied flat canonical
files must retain the four source products and the complete indexed HTTP search/suggest/
badge bodies; JSON-only mode must retain real products with zero FTS contributions and
match explicit in-memory retrieval; metadata is provenance, not a runtime dependency
(docs/data-handoff.md), so absent or truncated metadata alone must not invalidate consumer
retrieval. Explicit missing/truncated/invalid-UTF8 JSON must reject startup and loading;
existing damaged SQLite must reject search, never create/repair files or silently replace
the selected input with ambient data. Retained and fresh valid readers must still produce
the full original responses after rejected controls.

| Novel combination | Expected | Actual |
| --- | --- | --- |
| Flat copy to `копия индекса #1 ? ü`, directory input, files 0444/directory 0555, changed cwd | Same complete source products and indexed HTTP bodies | Pass |
| Same copy/modes, direct JSON filename input, invalid ambient index | Same coherent local FTS and products | Pass |
| Same copy/modes, environment-selected path, changed cwd | Same coherent local FTS and products | Pass |
| Local FTS present, metadata missing, files 0444 | Metadata-independent indexed retrieval | Pass |
| Local FTS present, metadata truncated, files 0444 | Metadata-independent indexed retrieval | Pass |
| Local FTS missing, metadata missing, files 0444, valid ambient index | Local JSON-only retrieval; no ambient FTS | Pass |
| Local FTS missing, metadata truncated, files 0444, valid ambient index | Local JSON-only retrieval; no ambient FTS | Pass |
| JSON missing, valid FTS/metadata and valid ambient index | FileNotFoundError for directory and direct-file inputs | Pass |
| JSON is `[`, valid siblings and ambient index | JSONDecodeError for directory and direct-file inputs | Pass |
| JSON bytes `5b ff 5d`, valid siblings and ambient index | UnicodeDecodeError for both inputs | Pass |
| Empty existing FTS, files 0444, valid ambient index | Reject retrieval; preserve inputs and usable independent endpoints | Rejected; diagnostic gap below |
| FTS truncated to 16-byte SQLite signature, files 0444 | Reject retrieval; preserve inputs and usable independent endpoints | Rejected; diagnostic gap below |

The twelve parametrized regressions exercise public `load_products` and
`create_app` through TestClient, with no listening server. They check complete payload
equality after removing only the path-dependent `catalog.label`; that label is recorded
separately for each captured valid case below. They compare all selected variant data
against independently parsed genuine source rows. File names, bytes, permission bits
and directory mode are checked before/after, catching SQLite sidecars or source writes.
They verify repeated rejection does not poison suggestions or retained/fresh valid apps.
The host is an ordinary non-root user; chmod permissions are real filesystem controls.
On privileged CI the bytes/mode/noncreation assertions remain useful, but chmod alone does
not establish enforced write denial for privileged processes.

A scratch initial harness used `inc` as if it were a whole-name prefix. The implementation
documents catalogue prefix suggestions; full actual output for that nonprefix is
`{"queries":[],"categories":[],"products":[]}` (HTTP 200), also retained as an assertion.
The positive independent prefix input is `Adobe InC`, returning genuine InCopy SKU 504.
No source change or disabled check was used to obtain a passing regression.

Damaged SQLite is rejected with caller diagnostics:
`sqlite3.OperationalError: no such table: products_fts` for empty bytes and
`sqlite3.DatabaseError: file is not a database` for the truncated signature.
Startup and landing still succeed; on the wire search yields HTTP 500 with the full body
`Internal Server Error`. This proves rejection/isolation, **not** a clear shopper-facing
error or eager startup validation. The diagnostic clarity gap was formally reported to
lead in agflow #2886, with input, source SKU/URL/parameters and complete actual/expected
behavior. Lead #2895 assigned the repair to T-1315, serialized after the existing API
owner; #2902 made T-1315 depend on this audit and assigned its invalid-present-FTS timing
assertions to that repair. T-1315 will replace successful startup/query-500 assertions with
clear startup rejection while preserving source/read-only/no-fallback checks. The dated
report remains unchanged by that repair. This audit does not bless generic 500 as a clear
user diagnostic. No failing production-repair test is suppressed.

Reproduce on a fresh checkout with `bash scripts/install.sh`, then
`uv run --offline --no-sync pytest -q tests/test_audit_index_readonly.py`.
Full canonical validation and integrated revision are recorded below after the final check.
The locked install was needed because the runner checkout initially lacked pytest.
No external website was accessed; genuine website evidence remains unexamined here.

Complete relevant observations follow. Common HTTP bodies are stored once by reference:
`indexed` or `json_only` denotes the entire search/suggest/badge body object below;
only `catalog.label` is separated and recorded verbatim per case. The complete loader
output applies to every successful load. Exception class/message pairs are complete.
Landing evidence is status and catalogue-note check, not a claim to independently review
the whole static HTML. Nondeterministic build metadata hashes identify this exact run,
not a cross-run reproducible SQLite byte hash.


```json
{
  "captured_utc": "2026-11-26T19:43:47.456829+00:00",
  "revision": "283a3cb759e84b79c87153459a373568294715c2",
  "test_file_sha256": "4ab5da1f34898cead8dddf0a2c3a2e86d4715b8f96c08a4b02f8c3e833a39bbb",
  "runtime": {
    "python": "3.14.7 (main, Aug  5 2026, 10:29:49) [Clang 21.0.0 (clang-2100.1.1.101)]",
    "platform": "macOS-26.3.1-arm64-arm-64bit-Mach-O",
    "sqlite": "3.53.4",
    "uid": 501
  },
  "inputs": {
    "fixture_sha256": "33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678",
    "fixture_expected_sha256": "33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678",
    "subset_sha256": "d84638680ff7e5c081384cbd773e1bf7ccc0169d3ce1ecd1820c3703099084e9",
    "generation_hashes": {
      "products.json": "30b51bd460248b452fa590da1d8084ee3743aaf7e4558fe57161e072412a4f87",
      "search.sqlite3": "3c127bfb41c2a895530d09119e124b0b15c5a4cf6e29f987516df7ce6229b479",
      "metadata.json": "0a537a3d62b0ee53a3a8fb7104720944f658d102f85a59f3705ed9da1527178e"
    },
    "load_products_full_output": [
      {
        "product_key": "group:556",
        "name": "Adobe InCopy",
        "vendor": "Adobe Systems",
        "vendor_url": "https://store.softline.ru/adobe/",
        "category_ids": [
          "127"
        ],
        "category_path": [
          "Программы для работы с текстом",
          "Текстовые редакторы"
        ],
        "product_type": "софт",
        "variants": [
          {
            "sku": "504",
            "name": "Adobe Systems Adobe InCopy CC (лицензии для коммерческих организаций), лицензия, 12 мес.",
            "url": "https://store.softline.ru/adobe/65272676ba01a12-504/",
            "price": null,
            "oldprice": null,
            "currency": "RUR",
            "available": false,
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
                "value": "Подписка",
                "unit": null
              },
              {
                "name": "Лицензионная программа",
                "value": "VIP",
                "unit": null
              },
              {
                "name": "Тип организации",
                "value": "Коммерческая",
                "unit": null
              },
              {
                "name": "Язык интерфейса",
                "value": "Русская версия",
                "unit": null
              },
              {
                "name": "Язык интерфейса",
                "value": "Мультиязычный",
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
            "picture": "https://img.softline.com/mcf/99e6b26b0a6f8b109be0f4536209575c/a40f35f11a70fa40f602/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "Язык интерфейса: русская версия, мультиязычный • Срок действия: 12 мес. • Платформа: All Platforms/Mac OSX/Multiple Platform/Unix/Windows • Тип лицензии: подписка • Тип клиента: физлицо • Минимальная покупка: от 1 шт.",
            "raw_fields": {
              "attributes": {
                "id": "504",
                "group_id": "556",
                "available": "false"
              },
              "fields": {
                "name": [
                  "Adobe Systems Adobe InCopy CC (лицензии для коммерческих организаций), лицензия, 12 мес."
                ],
                "vendor": [
                  "Adobe Systems"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/adobe/"
                ],
                "url": [
                  "https://store.softline.ru/adobe/65272676ba01a12-504/"
                ],
                "price": [
                  "0.00"
                ],
                "oldprice": [
                  "0.00"
                ],
                "currencyId": [
                  "RUR"
                ],
                "categoryId": [
                  "127"
                ],
                "picture": [
                  "https://img.softline.com/mcf/99e6b26b0a6f8b109be0f4536209575c/a40f35f11a70fa40f602/scale-dec-168x168.png"
                ],
                "delivery": [
                  "false"
                ],
                "pickup": [
                  "false"
                ],
                "description": [
                  "Язык интерфейса: русская версия, мультиязычный • Срок действия: 12 мес. • Платформа: All Platforms/Mac OSX/Multiple Platform/Unix/Windows • Тип лицензии: подписка • Тип клиента: физлицо • Минимальная покупка: от 1 шт."
                ],
                "group_id": [
                  "556"
                ]
              }
            }
          }
        ],
        "min_price": null,
        "available": false,
        "picture": "https://img.softline.com/mcf/99e6b26b0a6f8b109be0f4536209575c/a40f35f11a70fa40f602/scale-dec-168x168.png",
        "description": "Язык интерфейса: русская версия, мультиязычный • Срок действия: 12 мес. • Платформа: All Platforms/Mac OSX/Multiple Platform/Unix/Windows • Тип лицензии: подписка • Тип клиента: физлицо • Минимальная покупка: от 1 шт.",
        "raw_fields": {
          "vendor": "Adobe Systems",
          "catalog_date": "2026-11-25 14:12",
          "group_id": "556",
          "complete_server": false
        }
      },
      {
        "product_key": "group:22268",
        "name": "Программа КриптоПро CSP 5.0",
        "vendor": "КриптоПро",
        "vendor_url": "https://store.softline.ru/kripto-pro/",
        "category_ids": [
          "687"
        ],
        "category_path": [
          "Антивирусы и безопасность",
          "Программы для защиты информации"
        ],
        "product_type": "софт",
        "variants": [
          {
            "sku": "25266",
            "name": "КриптоПро CSP версии 4.0 (Номер ЕРРП: 515), Лицензия на право использования СКЗИ КриптоПро CSP версии 4.0 на одном",
            "url": "https://store.softline.ru/kripto-pro/-25266/",
            "price": 3700.0,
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
            "description": "Срок действия: бессрочная лицензия • Платформа: Windows • Тип лицензии: полная версия • Минимальная покупка: от 1 шт.",
            "raw_fields": {
              "attributes": {
                "id": "25266",
                "group_id": "22268",
                "available": "true"
              },
              "fields": {
                "name": [
                  "КриптоПро CSP версии 4.0 (Номер ЕРРП: 515), Лицензия на право использования СКЗИ КриптоПро CSP версии 4.0 на одном"
                ],
                "vendor": [
                  "КриптоПро"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/kripto-pro/"
                ],
                "url": [
                  "https://store.softline.ru/kripto-pro/-25266/"
                ],
                "price": [
                  "3700"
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
                  "Срок действия: бессрочная лицензия • Платформа: Windows • Тип лицензии: полная версия • Минимальная покупка: от 1 шт."
                ],
                "group_id": [
                  "22268"
                ]
              }
            }
          }
        ],
        "min_price": 3700.0,
        "available": true,
        "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
        "description": "Срок действия: бессрочная лицензия • Платформа: Windows • Тип лицензии: полная версия • Минимальная покупка: от 1 шт.",
        "raw_fields": {
          "vendor": "КриптоПро",
          "catalog_date": "2026-11-25 14:12",
          "group_id": "22268",
          "complete_server": false
        }
      },
      {
        "product_key": "group:306539",
        "name": "AnyDesk",
        "vendor": "AnyDesk",
        "vendor_url": "https://store.softline.ru/anydesk/",
        "category_ids": [
          "327030"
        ],
        "category_path": [
          "Программы для удаленного доступа",
          "Другие решения удаленного доступа"
        ],
        "product_type": "софт",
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
        "min_price": 37358.0,
        "available": true,
        "picture": "https://img.softline.com/mcf/75a5d1ac864b50385bddd2b472392dfe/8d63d64ad59e78d64302/scale-dec-168x168.png",
        "description": "Срок действия: 12 мес. • Платформа: Windows • Тип лицензии: полная версия • Минимальная покупка: от 1 шт.",
        "raw_fields": {
          "vendor": "AnyDesk",
          "catalog_date": "2026-11-25 14:12",
          "group_id": "306539",
          "complete_server": false
        }
      },
      {
        "product_key": "url:https://store.softline.ru/deko/063-4233-348527/",
        "name": "Триммер электрический Deko DKTR400 (063-4233) 400Вт разбор.штан. реж.эл.:леска",
        "vendor": "Deko",
        "vendor_url": "https://store.softline.ru/deko/",
        "category_ids": [
          "284661"
        ],
        "category_path": [
          "Дом и дача",
          "Триммеры садовые"
        ],
        "product_type": "электроника",
        "variants": [
          {
            "sku": "348527",
            "name": "Триммер электрический Deko DKTR400 (063-4233) 400Вт разбор.штан. реж.эл.:леска",
            "url": "https://store.softline.ru/deko/063-4233-348527/",
            "price": 2142.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "Тип продукта",
                "value": "электроника",
                "unit": null
              },
              {
                "name": "Тип поставки",
                "value": "физическая",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/f1afc26e533dc6d501559b99f4b6edb4/9da6e6092ae689da7701/scale-dec-168x168.jpg",
            "vendor_code": "063-4233",
            "description": "",
            "raw_fields": {
              "attributes": {
                "id": "348527",
                "available": "true"
              },
              "fields": {
                "name": [
                  "Триммер электрический Deko DKTR400 (063-4233) 400Вт разбор.штан. реж.эл.:леска"
                ],
                "vendor": [
                  "Deko"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/deko/"
                ],
                "vendorCode": [
                  "063-4233"
                ],
                "url": [
                  "https://store.softline.ru/deko/063-4233-348527/"
                ],
                "price": [
                  "2142"
                ],
                "currencyId": [
                  "RUR"
                ],
                "categoryId": [
                  "284661"
                ],
                "picture": [
                  "https://img.softline.com/mcf/f1afc26e533dc6d501559b99f4b6edb4/9da6e6092ae689da7701/scale-dec-168x168.jpg"
                ],
                "delivery": [
                  "true"
                ],
                "pickup": [
                  "false"
                ]
              }
            }
          }
        ],
        "min_price": 2142.0,
        "available": true,
        "picture": "https://img.softline.com/mcf/f1afc26e533dc6d501559b99f4b6edb4/9da6e6092ae689da7701/scale-dec-168x168.jpg",
        "description": "",
        "raw_fields": {
          "vendor": "Deko",
          "catalog_date": "2026-11-25 14:12",
          "group_id": null,
          "complete_server": false
        }
      }
    ]
  },
  "full_response_bodies": {
    "indexed": {
      "search": {
        "query": "Adobe InCopy",
        "understanding": {
          "normalized": "adobe incopy",
          "intent": "product",
          "entities": [
            {
              "kind": "product",
              "product_key": "group:556",
              "name": "Adobe InCopy",
              "matched": "adobe incopy",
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
        "results": [
          {
            "product_key": "group:556",
            "name": "Adobe InCopy",
            "vendor": "Adobe Systems",
            "product_type": "софт",
            "category_ids": [
              "127"
            ],
            "section": "Точное совпадение",
            "explanation": "Найдено по точному названию «adobe incopy».",
            "score": 100015.35191919455,
            "score_components": {
              "identity": 100000.0,
              "full_text": 15.351919194551375,
              "intent": 0.0,
              "constraints": 0,
              "availability": 0.0,
              "known_price": 0.0
            },
            "relevant": true,
            "constraint_status": {},
            "variants": [
              {
                "sku": "504",
                "name": "Adobe Systems Adobe InCopy CC (лицензии для коммерческих организаций), лицензия, 12 мес.",
                "url": "https://store.softline.ru/adobe/65272676ba01a12-504/",
                "price": null,
                "oldprice": null,
                "currency": "RUR",
                "available": false,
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
                    "value": "Подписка",
                    "unit": null
                  },
                  {
                    "name": "Лицензионная программа",
                    "value": "VIP",
                    "unit": null
                  },
                  {
                    "name": "Тип организации",
                    "value": "Коммерческая",
                    "unit": null
                  },
                  {
                    "name": "Язык интерфейса",
                    "value": "Русская версия",
                    "unit": null
                  },
                  {
                    "name": "Язык интерфейса",
                    "value": "Мультиязычный",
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
                "picture": "https://img.softline.com/mcf/99e6b26b0a6f8b109be0f4536209575c/a40f35f11a70fa40f602/scale-dec-168x168.png",
                "vendor_code": null,
                "description": "Язык интерфейса: русская версия, мультиязычный • Срок действия: 12 мес. • Платформа: All Platforms/Mac OSX/Multiple Platform/Unix/Windows • Тип лицензии: подписка • Тип клиента: физлицо • Минимальная покупка: от 1 шт.",
                "raw_fields": {
                  "attributes": {
                    "id": "504",
                    "group_id": "556",
                    "available": "false"
                  },
                  "fields": {
                    "name": [
                      "Adobe Systems Adobe InCopy CC (лицензии для коммерческих организаций), лицензия, 12 мес."
                    ],
                    "vendor": [
                      "Adobe Systems"
                    ],
                    "vendorUrl": [
                      "https://store.softline.ru/adobe/"
                    ],
                    "url": [
                      "https://store.softline.ru/adobe/65272676ba01a12-504/"
                    ],
                    "price": [
                      "0.00"
                    ],
                    "oldprice": [
                      "0.00"
                    ],
                    "currencyId": [
                      "RUR"
                    ],
                    "categoryId": [
                      "127"
                    ],
                    "picture": [
                      "https://img.softline.com/mcf/99e6b26b0a6f8b109be0f4536209575c/a40f35f11a70fa40f602/scale-dec-168x168.png"
                    ],
                    "delivery": [
                      "false"
                    ],
                    "pickup": [
                      "false"
                    ],
                    "description": [
                      "Язык интерфейса: русская версия, мультиязычный • Срок действия: 12 мес. • Платформа: All Platforms/Mac OSX/Multiple Platform/Unix/Windows • Тип лицензии: подписка • Тип клиента: физлицо • Минимальная покупка: от 1 шт."
                    ],
                    "group_id": [
                      "556"
                    ]
                  }
                }
              }
            ],
            "selected_sku": "504",
            "price": null,
            "url": "https://store.softline.ru/adobe/65272676ba01a12-504/",
            "picture": "https://img.softline.com/mcf/99e6b26b0a6f8b109be0f4536209575c/a40f35f11a70fa40f602/scale-dec-168x168.png",
            "badges": [],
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
            "constraint_status": {},
            "variants": [
              {
                "sku": "25266",
                "name": "КриптоПро CSP версии 4.0 (Номер ЕРРП: 515), Лицензия на право использования СКЗИ КриптоПро CSP версии 4.0 на одном",
                "url": "https://store.softline.ru/kripto-pro/-25266/",
                "price": 3700.0,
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
                "description": "Срок действия: бессрочная лицензия • Платформа: Windows • Тип лицензии: полная версия • Минимальная покупка: от 1 шт.",
                "raw_fields": {
                  "attributes": {
                    "id": "25266",
                    "group_id": "22268",
                    "available": "true"
                  },
                  "fields": {
                    "name": [
                      "КриптоПро CSP версии 4.0 (Номер ЕРРП: 515), Лицензия на право использования СКЗИ КриптоПро CSP версии 4.0 на одном"
                    ],
                    "vendor": [
                      "КриптоПро"
                    ],
                    "vendorUrl": [
                      "https://store.softline.ru/kripto-pro/"
                    ],
                    "url": [
                      "https://store.softline.ru/kripto-pro/-25266/"
                    ],
                    "price": [
                      "3700"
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
                      "Срок действия: бессрочная лицензия • Платформа: Windows • Тип лицензии: полная версия • Минимальная покупка: от 1 шт."
                    ],
                    "group_id": [
                      "22268"
                    ]
                  }
                }
              }
            ],
            "selected_sku": "25266",
            "price": 3700.0,
            "url": "https://store.softline.ru/kripto-pro/-25266/",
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
            "constraint_status": {},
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
            "product_key": "url:https://store.softline.ru/deko/063-4233-348527/",
            "name": "Триммер электрический Deko DKTR400 (063-4233) 400Вт разбор.штан. реж.эл.:леска",
            "vendor": "Deko",
            "product_type": "электроника",
            "category_ids": [
              "284661"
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
            "constraint_status": {},
            "variants": [
              {
                "sku": "348527",
                "name": "Триммер электрический Deko DKTR400 (063-4233) 400Вт разбор.штан. реж.эл.:леска",
                "url": "https://store.softline.ru/deko/063-4233-348527/",
                "price": 2142.0,
                "oldprice": null,
                "currency": "RUR",
                "available": true,
                "params": [
                  {
                    "name": "Тип продукта",
                    "value": "электроника",
                    "unit": null
                  },
                  {
                    "name": "Тип поставки",
                    "value": "физическая",
                    "unit": null
                  }
                ],
                "picture": "https://img.softline.com/mcf/f1afc26e533dc6d501559b99f4b6edb4/9da6e6092ae689da7701/scale-dec-168x168.jpg",
                "vendor_code": "063-4233",
                "description": "",
                "raw_fields": {
                  "attributes": {
                    "id": "348527",
                    "available": "true"
                  },
                  "fields": {
                    "name": [
                      "Триммер электрический Deko DKTR400 (063-4233) 400Вт разбор.штан. реж.эл.:леска"
                    ],
                    "vendor": [
                      "Deko"
                    ],
                    "vendorUrl": [
                      "https://store.softline.ru/deko/"
                    ],
                    "vendorCode": [
                      "063-4233"
                    ],
                    "url": [
                      "https://store.softline.ru/deko/063-4233-348527/"
                    ],
                    "price": [
                      "2142"
                    ],
                    "currencyId": [
                      "RUR"
                    ],
                    "categoryId": [
                      "284661"
                    ],
                    "picture": [
                      "https://img.softline.com/mcf/f1afc26e533dc6d501559b99f4b6edb4/9da6e6092ae689da7701/scale-dec-168x168.jpg"
                    ],
                    "delivery": [
                      "true"
                    ],
                    "pickup": [
                      "false"
                    ]
                  }
                }
              }
            ],
            "selected_sku": "348527",
            "price": 2142.0,
            "url": "https://store.softline.ru/deko/063-4233-348527/",
            "picture": "https://img.softline.com/mcf/f1afc26e533dc6d501559b99f4b6edb4/9da6e6092ae689da7701/scale-dec-168x168.jpg",
            "badges": [],
            "sources": []
          }
        ],
        "recommendations": [],
        "relevant_count": 1,
        "catalog": {
          "fixture": false,
          "count": 4
        }
      },
      "suggest": {
        "queries": [
          {
            "query": "Adobe InCopy",
            "explanation": "Совпадение префикса",
            "mechanism": "exact",
            "sources": []
          }
        ],
        "categories": [
          {
            "category_id": "127",
            "name": "Текстовые редакторы"
          }
        ],
        "products": [
          {
            "product_key": "group:556",
            "name": "Adobe InCopy",
            "price": null,
            "price_label": "Цена по запросу",
            "url": "https://store.softline.ru/adobe/65272676ba01a12-504/",
            "picture": "https://img.softline.com/mcf/99e6b26b0a6f8b109be0f4536209575c/a40f35f11a70fa40f602/scale-dec-168x168.png",
            "explanation": "Совпадение префикса",
            "mechanism": "exact",
            "sources": []
          }
        ]
      },
      "badges": {
        "product_key": "group:556",
        "sku": "504",
        "badges": []
      }
    },
    "json_only": {
      "search": {
        "query": "Adobe InCopy",
        "understanding": {
          "normalized": "adobe incopy",
          "intent": "product",
          "entities": [
            {
              "kind": "product",
              "product_key": "group:556",
              "name": "Adobe InCopy",
              "matched": "adobe incopy",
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
        "results": [
          {
            "product_key": "group:556",
            "name": "Adobe InCopy",
            "vendor": "Adobe Systems",
            "product_type": "софт",
            "category_ids": [
              "127"
            ],
            "section": "Точное совпадение",
            "explanation": "Найдено по точному названию «adobe incopy».",
            "score": 100000.0,
            "score_components": {
              "identity": 100000.0,
              "full_text": 0.0,
              "intent": 0.0,
              "constraints": 0,
              "availability": 0.0,
              "known_price": 0.0
            },
            "relevant": true,
            "constraint_status": {},
            "variants": [
              {
                "sku": "504",
                "name": "Adobe Systems Adobe InCopy CC (лицензии для коммерческих организаций), лицензия, 12 мес.",
                "url": "https://store.softline.ru/adobe/65272676ba01a12-504/",
                "price": null,
                "oldprice": null,
                "currency": "RUR",
                "available": false,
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
                    "value": "Подписка",
                    "unit": null
                  },
                  {
                    "name": "Лицензионная программа",
                    "value": "VIP",
                    "unit": null
                  },
                  {
                    "name": "Тип организации",
                    "value": "Коммерческая",
                    "unit": null
                  },
                  {
                    "name": "Язык интерфейса",
                    "value": "Русская версия",
                    "unit": null
                  },
                  {
                    "name": "Язык интерфейса",
                    "value": "Мультиязычный",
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
                "picture": "https://img.softline.com/mcf/99e6b26b0a6f8b109be0f4536209575c/a40f35f11a70fa40f602/scale-dec-168x168.png",
                "vendor_code": null,
                "description": "Язык интерфейса: русская версия, мультиязычный • Срок действия: 12 мес. • Платформа: All Platforms/Mac OSX/Multiple Platform/Unix/Windows • Тип лицензии: подписка • Тип клиента: физлицо • Минимальная покупка: от 1 шт.",
                "raw_fields": {
                  "attributes": {
                    "id": "504",
                    "group_id": "556",
                    "available": "false"
                  },
                  "fields": {
                    "name": [
                      "Adobe Systems Adobe InCopy CC (лицензии для коммерческих организаций), лицензия, 12 мес."
                    ],
                    "vendor": [
                      "Adobe Systems"
                    ],
                    "vendorUrl": [
                      "https://store.softline.ru/adobe/"
                    ],
                    "url": [
                      "https://store.softline.ru/adobe/65272676ba01a12-504/"
                    ],
                    "price": [
                      "0.00"
                    ],
                    "oldprice": [
                      "0.00"
                    ],
                    "currencyId": [
                      "RUR"
                    ],
                    "categoryId": [
                      "127"
                    ],
                    "picture": [
                      "https://img.softline.com/mcf/99e6b26b0a6f8b109be0f4536209575c/a40f35f11a70fa40f602/scale-dec-168x168.png"
                    ],
                    "delivery": [
                      "false"
                    ],
                    "pickup": [
                      "false"
                    ],
                    "description": [
                      "Язык интерфейса: русская версия, мультиязычный • Срок действия: 12 мес. • Платформа: All Platforms/Mac OSX/Multiple Platform/Unix/Windows • Тип лицензии: подписка • Тип клиента: физлицо • Минимальная покупка: от 1 шт."
                    ],
                    "group_id": [
                      "556"
                    ]
                  }
                }
              }
            ],
            "selected_sku": "504",
            "price": null,
            "url": "https://store.softline.ru/adobe/65272676ba01a12-504/",
            "picture": "https://img.softline.com/mcf/99e6b26b0a6f8b109be0f4536209575c/a40f35f11a70fa40f602/scale-dec-168x168.png",
            "badges": [],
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
            "constraint_status": {},
            "variants": [
              {
                "sku": "25266",
                "name": "КриптоПро CSP версии 4.0 (Номер ЕРРП: 515), Лицензия на право использования СКЗИ КриптоПро CSP версии 4.0 на одном",
                "url": "https://store.softline.ru/kripto-pro/-25266/",
                "price": 3700.0,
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
                "description": "Срок действия: бессрочная лицензия • Платформа: Windows • Тип лицензии: полная версия • Минимальная покупка: от 1 шт.",
                "raw_fields": {
                  "attributes": {
                    "id": "25266",
                    "group_id": "22268",
                    "available": "true"
                  },
                  "fields": {
                    "name": [
                      "КриптоПро CSP версии 4.0 (Номер ЕРРП: 515), Лицензия на право использования СКЗИ КриптоПро CSP версии 4.0 на одном"
                    ],
                    "vendor": [
                      "КриптоПро"
                    ],
                    "vendorUrl": [
                      "https://store.softline.ru/kripto-pro/"
                    ],
                    "url": [
                      "https://store.softline.ru/kripto-pro/-25266/"
                    ],
                    "price": [
                      "3700"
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
                      "Срок действия: бессрочная лицензия • Платформа: Windows • Тип лицензии: полная версия • Минимальная покупка: от 1 шт."
                    ],
                    "group_id": [
                      "22268"
                    ]
                  }
                }
              }
            ],
            "selected_sku": "25266",
            "price": 3700.0,
            "url": "https://store.softline.ru/kripto-pro/-25266/",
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
            "constraint_status": {},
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
            "product_key": "url:https://store.softline.ru/deko/063-4233-348527/",
            "name": "Триммер электрический Deko DKTR400 (063-4233) 400Вт разбор.штан. реж.эл.:леска",
            "vendor": "Deko",
            "product_type": "электроника",
            "category_ids": [
              "284661"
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
            "constraint_status": {},
            "variants": [
              {
                "sku": "348527",
                "name": "Триммер электрический Deko DKTR400 (063-4233) 400Вт разбор.штан. реж.эл.:леска",
                "url": "https://store.softline.ru/deko/063-4233-348527/",
                "price": 2142.0,
                "oldprice": null,
                "currency": "RUR",
                "available": true,
                "params": [
                  {
                    "name": "Тип продукта",
                    "value": "электроника",
                    "unit": null
                  },
                  {
                    "name": "Тип поставки",
                    "value": "физическая",
                    "unit": null
                  }
                ],
                "picture": "https://img.softline.com/mcf/f1afc26e533dc6d501559b99f4b6edb4/9da6e6092ae689da7701/scale-dec-168x168.jpg",
                "vendor_code": "063-4233",
                "description": "",
                "raw_fields": {
                  "attributes": {
                    "id": "348527",
                    "available": "true"
                  },
                  "fields": {
                    "name": [
                      "Триммер электрический Deko DKTR400 (063-4233) 400Вт разбор.штан. реж.эл.:леска"
                    ],
                    "vendor": [
                      "Deko"
                    ],
                    "vendorUrl": [
                      "https://store.softline.ru/deko/"
                    ],
                    "vendorCode": [
                      "063-4233"
                    ],
                    "url": [
                      "https://store.softline.ru/deko/063-4233-348527/"
                    ],
                    "price": [
                      "2142"
                    ],
                    "currencyId": [
                      "RUR"
                    ],
                    "categoryId": [
                      "284661"
                    ],
                    "picture": [
                      "https://img.softline.com/mcf/f1afc26e533dc6d501559b99f4b6edb4/9da6e6092ae689da7701/scale-dec-168x168.jpg"
                    ],
                    "delivery": [
                      "true"
                    ],
                    "pickup": [
                      "false"
                    ]
                  }
                }
              }
            ],
            "selected_sku": "348527",
            "price": 2142.0,
            "url": "https://store.softline.ru/deko/063-4233-348527/",
            "picture": "https://img.softline.com/mcf/f1afc26e533dc6d501559b99f4b6edb4/9da6e6092ae689da7701/scale-dec-168x168.jpg",
            "badges": [],
            "sources": []
          }
        ],
        "recommendations": [],
        "relevant_count": 1,
        "catalog": {
          "fixture": false,
          "count": 4
        }
      },
      "suggest": {
        "queries": [
          {
            "query": "Adobe InCopy",
            "explanation": "Совпадение префикса",
            "mechanism": "exact",
            "sources": []
          }
        ],
        "categories": [
          {
            "category_id": "127",
            "name": "Текстовые редакторы"
          }
        ],
        "products": [
          {
            "product_key": "group:556",
            "name": "Adobe InCopy",
            "price": null,
            "price_label": "Цена по запросу",
            "url": "https://store.softline.ru/adobe/65272676ba01a12-504/",
            "picture": "https://img.softline.com/mcf/99e6b26b0a6f8b109be0f4536209575c/a40f35f11a70fa40f602/scale-dec-168x168.png",
            "explanation": "Совпадение префикса",
            "mechanism": "exact",
            "sources": []
          }
        ]
      },
      "badges": {
        "product_key": "group:556",
        "sku": "504",
        "badges": []
      }
    }
  },
  "cases": [
    {
      "case": "directory",
      "load_products": "exact source products",
      "startup": "accepted",
      "landing_status": 200,
      "catalog_label": "Индекс: /Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1302-e2-a1/.agflow/run/tmp/readonly-audit-rv9ltt15/directory/копия индекса #1 ? ü",
      "search_status": 200,
      "suggest_status": 200,
      "badges_status": 200,
      "complete_bodies_ref": "indexed",
      "state_index": "/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1302-e2-a1/.agflow/run/tmp/readonly-audit-rv9ltt15/directory/копия индекса #1 ? ü",
      "files_unchanged": true
    },
    {
      "case": "file",
      "load_products": "exact source products",
      "startup": "accepted",
      "landing_status": 200,
      "catalog_label": "Индекс: /Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1302-e2-a1/.agflow/run/tmp/readonly-audit-rv9ltt15/file/копия индекса #1 ? ü/products.json",
      "search_status": 200,
      "suggest_status": 200,
      "badges_status": 200,
      "complete_bodies_ref": "indexed",
      "state_index": "/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1302-e2-a1/.agflow/run/tmp/readonly-audit-rv9ltt15/file/копия индекса #1 ? ü",
      "files_unchanged": true
    },
    {
      "case": "environment",
      "load_products": "exact source products",
      "startup": "accepted",
      "landing_status": 200,
      "catalog_label": "Индекс: /Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1302-e2-a1/.agflow/run/tmp/readonly-audit-rv9ltt15/environment/копия индекса #1 ? ü",
      "search_status": 200,
      "suggest_status": 200,
      "badges_status": 200,
      "complete_bodies_ref": "indexed",
      "state_index": "/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1302-e2-a1/.agflow/run/tmp/readonly-audit-rv9ltt15/environment/копия индекса #1 ? ü",
      "files_unchanged": true
    },
    {
      "case": "fts-present-metadata-missing",
      "load_products": "exact source products",
      "startup": "accepted",
      "landing_status": 200,
      "catalog_label": "Индекс: /Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1302-e2-a1/.agflow/run/tmp/readonly-audit-rv9ltt15/fts-present-metadata-missing/отдельный экспорт",
      "search_status": 200,
      "suggest_status": 200,
      "badges_status": 200,
      "complete_bodies_ref": "indexed",
      "state_index": "/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1302-e2-a1/.agflow/run/tmp/readonly-audit-rv9ltt15/fts-present-metadata-missing/отдельный экспорт",
      "files_unchanged": true
    },
    {
      "case": "fts-present-metadata-truncated",
      "load_products": "exact source products",
      "startup": "accepted",
      "landing_status": 200,
      "catalog_label": "Индекс: /Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1302-e2-a1/.agflow/run/tmp/readonly-audit-rv9ltt15/fts-present-metadata-truncated/отдельный экспорт",
      "search_status": 200,
      "suggest_status": 200,
      "badges_status": 200,
      "complete_bodies_ref": "indexed",
      "state_index": "/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1302-e2-a1/.agflow/run/tmp/readonly-audit-rv9ltt15/fts-present-metadata-truncated/отдельный экспорт",
      "files_unchanged": true
    },
    {
      "case": "fts-missing-metadata-missing",
      "load_products": "exact source products",
      "startup": "accepted",
      "landing_status": 200,
      "catalog_label": "Индекс: /Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1302-e2-a1/.agflow/run/tmp/readonly-audit-rv9ltt15/fts-missing-metadata-missing/отдельный экспорт",
      "search_status": 200,
      "suggest_status": 200,
      "badges_status": 200,
      "complete_bodies_ref": "json_only",
      "state_index": null,
      "files_unchanged": true
    },
    {
      "case": "fts-missing-metadata-truncated",
      "load_products": "exact source products",
      "startup": "accepted",
      "landing_status": 200,
      "catalog_label": "Индекс: /Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1302-e2-a1/.agflow/run/tmp/readonly-audit-rv9ltt15/fts-missing-metadata-truncated/отдельный экспорт",
      "search_status": 200,
      "suggest_status": 200,
      "badges_status": 200,
      "complete_bodies_ref": "json_only",
      "state_index": null,
      "files_unchanged": true
    },
    {
      "case": "missing-json",
      "complete_outputs": [
        {
          "input": "/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1302-e2-a1/.agflow/run/tmp/readonly-audit-rv9ltt15/missing-json/ошибка JSON",
          "load_products": {
            "class": "builtins.FileNotFoundError",
            "message": "[Errno 2] No such file or directory: '/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1302-e2-a1/.agflow/run/tmp/readonly-audit-rv9ltt15/missing-json/ошибка JSON/products.json'"
          },
          "create_app_startup": {
            "class": "builtins.FileNotFoundError",
            "message": "[Errno 2] No such file or directory: '/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1302-e2-a1/.agflow/run/tmp/readonly-audit-rv9ltt15/missing-json/ошибка JSON/products.json'"
          }
        },
        {
          "input": "/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1302-e2-a1/.agflow/run/tmp/readonly-audit-rv9ltt15/missing-json/ошибка JSON/products.json",
          "load_products": {
            "class": "builtins.FileNotFoundError",
            "message": "[Errno 2] No such file or directory: '/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1302-e2-a1/.agflow/run/tmp/readonly-audit-rv9ltt15/missing-json/ошибка JSON/products.json'"
          },
          "create_app_startup": {
            "class": "builtins.FileNotFoundError",
            "message": "[Errno 2] No such file or directory: '/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1302-e2-a1/.agflow/run/tmp/readonly-audit-rv9ltt15/missing-json/ошибка JSON/products.json'"
          }
        }
      ],
      "files_unchanged": true
    },
    {
      "case": "truncated-json",
      "complete_outputs": [
        {
          "input": "/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1302-e2-a1/.agflow/run/tmp/readonly-audit-rv9ltt15/truncated-json/ошибка JSON",
          "load_products": {
            "class": "json.decoder.JSONDecodeError",
            "message": "Expecting value: line 1 column 2 (char 1)"
          },
          "create_app_startup": {
            "class": "json.decoder.JSONDecodeError",
            "message": "Expecting value: line 1 column 2 (char 1)"
          }
        },
        {
          "input": "/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1302-e2-a1/.agflow/run/tmp/readonly-audit-rv9ltt15/truncated-json/ошибка JSON/products.json",
          "load_products": {
            "class": "json.decoder.JSONDecodeError",
            "message": "Expecting value: line 1 column 2 (char 1)"
          },
          "create_app_startup": {
            "class": "json.decoder.JSONDecodeError",
            "message": "Expecting value: line 1 column 2 (char 1)"
          }
        }
      ],
      "files_unchanged": true
    },
    {
      "case": "invalid-utf8",
      "complete_outputs": [
        {
          "input": "/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1302-e2-a1/.agflow/run/tmp/readonly-audit-rv9ltt15/invalid-utf8/ошибка JSON",
          "load_products": {
            "class": "builtins.UnicodeDecodeError",
            "message": "'utf-8' codec can't decode byte 0xff in position 1: invalid start byte"
          },
          "create_app_startup": {
            "class": "builtins.UnicodeDecodeError",
            "message": "'utf-8' codec can't decode byte 0xff in position 1: invalid start byte"
          }
        },
        {
          "input": "/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1302-e2-a1/.agflow/run/tmp/readonly-audit-rv9ltt15/invalid-utf8/ошибка JSON/products.json",
          "load_products": {
            "class": "builtins.UnicodeDecodeError",
            "message": "'utf-8' codec can't decode byte 0xff in position 1: invalid start byte"
          },
          "create_app_startup": {
            "class": "builtins.UnicodeDecodeError",
            "message": "'utf-8' codec can't decode byte 0xff in position 1: invalid start byte"
          }
        }
      ],
      "files_unchanged": true
    },
    {
      "case": "empty-fts",
      "load_products": "exact source products",
      "startup": "accepted",
      "landing_status": 200,
      "search_status": 500,
      "complete_search_wire_body": "Internal Server Error",
      "complete_raised_error": {
        "class": "sqlite3.OperationalError",
        "message": "no such table: products_fts"
      },
      "suggest_status": 200,
      "complete_suggest_body_ref": "indexed.suggest",
      "files_unchanged": true
    },
    {
      "case": "truncated-fts",
      "load_products": "exact source products",
      "startup": "accepted",
      "landing_status": 200,
      "search_status": 500,
      "complete_search_wire_body": "Internal Server Error",
      "complete_raised_error": {
        "class": "sqlite3.DatabaseError",
        "message": "file is not a database"
      },
      "suggest_status": 200,
      "complete_suggest_body_ref": "indexed.suggest",
      "files_unchanged": true
    }
  ],
  "original_sources_unchanged": true
}
```

## Final validation

Recorded UTC: 2026-11-26T19:55:14.580002+00:00.

- `bash scripts/install.sh`: exit 0; installed the committed lock and dev tools.
- `uv run --offline --no-sync pytest -q tests/test_audit_index_readonly.py`:
  exit 0, 12 passed, 1 deprecation warning in 1.96 seconds (initial committed regressions).
- `git fetch origin main`, then `git merge origin/main`: exit 0;
  `Already up to date.` Main was
  `e34b26438f4332638a120a73b070df3d977b3173`.
- `bash scripts/check.sh` (unfiltered): exit 0; Ruff
  `All checks passed!`; `4516 passed, 1 warning in 633.14s (0:10:33)`.
  This includes all 12 audit cases and the strengthened root-directory mode assertion.
  Product code remained fixed at the main revision above throughout the run; code/test
  contents match audit commit `a2c15cf` and the exact test SHA-256 recorded above.
- The warning is the existing Starlette/httpx TestClient deprecation, not a skipped test.
- The entire added test/report diff was reviewed. Evidence JSON parses, all 12
  `files_unchanged` results are true, and its test-file SHA-256 matches the checked file.
- `git diff --check`: exit 0. Only the two assigned paths changed.
  TestClient used no listening server; no server remains running.

A1 evidence: twelve explicit novel combinations observed through public loading/application
entry points; full source products, HTTP payloads and complete rejection diagnostics
are retained above. The invalid-present-FTS diagnostic gap is formally owned by T-1315.
A2 evidence: dedicated regressions preserve source bytes/modes, reject altered controls,
exclude ambient fallback and exercise retained/fresh reader aftermath; the unfiltered
canonical check passed.

gap: T-1315 must reject present corrupt/missing-schema FTS at startup and update only the
invalid-present-FTS timing assertions after this task merges. It must preserve the dated
report and all other isolation/read-only/source assertions (lead #2902).

## Resumed integration validation

On 2026-11-26 UTC, attempt T-1302-e2-a3 resumed on `nagimov-timur-x`
(R1001), checkout `/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1302-e2-a3`.
The previous submission was refused after its runner check timed out; the earlier
4,516-test success above remains evidence only for its original revision. Lead #3465
cleared the global main gate and permitted integration and focused verification.

- `git fetch origin main` and `git merge origin/main`: exit 0; integrated main
  `c69a82b` in merge `7fa0302c8a33796a29aae878da8e496c5e05f4e9` without conflicts.
- `uv run --offline --no-sync pytest -q tests/test_audit_index_readonly.py`:
  exit 0, `12 passed, 1 warning in 12.11s`. The warning remains the existing
  Starlette/httpx TestClient deprecation. These are the unchanged public-entry-point
  regressions, including the recorded damaged-FTS behavior awaiting T-1315.
- Runtime: Python 3.15.0, macOS 26.6.2 arm64, SQLite 3.54.1;
  `uv 0.13.8 (3d97a6aad 2026-11-12 aarch64-apple-darwin)`.
- A one-shot Python integrity check parsed the original fenced evidence JSON,
  confirmed all 12 recorded `files_unchanged` flags and matched the exact current
  test and fixture SHA-256 values to the original independent evidence above.
- `git diff --check`: exit 0. Only the two assigned audit paths differ from main.
  No test, source, frozen label or historical observation was changed.

Full canonical validation on this integrated revision requires the lead's serial
R1001 runner admission, requested in #3481; the focused result alone does not
establish A2's full-check requirement.

## Admitted canonical validation and subsequent main gate

Recorded on 2026-11-26 UTC by attempt T-1302-e2-a4, on actual hostname
`nagimov-timur-x`, checkout
`/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1302-e2-a4`
(R1001). Lead #3614 admitted one unfiltered canonical after identity, installed-tool,
current-main and frozen-input verification; #3622 confirmed the conditions.

- Before launch, `git fetch origin main` and `git merge origin/main` exited 0,
  reporting already up to date at main
  `c69a82bb36291627a11607fd590e5d3335612dc5`. The checked, clean revision was
  `5b211dc8170aabc80f47ea92efa9b71949fb85ef`.
- Installed tools: uv 0.13.8, Python 3.15.0, SQLite 3.54.1,
  pytest 9.2.0, macOS 26.6.2 arm64. No installation or executor configuration
  change was needed. A one-shot integrity check parsed the original evidence JSON,
  verified all 12 `files_unchanged` observations and matched the preserved test and
  fixture SHA-256 values. Source, tests, runtime and data stayed fixed during the run.
- `/usr/bin/time -p bash scripts/check.sh`: exit 0; Ruff `All checks passed!`;
  pytest `4932 passed, 1 warning in 412.98s (0:06:52)`. External timing was
  `real 425.57`, `user 375.45`, `sys 19.24` seconds. Both timing observations are
  retained as reported. All 12 dedicated reader-audit cases passed in this run.
  The warning is the existing Starlette/httpx TestClient deprecation.
- The command terminated normally; its serial runner slot was released in #3661.
  No second canonical or listening server was started.

While that admitted command was running, lead #3632/#3637 reported a separate
current-main executor failure at
`743d1c8e691b99a36ba1d5fbc91d41f89fb6f832`: uv failed before pytest. T-1355
formally owns that incident and is blocked on operator action. This successful
author run validates only the frozen revision above; it does not establish a pass
for that newer main or correction of the failing executor.

After the command exited, `git fetch origin main` and `git merge origin/main`
exited 0 and integrated main `743d1c8` without conflicts as merge
`dc76663aeda88c8312cedaafd4fe4519a6586f4f`. Only the two assigned audit paths
differ from main. The audit test bytes and original evidence JSON remain unchanged.
No full check was launched on this later merge: the current-main gate and the
prohibition on new full-check admissions remain in force. Submission waits for
authoritative current-main hub green and any required renewed runner admission.

A1 evidence: the unchanged 12 public-entry-point cases passed in the admitted
canonical, preserving source products, permissions, bytes, caller selection and
retained/fresh reader behavior. T-1315 still owns the documented startup diagnostic.
A2 evidence: the admitted unfiltered canonical passed on `5b211dc`; validation
of the subsequent `dc76663` integration is not verified because of the T-1355 gate.

gap: T-1355 needs an operator remedy and authoritative current-main hub green;
then T-1302 needs any required admitted canonical validation before resubmission.
gap: T-1315 must implement the already assigned startup diagnostic and update only
the invalid-present-FTS timing assertions, preserving the dated report and all
source/read-only/isolation assertions (lead #2902).
