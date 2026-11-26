# Selected price/source round-trip audit (T-1309)

Observed revision: `e1669c222d1cb3cface946cd9547222e97bc8d22`; production baseline: `e34b26438f4332638a120a73b070df3d977b3173`. Runtime: Python 3.15.0 on macOS-26.6.2-arm64-arm-64bit-Mach-O. Fixture SHA-256: `33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678`.

Scope: bounded fixture and explicitly synthetic regression coverage for F1/F3/F4, AC-5/AC-7. No full-catalogue quality, latency, live-market price or genuine website coverage claim. Only the dedicated new test and this report changed. Known export rounding1195 and suggestion UI currency1205 were excluded; these cases exercise different combinations and retain those fixes.

## Independently stated expectations

For each synthetic case, request `Synthetic Nimbus на 2 года`: select `selected-foreign` with 24-month evidence, never the discounted 12-month RUR sibling. Exact selected amount, currency, URL, oldprice, parameters and raw optional values must survive model JSON, load_products, rank.search, HTTP /search and export assembly. HTML must show the exact selected amount/currency and link, or the unknown-price wording. No currency conversion occurs. Unknown price stays null; positive oldprice alone supplies no discount. The CHF oldprice control alone yields a feed discount with the original catalogue date. All selection requests return 200 and duration_months=match. The printed JSON below is the complete relevant selection/source-value projection; unrelated ranking scores and explanations are omitted. Tests compare full HTTP and assembled export responses, not just this projection.

Six novel synthetic combinations: 1.25e-7 USD; 1234567890123.125 EUR; largest finite binary float USD; smallest positive subnormal JPY; null EUR with oldprice 731.125; 731.125 CHF with oldprice 733.625. Each competes with the same 12-month discounted RUR sibling. The model family aggregate is computed from known amounts; it is not displayed as a selected price or used for a cross-currency claim.

Genuine witnesses are independently read from committed XML: MDaemon SKU 477649, 24 months/9 users, price 88380 RUR; TeamViewer SKU 61065, raw price/oldprice 0.00, unavailable, normalized price null. Full unmodified family rows are retained. XML parameter lists, raw fields and source URL remain intact; no synthetic catalogue edits are applied to these witnesses.

Rejection controls alter only saved selected-price JSON: false, string 731.125, signed zero -0.0, -0.125 and Infinity. load_products must reject each with ValueError. The real export CLI must exit 2, emit a price-validation error without traceback, preserve existing HTML, and leave source JSON unchanged. Infinity is intentionally malformed JSON numeric input accepted by the stdlib decoder, not a valid catalogue price.

Evidence availability controls use fully bound synthetic commercial conditions. At identical 731.125/733.625 amounts, USD-to-USD permits exactly one comparison badge with delta 2.5 USD; changing only competitor currency to RUR makes comparison evidence unavailable and yields no badge. This is a suppression case, not a rejected catalogue or conversion claim. Caller objects and observation rows remain unchanged.

## Captured relevant outputs

### micro-usd

```json
{
  "case": "micro-usd",
  "http_status": 200,
  "selected_sku": "selected-foreign",
  "price": 1.25e-07,
  "url": "https://example.invalid/A%2Fb?x=1&x=2#selected",
  "constraint_status": {
    "duration_months": "match"
  },
  "selected_variant": {
    "sku": "selected-foreign",
    "name": "Synthetic Nimbus 24 месяца",
    "url": "https://example.invalid/A%2Fb?x=1&x=2#selected",
    "price": 1.25e-07,
    "oldprice": null,
    "currency": "USD",
    "available": true,
    "params": [
      {
        "name": "Срок действия",
        "value": "24 мес.",
        "unit": null
      }
    ],
    "picture": null,
    "vendor_code": null,
    "description": "",
    "raw_fields": {
      "synthetic": true,
      "source_price": "1.25e-07",
      "optional": {
        "missing_price": null,
        "observed_zero": "0.00"
      }
    }
  },
  "badges": [],
  "selection_http_status": 200,
  "selection_response": {
    "product_key": "group:audit-synthetic",
    "sku": "selected-foreign",
    "badges": [],
    "query": "Synthetic Nimbus на 2 года",
    "constraint_status": {
      "duration_months": "match"
    }
  },
  "html_price": "0.000000125 USD",
  "catalog_dates": [
    "2026-11-25 14:12"
  ]
}
```

### large-eur

