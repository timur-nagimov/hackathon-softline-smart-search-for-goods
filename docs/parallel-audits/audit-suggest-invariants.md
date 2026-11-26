# T-1311 suggestion invariance audit

Observed 2026-11-26 at revision `e3fd74550a46910c64dc492eaae0dc4abcea10f7`; merged main
`4b88025` after a runner restart. Python 3.15.0,
macOS-26.6.2-arm64-arm-64bit-Mach-O. The payload capture below is from this exact revision.
The earlier capture at `e859d76a7b18d920e60e935178915704142d06b9` (production base
`e34b26438f4332638a120a73b070df3d977b3173`) has identical relevant outputs; only
revision and temporary unavailable-directory path differ. Before the restarted
canonical check, `git fetch origin main` and `git merge origin/main` completed successfully.
The first canonical process was lost during the restart without exit evidence;
its partial output is not treated as a passing check.

No new product defect was observed in this bounded audit. These controls verify
SPEC F5/AC-8 suggestion correctness and AC-13 reproducibility on the committed
fixture and explicitly synthetic rows. They do not certify full-catalogue quality
or p95 <50 ms, supersede T-1269 measurements, or supply genuine website evidence.
No network retrieval, production change, shared wiring, frozen-label change or
lasting server was involved.

## Inputs and independent expectations

The tests call `search.suggest.suggest` and FastAPI `GET /suggest` through
TestClient. Expected product keys and the required version are literal assertions,
not computed by the normalizer, resolver or variant selector. The source oracle
checks each returned name and the combined price/URL/picture against one active
source variant, so mixing fields from different SKUs fails. Responses must have
all three groups; an expected absent identity requires all groups empty.

| Novel input/control | Expected behavior | Observed |
| --- | --- | --- |
| Synthetic `й` | One synthetic model, own unconstrained SKU fields | Pass; 3 RUB, A/7.26 |
| Synthetic `и\u0306ота е\u0308` | Decomposed й/ё prefix retains model | Pass; same complete response as first letter |
| Synthetic `и\u0306ота е\u0308ж 7,25` | Decimal comma version selects 7.25, despite cheaper 7.26 | Pass; 29 RUB, A/7.25 |
| Synthetic `ЙОТА ЁЖ7.25` | Case and joined model/version retain exact release | Pass; 29 RUB, A/7.25 |
| Synthetic `йота ёж 7.2` | Do not expand explicit 7.2 to release 7.25 | All groups empty |
| Synthetic `йота ёж 7.99` | Missing release cannot reuse earlier exact response | All groups empty |
| Synthetic `йота ёж 7.25 Extra` | Unknown identity suffix cannot be silently discarded | All groups empty |
| Synthetic combining marks `\u0306\u0308` alone | No meaningful prefix, no fabricated suggestion | All groups empty |
| Genuine `КРИПТО ПРО CSP5,0` | Only group:22268, selected SKU carries 5.0 | Pass; SKU 197894, 1850 RUB |
| Genuine `КриптоПро CSP 9,73` | Unsupported release stays absent across alternating snapshots | All groups empty |
| Genuine `ани` | Only group:306539, active-source fields | Pass; SKU 494431, 24586 RUB |
| Synthetic `аудит маяк` with directories one/two/one/two | Same alias follows current directory target/evidence | Only audit-yota/A then audit-other/B; scopes one/two preserved |
| HTTP decomposed exact release / unavailable 7.99 | Valid input gives 200 with appropriate result/absence | 200 / 200 |
| HTTP NUL / 1001 Cyrillic characters | API validation rejects input independently of evidence absence | 422 / 422 |
| Missing knowledge directory | Raise unavailable-evidence error rather than claim observed empty result | FileNotFoundError |

The JSON below contains complete outputs and selected genuine source SKU
names, URLs, prices, parameters and raw fields. The genuine rows remain
unchanged. SKU 197894 is an update licence; SKU 494431 is an additional-device
bundle. These observations test field provenance and snapshot invariance, not
whether an unconstrained suggestion is a complete first purchase. Prices are
fixture observations, not current online offers. All example.test rows and
knowledge are synthetic controls only. A product display name is retained;
an unconstrained prefix may select its cheapest available release, while an
explicit 7.25 query must select the 7.25 SKU.

## Cache, mutation and error controls

