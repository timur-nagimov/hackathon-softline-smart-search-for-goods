# T-1300 public request value audit

This bounded audit covers SPEC F7 / AC-11 / AC-13 through FastAPI TestClient.
The application receives five complete, unchanged product families parsed from
the committed genuine fixture. It exercises the actual smart search, suggestions,
offline site replay and selected-SKU routes. It does not certify the full catalogue,
FTS, performance, genuine website coverage, or the separately assigned T-1253,
T-1233 and T-1291 work. No network acquisition or listening server is used.

Expected policy comes from `src/search/api.py::QueryText` and the selected-SKU
contract in `docs/architecture.md`: at most 1,000 Unicode code points; reject
U+0000–0008, U+000B/C and U+000E–001F; permit tab/LF/CR. Identifier lookup is exact
and confined to its product; a missing pair is 404. Missing required parameters
are 422. Optional q omitted differs from q empty. There is no new input limit.
Repeated scalar parameters use the final value in the pinned FastAPI stack;
this is observed transport behavior, not a new security or catalogue policy.
An invalid earlier duplicate is ignored; an invalid final duplicate is rejected.

Independent oracles include literal source SKU/URL/version checks, hand-written
complete selection/error responses, expected status/validation bodies, and equality
of complete public responses after changing only the raw query echo where required.
Error controls change the selected version, family, SKU, final duplicate or one
boundary code point. Corrupted response copies must fail the binding oracle.
Caller products, loaded snapshot, fixture and knowledge hashes must remain intact;
valid requests after rejected requests must equal their earlier complete responses.

Reproduce from a fresh checkout with installed locked dependencies:

```sh
uv run --offline --no-sync pytest -q tests/test_audit_request_values.py
T1300_RECORD_REPORT=1 uv run --offline --no-sync pytest -q tests/test_audit_request_values.py
bash scripts/check.sh
```

The second command regenerates this report. Each observation below states its
expected behavior before listing the full parsed HTTP output and exact ordered
parameters. Unicode/control characters are JSON escaped; no fields are elided.
Synthetic inputs are test controls, never catalogue or website observations.
The site-mode cases use an empty disposable cache: `unavailable_missing` describes
absent evidence and does not assert that the website returned zero results.

## Verification after runner restart

On 2026-11-26, the resumed audit checked clean revision
`26286f56840d84d858d96241e4048a024e4d827d`. Fetching and merging `origin/main`
(`4b8802592142202ccbb9726b068a3e3806ba2522`) reported already up to date.
The earlier observation revision below remains unchanged historical provenance.

`uv run --offline --no-sync pytest -q tests/test_audit_request_values.py`
exited 0: **152 passed in 9.40 seconds**, with one dependency deprecation warning.
A separate one-shot Python/TestClient replay parsed all 16 report JSON blocks,
verified every recorded source SHA-256 and both complete SKU witnesses, and
reissued all 15 observations with their original ordered parameters. Every status
and complete JSON body matched, including the full smart-search response.
No new failing input was found in this bounded audit.

The unfiltered `bash scripts/check.sh` exited **0**: ruff passed and **4,712 tests
passed in 458.78 seconds**, with the same dependency deprecation warning. This
includes the complete historical gzip evidence reconstruction test. Interrupted
runs from the prior attempt do not count as successful checks.

A final pre-submission fetch found `origin/main` at
`955b45e` (optical evidence documentation and tests). It was merged as
`807f7a40ca5bc49003d7d66efea5f8d507eba92a`, without changing application code.
The merged-tree `bash scripts/check.sh` exited **0**: ruff passed and **4,732 tests
passed in 609.81 seconds**, with one dependency deprecation warning. All 20 newly
added optical evidence tests passed. This was an unfiltered run with no skips,
weakened assertions or disabled checks.

The separate complete-response replay was also repeated on
`ea0a7408d342531fc2c146687fd5f28f00df6307` after this merge: all 15 statuses and
complete JSON bodies, every source hash and both source witnesses still matched.
Only additive verification notes changed after the observed revision; production
code, dedicated regressions and original observation blocks remained intact.

## Pinned runtime and source witnesses

```json
{
  "revision": "5275853af083092d8a359607aae0263ec3fd4e71",
  "observed_at": "2026-11-26T19:59:34.663546+00:00",
  "python": "3.15.0 (main, Oct  9 2026, 11:16:41) [Clang 21.0.0 (clang-2100.3.34.2)]",
  "platform": "macOS-26.6.2-arm64-arm-64bit-Mach-O",
  "packages": {
    "fastapi": "0.165.0",
    "starlette": "1.10.0",
    "pydantic": "2.14.4",
    "httpx": "0.28.1"
  },
  "elapsed_seconds": 1.611,
  "fixture_families": [
    "group:22268",
    "group:306539",
    "group:344604",
    "group:391338",
    "group:414853"
  ],
  "source_hashes": {
    "tests/fixtures/feed_sample.xml": "33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678",
    "knowledge/aliases.yaml": "9ccb3701532c0864ff9ec465b3b7dcc0a46d486f950a27012579b3e8ba11dfbf",
    "knowledge/intents.yaml": "0b3410e37848a08a01c09200bb1d0112a6c4139c608e0250115e0b5a4bfa6d92",
    "knowledge/prices.json": "37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570",
    "knowledge/promos.json": "37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570",
    "knowledge/relations.yaml": "470745eaa3bd94439ae566027aa0950e7a5b85cf423f587140c1c26828c715d3",
    "knowledge/sources.md": "895d7db3bc00e08b661c6cc455446cb7001088c444ec237c8627c2488beab17d"
  },
  "source_witnesses": [
    {
      "sku": "197894",
      "name": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 5.0 (\u041d\u043e\u043c\u0435\u0440 \u0415\u0420\u0420\u041f: 4332), \u041b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u043d\u0430 \u043e\u0431\u043d\u043e\u0432\u043b\u0435\u043d\u0438\u0435 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043e \u0432\u0435\u0440\u0441\u0438\u0438 5.0 \u043d\u0430 \u043e\u0434\u043d\u043e\u043c \u0440\u0430\u0431\u043e\u0447\u0435\u043c",
      "url": "https://store.softline.ru/kripto-pro/-197894/",
      "price": 1850.0,
      "oldprice": null,
      "currency": "RUR",
      "available": true,
      "params": [
        {
          "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
          "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
          "unit": null
        },
        {
          "name": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f",
          "value": "\u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f",
          "unit": null
        },
        {
          "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
          "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
          "unit": null
        },
        {
          "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
          "value": "\u041e\u0431\u043d\u043e\u0432\u043b\u0435\u043d\u0438\u0435",
          "unit": null
        },
        {
          "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
          "value": "\u0441\u043e\u0444\u0442",
          "unit": null
        },
        {
          "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
          "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
          "unit": null
        }
      ],
      "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
      "vendor_code": null,
      "description": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: \u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043e\u0431\u043d\u043e\u0432\u043b\u0435\u043d\u0438\u0435 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
      "raw_fields": {
        "attributes": {
          "id": "197894",
          "group_id": "22268",
          "available": "true"
        },
        "fields": {
          "name": [
            "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 5.0 (\u041d\u043e\u043c\u0435\u0440 \u0415\u0420\u0420\u041f: 4332), \u041b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u043d\u0430 \u043e\u0431\u043d\u043e\u0432\u043b\u0435\u043d\u0438\u0435 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043e \u0432\u0435\u0440\u0441\u0438\u0438 5.0 \u043d\u0430 \u043e\u0434\u043d\u043e\u043c \u0440\u0430\u0431\u043e\u0447\u0435\u043c"
          ],
          "vendor": [
            "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e"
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
            "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: \u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043e\u0431\u043d\u043e\u0432\u043b\u0435\u043d\u0438\u0435 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
          ],
          "group_id": [
            "22268"
          ]
        }
      }
    },
    {
      "sku": "197905",
      "name": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 4.0 Lic (\u0434\u043b\u044f \u0438\u043d\u043e\u0441\u0442\u0440\u0430\u043d\u043d\u044b\u0445 \u043b\u0438\u0446, \u043d\u043e\u043c\u0435\u0440 \u0415\u0420\u0420\u041f: 515), \u0414\u0438\u0441\u0442\u0440\u0438\u0431\u0443\u0442\u0438\u0432 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 4.0",
      "url": "https://store.softline.ru/kripto-pro/-197905/",
      "price": 1476.0,
      "oldprice": null,
      "currency": "RUR",
      "available": true,
      "params": [
        {
          "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
          "value": "\u0424\u0438\u0437\u0438\u0447\u0435\u0441\u043a\u0438\u0439",
          "unit": null
        },
        {
          "name": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f",
          "value": "\u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f",
          "unit": null
        },
        {
          "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
          "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
          "unit": null
        },
        {
          "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
          "value": "\u0414\u0438\u0441\u0442\u0440\u0438\u0431\u0443\u0442\u0438\u0432",
          "unit": null
        },
        {
          "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
          "value": "\u0441\u043e\u0444\u0442",
          "unit": null
        },
        {
          "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
          "value": "\u0444\u0438\u0437\u0438\u0447\u0435\u0441\u043a\u0430\u044f",
          "unit": null
        }
      ],
      "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
      "vendor_code": null,
      "description": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: \u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0434\u0438\u0441\u0442\u0440\u0438\u0431\u0443\u0442\u0438\u0432 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
      "raw_fields": {
        "attributes": {
          "id": "197905",
          "group_id": "22268",
          "available": "true"
        },
        "fields": {
          "name": [
            "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 4.0 Lic (\u0434\u043b\u044f \u0438\u043d\u043e\u0441\u0442\u0440\u0430\u043d\u043d\u044b\u0445 \u043b\u0438\u0446, \u043d\u043e\u043c\u0435\u0440 \u0415\u0420\u0420\u041f: 515), \u0414\u0438\u0441\u0442\u0440\u0438\u0431\u0443\u0442\u0438\u0432 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 4.0"
          ],
          "vendor": [
            "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e"
          ],
          "vendorUrl": [
            "https://store.softline.ru/kripto-pro/"
          ],
          "url": [
            "https://store.softline.ru/kripto-pro/-197905/"
          ],
          "price": [
            "1476"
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
            "true"
          ],
          "pickup": [
            "false"
          ],
          "description": [
            "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: \u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0434\u0438\u0441\u0442\u0440\u0438\u0431\u0443\u0442\u0438\u0432 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
          ],
          "group_id": [
            "22268"
          ]
        }
      }
    }
  ]
}
```

## genuine-197894-match

200; exact SKU 197894, version match, no feed discount.

```json
{
  "case": "genuine-197894-match",
  "expected": "200; exact SKU 197894, version match, no feed discount.",
  "path": "/variant-badges",
  "parameters": {
    "product_key": "group:22268",
    "sku": "197894",
    "q": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP 5.0"
  },
  "status": 200,
  "actual": {
    "product_key": "group:22268",
    "sku": "197894",
    "badges": [],
    "query": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP 5.0",
    "constraint_status": {
      "version": "match"
    }
  }
}
```

## genuine-197905-conflict

200; exact SKU 197905, version conflict, no feed discount.

```json
{
  "case": "genuine-197905-conflict",
  "expected": "200; exact SKU 197905, version conflict, no feed discount.",
  "path": "/variant-badges",
  "parameters": {
    "product_key": "group:22268",
    "sku": "197905",
    "q": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP 5.0"
  },
  "status": 200,
  "actual": {
    "product_key": "group:22268",
    "sku": "197905",
    "badges": [],
    "query": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP 5.0",
    "constraint_status": {
      "version": "conflict"
    }
  }
}
```

## duplicate-invalid-first

200; final valid q selects genuine 5.0 SKU and version match.

```json
{
  "case": "duplicate-invalid-first",
  "expected": "200; final valid q selects genuine 5.0 SKU and version match.",
  "path": "/variant-badges",
  "parameters": [
    [
      "product_key",
      "group:22268"
    ],
    [
      "sku",
      "197894"
    ],
    [
      "q",
      "\u0000"
    ],
    [
      "q",
      "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP 5.0"
    ]
  ],
  "status": 200,
  "actual": {
    "product_key": "group:22268",
    "sku": "197894",
    "badges": [],
    "query": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP 5.0",
    "constraint_status": {
      "version": "match"
    }
  }
}
```

## duplicate-invalid-last

422; final NUL q fails the existing pattern; no SKU response.

```json
{
  "case": "duplicate-invalid-last",
  "expected": "422; final NUL q fails the existing pattern; no SKU response.",
  "path": "/variant-badges",
  "parameters": [
    [
      "product_key",
      "group:22268"
    ],
    [
      "sku",
      "197894"
    ],
    [
      "q",
      "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP 5.0"
    ],
    [
      "q",
      "\u0000"
    ]
  ],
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
        "input": "\u0000",
        "ctx": {
          "pattern": "^[^\\x00-\\x08\\x0b\\x0c\\x0e-\\x1f]*$"
        }
      }
    ]
  }
}
```

## duplicate-cross-product-last

404; CSP SKU cannot resolve under the final AnyDesk family.

```json
{
  "case": "duplicate-cross-product-last",
  "expected": "404; CSP SKU cannot resolve under the final AnyDesk family.",
  "path": "/variant-badges",
  "parameters": [
    [
      "product_key",
      "group:22268"
    ],
    [
      "sku",
      "197894"
    ],
    [
      "product_key",
      "group:306539"
    ]
  ],
  "status": 404,
  "actual": {
    "detail": "Product or SKU not found"
  }
}
```

## empty-explicit-q

200; empty query echo and empty constraints are present.

```json
{
  "case": "empty-explicit-q",
  "expected": "200; empty query echo and empty constraints are present.",
  "path": "/variant-badges",
  "parameters": {
    "product_key": "group:22268",
    "sku": "197894",
    "q": ""
  },
  "status": 200,
  "actual": {
    "product_key": "group:22268",
    "sku": "197894",
    "badges": [],
    "query": "",
    "constraint_status": {}
  }
}
```

## optional-q-omitted

200; only product_key, sku and empty badges are returned.

```json
{
  "case": "optional-q-omitted",
  "expected": "200; only product_key, sku and empty badges are returned.",
  "path": "/variant-badges",
  "parameters": {
    "product_key": "group:22268",
    "sku": "197894"
  },
  "status": 200,
  "actual": {
    "product_key": "group:22268",
    "sku": "197894",
    "badges": []
  }
}
```

## literal-percent-control

200; percent text remains literal; selected SKU remains 197894.

```json
{
  "case": "literal-percent-control",
  "expected": "200; percent text remains literal; selected SKU remains 197894.",
  "path": "/variant-badges",
  "parameters": {
    "product_key": "group:22268",
    "sku": "197894",
    "q": "%00%26sku%3D197905"
  },
  "status": 200,
  "actual": {
    "product_key": "group:22268",
    "sku": "197894",
    "badges": [],
    "query": "%00%26sku%3D197905",
    "constraint_status": {}
  }
}
```

## identifier-at-limit

404; 1000 code points pass validation but do not identify a SKU.

```json
{
  "case": "identifier-at-limit",
  "expected": "404; 1000 code points pass validation but do not identify a SKU.",
  "path": "/variant-badges",
  "parameters": {
    "product_key": "group:22268",
    "sku": "\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea"
  },
  "status": 404,
  "actual": {
    "detail": "Product or SKU not found"
  }
}
```

## identifier-over-limit

422; 1001 code points fail length validation before lookup.

```json
{
  "case": "identifier-over-limit",
  "expected": "422; 1001 code points fail length validation before lookup.",
  "path": "/variant-badges",
  "parameters": {
    "product_key": "group:22268",
    "sku": "\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea"
  },
  "status": 422,
  "actual": {
    "detail": [
      {
        "type": "string_too_long",
        "loc": [
          "query",
          "sku"
        ],
        "msg": "String should have at most 1000 characters",
        "input": "\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea",
        "ctx": {
          "max_length": 1000
        }
      }
    ]
  }
}
```

## suggest-' \t\r\n\xa0\u2003 '

200; whitespace has empty groups; decomposed МойОфис finds its two families.

