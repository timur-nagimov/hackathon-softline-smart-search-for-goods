# Monetary precision audit — 2026-11-27

Source revision: `b90c404f9b9f756b3f0a9c90e27d14eb5cc9887f`.

All rows are synthetic. No live network or catalogue feed was used. The independent oracle reads decimal source tokens before float conversion. RUR/RUB alias; other currencies never convert. Complete public function returns (including the full analytics HTML) and exceptions follow.

Reproduce all observations: `.venv/bin/python tests/test_independent_money_precision.py --record`. Run regressions: `.venv/bin/python -m pytest -q tests/test_independent_money_precision.py`.

## Findings

Large-cent and fractional conflicts silently become one known SKU. Expected: retain exact differing amounts and exclude the SKU, or explicitly reject unsupported decimal precision. Actual: inspection changes both tokens to the same float, population reports zero conflicts, and analytics uses the large rounded amount as a basket proxy without a precision warning. This is one upstream decimal-decoding defect with two magnitude controls; it is not a claim that the population helper accepts Decimal model fields. Models explicitly require int/float. Production ownership remains with lead.

Fractional alias and EUR conflict controls must agree with exact sums; unknown positive currency must reject. Tiny positive finite source is outside float range and may reject honestly; NaN is invalid and must reject.

## Verification status

`.venv/bin/python -m pytest -q tests/test_independent_money_precision.py`: **4 failed, 5 passed in 0.07s**, exit 1. The two source-token pairs fail independently through inspection and through `load_products` → `catalogue_price_population`. Fractional aliases, cross-currency conflict exclusion, unsupported known currency, tiny out-of-range finite input and nonfinite input controls pass. No test is skipped or expected-failure marked. `.venv/bin/ruff check tests/test_independent_money_precision.py`: exit 0, all checks passed.

Canonical unfiltered scripts/check.sh: **NOT RUN**; T1355 scheduling hold and T1366 production repair dependency. No acceptance or publication claim is made. Lead received minimal input/actual/expected in messages #3739/#3770 and assigned T1366. Ordinary decimal comparison uses `Decimal(str(model_value))`, so ordinary 0.1 is supported; this audit does not require exact binary representation of every ordinary decimal or a global Decimal model migration.

Source trace at the pinned revision: `src/search/build.py:32` decodes via default `json.load`; `src/search/inspect_product.py:66` decodes via default `json.loads` before constructing models. The distinct tokens have already collapsed when `src/search/catalogue_prices.py:44` constructs `Decimal(str(price))`. `src/search/catalog_audit.py` receives only those rounded models, and `src/search/analytics.py:353` obtains the financial model from the same population adapter. Source-file SHA-256 in inspection proves original bytes were read, but does not prove original monetary precision survived decoding. This bounded audit found no new currency-conversion defect: positive EUR/RUB evidence for the same SKU is excluded, unknown positive currency rejects, and unknown-valued foreign-currency rows do not enter monetary sums.

Follow-up: merge T1366/current origin main, rerun these strict regressions without changing their oracle, then request the serial unfiltered canonical slot from the lead. Reported source outputs below remain frozen historical evidence and must not be relabelled as post-fix success.

## fractional-alias-control

Source bytes:

```json
[{"product_key":"synthetic:precision","name":"Synthetic precision","variants":[{"sku": "A", "name": "Synthetic precision", "url": "https://example.test/sku", "currency": "RUB", "price": 0.015625},{"sku": "A", "name": "Synthetic precision", "url": "https://example.test/sku", "currency": "RUR", "price": 0.015625},{"sku": "B", "name": "Synthetic precision", "url": "https://example.test/sku", "currency": "RUB", "price": 0.046875},{"sku": "C", "name": "Synthetic precision", "url": "https://example.test/sku", "currency": "UNKNOWN", "price": null}]}]
```

Independent expectation:

```json
{
  "known": 2,
  "conflicts": 0,
  "sum": "0.062500",
  "mean": "0.031250"
}
```

Complete actual public outputs:

```json
{
  "inspect_product": {
    "returned": {
      "schema_version": 1,
      "source": {
        "products_sha256": "e45557e50e63f1db07974e45b9e25d8c4a25887a6f480928294d290a612e10a7",
        "product_count": 1,
        "catalog_date": null
      },
      "product": {
        "product_key": "synthetic:precision",
        "name": "Synthetic precision",
        "vendor": "",
        "vendor_url": null,
        "category_ids": [],
        "category_path": [],
        "product_type": "софт",
        "variants": [
          {
            "sku": "A",
            "name": "Synthetic precision",
            "url": "https://example.test/sku",
            "price": 0.015625,
            "oldprice": null,
            "currency": "RUB",
            "available": false,
            "params": [],
            "picture": null,
            "vendor_code": null,
            "description": "",
            "raw_fields": {}
          },
          {
            "sku": "A",
            "name": "Synthetic precision",
            "url": "https://example.test/sku",
            "price": 0.015625,
            "oldprice": null,
            "currency": "RUR",
            "available": false,
            "params": [],
            "picture": null,
            "vendor_code": null,
            "description": "",
            "raw_fields": {}
          },
          {
            "sku": "B",
            "name": "Synthetic precision",
            "url": "https://example.test/sku",
            "price": 0.046875,
            "oldprice": null,
            "currency": "RUB",
            "available": false,
            "params": [],
            "picture": null,
            "vendor_code": null,
            "description": "",
            "raw_fields": {}
          },
          {
            "sku": "C",
            "name": "Synthetic precision",
            "url": "https://example.test/sku",
            "price": null,
            "oldprice": null,
            "currency": "UNKNOWN",
            "available": false,
            "params": [],
            "picture": null,
            "vendor_code": null,
            "description": "",
            "raw_fields": {}
          }
        ],
        "min_price": null,
        "available": false,
        "picture": null,
        "description": "",
        "raw_fields": {}
      },
      "variant_count": 4,
      "variant_dimensions": []
    }
  },
  "catalogue_price_population": {
    "returned": {
      "prices": [
        0.015625,
        0.046875,
        null
      ],
      "diagnostics": {
        "identity": "exact SKU across all catalogue products",
        "raw_row_count": 4,
        "raw_known_row_count": 3,
        "raw_unknown_row_count": 1,
        "unique_sku_count": 3,
        "duplicate_row_count": 1,
        "known_sku_count": 2,
        "unknown_sku_count": 1,
        "excluded_conflict_count": 0,
        "conflicts": [],
        "observed_known_currencies": [
          "RUB",
          "RUR"
        ],
        "currency_policy": "RUB and RUR are aliases; no FX; conflicting SKUs excluded",
        "unknown_policy": "Missing/zero rows stay unknown; known evidence is counted once",
        "denominator": "unique_sku_count = known + unknown + excluded conflicts"
      }
    }
  },
  "audit_catalog": {
    "returned": {
      "schema_version": 1,
      "population": {
        "kind": "synthetic",
        "label": "Synthetic test population; not catalogue observations",
        "products": 1,
        "variant_rows": 4,
        "unique_skus": 3,
        "source_metadata": {},
        "limitations": [
          "Denominators refer only to supplied products; no population extrapolation.",
          "No customer frequency, traffic, orders, revenue or search-quality measurements.",
          "Examples capped at 10 per diagnostic; raw paths are not semantic classifications.",
          "Root counts use retained paths; alternate variant ancestry is not reconstructed."
        ]
      },
      "counts": {
        "products": 1,
        "variant_rows": 4,
        "unique_skus": 3,
        "by_type": [
          {
            "name": "софт",
            "products": 1,
            "variant_rows": 4
          }
        ],
        "by_root": [
          {
            "name": "(missing)",
            "products": 1,
            "variant_rows": 4
          }
        ]
      },
      "diagnostics": {
        "large_families": {
          "count": 0,
          "denominator": 1,
          "unit": "products",
          "definition": "Products with at least 1000 variant rows",
          "examples": []
        },
        "unknown_price_variants": {
          "count": 1,
          "denominator": 4,
          "unit": "variant_rows",
          "definition": "Normalized price is null; includes raw zero and absent prices",
          "examples": [
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "C",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku"
            }
          ]
        },
        "raw_zero_price_variants": {
          "count": 0,
          "denominator": 4,
          "unit": "variant_rows",
          "definition": "Explicit raw price equals zero; absent raw price is not zero",
          "examples": []
        },
        "all_unknown_price_products": {
          "count": 0,
          "denominator": 1,
          "unit": "products",
          "definition": "Nonempty families with no known positive variant price",
          "examples": []
        },
        "truncated_name_proxy": {
          "count": 0,
          "denominator": 4,
          "unit": "variant_rows",
          "definition": "Raw name length exactly 119; proxy, not proven truncation",
          "examples": []
        },
        "duplicate_raw_names": {
          "count": 4,
          "denominator": 4,
          "unit": "variant_rows",
          "definition": "Rows participating in exact nonempty raw_name groups of size >= 2; review candidates, not necessarily redundant products",
          "examples": [
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "A",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 4
            },
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "A",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 4
            },
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "B",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 4
            },
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "C",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 4
            }
          ]
        },
        "duplicate_display_names": {
          "count": 0,
          "denominator": 1,
          "unit": "products",
          "definition": "Rows participating in exact nonempty name groups of size >= 2; review candidates, not necessarily redundant products",
          "examples": []
        },
        "repeated_skus": {
          "count": 2,
          "denominator": 4,
          "unit": "variant_rows",
          "definition": "Rows participating in exact nonempty sku groups of size >= 2; review candidates, not necessarily redundant products",
          "examples": [
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "A",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 2
            },
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "A",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 2
            }
          ]
        },
        "category_anomalies": {
          "count": 0,
          "denominator": 1,
          "unit": "products",
          "definition": "Explicit identity/category or typed-parameter contradictions; rule-based candidates, not exhaustive category validation",
          "examples": []
        },
        "missing_descriptions": {
          "count": 1,
          "denominator": 1,
          "unit": "products",
          "definition": "Empty description; no claim about search discoverability",
          "examples": [
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": []
            }
          ]
        }
      },
      "recommendations": [
        {
          "diagnostic": "unknown_price_variants",
          "action": "Show price on request; review completeness with supplier.",
          "count": 1,
          "denominator": 4,
          "unit": "variant_rows",
          "definition": "Normalized price is null; includes raw zero and absent prices",
          "examples": [
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "C",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku"
            }
          ]
        },
        {
          "diagnostic": "duplicate_raw_names",
          "action": "Review names with licence parameters before merging anything.",
          "count": 4,
          "denominator": 4,
          "unit": "variant_rows",
          "definition": "Rows participating in exact nonempty raw_name groups of size >= 2; review candidates, not necessarily redundant products",
          "examples": [
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "A",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 4
            },
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "A",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 4
            },
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "B",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 4
            },
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "C",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 4
            }
          ]
        },
        {
          "diagnostic": "repeated_skus",
          "action": "Review repeated SKU identities and import grouping before deduplication.",
          "count": 2,
          "denominator": 4,
          "unit": "variant_rows",
          "definition": "Rows participating in exact nonempty sku groups of size >= 2; review candidates, not necessarily redundant products",
          "examples": [
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "A",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 2
            },
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "A",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 2
            }
          ]
        },
        {
          "diagnostic": "missing_descriptions",
          "action": "Add sourced purpose and feature descriptions for these products.",
          "count": 1,
          "denominator": 1,
          "unit": "products",
          "definition": "Empty description; no claim about search discoverability",
          "examples": [
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": []
            }
          ]
        }
      ],
      "not_measured": {
        "orphan_categories": "not_measured: products.json has no complete category tree; missing paths do not prove orphan categories",
        "missing_aliases": "not_measured: requires sourced knowledge and query evaluation",
        "undiscoverable_products": "not_measured: requires natural-query evaluation"
      }
    }
  }
}
```

## large-cent-conflict

Source bytes:

```json
[{"product_key":"synthetic:precision","name":"Synthetic precision","variants":[{"sku": "A", "name": "Synthetic precision", "url": "https://example.test/sku", "currency": "RUB", "price": 9007199254740992.01},{"sku": "A", "name": "Synthetic precision", "url": "https://example.test/sku", "currency": "RUR", "price": 9007199254740992.02}]}]
```

Independent expectation:

```json
{
  "known": 0,
  "conflicts": 1,
  "sum": "0",
  "mean": null
}
```

Complete actual public outputs:

```json
{
  "inspect_product": {
    "returned": {
      "schema_version": 1,
      "source": {
        "products_sha256": "597c4e0cadd8e5ffd23260b34cd4ee6a011d63e3a677fd59a38ada5f085b0ed0",
        "product_count": 1,
        "catalog_date": null
      },
      "product": {
        "product_key": "synthetic:precision",
        "name": "Synthetic precision",
        "vendor": "",
        "vendor_url": null,
        "category_ids": [],
        "category_path": [],
        "product_type": "софт",
        "variants": [
          {
            "sku": "A",
            "name": "Synthetic precision",
            "url": "https://example.test/sku",
            "price": 9007199254740992.0,
            "oldprice": null,
            "currency": "RUB",
            "available": false,
            "params": [],
            "picture": null,
            "vendor_code": null,
            "description": "",
            "raw_fields": {}
          },
          {
            "sku": "A",
            "name": "Synthetic precision",
            "url": "https://example.test/sku",
            "price": 9007199254740992.0,
            "oldprice": null,
            "currency": "RUR",
            "available": false,
            "params": [],
            "picture": null,
            "vendor_code": null,
            "description": "",
            "raw_fields": {}
          }
        ],
        "min_price": null,
        "available": false,
        "picture": null,
        "description": "",
        "raw_fields": {}
      },
      "variant_count": 2,
      "variant_dimensions": []
    }
  },
  "catalogue_price_population": {
    "returned": {
      "prices": [
        9007199254740992
      ],
      "diagnostics": {
        "identity": "exact SKU across all catalogue products",
        "raw_row_count": 2,
        "raw_known_row_count": 2,
        "raw_unknown_row_count": 0,
        "unique_sku_count": 1,
        "duplicate_row_count": 1,
        "known_sku_count": 1,
        "unknown_sku_count": 0,
        "excluded_conflict_count": 0,
        "conflicts": [],
        "observed_known_currencies": [
          "RUB",
          "RUR"
        ],
        "currency_policy": "RUB and RUR are aliases; no FX; conflicting SKUs excluded",
        "unknown_policy": "Missing/zero rows stay unknown; known evidence is counted once",
        "denominator": "unique_sku_count = known + unknown + excluded conflicts"
      }
    }
  },
  "audit_catalog": {
    "returned": {
      "schema_version": 1,
      "population": {
        "kind": "synthetic",
        "label": "Synthetic test population; not catalogue observations",
        "products": 1,
        "variant_rows": 2,
        "unique_skus": 1,
        "source_metadata": {},
        "limitations": [
          "Denominators refer only to supplied products; no population extrapolation.",
          "No customer frequency, traffic, orders, revenue or search-quality measurements.",
          "Examples capped at 10 per diagnostic; raw paths are not semantic classifications.",
          "Root counts use retained paths; alternate variant ancestry is not reconstructed."
        ]
      },
      "counts": {
        "products": 1,
        "variant_rows": 2,
        "unique_skus": 1,
        "by_type": [
          {
            "name": "софт",
            "products": 1,
            "variant_rows": 2
          }
        ],
        "by_root": [
          {
            "name": "(missing)",
            "products": 1,
            "variant_rows": 2
          }
        ]
      },
      "diagnostics": {
        "large_families": {
          "count": 0,
          "denominator": 1,
          "unit": "products",
          "definition": "Products with at least 1000 variant rows",
          "examples": []
        },
        "unknown_price_variants": {
          "count": 0,
          "denominator": 2,
          "unit": "variant_rows",
          "definition": "Normalized price is null; includes raw zero and absent prices",
          "examples": []
        },
        "raw_zero_price_variants": {
          "count": 0,
          "denominator": 2,
          "unit": "variant_rows",
          "definition": "Explicit raw price equals zero; absent raw price is not zero",
          "examples": []
        },
        "all_unknown_price_products": {
          "count": 0,
          "denominator": 1,
          "unit": "products",
          "definition": "Nonempty families with no known positive variant price",
          "examples": []
        },
        "truncated_name_proxy": {
          "count": 0,
          "denominator": 2,
          "unit": "variant_rows",
          "definition": "Raw name length exactly 119; proxy, not proven truncation",
          "examples": []
        },
        "duplicate_raw_names": {
          "count": 2,
          "denominator": 2,
          "unit": "variant_rows",
          "definition": "Rows participating in exact nonempty raw_name groups of size >= 2; review candidates, not necessarily redundant products",
          "examples": [
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "A",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 2
            },
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "A",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 2
            }
          ]
        },
        "duplicate_display_names": {
          "count": 0,
          "denominator": 1,
          "unit": "products",
          "definition": "Rows participating in exact nonempty name groups of size >= 2; review candidates, not necessarily redundant products",
          "examples": []
        },
        "repeated_skus": {
          "count": 2,
          "denominator": 2,
          "unit": "variant_rows",
          "definition": "Rows participating in exact nonempty sku groups of size >= 2; review candidates, not necessarily redundant products",
          "examples": [
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "A",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 2
            },
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "A",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 2
            }
          ]
        },
        "category_anomalies": {
          "count": 0,
          "denominator": 1,
          "unit": "products",
          "definition": "Explicit identity/category or typed-parameter contradictions; rule-based candidates, not exhaustive category validation",
          "examples": []
        },
        "missing_descriptions": {
          "count": 1,
          "denominator": 1,
          "unit": "products",
          "definition": "Empty description; no claim about search discoverability",
          "examples": [
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": []
            }
          ]
        }
      },
      "recommendations": [
        {
          "diagnostic": "duplicate_raw_names",
          "action": "Review names with licence parameters before merging anything.",
          "count": 2,
          "denominator": 2,
          "unit": "variant_rows",
          "definition": "Rows participating in exact nonempty raw_name groups of size >= 2; review candidates, not necessarily redundant products",
          "examples": [
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "A",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 2
            },
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "A",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 2
            }
          ]
        },
        {
          "diagnostic": "repeated_skus",
          "action": "Review repeated SKU identities and import grouping before deduplication.",
          "count": 2,
          "denominator": 2,
          "unit": "variant_rows",
          "definition": "Rows participating in exact nonempty sku groups of size >= 2; review candidates, not necessarily redundant products",
          "examples": [
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "A",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 2
            },
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "A",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 2
            }
          ]
        },
        {
          "diagnostic": "missing_descriptions",
          "action": "Add sourced purpose and feature descriptions for these products.",
          "count": 1,
          "denominator": 1,
          "unit": "products",
          "definition": "Empty description; no claim about search discoverability",
          "examples": [
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": []
            }
          ]
        }
      ],
      "not_measured": {
        "orphan_categories": "not_measured: products.json has no complete category tree; missing paths do not prove orphan categories",
        "missing_aliases": "not_measured: requires sourced knowledge and query evaluation",
        "undiscoverable_products": "not_measured: requires natural-query evaluation"
      }
    }
  },
  "search.inspect_product CLI": {
    "argv": [
      "/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1363-e2-a1/.venv/bin/python",
      "-m",
      "search.inspect_product",
      "--index",
      "/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1363-e2-a1/.agflow/run/tmp/tmpwqi4i6aq/products.json",
      "--product-key",
      "synthetic:precision"
    ],
    "exit": 0,
    "stdout": "{\n  \"schema_version\": 1,\n  \"source\": {\n    \"products_sha256\": \"597c4e0cadd8e5ffd23260b34cd4ee6a011d63e3a677fd59a38ada5f085b0ed0\",\n    \"product_count\": 1,\n    \"catalog_date\": null\n  },\n  \"product\": {\n    \"product_key\": \"synthetic:precision\",\n    \"name\": \"Synthetic precision\",\n    \"vendor\": \"\",\n    \"vendor_url\": null,\n    \"category_ids\": [],\n    \"category_path\": [],\n    \"product_type\": \"софт\",\n    \"variants\": [\n      {\n        \"sku\": \"A\",\n        \"name\": \"Synthetic precision\",\n        \"url\": \"https://example.test/sku\",\n        \"price\": 9007199254740992.0,\n        \"oldprice\": null,\n        \"currency\": \"RUB\",\n        \"available\": false,\n        \"params\": [],\n        \"picture\": null,\n        \"vendor_code\": null,\n        \"description\": \"\",\n        \"raw_fields\": {}\n      },\n      {\n        \"sku\": \"A\",\n        \"name\": \"Synthetic precision\",\n        \"url\": \"https://example.test/sku\",\n        \"price\": 9007199254740992.0,\n        \"oldprice\": null,\n        \"currency\": \"RUR\",\n        \"available\": false,\n        \"params\": [],\n        \"picture\": null,\n        \"vendor_code\": null,\n        \"description\": \"\",\n        \"raw_fields\": {}\n      }\n    ],\n    \"min_price\": null,\n    \"available\": false,\n    \"picture\": null,\n    \"description\": \"\",\n    \"raw_fields\": {}\n  },\n  \"variant_count\": 2,\n  \"variant_dimensions\": []\n}\n",
    "stderr": ""
  },
  "search.catalog_audit CLI": {
    "argv": [
      "/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1363-e2-a1/.venv/bin/python",
      "-m",
      "search.catalog_audit",
      "--index",
      "/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1363-e2-a1/.agflow/run/tmp/tmpwqi4i6aq/products.json",
      "--source-population",
      "synthetic"
    ],
    "exit": 0,
    "stdout": "{\n  \"schema_version\": 1,\n  \"population\": {\n    \"kind\": \"synthetic\",\n    \"label\": \"Synthetic test population; not catalogue observations\",\n    \"products\": 1,\n    \"variant_rows\": 2,\n    \"unique_skus\": 1,\n    \"source_metadata\": {},\n    \"limitations\": [\n      \"Denominators refer only to supplied products; no population extrapolation.\",\n      \"No customer frequency, traffic, orders, revenue or search-quality measurements.\",\n      \"Examples capped at 10 per diagnostic; raw paths are not semantic classifications.\",\n      \"Root counts use retained paths; alternate variant ancestry is not reconstructed.\"\n    ]\n  },\n  \"counts\": {\n    \"products\": 1,\n    \"variant_rows\": 2,\n    \"unique_skus\": 1,\n    \"by_type\": [\n      {\n        \"name\": \"софт\",\n        \"products\": 1,\n        \"variant_rows\": 2\n      }\n    ],\n    \"by_root\": [\n      {\n        \"name\": \"(missing)\",\n        \"products\": 1,\n        \"variant_rows\": 2\n      }\n    ]\n  },\n  \"diagnostics\": {\n    \"large_families\": {\n      \"count\": 0,\n      \"denominator\": 1,\n      \"unit\": \"products\",\n      \"definition\": \"Products with at least 1000 variant rows\",\n      \"examples\": []\n    },\n    \"unknown_price_variants\": {\n      \"count\": 0,\n      \"denominator\": 2,\n      \"unit\": \"variant_rows\",\n      \"definition\": \"Normalized price is null; includes raw zero and absent prices\",\n      \"examples\": []\n    },\n    \"raw_zero_price_variants\": {\n      \"count\": 0,\n      \"denominator\": 2,\n      \"unit\": \"variant_rows\",\n      \"definition\": \"Explicit raw price equals zero; absent raw price is not zero\",\n      \"examples\": []\n    },\n    \"all_unknown_price_products\": {\n      \"count\": 0,\n      \"denominator\": 1,\n      \"unit\": \"products\",\n      \"definition\": \"Nonempty families with no known positive variant price\",\n      \"examples\": []\n    },\n    \"truncated_name_proxy\": {\n      \"count\": 0,\n      \"denominator\": 2,\n      \"unit\": \"variant_rows\",\n      \"definition\": \"Raw name length exactly 119; proxy, not proven truncation\",\n      \"examples\": []\n    },\n    \"duplicate_raw_names\": {\n      \"count\": 2,\n      \"denominator\": 2,\n      \"unit\": \"variant_rows\",\n      \"definition\": \"Rows participating in exact nonempty raw_name groups of size >= 2; review candidates, not necessarily redundant products\",\n      \"examples\": [\n        {\n          \"product_key\": \"synthetic:precision\",\n          \"name\": \"Synthetic precision\",\n          \"category_ids\": [],\n          \"category_path\": [],\n          \"sku\": \"A\",\n          \"raw_name\": \"Synthetic precision\",\n          \"url\": \"https://example.test/sku\",\n          \"group_rows\": 2\n        },\n        {\n          \"product_key\": \"synthetic:precision\",\n          \"name\": \"Synthetic precision\",\n          \"category_ids\": [],\n          \"category_path\": [],\n          \"sku\": \"A\",\n          \"raw_name\": \"Synthetic precision\",\n          \"url\": \"https://example.test/sku\",\n          \"group_rows\": 2\n        }\n      ]\n    },\n    \"duplicate_display_names\": {\n      \"count\": 0,\n      \"denominator\": 1,\n      \"unit\": \"products\",\n      \"definition\": \"Rows participating in exact nonempty name groups of size >= 2; review candidates, not necessarily redundant products\",\n      \"examples\": []\n    },\n    \"repeated_skus\": {\n      \"count\": 2,\n      \"denominator\": 2,\n      \"unit\": \"variant_rows\",\n      \"definition\": \"Rows participating in exact nonempty sku groups of size >= 2; review candidates, not necessarily redundant products\",\n      \"examples\": [\n        {\n          \"product_key\": \"synthetic:precision\",\n          \"name\": \"Synthetic precision\",\n          \"category_ids\": [],\n          \"category_path\": [],\n          \"sku\": \"A\",\n          \"raw_name\": \"Synthetic precision\",\n          \"url\": \"https://example.test/sku\",\n          \"group_rows\": 2\n        },\n        {\n          \"product_key\": \"synthetic:precision\",\n          \"name\": \"Synthetic precision\",\n          \"category_ids\": [],\n          \"category_path\": [],\n          \"sku\": \"A\",\n          \"raw_name\": \"Synthetic precision\",\n          \"url\": \"https://example.test/sku\",\n          \"group_rows\": 2\n        }\n      ]\n    },\n    \"category_anomalies\": {\n      \"count\": 0,\n      \"denominator\": 1,\n      \"unit\": \"products\",\n      \"definition\": \"Explicit identity/category or typed-parameter contradictions; rule-based candidates, not exhaustive category validation\",\n      \"examples\": []\n    },\n    \"missing_descriptions\": {\n      \"count\": 1,\n      \"denominator\": 1,\n      \"unit\": \"products\",\n      \"definition\": \"Empty description; no claim about search discoverability\",\n      \"examples\": [\n        {\n          \"product_key\": \"synthetic:precision\",\n          \"name\": \"Synthetic precision\",\n          \"category_ids\": [],\n          \"category_path\": []\n        }\n      ]\n    }\n  },\n  \"recommendations\": [\n    {\n      \"diagnostic\": \"duplicate_raw_names\",\n      \"action\": \"Review names with licence parameters before merging anything.\",\n      \"count\": 2,\n      \"denominator\": 2,\n      \"unit\": \"variant_rows\",\n      \"definition\": \"Rows participating in exact nonempty raw_name groups of size >= 2; review candidates, not necessarily redundant products\",\n      \"examples\": [\n        {\n          \"product_key\": \"synthetic:precision\",\n          \"name\": \"Synthetic precision\",\n          \"category_ids\": [],\n          \"category_path\": [],\n          \"sku\": \"A\",\n          \"raw_name\": \"Synthetic precision\",\n          \"url\": \"https://example.test/sku\",\n          \"group_rows\": 2\n        },\n        {\n          \"product_key\": \"synthetic:precision\",\n          \"name\": \"Synthetic precision\",\n          \"category_ids\": [],\n          \"category_path\": [],\n          \"sku\": \"A\",\n          \"raw_name\": \"Synthetic precision\",\n          \"url\": \"https://example.test/sku\",\n          \"group_rows\": 2\n        }\n      ]\n    },\n    {\n      \"diagnostic\": \"repeated_skus\",\n      \"action\": \"Review repeated SKU identities and import grouping before deduplication.\",\n      \"count\": 2,\n      \"denominator\": 2,\n      \"unit\": \"variant_rows\",\n      \"definition\": \"Rows participating in exact nonempty sku groups of size >= 2; review candidates, not necessarily redundant products\",\n      \"examples\": [\n        {\n          \"product_key\": \"synthetic:precision\",\n          \"name\": \"Synthetic precision\",\n          \"category_ids\": [],\n          \"category_path\": [],\n          \"sku\": \"A\",\n          \"raw_name\": \"Synthetic precision\",\n          \"url\": \"https://example.test/sku\",\n          \"group_rows\": 2\n        },\n        {\n          \"product_key\": \"synthetic:precision\",\n          \"name\": \"Synthetic precision\",\n          \"category_ids\": [],\n          \"category_path\": [],\n          \"sku\": \"A\",\n          \"raw_name\": \"Synthetic precision\",\n          \"url\": \"https://example.test/sku\",\n          \"group_rows\": 2\n        }\n      ]\n    },\n    {\n      \"diagnostic\": \"missing_descriptions\",\n      \"action\": \"Add sourced purpose and feature descriptions for these products.\",\n      \"count\": 1,\n      \"denominator\": 1,\n      \"unit\": \"products\",\n      \"definition\": \"Empty description; no claim about search discoverability\",\n      \"examples\": [\n        {\n          \"product_key\": \"synthetic:precision\",\n          \"name\": \"Synthetic precision\",\n          \"category_ids\": [],\n          \"category_path\": []\n        }\n      ]\n    }\n  ],\n  \"not_measured\": {\n    \"orphan_categories\": \"not_measured: products.json has no complete category tree; missing paths do not prove orphan categories\",\n    \"missing_aliases\": \"not_measured: requires sourced knowledge and query evaluation\",\n    \"undiscoverable_products\": \"not_measured: requires natural-query evaluation\"\n  }\n}\n",
    "stderr": ""
  },
  "search.analytics CLI": {
    "argv": [
      "/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1363-e2-a1/.venv/bin/python",
      "-m",
      "search.analytics",
      "--index",
      "/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1363-e2-a1/.agflow/run/tmp/tmpwqi4i6aq/products.json",
      "--metrics",
      "/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1363-e2-a1/.agflow/run/tmp/tmpwqi4i6aq/metrics.json",
      "--output",
      "/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1363-e2-a1/.agflow/run/tmp/tmpwqi4i6aq/analytics.html",
      "--source-population",
      "synthetic"
    ],
    "exit": 0,
    "stdout": "Wrote /Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1363-e2-a1/.agflow/run/tmp/tmpwqi4i6aq/analytics.html\n",
    "stderr": ""
  },
  "analytics HTML artifact": "<!doctype html><html lang='ru'><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Аналитика умного поиска Softline</title><style>body{font:16px/1.55 system-ui,sans-serif;max-width:1150px;margin:auto;padding:24px;color:#172b3a;background:#f7f9fc}h1,h2{color:#123b63}section,article{background:white;padding:20px;margin:24px 0;border:1px solid #d4dfe9;border-radius:8px}table{border-collapse:collapse;width:100%;font-size:14px}td,th{padding:8px;text-align:left;border:1px solid #cdd7e1;vertical-align:top}th{background:#e7eff7}pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:12px}.scroll{overflow:auto}summary{cursor:pointer;font-weight:600}details{margin:12px 0}a{color:#164d81}</style><header><h1>Аналитика умного поиска Softline</h1><p>Популяция: Synthetic test population; not catalogue observations. Продуктов: 1; вариантов: 2.</p><p>Наблюдения каталога, результаты размеченного корпуса и сценарные деньги имеют разные источники и знаменатели.</p></header><nav><a href='#catalog'>1. Каталог</a> · <a href='#queries'>2. Запросы</a> · <a href='#failures'>3. Поломки: до и после</a> · <a href='#recommendations'>4. Рекомендации каталогу</a> · <a href='#financial'>5. Модель эффекта в деньгах</a></nav><main><section id='catalog'><h2>1. Каталог</h2><p>Знаменатели относятся только к проверенному индексу; экстраполяции нет.</p><div class='scroll'><table><thead><tr><th>Тип</th><th>Продукты</th><th>Варианты</th></tr></thead><tbody><tr><td>софт</td><td>1</td><td>2</td></tr></tbody></table></div><div class='scroll'><table><thead><tr><th>Диагностика</th><th>Число</th><th>Знаменатель</th><th>Единица</th><th>Определение</th></tr></thead><tbody><tr><td>large_families</td><td>0</td><td>1</td><td>products</td><td>Products with at least 1000 variant rows</td></tr><tr><td>unknown_price_variants</td><td>0</td><td>2</td><td>variant_rows</td><td>Normalized price is null; includes raw zero and absent prices</td></tr><tr><td>raw_zero_price_variants</td><td>0</td><td>2</td><td>variant_rows</td><td>Explicit raw price equals zero; absent raw price is not zero</td></tr><tr><td>all_unknown_price_products</td><td>0</td><td>1</td><td>products</td><td>Nonempty families with no known positive variant price</td></tr><tr><td>truncated_name_proxy</td><td>0</td><td>2</td><td>variant_rows</td><td>Raw name length exactly 119; proxy, not proven truncation</td></tr><tr><td>duplicate_raw_names</td><td>2</td><td>2</td><td>variant_rows</td><td>Rows participating in exact nonempty raw_name groups of size &gt;= 2; review candidates, not necessarily redundant products</td></tr><tr><td>duplicate_display_names</td><td>0</td><td>1</td><td>products</td><td>Rows participating in exact nonempty name groups of size &gt;= 2; review candidates, not necessarily redundant products</td></tr><tr><td>repeated_skus</td><td>2</td><td>2</td><td>variant_rows</td><td>Rows participating in exact nonempty sku groups of size &gt;= 2; review candidates, not necessarily redundant products</td></tr><tr><td>category_anomalies</td><td>0</td><td>1</td><td>products</td><td>Explicit identity/category or typed-parameter contradictions; rule-based candidates, not exhaustive category validation</td></tr><tr><td>missing_descriptions</td><td>1</td><td>1</td><td>products</td><td>Empty description; no claim about search discoverability</td></tr></tbody></table></div><p>DEPO Race ST918: рабочая станция в исходной ветке «Серверы и опции → Rack-серверы». Членство в этой ветке само по себе не доказывает, что товар — полноценный сервер. Исходное дерево сохранено. Ветка «Портативные компьютеры» также требует проверки по идентичности товара: повербанк не является ноутбуком. Это известные риски классификации; наличие в текущей популяции подтверждают только примеры диагностики ниже.</p><details><summary>Примеры: large_families (не более 10)</summary><pre>[]</pre></details><details><summary>Примеры: unknown_price_variants (не более 10)</summary><pre>[]</pre></details><details><summary>Примеры: raw_zero_price_variants (не более 10)</summary><pre>[]</pre></details><details><summary>Примеры: all_unknown_price_products (не более 10)</summary><pre>[]</pre></details><details><summary>Примеры: truncated_name_proxy (не более 10)</summary><pre>[]</pre></details><details><summary>Примеры: duplicate_raw_names (не более 10)</summary><pre>[\n  {\n    &quot;product_key&quot;: &quot;synthetic:precision&quot;,\n    &quot;name&quot;: &quot;Synthetic precision&quot;,\n    &quot;category_ids&quot;: [],\n    &quot;category_path&quot;: [],\n    &quot;sku&quot;: &quot;A&quot;,\n    &quot;raw_name&quot;: &quot;Synthetic precision&quot;,\n    &quot;url&quot;: &quot;https://example.test/sku&quot;,\n    &quot;group_rows&quot;: 2\n  },\n  {\n    &quot;product_key&quot;: &quot;synthetic:precision&quot;,\n    &quot;name&quot;: &quot;Synthetic precision&quot;,\n    &quot;category_ids&quot;: [],\n    &quot;category_path&quot;: [],\n    &quot;sku&quot;: &quot;A&quot;,\n    &quot;raw_name&quot;: &quot;Synthetic precision&quot;,\n    &quot;url&quot;: &quot;https://example.test/sku&quot;,\n    &quot;group_rows&quot;: 2\n  }\n]</pre></details><details><summary>Примеры: duplicate_display_names (не более 10)</summary><pre>[]</pre></details><details><summary>Примеры: repeated_skus (не более 10)</summary><pre>[\n  {\n    &quot;product_key&quot;: &quot;synthetic:precision&quot;,\n    &quot;name&quot;: &quot;Synthetic precision&quot;,\n    &quot;category_ids&quot;: [],\n    &quot;category_path&quot;: [],\n    &quot;sku&quot;: &quot;A&quot;,\n    &quot;raw_name&quot;: &quot;Synthetic precision&quot;,\n    &quot;url&quot;: &quot;https://example.test/sku&quot;,\n    &quot;group_rows&quot;: 2\n  },\n  {\n    &quot;product_key&quot;: &quot;synthetic:precision&quot;,\n    &quot;name&quot;: &quot;Synthetic precision&quot;,\n    &quot;category_ids&quot;: [],\n    &quot;category_path&quot;: [],\n    &quot;sku&quot;: &quot;A&quot;,\n    &quot;raw_name&quot;: &quot;Synthetic precision&quot;,\n    &quot;url&quot;: &quot;https://example.test/sku&quot;,\n    &quot;group_rows&quot;: 2\n  }\n]</pre></details><details><summary>Примеры: category_anomalies (не более 10)</summary><pre>[]</pre></details><details><summary>Примеры: missing_descriptions (не более 10)</summary><pre>[\n  {\n    &quot;product_key&quot;: &quot;synthetic:precision&quot;,\n    &quot;name&quot;: &quot;Synthetic precision&quot;,\n    &quot;category_ids&quot;: [],\n    &quot;category_path&quot;: []\n  }\n]</pre></details><details><summary>Корни и происхождение каталога</summary><pre>{\n  &quot;population&quot;: {\n    &quot;kind&quot;: &quot;synthetic&quot;,\n    &quot;label&quot;: &quot;Synthetic test population; not catalogue observations&quot;,\n    &quot;products&quot;: 1,\n    &quot;variant_rows&quot;: 2,\n    &quot;unique_skus&quot;: 1,\n    &quot;source_metadata&quot;: {\n      &quot;analytics_products_sha256&quot;: &quot;597c4e0cadd8e5ffd23260b34cd4ee6a011d63e3a677fd59a38ada5f085b0ed0&quot;,\n      &quot;analytics_metrics&quot;: {\n        &quot;path&quot;: &quot;/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1363-e2-a1/.agflow/run/tmp/tmpwqi4i6aq/metrics.json&quot;,\n        &quot;sha256&quot;: &quot;b0e1d7b4b816eb34791f7a71606967b3dd1839c7a26b4589b6f2b141feab6a9e&quot;\n      }\n    },\n    &quot;limitations&quot;: [\n      &quot;Denominators refer only to supplied products; no population extrapolation.&quot;,\n      &quot;No customer frequency, traffic, orders, revenue or search-quality measurements.&quot;,\n      &quot;Examples capped at 10 per diagnostic; raw paths are not semantic classifications.&quot;,\n      &quot;Root counts use retained paths; alternate variant ancestry is not reconstructed.&quot;\n    ]\n  },\n  &quot;counts&quot;: {\n    &quot;products&quot;: 1,\n    &quot;variant_rows&quot;: 2,\n    &quot;unique_skus&quot;: 1,\n    &quot;by_type&quot;: [\n      {\n        &quot;name&quot;: &quot;софт&quot;,\n        &quot;products&quot;: 1,\n        &quot;variant_rows&quot;: 2\n      }\n    ],\n    &quot;by_root&quot;: [\n      {\n        &quot;name&quot;: &quot;(missing)&quot;,\n        &quot;products&quot;: 1,\n        &quot;variant_rows&quot;: 2\n      }\n    ]\n  }\n}</pre></details></section><section id='queries'><h2>2. Запросы</h2><p>Это распределение размеченного корпуса, включая сгенерированные опечатки, а не реальный клиентский трафик. Логов поисков и заказов нет. Теги пересекаются; сумма по явлениям может превышать число запросов. Dev/test и дополнительный challenge показаны отдельно.</p><p>Недоступно: метрики и состав корпуса не переданы.</p></section><section id='failures'><h2>3. Поломки: до и после</h2><p>Hit@1 и Recall@4 — попадание любого допустимого продукта. Явные relevant:false карточки дополнения исключены из качества поиска. Пустота и правило четырёх карточек используют все показанные различные продукты. Недоступный сайт исключён из знаменателей; это не нулевая точность сайта.</p><p>Намерение оценивается отдельно от релевантности: правильный первый товар не исключает ошибку намерения. Измеренная ошибка намерения требует наблюдения, размеченного намерения, предсказания и метрики. Отсутствие предсказания остаётся недоступным, а не ошибкой. Покрытие намерения — доля измеренных среди запросов с размеченным намерением; теги могут пересекаться.</p><h3>Измеренные разборы провалов: 0</h3><p>Недостаточно данных: требуется минимум 10 фактически измеренных провалов.</p><details><summary>Происхождение метрик и ограничения</summary><pre>{}</pre></details><details><summary>Задержки: движок и HTTP отдельно</summary><pre>null</pre></details><details><summary>Команда измерения и контрольная сумма качества</summary><pre>{\n  &quot;command&quot;: null,\n  &quot;quality_sha256&quot;: null\n}</pre></details></section><section id='recommendations'><h2>4. Рекомендации каталогу</h2><div class='scroll'><table><thead><tr><th>Основание</th><th>Действие</th><th>Число / знаменатель</th></tr></thead><tbody><tr><td>duplicate_raw_names</td><td>Review names with licence parameters before merging anything.</td><td>2 / 2 variant_rows</td></tr><tr><td>repeated_skus</td><td>Review repeated SKU identities and import grouping before deduplication.</td><td>2 / 2 variant_rows</td></tr><tr><td>missing_descriptions</td><td>Add sourced purpose and feature descriptions for these products.</td><td>1 / 1 products</td></tr></tbody></table></div><p>Для провалов жаргона и переименований проверить алиасы с источниками; для провалов категорий — назначение и исходную ветку; для неясных назначений добавить проверенные описания. Теги провалов — кандидаты для проверки, а не доказательство отсутствия конкретного алиаса.</p><h3>Находимость по естественным запросам</h3><p>Проверяется только top-4 на natural-запросах с единственным явным ключом. Категорийные и искусственно испорченные запросы не доказывают ненахождение продукта. Отсутствие успеха на проверенных запросах не означает невозможность найти товар любым естественным запросом. Непроверенные продукты остаются неизмеренными.</p><div class='scroll'><table><thead><tr><th>Набор</th><th>Сплит</th><th>Проверено продуктов</th><th>Без успеха top-4</th><th>Не проверено</th><th>Цели вне индекса</th></tr></thead><tbody></tbody></table></div><details><summary>Не измерено каталоговым аудитом</summary><pre>{\n  &quot;orphan_categories&quot;: &quot;not_measured: products.json has no complete category tree; missing paths do not prove orphan categories&quot;,\n  &quot;missing_aliases&quot;: &quot;not_measured: requires sourced knowledge and query evaluation&quot;,\n  &quot;undiscoverable_products&quot;: &quot;not_measured: requires natural-query evaluation&quot;\n}</pre></details></section><section id='financial'><h2>5. Модель эффекта в деньгах</h2><p>Сценарная модель, не измерение и не обещание роста выручки. Среднее положительных непротиворечивых цен уникальных SKU — прокси корзины, не фактический средний чек. Нулевые и неизвестные цены исключены; каждый SKU учитывается один раз во всех продуктах. SKU с противоречивой ценой или валютой исключены. RUB и RUR считаются обозначениями рубля, конвертации валют нет; восстановление и конверсия являются допущениями.</p><div class='scroll'><table><thead><tr><th>Допущение / показатель</th><th>Значение</th></tr></thead><tbody><tr><td>Поисков в день (SPEC)</td><td>500.0</td></tr><tr><td>Доля неудачных (SPEC)</td><td>40%</td></tr><tr><td>Конверсия восстановленных (SPEC)</td><td>5% … 10%</td></tr><tr><td>Горизонт, дней</td><td>30</td></tr><tr><td>Исходных строк вариантов</td><td>2</td></tr><tr><td>Повторных строк SKU (сверх первой)</td><td>1</td></tr><tr><td>Уникальных SKU (знаменатель)</td><td>1</td></tr><tr><td>SKU с положительной непротиворечивой ценой</td><td>1</td></tr><tr><td>SKU только с неизвестной/нулевой ценой</td><td>0</td></tr><tr><td>SKU исключено из-за конфликтов</td><td>0</td></tr><tr><td>Средняя цена / прокси корзины, RUB</td><td>9007199254740992.0</td></tr><tr><td>Медианная цена, RUB</td><td>9007199254740992.0</td></tr><tr><td>Неудачных запросов в день (модель)</td><td>200.0</td></tr></tbody></table></div><div class='scroll'><table><thead><tr><th>Допущение восстановления</th><th>Восстановлено/день</th><th>Заказы/день</th><th>Заказы/период</th><th>Выручка RUB/день</th><th>Выручка RUB/период</th></tr></thead><tbody><tr><td>10%</td><td>20.0</td><td>1.00 … 2.00</td><td>30.00 … 60.00</td><td>9007199254740992.00 … 18014398509481984.00</td><td>270215977642229760.00 … 540431955284459500.00</td></tr><tr><td>25%</td><td>50.0</td><td>2.50 … 5.00</td><td>75.00 … 150.00</td><td>22517998136852480.00 … 45035996273704960.00</td><td>675539944105574400.00 … 1351079888211148800.00</td></tr><tr><td>50%</td><td>100.0</td><td>5.00 … 10.00</td><td>150.00 … 300.00</td><td>45035996273704960.00 … 90071992547409920.00</td><td>1351079888211148800.00 … 2702159776422297600.00</td></tr></tbody></table></div><details><summary>Формулы, источники допущений и ограничения</summary><pre>{\n  &quot;kind&quot;: &quot;financial_scenario_model&quot;,\n  &quot;assumptions&quot;: {\n    &quot;searches_per_day&quot;: 500.0,\n    &quot;failure_rate&quot;: 0.4,\n    &quot;conversion_range&quot;: [\n      0.05,\n      0.1\n    ],\n    &quot;recovery_rates&quot;: [\n      0.1,\n      0.25,\n      0.5\n    ],\n    &quot;days&quot;: 30,\n    &quot;sources&quot;: {\n      &quot;searches_per_day&quot;: &quot;SPEC §0 / F6 defaults; caller-configurable assumption&quot;,\n      &quot;failure_rate&quot;: &quot;SPEC §0 / F6 default; caller-configurable assumption&quot;,\n      &quot;conversion_range&quot;: &quot;SPEC §0 / F6 defaults; assumed for recovered searches&quot;,\n      &quot;recovery_rates&quot;: &quot;Scenario assumptions; not observed recovery rates&quot;,\n      &quot;days&quot;: &quot;Caller-configurable modeling horizon&quot;,\n      &quot;basket_proxy&quot;: &quot;Arithmetic mean of positive nonconflicting catalogue SKU prices, once per SKU&quot;\n    },\n    &quot;basket_proxy&quot;: &quot;mean_positive_catalog_variant_price&quot;,\n    &quot;recovery_is_assumed&quot;: true,\n    &quot;measured_order_data_available&quot;: false,\n    &quot;causal_uplift_claimed&quot;: false,\n    &quot;price_unit&quot;: &quot;RUB&quot;,\n    &quot;formulas&quot;: {\n      &quot;daily_failed_queries&quot;: &quot;searches_per_day * failure_rate&quot;,\n      &quot;daily_recovered_queries&quot;: &quot;daily_failed_queries * recovery_rate&quot;,\n      &quot;daily_modeled_incremental_orders&quot;: &quot;daily_recovered_queries * conversion_range&quot;,\n      &quot;daily_modeled_incremental_revenue&quot;: &quot;daily_modeled_incremental_orders * basket_proxy&quot;,\n      &quot;period&quot;: &quot;daily * days&quot;\n    }\n  },\n  &quot;prices&quot;: {\n    &quot;total_count&quot;: 1,\n    &quot;known_count&quot;: 1,\n    &quot;excluded_unknown_count&quot;: 0,\n    &quot;mean&quot;: 9007199254740992.0,\n    &quot;median&quot;: 9007199254740992.0,\n    &quot;basket_proxy&quot;: 9007199254740992.0,\n    &quot;unavailable_reason&quot;: null,\n    &quot;excluded_conflict_count&quot;: 0\n  },\n  &quot;daily_failed_queries&quot;: 200.0,\n  &quot;scenarios&quot;: [\n    {\n      &quot;recovery_rate&quot;: 0.1,\n      &quot;daily_recovered_queries&quot;: 20.0,\n      &quot;modeled_incremental_orders&quot;: {\n        &quot;daily&quot;: {\n          &quot;low&quot;: 1.0,\n          &quot;high&quot;: 2.0\n        },\n        &quot;period&quot;: {\n          &quot;low&quot;: 30.0,\n          &quot;high&quot;: 60.0\n        }\n      },\n      &quot;modeled_incremental_revenue&quot;: {\n        &quot;daily&quot;: {\n          &quot;low&quot;: 9007199254740992.0,\n          &quot;high&quot;: 1.8014398509481984e+16\n        },\n        &quot;period&quot;: {\n          &quot;low&quot;: 2.7021597764222976e+17,\n          &quot;high&quot;: 5.404319552844595e+17\n        }\n      },\n      &quot;unavailable_reason&quot;: null\n    },\n    {\n      &quot;recovery_rate&quot;: 0.25,\n      &quot;daily_recovered_queries&quot;: 50.0,\n      &quot;modeled_incremental_orders&quot;: {\n        &quot;daily&quot;: {\n          &quot;low&quot;: 2.5,\n          &quot;high&quot;: 5.0\n        },\n        &quot;period&quot;: {\n          &quot;low&quot;: 75.0,\n          &quot;high&quot;: 150.0\n        }\n      },\n      &quot;modeled_incremental_revenue&quot;: {\n        &quot;daily&quot;: {\n          &quot;low&quot;: 2.251799813685248e+16,\n          &quot;high&quot;: 4.503599627370496e+16\n        },\n        &quot;period&quot;: {\n          &quot;low&quot;: 6.755399441055744e+17,\n          &quot;high&quot;: 1.3510798882111488e+18\n        }\n      },\n      &quot;unavailable_reason&quot;: null\n    },\n    {\n      &quot;recovery_rate&quot;: 0.5,\n      &quot;daily_recovered_queries&quot;: 100.0,\n      &quot;modeled_incremental_orders&quot;: {\n        &quot;daily&quot;: {\n          &quot;low&quot;: 5.0,\n          &quot;high&quot;: 10.0\n        },\n        &quot;period&quot;: {\n          &quot;low&quot;: 150.0,\n          &quot;high&quot;: 300.0\n        }\n      },\n      &quot;modeled_incremental_revenue&quot;: {\n        &quot;daily&quot;: {\n          &quot;low&quot;: 4.503599627370496e+16,\n          &quot;high&quot;: 9.007199254740992e+16\n        },\n        &quot;period&quot;: {\n          &quot;low&quot;: 1.3510798882111488e+18,\n          &quot;high&quot;: 2.7021597764222976e+18\n        }\n      },\n      &quot;unavailable_reason&quot;: null\n    }\n  ],\n  &quot;limitations&quot;: [\n    &quot;Scenario model, not a measurement or causal revenue uplift claim.&quot;,\n    &quot;Catalogue basket proxy is not measured average order value; unknown prices excluded&quot;,\n    &quot;No order or traffic logs used; conversion and recovery are assumptions.&quot;,\n    &quot;Known catalogue prices may not represent actual baskets or license quantities.&quot;,\n    &quot;Revenue is gross modeled value, not profit; costs, taxes and repeats unmodeled.&quot;,\n    &quot;Repeated SKU rows do not add weight; contradictory known price/currency evidence excludes that SKU. Raw catalogue rows are preserved.&quot;\n  ],\n  &quot;catalogue_price_population&quot;: {\n    &quot;identity&quot;: &quot;exact SKU across all catalogue products&quot;,\n    &quot;raw_row_count&quot;: 2,\n    &quot;raw_known_row_count&quot;: 2,\n    &quot;raw_unknown_row_count&quot;: 0,\n    &quot;unique_sku_count&quot;: 1,\n    &quot;duplicate_row_count&quot;: 1,\n    &quot;known_sku_count&quot;: 1,\n    &quot;unknown_sku_count&quot;: 0,\n    &quot;excluded_conflict_count&quot;: 0,\n    &quot;conflicts&quot;: [],\n    &quot;observed_known_currencies&quot;: [\n      &quot;RUB&quot;,\n      &quot;RUR&quot;\n    ],\n    &quot;currency_policy&quot;: &quot;RUB and RUR are aliases; no FX; conflicting SKUs excluded&quot;,\n    &quot;unknown_policy&quot;: &quot;Missing/zero rows stay unknown; known evidence is counted once&quot;,\n    &quot;denominator&quot;: &quot;unique_sku_count = known + unknown + excluded conflicts&quot;\n  }\n}</pre></details></section></main></html>"
}
```