- Independently parse the same genuine XML twice, including distinct nested Variant
  objects; alternate short/exact/unknown queries and compare complete responses.
  Both independently loaded inputs remain deep-equal to their pre-call values.
- Alternate two knowledge directories with different targets and evidence for the
  same alias. Mutate a returned nested source scope, price, URL, query source list
  and category name. The next complete response equals the untouched baseline;
  both catalogue inputs and knowledge file bytes remain unchanged.
- Issue seven replacement catalogue snapshots with the same product key and
  different SKU URLs. Public calls retain at most four vocabularies; weak references
  prove the first three source Product objects are released. Reconstructing the
  evicted first snapshot reproduces its complete earlier payload, and a retained
  response still carries the seventh snapshot's URL.
- Issue 260 distinct unknown decimal queries, interleaving first-letter and exact
  release requests. The per-snapshot resolution cache retains 256 entries, evicts
  the first unknown request and correctly recomputes it; exact 7.25 still returns
  29 RUB. These are observed implementation retention limits, not new public API
  guarantees. Private state is inspected only for retention bounds after real
  public calls; returned behavior is checked against sources.
- Four deliberately corrupted response copies (key, price, URL, picture) each cause
  the independent source oracle to raise AssertionError. HTTP controls distinguish
  rejected input from valid absent results; a nonexistent knowledge directory
  raises FileNotFoundError. No xfail, skip or disabled assertion is used.

## Reproduction and validation

```sh
uv run --offline --no-sync pytest -q tests/test_audit_suggest_invariants.py
PYTHONHASHSEED=0 uv run --offline --no-sync python tests/test_audit_suggest_invariants.py
bash scripts/check.sh
```

The one-shot command checks its literal expected keys/statuses before printing
the full JSON; it initially exited 0 in 0.870 s and exited 0 again after the merge.
This duration is command runtime, not
suggestion latency evidence. The focused test run initially passed 17 tests in
6.03 s. Final focused and unfiltered canonical results are recorded below.

SHA-256 at capture:

- fixture: `33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678`
- production suggest.py: `c82f755dce80659db8440a454c0986cf654daa7edc6c87aebaf013f41511dbf7`
- dedicated test: `bce84e3197dd909d4008421e306efbb68c1c68c740668bb436810c7f5636dd49`

Validation results: **passed**. Unfiltered `bash scripts/check.sh` exited 0:
Ruff reported `All checks passed!`; pytest reported **4,597 passed, 1 warning
in 861.64 s (0:14:21)**. The full command took 875.480 s. Its start revision was
`b62aedd8243f25212c6d1023929a84ef18b8d173`; subsequent audit commits only update
this report. No tests were filtered, weakened, skipped or disabled by this audit.

### Verification after the second runner restart

On 2026-11-26, merged current main `955b45e63fa8896894d4091d3faa5596225176c8`
into audit revision `b62aedd8243f25212c6d1023929a84ef18b8d173`. This runner uses
Python 3.14.7 on macOS-26.3.1-arm64-arm-64bit-Mach-O. Its environment initially
lacked pytest; `uv sync --frozen --offline` restored the committed dependencies.
The earlier canonical process and its local log were unavailable, so neither
interrupted run is claimed as passing.

At this revision, the focused command above exited 0: **17 passed in 3.32 s**.
The one-shot command also exited 0. Parsed its complete JSON and compared every
source row, response, expected key, HTTP status and error type against the preserved
capture below: all equal, excluding only revision/Python/platform metadata and
the temporary missing-directory error path. The original capture remains intact;
this comparison does not reconstruct or replace historical evidence. The fresh
unfiltered canonical run collected and passed all 4,597 tests, including the
17 dedicated audit cases. A Starlette TestClient deprecation warning is present
on this runtime. The run's full log and exit/runtime record were saved locally as
`.agflow/run/T-1311-check.log` and `.agflow/run/T-1311-check-status.json`.

## Complete captured outputs