```json
{
  "case": "suggest-' \\t\\r\\n\\xa0\\u2003 '",
  "expected": "200; whitespace has empty groups; decomposed \u041c\u043e\u0439\u041e\u0444\u0438\u0441 finds its two families.",
  "path": "/suggest",
  "parameters": {
    "q": " \t\r\n\u00a0\u2003 "
  },
  "status": 200,
  "actual": {
    "queries": [],
    "categories": [],
    "products": []
  }
}
```

## suggest-'мой офис'

200; whitespace has empty groups; decomposed МойОфис finds its two families.

```json
{
  "case": "suggest-'\u043c\u043e\u0438\u0306 \u043e\u0444\u0438\u0441'",
  "expected": "200; whitespace has empty groups; decomposed \u041c\u043e\u0439\u041e\u0444\u0438\u0441 finds its two families.",
  "path": "/suggest",
  "parameters": {
    "q": "\u043c\u043e\u0438\u0306 \u043e\u0444\u0438\u0441"
  },
  "status": 200,
  "actual": {
    "queries": [
      {
        "query": "\u041c\u043e\u0439\u041e\u0444\u0438\u0441 \u0421\u0442\u0430\u043d\u0434\u0430\u0440\u0442\u043d\u044b\u0439 3",
        "explanation": "\u0421\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435 \u043f\u0440\u0435\u0444\u0438\u043a\u0441\u0430",
        "mechanism": "exact",
        "sources": []
      },
      {
        "query": "\u041c\u043e\u0439\u041e\u0444\u0438\u0441 \u0421\u0442\u0430\u043d\u0434\u0430\u0440\u0442\u043d\u044b\u0439. \u0421\u0435\u0440\u0442\u0438\u0444\u0438\u0446\u0438\u0440\u043e\u0432\u0430\u043d\u043d\u044b\u0439",
        "explanation": "\u0421\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435 \u043f\u0440\u0435\u0444\u0438\u043a\u0441\u0430",
        "mechanism": "exact",
        "sources": []
      },
      {
        "query": "\u043c\u043e\u0439 \u043e\u0444\u0438\u0441",
        "explanation": "\u041d\u043e\u0440\u043c\u0430\u043b\u0438\u0437\u0430\u0446\u0438\u044f \u043d\u0430\u0437\u0432\u0430\u043d\u0438\u044f",
        "mechanism": "normalization",
        "sources": [
          {
            "source": "https://myoffice.ru/",
            "date": "2026-11-26",
            "verified_by": "agent:A-1010",
            "relation": "alias",
            "from": "\u043c\u043e\u0439 \u043e\u0444\u0438\u0441",
            "to": "family:\u041c\u043e\u0439\u041e\u0444\u0438\u0441",
            "scope": "Named entity only; preserve version, edition, OS, counts, term and renewal constraints.",
            "evidence_status": "proposed",
            "note": "Proposed interpretation; source supports entity identity, not observed query usage."
          }
        ]
      },
      {
        "query": "\u041c\u043e\u0439\u041e\u0444\u0438\u0441",
        "explanation": "\u0421\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435 \u043f\u0440\u0435\u0444\u0438\u043a\u0441\u0430",
        "mechanism": "exact",
        "sources": []
      }
    ],
    "categories": [
      {
        "category_id": "222323",
        "name": "\u0420\u043e\u0441\u0441\u0438\u0439\u0441\u043a\u043e\u0435 \u043e\u0444\u0438\u0441\u043d\u043e\u0435 \u041f\u041e (\u0418\u043c\u043f\u043e\u0440\u0442\u043e\u0437\u0430\u043c\u0435\u0449\u0435\u043d\u0438\u0435)"
      }
    ],
    "products": [
      {
        "product_key": "group:344604",
        "name": "\u041c\u043e\u0439\u041e\u0444\u0438\u0441 \u0421\u0442\u0430\u043d\u0434\u0430\u0440\u0442\u043d\u044b\u0439 3",
        "price": null,
        "price_label": "\u0426\u0435\u043d\u0430 \u043f\u043e \u0437\u0430\u043f\u0440\u043e\u0441\u0443",
        "url": "https://store.softline.ru/ncloudtech/x3-std-nb-lnl-a-420216/",
        "picture": "https://img.softline.com/mcf/15459bd621d86f9139efe4ea275d7bd1/496446464952f4964e02/scale-dec-168x168.png",
        "explanation": "\u0421\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435 \u043f\u0440\u0435\u0444\u0438\u043a\u0441\u0430",
        "mechanism": "exact",
        "sources": []
      },
      {
        "product_key": "group:414853",
        "name": "\u041c\u043e\u0439\u041e\u0444\u0438\u0441 \u0421\u0442\u0430\u043d\u0434\u0430\u0440\u0442\u043d\u044b\u0439. \u0421\u0435\u0440\u0442\u0438\u0444\u0438\u0446\u0438\u0440\u043e\u0432\u0430\u043d\u043d\u044b\u0439",
        "price": 34810.0,
        "price_label": "34810 \u20bd",
        "url": "https://store.softline.ru/ncloudtech/x5-std-cf-3ndnl-a-502704/",
        "picture": "https://img.softline.com/mcf/0d2d0e9f70faa7118ce112291d86315f/0bacf68db90bd0bad501/scale-dec-168x168.jpg",
        "explanation": "\u0421\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435 \u043f\u0440\u0435\u0444\u0438\u043a\u0441\u0430",
        "mechanism": "exact",
        "sources": []
      }
    ]
  }
}
```

## smart-combining-form

200; raw decomposed query retained, normalized identity мой офис; first result is genuine МойОфис, at least four real families.