## fractional-conflict

Source bytes:

```json
[{"product_key":"synthetic:precision","name":"Synthetic precision","variants":[{"sku": "A", "name": "Synthetic precision", "url": "https://example.test/sku", "currency": "RUB", "price": 0.123456789012345678901},{"sku": "A", "name": "Synthetic precision", "url": "https://example.test/sku", "currency": "RUR", "price": 0.123456789012345678902}]}]
```

Independent expectation:

```json
{
  "known": 0,
  "conflicts": 1,
  "sum": "0",
  "mean": null
}
```

Complete actual public outputs:

```json
{
  "inspect_product": {
    "returned": {
      "schema_version": 1,
      "source": {
        "products_sha256": "da5c5e8eafd8c8a832d4b4e9225c7293677ae5c4dcbc8e797401dc6576c13eb4",
        "product_count": 1,
        "catalog_date": null
      },
      "product": {
        "product_key": "synthetic:precision",
        "name": "Synthetic precision",
        "vendor": "",
        "vendor_url": null,
        "category_ids": [],
        "category_path": [],
        "product_type": "софт",
        "variants": [
          {
            "sku": "A",
            "name": "Synthetic precision",
            "url": "https://example.test/sku",
            "price": 0.12345678901234568,
            "oldprice": null,
            "currency": "RUB",
            "available": false,
            "params": [],
            "picture": null,
            "vendor_code": null,
            "description": "",
            "raw_fields": {}
          },
          {
            "sku": "A",
            "name": "Synthetic precision",
            "url": "https://example.test/sku",
            "price": 0.12345678901234568,
            "oldprice": null,
            "currency": "RUR",
            "available": false,
            "params": [],
            "picture": null,
            "vendor_code": null,
            "description": "",
            "raw_fields": {}
          }
        ],
        "min_price": null,
        "available": false,
        "picture": null,
        "description": "",
        "raw_fields": {}
      },
      "variant_count": 2,
      "variant_dimensions": []
    }
  },
  "catalogue_price_population": {
    "returned": {
      "prices": [
        0.12345678901234568
      ],
      "diagnostics": {
        "identity": "exact SKU across all catalogue products",
        "raw_row_count": 2,
        "raw_known_row_count": 2,
        "raw_unknown_row_count": 0,
        "unique_sku_count": 1,
        "duplicate_row_count": 1,
        "known_sku_count": 1,
        "unknown_sku_count": 0,
        "excluded_conflict_count": 0,
        "conflicts": [],
        "observed_known_currencies": [
          "RUB",
          "RUR"
        ],
        "currency_policy": "RUB and RUR are aliases; no FX; conflicting SKUs excluded",
        "unknown_policy": "Missing/zero rows stay unknown; known evidence is counted once",
        "denominator": "unique_sku_count = known + unknown + excluded conflicts"
      }
    }
  },
  "audit_catalog": {
    "returned": {
      "schema_version": 1,
      "population": {
        "kind": "synthetic",
        "label": "Synthetic test population; not catalogue observations",
        "products": 1,
        "variant_rows": 2,
        "unique_skus": 1,
        "source_metadata": {},
        "limitations": [
          "Denominators refer only to supplied products; no population extrapolation.",
          "No customer frequency, traffic, orders, revenue or search-quality measurements.",
          "Examples capped at 10 per diagnostic; raw paths are not semantic classifications.",
          "Root counts use retained paths; alternate variant ancestry is not reconstructed."
        ]
      },
      "counts": {
        "products": 1,
        "variant_rows": 2,
        "unique_skus": 1,
        "by_type": [
          {
            "name": "софт",
            "products": 1,
            "variant_rows": 2
          }
        ],
        "by_root": [
          {
            "name": "(missing)",
            "products": 1,
            "variant_rows": 2
          }
        ]
      },
      "diagnostics": {
        "large_families": {
          "count": 0,
          "denominator": 1,
          "unit": "products",
          "definition": "Products with at least 1000 variant rows",
          "examples": []
        },
        "unknown_price_variants": {
          "count": 0,
          "denominator": 2,
          "unit": "variant_rows",
          "definition": "Normalized price is null; includes raw zero and absent prices",
          "examples": []
        },
        "raw_zero_price_variants": {
          "count": 0,
          "denominator": 2,
          "unit": "variant_rows",
          "definition": "Explicit raw price equals zero; absent raw price is not zero",
          "examples": []
        },
        "all_unknown_price_products": {
          "count": 0,
          "denominator": 1,
          "unit": "products",
          "definition": "Nonempty families with no known positive variant price",
          "examples": []
        },
        "truncated_name_proxy": {
          "count": 0,
          "denominator": 2,
          "unit": "variant_rows",
          "definition": "Raw name length exactly 119; proxy, not proven truncation",
          "examples": []
        },
        "duplicate_raw_names": {
          "count": 2,
          "denominator": 2,
          "unit": "variant_rows",
          "definition": "Rows participating in exact nonempty raw_name groups of size >= 2; review candidates, not necessarily redundant products",
          "examples": [
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "A",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 2
            },
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "A",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 2
            }
          ]
        },
        "duplicate_display_names": {
          "count": 0,
          "denominator": 1,
          "unit": "products",
          "definition": "Rows participating in exact nonempty name groups of size >= 2; review candidates, not necessarily redundant products",
          "examples": []
        },
        "repeated_skus": {
          "count": 2,
          "denominator": 2,
          "unit": "variant_rows",
          "definition": "Rows participating in exact nonempty sku groups of size >= 2; review candidates, not necessarily redundant products",
          "examples": [
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "A",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 2
            },
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "A",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 2
            }
          ]
        },
        "category_anomalies": {
          "count": 0,
          "denominator": 1,
          "unit": "products",
          "definition": "Explicit identity/category or typed-parameter contradictions; rule-based candidates, not exhaustive category validation",
          "examples": []
        },
        "missing_descriptions": {
          "count": 1,
          "denominator": 1,
          "unit": "products",
          "definition": "Empty description; no claim about search discoverability",
          "examples": [
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": []
            }
          ]
        }
      },
      "recommendations": [
        {
          "diagnostic": "duplicate_raw_names",
          "action": "Review names with licence parameters before merging anything.",
          "count": 2,
          "denominator": 2,
          "unit": "variant_rows",
          "definition": "Rows participating in exact nonempty raw_name groups of size >= 2; review candidates, not necessarily redundant products",
          "examples": [
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "A",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 2
            },
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "A",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 2
            }
          ]
        },
        {
          "diagnostic": "repeated_skus",
          "action": "Review repeated SKU identities and import grouping before deduplication.",
          "count": 2,
          "denominator": 2,
          "unit": "variant_rows",
          "definition": "Rows participating in exact nonempty sku groups of size >= 2; review candidates, not necessarily redundant products",
          "examples": [
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "A",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 2
            },
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "A",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 2
            }
          ]
        },
        {
          "diagnostic": "missing_descriptions",
          "action": "Add sourced purpose and feature descriptions for these products.",
          "count": 1,
          "denominator": 1,
          "unit": "products",
          "definition": "Empty description; no claim about search discoverability",
          "examples": [
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": []
            }
          ]
        }
      ],
      "not_measured": {
        "orphan_categories": "not_measured: products.json has no complete category tree; missing paths do not prove orphan categories",
        "missing_aliases": "not_measured: requires sourced knowledge and query evaluation",
        "undiscoverable_products": "not_measured: requires natural-query evaluation"
      }
    }
  },
  "search.inspect_product CLI": {
    "argv": [
      "/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1363-e2-a1/.venv/bin/python",
      "-m",
      "search.inspect_product",
      "--index",
      "/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1363-e2-a1/.agflow/run/tmp/tmpwqi4i6aq/products.json",
      "--product-key",
      "synthetic:precision"
    ],
    "exit": 0,
    "stdout": "{\n  \"schema_version\": 1,\n  \"source\": {\n    \"products_sha256\": \"da5c5e8eafd8c8a832d4b4e9225c7293677ae5c4dcbc8e797401dc6576c13eb4\",\n    \"product_count\": 1,\n    \"catalog_date\": null\n  },\n  \"product\": {\n    \"product_key\": \"synthetic:precision\",\n    \"name\": \"Synthetic precision\",\n    \"vendor\": \"\",\n    \"vendor_url\": null,\n    \"category_ids\": [],\n    \"category_path\": [],\n    \"product_type\": \"софт\",\n    \"variants\": [\n      {\n        \"sku\": \"A\",\n        \"name\": \"Synthetic precision\",\n        \"url\": \"https://example.test/sku\",\n        \"price\": 0.12345678901234568,\n        \"oldprice\": null,\n        \"currency\": \"RUB\",\n        \"available\": false,\n        \"params\": [],\n        \"picture\": null,\n        \"vendor_code\": null,\n        \"description\": \"\",\n        \"raw_fields\": {}\n      },\n      {\n        \"sku\": \"A\",\n        \"name\": \"Synthetic precision\",\n        \"url\": \"https://example.test/sku\",\n        \"price\": 0.12345678901234568,\n        \"oldprice\": null,\n        \"currency\": \"RUR\",\n        \"available\": false,\n        \"params\": [],\n        \"picture\": null,\n        \"vendor_code\": null,\n        \"description\": \"\",\n        \"raw_fields\": {}\n      }\n    ],\n    \"min_price\": null,\n    \"available\": false,\n    \"picture\": null,\n    \"description\": \"\",\n    \"raw_fields\": {}\n  },\n  \"variant_count\": 2,\n  \"variant_dimensions\": []\n}\n",
    "stderr": ""
  }
}
```