```json
{
  "revision": "e3fd74550a46910c64dc492eaae0dc4abcea10f7",
  "python": "3.15.0",
  "platform": "macOS-26.6.2-arm64-arm-64bit-Mach-O",
  "synthetic_sources": [
    {
      "product_key": "group:audit-yota",
      "name": "Йота Ёж 7.25",
      "vendor": "",
      "vendor_url": null,
      "category_ids": [
        "synthetic:model"
      ],
      "category_path": [
        "Synthetic models"
      ],
      "product_type": "софт",
      "variants": [
        {
          "sku": "synthetic:A:7.25",
          "name": "Йота Ёж 7.25",
          "url": "https://example.test/A/7.25",
          "price": 29,
          "oldprice": null,
          "currency": "RUR",
          "available": true,
          "params": [
            {
              "name": "Версия",
              "value": "7.25",
              "unit": null
            }
          ],
          "picture": null,
          "vendor_code": null,
          "description": "",
          "raw_fields": {}
        },
        {
          "sku": "synthetic:A:7.26",
          "name": "Йота Ёж 7.26",
          "url": "https://example.test/A/7.26",
          "price": 3,
          "oldprice": null,
          "currency": "RUR",
          "available": true,
          "params": [
            {
              "name": "Версия",
              "value": "7.26",
              "unit": null
            }
          ],
          "picture": null,
          "vendor_code": null,
          "description": "",
          "raw_fields": {}
        }
      ],
      "min_price": null,
      "available": false,
      "picture": "https://example.test/A/fallback.png",
      "description": "",
      "raw_fields": {}
    },
    {
      "product_key": "group:audit-other",
      "name": "Йота Ёж 7.25",
      "vendor": "",
      "vendor_url": null,
      "category_ids": [
        "synthetic:model"
      ],
      "category_path": [
        "Synthetic models"
      ],
      "product_type": "софт",
      "variants": [
        {
          "sku": "synthetic:B:7.25",
          "name": "Йота Ёж 7.25",
          "url": "https://example.test/B/7.25",
          "price": 29,
          "oldprice": null,
          "currency": "RUR",
          "available": true,
          "params": [
            {
              "name": "Версия",
              "value": "7.25",
              "unit": null
            }
          ],
          "picture": null,
          "vendor_code": null,
          "description": "",
          "raw_fields": {}
        },
        {
          "sku": "synthetic:B:7.26",
          "name": "Йота Ёж 7.26",
          "url": "https://example.test/B/7.26",
          "price": 3,
          "oldprice": null,
          "currency": "RUR",
          "available": true,
          "params": [
            {
              "name": "Версия",
              "value": "7.26",
              "unit": null
            }
          ],
          "picture": null,
          "vendor_code": null,
          "description": "",
          "raw_fields": {}
        }
      ],
      "min_price": null,
      "available": false,
      "picture": "https://example.test/B/fallback.png",
      "description": "",
      "raw_fields": {}
    }
  ],
  "model_observations": [
    {
      "query": "й",
      "expected_keys": [
        "group:audit-yota"
      ],
      "actual": {
        "queries": [
          {
            "query": "Йота Ёж 7.25",
            "explanation": "Совпадение префикса",
            "mechanism": "exact",
            "sources": []
          }
        ],
        "categories": [
          {
            "category_id": "synthetic:model",
            "name": "Synthetic models"
          }
        ],
        "products": [
          {
            "product_key": "group:audit-yota",
            "name": "Йота Ёж 7.25",
            "price": 3,
            "price_label": "3 ₽",
            "url": "https://example.test/A/7.26",
            "picture": "https://example.test/A/fallback.png",
            "explanation": "Совпадение префикса",
            "mechanism": "exact",
            "sources": []
          }
        ]
      }
    },
    {
      "query": "йота ё",
      "expected_keys": [
        "group:audit-yota"
      ],
      "actual": {
        "queries": [
          {
            "query": "Йота Ёж 7.25",
            "explanation": "Совпадение префикса",
            "mechanism": "exact",
            "sources": []
          }
        ],
        "categories": [
          {
            "category_id": "synthetic:model",
            "name": "Synthetic models"
          }
        ],
        "products": [
          {
            "product_key": "group:audit-yota",
            "name": "Йота Ёж 7.25",
            "price": 3,
            "price_label": "3 ₽",
            "url": "https://example.test/A/7.26",
            "picture": "https://example.test/A/fallback.png",
            "explanation": "Совпадение префикса",
            "mechanism": "exact",
            "sources": []
          }
        ]
      }
    },
    {
      "query": "йота ёж 7,25",
      "expected_keys": [
        "group:audit-yota"
      ],
      "actual": {
        "queries": [
          {
            "query": "Йота Ёж 7.25",
            "explanation": "Совпадение префикса",
            "mechanism": "exact",
            "sources": []
          }
        ],
        "categories": [
          {
            "category_id": "synthetic:model",
            "name": "Synthetic models"
          }
        ],
        "products": [
          {
            "product_key": "group:audit-yota",
            "name": "Йота Ёж 7.25",
            "price": 29,
            "price_label": "29 ₽",
            "url": "https://example.test/A/7.25",
            "picture": "https://example.test/A/fallback.png",
            "explanation": "Совпадение префикса",
            "mechanism": "exact",
            "sources": []
          }
        ]
      }
    },
    {
      "query": "ЙОТА ЁЖ7.25",
      "expected_keys": [
        "group:audit-yota"
      ],
      "actual": {
        "queries": [
          {
            "query": "Йота Ёж 7.25",
            "explanation": "Совпадение префикса",
            "mechanism": "exact",
            "sources": []
          }
        ],
        "categories": [
          {
            "category_id": "synthetic:model",
            "name": "Synthetic models"
          }
        ],
        "products": [
          {
            "product_key": "group:audit-yota",
            "name": "Йота Ёж 7.25",
            "price": 29,
            "price_label": "29 ₽",
            "url": "https://example.test/A/7.25",
            "picture": "https://example.test/A/fallback.png",
            "explanation": "Совпадение префикса",
            "mechanism": "exact",
            "sources": []
          }
        ]
      }
    },
    {
      "query": "йота ёж 7.2",
      "expected_keys": [],
      "actual": {
        "queries": [],
        "categories": [],
        "products": []
      }
    },
    {
      "query": "йота ёж 7.99",
      "expected_keys": [],
      "actual": {
        "queries": [],
        "categories": [],
        "products": []
      }
    },
    {
      "query": "йота ёж 7.25 Extra",
      "expected_keys": [],
      "actual": {
        "queries": [],
        "categories": [],
        "products": []
      }
    },
    {
      "query": "̆̈",
      "expected_keys": [],
      "actual": {
        "queries": [],
        "categories": [],
        "products": []
      }
    }
  ],
  "genuine_fixture_observations": [
    {
      "query": "КРИПТО ПРО CSP5,0",
      "expected_keys": [
        "group:22268"
      ],
      "actual": {
        "queries": [
          {
            "query": "Программа КриптоПро CSP 5.0",
            "explanation": "Алиас",
            "mechanism": "alias",
            "sources": [
              {
                "source": "каталог",
                "date": "2026-11-26",
                "verified_by": "agent:A-1010",
                "relation": "alias",
                "from": "крипто про csp",
                "to": "group:22268",
                "scope": "Group mixes 4.0 and 5.0; preserve explicit version as mandatory SKU constraint.",
                "evidence_status": "catalog_documented",
                "note": "Supplied SPEC §1.2 and feed-profile §7; no independent full-feed verification."
              }
            ]
          }
        ],
        "categories": [
          {
            "category_id": "687",
            "name": "Программы для защиты информации"
          }
        ],
        "products": [
          {
            "product_key": "group:22268",
            "name": "Программа КриптоПро CSP 5.0",
            "price": 1850,
            "price_label": "1850 ₽",
            "url": "https://store.softline.ru/kripto-pro/-197894/",
            "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
            "explanation": "Алиас",
            "mechanism": "alias",
            "sources": [
              {
                "source": "каталог",
                "date": "2026-11-26",
                "verified_by": "agent:A-1010",
                "relation": "alias",
                "from": "крипто про csp",
                "to": "group:22268",
                "scope": "Group mixes 4.0 and 5.0; preserve explicit version as mandatory SKU constraint.",
                "evidence_status": "catalog_documented",
                "note": "Supplied SPEC §1.2 and feed-profile §7; no independent full-feed verification."
              }
            ]
          }
        ]
      },
      "selected_source_variants": [
        {
          "sku": "197894",
          "name": "КриптоПро CSP версии 5.0 (Номер ЕРРП: 4332), Лицензия на обновление СКЗИ КриптоПро CSP до версии 5.0 на одном рабочем",
          "url": "https://store.softline.ru/kripto-pro/-197894/",
          "price": 1850,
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
      ]
    },
    {
      "query": "КриптоПро CSP 9,73",
      "expected_keys": [],
      "actual": {
        "queries": [],
        "categories": [],
        "products": []
      },
      "selected_source_variants": []
    },
    {
      "query": "ани",
      "expected_keys": [
        "group:306539"
      ],
      "actual": {
        "queries": [
          {
            "query": "анидеск",
            "explanation": "Транслитерация",
            "mechanism": "translit",
            "sources": [
              {
                "source": "каталог",
                "date": "2026-11-26",
                "verified_by": "agent:A-1010",
                "relation": "alias",
                "from": "анидеск",
                "to": "group:306539",
                "scope": "Named entity only; preserve version, edition, OS, counts, term and renewal constraints.",
                "evidence_status": "proposed",
                "note": "Proposed interpretation; source supports entity identity, not observed query usage."
              }
            ]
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
            "price": 24586,
            "price_label": "24586 ₽",
            "url": "https://store.softline.ru/anydesk/-494431/",
            "picture": "https://img.softline.com/mcf/75a5d1ac864b50385bddd2b472392dfe/8d63d64ad59e78d64302/scale-dec-168x168.png",
            "explanation": "Транслитерация",
            "mechanism": "translit",
            "sources": [
              {
                "source": "каталог",
                "date": "2026-11-26",
                "verified_by": "agent:A-1010",
                "relation": "alias",
                "from": "анидеск",
                "to": "group:306539",
                "scope": "Named entity only; preserve version, edition, OS, counts, term and renewal constraints.",
                "evidence_status": "proposed",
                "note": "Proposed interpretation; source supports entity identity, not observed query usage."
              }
            ]
          }
        ]
      },
      "selected_source_variants": [
        {
          "sku": "494431",
          "name": "AnyDesk (лицензия), Standard Additional Managed Devices (bundle of 100)",
          "url": "https://store.softline.ru/anydesk/-494431/",
          "price": 24586,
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
          "description": "Платформа: Windows • Тип лицензии: полная версия • Минимальная покупка: от 1 шт.",
          "raw_fields": {
            "attributes": {
              "id": "494431",
              "group_id": "306539",
              "available": "true"
            },
            "fields": {
              "name": [
                "AnyDesk (лицензия), Standard Additional Managed Devices (bundle of 100)"
              ],
              "vendor": [
                "AnyDesk"
              ],
              "vendorUrl": [
                "https://store.softline.ru/anydesk/"
              ],
              "url": [
                "https://store.softline.ru/anydesk/-494431/"
              ],
              "price": [
                "24586"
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
                "Платформа: Windows • Тип лицензии: полная версия • Минимальная покупка: от 1 шт."
              ],
              "group_id": [
                "306539"
              ]
            }
          }
        }
      ]
    }
  ],
  "knowledge_path_observations": [
    {
      "directory_control": "one",
      "query": "аудит маяк",
      "expected_keys": [
        "group:audit-yota"
      ],
      "actual": {
        "queries": [
          {
            "query": "аудит маяк",
            "explanation": "Алиас",
            "mechanism": "alias",
            "sources": [
              {
                "source": "https://example.test/evidence",
                "date": "2026-11-26",
                "verified_by": "synthetic-test",
                "relation": "alias",
                "from": "аудит маяк",
                "to": "group:audit-yota",
                "scope": "Synthetic one",
                "evidence_status": "proposed",
                "note": "Synthetic control only"
              }
            ]
          }
        ],
        "categories": [
          {
            "category_id": "synthetic:model",
            "name": "Synthetic models"
          }
        ],
        "products": [
          {
            "product_key": "group:audit-yota",
            "name": "Йота Ёж 7.25",
            "price": 3,
            "price_label": "3 ₽",
            "url": "https://example.test/A/7.26",
            "picture": "https://example.test/A/fallback.png",
            "explanation": "Алиас",
            "mechanism": "alias",
            "sources": [
              {
                "source": "https://example.test/evidence",
                "date": "2026-11-26",
                "verified_by": "synthetic-test",
                "relation": "alias",
                "from": "аудит маяк",
                "to": "group:audit-yota",
                "scope": "Synthetic one",
                "evidence_status": "proposed",
                "note": "Synthetic control only"
              }
            ]
          }
        ]
      },
      "source_yaml": "entries:\n- direction: source_to_target\n  evidence_status: proposed\n  note: Synthetic control only\n  scope: Synthetic one\n  source: аудит маяк\n  source_url: https://example.test/evidence\n  target: group:audit-yota\n  type: alias\n  verified_by: synthetic-test\n  verified_on: '2026-11-26'\nschema_version: 1\n"
    },
    {
      "directory_control": "two",
      "query": "аудит маяк",
      "expected_keys": [
        "group:audit-other"
      ],
      "actual": {
        "queries": [
          {
            "query": "аудит маяк",
            "explanation": "Алиас",
            "mechanism": "alias",
            "sources": [
              {
                "source": "https://example.test/evidence",
                "date": "2026-11-26",
                "verified_by": "synthetic-test",
                "relation": "alias",
                "from": "аудит маяк",
                "to": "group:audit-other",
                "scope": "Synthetic two",
                "evidence_status": "proposed",
                "note": "Synthetic control only"
              }
            ]
          }
        ],
        "categories": [
          {
            "category_id": "synthetic:model",
            "name": "Synthetic models"
          }
        ],
        "products": [
          {
            "product_key": "group:audit-other",
            "name": "Йота Ёж 7.25",
            "price": 3,
            "price_label": "3 ₽",
            "url": "https://example.test/B/7.26",
            "picture": "https://example.test/B/fallback.png",
            "explanation": "Алиас",
            "mechanism": "alias",
            "sources": [
              {
                "source": "https://example.test/evidence",
                "date": "2026-11-26",
                "verified_by": "synthetic-test",
                "relation": "alias",
                "from": "аудит маяк",
                "to": "group:audit-other",
                "scope": "Synthetic two",
                "evidence_status": "proposed",
                "note": "Synthetic control only"
              }
            ]
          }
        ]
      },
      "source_yaml": "entries:\n- direction: source_to_target\n  evidence_status: proposed\n  note: Synthetic control only\n  scope: Synthetic two\n  source: аудит маяк\n  source_url: https://example.test/evidence\n  target: group:audit-other\n  type: alias\n  verified_by: synthetic-test\n  verified_on: '2026-11-26'\nschema_version: 1\n"
    }
  ],
  "http_observations": [
    {
      "query": "йота ёж 7,25",
      "expected_status": 200,
      "status": 200,
      "actual": {
        "queries": [
          {
            "query": "Йота Ёж 7.25",
            "explanation": "Совпадение префикса",
            "mechanism": "exact",
            "sources": []
          }
        ],
        "categories": [
          {
            "category_id": "synthetic:model",
            "name": "Synthetic models"
          }
        ],
        "products": [
          {
            "product_key": "group:audit-yota",
            "name": "Йота Ёж 7.25",
            "price": 29,
            "price_label": "29 ₽",
            "url": "https://example.test/A/7.25",
            "picture": "https://example.test/A/fallback.png",
            "explanation": "Совпадение префикса",
            "mechanism": "exact",
            "sources": []
          }
        ]
      }
    },
    {
      "query": "йота ёж 7.99",
      "expected_status": 200,
      "status": 200,
      "actual": {
        "queries": [],
        "categories": [],
        "products": []
      }
    },
    {
      "query": "йота\u0000ёж",
      "expected_status": 422,
      "status": 422,
      "actual": {
        "detail": [
          {
            "type": "string_pattern_mismatch",
            "loc": [
              "query",
              "q"
            ],
            "msg": "String should match pattern '^[^\\x00-\\x08\\x0b\\x0c\\x0e-\\x1f]*$'",
            "input": "йота\u0000ёж",
            "ctx": {
              "pattern": "^[^\\x00-\\x08\\x0b\\x0c\\x0e-\\x1f]*$"
            }
          }
        ]
      }
    },
    {
      "query": "ййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййй",
      "expected_status": 422,
      "status": 422,
      "actual": {
        "detail": [
          {
            "type": "string_too_long",
            "loc": [
              "query",
              "q"
            ],
            "msg": "String should have at most 1000 characters",
            "input": "ййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййййй",
            "ctx": {
              "max_length": 1000
            }
          }
        ]
      }
    }
  ],
  "unavailable_evidence": {
    "query": "йота",
    "expected": "FileNotFoundError",
    "actual_type": "FileNotFoundError",
    "detail": "/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1311-e2-a1/.agflow/run/tmp/tmpns19enrk/absent"
  }
}
```