```json
{
  "case": "large-eur",
  "http_status": 200,
  "selected_sku": "selected-foreign",
  "price": 1234567890123.125,
  "url": "https://example.invalid/A%2Fb?x=1&x=2#selected",
  "constraint_status": {
    "duration_months": "match"
  },
  "selected_variant": {
    "sku": "selected-foreign",
    "name": "Synthetic Nimbus 24 месяца",
    "url": "https://example.invalid/A%2Fb?x=1&x=2#selected",
    "price": 1234567890123.125,
    "oldprice": null,
    "currency": "EUR",
    "available": true,
    "params": [
      {
        "name": "Срок действия",
        "value": "24 мес.",
        "unit": null
      }
    ],
    "picture": null,
    "vendor_code": null,
    "description": "",
    "raw_fields": {
      "synthetic": true,
      "source_price": "1234567890123.125",
      "optional": {
        "missing_price": null,
        "observed_zero": "0.00"
      }
    }
  },
  "badges": [],
  "selection_http_status": 200,
  "selection_response": {
    "product_key": "group:audit-synthetic",
    "sku": "selected-foreign",
    "badges": [],
    "query": "Synthetic Nimbus на 2 года",
    "constraint_status": {
      "duration_months": "match"
    }
  },
  "html_price": "1234567890123.125 EUR",
  "catalog_dates": [
    "2026-11-25 14:12"
  ]
}
```

### max-usd

```json
{
  "case": "max-usd",
  "http_status": 200,
  "selected_sku": "selected-foreign",
  "price": 1.7976931348623157e+308,
  "url": "https://example.invalid/A%2Fb?x=1&x=2#selected",
  "constraint_status": {
    "duration_months": "match"
  },
  "selected_variant": {
    "sku": "selected-foreign",
    "name": "Synthetic Nimbus 24 месяца",
    "url": "https://example.invalid/A%2Fb?x=1&x=2#selected",
    "price": 1.7976931348623157e+308,
    "oldprice": null,
    "currency": "USD",
    "available": true,
    "params": [
      {
        "name": "Срок действия",
        "value": "24 мес.",
        "unit": null
      }
    ],
    "picture": null,
    "vendor_code": null,
    "description": "",
    "raw_fields": {
      "synthetic": true,
      "source_price": "1.7976931348623157e+308",
      "optional": {
        "missing_price": null,
        "observed_zero": "0.00"
      }
    }
  },
  "badges": [],
  "selection_http_status": 200,
  "selection_response": {
    "product_key": "group:audit-synthetic",
    "sku": "selected-foreign",
    "badges": [],
    "query": "Synthetic Nimbus на 2 года",
    "constraint_status": {
      "duration_months": "match"
    }
  },
  "html_price": "179769313486231570000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000 USD",
  "catalog_dates": [
    "2026-11-25 14:12"
  ]
}
```

### subnormal-jpy

```json
{
  "case": "subnormal-jpy",
  "http_status": 200,
  "selected_sku": "selected-foreign",
  "price": 5e-324,
  "url": "https://example.invalid/A%2Fb?x=1&x=2#selected",
  "constraint_status": {
    "duration_months": "match"
  },
  "selected_variant": {
    "sku": "selected-foreign",
    "name": "Synthetic Nimbus 24 месяца",
    "url": "https://example.invalid/A%2Fb?x=1&x=2#selected",
    "price": 5e-324,
    "oldprice": null,
    "currency": "JPY",
    "available": true,
    "params": [
      {
        "name": "Срок действия",
        "value": "24 мес.",
        "unit": null
      }
    ],
    "picture": null,
    "vendor_code": null,
    "description": "",
    "raw_fields": {
      "synthetic": true,
      "source_price": "5e-324",
      "optional": {
        "missing_price": null,
        "observed_zero": "0.00"
      }
    }
  },
  "badges": [],
  "selection_http_status": 200,
  "selection_response": {
    "product_key": "group:audit-synthetic",
    "sku": "selected-foreign",
    "badges": [],
    "query": "Synthetic Nimbus на 2 года",
    "constraint_status": {
      "duration_months": "match"
    }
  },
  "html_price": "0.000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000005 JPY",
  "catalog_dates": [
    "2026-11-25 14:12"
  ]
}
```

### unknown-eur-oldprice

