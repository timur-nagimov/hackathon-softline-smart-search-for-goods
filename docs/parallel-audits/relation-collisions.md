# Relation direction and source identity collision audit

Date: 2026-11-27. Task: T-1361. Synthetic bounded audit, not catalogue-quality or
performance certification.

## Revision, execution and scope

Runtime source: reviewed main `b90c404f9b9f756b3f0a9c90e27d14eb5cc9887f`.
Regression and transcript revision: `b1a53057c6b0d1b01980f3195434f09ab8b7b62e`.
After capture, `git fetch origin main` and `git merge --no-edit origin/main`
reported already up to date at that same reviewed main. Actual runner:
`nagimov-timur-x`, checkout under `/Users/nagimov-timur` (R-1001),
Python 3.15.0, uv 0.13.8. No install, network acquisition, full feed or server.

Read AGENTS.md, SPEC F2/F4 and AC-3/6, models, architecture, board and existing
loader/recommendation/history tests before choosing these combinations.
Existing tests already reject a basic reverse edge and incorrect configuration;
these witnesses add two separate pairs of equally named products with vendor
forms differing only by legal suffix, exact key aliases, a valid second pair,
and missing-target/history combinations. All keys and SKUs are distinct.
Every product has the same version, platform, edition and architecture, so those
attributes alone cannot accidentally distinguish the controls.

Only the two assigned new files change. Runtime, knowledge, frozen evaluation
and shared files are untouched. No wiring or interface change is required.

## Independent expected outcomes

The oracle is the explicit literal product key and SKU tuple in the synthetic
input. It does not call a private resolver, normalize vendors, compare display
names or derive expected results from returned evidence. A certificate applies
to its stated endpoints and exact SKU subjects. A successor points only from its
stated source expression to its stated target key; an absent subject stays absent.
A separately supplied reverse statement is independent evidence.

| Input ID | Query and boundary | Independently expected and observed result |
| --- | --- | --- |
| valid-primary | `qvault primary`; alias →7101, matrix 7101/qa→7201/ha | Exactly 7201/ha, certified using source 7101/qa. |
| sibling-alias | `qvault sibling`; alias →7102; only 7101/qa has an edge | No recommendation, despite equal source names/vendor forms. |
| wrong-source-subject | `qvault primary`; source key 7101 but certificate SKU qb belongs to 7102 | No recommendation. |
| wrong-target-subject | `qvault primary`; target key 7201 but certificate SKU hb belongs to 7202 | No recommendation. |
| reverse-endpoints | `harbor primary` →7201; reverse edge endpoints, retain original qa→ha subjects | No recommendation; matching configuration text cannot reverse SKU subjects. |
| same-name-source-key | `qvault primary` →7101; edge instead starts at equally named 7102 | No recommendation. |
| missing-target | `qvault primary`; edge target 7299 absent, equally named 7201/7202 remain | No recommendation or substitution. |
| independent-sibling-edge | `qvault sibling`; add explicit 7102/qb→7202/hb beside primary edge | Exactly 7202/hb with sibling provenance; primary edge is not reused. |
| forward | `Old Harbor`; exact historical 7001 and successor →7201 beside name twin 7202 | Historical product 7001 retained; only 7201 is successor; no compatibility card. |
| current-name | `Harbor Guard`; only forward Old Harbor→7201 evidence exists | No inferred inverse successor or history source; no compatibility card. |
| missing-subject | `Old Harbor`; remove 7201, retain equally named 7202 | Historical 7001 retained; no successor and no compatibility card. |
| explicit-reverse | `Harbor Guard`; replace history row with explicit reverse expression→7001 | Only 7001 is successor, with that reverse statement's original source/date. |

All product numbers above are `group:` keys. The full input objects and complete
public outputs, without field projection, follow below. Catalogue order is the
listed order for the transcript. Each case is additionally tested with reversed
catalogue order. For ambiguous exact display names, the chosen primary product
may depend on order; the assertions concern the explicitly sourced successor and
certificate subjects, not an invented rule resolving that ambiguity.

## Verification and limits

- `uv run --offline --no-sync pytest -q tests/test_independent_relation_collisions.py`:
  exit 0, **24 passed in 3.33s** (12 boundaries × two catalogue orders).
- `uv run --offline --no-sync ruff check tests/test_independent_relation_collisions.py`:
  exit 0, all checks passed.
- `uv run --offline --no-sync python tests/test_independent_relation_collisions.py`:
  exit 0; complete transcript captured below. Each observation calls public
  `load_knowledge`, `understand`, then `recommend` with product identities from
  understanding. The fixed clock is 2026-11-27T00:00:00Z.
- Every observation asserts the catalogue, caller's matched-key list, loaded
  vocabulary and all three input YAML files remain unchanged. Positive controls
  assert the entire certificate badge and original provenance. Corrupted
  controls require an empty recommendation list; no skip/xfail or weakened test.
- `git diff --check`: exit 0.

No novel defect was found within these explicit boundaries, so there is no new
production repair handoff. This does not certify arbitrary duplicate-name query
resolution, real certificates, alternative SKU selection or real catalogue
coverage. In particular, the pending T-1253 actual selected source-SKU binding
issue is known neighboring work: these products intentionally have one SKU each.
The capture is synthetic evidence only; `.invalid` URLs are never fetched.

**A1:** verified by the 12 explicit inputs, assertions and full transcript.
**A2:** focused controls/input preservation verified; integrated unfiltered
`bash scripts/check.sh` remains **unverified**. Lead rules #3632/#3731 hold
canonical admission under T-1355/current-main recovery. Slot requested in #3761
for actual R-1001; no full suite started and no canonical success claimed.
Submission must wait for explicit serial admission and a retained unfiltered
exit 0 on the then-integrated branch. This report is not a passing submission.
Lead #3779 confirmed the slot is unavailable, directs committed report/diff/handoff
then blocked status, and reserves T-1355's recovery canonical on R-1002.

## Full reproducible public transcript

Run the one-shot command above from the checkout; the module also supplies the
pytest tests. `synthetic_catalog` contains every Product/Variant input field.
Each case records its query, catalogue subset/order, full alias/relation inputs,
and complete QueryUnderstanding and recommendation outputs. Intents are an
empty schema-version-1 entry list in every case; relations also have schema
version 1. Keys in `matched_keys` are the actual caller input to recommend.