## eur-conflict-control

Source bytes:

```json
[{"product_key":"synthetic:precision","name":"Synthetic precision","variants":[{"sku": "A", "name": "Synthetic precision", "url": "https://example.test/sku", "currency": "RUB", "price": 0.015625},{"sku": "A", "name": "Synthetic precision", "url": "https://example.test/sku", "currency": "EUR", "price": 0.015625},{"sku": "B", "name": "Synthetic precision", "url": "https://example.test/sku", "currency": "RUR", "price": 0.046875}]}]
```

Independent expectation:

```json
{
  "known": 1,
  "conflicts": 1,
  "sum": "0.046875",
  "mean": "0.046875"
}
```

Complete actual public outputs:

```json
{
  "inspect_product": {
    "returned": {
      "schema_version": 1,
      "source": {
        "products_sha256": "e724f79d1bb3638da78c7d20efe98876f7b365b84023094cf5ff4c9a67da8429",
        "product_count": 1,
        "catalog_date": null
      },
      "product": {
        "product_key": "synthetic:precision",
        "name": "Synthetic precision",
        "vendor": "",
        "vendor_url": null,
        "category_ids": [],
        "category_path": [],
        "product_type": "софт",
        "variants": [
          {
            "sku": "A",
            "name": "Synthetic precision",
            "url": "https://example.test/sku",
            "price": 0.015625,
            "oldprice": null,
            "currency": "RUB",
            "available": false,
            "params": [],
            "picture": null,
            "vendor_code": null,
            "description": "",
            "raw_fields": {}
          },
          {
            "sku": "A",
            "name": "Synthetic precision",
            "url": "https://example.test/sku",
            "price": 0.015625,
            "oldprice": null,
            "currency": "EUR",
            "available": false,
            "params": [],
            "picture": null,
            "vendor_code": null,
            "description": "",
            "raw_fields": {}
          },
          {
            "sku": "B",
            "name": "Synthetic precision",
            "url": "https://example.test/sku",
            "price": 0.046875,
            "oldprice": null,
            "currency": "RUR",
            "available": false,
            "params": [],
            "picture": null,
            "vendor_code": null,
            "description": "",
            "raw_fields": {}
          }
        ],
        "min_price": null,
        "available": false,
        "picture": null,
        "description": "",
        "raw_fields": {}
      },
      "variant_count": 3,
      "variant_dimensions": []
    }
  },
  "catalogue_price_population": {
    "returned": {
      "prices": [
        null,
        0.046875
      ],
      "diagnostics": {
        "identity": "exact SKU across all catalogue products",
        "raw_row_count": 3,
        "raw_known_row_count": 3,
        "raw_unknown_row_count": 0,
        "unique_sku_count": 2,
        "duplicate_row_count": 1,
        "known_sku_count": 1,
        "unknown_sku_count": 0,
        "excluded_conflict_count": 1,
        "conflicts": [
          {
            "sku": "A",
            "reason": "contradictory_known_price_or_currency",
            "known_evidence": [
              {
                "amount": 0.015625,
                "currency": "EUR"
              },
              {
                "amount": 0.015625,
                "currency": "RUB"
              }
            ]
          }
        ],
        "observed_known_currencies": [
          "EUR",
          "RUB",
          "RUR"
        ],
        "currency_policy": "RUB and RUR are aliases; no FX; conflicting SKUs excluded",
        "unknown_policy": "Missing/zero rows stay unknown; known evidence is counted once",
        "denominator": "unique_sku_count = known + unknown + excluded conflicts"
      }
    }
  },
  "audit_catalog": {
    "returned": {
      "schema_version": 1,
      "population": {
        "kind": "synthetic",
        "label": "Synthetic test population; not catalogue observations",
        "products": 1,
        "variant_rows": 3,
        "unique_skus": 2,
        "source_metadata": {},
        "limitations": [
          "Denominators refer only to supplied products; no population extrapolation.",
          "No customer frequency, traffic, orders, revenue or search-quality measurements.",
          "Examples capped at 10 per diagnostic; raw paths are not semantic classifications.",
          "Root counts use retained paths; alternate variant ancestry is not reconstructed."
        ]
      },
      "counts": {
        "products": 1,
        "variant_rows": 3,
        "unique_skus": 2,
        "by_type": [
          {
            "name": "софт",
            "products": 1,
            "variant_rows": 3
          }
        ],
        "by_root": [
          {
            "name": "(missing)",
            "products": 1,
            "variant_rows": 3
          }
        ]
      },
      "diagnostics": {
        "large_families": {
          "count": 0,
          "denominator": 1,
          "unit": "products",
          "definition": "Products with at least 1000 variant rows",
          "examples": []
        },
        "unknown_price_variants": {
          "count": 0,
          "denominator": 3,
          "unit": "variant_rows",
          "definition": "Normalized price is null; includes raw zero and absent prices",
          "examples": []
        },
        "raw_zero_price_variants": {
          "count": 0,
          "denominator": 3,
          "unit": "variant_rows",
          "definition": "Explicit raw price equals zero; absent raw price is not zero",
          "examples": []
        },
        "all_unknown_price_products": {
          "count": 0,
          "denominator": 1,
          "unit": "products",
          "definition": "Nonempty families with no known positive variant price",
          "examples": []
        },
        "truncated_name_proxy": {
          "count": 0,
          "denominator": 3,
          "unit": "variant_rows",
          "definition": "Raw name length exactly 119; proxy, not proven truncation",
          "examples": []
        },
        "duplicate_raw_names": {
          "count": 3,
          "denominator": 3,
          "unit": "variant_rows",
          "definition": "Rows participating in exact nonempty raw_name groups of size >= 2; review candidates, not necessarily redundant products",
          "examples": [
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "A",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 3
            },
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "A",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 3
            },
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "B",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 3
            }
          ]
        },
        "duplicate_display_names": {
          "count": 0,
          "denominator": 1,
          "unit": "products",
          "definition": "Rows participating in exact nonempty name groups of size >= 2; review candidates, not necessarily redundant products",
          "examples": []
        },
        "repeated_skus": {
          "count": 2,
          "denominator": 3,
          "unit": "variant_rows",
          "definition": "Rows participating in exact nonempty sku groups of size >= 2; review candidates, not necessarily redundant products",
          "examples": [
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "A",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 2
            },
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "A",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 2
            }
          ]
        },
        "category_anomalies": {
          "count": 0,
          "denominator": 1,
          "unit": "products",
          "definition": "Explicit identity/category or typed-parameter contradictions; rule-based candidates, not exhaustive category validation",
          "examples": []
        },
        "missing_descriptions": {
          "count": 1,
          "denominator": 1,
          "unit": "products",
          "definition": "Empty description; no claim about search discoverability",
          "examples": [
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": []
            }
          ]
        }
      },
      "recommendations": [
        {
          "diagnostic": "duplicate_raw_names",
          "action": "Review names with licence parameters before merging anything.",
          "count": 3,
          "denominator": 3,
          "unit": "variant_rows",
          "definition": "Rows participating in exact nonempty raw_name groups of size >= 2; review candidates, not necessarily redundant products",
          "examples": [
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "A",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 3
            },
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "A",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 3
            },
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "B",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 3
            }
          ]
        },
        {
          "diagnostic": "repeated_skus",
          "action": "Review repeated SKU identities and import grouping before deduplication.",
          "count": 2,
          "denominator": 3,
          "unit": "variant_rows",
          "definition": "Rows participating in exact nonempty sku groups of size >= 2; review candidates, not necessarily redundant products",
          "examples": [
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "A",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 2
            },
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "A",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 2
            }
          ]
        },
        {
          "diagnostic": "missing_descriptions",
          "action": "Add sourced purpose and feature descriptions for these products.",
          "count": 1,
          "denominator": 1,
          "unit": "products",
          "definition": "Empty description; no claim about search discoverability",
          "examples": [
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": []
            }
          ]
        }
      ],
      "not_measured": {
        "orphan_categories": "not_measured: products.json has no complete category tree; missing paths do not prove orphan categories",
        "missing_aliases": "not_measured: requires sourced knowledge and query evaluation",
        "undiscoverable_products": "not_measured: requires natural-query evaluation"
      }
    }
  }
}
```