```json
{
  "case": "smart-combining-form",
  "expected": "200; raw decomposed query retained, normalized identity \u043c\u043e\u0439 \u043e\u0444\u0438\u0441; first result is genuine \u041c\u043e\u0439\u041e\u0444\u0438\u0441, at least four real families.",
  "path": "/search",
  "parameters": {
    "q": "\u043c\u043e\u0438\u0306 \u043e\u0444\u0438\u0441"
  },
  "status": 200,
  "actual": {
    "query": "\u043c\u043e\u0438\u0306 \u043e\u0444\u0438\u0441",
    "understanding": {
      "normalized": "\u043c\u043e\u0439 \u043e\u0444\u0438\u0441",
      "intent": "product",
      "entities": [
        {
          "target": "family:\u041c\u043e\u0439\u041e\u0444\u0438\u0441",
          "relation": "alias",
          "scope": "Named entity only; preserve version, edition, OS, counts, term and renewal constraints.",
          "evidence_status": "proposed",
          "kind": "product",
          "product_key": "group:344604",
          "name": "\u041c\u043e\u0439\u041e\u0444\u0438\u0441 \u0421\u0442\u0430\u043d\u0434\u0430\u0440\u0442\u043d\u044b\u0439 3",
          "family": "\u041c\u043e\u0439\u041e\u0444\u0438\u0441",
          "matched": "\u043c\u043e\u0439 \u043e\u0444\u0438\u0441",
          "mechanism": "normalization"
        },
        {
          "target": "family:\u041c\u043e\u0439\u041e\u0444\u0438\u0441",
          "relation": "alias",
          "scope": "Named entity only; preserve version, edition, OS, counts, term and renewal constraints.",
          "evidence_status": "proposed",
          "kind": "product",
          "product_key": "group:414853",
          "name": "\u041c\u043e\u0439\u041e\u0444\u0438\u0441 \u0421\u0442\u0430\u043d\u0434\u0430\u0440\u0442\u043d\u044b\u0439. \u0421\u0435\u0440\u0442\u0438\u0444\u0438\u0446\u0438\u0440\u043e\u0432\u0430\u043d\u043d\u044b\u0439",
          "family": "\u041c\u043e\u0439\u041e\u0444\u0438\u0441",
          "matched": "\u043c\u043e\u0439 \u043e\u0444\u0438\u0441",
          "mechanism": "normalization"
        }
      ],
      "constraints": {},
      "mechanisms": [
        "normalization"
      ],
      "sources": [
        {
          "source": "https://myoffice.ru/",
          "date": "2026-11-26",
          "verified_by": "agent:A-1010",
          "relation": "alias",
          "from": "\u043c\u043e\u0439 \u043e\u0444\u0438\u0441",
          "to": "family:\u041c\u043e\u0439\u041e\u0444\u0438\u0441",
          "scope": "Named entity only; preserve version, edition, OS, counts, term and renewal constraints.",
          "evidence_status": "proposed",
          "note": "Proposed interpretation; source supports entity identity, not observed query usage."
        }
      ]
    },
    "results": [
      {
        "product_key": "group:414853",
        "name": "\u041c\u043e\u0439\u041e\u0444\u0438\u0441 \u0421\u0442\u0430\u043d\u0434\u0430\u0440\u0442\u043d\u044b\u0439. \u0421\u0435\u0440\u0442\u0438\u0444\u0438\u0446\u0438\u0440\u043e\u0432\u0430\u043d\u043d\u044b\u0439",
        "vendor": "\u041c\u043e\u0439\u041e\u0444\u0438\u0441",
        "product_type": "\u0441\u043e\u0444\u0442",
        "category_ids": [
          "222323"
        ],
        "section": "\u041f\u043e\u0438\u0441\u043a \u043f\u043e \u0441\u043c\u044b\u0441\u043b\u0443",
        "explanation": "\u041d\u0430\u0439\u0434\u0435\u043d\u043e \u043f\u043e \u043d\u043e\u0440\u043c\u0430\u043b\u0438\u0437\u0430\u0446\u0438\u0438 / \u0430\u043b\u0438\u0430\u0441\u0443 \u00ab\u043c\u043e\u0439 \u043e\u0444\u0438\u0441\u00bb. \u041f\u0440\u0435\u0434\u043b\u043e\u0436\u0435\u043d\u043d\u0430\u044f \u0438\u043d\u0442\u0435\u0440\u043f\u0440\u0435\u0442\u0430\u0446\u0438\u044f; \u043e\u0431\u043b\u0430\u0441\u0442\u044c: Named entity only; preserve version, edition, OS, counts, term and renewal constraints.",
        "score": 80001.0,
        "score_components": {
          "identity": 80000.0,
          "full_text": 0.0,
          "intent": 0.0,
          "constraints": 0,
          "availability": 0.0,
          "known_price": 1.0
        },
        "relevant": true,
        "constraint_status": {},
        "variants": [
          {
            "sku": "502704",
            "name": "\u041c\u043e\u0439\u041e\u0444\u0438\u0441 \u0421\u0442\u0430\u043d\u0434\u0430\u0440\u0442\u043d\u044b\u0439, \u0441\u0435\u0440\u0442\u0438\u0444\u0438\u0446\u0438\u0440\u043e\u0432\u0430\u043d\u043d\u044b\u0439 \u0424\u0421\u0422\u042d\u041a (\u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u041a\u043e\u0440\u043f\u043e\u0440\u0430\u0442\u0438\u0432\u043d\u0430\u044f \u043d\u0430 1 \u0443\u0441\u0442\u0440\u043e\u0439\u0441\u0442\u0432\u043e, \u0431\u0435\u0437 \u043e\u0433\u0440\u0430\u043d\u0438\u0447\u0435\u043d\u0438\u044f \u0441\u0440\u043e\u043a\u0430 \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f \u0441",
            "url": "https://store.softline.ru/ncloudtech/x5-std-cf-3ndnl-a-502704/",
            "price": 34810.0,
            "oldprice": null,
            "currency": "RUR",
            "available": false,
            "params": [
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u041e\u0431\u043d\u043e\u0432\u043b\u0435\u043d\u0438\u0435",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u041f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u041f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u0442\u0435\u043b\u044c",
                "value": "\u042e\u0440\u043b\u0438\u0446\u043e",
                "unit": null
              },
              {
                "name": "\u041f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u0442\u0435\u043b\u044c",
                "value": "\u041d\u041a\u041e",
                "unit": null
              },
              {
                "name": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f",
                "value": "\u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/0d2d0e9f70faa7118ce112291d86315f/0bacf68db90bd0bad501/scale-dec-168x168.jpg",
            "vendor_code": "X5-STD-CF-3NDNL-A",
            "description": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: \u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043e\u0431\u043d\u043e\u0432\u043b\u0435\u043d\u0438\u0435, \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u0422\u0438\u043f \u043a\u043b\u0438\u0435\u043d\u0442\u0430: \u044e\u0440\u043b\u0438\u0446\u043e, \u043d\u043a\u043e \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "502704",
                "group_id": "414853",
                "available": "false"
              },
              "fields": {
                "name": [
                  "\u041c\u043e\u0439\u041e\u0444\u0438\u0441 \u0421\u0442\u0430\u043d\u0434\u0430\u0440\u0442\u043d\u044b\u0439, \u0441\u0435\u0440\u0442\u0438\u0444\u0438\u0446\u0438\u0440\u043e\u0432\u0430\u043d\u043d\u044b\u0439 \u0424\u0421\u0422\u042d\u041a (\u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u041a\u043e\u0440\u043f\u043e\u0440\u0430\u0442\u0438\u0432\u043d\u0430\u044f \u043d\u0430 1 \u0443\u0441\u0442\u0440\u043e\u0439\u0441\u0442\u0432\u043e, \u0431\u0435\u0437 \u043e\u0433\u0440\u0430\u043d\u0438\u0447\u0435\u043d\u0438\u044f \u0441\u0440\u043e\u043a\u0430 \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f \u0441"
                ],
                "vendor": [
                  "\u041c\u043e\u0439\u041e\u0444\u0438\u0441"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/ncloudtech/"
                ],
                "vendorCode": [
                  "X5-STD-CF-3NDNL-A"
                ],
                "url": [
                  "https://store.softline.ru/ncloudtech/x5-std-cf-3ndnl-a-502704/"
                ],
                "price": [
                  "34810"
                ],
                "currencyId": [
                  "RUR"
                ],
                "categoryId": [
                  "222323"
                ],
                "picture": [
                  "https://img.softline.com/mcf/0d2d0e9f70faa7118ce112291d86315f/0bacf68db90bd0bad501/scale-dec-168x168.jpg"
                ],
                "delivery": [
                  "false"
                ],
                "pickup": [
                  "false"
                ],
                "description": [
                  "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: \u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043e\u0431\u043d\u043e\u0432\u043b\u0435\u043d\u0438\u0435, \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u0422\u0438\u043f \u043a\u043b\u0438\u0435\u043d\u0442\u0430: \u044e\u0440\u043b\u0438\u0446\u043e, \u043d\u043a\u043e \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "414853"
                ]
              }
            }
          }
        ],
        "selected_sku": "502704",
        "price": 34810.0,
        "url": "https://store.softline.ru/ncloudtech/x5-std-cf-3ndnl-a-502704/",
        "picture": "https://img.softline.com/mcf/0d2d0e9f70faa7118ce112291d86315f/0bacf68db90bd0bad501/scale-dec-168x168.jpg",
        "badges": [],
        "sources": [
          {
            "source": "https://myoffice.ru/",
            "date": "2026-11-26",
            "verified_by": "agent:A-1010",
            "relation": "alias",
            "from": "\u043c\u043e\u0439 \u043e\u0444\u0438\u0441",
            "to": "family:\u041c\u043e\u0439\u041e\u0444\u0438\u0441",
            "scope": "Named entity only; preserve version, edition, OS, counts, term and renewal constraints.",
            "evidence_status": "proposed",
            "note": "Proposed interpretation; source supports entity identity, not observed query usage."
          }
        ]
      },
      {
        "product_key": "group:344604",
        "name": "\u041c\u043e\u0439\u041e\u0444\u0438\u0441 \u0421\u0442\u0430\u043d\u0434\u0430\u0440\u0442\u043d\u044b\u0439 3",
        "vendor": "\u041c\u043e\u0439\u041e\u0444\u0438\u0441",
        "product_type": "\u0441\u043e\u0444\u0442",
        "category_ids": [
          "222323"
        ],
        "section": "\u041f\u043e\u0438\u0441\u043a \u043f\u043e \u0441\u043c\u044b\u0441\u043b\u0443",
        "explanation": "\u041d\u0430\u0439\u0434\u0435\u043d\u043e \u043f\u043e \u043d\u043e\u0440\u043c\u0430\u043b\u0438\u0437\u0430\u0446\u0438\u0438 / \u0430\u043b\u0438\u0430\u0441\u0443 \u00ab\u043c\u043e\u0439 \u043e\u0444\u0438\u0441\u00bb. \u041f\u0440\u0435\u0434\u043b\u043e\u0436\u0435\u043d\u043d\u0430\u044f \u0438\u043d\u0442\u0435\u0440\u043f\u0440\u0435\u0442\u0430\u0446\u0438\u044f; \u043e\u0431\u043b\u0430\u0441\u0442\u044c: Named entity only; preserve version, edition, OS, counts, term and renewal constraints.",
        "score": 80000.0,
        "score_components": {
          "identity": 80000.0,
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
            "sku": "420216",
            "name": "\u041c\u043e\u0439\u041e\u0444\u0438\u0441 \u0421\u0442\u0430\u043d\u0434\u0430\u0440\u0442\u043d\u044b\u0439 3 (\u043a\u043e\u0440\u043f\u043e\u0440\u0430\u0442\u0438\u0432\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u043d\u0430 1 \u0433\u043e\u0434 \u0434\u043b\u044f \u043a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0438\u0445 \u0437\u0430\u043a\u0430\u0437\u0447\u0438\u043a\u043e\u0432), \u041b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u041a\u043e\u0440\u043f\u043e\u0440\u0430\u0442\u0438\u0432\u043d\u0430\u044f \u043d\u0430 1",
            "url": "https://store.softline.ru/ncloudtech/x3-std-nb-lnl-a-420216/",
            "price": null,
            "oldprice": null,
            "currency": "RUR",
            "available": false,
            "params": [
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u041f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u0442\u0435\u043b\u044c",
                "value": "\u042e\u0440\u043b\u0438\u0446\u043e",
                "unit": null
              },
              {
                "name": "\u041f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u0442\u0435\u043b\u044c",
                "value": "\u041d\u041a\u041e",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u041f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f",
                "unit": null
              },
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f",
                "value": "12 \u043c\u0435\u0441.",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/15459bd621d86f9139efe4ea275d7bd1/496446464952f4964e02/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: 12 \u043c\u0435\u0441. \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u0422\u0438\u043f \u043a\u043b\u0438\u0435\u043d\u0442\u0430: \u044e\u0440\u043b\u0438\u0446\u043e, \u043d\u043a\u043e \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "420216",
                "group_id": "344604",
                "available": "false"
              },
              "fields": {
                "name": [
                  "\u041c\u043e\u0439\u041e\u0444\u0438\u0441 \u0421\u0442\u0430\u043d\u0434\u0430\u0440\u0442\u043d\u044b\u0439 3 (\u043a\u043e\u0440\u043f\u043e\u0440\u0430\u0442\u0438\u0432\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u043d\u0430 1 \u0433\u043e\u0434 \u0434\u043b\u044f \u043a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0438\u0445 \u0437\u0430\u043a\u0430\u0437\u0447\u0438\u043a\u043e\u0432), \u041b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u041a\u043e\u0440\u043f\u043e\u0440\u0430\u0442\u0438\u0432\u043d\u0430\u044f \u043d\u0430 1"
                ],
                "vendor": [
                  "\u041c\u043e\u0439\u041e\u0444\u0438\u0441"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/ncloudtech/"
                ],
                "url": [
                  "https://store.softline.ru/ncloudtech/x3-std-nb-lnl-a-420216/"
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
                  "222323"
                ],
                "picture": [
                  "https://img.softline.com/mcf/15459bd621d86f9139efe4ea275d7bd1/496446464952f4964e02/scale-dec-168x168.png"
                ],
                "delivery": [
                  "false"
                ],
                "pickup": [
                  "false"
                ],
                "description": [
                  "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: 12 \u043c\u0435\u0441. \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u0422\u0438\u043f \u043a\u043b\u0438\u0435\u043d\u0442\u0430: \u044e\u0440\u043b\u0438\u0446\u043e, \u043d\u043a\u043e \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "344604"
                ]
              }
            }
          }
        ],
        "selected_sku": "420216",
        "price": null,
        "url": "https://store.softline.ru/ncloudtech/x3-std-nb-lnl-a-420216/",
        "picture": "https://img.softline.com/mcf/15459bd621d86f9139efe4ea275d7bd1/496446464952f4964e02/scale-dec-168x168.png",
        "badges": [],
        "sources": [
          {
            "source": "https://myoffice.ru/",
            "date": "2026-11-26",
            "verified_by": "agent:A-1010",
            "relation": "alias",
            "from": "\u043c\u043e\u0439 \u043e\u0444\u0438\u0441",
            "to": "family:\u041c\u043e\u0439\u041e\u0444\u0438\u0441",
            "scope": "Named entity only; preserve version, edition, OS, counts, term and renewal constraints.",
            "evidence_status": "proposed",
            "note": "Proposed interpretation; source supports entity identity, not observed query usage."
          }
        ]
      },
      {
        "product_key": "group:22268",
        "name": "\u041f\u0440\u043e\u0433\u0440\u0430\u043c\u043c\u0430 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP 5.0",
        "vendor": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e",
        "product_type": "\u0441\u043e\u0444\u0442",
        "category_ids": [
          "687"
        ],
        "section": "\u041f\u043e\u043f\u0443\u043b\u044f\u0440\u043d\u043e\u0435 \u0432 \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0438",
        "explanation": "\u0420\u0435\u0437\u0435\u0440\u0432\u043d\u0430\u044f \u043f\u043e\u0434\u0431\u043e\u0440\u043a\u0430 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430; \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435 \u043d\u0435 \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u043e; \u0434\u0430\u043d\u043d\u044b\u0445 \u043e \u043f\u0440\u043e\u0434\u0430\u0436\u0430\u0445 \u043d\u0435\u0442.",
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
            "sku": "197905",
            "name": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 4.0 Lic (\u0434\u043b\u044f \u0438\u043d\u043e\u0441\u0442\u0440\u0430\u043d\u043d\u044b\u0445 \u043b\u0438\u0446, \u043d\u043e\u043c\u0435\u0440 \u0415\u0420\u0420\u041f: 515), \u0414\u0438\u0441\u0442\u0440\u0438\u0431\u0443\u0442\u0438\u0432 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 4.0",
            "url": "https://store.softline.ru/kripto-pro/-197905/",
            "price": 1476.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u0424\u0438\u0437\u0438\u0447\u0435\u0441\u043a\u0438\u0439",
                "unit": null
              },
              {
                "name": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f",
                "value": "\u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u0414\u0438\u0441\u0442\u0440\u0438\u0431\u0443\u0442\u0438\u0432",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u0444\u0438\u0437\u0438\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: \u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0434\u0438\u0441\u0442\u0440\u0438\u0431\u0443\u0442\u0438\u0432 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "197905",
                "group_id": "22268",
                "available": "true"
              },
              "fields": {
                "name": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 4.0 Lic (\u0434\u043b\u044f \u0438\u043d\u043e\u0441\u0442\u0440\u0430\u043d\u043d\u044b\u0445 \u043b\u0438\u0446, \u043d\u043e\u043c\u0435\u0440 \u0415\u0420\u0420\u041f: 515), \u0414\u0438\u0441\u0442\u0440\u0438\u0431\u0443\u0442\u0438\u0432 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 4.0"
                ],
                "vendor": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/kripto-pro/"
                ],
                "url": [
                  "https://store.softline.ru/kripto-pro/-197905/"
                ],
                "price": [
                  "1476"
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
                  "true"
                ],
                "pickup": [
                  "false"
                ],
                "description": [
                  "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: \u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0434\u0438\u0441\u0442\u0440\u0438\u0431\u0443\u0442\u0438\u0432 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "22268"
                ]
              }
            }
          },
          {
            "sku": "211064",
            "name": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 4.0 (\u041d\u043e\u043c\u0435\u0440 \u0415\u0420\u0420\u041f: 515), \u0414\u0438\u0441\u0442\u0440\u0438\u0431\u0443\u0442\u0438\u0432 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 4.0 R4 \u041a\u04211 \u0438 \u041a\u04212 \u043d\u0430 CD. \u0424\u043e\u0440\u043c\u0443\u043b\u044f\u0440\u044b",
            "url": "https://store.softline.ru/kripto-pro/-211064/",
            "price": 1476.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u0424\u0438\u0437\u0438\u0447\u0435\u0441\u043a\u0438\u0439",
                "unit": null
              },
              {
                "name": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f",
                "value": "\u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u0414\u0438\u0441\u0442\u0440\u0438\u0431\u0443\u0442\u0438\u0432",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u0444\u0438\u0437\u0438\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: \u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0434\u0438\u0441\u0442\u0440\u0438\u0431\u0443\u0442\u0438\u0432 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "211064",
                "group_id": "22268",
                "available": "true"
              },
              "fields": {
                "name": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 4.0 (\u041d\u043e\u043c\u0435\u0440 \u0415\u0420\u0420\u041f: 515), \u0414\u0438\u0441\u0442\u0440\u0438\u0431\u0443\u0442\u0438\u0432 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 4.0 R4 \u041a\u04211 \u0438 \u041a\u04212 \u043d\u0430 CD. \u0424\u043e\u0440\u043c\u0443\u043b\u044f\u0440\u044b"
                ],
                "vendor": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/kripto-pro/"
                ],
                "url": [
                  "https://store.softline.ru/kripto-pro/-211064/"
                ],
                "price": [
                  "1476"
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
                  "true"
                ],
                "pickup": [
                  "false"
                ],
                "description": [
                  "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: \u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0434\u0438\u0441\u0442\u0440\u0438\u0431\u0443\u0442\u0438\u0432 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "22268"
                ]
              }
            }
          },
          {
            "sku": "220852",
            "name": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 4.0 Lic (\u0434\u043b\u044f \u0438\u043d\u043e\u0441\u0442\u0440\u0430\u043d\u043d\u044b\u0445 \u043b\u0438\u0446, \u043d\u043e\u043c\u0435\u0440 \u0415\u0420\u0420\u041f: 515), \u0414\u0438\u0441\u0442\u0440\u0438\u0431\u0443\u0442\u0438\u0432 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 4.0 R4",
            "url": "https://store.softline.ru/kripto-pro/-220852/",
            "price": 1476.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u0424\u0438\u0437\u0438\u0447\u0435\u0441\u043a\u0438\u0439",
                "unit": null
              },
              {
                "name": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f",
                "value": "\u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u0414\u0438\u0441\u0442\u0440\u0438\u0431\u0443\u0442\u0438\u0432",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u0444\u0438\u0437\u0438\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: \u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0434\u0438\u0441\u0442\u0440\u0438\u0431\u0443\u0442\u0438\u0432 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "220852",
                "group_id": "22268",
                "available": "true"
              },
              "fields": {
                "name": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 4.0 Lic (\u0434\u043b\u044f \u0438\u043d\u043e\u0441\u0442\u0440\u0430\u043d\u043d\u044b\u0445 \u043b\u0438\u0446, \u043d\u043e\u043c\u0435\u0440 \u0415\u0420\u0420\u041f: 515), \u0414\u0438\u0441\u0442\u0440\u0438\u0431\u0443\u0442\u0438\u0432 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 4.0 R4"
                ],
                "vendor": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/kripto-pro/"
                ],
                "url": [
                  "https://store.softline.ru/kripto-pro/-220852/"
                ],
                "price": [
                  "1476"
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
                  "true"
                ],
                "pickup": [
                  "false"
                ],
                "description": [
                  "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: \u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0434\u0438\u0441\u0442\u0440\u0438\u0431\u0443\u0442\u0438\u0432 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "22268"
                ]
              }
            }
          },
          {
            "sku": "365879",
            "name": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043b\u044f Astra Linux SE, \u0421\u0435\u0440\u0442\u0438\u0444\u0438\u043a\u0430\u0442 \u043d\u0430 \u0433\u043e\u0434\u043e\u0432\u0443\u044e \u0442\u0435\u0445\u043d\u0438\u0447\u0435\u0441\u043a\u0443\u044e \u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0443 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u043a\u043b\u0430\u0441\u0441 \u041a\u04213 \u043d\u0430 \u0440\u0430\u0431\u043e\u0447\u0435\u043c",
            "url": "https://store.softline.ru/kripto-pro/-365879/",
            "price": 1732.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u0422\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0442\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "365879",
                "group_id": "22268",
                "available": "true"
              },
              "fields": {
                "name": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043b\u044f Astra Linux SE, \u0421\u0435\u0440\u0442\u0438\u0444\u0438\u043a\u0430\u0442 \u043d\u0430 \u0433\u043e\u0434\u043e\u0432\u0443\u044e \u0442\u0435\u0445\u043d\u0438\u0447\u0435\u0441\u043a\u0443\u044e \u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0443 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u043a\u043b\u0430\u0441\u0441 \u041a\u04213 \u043d\u0430 \u0440\u0430\u0431\u043e\u0447\u0435\u043c"
                ],
                "vendor": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e"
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
                  "\u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0442\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "22268"
                ]
              }
            }
          },
          {
            "sku": "197890",
            "name": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 4.0 Lic (\u0434\u043b\u044f \u0438\u043d\u043e\u0441\u0442\u0440\u0430\u043d\u043d\u044b\u0445 \u043b\u0438\u0446, \u043d\u043e\u043c\u0435\u0440 \u0415\u0420\u0420\u041f: 515), \u041b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u043d\u0430 \u043e\u0431\u043d\u043e\u0432\u043b\u0435\u043d\u0438\u0435 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043e",
            "url": "https://store.softline.ru/kripto-pro/-197890/",
            "price": 1850.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f",
                "value": "\u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u041e\u0431\u043d\u043e\u0432\u043b\u0435\u043d\u0438\u0435",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: \u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043e\u0431\u043d\u043e\u0432\u043b\u0435\u043d\u0438\u0435 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "197890",
                "group_id": "22268",
                "available": "true"
              },
              "fields": {
                "name": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 4.0 Lic (\u0434\u043b\u044f \u0438\u043d\u043e\u0441\u0442\u0440\u0430\u043d\u043d\u044b\u0445 \u043b\u0438\u0446, \u043d\u043e\u043c\u0435\u0440 \u0415\u0420\u0420\u041f: 515), \u041b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u043d\u0430 \u043e\u0431\u043d\u043e\u0432\u043b\u0435\u043d\u0438\u0435 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043e"
                ],
                "vendor": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/kripto-pro/"
                ],
                "url": [
                  "https://store.softline.ru/kripto-pro/-197890/"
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
                  "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: \u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043e\u0431\u043d\u043e\u0432\u043b\u0435\u043d\u0438\u0435 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "22268"
                ]
              }
            }
          },
          {
            "sku": "197894",
            "name": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 5.0 (\u041d\u043e\u043c\u0435\u0440 \u0415\u0420\u0420\u041f: 4332), \u041b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u043d\u0430 \u043e\u0431\u043d\u043e\u0432\u043b\u0435\u043d\u0438\u0435 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043e \u0432\u0435\u0440\u0441\u0438\u0438 5.0 \u043d\u0430 \u043e\u0434\u043d\u043e\u043c \u0440\u0430\u0431\u043e\u0447\u0435\u043c",
            "url": "https://store.softline.ru/kripto-pro/-197894/",
            "price": 1850.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f",
                "value": "\u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u041e\u0431\u043d\u043e\u0432\u043b\u0435\u043d\u0438\u0435",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: \u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043e\u0431\u043d\u043e\u0432\u043b\u0435\u043d\u0438\u0435 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "197894",
                "group_id": "22268",
                "available": "true"
              },
              "fields": {
                "name": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 5.0 (\u041d\u043e\u043c\u0435\u0440 \u0415\u0420\u0420\u041f: 4332), \u041b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u043d\u0430 \u043e\u0431\u043d\u043e\u0432\u043b\u0435\u043d\u0438\u0435 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043e \u0432\u0435\u0440\u0441\u0438\u0438 5.0 \u043d\u0430 \u043e\u0434\u043d\u043e\u043c \u0440\u0430\u0431\u043e\u0447\u0435\u043c"
                ],
                "vendor": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e"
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
                  "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: \u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043e\u0431\u043d\u043e\u0432\u043b\u0435\u043d\u0438\u0435 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "22268"
                ]
              }
            }
          },
          {
            "sku": "365874",
            "name": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 4.0 (\u041d\u043e\u043c\u0435\u0440 \u0415\u0420\u0420\u041f: 515), \u041b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u043d\u0430 \u043f\u0440\u0430\u0432\u043e \u0438\u0441\u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u043d\u0438\u044f \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 4.0 \u043d\u0430 \u043e\u0434\u043d\u043e\u043c",
            "url": "https://store.softline.ru/kripto-pro/-365874/",
            "price": 1850.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u041f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f",
                "value": "12 \u043c\u0435\u0441.",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: 12 \u043c\u0435\u0441. \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "365874",
                "group_id": "22268",
                "available": "true"
              },
              "fields": {
                "name": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 4.0 (\u041d\u043e\u043c\u0435\u0440 \u0415\u0420\u0420\u041f: 515), \u041b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u043d\u0430 \u043f\u0440\u0430\u0432\u043e \u0438\u0441\u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u043d\u0438\u044f \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 4.0 \u043d\u0430 \u043e\u0434\u043d\u043e\u043c"
                ],
                "vendor": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/kripto-pro/"
                ],
                "url": [
                  "https://store.softline.ru/kripto-pro/-365874/"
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
                  "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: 12 \u043c\u0435\u0441. \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "22268"
                ]
              }
            }
          },
          {
            "sku": "411620",
            "name": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP 5.0: \u0433\u043e\u0434\u043e\u0432\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u043d\u0430 1 \u0440\u0430\u0431\u043e\u0447\u0435\u0435 \u043c\u0435\u0441\u0442\u043e",
            "url": "https://store.softline.ru/kripto-pro/-411620/",
            "price": 1850.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u041f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u041f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u0442\u0435\u043b\u044c",
                "value": "\u042e\u0440\u043b\u0438\u0446\u043e",
                "unit": null
              },
              {
                "name": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f",
                "value": "12 \u043c\u0435\u0441.",
                "unit": null
              },
              {
                "name": "\u042f\u0437\u044b\u043a \u0438\u043d\u0442\u0435\u0440\u0444\u0435\u0439\u0441\u0430",
                "value": "\u0420\u0443\u0441\u0441\u043a\u0438\u0439",
                "unit": null
              },
              {
                "name": "\u0420\u0430\u0437\u0440\u044f\u0434\u043d\u043e\u0441\u0442\u044c",
                "value": "32",
                "unit": "bit"
              },
              {
                "name": "\u0420\u0430\u0437\u0440\u044f\u0434\u043d\u043e\u0441\u0442\u044c",
                "value": "64",
                "unit": "bit"
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u042f\u0437\u044b\u043a \u0438\u043d\u0442\u0435\u0440\u0444\u0435\u0439\u0441\u0430: \u0440\u0443\u0441\u0441\u043a\u0438\u0439 \u2022 \u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: 12 \u043c\u0435\u0441. \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Android/Apple Mac OS/FreeBSD/iOS/Linux/Solaris/Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u0422\u0438\u043f \u043a\u043b\u0438\u0435\u043d\u0442\u0430: \u044e\u0440\u043b\u0438\u0446\u043e \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "411620",
                "group_id": "22268",
                "available": "true"
              },
              "fields": {
                "name": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP 5.0: \u0433\u043e\u0434\u043e\u0432\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u043d\u0430 1 \u0440\u0430\u0431\u043e\u0447\u0435\u0435 \u043c\u0435\u0441\u0442\u043e"
                ],
                "vendor": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/kripto-pro/"
                ],
                "url": [
                  "https://store.softline.ru/kripto-pro/-411620/"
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
                  "\u042f\u0437\u044b\u043a \u0438\u043d\u0442\u0435\u0440\u0444\u0435\u0439\u0441\u0430: \u0440\u0443\u0441\u0441\u043a\u0438\u0439 \u2022 \u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: 12 \u043c\u0435\u0441. \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Android/Apple Mac OS/FreeBSD/iOS/Linux/Solaris/Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u0422\u0438\u043f \u043a\u043b\u0438\u0435\u043d\u0442\u0430: \u044e\u0440\u043b\u0438\u0446\u043e \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "22268"
                ]
              }
            }
          },
          {
            "sku": "458203",
            "name": "\u0414\u0438\u0441\u0442\u0440\u0438\u0431\u0443\u0442\u0438\u0432 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 5.0 R3 (\u0418\u0441\u043f\u043e\u043b\u043d\u0435\u043d\u0438\u044f - Base), \u043d\u0430 DVD. \u0424\u043e\u0440\u043c\u0443\u043b\u044f\u0440\u044b",
            "url": "https://store.softline.ru/kripto-pro/-458203/",
            "price": 2037.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u0424\u0438\u0437\u0438\u0447\u0435\u0441\u043a\u0438\u0439",
                "unit": null
              },
              {
                "name": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f",
                "value": "\u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u0414\u0438\u0441\u0442\u0440\u0438\u0431\u0443\u0442\u0438\u0432",
                "unit": null
              },
              {
                "name": "\u041f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u0442\u0435\u043b\u044c",
                "value": "\u042e\u0440\u043b\u0438\u0446\u043e",
                "unit": null
              },
              {
                "name": "\u042f\u0437\u044b\u043a \u0438\u043d\u0442\u0435\u0440\u0444\u0435\u0439\u0441\u0430",
                "value": "\u0410\u043d\u0433\u043b\u0438\u0439\u0441\u043a\u0438\u0439",
                "unit": null
              },
              {
                "name": "\u042f\u0437\u044b\u043a \u0438\u043d\u0442\u0435\u0440\u0444\u0435\u0439\u0441\u0430",
                "value": "\u0420\u0443\u0441\u0441\u043a\u0438\u0439",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u0444\u0438\u0437\u0438\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u042f\u0437\u044b\u043a \u0438\u043d\u0442\u0435\u0440\u0444\u0435\u0439\u0441\u0430: \u0430\u043d\u0433\u043b\u0438\u0439\u0441\u043a\u0438\u0439, \u0440\u0443\u0441\u0441\u043a\u0438\u0439 \u2022 \u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: \u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0434\u0438\u0441\u0442\u0440\u0438\u0431\u0443\u0442\u0438\u0432 \u2022 \u0422\u0438\u043f \u043a\u043b\u0438\u0435\u043d\u0442\u0430: \u044e\u0440\u043b\u0438\u0446\u043e \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "458203",
                "group_id": "22268",
                "available": "true"
              },
              "fields": {
                "name": [
                  "\u0414\u0438\u0441\u0442\u0440\u0438\u0431\u0443\u0442\u0438\u0432 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 5.0 R3 (\u0418\u0441\u043f\u043e\u043b\u043d\u0435\u043d\u0438\u044f - Base), \u043d\u0430 DVD. \u0424\u043e\u0440\u043c\u0443\u043b\u044f\u0440\u044b"
                ],
                "vendor": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/kripto-pro/"
                ],
                "url": [
                  "https://store.softline.ru/kripto-pro/-458203/"
                ],
                "price": [
                  "2037"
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
                  "true"
                ],
                "pickup": [
                  "false"
                ],
                "description": [
                  "\u042f\u0437\u044b\u043a \u0438\u043d\u0442\u0435\u0440\u0444\u0435\u0439\u0441\u0430: \u0430\u043d\u0433\u043b\u0438\u0439\u0441\u043a\u0438\u0439, \u0440\u0443\u0441\u0441\u043a\u0438\u0439 \u2022 \u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: \u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0434\u0438\u0441\u0442\u0440\u0438\u0431\u0443\u0442\u0438\u0432 \u2022 \u0422\u0438\u043f \u043a\u043b\u0438\u0435\u043d\u0442\u0430: \u044e\u0440\u043b\u0438\u0446\u043e \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "22268"
                ]
              }
            }
          },
          {
            "sku": "197955",
            "name": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 4.0 Lic (\u0434\u043b\u044f \u0438\u043d\u043e\u0441\u0442\u0440\u0430\u043d\u043d\u044b\u0445 \u043b\u0438\u0446, \u043d\u043e\u043c\u0435\u0440 \u0415\u0420\u0420\u041f: 515), \u041b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u043d\u0430 \u043f\u0440\u0430\u0432\u043e \u0438\u0441\u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u043d\u0438\u044f \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP",
            "url": "https://store.softline.ru/kripto-pro/-197955/",
            "price": 3700.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u041c\u043e\u0434\u0443\u043b\u044c",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043c\u043e\u0434\u0443\u043b\u044c \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "197955",
                "group_id": "22268",
                "available": "true"
              },
              "fields": {
                "name": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 4.0 Lic (\u0434\u043b\u044f \u0438\u043d\u043e\u0441\u0442\u0440\u0430\u043d\u043d\u044b\u0445 \u043b\u0438\u0446, \u043d\u043e\u043c\u0435\u0440 \u0415\u0420\u0420\u041f: 515), \u041b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u043d\u0430 \u043f\u0440\u0430\u0432\u043e \u0438\u0441\u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u043d\u0438\u044f \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP"
                ],
                "vendor": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/kripto-pro/"
                ],
                "url": [
                  "https://store.softline.ru/kripto-pro/-197955/"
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
                  "\u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043c\u043e\u0434\u0443\u043b\u044c \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "22268"
                ]
              }
            }
          },
          {
            "sku": "25266",
            "name": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 4.0 (\u041d\u043e\u043c\u0435\u0440 \u0415\u0420\u0420\u041f: 515), \u041b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u043d\u0430 \u043f\u0440\u0430\u0432\u043e \u0438\u0441\u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u043d\u0438\u044f \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 4.0 \u043d\u0430 \u043e\u0434\u043d\u043e\u043c",
            "url": "https://store.softline.ru/kripto-pro/-25266/",
            "price": 3700.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f",
                "value": "\u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u041f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: \u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "25266",
                "group_id": "22268",
                "available": "true"
              },
              "fields": {
                "name": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 4.0 (\u041d\u043e\u043c\u0435\u0440 \u0415\u0420\u0420\u041f: 515), \u041b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u043d\u0430 \u043f\u0440\u0430\u0432\u043e \u0438\u0441\u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u043d\u0438\u044f \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 4.0 \u043d\u0430 \u043e\u0434\u043d\u043e\u043c"
                ],
                "vendor": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e"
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
                  "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: \u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "22268"
                ]
              }
            }
          },
          {
            "sku": "410137",
            "name": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP (\u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP 5.0), \u043d\u0430 \u043e\u0434\u043d\u043e\u043c \u0440\u0430\u0431\u043e\u0447\u0435\u043c \u043c\u0435\u0441\u0442\u0435",
            "url": "https://store.softline.ru/kripto-pro/-410137/",
            "price": 3700.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f",
                "value": "\u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u041f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u041f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u0442\u0435\u043b\u044c",
                "value": "\u042e\u0440\u043b\u0438\u0446\u043e",
                "unit": null
              },
              {
                "name": "\u042f\u0437\u044b\u043a \u0438\u043d\u0442\u0435\u0440\u0444\u0435\u0439\u0441\u0430",
                "value": "\u0410\u043d\u0433\u043b\u0438\u0439\u0441\u043a\u0438\u0439",
                "unit": null
              },
              {
                "name": "\u042f\u0437\u044b\u043a \u0438\u043d\u0442\u0435\u0440\u0444\u0435\u0439\u0441\u0430",
                "value": "\u0420\u0443\u0441\u0441\u043a\u0438\u0439",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u042f\u0437\u044b\u043a \u0438\u043d\u0442\u0435\u0440\u0444\u0435\u0439\u0441\u0430: \u0430\u043d\u0433\u043b\u0438\u0439\u0441\u043a\u0438\u0439, \u0440\u0443\u0441\u0441\u043a\u0438\u0439 \u2022 \u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: \u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Apple Mac OS/Unix/Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u0422\u0438\u043f \u043a\u043b\u0438\u0435\u043d\u0442\u0430: \u044e\u0440\u043b\u0438\u0446\u043e \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "410137",
                "group_id": "22268",
                "available": "true"
              },
              "fields": {
                "name": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP (\u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP 5.0), \u043d\u0430 \u043e\u0434\u043d\u043e\u043c \u0440\u0430\u0431\u043e\u0447\u0435\u043c \u043c\u0435\u0441\u0442\u0435"
                ],
                "vendor": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/kripto-pro/"
                ],
                "url": [
                  "https://store.softline.ru/kripto-pro/-410137/"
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
                  "\u042f\u0437\u044b\u043a \u0438\u043d\u0442\u0435\u0440\u0444\u0435\u0439\u0441\u0430: \u0430\u043d\u0433\u043b\u0438\u0439\u0441\u043a\u0438\u0439, \u0440\u0443\u0441\u0441\u043a\u0438\u0439 \u2022 \u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: \u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Apple Mac OS/Unix/Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u0422\u0438\u043f \u043a\u043b\u0438\u0435\u043d\u0442\u0430: \u044e\u0440\u043b\u0438\u0446\u043e \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "22268"
                ]
              }
            }
          },
          {
            "sku": "365884",
            "name": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043b\u044f Astra Linux SE, \u0421\u0435\u0440\u0442\u0438\u0444\u0438\u043a\u0430\u0442 \u043d\u0430 \u0440\u0430\u0441\u0448\u0438\u0440\u0435\u043d\u043d\u0443\u044e \u0442\u0435\u0445\u043d\u0438\u0447\u0435\u0441\u043a\u0443\u044e \u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0443 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u043a\u043b\u0430\u0441\u0441 \u041a\u04213 \u043d\u0430",
            "url": "https://store.softline.ru/kripto-pro/-365884/",
            "price": 4575.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u0422\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430",
                "unit": null
              },
              {
                "name": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f",
                "value": "12 \u043c\u0435\u0441.",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: 12 \u043c\u0435\u0441. \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0442\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "365884",
                "group_id": "22268",
                "available": "true"
              },
              "fields": {
                "name": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043b\u044f Astra Linux SE, \u0421\u0435\u0440\u0442\u0438\u0444\u0438\u043a\u0430\u0442 \u043d\u0430 \u0440\u0430\u0441\u0448\u0438\u0440\u0435\u043d\u043d\u0443\u044e \u0442\u0435\u0445\u043d\u0438\u0447\u0435\u0441\u043a\u0443\u044e \u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0443 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u043a\u043b\u0430\u0441\u0441 \u041a\u04213 \u043d\u0430"
                ],
                "vendor": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/kripto-pro/"
                ],
                "url": [
                  "https://store.softline.ru/kripto-pro/-365884/"
                ],
                "price": [
                  "4575"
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
                  "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: 12 \u043c\u0435\u0441. \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0442\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "22268"
                ]
              }
            }
          },
          {
            "sku": "365830",
            "name": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043b\u044f Astra Linux SE, \u0421\u0435\u0440\u0442\u0438\u0444\u0438\u043a\u0430\u0442 \u043d\u0430 \u0440\u0430\u0441\u0448\u0438\u0440\u0435\u043d\u043d\u0443\u044e \u043a\u0440\u0443\u0433\u043b\u043e\u0441\u0443\u0442\u043e\u0447\u043d\u0443\u044e \u0442\u0435\u0445\u043d\u0438\u0447\u0435\u0441\u043a\u0443\u044e \u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0443 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP",
            "url": "https://store.softline.ru/kripto-pro/-365830/",
            "price": 6869.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u0422\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430",
                "unit": null
              },
              {
                "name": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f",
                "value": "12 \u043c\u0435\u0441.",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: 12 \u043c\u0435\u0441. \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0442\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "365830",
                "group_id": "22268",
                "available": "true"
              },
              "fields": {
                "name": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043b\u044f Astra Linux SE, \u0421\u0435\u0440\u0442\u0438\u0444\u0438\u043a\u0430\u0442 \u043d\u0430 \u0440\u0430\u0441\u0448\u0438\u0440\u0435\u043d\u043d\u0443\u044e \u043a\u0440\u0443\u0433\u043b\u043e\u0441\u0443\u0442\u043e\u0447\u043d\u0443\u044e \u0442\u0435\u0445\u043d\u0438\u0447\u0435\u0441\u043a\u0443\u044e \u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0443 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP"
                ],
                "vendor": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/kripto-pro/"
                ],
                "url": [
                  "https://store.softline.ru/kripto-pro/-365830/"
                ],
                "price": [
                  "6869"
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
                  "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: 12 \u043c\u0435\u0441. \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0442\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "22268"
                ]
              }
            }
          },
          {
            "sku": "458217",
            "name": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043b\u044f Astra Linux SE, \u041b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u043d\u0430 \u043f\u0440\u0430\u0432\u043e \u0438\u0441\u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u043d\u0438\u044f \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 5.0 \u043a\u043b\u0430\u0441\u0441 \u041a\u04213 \u043d\u0430 \u043e\u0434\u043d\u043e\u043c",
            "url": "https://store.softline.ru/kripto-pro/-458217/",
            "price": 7500.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f",
                "value": "\u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u041f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: \u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Linux \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "458217",
                "group_id": "22268",
                "available": "true"
              },
              "fields": {
                "name": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043b\u044f Astra Linux SE, \u041b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u043d\u0430 \u043f\u0440\u0430\u0432\u043e \u0438\u0441\u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u043d\u0438\u044f \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 5.0 \u043a\u043b\u0430\u0441\u0441 \u041a\u04213 \u043d\u0430 \u043e\u0434\u043d\u043e\u043c"
                ],
                "vendor": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/kripto-pro/"
                ],
                "url": [
                  "https://store.softline.ru/kripto-pro/-458217/"
                ],
                "price": [
                  "7500"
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
                  "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: \u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Linux \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "22268"
                ]
              }
            }
          },
          {
            "sku": "413073",
            "name": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043b\u044f Astra Linux SE, \u0421\u0435\u0440\u0442\u0438\u0444\u0438\u043a\u0430\u0442 \u043d\u0430 \u0440\u0430\u0441\u0448\u0438\u0440\u0435\u043d\u043d\u0443\u044e \u0442\u0435\u0445\u043d\u0438\u0447\u0435\u0441\u043a\u0443\u044e \u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0443 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u043a\u043b\u0430\u0441\u0441 \u041a\u04213 \u043d\u0430",
            "url": "https://store.softline.ru/kripto-pro/-413073/",
            "price": 9150.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u0422\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430",
                "unit": null
              },
              {
                "name": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f",
                "value": "24 \u043c\u0435\u0441.",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: 24 \u043c\u0435\u0441. \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0442\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "413073",
                "group_id": "22268",
                "available": "true"
              },
              "fields": {
                "name": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043b\u044f Astra Linux SE, \u0421\u0435\u0440\u0442\u0438\u0444\u0438\u043a\u0430\u0442 \u043d\u0430 \u0440\u0430\u0441\u0448\u0438\u0440\u0435\u043d\u043d\u0443\u044e \u0442\u0435\u0445\u043d\u0438\u0447\u0435\u0441\u043a\u0443\u044e \u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0443 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u043a\u043b\u0430\u0441\u0441 \u041a\u04213 \u043d\u0430"
                ],
                "vendor": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/kripto-pro/"
                ],
                "url": [
                  "https://store.softline.ru/kripto-pro/-413073/"
                ],
                "price": [
                  "9150"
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
                  "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: 24 \u043c\u0435\u0441. \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0442\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "22268"
                ]
              }
            }
          },
          {
            "sku": "365880",
            "name": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043b\u044f Astra Linux SE, \u0421\u0435\u0440\u0442\u0438\u0444\u0438\u043a\u0430\u0442 \u043d\u0430 \u0433\u043e\u0434\u043e\u0432\u0443\u044e \u0442\u0435\u0445\u043d\u0438\u0447\u0435\u0441\u043a\u0443\u044e \u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0443 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u043a\u043b\u0430\u0441\u0441 \u041a\u04213 \u043d\u0430 \u0441\u0435\u0440\u0432\u0435\u0440\u0435",
            "url": "https://store.softline.ru/kripto-pro/-365880/",
            "price": 17287.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u0422\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0442\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "365880",
                "group_id": "22268",
                "available": "true"
              },
              "fields": {
                "name": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043b\u044f Astra Linux SE, \u0421\u0435\u0440\u0442\u0438\u0444\u0438\u043a\u0430\u0442 \u043d\u0430 \u0433\u043e\u0434\u043e\u0432\u0443\u044e \u0442\u0435\u0445\u043d\u0438\u0447\u0435\u0441\u043a\u0443\u044e \u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0443 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u043a\u043b\u0430\u0441\u0441 \u041a\u04213 \u043d\u0430 \u0441\u0435\u0440\u0432\u0435\u0440\u0435"
                ],
                "vendor": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/kripto-pro/"
                ],
                "url": [
                  "https://store.softline.ru/kripto-pro/-365880/"
                ],
                "price": [
                  "17287"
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
                  "\u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0442\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "22268"
                ]
              }
            }
          },
          {
            "sku": "197891",
            "name": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 4.0 Lic (\u0434\u043b\u044f \u0438\u043d\u043e\u0441\u0442\u0440\u0430\u043d\u043d\u044b\u0445 \u043b\u0438\u0446, \u043d\u043e\u043c\u0435\u0440 \u0415\u0420\u0420\u041f: 515), \u041b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u043d\u0430 \u043e\u0431\u043d\u043e\u0432\u043b\u0435\u043d\u0438\u0435 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043e",
            "url": "https://store.softline.ru/kripto-pro/-197891/",
            "price": 24000.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f",
                "value": "\u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u041e\u0431\u043d\u043e\u0432\u043b\u0435\u043d\u0438\u0435",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: \u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043e\u0431\u043d\u043e\u0432\u043b\u0435\u043d\u0438\u0435 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "197891",
                "group_id": "22268",
                "available": "true"
              },
              "fields": {
                "name": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 4.0 Lic (\u0434\u043b\u044f \u0438\u043d\u043e\u0441\u0442\u0440\u0430\u043d\u043d\u044b\u0445 \u043b\u0438\u0446, \u043d\u043e\u043c\u0435\u0440 \u0415\u0420\u0420\u041f: 515), \u041b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u043d\u0430 \u043e\u0431\u043d\u043e\u0432\u043b\u0435\u043d\u0438\u0435 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043e"
                ],
                "vendor": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/kripto-pro/"
                ],
                "url": [
                  "https://store.softline.ru/kripto-pro/-197891/"
                ],
                "price": [
                  "24000"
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
                  "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: \u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043e\u0431\u043d\u043e\u0432\u043b\u0435\u043d\u0438\u0435 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "22268"
                ]
              }
            }
          },
          {
            "sku": "197895",
            "name": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 5.0 (\u041d\u043e\u043c\u0435\u0440 \u0415\u0420\u0420\u041f: 4332), \u041b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u043d\u0430 \u043e\u0431\u043d\u043e\u0432\u043b\u0435\u043d\u0438\u0435 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043e \u0432\u0435\u0440\u0441\u0438\u0438 5.0 \u043d\u0430 \u0441\u0435\u0440\u0432\u0435\u0440\u0435",
            "url": "https://store.softline.ru/kripto-pro/-197895/",
            "price": 24000.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f",
                "value": "\u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u041e\u0431\u043d\u043e\u0432\u043b\u0435\u043d\u0438\u0435",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: \u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043e\u0431\u043d\u043e\u0432\u043b\u0435\u043d\u0438\u0435 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "197895",
                "group_id": "22268",
                "available": "true"
              },
              "fields": {
                "name": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 5.0 (\u041d\u043e\u043c\u0435\u0440 \u0415\u0420\u0420\u041f: 4332), \u041b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u043d\u0430 \u043e\u0431\u043d\u043e\u0432\u043b\u0435\u043d\u0438\u0435 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043e \u0432\u0435\u0440\u0441\u0438\u0438 5.0 \u043d\u0430 \u0441\u0435\u0440\u0432\u0435\u0440\u0435"
                ],
                "vendor": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/kripto-pro/"
                ],
                "url": [
                  "https://store.softline.ru/kripto-pro/-197895/"
                ],
                "price": [
                  "24000"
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
                  "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: \u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043e\u0431\u043d\u043e\u0432\u043b\u0435\u043d\u0438\u0435 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "22268"
                ]
              }
            }
          },
          {
            "sku": "458204",
            "name": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043b\u044f Astra Linux SE, \u0421\u0435\u0440\u0442\u0438\u0444\u0438\u043a\u0430\u0442 \u043d\u0430 \u0431\u0430\u0437\u043e\u0432\u0443\u044e \u0442\u0435\u0445\u043d\u0438\u0447\u0435\u0441\u043a\u0443\u044e \u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0443 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 5.0 \u043a\u043b\u0430\u0441\u0441 \u041a\u04213",
            "url": "https://store.softline.ru/kripto-pro/-458204/",
            "price": 40675.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u0422\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430",
                "unit": null
              },
              {
                "name": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f",
                "value": "12 \u043c\u0435\u0441.",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: 12 \u043c\u0435\u0441. \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0442\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "458204",
                "group_id": "22268",
                "available": "true"
              },
              "fields": {
                "name": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043b\u044f Astra Linux SE, \u0421\u0435\u0440\u0442\u0438\u0444\u0438\u043a\u0430\u0442 \u043d\u0430 \u0431\u0430\u0437\u043e\u0432\u0443\u044e \u0442\u0435\u0445\u043d\u0438\u0447\u0435\u0441\u043a\u0443\u044e \u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0443 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 5.0 \u043a\u043b\u0430\u0441\u0441 \u041a\u04213"
                ],
                "vendor": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/kripto-pro/"
                ],
                "url": [
                  "https://store.softline.ru/kripto-pro/-458204/"
                ],
                "price": [
                  "40675"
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
                  "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: 12 \u043c\u0435\u0441. \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0442\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "22268"
                ]
              }
            }
          },
          {
            "sku": "365885",
            "name": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043b\u044f Astra Linux SE, \u0421\u0435\u0440\u0442\u0438\u0444\u0438\u043a\u0430\u0442 \u043d\u0430 \u0440\u0430\u0441\u0448\u0438\u0440\u0435\u043d\u043d\u0443\u044e \u0442\u0435\u0445\u043d\u0438\u0447\u0435\u0441\u043a\u0443\u044e \u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0443 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u043a\u043b\u0430\u0441\u0441 \u041a\u04213 \u043d\u0430",
            "url": "https://store.softline.ru/kripto-pro/-365885/",
            "price": 45750.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u0422\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430",
                "unit": null
              },
              {
                "name": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f",
                "value": "12 \u043c\u0435\u0441.",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: 12 \u043c\u0435\u0441. \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0442\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "365885",
                "group_id": "22268",
                "available": "true"
              },
              "fields": {
                "name": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043b\u044f Astra Linux SE, \u0421\u0435\u0440\u0442\u0438\u0444\u0438\u043a\u0430\u0442 \u043d\u0430 \u0440\u0430\u0441\u0448\u0438\u0440\u0435\u043d\u043d\u0443\u044e \u0442\u0435\u0445\u043d\u0438\u0447\u0435\u0441\u043a\u0443\u044e \u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0443 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u043a\u043b\u0430\u0441\u0441 \u041a\u04213 \u043d\u0430"
                ],
                "vendor": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/kripto-pro/"
                ],
                "url": [
                  "https://store.softline.ru/kripto-pro/-365885/"
                ],
                "price": [
                  "45750"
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
                  "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: 12 \u043c\u0435\u0441. \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0442\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "22268"
                ]
              }
            }
          },
          {
            "sku": "458227",
            "name": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043b\u044f Astra Linux SE, \u0421\u0435\u0440\u0442\u0438\u0444\u0438\u043a\u0430\u0442 \u043d\u0430 \u0440\u0430\u0441\u0448\u0438\u0440\u0435\u043d\u043d\u0443\u044e \u0442\u0435\u0445\u043d\u0438\u0447\u0435\u0441\u043a\u0443\u044e \u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0443 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u043a\u043b\u0430\u0441\u0441 \u041a\u04213 \u043d\u0430 \u043e\u0434\u043d\u043e\u043c",
            "url": "https://store.softline.ru/kripto-pro/-458227/",
            "price": 61000.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u0422\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430",
                "unit": null
              },
              {
                "name": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f",
                "value": "12 \u043c\u0435\u0441.",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: 12 \u043c\u0435\u0441. \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0442\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "458227",
                "group_id": "22268",
                "available": "true"
              },
              "fields": {
                "name": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043b\u044f Astra Linux SE, \u0421\u0435\u0440\u0442\u0438\u0444\u0438\u043a\u0430\u0442 \u043d\u0430 \u0440\u0430\u0441\u0448\u0438\u0440\u0435\u043d\u043d\u0443\u044e \u0442\u0435\u0445\u043d\u0438\u0447\u0435\u0441\u043a\u0443\u044e \u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0443 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u043a\u043b\u0430\u0441\u0441 \u041a\u04213 \u043d\u0430 \u043e\u0434\u043d\u043e\u043c"
                ],
                "vendor": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/kripto-pro/"
                ],
                "url": [
                  "https://store.softline.ru/kripto-pro/-458227/"
                ],
                "price": [
                  "61000"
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
                  "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: 12 \u043c\u0435\u0441. \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0442\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "22268"
                ]
              }
            }
          },
          {
            "sku": "365831",
            "name": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043b\u044f Astra Linux SE, \u0421\u0435\u0440\u0442\u0438\u0444\u0438\u043a\u0430\u0442 \u043d\u0430 \u0440\u0430\u0441\u0448\u0438\u0440\u0435\u043d\u043d\u0443\u044e \u043a\u0440\u0443\u0433\u043b\u043e\u0441\u0443\u0442\u043e\u0447\u043d\u0443\u044e \u0442\u0435\u0445\u043d\u0438\u0447\u0435\u0441\u043a\u0443\u044e \u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0443 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP",
            "url": "https://store.softline.ru/kripto-pro/-365831/",
            "price": 68125.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u0422\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430",
                "unit": null
              },
              {
                "name": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f",
                "value": "12 \u043c\u0435\u0441.",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: 12 \u043c\u0435\u0441. \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0442\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "365831",
                "group_id": "22268",
                "available": "true"
              },
              "fields": {
                "name": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043b\u044f Astra Linux SE, \u0421\u0435\u0440\u0442\u0438\u0444\u0438\u043a\u0430\u0442 \u043d\u0430 \u0440\u0430\u0441\u0448\u0438\u0440\u0435\u043d\u043d\u0443\u044e \u043a\u0440\u0443\u0433\u043b\u043e\u0441\u0443\u0442\u043e\u0447\u043d\u0443\u044e \u0442\u0435\u0445\u043d\u0438\u0447\u0435\u0441\u043a\u0443\u044e \u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0443 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP"
                ],
                "vendor": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/kripto-pro/"
                ],
                "url": [
                  "https://store.softline.ru/kripto-pro/-365831/"
                ],
                "price": [
                  "68125"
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
                  "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: 12 \u043c\u0435\u0441. \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0442\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "22268"
                ]
              }
            }
          },
          {
            "sku": "197956",
            "name": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 4.0 Lic (\u0434\u043b\u044f \u0438\u043d\u043e\u0441\u0442\u0440\u0430\u043d\u043d\u044b\u0445 \u043b\u0438\u0446, \u043d\u043e\u043c\u0435\u0440 \u0415\u0420\u0420\u041f: 515), \u041b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u043d\u0430 \u043f\u0440\u0430\u0432\u043e \u0438\u0441\u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u043d\u0438\u044f \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP",
            "url": "https://store.softline.ru/kripto-pro/-197956/",
            "price": 70000.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u041c\u043e\u0434\u0443\u043b\u044c",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043c\u043e\u0434\u0443\u043b\u044c \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "197956",
                "group_id": "22268",
                "available": "true"
              },
              "fields": {
                "name": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 4.0 Lic (\u0434\u043b\u044f \u0438\u043d\u043e\u0441\u0442\u0440\u0430\u043d\u043d\u044b\u0445 \u043b\u0438\u0446, \u043d\u043e\u043c\u0435\u0440 \u0415\u0420\u0420\u041f: 515), \u041b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u043d\u0430 \u043f\u0440\u0430\u0432\u043e \u0438\u0441\u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u043d\u0438\u044f \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP"
                ],
                "vendor": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/kripto-pro/"
                ],
                "url": [
                  "https://store.softline.ru/kripto-pro/-197956/"
                ],
                "price": [
                  "70000"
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
                  "\u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043c\u043e\u0434\u0443\u043b\u044c \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "22268"
                ]
              }
            }
          },
          {
            "sku": "197958",
            "name": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP 5.0: \u0441\u0435\u0440\u0432\u0435\u0440\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u0421\u041a\u0417\u0418",
            "url": "https://store.softline.ru/kripto-pro/-197958/",
            "price": 70000.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f",
                "value": "\u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u041f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u041f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u0442\u0435\u043b\u044c",
                "value": "\u042e\u0440\u043b\u0438\u0446\u043e",
                "unit": null
              },
              {
                "name": "\u042f\u0437\u044b\u043a \u0438\u043d\u0442\u0435\u0440\u0444\u0435\u0439\u0441\u0430",
                "value": "\u0410\u043d\u0433\u043b\u0438\u0439\u0441\u043a\u0438\u0439",
                "unit": null
              },
              {
                "name": "\u042f\u0437\u044b\u043a \u0438\u043d\u0442\u0435\u0440\u0444\u0435\u0439\u0441\u0430",
                "value": "\u0420\u0443\u0441\u0441\u043a\u0438\u0439",
                "unit": null
              },
              {
                "name": "\u041d\u0430\u0437\u043d\u0430\u0447\u0435\u043d\u0438\u0435",
                "value": "\u0421\u0435\u0440\u0432\u0435\u0440",
                "unit": null
              },
              {
                "name": "\u0420\u0430\u0437\u0440\u044f\u0434\u043d\u043e\u0441\u0442\u044c",
                "value": "32",
                "unit": "bit"
              },
              {
                "name": "\u0420\u0430\u0437\u0440\u044f\u0434\u043d\u043e\u0441\u0442\u044c",
                "value": "64",
                "unit": "bit"
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u042f\u0437\u044b\u043a \u0438\u043d\u0442\u0435\u0440\u0444\u0435\u0439\u0441\u0430: \u0430\u043d\u0433\u043b\u0438\u0439\u0441\u043a\u0438\u0439, \u0440\u0443\u0441\u0441\u043a\u0438\u0439 \u2022 \u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: \u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u0422\u0438\u043f \u043a\u043b\u0438\u0435\u043d\u0442\u0430: \u044e\u0440\u043b\u0438\u0446\u043e \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "197958",
                "group_id": "22268",
                "available": "true"
              },
              "fields": {
                "name": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP 5.0: \u0441\u0435\u0440\u0432\u0435\u0440\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u0421\u041a\u0417\u0418"
                ],
                "vendor": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/kripto-pro/"
                ],
                "url": [
                  "https://store.softline.ru/kripto-pro/-197958/"
                ],
                "price": [
                  "70000"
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
                  "\u042f\u0437\u044b\u043a \u0438\u043d\u0442\u0435\u0440\u0444\u0435\u0439\u0441\u0430: \u0430\u043d\u0433\u043b\u0438\u0439\u0441\u043a\u0438\u0439, \u0440\u0443\u0441\u0441\u043a\u0438\u0439 \u2022 \u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: \u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u0422\u0438\u043f \u043a\u043b\u0438\u0435\u043d\u0442\u0430: \u044e\u0440\u043b\u0438\u0446\u043e \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "22268"
                ]
              }
            }
          },
          {
            "sku": "25267",
            "name": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 4.0 (\u041d\u043e\u043c\u0435\u0440 \u0415\u0420\u0420\u041f: 515), \u041b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u043d\u0430 \u043f\u0440\u0430\u0432\u043e \u0438\u0441\u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u043d\u0438\u044f \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 4.0 \u043d\u0430 \u0441\u0435\u0440\u0432\u0435\u0440\u0435",
            "url": "https://store.softline.ru/kripto-pro/-25267/",
            "price": 70000.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f",
                "value": "\u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u041f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: \u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "25267",
                "group_id": "22268",
                "available": "true"
              },
              "fields": {
                "name": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 4.0 (\u041d\u043e\u043c\u0435\u0440 \u0415\u0420\u0420\u041f: 515), \u041b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u043d\u0430 \u043f\u0440\u0430\u0432\u043e \u0438\u0441\u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u043d\u0438\u044f \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 4.0 \u043d\u0430 \u0441\u0435\u0440\u0432\u0435\u0440\u0435"
                ],
                "vendor": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/kripto-pro/"
                ],
                "url": [
                  "https://store.softline.ru/kripto-pro/-25267/"
                ],
                "price": [
                  "70000"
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
                  "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: \u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "22268"
                ]
              }
            }
          },
          {
            "sku": "458223",
            "name": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043b\u044f Astra Linux SE, \u0421\u0435\u0440\u0442\u0438\u0444\u0438\u043a\u0430\u0442 \u043d\u0430 \u0440\u0430\u0441\u0448\u0438\u0440\u0435\u043d\u043d\u0443\u044e \u043a\u0440\u0443\u0433\u043b\u043e\u0441\u0443\u0442\u043e\u0447\u043d\u0443\u044e \u0442\u0435\u0445\u043d\u0438\u0447\u0435\u0441\u043a\u0443\u044e \u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0443 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP",
            "url": "https://store.softline.ru/kripto-pro/-458223/",
            "price": 91500.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u0422\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430",
                "unit": null
              },
              {
                "name": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f",
                "value": "12 \u043c\u0435\u0441.",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: 12 \u043c\u0435\u0441. \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0442\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "458223",
                "group_id": "22268",
                "available": "true"
              },
              "fields": {
                "name": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043b\u044f Astra Linux SE, \u0421\u0435\u0440\u0442\u0438\u0444\u0438\u043a\u0430\u0442 \u043d\u0430 \u0440\u0430\u0441\u0448\u0438\u0440\u0435\u043d\u043d\u0443\u044e \u043a\u0440\u0443\u0433\u043b\u043e\u0441\u0443\u0442\u043e\u0447\u043d\u0443\u044e \u0442\u0435\u0445\u043d\u0438\u0447\u0435\u0441\u043a\u0443\u044e \u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0443 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP"
                ],
                "vendor": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/kripto-pro/"
                ],
                "url": [
                  "https://store.softline.ru/kripto-pro/-458223/"
                ],
                "price": [
                  "91500"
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
                  "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: 12 \u043c\u0435\u0441. \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0442\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "22268"
                ]
              }
            }
          },
          {
            "sku": "458205",
            "name": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043b\u044f Astra Linux SE, \u0421\u0435\u0440\u0442\u0438\u0444\u0438\u043a\u0430\u0442 \u043d\u0430 \u0431\u0430\u0437\u043e\u0432\u0443\u044e \u0442\u0435\u0445\u043d\u0438\u0447\u0435\u0441\u043a\u0443\u044e \u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0443 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 5.0 \u043a\u043b\u0430\u0441\u0441 \u041a\u04213",
            "url": "https://store.softline.ru/kripto-pro/-458205/",
            "price": 122000.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u0422\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430",
                "unit": null
              },
              {
                "name": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f",
                "value": "12 \u043c\u0435\u0441.",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: 12 \u043c\u0435\u0441. \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0442\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "458205",
                "group_id": "22268",
                "available": "true"
              },
              "fields": {
                "name": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043b\u044f Astra Linux SE, \u0421\u0435\u0440\u0442\u0438\u0444\u0438\u043a\u0430\u0442 \u043d\u0430 \u0431\u0430\u0437\u043e\u0432\u0443\u044e \u0442\u0435\u0445\u043d\u0438\u0447\u0435\u0441\u043a\u0443\u044e \u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0443 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 5.0 \u043a\u043b\u0430\u0441\u0441 \u041a\u04213"
                ],
                "vendor": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/kripto-pro/"
                ],
                "url": [
                  "https://store.softline.ru/kripto-pro/-458205/"
                ],
                "price": [
                  "122000"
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
                  "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: 12 \u043c\u0435\u0441. \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0442\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "22268"
                ]
              }
            }
          },
          {
            "sku": "458218",
            "name": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043b\u044f Astra Linux SE, \u041b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u043d\u0430 \u043f\u0440\u0430\u0432\u043e \u0438\u0441\u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u043d\u0438\u044f \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 5.0 \u043a\u043b\u0430\u0441\u0441 \u041a\u04213 \u043d\u0430 \u0441\u0435\u0440\u0432\u0435\u0440\u0435",
            "url": "https://store.softline.ru/kripto-pro/-458218/",
            "price": 130000.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f",
                "value": "\u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u041f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: \u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Linpus Linux \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "458218",
                "group_id": "22268",
                "available": "true"
              },
              "fields": {
                "name": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043b\u044f Astra Linux SE, \u041b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u043d\u0430 \u043f\u0440\u0430\u0432\u043e \u0438\u0441\u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u043d\u0438\u044f \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 5.0 \u043a\u043b\u0430\u0441\u0441 \u041a\u04213 \u043d\u0430 \u0441\u0435\u0440\u0432\u0435\u0440\u0435"
                ],
                "vendor": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/kripto-pro/"
                ],
                "url": [
                  "https://store.softline.ru/kripto-pro/-458218/"
                ],
                "price": [
                  "130000"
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
                  "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: \u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Linpus Linux \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "22268"
                ]
              }
            }
          },
          {
            "sku": "458219",
            "name": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043b\u044f Astra Linux SE, \u041b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u043d\u0430 \u043f\u0440\u0430\u0432\u043e \u0438\u0441\u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u043d\u0438\u044f \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 5.0 \u043a\u043b\u0430\u0441\u0441 \u041a\u04213 \u0434\u043b\u044f \u043e\u0434\u043d\u043e\u0433\u043e",
            "url": "https://store.softline.ru/kripto-pro/-458219/",
            "price": 200000.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f",
                "value": "\u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u041f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: \u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "458219",
                "group_id": "22268",
                "available": "true"
              },
              "fields": {
                "name": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043b\u044f Astra Linux SE, \u041b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u043d\u0430 \u043f\u0440\u0430\u0432\u043e \u0438\u0441\u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u043d\u0438\u044f \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 5.0 \u043a\u043b\u0430\u0441\u0441 \u041a\u04213 \u0434\u043b\u044f \u043e\u0434\u043d\u043e\u0433\u043e"
                ],
                "vendor": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/kripto-pro/"
                ],
                "url": [
                  "https://store.softline.ru/kripto-pro/-458219/"
                ],
                "price": [
                  "200000"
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
                  "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: \u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "22268"
                ]
              }
            }
          },
          {
            "sku": "458206",
            "name": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043b\u044f Astra Linux SE, \u0421\u0435\u0440\u0442\u0438\u0444\u0438\u043a\u0430\u0442 \u043d\u0430 \u0431\u0430\u0437\u043e\u0432\u0443\u044e \u0442\u0435\u0445\u043d\u0438\u0447\u0435\u0441\u043a\u0443\u044e \u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0443 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 5.0 \u043a\u043b\u0430\u0441\u0441 \u041a\u04213",
            "url": "https://store.softline.ru/kripto-pro/-458206/",
            "price": 203337.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u0422\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430",
                "unit": null
              },
              {
                "name": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f",
                "value": "1 \u043c\u0435\u0441.",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: 1 \u043c\u0435\u0441. \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0442\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "458206",
                "group_id": "22268",
                "available": "true"
              },
              "fields": {
                "name": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043b\u044f Astra Linux SE, \u0421\u0435\u0440\u0442\u0438\u0444\u0438\u043a\u0430\u0442 \u043d\u0430 \u0431\u0430\u0437\u043e\u0432\u0443\u044e \u0442\u0435\u0445\u043d\u0438\u0447\u0435\u0441\u043a\u0443\u044e \u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0443 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 5.0 \u043a\u043b\u0430\u0441\u0441 \u041a\u04213"
                ],
                "vendor": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/kripto-pro/"
                ],
                "url": [
                  "https://store.softline.ru/kripto-pro/-458206/"
                ],
                "price": [
                  "203337"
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
                  "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: 1 \u043c\u0435\u0441. \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0442\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "22268"
                ]
              }
            }
          },
          {
            "sku": "458229",
            "name": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043b\u044f Astra Linux SE, \u0421\u0435\u0440\u0442\u0438\u0444\u0438\u043a\u0430\u0442 \u043d\u0430 \u0440\u0430\u0441\u0448\u0438\u0440\u0435\u043d\u043d\u0443\u044e \u0442\u0435\u0445\u043d\u0438\u0447\u0435\u0441\u043a\u0443\u044e \u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0443 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u043a\u043b\u0430\u0441\u0441 \u041a\u04213 \u043d\u0430 \u043e\u0434\u043d\u043e\u043c",
            "url": "https://store.softline.ru/kripto-pro/-458229/",
            "price": 203337.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u0422\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430",
                "unit": null
              },
              {
                "name": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f",
                "value": "12 \u043c\u0435\u0441.",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: 12 \u043c\u0435\u0441. \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0442\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "458229",
                "group_id": "22268",
                "available": "true"
              },
              "fields": {
                "name": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043b\u044f Astra Linux SE, \u0421\u0435\u0440\u0442\u0438\u0444\u0438\u043a\u0430\u0442 \u043d\u0430 \u0440\u0430\u0441\u0448\u0438\u0440\u0435\u043d\u043d\u0443\u044e \u0442\u0435\u0445\u043d\u0438\u0447\u0435\u0441\u043a\u0443\u044e \u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0443 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u043a\u043b\u0430\u0441\u0441 \u041a\u04213 \u043d\u0430 \u043e\u0434\u043d\u043e\u043c"
                ],
                "vendor": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/kripto-pro/"
                ],
                "url": [
                  "https://store.softline.ru/kripto-pro/-458229/"
                ],
                "price": [
                  "203337"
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
                  "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: 12 \u043c\u0435\u0441. \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0442\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "22268"
                ]
              }
            }
          },
          {
            "sku": "487264",
            "name": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP (\u0441\u0435\u0440\u0442\u0438\u0444\u0438\u043a\u0430\u0442 \u043d\u0430 \u0443\u0441\u0442\u0430\u043d\u043e\u0432\u043a\u0443 \u0438, \u0438\u043b\u0438 \u043e\u0431\u043d\u043e\u0432\u043b\u0435\u043d\u0438\u0435 \u041f\u041e \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e OCSP Server \u0438\u0437 \u0441\u043e\u0441\u0442\u0430\u0432\u0430 \u041f\u0410\u041a \u0421\u043b\u0443\u0436\u0431\u044b \u0423\u0426 \u0432\u0435\u0440\u0441\u0438\u0438 2.0,",
            "url": "https://store.softline.ru/kripto-pro/-487264/",
            "price": 223675.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u0424\u0438\u0437\u0438\u0447\u0435\u0441\u043a\u0438\u0439",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u0422\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430",
                "unit": null
              },
              {
                "name": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f",
                "value": "12 \u043c\u0435\u0441.",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u0444\u0438\u0437\u0438\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: 12 \u043c\u0435\u0441. \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0442\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "487264",
                "group_id": "22268",
                "available": "true"
              },
              "fields": {
                "name": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP (\u0441\u0435\u0440\u0442\u0438\u0444\u0438\u043a\u0430\u0442 \u043d\u0430 \u0443\u0441\u0442\u0430\u043d\u043e\u0432\u043a\u0443 \u0438, \u0438\u043b\u0438 \u043e\u0431\u043d\u043e\u0432\u043b\u0435\u043d\u0438\u0435 \u041f\u041e \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e OCSP Server \u0438\u0437 \u0441\u043e\u0441\u0442\u0430\u0432\u0430 \u041f\u0410\u041a \u0421\u043b\u0443\u0436\u0431\u044b \u0423\u0426 \u0432\u0435\u0440\u0441\u0438\u0438 2.0,"
                ],
                "vendor": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/kripto-pro/"
                ],
                "url": [
                  "https://store.softline.ru/kripto-pro/-487264/"
                ],
                "price": [
                  "223675"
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
                  "true"
                ],
                "pickup": [
                  "false"
                ],
                "description": [
                  "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: 12 \u043c\u0435\u0441. \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0442\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "22268"
                ]
              }
            }
          },
          {
            "sku": "458224",
            "name": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043b\u044f Astra Linux SE, \u0421\u0435\u0440\u0442\u0438\u0444\u0438\u043a\u0430\u0442 \u043d\u0430 \u0440\u0430\u0441\u0448\u0438\u0440\u0435\u043d\u043d\u0443\u044e \u043a\u0440\u0443\u0433\u043b\u043e\u0441\u0443\u0442\u043e\u0447\u043d\u0443\u044e \u0442\u0435\u0445\u043d\u0438\u0447\u0435\u0441\u043a\u0443\u044e \u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0443 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP",
            "url": "https://store.softline.ru/kripto-pro/-458224/",
            "price": 305000.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u0422\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430",
                "unit": null
              },
              {
                "name": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f",
                "value": "12 \u043c\u0435\u0441.",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: 12 \u043c\u0435\u0441. \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0442\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "458224",
                "group_id": "22268",
                "available": "true"
              },
              "fields": {
                "name": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043b\u044f Astra Linux SE, \u0421\u0435\u0440\u0442\u0438\u0444\u0438\u043a\u0430\u0442 \u043d\u0430 \u0440\u0430\u0441\u0448\u0438\u0440\u0435\u043d\u043d\u0443\u044e \u043a\u0440\u0443\u0433\u043b\u043e\u0441\u0443\u0442\u043e\u0447\u043d\u0443\u044e \u0442\u0435\u0445\u043d\u0438\u0447\u0435\u0441\u043a\u0443\u044e \u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0443 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP"
                ],
                "vendor": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/kripto-pro/"
                ],
                "url": [
                  "https://store.softline.ru/kripto-pro/-458224/"
                ],
                "price": [
                  "305000"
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
                  "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: 12 \u043c\u0435\u0441. \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0442\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "22268"
                ]
              }
            }
          },
          {
            "sku": "458231",
            "name": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043b\u044f Astra Linux SE, \u0421\u0435\u0440\u0442\u0438\u0444\u0438\u043a\u0430\u0442 \u043d\u0430 \u0440\u0430\u0441\u0448\u0438\u0440\u0435\u043d\u043d\u0443\u044e \u0442\u0435\u0445\u043d\u0438\u0447\u0435\u0441\u043a\u0443\u044e \u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0443 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u043a\u043b\u0430\u0441\u0441 \u041a\u04213 \u043d\u0430 \u043e\u0434\u043d\u043e\u043c",
            "url": "https://store.softline.ru/kripto-pro/-458231/",
            "price": 406675.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u0422\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430",
                "unit": null
              },
              {
                "name": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f",
                "value": "12 \u043c\u0435\u0441.",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: 12 \u043c\u0435\u0441. \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0442\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "458231",
                "group_id": "22268",
                "available": "true"
              },
              "fields": {
                "name": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043b\u044f Astra Linux SE, \u0421\u0435\u0440\u0442\u0438\u0444\u0438\u043a\u0430\u0442 \u043d\u0430 \u0440\u0430\u0441\u0448\u0438\u0440\u0435\u043d\u043d\u0443\u044e \u0442\u0435\u0445\u043d\u0438\u0447\u0435\u0441\u043a\u0443\u044e \u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0443 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u043a\u043b\u0430\u0441\u0441 \u041a\u04213 \u043d\u0430 \u043e\u0434\u043d\u043e\u043c"
                ],
                "vendor": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/kripto-pro/"
                ],
                "url": [
                  "https://store.softline.ru/kripto-pro/-458231/"
                ],
                "price": [
                  "406675"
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
                  "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: 12 \u043c\u0435\u0441. \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0442\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "22268"
                ]
              }
            }
          },
          {
            "sku": "458220",
            "name": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043b\u044f Astra Linux SE, \u041b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u043d\u0430 \u043f\u0440\u0430\u0432\u043e \u0438\u0441\u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u043d\u0438\u044f \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 5.0 \u043a\u043b\u0430\u0441\u0441 \u041a\u04213 \u0434\u043b\u044f \u043e\u0434\u043d\u043e\u0433\u043e",
            "url": "https://store.softline.ru/kripto-pro/-458220/",
            "price": 600000.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f",
                "value": "\u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u041f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: \u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "458220",
                "group_id": "22268",
                "available": "true"
              },
              "fields": {
                "name": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043b\u044f Astra Linux SE, \u041b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u043d\u0430 \u043f\u0440\u0430\u0432\u043e \u0438\u0441\u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u043d\u0438\u044f \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 5.0 \u043a\u043b\u0430\u0441\u0441 \u041a\u04213 \u0434\u043b\u044f \u043e\u0434\u043d\u043e\u0433\u043e"
                ],
                "vendor": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/kripto-pro/"
                ],
                "url": [
                  "https://store.softline.ru/kripto-pro/-458220/"
                ],
                "price": [
                  "600000"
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
                  "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: \u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "22268"
                ]
              }
            }
          },
          {
            "sku": "458225",
            "name": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043b\u044f Astra Linux SE, \u0421\u0435\u0440\u0442\u0438\u0444\u0438\u043a\u0430\u0442 \u043d\u0430 \u0440\u0430\u0441\u0448\u0438\u0440\u0435\u043d\u043d\u0443\u044e \u043a\u0440\u0443\u0433\u043b\u043e\u0441\u0443\u0442\u043e\u0447\u043d\u0443\u044e \u0442\u0435\u0445\u043d\u0438\u0447\u0435\u0441\u043a\u0443\u044e \u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0443 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP",
            "url": "https://store.softline.ru/kripto-pro/-458225/",
            "price": 610000.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u0422\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430",
                "unit": null
              },
              {
                "name": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f",
                "value": "12 \u043c\u0435\u0441.",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: 12 \u043c\u0435\u0441. \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0442\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "458225",
                "group_id": "22268",
                "available": "true"
              },
              "fields": {
                "name": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043b\u044f Astra Linux SE, \u0421\u0435\u0440\u0442\u0438\u0444\u0438\u043a\u0430\u0442 \u043d\u0430 \u0440\u0430\u0441\u0448\u0438\u0440\u0435\u043d\u043d\u0443\u044e \u043a\u0440\u0443\u0433\u043b\u043e\u0441\u0443\u0442\u043e\u0447\u043d\u0443\u044e \u0442\u0435\u0445\u043d\u0438\u0447\u0435\u0441\u043a\u0443\u044e \u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0443 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP"
                ],
                "vendor": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/kripto-pro/"
                ],
                "url": [
                  "https://store.softline.ru/kripto-pro/-458225/"
                ],
                "price": [
                  "610000"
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
                  "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: 12 \u043c\u0435\u0441. \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0442\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "22268"
                ]
              }
            }
          },
          {
            "sku": "509628",
            "name": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP (\u0441\u0435\u0440\u0442\u0438\u0444\u0438\u043a\u0430\u0442 \u043d\u0430 \u0440\u0430\u0441\u0448\u0438\u0440\u0435\u043d\u043d\u0443\u044e \u0442\u0435\u0445\u043d\u0438\u0447\u0435\u0441\u043a\u0443\u044e \u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0443 \u0421\u041a\u0417\u0418 \u0432\u0435\u0440\u0441\u0438\u0438 5.0 \u043a\u043b\u0430\u0441\u0441 \u041a\u04213 \u043d\u0430 \u043e\u0434\u043d\u043e\u043c TLS-\u0441\u0435\u0440\u0432\u0435\u0440\u0435 \u043d\u0430 2",
            "url": "https://store.softline.ru/kripto-pro/-509628/",
            "price": 813337.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u0424\u0438\u0437\u0438\u0447\u0435\u0441\u043a\u0438\u0439",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u0422\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430",
                "unit": null
              },
              {
                "name": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f",
                "value": "24 \u043c\u0435\u0441.",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u0444\u0438\u0437\u0438\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: 24 \u043c\u0435\u0441. \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0442\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "509628",
                "group_id": "22268",
                "available": "true"
              },
              "fields": {
                "name": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP (\u0441\u0435\u0440\u0442\u0438\u0444\u0438\u043a\u0430\u0442 \u043d\u0430 \u0440\u0430\u0441\u0448\u0438\u0440\u0435\u043d\u043d\u0443\u044e \u0442\u0435\u0445\u043d\u0438\u0447\u0435\u0441\u043a\u0443\u044e \u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0443 \u0421\u041a\u0417\u0418 \u0432\u0435\u0440\u0441\u0438\u0438 5.0 \u043a\u043b\u0430\u0441\u0441 \u041a\u04213 \u043d\u0430 \u043e\u0434\u043d\u043e\u043c TLS-\u0441\u0435\u0440\u0432\u0435\u0440\u0435 \u043d\u0430 2"
                ],
                "vendor": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/kripto-pro/"
                ],
                "url": [
                  "https://store.softline.ru/kripto-pro/-509628/"
                ],
                "price": [
                  "813337"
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
                  "true"
                ],
                "pickup": [
                  "false"
                ],
                "description": [
                  "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: 24 \u043c\u0435\u0441. \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0442\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "22268"
                ]
              }
            }
          },
          {
            "sku": "458221",
            "name": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043b\u044f Astra Linux SE, \u041b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u043d\u0430 \u043f\u0440\u0430\u0432\u043e \u0438\u0441\u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u043d\u0438\u044f \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 5.0 \u043a\u043b\u0430\u0441\u0441 \u041a\u04213 \u0434\u043b\u044f \u043e\u0434\u043d\u043e\u0433\u043e",
            "url": "https://store.softline.ru/kripto-pro/-458221/",
            "price": 1000000.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f",
                "value": "\u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u041f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: \u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "458221",
                "group_id": "22268",
                "available": "true"
              },
              "fields": {
                "name": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043b\u044f Astra Linux SE, \u041b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u043d\u0430 \u043f\u0440\u0430\u0432\u043e \u0438\u0441\u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u043d\u0438\u044f \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 5.0 \u043a\u043b\u0430\u0441\u0441 \u041a\u04213 \u0434\u043b\u044f \u043e\u0434\u043d\u043e\u0433\u043e"
                ],
                "vendor": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/kripto-pro/"
                ],
                "url": [
                  "https://store.softline.ru/kripto-pro/-458221/"
                ],
                "price": [
                  "1000000"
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
                  "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: \u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "22268"
                ]
              }
            }
          },
          {
            "sku": "458207",
            "name": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043b\u044f Astra Linux SE, \u0421\u0435\u0440\u0442\u0438\u0444\u0438\u043a\u0430\u0442 \u043d\u0430 \u0431\u0430\u0437\u043e\u0432\u0443\u044e \u0442\u0435\u0445\u043d\u0438\u0447\u0435\u0441\u043a\u0443\u044e \u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0443 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 5.0 \u043a\u043b\u0430\u0441\u0441 \u041a\u04213",
            "url": "https://store.softline.ru/kripto-pro/-458207/",
            "price": 1016675.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u0422\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430",
                "unit": null
              },
              {
                "name": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f",
                "value": "12 \u043c\u0435\u0441.",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: 12 \u043c\u0435\u0441. \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0442\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "458207",
                "group_id": "22268",
                "available": "true"
              },
              "fields": {
                "name": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043b\u044f Astra Linux SE, \u0421\u0435\u0440\u0442\u0438\u0444\u0438\u043a\u0430\u0442 \u043d\u0430 \u0431\u0430\u0437\u043e\u0432\u0443\u044e \u0442\u0435\u0445\u043d\u0438\u0447\u0435\u0441\u043a\u0443\u044e \u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0443 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 5.0 \u043a\u043b\u0430\u0441\u0441 \u041a\u04213"
                ],
                "vendor": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/kripto-pro/"
                ],
                "url": [
                  "https://store.softline.ru/kripto-pro/-458207/"
                ],
                "price": [
                  "1016675"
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
                  "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: 12 \u043c\u0435\u0441. \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0442\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "22268"
                ]
              }
            }
          },
          {
            "sku": "458226",
            "name": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043b\u044f Astra Linux SE, \u0421\u0435\u0440\u0442\u0438\u0444\u0438\u043a\u0430\u0442 \u043d\u0430 \u0440\u0430\u0441\u0448\u0438\u0440\u0435\u043d\u043d\u0443\u044e \u043a\u0440\u0443\u0433\u043b\u043e\u0441\u0443\u0442\u043e\u0447\u043d\u0443\u044e \u0442\u0435\u0445\u043d\u0438\u0447\u0435\u0441\u043a\u0443\u044e \u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0443 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP",
            "url": "https://store.softline.ru/kripto-pro/-458226/",
            "price": 2033337.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u0422\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430",
                "unit": null
              },
              {
                "name": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f",
                "value": "12 \u043c\u0435\u0441.",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: 12 \u043c\u0435\u0441. \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0442\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "458226",
                "group_id": "22268",
                "available": "true"
              },
              "fields": {
                "name": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043b\u044f Astra Linux SE, \u0421\u0435\u0440\u0442\u0438\u0444\u0438\u043a\u0430\u0442 \u043d\u0430 \u0440\u0430\u0441\u0448\u0438\u0440\u0435\u043d\u043d\u0443\u044e \u043a\u0440\u0443\u0433\u043b\u043e\u0441\u0443\u0442\u043e\u0447\u043d\u0443\u044e \u0442\u0435\u0445\u043d\u0438\u0447\u0435\u0441\u043a\u0443\u044e \u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0443 \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP"
                ],
                "vendor": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/kripto-pro/"
                ],
                "url": [
                  "https://store.softline.ru/kripto-pro/-458226/"
                ],
                "price": [
                  "2033337"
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
                  "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: 12 \u043c\u0435\u0441. \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u0442\u0435\u0445\u043f\u043e\u0434\u0434\u0435\u0440\u0436\u043a\u0430 \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "22268"
                ]
              }
            }
          },
          {
            "sku": "458222",
            "name": "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043b\u044f Astra Linux SE, \u041b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u043d\u0430 \u043f\u0440\u0430\u0432\u043e \u0438\u0441\u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u043d\u0438\u044f \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 5.0 \u043a\u043b\u0430\u0441\u0441 \u041a\u04213 \u0434\u043b\u044f \u043e\u0434\u043d\u043e\u0433\u043e",
            "url": "https://store.softline.ru/kripto-pro/-458222/",
            "price": 6000000.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f",
                "value": "\u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u041f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: \u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "458222",
                "group_id": "22268",
                "available": "true"
              },
              "fields": {
                "name": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0434\u043b\u044f Astra Linux SE, \u041b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u043d\u0430 \u043f\u0440\u0430\u0432\u043e \u0438\u0441\u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u043d\u0438\u044f \u0421\u041a\u0417\u0418 \u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e CSP \u0432\u0435\u0440\u0441\u0438\u0438 5.0 \u043a\u043b\u0430\u0441\u0441 \u041a\u04213 \u0434\u043b\u044f \u043e\u0434\u043d\u043e\u0433\u043e"
                ],
                "vendor": [
                  "\u041a\u0440\u0438\u043f\u0442\u043e\u041f\u0440\u043e"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/kripto-pro/"
                ],
                "url": [
                  "https://store.softline.ru/kripto-pro/-458222/"
                ],
                "price": [
                  "6000000"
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
                  "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: \u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "22268"
                ]
              }
            }
          }
        ],
        "selected_sku": "197905",
        "price": 1476.0,
        "url": "https://store.softline.ru/kripto-pro/-197905/",
        "picture": "https://img.softline.com/mcf/d49ffc5c73efa803ce946a44af21be99/ce8e763bfac8bce8ee02/scale-dec-168x168.png",
        "badges": [],
        "sources": []
      },
      {
        "product_key": "group:306539",
        "name": "AnyDesk",
        "vendor": "AnyDesk",
        "product_type": "\u0441\u043e\u0444\u0442",
        "category_ids": [
          "327030"
        ],
        "section": "\u041f\u043e\u043f\u0443\u043b\u044f\u0440\u043d\u043e\u0435 \u0432 \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0438",
        "explanation": "\u0420\u0435\u0437\u0435\u0440\u0432\u043d\u0430\u044f \u043f\u043e\u0434\u0431\u043e\u0440\u043a\u0430 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430; \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435 \u043d\u0435 \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u043e; \u0434\u0430\u043d\u043d\u044b\u0445 \u043e \u043f\u0440\u043e\u0434\u0430\u0436\u0430\u0445 \u043d\u0435\u0442.",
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
            "sku": "494431",
            "name": "AnyDesk (\u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f), Standard Additional Managed Devices (bundle of 100)",
            "url": "https://store.softline.ru/anydesk/-494431/",
            "price": 24586.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u041f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f",
                "unit": null
              },
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/75a5d1ac864b50385bddd2b472392dfe/8d63d64ad59e78d64302/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "494431",
                "group_id": "306539",
                "available": "true"
              },
              "fields": {
                "name": [
                  "AnyDesk (\u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f), Standard Additional Managed Devices (bundle of 100)"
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
                  "\u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "306539"
                ]
              }
            }
          },
          {
            "sku": "494432",
            "name": "AnyDesk (\u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f), Advanced Additional Managed Devices (bundle of 100)",
            "url": "https://store.softline.ru/anydesk/-494432/",
            "price": 24586.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u041f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f",
                "unit": null
              },
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/75a5d1ac864b50385bddd2b472392dfe/8d63d64ad59e78d64302/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "494432",
                "group_id": "306539",
                "available": "true"
              },
              "fields": {
                "name": [
                  "AnyDesk (\u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f), Advanced Additional Managed Devices (bundle of 100)"
                ],
                "vendor": [
                  "AnyDesk"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/anydesk/"
                ],
                "url": [
                  "https://store.softline.ru/anydesk/-494432/"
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
                  "\u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "306539"
                ]
              }
            }
          },
          {
            "sku": "402265",
            "name": "AnyDesk (\u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u043d\u0430 1 \u0433\u043e\u0434), Solo",
            "url": "https://store.softline.ru/anydesk/-402265/",
            "price": 37358.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u041f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f",
                "unit": null
              },
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f",
                "value": "12 \u043c\u0435\u0441.",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/75a5d1ac864b50385bddd2b472392dfe/8d63d64ad59e78d64302/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: 12 \u043c\u0435\u0441. \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "402265",
                "group_id": "306539",
                "available": "true"
              },
              "fields": {
                "name": [
                  "AnyDesk (\u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u043d\u0430 1 \u0433\u043e\u0434), Solo"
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
                  "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: 12 \u043c\u0435\u0441. \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "306539"
                ]
              }
            }
          },
          {
            "sku": "404144",
            "name": "AnyDesk (\u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f Custom Namespace), Standard",
            "url": "https://store.softline.ru/anydesk/-404144/",
            "price": 41738.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u041f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f",
                "unit": null
              },
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/75a5d1ac864b50385bddd2b472392dfe/8d63d64ad59e78d64302/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "404144",
                "group_id": "306539",
                "available": "true"
              },
              "fields": {
                "name": [
                  "AnyDesk (\u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f Custom Namespace), Standard"
                ],
                "vendor": [
                  "AnyDesk"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/anydesk/"
                ],
                "url": [
                  "https://store.softline.ru/anydesk/-404144/"
                ],
                "price": [
                  "41738"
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
                  "\u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "306539"
                ]
              }
            }
          },
          {
            "sku": "404142",
            "name": "AnyDesk (\u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f Additional Concurrent connection), Standard",
            "url": "https://store.softline.ru/anydesk/-404142/",
            "price": 49362.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u041f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f",
                "unit": null
              },
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/75a5d1ac864b50385bddd2b472392dfe/8d63d64ad59e78d64302/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "404142",
                "group_id": "306539",
                "available": "true"
              },
              "fields": {
                "name": [
                  "AnyDesk (\u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f Additional Concurrent connection), Standard"
                ],
                "vendor": [
                  "AnyDesk"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/anydesk/"
                ],
                "url": [
                  "https://store.softline.ru/anydesk/-404142/"
                ],
                "price": [
                  "49362"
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
                  "\u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "sales_notes": [
                  "\u041a\u043e\u043b-\u0432\u043e \u043e\u0442 1 \u0434\u043e 19 \u0448\u0442. "
                ],
                "group_id": [
                  "306539"
                ]
              }
            }
          },
          {
            "sku": "404143",
            "name": "AnyDesk (\u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f Additional Concurrent connection), Advanced",
            "url": "https://store.softline.ru/anydesk/-404143/",
            "price": 49362.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u041f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f",
                "unit": null
              },
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/75a5d1ac864b50385bddd2b472392dfe/8d63d64ad59e78d64302/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "404143",
                "group_id": "306539",
                "available": "true"
              },
              "fields": {
                "name": [
                  "AnyDesk (\u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f Additional Concurrent connection), Advanced"
                ],
                "vendor": [
                  "AnyDesk"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/anydesk/"
                ],
                "url": [
                  "https://store.softline.ru/anydesk/-404143/"
                ],
                "price": [
                  "49362"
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
                  "\u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "sales_notes": [
                  "\u041a\u043e\u043b-\u0432\u043e \u043e\u0442 1 \u0434\u043e 48 \u0448\u0442. "
                ],
                "group_id": [
                  "306539"
                ]
              }
            }
          },
          {
            "sku": "402266",
            "name": "AnyDesk (\u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u043d\u0430 1 \u0433\u043e\u0434), Standard",
            "url": "https://store.softline.ru/anydesk/-402266/",
            "price": 58008.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u041f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f",
                "unit": null
              },
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f",
                "value": "12 \u043c\u0435\u0441.",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/75a5d1ac864b50385bddd2b472392dfe/8d63d64ad59e78d64302/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: 12 \u043c\u0435\u0441. \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "402266",
                "group_id": "306539",
                "available": "true"
              },
              "fields": {
                "name": [
                  "AnyDesk (\u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u043d\u0430 1 \u0433\u043e\u0434), Standard"
                ],
                "vendor": [
                  "AnyDesk"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/anydesk/"
                ],
                "url": [
                  "https://store.softline.ru/anydesk/-402266/"
                ],
                "price": [
                  "58008"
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
                  "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: 12 \u043c\u0435\u0441. \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "306539"
                ]
              }
            }
          },
          {
            "sku": "404145",
            "name": "AnyDesk (\u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f Custom Namespace), Advanced",
            "url": "https://store.softline.ru/anydesk/-404145/",
            "price": 68421.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u041f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f",
                "unit": null
              },
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/75a5d1ac864b50385bddd2b472392dfe/8d63d64ad59e78d64302/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "404145",
                "group_id": "306539",
                "available": "true"
              },
              "fields": {
                "name": [
                  "AnyDesk (\u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f Custom Namespace), Advanced"
                ],
                "vendor": [
                  "AnyDesk"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/anydesk/"
                ],
                "url": [
                  "https://store.softline.ru/anydesk/-404145/"
                ],
                "price": [
                  "68421"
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
                  "\u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "306539"
                ]
              }
            }
          },
          {
            "sku": "494433",
            "name": "AnyDesk (\u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f), Standard Remote Workers (bundle of 10)",
            "url": "https://store.softline.ru/anydesk/-494433/",
            "price": 98724.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u041f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f",
                "unit": null
              },
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/75a5d1ac864b50385bddd2b472392dfe/8d63d64ad59e78d64302/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "494433",
                "group_id": "306539",
                "available": "true"
              },
              "fields": {
                "name": [
                  "AnyDesk (\u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f), Standard Remote Workers (bundle of 10)"
                ],
                "vendor": [
                  "AnyDesk"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/anydesk/"
                ],
                "url": [
                  "https://store.softline.ru/anydesk/-494433/"
                ],
                "price": [
                  "98724"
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
                  "\u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "306539"
                ]
              }
            }
          },
          {
            "sku": "494434",
            "name": "AnyDesk (\u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f), Advanced Remote Workers (bundle of 10)",
            "url": "https://store.softline.ru/anydesk/-494434/",
            "price": 98772.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u041f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f",
                "unit": null
              },
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/75a5d1ac864b50385bddd2b472392dfe/8d63d64ad59e78d64302/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "494434",
                "group_id": "306539",
                "available": "true"
              },
              "fields": {
                "name": [
                  "AnyDesk (\u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f), Advanced Remote Workers (bundle of 10)"
                ],
                "vendor": [
                  "AnyDesk"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/anydesk/"
                ],
                "url": [
                  "https://store.softline.ru/anydesk/-494434/"
                ],
                "price": [
                  "98772"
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
                  "\u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "306539"
                ]
              }
            }
          },
          {
            "sku": "402267",
            "name": "AnyDesk (\u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u043d\u0430 1 \u0433\u043e\u0434), Advanced",
            "url": "https://store.softline.ru/anydesk/-402267/",
            "price": 127468.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0422\u0438\u043f \u043e\u0440\u0433\u0430\u043d\u0438\u0437\u0430\u0446\u0438\u0438",
                "value": "\u041a\u043e\u043c\u043c\u0435\u0440\u0447\u0435\u0441\u043a\u0430\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "\u041f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f",
                "unit": null
              },
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f",
                "value": "12 \u043c\u0435\u0441.",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/75a5d1ac864b50385bddd2b472392dfe/8d63d64ad59e78d64302/scale-dec-168x168.png",
            "vendor_code": null,
            "description": "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: 12 \u043c\u0435\u0441. \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "402267",
                "group_id": "306539",
                "available": "true"
              },
              "fields": {
                "name": [
                  "AnyDesk (\u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u043d\u0430 1 \u0433\u043e\u0434), Advanced"
                ],
                "vendor": [
                  "AnyDesk"
                ],
                "vendorUrl": [
                  "https://store.softline.ru/anydesk/"
                ],
                "url": [
                  "https://store.softline.ru/anydesk/-402267/"
                ],
                "price": [
                  "127468"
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
                  "\u0421\u0440\u043e\u043a \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f: 12 \u043c\u0435\u0441. \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438: \u043f\u043e\u043b\u043d\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
                ],
                "group_id": [
                  "306539"
                ]
              }
            }
          }
        ],
        "selected_sku": "494431",
        "price": 24586.0,
        "url": "https://store.softline.ru/anydesk/-494431/",
        "picture": "https://img.softline.com/mcf/75a5d1ac864b50385bddd2b472392dfe/8d63d64ad59e78d64302/scale-dec-168x168.png",
        "badges": [],
        "sources": []
      },
      {
        "product_key": "group:391338",
        "name": "Microsoft Office 2024 \u0434\u043b\u044f \u0434\u043e\u043c\u0430 \u0438 \u0431\u0438\u0437\u043d\u0435\u0441\u0430",
        "vendor": "Microsoft Corporation",
        "product_type": "\u0441\u043e\u0444\u0442",
        "category_ids": [
          "1145"
        ],
        "section": "\u041f\u043e\u043f\u0443\u043b\u044f\u0440\u043d\u043e\u0435 \u0432 \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0438",
        "explanation": "\u0420\u0435\u0437\u0435\u0440\u0432\u043d\u0430\u044f \u043f\u043e\u0434\u0431\u043e\u0440\u043a\u0430 \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430; \u0441\u043e\u0432\u043f\u0430\u0434\u0435\u043d\u0438\u0435 \u043d\u0435 \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u043e; \u0434\u0430\u043d\u043d\u044b\u0445 \u043e \u043f\u0440\u043e\u0434\u0430\u0436\u0430\u0445 \u043d\u0435\u0442.",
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
            "sku": "473582",
            "name": "Microsoft Office \u0434\u043b\u044f \u0434\u043e\u043c\u0430 \u0438 \u0431\u0438\u0437\u043d\u0435\u0441\u0430 2024, \u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u043d\u0430 1 \u041f\u041a, \u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f",
            "url": "https://store.softline.ru/microsoft/ep2-06605-473582/",
            "price": 36584.0,
            "oldprice": null,
            "currency": "RUR",
            "available": true,
            "params": [
              {
                "name": "\u0421\u043f\u043e\u0441\u043e\u0431 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u044b\u0439",
                "unit": null
              },
              {
                "name": "\u042f\u0437\u044b\u043a \u0438\u043d\u0442\u0435\u0440\u0444\u0435\u0439\u0441\u0430",
                "value": "\u0420\u0443\u0441\u0441\u043a\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438",
                "value": "Full",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u0440\u043e\u0434\u0443\u043a\u0442\u0430",
                "value": "\u0441\u043e\u0444\u0442",
                "unit": null
              },
              {
                "name": "\u0422\u0438\u043f \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438",
                "value": "\u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f",
                "unit": null
              }
            ],
            "picture": "https://img.softline.com/mcf/9750454e02f952df82b7e776ce69c4a1/c7e8967111894c7e8d01/scale-dec-168x168.jpg",
            "vendor_code": "EP2-06605",
            "description": "\u042f\u0437\u044b\u043a \u0438\u043d\u0442\u0435\u0440\u0444\u0435\u0439\u0441\u0430: \u0440\u0443\u0441\u0441\u043a\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442.",
            "raw_fields": {
              "attributes": {
                "id": "473582",
                "group_id": "391338",
                "available": "true"
              },
              "fields": {
                "name": [
                  "Microsoft Office \u0434\u043b\u044f \u0434\u043e\u043c\u0430 \u0438 \u0431\u0438\u0437\u043d\u0435\u0441\u0430 2024, \u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043d\u043d\u0430\u044f \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u044f \u043d\u0430 1 \u041f\u041a, \u0431\u0435\u0441\u0441\u0440\u043e\u0447\u043d\u0430\u044f"
                ],
                "vendor": [
                  "\u041f\u0440\u043e\u0433\u0440\u0430\u043c\u043c\u044b \u0438 \u043b\u0438\u0446\u0435\u043d\u0437\u0438\u0438 Microsoft Corporation"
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
                  "\u042f\u0437\u044b\u043a \u0438\u043d\u0442\u0435\u0440\u0444\u0435\u0439\u0441\u0430: \u0440\u0443\u0441\u0441\u043a\u0430\u044f \u0432\u0435\u0440\u0441\u0438\u044f \u2022 \u041f\u043b\u0430\u0442\u0444\u043e\u0440\u043c\u0430: Windows \u2022 \u041c\u0438\u043d\u0438\u043c\u0430\u043b\u044c\u043d\u0430\u044f \u043f\u043e\u043a\u0443\u043f\u043a\u0430: \u043e\u0442 1 \u0448\u0442."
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
    "relevant_count": 2,
    "catalog": {
      "label": "\u041f\u0435\u0440\u0435\u0434\u0430\u043d\u043d\u044b\u0439 \u0441\u043d\u0438\u043c\u043e\u043a \u043a\u0430\u0442\u0430\u043b\u043e\u0433\u0430",
      "fixture": false,
      "count": 5
    }
  }
}
```