```json
{
  "cases": {
    "current-name": {
      "actual": {
        "cards": [],
        "matched_keys": [
          "group:7201"
        ],
        "understanding": {
          "constraints": {},
          "entities": [
            {
              "kind": "product",
              "matched": "harbor guard",
              "mechanism": "exact",
              "name": "Harbor Guard",
              "product_key": "group:7201"
            }
          ],
          "intent": "product",
          "mechanisms": [
            "normalization",
            "exact"
          ],
          "normalized": "harbor guard",
          "sources": []
        }
      },
      "aliases": [
        {
          "direction": "source_to_target",
          "evidence_status": "synthetic-test-only",
          "note": "Synthetic collision control; no external evidence claimed",
          "scope": "Only the stated target key",
          "source": "Old Harbor",
          "source_url": "https://example.invalid/vocabulary",
          "target": "group:7201",
          "type": "successor",
          "verified_by": "synthetic T-1361",
          "verified_on": "2026-11-26"
        }
      ],
      "products": [
        "group:7101",
        "group:7102",
        "group:7201",
        "group:7202",
        "group:7001"
      ],
      "query": "Harbor Guard",
      "relations": []
    },
    "explicit-reverse": {
      "actual": {
        "cards": [],
        "matched_keys": [
          "group:7201"
        ],
        "understanding": {
          "constraints": {},
          "entities": [
            {
              "kind": "product",
              "matched": "harbor guard",
              "mechanism": "exact",
              "name": "Harbor Guard",
              "product_key": "group:7201"
            },
            {
              "evidence_status": "synthetic-test-only",
              "kind": "successor",
              "matched": "Harbor Guard",
              "mechanism": "successor",
              "name": "Old Harbor",
              "product_key": "group:7001",
              "relation": "successor",
              "scope": "Only the stated target key",
              "target": "group:7001"
            }
          ],
          "intent": "product",
          "mechanisms": [
            "normalization",
            "exact",
            "successor"
          ],
          "normalized": "harbor guard",
          "sources": [
            {
              "date": "2026-11-26",
              "evidence_status": "synthetic-test-only",
              "from": "Harbor Guard",
              "note": "Synthetic collision control; no external evidence claimed",
              "relation": "successor",
              "scope": "Only the stated target key",
              "source": "https://example.invalid/vocabulary",
              "to": "group:7001",
              "verified_by": "synthetic T-1361"
            }
          ]
        }
      },
      "aliases": [
        {
          "direction": "source_to_target",
          "evidence_status": "synthetic-test-only",
          "note": "Synthetic collision control; no external evidence claimed",
          "scope": "Only the stated target key",
          "source": "Harbor Guard",
          "source_url": "https://example.invalid/vocabulary",
          "target": "group:7001",
          "type": "successor",
          "verified_by": "synthetic T-1361",
          "verified_on": "2026-11-26"
        }
      ],
      "products": [
        "group:7101",
        "group:7102",
        "group:7201",
        "group:7202",
        "group:7001"
      ],
      "query": "Harbor Guard",
      "relations": []
    },
    "forward": {
      "actual": {
        "cards": [],
        "matched_keys": [
          "group:7001"
        ],
        "understanding": {
          "constraints": {},
          "entities": [
            {
              "kind": "product",
              "matched": "old harbor",
              "mechanism": "exact",
              "name": "Old Harbor",
              "product_key": "group:7001"
            },
            {
              "evidence_status": "synthetic-test-only",
              "kind": "successor",
              "matched": "Old Harbor",
              "mechanism": "successor",
              "name": "Harbor Guard",
              "product_key": "group:7201",
              "relation": "successor",
              "scope": "Only the stated target key",
              "target": "group:7201"
            }
          ],
          "intent": "product",
          "mechanisms": [
            "normalization",
            "exact",
            "successor"
          ],
          "normalized": "old harbor",
          "sources": [
            {
              "date": "2026-11-26",
              "evidence_status": "synthetic-test-only",
              "from": "Old Harbor",
              "note": "Synthetic collision control; no external evidence claimed",
              "relation": "successor",
              "scope": "Only the stated target key",
              "source": "https://example.invalid/vocabulary",
              "to": "group:7201",
              "verified_by": "synthetic T-1361"
            }
          ]
        }
      },
      "aliases": [
        {
          "direction": "source_to_target",
          "evidence_status": "synthetic-test-only",
          "note": "Synthetic collision control; no external evidence claimed",
          "scope": "Only the stated target key",
          "source": "Old Harbor",
          "source_url": "https://example.invalid/vocabulary",
          "target": "group:7201",
          "type": "successor",
          "verified_by": "synthetic T-1361",
          "verified_on": "2026-11-26"
        }
      ],
      "products": [
        "group:7101",
        "group:7102",
        "group:7201",
        "group:7202",
        "group:7001"
      ],
      "query": "Old Harbor",
      "relations": []
    },
    "independent-sibling-edge": {
      "actual": {
        "cards": [
          {
            "badges": [
              {
                "conditions": {
                  "caveat": "Synthetic only",
                  "compatibility_badge_eligible": true,
                  "direction": "source_to_target",
                  "evidence_status": "verified_matrix",
                  "id": "sibling-matrix",
                  "matrix_url": "https://example.invalid/matrix",
                  "reason": "Synthetic directed configuration control",
                  "source": "group:7102",
                  "source_architecture": "x86_64",
                  "source_edition": "Audit",
                  "source_platform": "Linux",
                  "source_sku": "qb",
                  "source_url": "https://example.invalid/evidence",
                  "source_version": "1",
                  "target": "group:7202",
                  "target_architecture": "x86_64",
                  "target_edition": "Audit",
                  "target_platform": "Linux",
                  "target_sku": "hb",
                  "target_version": "1",
                  "type": "compatible_with",
                  "valid_until": "2026-12-01",
                  "verified_by": "synthetic T-1361",
                  "verified_on": "2026-11-26"
                },
                "date": "2026-11-26",
                "label": "Совместимость подтверждена для выбранной конфигурации",
                "source": "https://example.invalid/matrix"
              }
            ],
            "category": null,
            "category_ids": [],
            "caveat": "Synthetic only",
            "compatibility_badge_eligible": true,
            "date": "2026-11-26",
            "evidence_status": "verified_matrix",
            "explanation": "Synthetic directed configuration control Synthetic only",
            "name": "Harbor Guard",
            "picture": null,
            "price": null,
            "product_key": "group:7202",
            "provenance": {
              "caveat": "Synthetic only",
              "compatibility_badge_eligible": true,
              "direction": "source_to_target",
              "evidence_status": "verified_matrix",
              "id": "sibling-matrix",
              "matrix_url": "https://example.invalid/matrix",
              "reason": "Synthetic directed configuration control",
              "source": "group:7102",
              "source_architecture": "x86_64",
              "source_edition": "Audit",
              "source_platform": "Linux",
              "source_sku": "qb",
              "source_url": "https://example.invalid/evidence",
              "source_version": "1",
              "target": "group:7202",
              "target_architecture": "x86_64",
              "target_edition": "Audit",
              "target_platform": "Linux",
              "target_sku": "hb",
              "target_version": "1",
              "type": "compatible_with",
              "valid_until": "2026-12-01",
              "verified_by": "synthetic T-1361",
              "verified_on": "2026-11-26"
            },
            "reason": "Synthetic directed configuration control",
            "relation": "compatible_with",
            "score": 1,
            "score_components": {
              "sourced_relation": 1
            },
            "section": "Совместимо / может понадобиться",
            "selected_sku": "hb",
            "source": "https://example.invalid/evidence",
            "task_templates": [],
            "url": "https://example.invalid/hb",
            "variants": [
              {
                "available": true,
                "currency": "RUR",
                "description": "",
                "name": "Harbor Guard",
                "oldprice": null,
                "params": [
                  {
                    "name": "Версия",
                    "unit": null,
                    "value": "1"
                  },
                  {
                    "name": "ОС",
                    "unit": null,
                    "value": "Linux"
                  },
                  {
                    "name": "Редакция",
                    "unit": null,
                    "value": "Audit"
                  },
                  {
                    "name": "Архитектура",
                    "unit": null,
                    "value": "x86_64"
                  }
                ],
                "picture": null,
                "price": null,
                "raw_fields": {},
                "sku": "hb",
                "url": "https://example.invalid/hb",
                "vendor_code": null
              }
            ],
            "verified_by": "synthetic T-1361"
          }
        ],
        "matched_keys": [
          "group:7102"
        ],
        "understanding": {
          "constraints": {},
          "entities": [
            {
              "evidence_status": "synthetic-test-only",
              "kind": "product",
              "matched": "qvault sibling",
              "mechanism": "alias",
              "name": "Quartz Vault",
              "product_key": "group:7102",
              "relation": "alias",
              "scope": "Only the stated target key",
              "target": "group:7102"
            }
          ],
          "intent": "product",
          "mechanisms": [
            "alias"
          ],
          "normalized": "qvault sibling",
          "sources": [
            {
              "date": "2026-11-26",
              "evidence_status": "synthetic-test-only",
              "from": "qvault sibling",
              "note": "Synthetic collision control; no external evidence claimed",
              "relation": "alias",
              "scope": "Only the stated target key",
              "source": "https://example.invalid/vocabulary",
              "to": "group:7102",
              "verified_by": "synthetic T-1361"
            }
          ]
        }
      },
      "aliases": [
        {
          "direction": "source_to_target",
          "evidence_status": "synthetic-test-only",
          "note": "Synthetic collision control; no external evidence claimed",
          "scope": "Only the stated target key",
          "source": "qvault primary",
          "source_url": "https://example.invalid/vocabulary",
          "target": "group:7101",
          "type": "alias",
          "verified_by": "synthetic T-1361",
          "verified_on": "2026-11-26"
        },
        {
          "direction": "source_to_target",
          "evidence_status": "synthetic-test-only",
          "note": "Synthetic collision control; no external evidence claimed",
          "scope": "Only the stated target key",
          "source": "qvault sibling",
          "source_url": "https://example.invalid/vocabulary",
          "target": "group:7102",
          "type": "alias",
          "verified_by": "synthetic T-1361",
          "verified_on": "2026-11-26"
        }
      ],
      "products": [
        "group:7101",
        "group:7102",
        "group:7201",
        "group:7202",
        "group:7001"
      ],
      "query": "qvault sibling",
      "relations": [
        {
          "caveat": "Synthetic only",
          "compatibility_badge_eligible": true,
          "direction": "source_to_target",
          "evidence_status": "verified_matrix",
          "id": "synthetic-matrix",
          "matrix_url": "https://example.invalid/matrix",
          "reason": "Synthetic directed configuration control",
          "source": "group:7101",
          "source_architecture": "x86_64",
          "source_edition": "Audit",
          "source_platform": "Linux",
          "source_sku": "qa",
          "source_url": "https://example.invalid/evidence",
          "source_version": "1",
          "target": "group:7201",
          "target_architecture": "x86_64",
          "target_edition": "Audit",
          "target_platform": "Linux",
          "target_sku": "ha",
          "target_version": "1",
          "type": "compatible_with",
          "valid_until": "2026-12-01",
          "verified_by": "synthetic T-1361",
          "verified_on": "2026-11-26"
        },
        {
          "caveat": "Synthetic only",
          "compatibility_badge_eligible": true,
          "direction": "source_to_target",
          "evidence_status": "verified_matrix",
          "id": "sibling-matrix",
          "matrix_url": "https://example.invalid/matrix",
          "reason": "Synthetic directed configuration control",
          "source": "group:7102",
          "source_architecture": "x86_64",
          "source_edition": "Audit",
          "source_platform": "Linux",
          "source_sku": "qb",
          "source_url": "https://example.invalid/evidence",
          "source_version": "1",
          "target": "group:7202",
          "target_architecture": "x86_64",
          "target_edition": "Audit",
          "target_platform": "Linux",
          "target_sku": "hb",
          "target_version": "1",
          "type": "compatible_with",
          "valid_until": "2026-12-01",
          "verified_by": "synthetic T-1361",
          "verified_on": "2026-11-26"
        }
      ]
    },
    "missing-subject": {
      "actual": {
        "cards": [],
        "matched_keys": [
          "group:7001"
        ],
        "understanding": {
          "constraints": {},
          "entities": [
            {
              "kind": "product",
              "matched": "old harbor",
              "mechanism": "exact",
              "name": "Old Harbor",
              "product_key": "group:7001"
            }
          ],
          "intent": "product",
          "mechanisms": [
            "normalization",
            "exact"
          ],
          "normalized": "old harbor",
          "sources": []
        }
      },
      "aliases": [
        {
          "direction": "source_to_target",
          "evidence_status": "synthetic-test-only",
          "note": "Synthetic collision control; no external evidence claimed",
          "scope": "Only the stated target key",
          "source": "Old Harbor",
          "source_url": "https://example.invalid/vocabulary",
          "target": "group:7201",
          "type": "successor",
          "verified_by": "synthetic T-1361",
          "verified_on": "2026-11-26"
        }
      ],
      "products": [
        "group:7101",
        "group:7102",
        "group:7202",
        "group:7001"
      ],
      "query": "Old Harbor",
      "relations": []
    },
    "missing-target": {
      "actual": {
        "cards": [],
        "matched_keys": [
          "group:7101"
        ],
        "understanding": {
          "constraints": {},
          "entities": [
            {
              "evidence_status": "synthetic-test-only",
              "kind": "product",
              "matched": "qvault primary",
              "mechanism": "alias",
              "name": "Quartz Vault",
              "product_key": "group:7101",
              "relation": "alias",
              "scope": "Only the stated target key",
              "target": "group:7101"
            }
          ],
          "intent": "product",
          "mechanisms": [
            "alias"
          ],
          "normalized": "qvault primary",
          "sources": [
            {
              "date": "2026-11-26",
              "evidence_status": "synthetic-test-only",
              "from": "qvault primary",
              "note": "Synthetic collision control; no external evidence claimed",
              "relation": "alias",
              "scope": "Only the stated target key",
              "source": "https://example.invalid/vocabulary",
              "to": "group:7101",
              "verified_by": "synthetic T-1361"
            }
          ]
        }
      },
      "aliases": [
        {
          "direction": "source_to_target",
          "evidence_status": "synthetic-test-only",
          "note": "Synthetic collision control; no external evidence claimed",
          "scope": "Only the stated target key",
          "source": "qvault primary",
          "source_url": "https://example.invalid/vocabulary",
          "target": "group:7101",
          "type": "alias",
          "verified_by": "synthetic T-1361",
          "verified_on": "2026-11-26"
        },
        {
          "direction": "source_to_target",
          "evidence_status": "synthetic-test-only",
          "note": "Synthetic collision control; no external evidence claimed",
          "scope": "Only the stated target key",
          "source": "qvault sibling",
          "source_url": "https://example.invalid/vocabulary",
          "target": "group:7102",
          "type": "alias",
          "verified_by": "synthetic T-1361",
          "verified_on": "2026-11-26"
        }
      ],
      "products": [
        "group:7101",
        "group:7102",
        "group:7201",
        "group:7202",
        "group:7001"
      ],
      "query": "qvault primary",
      "relations": [
        {
          "caveat": "Synthetic only",
          "compatibility_badge_eligible": true,
          "direction": "source_to_target",
          "evidence_status": "verified_matrix",
          "id": "synthetic-matrix",
          "matrix_url": "https://example.invalid/matrix",
          "reason": "Synthetic directed configuration control",
          "source": "group:7101",
          "source_architecture": "x86_64",
          "source_edition": "Audit",
          "source_platform": "Linux",
          "source_sku": "qa",
          "source_url": "https://example.invalid/evidence",
          "source_version": "1",
          "target": "group:7299",
          "target_architecture": "x86_64",
          "target_edition": "Audit",
          "target_platform": "Linux",
          "target_sku": "ha",
          "target_version": "1",
          "type": "compatible_with",
          "valid_until": "2026-12-01",
          "verified_by": "synthetic T-1361",
          "verified_on": "2026-11-26"
        }
      ]
    },
    "reverse-endpoints": {
      "actual": {
        "cards": [],
        "matched_keys": [
          "group:7201"
        ],
        "understanding": {
          "constraints": {},
          "entities": [
            {
              "evidence_status": "synthetic-test-only",
              "kind": "product",
              "matched": "harbor primary",
              "mechanism": "alias",
              "name": "Harbor Guard",
              "product_key": "group:7201",
              "relation": "alias",
              "scope": "Only the stated target key",
              "target": "group:7201"
            }
          ],
          "intent": "product",
          "mechanisms": [
            "alias"
          ],
          "normalized": "harbor primary",
          "sources": [
            {
              "date": "2026-11-26",
              "evidence_status": "synthetic-test-only",
              "from": "harbor primary",
              "note": "Synthetic collision control; no external evidence claimed",
              "relation": "alias",
              "scope": "Only the stated target key",
              "source": "https://example.invalid/vocabulary",
              "to": "group:7201",
              "verified_by": "synthetic T-1361"
            }
          ]
        }
      },
      "aliases": [
        {
          "direction": "source_to_target",
          "evidence_status": "synthetic-test-only",
          "note": "Synthetic collision control; no external evidence claimed",
          "scope": "Only the stated target key",
          "source": "qvault primary",
          "source_url": "https://example.invalid/vocabulary",
          "target": "group:7101",
          "type": "alias",
          "verified_by": "synthetic T-1361",
          "verified_on": "2026-11-26"
        },
        {
          "direction": "source_to_target",
          "evidence_status": "synthetic-test-only",
          "note": "Synthetic collision control; no external evidence claimed",
          "scope": "Only the stated target key",
          "source": "qvault sibling",
          "source_url": "https://example.invalid/vocabulary",
          "target": "group:7102",
          "type": "alias",
          "verified_by": "synthetic T-1361",
          "verified_on": "2026-11-26"
        },
        {
          "direction": "source_to_target",
          "evidence_status": "synthetic-test-only",
          "note": "Synthetic collision control; no external evidence claimed",
          "scope": "Only the stated target key",
          "source": "harbor primary",
          "source_url": "https://example.invalid/vocabulary",
          "target": "group:7201",
          "type": "alias",
          "verified_by": "synthetic T-1361",
          "verified_on": "2026-11-26"
        }
      ],
      "products": [
        "group:7101",
        "group:7102",
        "group:7201",
        "group:7202",
        "group:7001"
      ],
      "query": "harbor primary",
      "relations": [
        {
          "caveat": "Synthetic only",
          "compatibility_badge_eligible": true,
          "direction": "source_to_target",
          "evidence_status": "verified_matrix",
          "id": "synthetic-matrix",
          "matrix_url": "https://example.invalid/matrix",
          "reason": "Synthetic directed configuration control",
          "source": "group:7201",
          "source_architecture": "x86_64",
          "source_edition": "Audit",
          "source_platform": "Linux",
          "source_sku": "qa",
          "source_url": "https://example.invalid/evidence",
          "source_version": "1",
          "target": "group:7101",
          "target_architecture": "x86_64",
          "target_edition": "Audit",
          "target_platform": "Linux",
          "target_sku": "ha",
          "target_version": "1",
          "type": "compatible_with",
          "valid_until": "2026-12-01",
          "verified_by": "synthetic T-1361",
          "verified_on": "2026-11-26"
        }
      ]
    },
    "same-name-source-key": {
      "actual": {
        "cards": [],
        "matched_keys": [
          "group:7101"
        ],
        "understanding": {
          "constraints": {},
          "entities": [
            {
              "evidence_status": "synthetic-test-only",
              "kind": "product",
              "matched": "qvault primary",
              "mechanism": "alias",
              "name": "Quartz Vault",
              "product_key": "group:7101",
              "relation": "alias",
              "scope": "Only the stated target key",
              "target": "group:7101"
            }
          ],
          "intent": "product",
          "mechanisms": [
            "alias"
          ],
          "normalized": "qvault primary",
          "sources": [
            {
              "date": "2026-11-26",
              "evidence_status": "synthetic-test-only",
              "from": "qvault primary",
              "note": "Synthetic collision control; no external evidence claimed",
              "relation": "alias",
              "scope": "Only the stated target key",
              "source": "https://example.invalid/vocabulary",
              "to": "group:7101",
              "verified_by": "synthetic T-1361"
            }
          ]
        }
      },
      "aliases": [
        {
          "direction": "source_to_target",
          "evidence_status": "synthetic-test-only",
          "note": "Synthetic collision control; no external evidence claimed",
          "scope": "Only the stated target key",
          "source": "qvault primary",
          "source_url": "https://example.invalid/vocabulary",
          "target": "group:7101",
          "type": "alias",
          "verified_by": "synthetic T-1361",
          "verified_on": "2026-11-26"
        },
        {
          "direction": "source_to_target",
          "evidence_status": "synthetic-test-only",
          "note": "Synthetic collision control; no external evidence claimed",
          "scope": "Only the stated target key",
          "source": "qvault sibling",
          "source_url": "https://example.invalid/vocabulary",
          "target": "group:7102",
          "type": "alias",
          "verified_by": "synthetic T-1361",
          "verified_on": "2026-11-26"
        }
      ],
      "products": [
        "group:7101",
        "group:7102",
        "group:7201",
        "group:7202",
        "group:7001"
      ],
      "query": "qvault primary",
      "relations": [
        {
          "caveat": "Synthetic only",
          "compatibility_badge_eligible": true,
          "direction": "source_to_target",
          "evidence_status": "verified_matrix",
          "id": "synthetic-matrix",
          "matrix_url": "https://example.invalid/matrix",
          "reason": "Synthetic directed configuration control",
          "source": "group:7102",
          "source_architecture": "x86_64",
          "source_edition": "Audit",
          "source_platform": "Linux",
          "source_sku": "qa",
          "source_url": "https://example.invalid/evidence",
          "source_version": "1",
          "target": "group:7201",
          "target_architecture": "x86_64",
          "target_edition": "Audit",
          "target_platform": "Linux",
          "target_sku": "ha",
          "target_version": "1",
          "type": "compatible_with",
          "valid_until": "2026-12-01",
          "verified_by": "synthetic T-1361",
          "verified_on": "2026-11-26"
        }
      ]
    },
    "sibling-alias": {
      "actual": {
        "cards": [],
        "matched_keys": [
          "group:7102"
        ],
        "understanding": {
          "constraints": {},
          "entities": [
            {
              "evidence_status": "synthetic-test-only",
              "kind": "product",
              "matched": "qvault sibling",
              "mechanism": "alias",
              "name": "Quartz Vault",
              "product_key": "group:7102",
              "relation": "alias",
              "scope": "Only the stated target key",
              "target": "group:7102"
            }
          ],
          "intent": "product",
          "mechanisms": [
            "alias"
          ],
          "normalized": "qvault sibling",
          "sources": [
            {
              "date": "2026-11-26",
              "evidence_status": "synthetic-test-only",
              "from": "qvault sibling",
              "note": "Synthetic collision control; no external evidence claimed",
              "relation": "alias",
              "scope": "Only the stated target key",
              "source": "https://example.invalid/vocabulary",
              "to": "group:7102",
              "verified_by": "synthetic T-1361"
            }
          ]
        }
      },
      "aliases": [
        {
          "direction": "source_to_target",
          "evidence_status": "synthetic-test-only",
          "note": "Synthetic collision control; no external evidence claimed",
          "scope": "Only the stated target key",
          "source": "qvault primary",
          "source_url": "https://example.invalid/vocabulary",
          "target": "group:7101",
          "type": "alias",
          "verified_by": "synthetic T-1361",
          "verified_on": "2026-11-26"
        },
        {
          "direction": "source_to_target",
          "evidence_status": "synthetic-test-only",
          "note": "Synthetic collision control; no external evidence claimed",
          "scope": "Only the stated target key",
          "source": "qvault sibling",
          "source_url": "https://example.invalid/vocabulary",
          "target": "group:7102",
          "type": "alias",
          "verified_by": "synthetic T-1361",
          "verified_on": "2026-11-26"
        }
      ],
      "products": [
        "group:7101",
        "group:7102",
        "group:7201",
        "group:7202",
        "group:7001"
      ],
      "query": "qvault sibling",
      "relations": [
        {
          "caveat": "Synthetic only",
          "compatibility_badge_eligible": true,
          "direction": "source_to_target",
          "evidence_status": "verified_matrix",
          "id": "synthetic-matrix",
          "matrix_url": "https://example.invalid/matrix",
          "reason": "Synthetic directed configuration control",
          "source": "group:7101",
          "source_architecture": "x86_64",
          "source_edition": "Audit",
          "source_platform": "Linux",
          "source_sku": "qa",
          "source_url": "https://example.invalid/evidence",
          "source_version": "1",
          "target": "group:7201",
          "target_architecture": "x86_64",
          "target_edition": "Audit",
          "target_platform": "Linux",
          "target_sku": "ha",
          "target_version": "1",
          "type": "compatible_with",
          "valid_until": "2026-12-01",
          "verified_by": "synthetic T-1361",
          "verified_on": "2026-11-26"
        }
      ]
    },
    "valid-primary": {
      "actual": {
        "cards": [
          {
            "badges": [
              {
                "conditions": {
                  "caveat": "Synthetic only",
                  "compatibility_badge_eligible": true,
                  "direction": "source_to_target",
                  "evidence_status": "verified_matrix",
                  "id": "synthetic-matrix",
                  "matrix_url": "https://example.invalid/matrix",
                  "reason": "Synthetic directed configuration control",
                  "source": "group:7101",
                  "source_architecture": "x86_64",
                  "source_edition": "Audit",
                  "source_platform": "Linux",
                  "source_sku": "qa",
                  "source_url": "https://example.invalid/evidence",
                  "source_version": "1",
                  "target": "group:7201",
                  "target_architecture": "x86_64",
                  "target_edition": "Audit",
                  "target_platform": "Linux",
                  "target_sku": "ha",
                  "target_version": "1",
                  "type": "compatible_with",
                  "valid_until": "2026-12-01",
                  "verified_by": "synthetic T-1361",
                  "verified_on": "2026-11-26"
                },
                "date": "2026-11-26",
                "label": "Совместимость подтверждена для выбранной конфигурации",
                "source": "https://example.invalid/matrix"
              }
            ],
            "category": null,
            "category_ids": [],
            "caveat": "Synthetic only",
            "compatibility_badge_eligible": true,
            "date": "2026-11-26",
            "evidence_status": "verified_matrix",
            "explanation": "Synthetic directed configuration control Synthetic only",
            "name": "Harbor Guard",
            "picture": null,
            "price": null,
            "product_key": "group:7201",
            "provenance": {
              "caveat": "Synthetic only",
              "compatibility_badge_eligible": true,
              "direction": "source_to_target",
              "evidence_status": "verified_matrix",
              "id": "synthetic-matrix",
              "matrix_url": "https://example.invalid/matrix",
              "reason": "Synthetic directed configuration control",
              "source": "group:7101",
              "source_architecture": "x86_64",
              "source_edition": "Audit",
              "source_platform": "Linux",
              "source_sku": "qa",
              "source_url": "https://example.invalid/evidence",
              "source_version": "1",
              "target": "group:7201",
              "target_architecture": "x86_64",
              "target_edition": "Audit",
              "target_platform": "Linux",
              "target_sku": "ha",
              "target_version": "1",
              "type": "compatible_with",
              "valid_until": "2026-12-01",
              "verified_by": "synthetic T-1361",
              "verified_on": "2026-11-26"
            },
            "reason": "Synthetic directed configuration control",
            "relation": "compatible_with",
            "score": 1,
            "score_components": {
              "sourced_relation": 1
            },
            "section": "Совместимо / может понадобиться",
            "selected_sku": "ha",
            "source": "https://example.invalid/evidence",
            "task_templates": [],
            "url": "https://example.invalid/ha",
            "variants": [
              {
                "available": true,
                "currency": "RUR",
                "description": "",
                "name": "Harbor Guard",
                "oldprice": null,
                "params": [
                  {
                    "name": "Версия",
                    "unit": null,
                    "value": "1"
                  },
                  {
                    "name": "ОС",
                    "unit": null,
                    "value": "Linux"
                  },
                  {
                    "name": "Редакция",
                    "unit": null,
                    "value": "Audit"
                  },
                  {
                    "name": "Архитектура",
                    "unit": null,
                    "value": "x86_64"
                  }
                ],
                "picture": null,
                "price": null,
                "raw_fields": {},
                "sku": "ha",
                "url": "https://example.invalid/ha",
                "vendor_code": null
              }
            ],
            "verified_by": "synthetic T-1361"
          }
        ],
        "matched_keys": [
          "group:7101"
        ],
        "understanding": {
          "constraints": {},
          "entities": [
            {
              "evidence_status": "synthetic-test-only",
              "kind": "product",
              "matched": "qvault primary",
              "mechanism": "alias",
              "name": "Quartz Vault",
              "product_key": "group:7101",
              "relation": "alias",
              "scope": "Only the stated target key",
              "target": "group:7101"
            }
          ],
          "intent": "product",
          "mechanisms": [
            "alias"
          ],
          "normalized": "qvault primary",
          "sources": [
            {
              "date": "2026-11-26",
              "evidence_status": "synthetic-test-only",
              "from": "qvault primary",
              "note": "Synthetic collision control; no external evidence claimed",
              "relation": "alias",
              "scope": "Only the stated target key",
              "source": "https://example.invalid/vocabulary",
              "to": "group:7101",
              "verified_by": "synthetic T-1361"
            }
          ]
        }
      },
      "aliases": [
        {
          "direction": "source_to_target",
          "evidence_status": "synthetic-test-only",
          "note": "Synthetic collision control; no external evidence claimed",
          "scope": "Only the stated target key",
          "source": "qvault primary",
          "source_url": "https://example.invalid/vocabulary",
          "target": "group:7101",
          "type": "alias",
          "verified_by": "synthetic T-1361",
          "verified_on": "2026-11-26"
        },
        {
          "direction": "source_to_target",
          "evidence_status": "synthetic-test-only",
          "note": "Synthetic collision control; no external evidence claimed",
          "scope": "Only the stated target key",
          "source": "qvault sibling",
          "source_url": "https://example.invalid/vocabulary",
          "target": "group:7102",
          "type": "alias",
          "verified_by": "synthetic T-1361",
          "verified_on": "2026-11-26"
        }
      ],
      "products": [
        "group:7101",
        "group:7102",
        "group:7201",
        "group:7202",
        "group:7001"
      ],
      "query": "qvault primary",
      "relations": [
        {
          "caveat": "Synthetic only",
          "compatibility_badge_eligible": true,
          "direction": "source_to_target",
          "evidence_status": "verified_matrix",
          "id": "synthetic-matrix",
          "matrix_url": "https://example.invalid/matrix",
          "reason": "Synthetic directed configuration control",
          "source": "group:7101",
          "source_architecture": "x86_64",
          "source_edition": "Audit",
          "source_platform": "Linux",
          "source_sku": "qa",
          "source_url": "https://example.invalid/evidence",
          "source_version": "1",
          "target": "group:7201",
          "target_architecture": "x86_64",
          "target_edition": "Audit",
          "target_platform": "Linux",
          "target_sku": "ha",
          "target_version": "1",
          "type": "compatible_with",
          "valid_until": "2026-12-01",
          "verified_by": "synthetic T-1361",
          "verified_on": "2026-11-26"
        }
      ]
    },
    "wrong-source-subject": {
      "actual": {
        "cards": [],
        "matched_keys": [
          "group:7101"
        ],
        "understanding": {
          "constraints": {},
          "entities": [
            {
              "evidence_status": "synthetic-test-only",
              "kind": "product",
              "matched": "qvault primary",
              "mechanism": "alias",
              "name": "Quartz Vault",
              "product_key": "group:7101",
              "relation": "alias",
              "scope": "Only the stated target key",
              "target": "group:7101"
            }
          ],
          "intent": "product",
          "mechanisms": [
            "alias"
          ],
          "normalized": "qvault primary",
          "sources": [
            {
              "date": "2026-11-26",
              "evidence_status": "synthetic-test-only",
              "from": "qvault primary",
              "note": "Synthetic collision control; no external evidence claimed",
              "relation": "alias",
              "scope": "Only the stated target key",
              "source": "https://example.invalid/vocabulary",
              "to": "group:7101",
              "verified_by": "synthetic T-1361"
            }
          ]
        }
      },
      "aliases": [
        {
          "direction": "source_to_target",
          "evidence_status": "synthetic-test-only",
          "note": "Synthetic collision control; no external evidence claimed",
          "scope": "Only the stated target key",
          "source": "qvault primary",
          "source_url": "https://example.invalid/vocabulary",
          "target": "group:7101",
          "type": "alias",
          "verified_by": "synthetic T-1361",
          "verified_on": "2026-11-26"
        },
        {
          "direction": "source_to_target",
          "evidence_status": "synthetic-test-only",
          "note": "Synthetic collision control; no external evidence claimed",
          "scope": "Only the stated target key",
          "source": "qvault sibling",
          "source_url": "https://example.invalid/vocabulary",
          "target": "group:7102",
          "type": "alias",
          "verified_by": "synthetic T-1361",
          "verified_on": "2026-11-26"
        }
      ],
      "products": [
        "group:7101",
        "group:7102",
        "group:7201",
        "group:7202",
        "group:7001"
      ],
      "query": "qvault primary",
      "relations": [
        {
          "caveat": "Synthetic only",
          "compatibility_badge_eligible": true,
          "direction": "source_to_target",
          "evidence_status": "verified_matrix",
          "id": "synthetic-matrix",
          "matrix_url": "https://example.invalid/matrix",
          "reason": "Synthetic directed configuration control",
          "source": "group:7101",
          "source_architecture": "x86_64",
          "source_edition": "Audit",
          "source_platform": "Linux",
          "source_sku": "qb",
          "source_url": "https://example.invalid/evidence",
          "source_version": "1",
          "target": "group:7201",
          "target_architecture": "x86_64",
          "target_edition": "Audit",
          "target_platform": "Linux",
          "target_sku": "ha",
          "target_version": "1",
          "type": "compatible_with",
          "valid_until": "2026-12-01",
          "verified_by": "synthetic T-1361",
          "verified_on": "2026-11-26"
        }
      ]
    },
    "wrong-target-subject": {
      "actual": {
        "cards": [],
        "matched_keys": [
          "group:7101"
        ],
        "understanding": {
          "constraints": {},
          "entities": [
            {
              "evidence_status": "synthetic-test-only",
              "kind": "product",
              "matched": "qvault primary",
              "mechanism": "alias",
              "name": "Quartz Vault",
              "product_key": "group:7101",
              "relation": "alias",
              "scope": "Only the stated target key",
              "target": "group:7101"
            }
          ],
          "intent": "product",
          "mechanisms": [
            "alias"
          ],
          "normalized": "qvault primary",
          "sources": [
            {
              "date": "2026-11-26",
              "evidence_status": "synthetic-test-only",
              "from": "qvault primary",
              "note": "Synthetic collision control; no external evidence claimed",
              "relation": "alias",
              "scope": "Only the stated target key",
              "source": "https://example.invalid/vocabulary",
              "to": "group:7101",
              "verified_by": "synthetic T-1361"
            }
          ]
        }
      },
      "aliases": [
        {
          "direction": "source_to_target",
          "evidence_status": "synthetic-test-only",
          "note": "Synthetic collision control; no external evidence claimed",
          "scope": "Only the stated target key",
          "source": "qvault primary",
          "source_url": "https://example.invalid/vocabulary",
          "target": "group:7101",
          "type": "alias",
          "verified_by": "synthetic T-1361",
          "verified_on": "2026-11-26"
        },
        {
          "direction": "source_to_target",
          "evidence_status": "synthetic-test-only",
          "note": "Synthetic collision control; no external evidence claimed",
          "scope": "Only the stated target key",
          "source": "qvault sibling",
          "source_url": "https://example.invalid/vocabulary",
          "target": "group:7102",
          "type": "alias",
          "verified_by": "synthetic T-1361",
          "verified_on": "2026-11-26"
        }
      ],
      "products": [
        "group:7101",
        "group:7102",
        "group:7201",
        "group:7202",
        "group:7001"
      ],
      "query": "qvault primary",
      "relations": [
        {
          "caveat": "Synthetic only",
          "compatibility_badge_eligible": true,
          "direction": "source_to_target",
          "evidence_status": "verified_matrix",
          "id": "synthetic-matrix",
          "matrix_url": "https://example.invalid/matrix",
          "reason": "Synthetic directed configuration control",
          "source": "group:7101",
          "source_architecture": "x86_64",
          "source_edition": "Audit",
          "source_platform": "Linux",
          "source_sku": "qa",
          "source_url": "https://example.invalid/evidence",
          "source_version": "1",
          "target": "group:7201",
          "target_architecture": "x86_64",
          "target_edition": "Audit",
          "target_platform": "Linux",
          "target_sku": "hb",
          "target_version": "1",
          "type": "compatible_with",
          "valid_until": "2026-12-01",
          "verified_by": "synthetic T-1361",
          "verified_on": "2026-11-26"
        }
      ]
    }
  },
  "synthetic_catalog": [
    {
      "available": true,
      "category_ids": [],
      "category_path": [],
      "description": "",
      "min_price": null,
      "name": "Quartz Vault",
      "picture": null,
      "product_key": "group:7101",
      "product_type": "софт",
      "raw_fields": {},
      "variants": [
        {
          "available": true,
          "currency": "RUR",
          "description": "",
          "name": "Quartz Vault",
          "oldprice": null,
          "params": [
            {
              "name": "Версия",
              "unit": null,
              "value": "1"
            },
            {
              "name": "ОС",
              "unit": null,
              "value": "Linux"
            },
            {
              "name": "Редакция",
              "unit": null,
              "value": "Audit"
            },
            {
              "name": "Архитектура",
              "unit": null,
              "value": "x86_64"
            }
          ],
          "picture": null,
          "price": null,
          "raw_fields": {},
          "sku": "qa",
          "url": "https://example.invalid/qa",
          "vendor_code": null
        }
      ],
      "vendor": "Quartz LLC",
      "vendor_url": null
    },
    {
      "available": true,
      "category_ids": [],
      "category_path": [],
      "description": "",
      "min_price": null,
      "name": "Quartz Vault",
      "picture": null,
      "product_key": "group:7102",
      "product_type": "софт",
      "raw_fields": {},
      "variants": [
        {
          "available": true,
          "currency": "RUR",
          "description": "",
          "name": "Quartz Vault",
          "oldprice": null,
          "params": [
            {
              "name": "Версия",
              "unit": null,
              "value": "1"
            },
            {
              "name": "ОС",
              "unit": null,
              "value": "Linux"
            },
            {
              "name": "Редакция",
              "unit": null,
              "value": "Audit"
            },
            {
              "name": "Архитектура",
              "unit": null,
              "value": "x86_64"
            }
          ],
          "picture": null,
          "price": null,
          "raw_fields": {},
          "sku": "qb",
          "url": "https://example.invalid/qb",
          "vendor_code": null
        }
      ],
      "vendor": "Quartz Limited",
      "vendor_url": null
    },
    {
      "available": true,
      "category_ids": [],
      "category_path": [],
      "description": "",
      "min_price": null,
      "name": "Harbor Guard",
      "picture": null,
      "product_key": "group:7201",
      "product_type": "софт",
      "raw_fields": {},
      "variants": [
        {
          "available": true,
          "currency": "RUR",
          "description": "",
          "name": "Harbor Guard",
          "oldprice": null,
          "params": [
            {
              "name": "Версия",
              "unit": null,
              "value": "1"
            },
            {
              "name": "ОС",
              "unit": null,
              "value": "Linux"
            },
            {
              "name": "Редакция",
              "unit": null,
              "value": "Audit"
            },
            {
              "name": "Архитектура",
              "unit": null,
              "value": "x86_64"
            }
          ],
          "picture": null,
          "price": null,
          "raw_fields": {},
          "sku": "ha",
          "url": "https://example.invalid/ha",
          "vendor_code": null
        }
      ],
      "vendor": "Harbor LLC",
      "vendor_url": null
    },
    {
      "available": true,
      "category_ids": [],
      "category_path": [],
      "description": "",
      "min_price": null,
      "name": "Harbor Guard",
      "picture": null,
      "product_key": "group:7202",
      "product_type": "софт",
      "raw_fields": {},
      "variants": [
        {
          "available": true,
          "currency": "RUR",
          "description": "",
          "name": "Harbor Guard",
          "oldprice": null,
          "params": [
            {
              "name": "Версия",
              "unit": null,
              "value": "1"
            },
            {
              "name": "ОС",
              "unit": null,
              "value": "Linux"
            },
            {
              "name": "Редакция",
              "unit": null,
              "value": "Audit"
            },
            {
              "name": "Архитектура",
              "unit": null,
              "value": "x86_64"
            }
          ],
          "picture": null,
          "price": null,
          "raw_fields": {},
          "sku": "hb",
          "url": "https://example.invalid/hb",
          "vendor_code": null
        }
      ],
      "vendor": "Harbor Limited",
      "vendor_url": null
    },
    {
      "available": true,
      "category_ids": [],
      "category_path": [],
      "description": "",
      "min_price": null,
      "name": "Old Harbor",
      "picture": null,
      "product_key": "group:7001",
      "product_type": "софт",
      "raw_fields": {},
      "variants": [
        {
          "available": true,
          "currency": "RUR",
          "description": "",
          "name": "Old Harbor",
          "oldprice": null,
          "params": [
            {
              "name": "Версия",
              "unit": null,
              "value": "1"
            },
            {
              "name": "ОС",
              "unit": null,
              "value": "Linux"
            },
            {
              "name": "Редакция",
              "unit": null,
              "value": "Audit"
            },
            {
              "name": "Архитектура",
              "unit": null,
              "value": "x86_64"
            }
          ],
          "picture": null,
          "price": null,
          "raw_fields": {},
          "sku": "old",
          "url": "https://example.invalid/old",
          "vendor_code": null
        }
      ],
      "vendor": "Harbor LLC",
      "vendor_url": null
    }
  ]
}
```