## unknown-known-rejection

Source bytes:

```json
[{"product_key":"synthetic:precision","name":"Synthetic precision","variants":[{"sku": "A", "name": "Synthetic precision", "url": "https://example.test/sku", "currency": "UNKNOWN", "price": 0.015625}]}]
```

Independent expectation:

```json
{
  "rejection": "unsupported monetary currency"
}
```

Complete actual public outputs:

```json
{
  "inspect_product": {
    "returned": {
      "schema_version": 1,
      "source": {
        "products_sha256": "37f5672c4324717f7ea0e5f6bcedd3df53b0a4f332fcfc63a196d03cf60d663d",
        "product_count": 1,
        "catalog_date": null
      },
      "product": {
        "product_key": "synthetic:precision",
        "name": "Synthetic precision",
        "vendor": "",
        "vendor_url": null,
        "category_ids": [],
        "category_path": [],
        "product_type": "софт",
        "variants": [
          {
            "sku": "A",
            "name": "Synthetic precision",
            "url": "https://example.test/sku",
            "price": 0.015625,
            "oldprice": null,
            "currency": "UNKNOWN",
            "available": false,
            "params": [],
            "picture": null,
            "vendor_code": null,
            "description": "",
            "raw_fields": {}
          }
        ],
        "min_price": null,
        "available": false,
        "picture": null,
        "description": "",
        "raw_fields": {}
      },
      "variant_count": 1,
      "variant_dimensions": []
    }
  },
  "catalogue_price_population": {
    "exception": "ValueError",
    "message": "Catalogue model requires RUB/RUR prices; currency conversion is not modeled"
  },
  "audit_catalog": {
    "returned": {
      "schema_version": 1,
      "population": {
        "kind": "synthetic",
        "label": "Synthetic test population; not catalogue observations",
        "products": 1,
        "variant_rows": 1,
        "unique_skus": 1,
        "source_metadata": {},
        "limitations": [
          "Denominators refer only to supplied products; no population extrapolation.",
          "No customer frequency, traffic, orders, revenue or search-quality measurements.",
          "Examples capped at 10 per diagnostic; raw paths are not semantic classifications.",
          "Root counts use retained paths; alternate variant ancestry is not reconstructed."
        ]
      },
      "counts": {
        "products": 1,
        "variant_rows": 1,
        "unique_skus": 1,
        "by_type": [
          {
            "name": "софт",
            "products": 1,
            "variant_rows": 1
          }
        ],
        "by_root": [
          {
            "name": "(missing)",
            "products": 1,
            "variant_rows": 1
          }
        ]
      },
      "diagnostics": {
        "large_families": {
          "count": 0,
          "denominator": 1,
          "unit": "products",
          "definition": "Products with at least 1000 variant rows",
          "examples": []
        },
        "unknown_price_variants": {
          "count": 0,
          "denominator": 1,
          "unit": "variant_rows",
          "definition": "Normalized price is null; includes raw zero and absent prices",
          "examples": []
        },
        "raw_zero_price_variants": {
          "count": 0,
          "denominator": 1,
          "unit": "variant_rows",
          "definition": "Explicit raw price equals zero; absent raw price is not zero",
          "examples": []
        },
        "all_unknown_price_products": {
          "count": 0,
          "denominator": 1,
          "unit": "products",
          "definition": "Nonempty families with no known positive variant price",
          "examples": []
        },
        "truncated_name_proxy": {
          "count": 0,
          "denominator": 1,
          "unit": "variant_rows",
          "definition": "Raw name length exactly 119; proxy, not proven truncation",
          "examples": []
        },
        "duplicate_raw_names": {
          "count": 0,
          "denominator": 1,
          "unit": "variant_rows",
          "definition": "Rows participating in exact nonempty raw_name groups of size >= 2; review candidates, not necessarily redundant products",
          "examples": []
        },
        "duplicate_display_names": {
          "count": 0,
          "denominator": 1,
          "unit": "products",
          "definition": "Rows participating in exact nonempty name groups of size >= 2; review candidates, not necessarily redundant products",
          "examples": []
        },
        "repeated_skus": {
          "count": 0,
          "denominator": 1,
          "unit": "variant_rows",
          "definition": "Rows participating in exact nonempty sku groups of size >= 2; review candidates, not necessarily redundant products",
          "examples": []
        },
        "category_anomalies": {
          "count": 0,
          "denominator": 1,
          "unit": "products",
          "definition": "Explicit identity/category or typed-parameter contradictions; rule-based candidates, not exhaustive category validation",
          "examples": []
        },
        "missing_descriptions": {
          "count": 1,
          "denominator": 1,
          "unit": "products",
          "definition": "Empty description; no claim about search discoverability",
          "examples": [
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": []
            }
          ]
        }
      },
      "recommendations": [
        {
          "diagnostic": "missing_descriptions",
          "action": "Add sourced purpose and feature descriptions for these products.",
          "count": 1,
          "denominator": 1,
          "unit": "products",
          "definition": "Empty description; no claim about search discoverability",
          "examples": [
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": []
            }
          ]
        }
      ],
      "not_measured": {
        "orphan_categories": "not_measured: products.json has no complete category tree; missing paths do not prove orphan categories",
        "missing_aliases": "not_measured: requires sourced knowledge and query evaluation",
        "undiscoverable_products": "not_measured: requires natural-query evaluation"
      }
    }
  }
}
```