## site-literal-or-boundary-18

200; exact query echoed; unavailable_missing with no source/date or observed rows in this empty temporary cache.

```json
{
  "case": "site-literal-or-boundary-18",
  "expected": "200; exact query echoed; unavailable_missing with no source/date or observed rows in this empty temporary cache.",
  "path": "/search",
  "parameters": {
    "q": "%00%26sku%3D197905",
    "mode": "site"
  },
  "status": 200,
  "actual": {
    "query": "%00%26sku%3D197905",
    "understanding": {},
    "results": [],
    "recommendations": [],
    "baseline": {
      "status": "unavailable_missing",
      "reason": "\u041d\u0435\u0442 \u0441\u043e\u0445\u0440\u0430\u043d\u0451\u043d\u043d\u043e\u0433\u043e \u0441\u043d\u0438\u043c\u043a\u0430 \u0434\u043b\u044f \u044d\u0442\u043e\u0433\u043e \u0437\u0430\u043f\u0440\u043e\u0441\u0430",
      "source": null,
      "date": null,
      "original_status": null
    }
  }
}
```

## site-literal-or-boundary-1000

200; exact query echoed; unavailable_missing with no source/date or observed rows in this empty temporary cache.

```json
{
  "case": "site-literal-or-boundary-1000",
  "expected": "200; exact query echoed; unavailable_missing with no source/date or observed rows in this empty temporary cache.",
  "path": "/search",
  "parameters": {
    "q": "\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea",
    "mode": "site"
  },
  "status": 200,
  "actual": {
    "query": "\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea\ud83e\uddea",
    "understanding": {},
    "results": [],
    "recommendations": [],
    "baseline": {
      "status": "unavailable_missing",
      "reason": "\u041d\u0435\u0442 \u0441\u043e\u0445\u0440\u0430\u043d\u0451\u043d\u043d\u043e\u0433\u043e \u0441\u043d\u0438\u043c\u043a\u0430 \u0434\u043b\u044f \u044d\u0442\u043e\u0433\u043e \u0437\u0430\u043f\u0440\u043e\u0441\u0430",
      "source": null,
      "date": null,
      "original_status": null
    }
  }
}
```