```json
{
  "case": "unknown-eur-oldprice",
  "http_status": 200,
  "selected_sku": "selected-foreign",
  "price": null,
  "url": "https://example.invalid/A%2Fb?x=1&x=2#selected",
  "constraint_status": {
    "duration_months": "match"
  },
  "selected_variant": {
    "sku": "selected-foreign",
    "name": "Synthetic Nimbus 24 месяца",
    "url": "https://example.invalid/A%2Fb?x=1&x=2#selected",
    "price": null,
    "oldprice": 731.125,
    "currency": "EUR",
    "available": true,
    "params": [
      {
        "name": "Срок действия",
        "value": "24 мес.",
        "unit": null
      }
    ],
    "picture": null,
    "vendor_code": null,
    "description": "",
    "raw_fields": {
      "synthetic": true,
      "source_price": "None",
      "optional": {
        "missing_price": null,
        "observed_zero": "0.00"
      }
    }
  },
  "badges": [],
  "selection_http_status": 200,
  "selection_response": {
    "product_key": "group:audit-synthetic",
    "sku": "selected-foreign",
    "badges": [],
    "query": "Synthetic Nimbus на 2 года",
    "constraint_status": {
      "duration_months": "match"
    }
  },
  "html_price": "Цена по запросу",
  "catalog_dates": [
    "2026-11-25 14:12"
  ]
}
```

### fraction-chf-discount

```json
{
  "case": "fraction-chf-discount",
  "http_status": 200,
  "selected_sku": "selected-foreign",
  "price": 731.125,
  "url": "https://example.invalid/A%2Fb?x=1&x=2#selected",
  "constraint_status": {
    "duration_months": "match"
  },
  "selected_variant": {
    "sku": "selected-foreign",
    "name": "Synthetic Nimbus 24 месяца",
    "url": "https://example.invalid/A%2Fb?x=1&x=2#selected",
    "price": 731.125,
    "oldprice": 733.625,
    "currency": "CHF",
    "available": true,
    "params": [
      {
        "name": "Срок действия",
        "value": "24 мес.",
        "unit": null
      }
    ],
    "picture": null,
    "vendor_code": null,
    "description": "",
    "raw_fields": {
      "synthetic": true,
      "source_price": "731.125",
      "optional": {
        "missing_price": null,
        "observed_zero": "0.00"
      }
    }
  },
  "badges": [
    {
      "label": "Акция",
      "source": "https://example.invalid/A%2Fb?x=1&x=2#selected",
      "date": "2026-11-25",
      "conditions": {
        "sku": "selected-foreign",
        "price": 731.125,
        "oldprice": 733.625
      },
      "evidence_status": "feed"
    }
  ],
  "selection_http_status": 200,
  "selection_response": {
    "product_key": "group:audit-synthetic",
    "sku": "selected-foreign",
    "badges": [
      {
        "label": "Акция",
        "source": "https://example.invalid/A%2Fb?x=1&x=2#selected",
        "date": "2026-11-25",
        "conditions": {
          "sku": "selected-foreign",
          "price": 731.125,
          "oldprice": 733.625
        },
        "evidence_status": "feed",
        "sku": "selected-foreign"
      }
    ],
    "query": "Synthetic Nimbus на 2 года",
    "constraint_status": {
      "duration_months": "match"
    }
  },
  "html_price": "731.125 CHF",
  "catalog_dates": [
    "2026-11-25 14:12"
  ]
}
```

### Genuine 477649

```json
{
  "query": "mdaemon на 2 года на 9 пользователей",
  "http_status": 200,
  "product_key": "group:394683",
  "selected_sku": "477649",
  "price": 88380.0,
  "url": "https://store.softline.ru/alt-n-technologies-ltd/-477649/",
  "constraint_status": {
    "duration_months": "match",
    "users": "match"
  },
  "selected_variant": {
    "sku": "477649",
    "name": "MDaemon Technologies, Ltd. MDaemon (лицензия на 2 года), 9 пользователей",
    "url": "https://store.softline.ru/alt-n-technologies-ltd/-477649/",
    "price": 88380.0,
    "oldprice": null,
    "currency": "RUR",
    "available": true,
    "params": [
      {
        "name": "Срок действия",
        "value": "24 мес.",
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
        "name": "К-во пользователей до",
        "value": "9",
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
    "picture": "https://img.softline.com/mcf/1a5801b6a255a897dbeffa1665d7720f/cad13659fe2bbcad1902/scale-dec-168x168.png",
    "vendor_code": null,
    "description": "Срок действия: 24 мес. • Платформа: Windows • Тип лицензии: полная версия • К-во пользователей: 9 • Минимальная покупка: от 1 шт.",
    "raw_fields": {
      "attributes": {
        "id": "477649",
        "group_id": "394683",
        "available": "true"
      },
      "fields": {
        "name": [
          "MDaemon Technologies, Ltd. MDaemon (лицензия на 2 года), 9 пользователей"
        ],
        "vendor": [
          "MDaemon Technologies, Ltd."
        ],
        "vendorUrl": [
          "https://store.softline.ru/alt-n-technologies-ltd/"
        ],
        "url": [
          "https://store.softline.ru/alt-n-technologies-ltd/-477649/"
        ],
        "price": [
          "88380"
        ],
        "currencyId": [
          "RUR"
        ],
        "categoryId": [
          "1267"
        ],
        "picture": [
          "https://img.softline.com/mcf/1a5801b6a255a897dbeffa1665d7720f/cad13659fe2bbcad1902/scale-dec-168x168.png"
        ],
        "delivery": [
          "false"
        ],
        "pickup": [
          "false"
        ],
        "description": [
          "Срок действия: 24 мес. • Платформа: Windows • Тип лицензии: полная версия • К-во пользователей: 9 • Минимальная покупка: от 1 шт."
        ],
        "group_id": [
          "394683"
        ]
      }
    }
  },
  "badges": [],
  "selection_http_status": 200,
  "selection_response": {
    "product_key": "group:394683",
    "sku": "477649",
    "badges": [],
    "query": "mdaemon на 2 года на 9 пользователей",
    "constraint_status": {
      "duration_months": "match",
      "users": "match"
    }
  },
  "html_price": "88380 RUR",
  "catalog_dates": [
    "2026-11-25 14:12"
  ]
}
```