## tiny-finite-rejection

Source bytes:

```json
[{"product_key":"synthetic:precision","name":"Synthetic precision","variants":[{"sku": "A", "name": "Synthetic precision", "url": "https://example.test/sku", "currency": "RUR", "price": 1e-400}]}]
```

Independent expectation:

```json
{
  "policy": "preserve finite 1e-400 or explicitly reject range"
}
```

Complete actual public outputs:

```json
{
  "inspect_product": {
    "exception": "ValueError",
    "message": "price must be a finite positive number or None"
  },
  "catalogue_price_population": {
    "exception": "ValueError",
    "message": "price must be a finite positive number or None"
  },
  "audit_catalog": {
    "exception": "ValueError",
    "message": "price must be a finite positive number or None"
  }
}
```

## nonfinite-rejection

Source bytes:

```json
[{"product_key":"synthetic:precision","name":"Synthetic precision","variants":[{"sku": "A", "name": "Synthetic precision", "url": "https://example.test/sku", "currency": "RUR", "price": NaN}]}]
```

Independent expectation:

```json
{
  "rejection": "invalid monetary source token"
}
```

Complete actual public outputs:

```json
{
  "inspect_product": {
    "exception": "ValueError",
    "message": "Nonfinite JSON number: NaN"
  },
  "catalogue_price_population": {
    "exception": "ValueError",
    "message": "price must be a finite positive number or None"
  },
  "audit_catalog": {
    "exception": "ValueError",
    "message": "price must be a finite positive number or None"
  }
}
```


## Post-fix independent verification — 2026-11-27T00:54:05.936173+00:00

Merged revision: `d18fb7bc049530d54097049372a8dcc6bd104ee2`; origin/main: `84a10540e1266d4fce8877aea10558f71e7a5708`. Actual host: `10.211.59.139-vpn.dhcp.yndx.net`. All observations below are synthetic. Historical evidence above is unchanged.

Unchanged oracle SHA-256: `e143b97cca811178ef53307b4948721d8816caec76b50d7fa7627717ed2d9a33`. Historical report prefix SHA-256: `63275d3e87618f60ebc4088f9080a8999a8772fb9edfc596eca6aa6fc7f1801a` (99686 bytes).

Same nine-case strict regression command: `.venv/bin/python -m pytest -q tests/test_independent_money_precision.py`. Complete stdout/stderr and exit:

```text
.........                                                                [100%]
9 passed in 0.85s
exit: 0
```

### Post-fix fractional-alias-control

Literal source SHA-256: `e45557e50e63f1db07974e45b9e25d8c4a25887a6f480928294d290a612e10a7`.

```json
[{"product_key":"synthetic:precision","name":"Synthetic precision","variants":[{"sku": "A", "name": "Synthetic precision", "url": "https://example.test/sku", "currency": "RUB", "price": 0.015625},{"sku": "A", "name": "Synthetic precision", "url": "https://example.test/sku", "currency": "RUR", "price": 0.015625},{"sku": "B", "name": "Synthetic precision", "url": "https://example.test/sku", "currency": "RUB", "price": 0.046875},{"sku": "C", "name": "Synthetic precision", "url": "https://example.test/sku", "currency": "UNKNOWN", "price": null}]}]
```

Complete actual public outputs:

```json
{
  "inspect_product": {
    "returned": {
      "schema_version": 1,
      "source": {
        "products_sha256": "e45557e50e63f1db07974e45b9e25d8c4a25887a6f480928294d290a612e10a7",
        "product_count": 1,
        "catalog_date": null
      },
      "product": {
        "product_key": "synthetic:precision",
        "name": "Synthetic precision",
        "vendor": "",
        "vendor_url": null,
        "category_ids": [],
        "category_path": [],
        "product_type": "софт",
        "variants": [
          {
            "sku": "A",
            "name": "Synthetic precision",
            "url": "https://example.test/sku",
            "price": 0.015625,
            "oldprice": null,
            "currency": "RUB",
            "available": false,
            "params": [],
            "picture": null,
            "vendor_code": null,
            "description": "",
            "raw_fields": {}
          },
          {
            "sku": "A",
            "name": "Synthetic precision",
            "url": "https://example.test/sku",
            "price": 0.015625,
            "oldprice": null,
            "currency": "RUR",
            "available": false,
            "params": [],
            "picture": null,
            "vendor_code": null,
            "description": "",
            "raw_fields": {}
          },
          {
            "sku": "B",
            "name": "Synthetic precision",
            "url": "https://example.test/sku",
            "price": 0.046875,
            "oldprice": null,
            "currency": "RUB",
            "available": false,
            "params": [],
            "picture": null,
            "vendor_code": null,
            "description": "",
            "raw_fields": {}
          },
          {
            "sku": "C",
            "name": "Synthetic precision",
            "url": "https://example.test/sku",
            "price": null,
            "oldprice": null,
            "currency": "UNKNOWN",
            "available": false,
            "params": [],
            "picture": null,
            "vendor_code": null,
            "description": "",
            "raw_fields": {}
          }
        ],
        "min_price": null,
        "available": false,
        "picture": null,
        "description": "",
        "raw_fields": {}
      },
      "variant_count": 4,
      "variant_dimensions": []
    }
  },
  "catalogue_price_population": {
    "returned": {
      "prices": [
        0.015625,
        0.046875,
        null
      ],
      "diagnostics": {
        "identity": "exact SKU across all catalogue products",
        "raw_row_count": 4,
        "raw_known_row_count": 3,
        "raw_unknown_row_count": 1,
        "unique_sku_count": 3,
        "duplicate_row_count": 1,
        "known_sku_count": 2,
        "unknown_sku_count": 1,
        "excluded_conflict_count": 0,
        "conflicts": [],
        "observed_known_currencies": [
          "RUB",
          "RUR"
        ],
        "currency_policy": "RUB and RUR are aliases; no FX; conflicting SKUs excluded",
        "unknown_policy": "Missing/zero rows stay unknown; known evidence is counted once",
        "denominator": "unique_sku_count = known + unknown + excluded conflicts"
      }
    }
  },
  "audit_catalog": {
    "returned": {
      "schema_version": 1,
      "population": {
        "kind": "synthetic",
        "label": "Synthetic test population; not catalogue observations",
        "products": 1,
        "variant_rows": 4,
        "unique_skus": 3,
        "source_metadata": {},
        "limitations": [
          "Denominators refer only to supplied products; no population extrapolation.",
          "No customer frequency, traffic, orders, revenue or search-quality measurements.",
          "Examples capped at 10 per diagnostic; raw paths are not semantic classifications.",
          "Root counts use retained paths; alternate variant ancestry is not reconstructed."
        ]
      },
      "counts": {
        "products": 1,
        "variant_rows": 4,
        "unique_skus": 3,
        "by_type": [
          {
            "name": "софт",
            "products": 1,
            "variant_rows": 4
          }
        ],
        "by_root": [
          {
            "name": "(missing)",
            "products": 1,
            "variant_rows": 4
          }
        ]
      },
      "diagnostics": {
        "large_families": {
          "count": 0,
          "denominator": 1,
          "unit": "products",
          "definition": "Products with at least 1000 variant rows",
          "examples": []
        },
        "unknown_price_variants": {
          "count": 1,
          "denominator": 4,
          "unit": "variant_rows",
          "definition": "Normalized price is null; includes raw zero and absent prices",
          "examples": [
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "C",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku"
            }
          ]
        },
        "raw_zero_price_variants": {
          "count": 0,
          "denominator": 4,
          "unit": "variant_rows",
          "definition": "Explicit raw price equals zero; absent raw price is not zero",
          "examples": []
        },
        "all_unknown_price_products": {
          "count": 0,
          "denominator": 1,
          "unit": "products",
          "definition": "Nonempty families with no known positive variant price",
          "examples": []
        },
        "truncated_name_proxy": {
          "count": 0,
          "denominator": 4,
          "unit": "variant_rows",
          "definition": "Raw name length exactly 119; proxy, not proven truncation",
          "examples": []
        },
        "duplicate_raw_names": {
          "count": 4,
          "denominator": 4,
          "unit": "variant_rows",
          "definition": "Rows participating in exact nonempty raw_name groups of size >= 2; review candidates, not necessarily redundant products",
          "examples": [
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "A",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 4
            },
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "A",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 4
            },
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "B",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 4
            },
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "C",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 4
            }
          ]
        },
        "duplicate_display_names": {
          "count": 0,
          "denominator": 1,
          "unit": "products",
          "definition": "Rows participating in exact nonempty name groups of size >= 2; review candidates, not necessarily redundant products",
          "examples": []
        },
        "repeated_skus": {
          "count": 2,
          "denominator": 4,
          "unit": "variant_rows",
          "definition": "Rows participating in exact nonempty sku groups of size >= 2; review candidates, not necessarily redundant products",
          "examples": [
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "A",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 2
            },
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "A",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 2
            }
          ]
        },
        "category_anomalies": {
          "count": 0,
          "denominator": 1,
          "unit": "products",
          "definition": "Explicit identity/category or typed-parameter contradictions; rule-based candidates, not exhaustive category validation",
          "examples": []
        },
        "missing_descriptions": {
          "count": 1,
          "denominator": 1,
          "unit": "products",
          "definition": "Empty description; no claim about search discoverability",
          "examples": [
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": []
            }
          ]
        }
      },
      "recommendations": [
        {
          "diagnostic": "unknown_price_variants",
          "action": "Show price on request; review completeness with supplier.",
          "count": 1,
          "denominator": 4,
          "unit": "variant_rows",
          "definition": "Normalized price is null; includes raw zero and absent prices",
          "examples": [
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "C",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku"
            }
          ]
        },
        {
          "diagnostic": "duplicate_raw_names",
          "action": "Review names with licence parameters before merging anything.",
          "count": 4,
          "denominator": 4,
          "unit": "variant_rows",
          "definition": "Rows participating in exact nonempty raw_name groups of size >= 2; review candidates, not necessarily redundant products",
          "examples": [
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "A",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 4
            },
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "A",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 4
            },
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "B",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 4
            },
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "C",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 4
            }
          ]
        },
        {
          "diagnostic": "repeated_skus",
          "action": "Review repeated SKU identities and import grouping before deduplication.",
          "count": 2,
          "denominator": 4,
          "unit": "variant_rows",
          "definition": "Rows participating in exact nonempty sku groups of size >= 2; review candidates, not necessarily redundant products",
          "examples": [
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "A",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 2
            },
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "A",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 2
            }
          ]
        },
        {
          "diagnostic": "missing_descriptions",
          "action": "Add sourced purpose and feature descriptions for these products.",
          "count": 1,
          "denominator": 1,
          "unit": "products",
          "definition": "Empty description; no claim about search discoverability",
          "examples": [
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": []
            }
          ]
        }
      ],
      "not_measured": {
        "orphan_categories": "not_measured: products.json has no complete category tree; missing paths do not prove orphan categories",
        "missing_aliases": "not_measured: requires sourced knowledge and query evaluation",
        "undiscoverable_products": "not_measured: requires natural-query evaluation"
      }
    }
  }
}
```

