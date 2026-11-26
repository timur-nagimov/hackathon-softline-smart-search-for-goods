# T-1303: failed rebuild cleanup with a completed index

Current observation: **all fifteen unchanged independent cases pass after the
reviewed T-1314 repair**. The original three nested-scalar failures and their
complete outputs below remain historical evidence. These are fixture-bound
observations, not full-population quality/performance or crash-durability claims.
This audit owns only this report and `tests/test_audit_rebuild_interrupt.py`.

## Post-repair replay, 2026-11-27

- Integrated reviewed `origin/main`:
  `b90c404f9b9f756b3f0a9c90e27d14eb5cc9887f`, through task merge
  `2f4dbb289e0abc5e748878d1a7d1669e7e3bb9b0`.
- Actual hostname: `10.211.59.139-vpn.dhcp.yndx.net`; checkout:
  `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1303-e2-a2`.
  This hostname is identified as R1002 in the current T-1355 recovery record.
- Observed runtime: macOS 26.3.1 arm64, CPython 3.14.7, SQLite 3.53.4,
  lxml 6.1.3, pytest 9.2.0.
- Command: `uv run --offline --no-sync pytest -q -s tests/test_audit_rebuild_interrupt.py`.
  Complete pytest result: **15 passed in 1.86s**, exit 0.
- `uv run --offline --no-sync ruff check tests/test_audit_rebuild_interrupt.py`:
  `All checks passed!`, exit 0.
- `git diff 958dbb1 -- tests/test_audit_rebuild_interrupt.py`: empty. All original
  assertions, including the three previously failing rejection controls, are unchanged.

All eleven rejection/fault records printed `status="rejected"`, `preserved=true`,
`cleanup=true`, `recovery=true`, and prior source SHA-256
`e65b8ea587c3fe636c3ac20db8eac7285e09c756081e3e13a366760e61a65659`.
Their prior products SHA-256 was
`7ac59521a0ae044b2937c696daea4dc32e3827eb08a3ac44d3b0bb53100cff45`,
and prior SQLite SHA-256 was
`3a2e92d4508f5289f2c4cafe6a6c20c6de7fd7b60bc4ae5ee531d4f71a956428`.
The remaining complete per-record fields are transcribed here; metadata hashes
are trial-specific because metadata includes temporary paths and resource readings.

| Case | Exception | Complete message | Prior metadata SHA-256 |
| --- | --- | --- | --- |
| negative-fraction | ValueError | `Invalid catalogue price: '-0.01'` | `981e5a6d74705ffb5bcd85e7ac9ede0acb435d8171e5f3a0004be91ec174a4ea` |
| overflow-oldprice | ValueError | `Invalid catalogue price: '1e9999'` | `0eb0ead073697e47588037d1b939b3d63126ef25bd9b48c518f230989dcaa7a5` |
| comma-amount | ValueError | `could not convert string to float: '12,34'` | `226ff033f39fb7332ba642cb5a0a7827845091304bb4a69b57762d9602b9a943` |
| nested-price | ValueError | `Nested XML markup in scalar <price> in offer id='57805'; expected literal or CDATA text` | `952cdae126781148f06aab1bca19f7e856192dfc5453cbd3ad0b7ae97e9c9f45` |
| nested-currency | ValueError | `Nested XML markup in scalar <currencyId> in offer id='57805'; expected literal or CDATA text` | `1e11edee022c34e361166ab93bea792c45f928fb7c3343f6eb0447f751dfd856` |
| nested-param | ValueError | `Nested XML markup in scalar <param> name='Разрядность' in offer id='57805'; expected literal or CDATA text` | `df7df57df045ef8f6cb5f41e479ad413a601d0df5bfdfcee12bc58076906ea45` |
| late-control-character | XMLSyntaxError | `PCDATA invalid Char value 1, line 2, column 108914 (synthetic-late-control.xml, line 2)` | `83aec82e8f6c3e625182424618959bc96fa6f9cfa2ff36066118a5adba5ceebf` |
| json | OSError | `synthetic JSON partial write failure` | `29140f8bc1bca51357a66dc7017110839d17d905eeb99acdbbc42ae5f88f38eb` |
| metadata | OSError | `synthetic metadata partial write failure` | `7a38ed46eb562f568f56382e3ab562c4b71c5a4482435eded55f03d3c26e9906` |
| sqlite-commit | OperationalError | `synthetic SQLite transaction exit failure` | `e3e70dd2ab3411c906e92a10a27e11a5da084ab3c9f1143d0838f74e1109a868` |
| sqlite-close | OperationalError | `synthetic SQLite close boundary failure` | `7d14cc4ed0ec27c4d1da46bd4bb1476b92d6bf1967cd1b0957514871db4e6ac8` |