### Genuine 61065

```json
{
  "query": "TeamViewer",
  "http_status": 200,
  "product_key": "group:61968",
  "selected_sku": "61065",
  "price": null,
  "url": "https://store.softline.ru/teamviewer/-61065/",
  "constraint_status": {},
  "selected_variant": {
    "sku": "61065",
    "name": "TeamViewer GmbH TeamViewer (лицензия с полным пакетом бухгалтерских документов), Business 11",
    "url": "https://store.softline.ru/teamviewer/-61065/",
    "price": null,
    "oldprice": null,
    "currency": "RUR",
    "available": false,
    "params": [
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
    "picture": "https://img.softline.com/mcf/f130fbdae12f0908b7fe4003e777542e/b11cf5d31db46b11d402/scale-dec-168x168.png",
    "vendor_code": null,
    "description": "Минимальная покупка: от 1 шт.",
    "raw_fields": {
      "attributes": {
        "id": "61065",
        "group_id": "61968",
        "available": "false"
      },
      "fields": {
        "name": [
          "TeamViewer GmbH TeamViewer (лицензия с полным пакетом бухгалтерских документов), Business 11"
        ],
        "vendor": [
          "TeamViewer GmbH"
        ],
        "vendorUrl": [
          "https://store.softline.ru/teamviewer/"
        ],
        "url": [
          "https://store.softline.ru/teamviewer/-61065/"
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
          "327030"
        ],
        "picture": [
          "https://img.softline.com/mcf/f130fbdae12f0908b7fe4003e777542e/b11cf5d31db46b11d402/scale-dec-168x168.png"
        ],
        "delivery": [
          "false"
        ],
        "pickup": [
          "false"
        ],
        "description": [
          "Минимальная покупка: от 1 шт."
        ],
        "group_id": [
          "61968"
        ]
      }
    }
  },
  "badges": [],
  "selection_http_status": 200,
  "selection_response": {
    "product_key": "group:61968",
    "sku": "61065",
    "badges": [],
    "query": "TeamViewer",
    "constraint_status": {}
  },
  "html_price": "Цена по запросу",
  "catalog_dates": [
    "2026-11-25 14:12"
  ]
}
```

## Commands and verification

- `uv run --offline --no-sync pytest -q tests/test_audit_price_roundtrip.py`: 15 passed, 1 existing Starlette/httpx deprecation warning, 2.26 seconds on the initial test tree; final e1669c2 tree rerun: 15 passed, 1 warning, 1.64 seconds.
- `uv run --offline --no-sync ruff check tests/test_audit_price_roundtrip.py`: all checks passed.
- `git fetch origin main` then `git merge origin/main --no-edit`: already up to date at baseline e34b264.
- Evidence capture: `uv run --offline --no-sync python -c` using runpy on the dedicated test module and its exercise helper to capture each full relevant selected variant, selection response and rendered amount, as printed above. All boundary assertions passed again at the observed revision.
- Initial canonical unfiltered `bash scripts/check.sh` reached approximately 30% (including all 15 new tests) without a reported failure; the runner restarted before an exit status was observed. This interrupted run is not counted as a pass.
- Restarted canonical `bash scripts/check.sh` at report commit 02624cf with a local log/exit marker; neither file transferred to the next runner workspace. No exit was recoverable, so this run also is not counted as a pass.
- On resumption, fetched and merged `origin/main` at `955b45e63fa8896894d4091d3faa5596225176c8`, producing integrated revision `f04a02c14d6d420d88b8fabbb598cacf446e4993`. Python remains 3.15.0. An independent `uv run --offline --no-sync python -c` replay through the test module's public-boundary helper compared all eight captured selection/source projections above with this integrated tree: all matched exactly, and the fixture SHA-256 remained unchanged.
- Fresh unfiltered canonical `bash scripts/check.sh` on integrated f04a02c completed successfully: Ruff `All checks passed!`; `4595 passed, 1 warning in 677.90s (0:11:17)`; shell exit **0**. The warning is the existing Starlette/httpx deprecation. All 15 dedicated audit tests passed within this run. Local log and exit marker are `.pytest_cache/price-audit-check.{log,exit}`; the only subsequent changes are report text. No checks were filtered, weakened or disabled.