### Post-fix large-cent-conflict

Literal source SHA-256: `597c4e0cadd8e5ffd23260b34cd4ee6a011d63e3a677fd59a38ada5f085b0ed0`.

```json
[{"product_key":"synthetic:precision","name":"Synthetic precision","variants":[{"sku": "A", "name": "Synthetic precision", "url": "https://example.test/sku", "currency": "RUB", "price": 9007199254740992.01},{"sku": "A", "name": "Synthetic precision", "url": "https://example.test/sku", "currency": "RUR", "price": 9007199254740992.02}]}]
```

Complete actual public outputs:

```json
{
  "inspect_product": {
    "exception": "ValueError",
    "message": "Unsupported monetary precision at products[0].variants[0].price: source decimal cannot be represented without value loss"
  },
  "catalogue_price_population": {
    "exception": "ValueError",
    "message": "Unsupported monetary precision at products[0].variants[0].price: source decimal cannot be represented without value loss"
  },
  "audit_catalog": {
    "exception": "ValueError",
    "message": "Unsupported monetary precision at products[0].variants[0].price: source decimal cannot be represented without value loss"
  },
  "search.inspect_product CLI": {
    "argv": [
      "/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1363-e2-a2/.venv/bin/python",
      "-m",
      "search.inspect_product",
      "--index",
      "/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1363-e2-a2/.agflow/run/tmp/tmp3xdx_awo/products.json",
      "--product-key",
      "synthetic:precision"
    ],
    "exit": 1,
    "stdout": "",
    "stderr": "Product inspection failed: Unsupported monetary precision at products[0].variants[0].price: source decimal cannot be represented without value loss\n"
  },
  "search.catalog_audit CLI": {
    "argv": [
      "/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1363-e2-a2/.venv/bin/python",
      "-m",
      "search.catalog_audit",
      "--index",
      "/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1363-e2-a2/.agflow/run/tmp/tmp3xdx_awo/products.json",
      "--source-population",
      "synthetic"
    ],
    "exit": 0,
    "stdout": "{\n  \"schema_version\": 1,\n  \"population\": {\n    \"kind\": \"synthetic\",\n    \"label\": \"Synthetic test population; not catalogue observations\",\n    \"products\": 1,\n    \"variant_rows\": 2,\n    \"unique_skus\": 1,\n    \"source_metadata\": {},\n    \"limitations\": [\n      \"Denominators refer only to supplied products; no population extrapolation.\",\n      \"No customer frequency, traffic, orders, revenue or search-quality measurements.\",\n      \"Examples capped at 10 per diagnostic; raw paths are not semantic classifications.\",\n      \"Root counts use retained paths; alternate variant ancestry is not reconstructed.\"\n    ]\n  },\n  \"counts\": {\n    \"products\": 1,\n    \"variant_rows\": 2,\n    \"unique_skus\": 1,\n    \"by_type\": [\n      {\n        \"name\": \"софт\",\n        \"products\": 1,\n        \"variant_rows\": 2\n      }\n    ],\n    \"by_root\": [\n      {\n        \"name\": \"(missing)\",\n        \"products\": 1,\n        \"variant_rows\": 2\n      }\n    ]\n  },\n  \"diagnostics\": {\n    \"large_families\": {\n      \"count\": 0,\n      \"denominator\": 1,\n      \"unit\": \"products\",\n      \"definition\": \"Products with at least 1000 variant rows\",\n      \"examples\": []\n    },\n    \"unknown_price_variants\": {\n      \"count\": 0,\n      \"denominator\": 2,\n      \"unit\": \"variant_rows\",\n      \"definition\": \"Normalized price is null; includes raw zero and absent prices\",\n      \"examples\": []\n    },\n    \"raw_zero_price_variants\": {\n      \"count\": 0,\n      \"denominator\": 2,\n      \"unit\": \"variant_rows\",\n      \"definition\": \"Explicit raw price equals zero; absent raw price is not zero\",\n      \"examples\": []\n    },\n    \"all_unknown_price_products\": {\n      \"count\": 0,\n      \"denominator\": 1,\n      \"unit\": \"products\",\n      \"definition\": \"Nonempty families with no known positive variant price\",\n      \"examples\": []\n    },\n    \"truncated_name_proxy\": {\n      \"count\": 0,\n      \"denominator\": 2,\n      \"unit\": \"variant_rows\",\n      \"definition\": \"Raw name length exactly 119; proxy, not proven truncation\",\n      \"examples\": []\n    },\n    \"duplicate_raw_names\": {\n      \"count\": 2,\n      \"denominator\": 2,\n      \"unit\": \"variant_rows\",\n      \"definition\": \"Rows participating in exact nonempty raw_name groups of size >= 2; review candidates, not necessarily redundant products\",\n      \"examples\": [\n        {\n          \"product_key\": \"synthetic:precision\",\n          \"name\": \"Synthetic precision\",\n          \"category_ids\": [],\n          \"category_path\": [],\n          \"sku\": \"A\",\n          \"raw_name\": \"Synthetic precision\",\n          \"url\": \"https://example.test/sku\",\n          \"group_rows\": 2\n        },\n        {\n          \"product_key\": \"synthetic:precision\",\n          \"name\": \"Synthetic precision\",\n          \"category_ids\": [],\n          \"category_path\": [],\n          \"sku\": \"A\",\n          \"raw_name\": \"Synthetic precision\",\n          \"url\": \"https://example.test/sku\",\n          \"group_rows\": 2\n        }\n      ]\n    },\n    \"duplicate_display_names\": {\n      \"count\": 0,\n      \"denominator\": 1,\n      \"unit\": \"products\",\n      \"definition\": \"Rows participating in exact nonempty name groups of size >= 2; review candidates, not necessarily redundant products\",\n      \"examples\": []\n    },\n    \"repeated_skus\": {\n      \"count\": 2,\n      \"denominator\": 2,\n      \"unit\": \"variant_rows\",\n      \"definition\": \"Rows participating in exact nonempty sku groups of size >= 2; review candidates, not necessarily redundant products\",\n      \"examples\": [\n        {\n          \"product_key\": \"synthetic:precision\",\n          \"name\": \"Synthetic precision\",\n          \"category_ids\": [],\n          \"category_path\": [],\n          \"sku\": \"A\",\n          \"raw_name\": \"Synthetic precision\",\n          \"url\": \"https://example.test/sku\",\n          \"group_rows\": 2\n        },\n        {\n          \"product_key\": \"synthetic:precision\",\n          \"name\": \"Synthetic precision\",\n          \"category_ids\": [],\n          \"category_path\": [],\n          \"sku\": \"A\",\n          \"raw_name\": \"Synthetic precision\",\n          \"url\": \"https://example.test/sku\",\n          \"group_rows\": 2\n        }\n      ]\n    },\n    \"category_anomalies\": {\n      \"count\": 0,\n      \"denominator\": 1,\n      \"unit\": \"products\",\n      \"definition\": \"Explicit identity/category or typed-parameter contradictions; rule-based candidates, not exhaustive category validation\",\n      \"examples\": []\n    },\n    \"missing_descriptions\": {\n      \"count\": 1,\n      \"denominator\": 1,\n      \"unit\": \"products\",\n      \"definition\": \"Empty description; no claim about search discoverability\",\n      \"examples\": [\n        {\n          \"product_key\": \"synthetic:precision\",\n          \"name\": \"Synthetic precision\",\n          \"category_ids\": [],\n          \"category_path\": []\n        }\n      ]\n    }\n  },\n  \"recommendations\": [\n    {\n      \"diagnostic\": \"duplicate_raw_names\",\n      \"action\": \"Review names with licence parameters before merging anything.\",\n      \"count\": 2,\n      \"denominator\": 2,\n      \"unit\": \"variant_rows\",\n      \"definition\": \"Rows participating in exact nonempty raw_name groups of size >= 2; review candidates, not necessarily redundant products\",\n      \"examples\": [\n        {\n          \"product_key\": \"synthetic:precision\",\n          \"name\": \"Synthetic precision\",\n          \"category_ids\": [],\n          \"category_path\": [],\n          \"sku\": \"A\",\n          \"raw_name\": \"Synthetic precision\",\n          \"url\": \"https://example.test/sku\",\n          \"group_rows\": 2\n        },\n        {\n          \"product_key\": \"synthetic:precision\",\n          \"name\": \"Synthetic precision\",\n          \"category_ids\": [],\n          \"category_path\": [],\n          \"sku\": \"A\",\n          \"raw_name\": \"Synthetic precision\",\n          \"url\": \"https://example.test/sku\",\n          \"group_rows\": 2\n        }\n      ]\n    },\n    {\n      \"diagnostic\": \"repeated_skus\",\n      \"action\": \"Review repeated SKU identities and import grouping before deduplication.\",\n      \"count\": 2,\n      \"denominator\": 2,\n      \"unit\": \"variant_rows\",\n      \"definition\": \"Rows participating in exact nonempty sku groups of size >= 2; review candidates, not necessarily redundant products\",\n      \"examples\": [\n        {\n          \"product_key\": \"synthetic:precision\",\n          \"name\": \"Synthetic precision\",\n          \"category_ids\": [],\n          \"category_path\": [],\n          \"sku\": \"A\",\n          \"raw_name\": \"Synthetic precision\",\n          \"url\": \"https://example.test/sku\",\n          \"group_rows\": 2\n        },\n        {\n          \"product_key\": \"synthetic:precision\",\n          \"name\": \"Synthetic precision\",\n          \"category_ids\": [],\n          \"category_path\": [],\n          \"sku\": \"A\",\n          \"raw_name\": \"Synthetic precision\",\n          \"url\": \"https://example.test/sku\",\n          \"group_rows\": 2\n        }\n      ]\n    },\n    {\n      \"diagnostic\": \"missing_descriptions\",\n      \"action\": \"Add sourced purpose and feature descriptions for these products.\",\n      \"count\": 1,\n      \"denominator\": 1,\n      \"unit\": \"products\",\n      \"definition\": \"Empty description; no claim about search discoverability\",\n      \"examples\": [\n        {\n          \"product_key\": \"synthetic:precision\",\n          \"name\": \"Synthetic precision\",\n          \"category_ids\": [],\n          \"category_path\": []\n        }\n      ]\n    }\n  ],\n  \"not_measured\": {\n    \"orphan_categories\": \"not_measured: products.json has no complete category tree; missing paths do not prove orphan categories\",\n    \"missing_aliases\": \"not_measured: requires sourced knowledge and query evaluation\",\n    \"undiscoverable_products\": \"not_measured: requires natural-query evaluation\"\n  }\n}\n",
    "stderr": ""
  },
  "search.analytics CLI": {
    "argv": [
      "/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1363-e2-a2/.venv/bin/python",
      "-m",
      "search.analytics",
      "--index",
      "/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1363-e2-a2/.agflow/run/tmp/tmp3xdx_awo/products.json",
      "--metrics",
      "/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1363-e2-a2/.agflow/run/tmp/tmp3xdx_awo/metrics.json",
      "--output",
      "/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1363-e2-a2/.agflow/run/tmp/tmp3xdx_awo/analytics.html",
      "--source-population",
      "synthetic"
    ],
    "exit": 2,
    "stdout": "",
    "stderr": "usage: python -m search.analytics [-h] [--index INDEX] [--metrics METRICS]\n                                  [--output OUTPUT]\n                                  [--source-population {unspecified,stratified_fixture,full_catalog,synthetic}]\npython -m search.analytics: error: Unsupported monetary precision at products[0].variants[0].price: source decimal cannot be represented without value loss\n"
  }
}
```

### Post-fix fractional-conflict

Literal source SHA-256: `da5c5e8eafd8c8a832d4b4e9225c7293677ae5c4dcbc8e797401dc6576c13eb4`.

```json
[{"product_key":"synthetic:precision","name":"Synthetic precision","variants":[{"sku": "A", "name": "Synthetic precision", "url": "https://example.test/sku", "currency": "RUB", "price": 0.123456789012345678901},{"sku": "A", "name": "Synthetic precision", "url": "https://example.test/sku", "currency": "RUR", "price": 0.123456789012345678902}]}]
```

Complete actual public outputs:

```json
{
  "inspect_product": {
    "exception": "ValueError",
    "message": "Unsupported monetary precision at products[0].variants[0].price: source decimal cannot be represented without value loss"
  },
  "catalogue_price_population": {
    "exception": "ValueError",
    "message": "Unsupported monetary precision at products[0].variants[0].price: source decimal cannot be represented without value loss"
  },
  "audit_catalog": {
    "exception": "ValueError",
    "message": "Unsupported monetary precision at products[0].variants[0].price: source decimal cannot be represented without value loss"
  },
  "search.inspect_product CLI": {
    "argv": [
      "/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1363-e2-a2/.venv/bin/python",
      "-m",
      "search.inspect_product",
      "--index",
      "/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1363-e2-a2/.agflow/run/tmp/tmp3xdx_awo/products.json",
      "--product-key",
      "synthetic:precision"
    ],
    "exit": 1,
    "stdout": "",
    "stderr": "Product inspection failed: Unsupported monetary precision at products[0].variants[0].price: source decimal cannot be represented without value loss\n"
  }
}
```

### Post-fix eur-conflict-control

Literal source SHA-256: `e724f79d1bb3638da78c7d20efe98876f7b365b84023094cf5ff4c9a67da8429`.

```json
[{"product_key":"synthetic:precision","name":"Synthetic precision","variants":[{"sku": "A", "name": "Synthetic precision", "url": "https://example.test/sku", "currency": "RUB", "price": 0.015625},{"sku": "A", "name": "Synthetic precision", "url": "https://example.test/sku", "currency": "EUR", "price": 0.015625},{"sku": "B", "name": "Synthetic precision", "url": "https://example.test/sku", "currency": "RUR", "price": 0.046875}]}]
```

Complete actual public outputs:

```json
{
  "inspect_product": {
    "returned": {
      "schema_version": 1,
      "source": {
        "products_sha256": "e724f79d1bb3638da78c7d20efe98876f7b365b84023094cf5ff4c9a67da8429",
        "product_count": 1,
        "catalog_date": null
      },
      "product": {
        "product_key": "synthetic:precision",
        "name": "Synthetic precision",
        "vendor": "",
        "vendor_url": null,
        "category_ids": [],
        "category_path": [],
        "product_type": "софт",
        "variants": [
          {
            "sku": "A",
            "name": "Synthetic precision",
            "url": "https://example.test/sku",
            "price": 0.015625,
            "oldprice": null,
            "currency": "RUB",
            "available": false,
            "params": [],
            "picture": null,
            "vendor_code": null,
            "description": "",
            "raw_fields": {}
          },
          {
            "sku": "A",
            "name": "Synthetic precision",
            "url": "https://example.test/sku",
            "price": 0.015625,
            "oldprice": null,
            "currency": "EUR",
            "available": false,
            "params": [],
            "picture": null,
            "vendor_code": null,
            "description": "",
            "raw_fields": {}
          },
          {
            "sku": "B",
            "name": "Synthetic precision",
            "url": "https://example.test/sku",
            "price": 0.046875,
            "oldprice": null,
            "currency": "RUR",
            "available": false,
            "params": [],
            "picture": null,
            "vendor_code": null,
            "description": "",
            "raw_fields": {}
          }
        ],
        "min_price": null,
        "available": false,
        "picture": null,
        "description": "",
        "raw_fields": {}
      },
      "variant_count": 3,
      "variant_dimensions": []
    }
  },
  "catalogue_price_population": {
    "returned": {
      "prices": [
        null,
        0.046875
      ],
      "diagnostics": {
        "identity": "exact SKU across all catalogue products",
        "raw_row_count": 3,
        "raw_known_row_count": 3,
        "raw_unknown_row_count": 0,
        "unique_sku_count": 2,
        "duplicate_row_count": 1,
        "known_sku_count": 1,
        "unknown_sku_count": 0,
        "excluded_conflict_count": 1,
        "conflicts": [
          {
            "sku": "A",
            "reason": "contradictory_known_price_or_currency",
            "known_evidence": [
              {
                "amount": 0.015625,
                "currency": "EUR"
              },
              {
                "amount": 0.015625,
                "currency": "RUB"
              }
            ]
          }
        ],
        "observed_known_currencies": [
          "EUR",
          "RUB",
          "RUR"
        ],
        "currency_policy": "RUB and RUR are aliases; no FX; conflicting SKUs excluded",
        "unknown_policy": "Missing/zero rows stay unknown; known evidence is counted once",
        "denominator": "unique_sku_count = known + unknown + excluded conflicts"
      }
    }
  },
  "audit_catalog": {
    "returned": {
      "schema_version": 1,
      "population": {
        "kind": "synthetic",
        "label": "Synthetic test population; not catalogue observations",
        "products": 1,
        "variant_rows": 3,
        "unique_skus": 2,
        "source_metadata": {},
        "limitations": [
          "Denominators refer only to supplied products; no population extrapolation.",
          "No customer frequency, traffic, orders, revenue or search-quality measurements.",
          "Examples capped at 10 per diagnostic; raw paths are not semantic classifications.",
          "Root counts use retained paths; alternate variant ancestry is not reconstructed."
        ]
      },
      "counts": {
        "products": 1,
        "variant_rows": 3,
        "unique_skus": 2,
        "by_type": [
          {
            "name": "софт",
            "products": 1,
            "variant_rows": 3
          }
        ],
        "by_root": [
          {
            "name": "(missing)",
            "products": 1,
            "variant_rows": 3
          }
        ]
      },
      "diagnostics": {
        "large_families": {
          "count": 0,
          "denominator": 1,
          "unit": "products",
          "definition": "Products with at least 1000 variant rows",
          "examples": []
        },
        "unknown_price_variants": {
          "count": 0,
          "denominator": 3,
          "unit": "variant_rows",
          "definition": "Normalized price is null; includes raw zero and absent prices",
          "examples": []
        },
        "raw_zero_price_variants": {
          "count": 0,
          "denominator": 3,
          "unit": "variant_rows",
          "definition": "Explicit raw price equals zero; absent raw price is not zero",
          "examples": []
        },
        "all_unknown_price_products": {
          "count": 0,
          "denominator": 1,
          "unit": "products",
          "definition": "Nonempty families with no known positive variant price",
          "examples": []
        },
        "truncated_name_proxy": {
          "count": 0,
          "denominator": 3,
          "unit": "variant_rows",
          "definition": "Raw name length exactly 119; proxy, not proven truncation",
          "examples": []
        },
        "duplicate_raw_names": {
          "count": 3,
          "denominator": 3,
          "unit": "variant_rows",
          "definition": "Rows participating in exact nonempty raw_name groups of size >= 2; review candidates, not necessarily redundant products",
          "examples": [
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "A",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 3
            },
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "A",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 3
            },
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "B",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 3
            }
          ]
        },
        "duplicate_display_names": {
          "count": 0,
          "denominator": 1,
          "unit": "products",
          "definition": "Rows participating in exact nonempty name groups of size >= 2; review candidates, not necessarily redundant products",
          "examples": []
        },
        "repeated_skus": {
          "count": 2,
          "denominator": 3,
          "unit": "variant_rows",
          "definition": "Rows participating in exact nonempty sku groups of size >= 2; review candidates, not necessarily redundant products",
          "examples": [
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "A",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 2
            },
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "A",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 2
            }
          ]
        },
        "category_anomalies": {
          "count": 0,
          "denominator": 1,
          "unit": "products",
          "definition": "Explicit identity/category or typed-parameter contradictions; rule-based candidates, not exhaustive category validation",
          "examples": []
        },
        "missing_descriptions": {
          "count": 1,
          "denominator": 1,
          "unit": "products",
          "definition": "Empty description; no claim about search discoverability",
          "examples": [
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": []
            }
          ]
        }
      },
      "recommendations": [
        {
          "diagnostic": "duplicate_raw_names",
          "action": "Review names with licence parameters before merging anything.",
          "count": 3,
          "denominator": 3,
          "unit": "variant_rows",
          "definition": "Rows participating in exact nonempty raw_name groups of size >= 2; review candidates, not necessarily redundant products",
          "examples": [
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "A",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 3
            },
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "A",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 3
            },
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "B",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 3
            }
          ]
        },
        {
          "diagnostic": "repeated_skus",
          "action": "Review repeated SKU identities and import grouping before deduplication.",
          "count": 2,
          "denominator": 3,
          "unit": "variant_rows",
          "definition": "Rows participating in exact nonempty sku groups of size >= 2; review candidates, not necessarily redundant products",
          "examples": [
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "A",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 2
            },
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": [],
              "sku": "A",
              "raw_name": "Synthetic precision",
              "url": "https://example.test/sku",
              "group_rows": 2
            }
          ]
        },
        {
          "diagnostic": "missing_descriptions",
          "action": "Add sourced purpose and feature descriptions for these products.",
          "count": 1,
          "denominator": 1,
          "unit": "products",
          "definition": "Empty description; no claim about search discoverability",
          "examples": [
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": []
            }
          ]
        }
      ],
      "not_measured": {
        "orphan_categories": "not_measured: products.json has no complete category tree; missing paths do not prove orphan categories",
        "missing_aliases": "not_measured: requires sourced knowledge and query evaluation",
        "undiscoverable_products": "not_measured: requires natural-query evaluation"
      }
    }
  }
}
```

### Post-fix unknown-known-rejection

Literal source SHA-256: `37f5672c4324717f7ea0e5f6bcedd3df53b0a4f332fcfc63a196d03cf60d663d`.

```json
[{"product_key":"synthetic:precision","name":"Synthetic precision","variants":[{"sku": "A", "name": "Synthetic precision", "url": "https://example.test/sku", "currency": "UNKNOWN", "price": 0.015625}]}]
```

Complete actual public outputs:

```json
{
  "inspect_product": {
    "returned": {
      "schema_version": 1,
      "source": {
        "products_sha256": "37f5672c4324717f7ea0e5f6bcedd3df53b0a4f332fcfc63a196d03cf60d663d",
        "product_count": 1,
        "catalog_date": null
      },
      "product": {
        "product_key": "synthetic:precision",
        "name": "Synthetic precision",
        "vendor": "",
        "vendor_url": null,
        "category_ids": [],
        "category_path": [],
        "product_type": "софт",
        "variants": [
          {
            "sku": "A",
            "name": "Synthetic precision",
            "url": "https://example.test/sku",
            "price": 0.015625,
            "oldprice": null,
            "currency": "UNKNOWN",
            "available": false,
            "params": [],
            "picture": null,
            "vendor_code": null,
            "description": "",
            "raw_fields": {}
          }
        ],
        "min_price": null,
        "available": false,
        "picture": null,
        "description": "",
        "raw_fields": {}
      },
      "variant_count": 1,
      "variant_dimensions": []
    }
  },
  "catalogue_price_population": {
    "exception": "ValueError",
    "message": "Catalogue model requires RUB/RUR prices; currency conversion is not modeled"
  },
  "audit_catalog": {
    "returned": {
      "schema_version": 1,
      "population": {
        "kind": "synthetic",
        "label": "Synthetic test population; not catalogue observations",
        "products": 1,
        "variant_rows": 1,
        "unique_skus": 1,
        "source_metadata": {},
        "limitations": [
          "Denominators refer only to supplied products; no population extrapolation.",
          "No customer frequency, traffic, orders, revenue or search-quality measurements.",
          "Examples capped at 10 per diagnostic; raw paths are not semantic classifications.",
          "Root counts use retained paths; alternate variant ancestry is not reconstructed."
        ]
      },
      "counts": {
        "products": 1,
        "variant_rows": 1,
        "unique_skus": 1,
        "by_type": [
          {
            "name": "софт",
            "products": 1,
            "variant_rows": 1
          }
        ],
        "by_root": [
          {
            "name": "(missing)",
            "products": 1,
            "variant_rows": 1
          }
        ]
      },
      "diagnostics": {
        "large_families": {
          "count": 0,
          "denominator": 1,
          "unit": "products",
          "definition": "Products with at least 1000 variant rows",
          "examples": []
        },
        "unknown_price_variants": {
          "count": 0,
          "denominator": 1,
          "unit": "variant_rows",
          "definition": "Normalized price is null; includes raw zero and absent prices",
          "examples": []
        },
        "raw_zero_price_variants": {
          "count": 0,
          "denominator": 1,
          "unit": "variant_rows",
          "definition": "Explicit raw price equals zero; absent raw price is not zero",
          "examples": []
        },
        "all_unknown_price_products": {
          "count": 0,
          "denominator": 1,
          "unit": "products",
          "definition": "Nonempty families with no known positive variant price",
          "examples": []
        },
        "truncated_name_proxy": {
          "count": 0,
          "denominator": 1,
          "unit": "variant_rows",
          "definition": "Raw name length exactly 119; proxy, not proven truncation",
          "examples": []
        },
        "duplicate_raw_names": {
          "count": 0,
          "denominator": 1,
          "unit": "variant_rows",
          "definition": "Rows participating in exact nonempty raw_name groups of size >= 2; review candidates, not necessarily redundant products",
          "examples": []
        },
        "duplicate_display_names": {
          "count": 0,
          "denominator": 1,
          "unit": "products",
          "definition": "Rows participating in exact nonempty name groups of size >= 2; review candidates, not necessarily redundant products",
          "examples": []
        },
        "repeated_skus": {
          "count": 0,
          "denominator": 1,
          "unit": "variant_rows",
          "definition": "Rows participating in exact nonempty sku groups of size >= 2; review candidates, not necessarily redundant products",
          "examples": []
        },
        "category_anomalies": {
          "count": 0,
          "denominator": 1,
          "unit": "products",
          "definition": "Explicit identity/category or typed-parameter contradictions; rule-based candidates, not exhaustive category validation",
          "examples": []
        },
        "missing_descriptions": {
          "count": 1,
          "denominator": 1,
          "unit": "products",
          "definition": "Empty description; no claim about search discoverability",
          "examples": [
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": []
            }
          ]
        }
      },
      "recommendations": [
        {
          "diagnostic": "missing_descriptions",
          "action": "Add sourced purpose and feature descriptions for these products.",
          "count": 1,
          "denominator": 1,
          "unit": "products",
          "definition": "Empty description; no claim about search discoverability",
          "examples": [
            {
              "product_key": "synthetic:precision",
              "name": "Synthetic precision",
              "category_ids": [],
              "category_path": []
            }
          ]
        }
      ],
      "not_measured": {
        "orphan_categories": "not_measured: products.json has no complete category tree; missing paths do not prove orphan categories",
        "missing_aliases": "not_measured: requires sourced knowledge and query evaluation",
        "undiscoverable_products": "not_measured: requires natural-query evaluation"
      }
    }
  }
}
```

### Post-fix tiny-finite-rejection

Literal source SHA-256: `89e34f6a4a3790dd4147dfb606e8962b532579350a605db02ae1d1a1eb55e39c`.

```json
[{"product_key":"synthetic:precision","name":"Synthetic precision","variants":[{"sku": "A", "name": "Synthetic precision", "url": "https://example.test/sku", "currency": "RUR", "price": 1e-400}]}]
```

Complete actual public outputs:

```json
{
  "inspect_product": {
    "exception": "ValueError",
    "message": "Unsupported monetary precision at products[0].variants[0].price: source decimal cannot be represented without value loss"
  },
  "catalogue_price_population": {
    "exception": "ValueError",
    "message": "Unsupported monetary precision at products[0].variants[0].price: source decimal cannot be represented without value loss"
  },
  "audit_catalog": {
    "exception": "ValueError",
    "message": "Unsupported monetary precision at products[0].variants[0].price: source decimal cannot be represented without value loss"
  }
}
```

### Post-fix nonfinite-rejection

Literal source SHA-256: `c6548754c9ce2798082912f179427b24b494ac049e444467f177b6749ac7133e`.

```json
[{"product_key":"synthetic:precision","name":"Synthetic precision","variants":[{"sku": "A", "name": "Synthetic precision", "url": "https://example.test/sku", "currency": "RUR", "price": NaN}]}]
```

Complete actual public outputs:

```json
{
  "inspect_product": {
    "exception": "ValueError",
    "message": "Nonfinite JSON number: NaN"
  },
  "catalogue_price_population": {
    "exception": "ValueError",
    "message": "price must be a finite positive number or None"
  },
  "audit_catalog": {
    "exception": "ValueError",
    "message": "price must be a finite positive number or None"
  }
}
```

### Post-fix assessment and remaining gate

All nine unchanged strict cases pass. Both large-cent and high-significance fractional conflicts now reject explicitly for unsupported monetary decimal precision before models or reports; their inspector, audit and analytics CLI captures above retain the complete rejection output. Supported RUR/RUB subcent and EUR-conflict controls retain the independent exact totals and caller/source immutability checks. Unknown known currency, tiny finite underflow and NaN remain rejected. No production code or oracle was changed by this audit.

Canonical unfiltered `bash scripts/check.sh`: NOT RUN on this integrated branch. No full-suite/install/publication admission was granted; R1002 is reserved for T1367. A2 remains incomplete until a separately admitted canonical exit0. No full-feed or performance claim is made.