The genuine positive case passed exact names, URLs, currency, ordered/repeated
parameters and zero-price handling for all three original SKUs, followed by a
successful second build. Each of the three companion corruption controls also
passed by detecting its altered file. The public builder/load entry points,
SQLite integrity/identity, unchanged source hashes, prior generation retention
and staging cleanup assertions all completed before each printed observation.

A1 is verified for these bounded inputs. A2's dedicated regression boundary is
verified; **its unfiltered canonical requirement remains unverified**. No full
check was launched in this continuation: contract #3731 and lead #3740 require
separate actual-runner admission after the T-1355 recovery/current-main gate.
Lead #3776 confirmed the bounded continuation is complete, queued the canonical
slot after authoritative current-main green, and directed a scheduling block.
The recovered executor and this focused pass do not establish canonical success.
No install, server, full-feed run, production change or test change was made.

## Historical initial revision, runtime and reproducibility

- Observed production revision: `e34b26438f4332638a120a73b070df3d977b3173`.
- Runtime: macOS 26.3.1 arm64, CPython 3.14.7, SQLite 3.53.4,
  lxml 6.1.3, pytest 9.2.0. Locked dependencies installed with
  `bash scripts/install.sh` (exit 0).
- Initial command: `uv run --offline --no-sync pytest -q -s tests/test_audit_rebuild_interrupt.py`.
  Result: **3 failed, 12 passed in 0.95s**, exit 1. All three failures are
  `Failed: DID NOT RAISE ValueError` for nested price/currency/parameter cases.
- Canonical unfiltered check: `bash scripts/check.sh` launched on audit commit
  `3a09125ace38392a696680b39c77b24bbfec36ec`; ruff passes and pytest collects
  4,519 items. No completed/passing result at handoff; repair is still required.
- `git fetch origin main` and `git merge origin/main --no-edit`: already up to date.
  Dedicated ruff and `git diff --check` pass. Whole owned diff reviewed.

The tests construct temporary consumer-owned XML copies containing unchanged
committed fixture rows 504, 2467 and 57805, all original categories, and original
document order. Fixture SHA-256 is checked against committed provenance:
`33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678`.
The generated three-row XML SHA-256 is
`e65b8ea587c3fe636c3ac20db8eac7285e09c756081e3e13a366760e61a65659`.
No external data is fetched, catalogue/frozen labels are unchanged, and aliases
are explicitly absent to isolate input/storage boundaries.

Run the same command above on a fresh checkout after installation. `-s` prints
the full exception messages and prior source/artifact digests for passing negative
cases, after all preservation, cleanup and recovery assertions have completed.
Metadata hashes vary with paths/resource observations; equality is checked within
each trial, never against a different trial's metadata hash.

## Independent expected behavior and actual observations

For every rejected input or injected error, the independently specified oracle is:
an exception identifies the invalid value/shape or injected operation; `.current`
and the products/SQLite/metadata file bytes remain identical; a public
`load_products` and read-only FTS integrity/identity check still agree; directory
entries show no new staging directory/link/journal; source file hashes remain
unchanged; a subsequent valid public `build_index` publishes a different completed
generation and retains the prior generation's unchanged files. The implementation
is exercised directly, not reimplemented. SQLite checks use the documented schema.