No new production defect observed in the asserted cases. No shared wiring, production repair, frozen label change, evidence overwrite, network fetch or listening server was used.

## Complete altered-input error outputs

Observed at e1669c2 via load_products and the real python -m search.export_session subprocess. No output was written and no input was changed.

```json
[
  {
    "altered_json_token": "false",
    "load_products_exception": "ValueError: price must be a finite positive number or None",
    "export_exit": 2,
    "stdout": "",
    "stderr": "export_session: price must be a finite positive number or None\n",
    "input_unchanged": true,
    "html_after": "previous observation"
  },
  {
    "altered_json_token": "\"731.125\"",
    "load_products_exception": "ValueError: price must be a finite positive number or None",
    "export_exit": 2,
    "stdout": "",
    "stderr": "export_session: price must be a finite positive number or None\n",
    "input_unchanged": true,
    "html_after": "previous observation"
  },
  {
    "altered_json_token": "-0.0",
    "load_products_exception": "ValueError: price must be a finite positive number or None",
    "export_exit": 2,
    "stdout": "",
    "stderr": "export_session: price must be a finite positive number or None\n",
    "input_unchanged": true,
    "html_after": "previous observation"
  },
  {
    "altered_json_token": "-0.125",
    "load_products_exception": "ValueError: price must be a finite positive number or None",
    "export_exit": 2,
    "stdout": "",
    "stderr": "export_session: price must be a finite positive number or None\n",
    "input_unchanged": true,
    "html_after": "previous observation"
  },
  {
    "altered_json_token": "Infinity",
    "load_products_exception": "ValueError: price must be a finite positive number or None",
    "export_exit": 2,
    "stdout": "",
    "stderr": "export_session: price must be a finite positive number or None\n",
    "input_unchanged": true,
    "html_after": "previous observation"
  }
]
```

## Complete comparison-gate outputs

Synthetic observations at the fixed clock 2026-11-26T12:00:00+00:00. All source conditions are synthetic; these are no market claims. The test callable was run with a recording wrapper forwarding unchanged arguments to the real badges_for_variant entry point. Both positive and altered-currency assertions passed.

```json
[
  {
    "currency": "USD",
    "complete_badge_output": [
      {
        "label": "На 26.11.2026 дешевле предложения Synthetic competitor на 2.5 USD",
        "source": "https://example.invalid/competitor",
        "date": "2026-11-26T12:00:00+00:00",
        "store": "Synthetic competitor",
        "delta": 2.5,
        "conditions": {
          "product_key": "group:synthetic-usd",
          "sku": "synthetic-usd",
          "store": "Synthetic competitor",
          "source_url": "https://example.invalid/competitor",
          "checked_at": "2026-11-26T12:00:00+00:00",
          "own_offer": {
            "duration_months": 24,
            "devices": 7,
            "users": 9,
            "tax": "VAT included",
            "availability": "in_stock",
            "conditions": {
              "license_type": "new",
              "customer": "business",
              "tax": "VAT included",
              "delivery": "digital",
              "region": "RU",
              "membership": "public",
              "quantity": "one",
              "combinability": "standalone"
            },
            "article": "SYN-USD",
            "currency": "USD",
            "price": 731.125
          },
          "competitor_offer": {
            "duration_months": 24,
            "devices": 7,
            "users": 9,
            "tax": "VAT included",
            "availability": "in_stock",
            "conditions": {
              "license_type": "new",
              "customer": "business",
              "tax": "VAT included",
              "delivery": "digital",
              "region": "RU",
              "membership": "public",
              "quantity": "one",
              "combinability": "standalone"
            },
            "article": "SYN-USD",
            "currency": "USD",
            "price": 733.625
          }
        },
        "evidence_status": "dated_comparison"
      }
    ]
  },
  {
    "currency": "RUR",
    "complete_badge_output": []
  }
]
```