| Case | Explicit input/control | Expected | Initial actual output/status |
| --- | --- | --- | --- |
| Negative fraction | SKU 57805 `price=-0.01` | Reject finite negative amount | `ValueError: Invalid catalogue price: '-0.01'`; preserved/cleaned/recovered |
| Overflow oldprice | SKU 57805 `oldprice=1e9999` | Reject nonfinite converted amount | `ValueError: Invalid catalogue price: '1e9999'`; preserved/cleaned/recovered |
| Comma amount | SKU 57805 `price=12,34` | Reject unsupported number syntax | `ValueError: could not convert string to float: '12,34'`; preserved/cleaned/recovered |
| Nested price | SKU 57805 `<price><synthetic-value>64</synthetic-value></price>` | Reject unsupported scalar shape, preserve old generation | **Success; new generation; price null and raw price empty; 64 lost** |
| Nested currency | SKU 57805 `<currencyId><synthetic-value>EUR</synthetic-value></currencyId>` | Reject unsupported scalar shape, preserve old generation | **Success; new generation; currency RUR and raw currency empty; EUR lost** |
| Nested parameter | SKU 57805 `<param name="Разрядность" unit="bit"><synthetic-value>64</synthetic-value></param>` | Reject unsupported scalar shape, preserve old generation | **Success; new generation; parameter value empty; 64 lost** |
| Late XML control | All three genuine offers complete, then 80,007-byte comment followed by byte `0x01` before `</offers>` | Reject illegal XML 1.0 character after streaming beyond initial buffer | `XMLSyntaxError: PCDATA invalid Char value 1, line 2, column 108914 (synthetic-late-control.xml, line 2)`; preserved/cleaned/recovered |
| Staged JSON write | Real first product serialized, then partial second object written/flushed and `OSError` raised | Propagate, discard partial staging | `OSError: synthetic JSON partial write failure`; preserved/cleaned/recovered |
| Staged metadata write | Real JSON and SQLite written, then first 23 metadata characters written and `OSError` raised | Propagate, discard partial staging | `OSError: synthetic metadata partial write failure`; preserved/cleaned/recovered |
| SQLite commit boundary | Real FTS contains three rows; synthetic context exit rolls back/closes and raises | Propagate, discard staging | `OperationalError: synthetic SQLite transaction exit failure`; preserved/cleaned/recovered |
| SQLite close boundary | Real FTS commit and explicit close complete; synthetic context exit then raises | Propagate, discard staging | `OperationalError: synthetic SQLite close boundary failure`; preserved/cleaned/recovered |
| Genuine positive | Original three-row copy; repeated licence types on 2467, bit unit on 57805, original zero-price amounts | Exact source name/URL/currency/ordered parameter roundtrip, null prices, repeatable valid build | Pass; 3 products, 3 variants; repeated values `Продление`, `Подписка CSP` preserved |
| Oracle controls (3) | Append labelled synthetic corruption separately to products, SQLite and metadata | Preservation oracle detects every changed companion | Each raises `AssertionError: artifacts changed` as required |

The JSON/metadata/SQLite faults operate only inside temporary staged writes. The
SQLite subclass invokes real database operations and closes its handle before
raising; this is a deterministic exception-boundary control, not proof of native
SQLite close failure, OS disk exhaustion, process termination or power loss.
Existing tests already cover malformed XML truncation/mismatch/entities, SQLite
connect failure and publication replacement. This audit adds the illegal control
character tail, nested scalar shapes, distinct invalid amounts and failures after
real staged data exists. It adds no benchmark.

## Source-backed defect and handoff

All three altered shape controls derive from genuine SKU **57805**, product
`group:58327`, name `ByStorm Software FileSure Defend Windows (версия Workstation), 1 пользователь`,
URL `https://store.softline.ru/bystorm/fdwlist-57805/`.
The unmodified source has price/oldprice `0.00`, currency `RUR`, and
`<param name="Разрядность" unit="bit">32</param>`; only the stated copied element
changes in each control. These mutations are synthetic and assert nothing about
malformed rows in the original feed.

The expected rejection follows the scalar Product/Variant/Parameter contract and
the requirement to preserve source SKU parameters/amounts/currency. The public
builder must not silently flatten child content or replace a nonempty nested
currency with an unrelated default. At the initial revision, `src/search/feed.py`
`_variant` read only `.text`/`findtext`; none of these three controls raised. This
was source value loss, not a request for a new currency whitelist or price-locale policy.

The dedicated test kept the rejection assertion enabled. T-1314 was formally
assigned the parser repair (agflow #2893/#2894), following the finding in #2883.
The lead initially requested blocking this audit to free capacity for that repair,
then integrating it and rerunning the dedicated suite and canonical command.
The post-repair section above supersedes this historical failure status.
No production file, existing test, shared configuration or wiring line was edited.

### Initial complete relevant outputs for shape controls

The records below are captured from the failed tests' actual published files.
`$CASE_DIR` replaces only each temporary absolute directory; values, output
metadata and full selected variant are otherwise unchanged. A successful build
returns the same mapping as its published metadata. No exception was raised.

```json
{
  "actual": {
    "current": "../.index-2c7570_u",
    "metadata": {
      "catalog_date": "2026-11-25 14:12",
      "elapsed_seconds": 0.010321708861738443,
      "fts_weights": [
        0.0,
        10.0,
        5.0,
        3.0,
        2.0,
        1.0
      ],
      "knowledge": {
        "alias_count": 0,
        "aliases_available": false,
        "indexed_alias_count": 0,
        "path": "$CASE_DIR/absent-aliases.yaml",
        "status": "missing"
      },
      "peak_rss_bytes": 96141312,
      "products": 3,
      "products_by_type": {
        "софт": 3
      },
      "source": "$CASE_DIR/synthetic-nested-price.xml",
      "source_bytes": 34110,
      "source_sha256": "695d6c7a62788ff6a670adf9c6e5b6c1c7404c044f9be776e85125cb8d4b6922",
      "variants": 3
    },
    "selected_variant": {
      "available": false,
      "currency": "RUR",
      "description": "Язык интерфейса: английский • Платформа: Windows • Тип лицензии: полная версия • К-во пользователей: 1 • Минимальная покупка: от 1 до 1 шт.",
      "name": "ByStorm Software FileSure Defend Windows (версия Workstation), 1 пользователь",
      "oldprice": null,
      "params": [
        {
          "name": "Способ доставки",
          "unit": null,
          "value": "Электронный"
        },
        {
          "name": "Тип лицензии",
          "unit": null,
          "value": "Полная версия"
        },
        {
          "name": "Тип организации",
          "unit": null,
          "value": "Коммерческая"
        },
        {
          "name": "Разрядность",
          "unit": "bit",
          "value": "32"
        },
        {
          "name": "Язык интерфейса",
          "unit": null,
          "value": "Английский"
        },
        {
          "name": "К-во пользователей до",
          "unit": null,
          "value": "1"
        },
        {
          "name": "Тип продукта",
          "unit": null,
          "value": "софт"
        },
        {
          "name": "Тип поставки",
          "unit": null,
          "value": "электронная"
        }
      ],
      "picture": "https://img.softline.com/mcf/a0de4c76605e5ef2026e01852d5d4896/cb0cb5d31db28cb0d001/scale-dec-168x168.jpg",
      "price": null,
      "raw_fields": {
        "attributes": {
          "available": "false",
          "group_id": "58327",
          "id": "57805"
        },
        "fields": {
          "categoryId": [
            "687"
          ],
          "currencyId": [
            "RUR"
          ],
          "delivery": [
            "false"
          ],
          "description": [
            "Язык интерфейса: английский • Платформа: Windows • Тип лицензии: полная версия • К-во пользователей: 1 • Минимальная покупка: от 1 до 1 шт."
          ],
          "group_id": [
            "58327"
          ],
          "name": [
            "ByStorm Software FileSure Defend Windows (версия Workstation), 1 пользователь"
          ],
          "oldprice": [
            "0.00"
          ],
          "pickup": [
            "false"
          ],
          "picture": [
            "https://img.softline.com/mcf/a0de4c76605e5ef2026e01852d5d4896/cb0cb5d31db28cb0d001/scale-dec-168x168.jpg"
          ],
          "price": [
            ""
          ],
          "sales_notes": [
            "Кол-во от 1 до 1 шт. "
          ],
          "url": [
            "https://store.softline.ru/bystorm/fdwlist-57805/"
          ],
          "vendor": [
            "ByStorm Software"
          ],
          "vendorUrl": [
            "https://store.softline.ru/bystorm/"
          ]
        }
      },
      "sku": "57805",
      "url": "https://store.softline.ru/bystorm/fdwlist-57805/",
      "vendor_code": null
    },
    "status": "success"
  },
  "case": "synthetic-nested-price",
  "expected": {
    "exception": "ValueError",
    "generation": ".index-kziupb8y",
    "unchanged_artifacts": true
  },
  "input_element": "<price><synthetic-value>64</synthetic-value></price>"
}
```

```json
{
  "actual": {
    "current": "../.index-5og7pwpe",
    "metadata": {
      "catalog_date": "2026-11-25 14:12",
      "elapsed_seconds": 0.0030412080232053995,
      "fts_weights": [
        0.0,
        10.0,
        5.0,
        3.0,
        2.0,
        1.0
      ],
      "knowledge": {
        "alias_count": 0,
        "aliases_available": false,
        "indexed_alias_count": 0,
        "path": "$CASE_DIR/absent-aliases.yaml",
        "status": "missing"
      },
      "peak_rss_bytes": 96174080,
      "products": 3,
      "products_by_type": {
        "софт": 3
      },
      "source": "$CASE_DIR/synthetic-nested-currency.xml",
      "source_bytes": 34112,
      "source_sha256": "80500b5622702b34c165bb5a18420c758dde1c27611486cf9739bd936646a202",
      "variants": 3
    },
    "selected_variant": {
      "available": false,
      "currency": "RUR",
      "description": "Язык интерфейса: английский • Платформа: Windows • Тип лицензии: полная версия • К-во пользователей: 1 • Минимальная покупка: от 1 до 1 шт.",
      "name": "ByStorm Software FileSure Defend Windows (версия Workstation), 1 пользователь",
      "oldprice": null,
      "params": [
        {
          "name": "Способ доставки",
          "unit": null,
          "value": "Электронный"
        },
        {
          "name": "Тип лицензии",
          "unit": null,
          "value": "Полная версия"
        },
        {
          "name": "Тип организации",
          "unit": null,
          "value": "Коммерческая"
        },
        {
          "name": "Разрядность",
          "unit": "bit",
          "value": "32"
        },
        {
          "name": "Язык интерфейса",
          "unit": null,
          "value": "Английский"
        },
        {
          "name": "К-во пользователей до",
          "unit": null,
          "value": "1"
        },
        {
          "name": "Тип продукта",
          "unit": null,
          "value": "софт"
        },
        {
          "name": "Тип поставки",
          "unit": null,
          "value": "электронная"
        }
      ],
      "picture": "https://img.softline.com/mcf/a0de4c76605e5ef2026e01852d5d4896/cb0cb5d31db28cb0d001/scale-dec-168x168.jpg",
      "price": null,
      "raw_fields": {
        "attributes": {
          "available": "false",
          "group_id": "58327",
          "id": "57805"
        },
        "fields": {
          "categoryId": [
            "687"
          ],
          "currencyId": [
            ""
          ],
          "delivery": [
            "false"
          ],
          "description": [
            "Язык интерфейса: английский • Платформа: Windows • Тип лицензии: полная версия • К-во пользователей: 1 • Минимальная покупка: от 1 до 1 шт."
          ],
          "group_id": [
            "58327"
          ],
          "name": [
            "ByStorm Software FileSure Defend Windows (версия Workstation), 1 пользователь"
          ],
          "oldprice": [
            "0.00"
          ],
          "pickup": [
            "false"
          ],
          "picture": [
            "https://img.softline.com/mcf/a0de4c76605e5ef2026e01852d5d4896/cb0cb5d31db28cb0d001/scale-dec-168x168.jpg"
          ],
          "price": [
            "0.00"
          ],
          "sales_notes": [
            "Кол-во от 1 до 1 шт. "
          ],
          "url": [
            "https://store.softline.ru/bystorm/fdwlist-57805/"
          ],
          "vendor": [
            "ByStorm Software"
          ],
          "vendorUrl": [
            "https://store.softline.ru/bystorm/"
          ]
        }
      },
      "sku": "57805",
      "url": "https://store.softline.ru/bystorm/fdwlist-57805/",
      "vendor_code": null
    },
    "status": "success"
  },
  "case": "synthetic-nested-currency",
  "expected": {
    "exception": "ValueError",
    "generation": ".index-16a6xl07",
    "unchanged_artifacts": true
  },
  "input_element": "<currencyId><synthetic-value>EUR</synthetic-value></currencyId>"
}
```

```json
{
  "actual": {
    "current": "../.index-fp23_0bk",
    "metadata": {
      "catalog_date": "2026-11-25 14:12",
      "elapsed_seconds": 0.003902916796505451,
      "fts_weights": [
        0.0,
        10.0,
        5.0,
        3.0,
        2.0,
        1.0
      ],
      "knowledge": {
        "alias_count": 0,
        "aliases_available": false,
        "indexed_alias_count": 0,
        "path": "$CASE_DIR/absent-aliases.yaml",
        "status": "missing"
      },
      "peak_rss_bytes": 96468992,
      "products": 3,
      "products_by_type": {
        "софт": 3
      },
      "source": "$CASE_DIR/synthetic-nested-param.xml",
      "source_bytes": 34112,
      "source_sha256": "3d1bf0eb9319b9b679b1035789a3b7882db64a8b8d7df49bf4cedc6e040fc9b1",
      "variants": 3
    },
    "selected_variant": {
      "available": false,
      "currency": "RUR",
      "description": "Язык интерфейса: английский • Платформа: Windows • Тип лицензии: полная версия • К-во пользователей: 1 • Минимальная покупка: от 1 до 1 шт.",
      "name": "ByStorm Software FileSure Defend Windows (версия Workstation), 1 пользователь",
      "oldprice": null,
      "params": [
        {
          "name": "Способ доставки",
          "unit": null,
          "value": "Электронный"
        },
        {
          "name": "Тип лицензии",
          "unit": null,
          "value": "Полная версия"
        },
        {
          "name": "Тип организации",
          "unit": null,
          "value": "Коммерческая"
        },
        {
          "name": "Разрядность",
          "unit": "bit",
          "value": ""
        },
        {
          "name": "Язык интерфейса",
          "unit": null,
          "value": "Английский"
        },
        {
          "name": "К-во пользователей до",
          "unit": null,
          "value": "1"
        },
        {
          "name": "Тип продукта",
          "unit": null,
          "value": "софт"
        },
        {
          "name": "Тип поставки",
          "unit": null,
          "value": "электронная"
        }
      ],
      "picture": "https://img.softline.com/mcf/a0de4c76605e5ef2026e01852d5d4896/cb0cb5d31db28cb0d001/scale-dec-168x168.jpg",
      "price": null,
      "raw_fields": {
        "attributes": {
          "available": "false",
          "group_id": "58327",
          "id": "57805"
        },
        "fields": {
          "categoryId": [
            "687"
          ],
          "currencyId": [
            "RUR"
          ],
          "delivery": [
            "false"
          ],
          "description": [
            "Язык интерфейса: английский • Платформа: Windows • Тип лицензии: полная версия • К-во пользователей: 1 • Минимальная покупка: от 1 до 1 шт."
          ],
          "group_id": [
            "58327"
          ],
          "name": [
            "ByStorm Software FileSure Defend Windows (версия Workstation), 1 пользователь"
          ],
          "oldprice": [
            "0.00"
          ],
          "pickup": [
            "false"
          ],
          "picture": [
            "https://img.softline.com/mcf/a0de4c76605e5ef2026e01852d5d4896/cb0cb5d31db28cb0d001/scale-dec-168x168.jpg"
          ],
          "price": [
            "0.00"
          ],
          "sales_notes": [
            "Кол-во от 1 до 1 шт. "
          ],
          "url": [
            "https://store.softline.ru/bystorm/fdwlist-57805/"
          ],
          "vendor": [
            "ByStorm Software"
          ],
          "vendorUrl": [
            "https://store.softline.ru/bystorm/"
          ]
        }
      },
      "sku": "57805",
      "url": "https://store.softline.ru/bystorm/fdwlist-57805/",
      "vendor_code": null
    },
    "status": "success"
  },
  "case": "synthetic-nested-param",
  "expected": {
    "exception": "ValueError",
    "generation": ".index-5vt1z49d",
    "unchanged_artifacts": true
  },
  "input_element": "<param name=\"Разрядность\" unit=\"bit\"><synthetic-value>64</synthetic-value></param>"
}
```
