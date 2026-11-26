# Independent suggestion prefix scope audit

Observed 2026-11-27 on nagimov-timur-x. Production revision:
`b90c404f9b9f756b3f0a9c90e27d14eb5cc9887f`; regression revision: `10cd860`.
`git fetch origin main` and `git merge origin/main` reported already up to date.
Only synthetic in-memory products and synthetic local knowledge were used.
No feed, live network source, installation, server or benchmark was used.

Verdict: no actionable new defect found within these boundaries. This is bounded
functional evidence, not full-catalogue latency or AC-8 performance evidence.

Novel combinations compared with existing test_suggest, plan_identity,
snapshot_isolation and audit_suggest_invariants coverage:

- A Cyrillic family plus Latin overlapping Team/Teams names with two year suffixes;
  every character of `лира team 2024` must narrow the untruncated identities.
- A partial year `2` / `202` remains an autocomplete prefix; complete year 2024
  selects only its own product; unavailable 2026 must leave all three groups empty.
- An explicit absent `Professional Edition` suffix and unknown Extra suffix cannot
  turn a known year/name into suggestions for a different identity.
- `лира tean` is a typo with empty knowledge but an exact sourced alias for Teams
  with synthetic knowledge. The alias must suppress nearby Team typo candidates.
- Tab, NBSP, em-space and newline together yield three empty groups, including
  when interleaved through HTTP with populated responses.
- Top-1 can change from Team to Teams as scope narrows. This valid truncation
  effect is distinct from untruncated prefix membership monotonicity.

The oracle names expected keys explicitly and builds complete expected query,
category and product fields from the single known source SKU. It imports no
private parsing/ranking/normalization helper. Five fabricated corruptions (wrong
identity, mechanism, query completion, category and price) are rejected by the same
full-payload comparison. HTTP tests preserve a deep copy of caller products,
application products, earlier responses and knowledge bytes after response edits
and intervening whitespace/positive/negative requests. Alias evidence is compared
across groups and repeats; its expected synthetic URL is independently asserted.

Reproduce: `uv run --offline --no-sync pytest -q tests/test_independent_prefix_scope.py`.
One-shot complete direct observations: `uv run --offline --no-sync python tests/test_independent_prefix_scope.py`.

Validation: 18 passed in 0.20s; focused Ruff passed on the final test file.
`git diff --check` also passed. A Starlette/httpx deprecation warning
was emitted; no dependency/config changes were made. Initial authoring failures
were invalid synthetic target namespace and an omitted valid alias query completion
for the one-letter prefix; the fixture/oracle were corrected, no product change.

A1: verified with the complete public outputs below and owned entry-point tests.
A2: focused controls and input isolation verified. Required unfiltered
`bash scripts/check.sh` is NOT VERIFIED: T1355 holds canonical admission/publication.
No submission or full-suite success is claimed. Continuation needs lead admission,
current-main integration and one unfiltered canonical exit0 before submit.

Complete direct outputs (expected identities and mechanisms are independently
specified, all public fields retained):

```json
[
  {
    "query": "л",
    "expected_keys": [
      "group:synthetic-team24",
      "group:synthetic-team25",
      "group:synthetic-teams24"
    ],
    "expected_mechanism": "exact",
    "actual": {
      "queries": [
        {
          "query": "Лира Team 2024",
          "explanation": "Совпадение префикса",
          "mechanism": "exact",
          "sources": []
        },
        {
          "query": "Лира Team 2025",
          "explanation": "Совпадение префикса",
          "mechanism": "exact",
          "sources": []
        },
        {
          "query": "Лира Teams 2024",
          "explanation": "Совпадение префикса",
          "mechanism": "exact",
          "sources": []
        }
      ],
      "categories": [
        {
          "category_id": "team24",
          "name": "Лира Team 2024"
        },
        {
          "category_id": "team25",
          "name": "Лира Team 2025"
        },
        {
          "category_id": "teams24",
          "name": "Лира Teams 2024"
        }
      ],
      "products": [
        {
          "product_key": "group:synthetic-team24",
          "name": "Лира Team 2024",
          "price": 1,
          "price_label": "1 ₽",
          "url": "https://example.test/team24",
          "picture": null,
          "explanation": "Совпадение префикса",
          "mechanism": "exact",
          "sources": []
        },
        {
          "product_key": "group:synthetic-team25",
          "name": "Лира Team 2025",
          "price": 2,
          "price_label": "2 ₽",
          "url": "https://example.test/team25",
          "picture": null,
          "explanation": "Совпадение префикса",
          "mechanism": "exact",
          "sources": []
        },
        {
          "product_key": "group:synthetic-teams24",
          "name": "Лира Teams 2024",
          "price": 3,
          "price_label": "3 ₽",
          "url": "https://example.test/teams24",
          "picture": null,
          "explanation": "Совпадение префикса",
          "mechanism": "exact",
          "sources": []
        }
      ]
    }
  },
  {
    "query": "лира team",
    "expected_keys": [
      "group:synthetic-team24",
      "group:synthetic-team25",
      "group:synthetic-teams24"
    ],
    "expected_mechanism": "exact",
    "actual": {
      "queries": [
        {
          "query": "Лира Team 2024",
          "explanation": "Совпадение префикса",
          "mechanism": "exact",
          "sources": []
        },
        {
          "query": "Лира Team 2025",
          "explanation": "Совпадение префикса",
          "mechanism": "exact",
          "sources": []
        },
        {
          "query": "Лира Teams 2024",
          "explanation": "Совпадение префикса",
          "mechanism": "exact",
          "sources": []
        }
      ],
      "categories": [
        {
          "category_id": "team24",
          "name": "Лира Team 2024"
        },
        {
          "category_id": "team25",
          "name": "Лира Team 2025"
        },
        {
          "category_id": "teams24",
          "name": "Лира Teams 2024"
        }
      ],
      "products": [
        {
          "product_key": "group:synthetic-team24",
          "name": "Лира Team 2024",
          "price": 1,
          "price_label": "1 ₽",
          "url": "https://example.test/team24",
          "picture": null,
          "explanation": "Совпадение префикса",
          "mechanism": "exact",
          "sources": []
        },
        {
          "product_key": "group:synthetic-team25",
          "name": "Лира Team 2025",
          "price": 2,
          "price_label": "2 ₽",
          "url": "https://example.test/team25",
          "picture": null,
          "explanation": "Совпадение префикса",
          "mechanism": "exact",
          "sources": []
        },
        {
          "product_key": "group:synthetic-teams24",
          "name": "Лира Teams 2024",
          "price": 3,
          "price_label": "3 ₽",
          "url": "https://example.test/teams24",
          "picture": null,
          "explanation": "Совпадение префикса",
          "mechanism": "exact",
          "sources": []
        }
      ]
    }
  },
  {
    "query": "лира teams",
    "expected_keys": [
      "group:synthetic-teams24"
    ],
    "expected_mechanism": "exact",
    "actual": {
      "queries": [
        {
          "query": "Лира Teams 2024",
          "explanation": "Совпадение префикса",
          "mechanism": "exact",
          "sources": []
        }
      ],
      "categories": [
        {
          "category_id": "teams24",
          "name": "Лира Teams 2024"
        }
      ],
      "products": [
        {
          "product_key": "group:synthetic-teams24",
          "name": "Лира Teams 2024",
          "price": 3,
          "price_label": "3 ₽",
          "url": "https://example.test/teams24",
          "picture": null,
          "explanation": "Совпадение префикса",
          "mechanism": "exact",
          "sources": []
        }
      ]
    }
  },
  {
    "query": "лира team 2",
    "expected_keys": [
      "group:synthetic-team24",
      "group:synthetic-team25"
    ],
    "expected_mechanism": "exact",
    "actual": {
      "queries": [
        {
          "query": "Лира Team 2024",
          "explanation": "Совпадение префикса",
          "mechanism": "exact",
          "sources": []
        },
        {
          "query": "Лира Team 2025",
          "explanation": "Совпадение префикса",
          "mechanism": "exact",
          "sources": []
        }
      ],
      "categories": [
        {
          "category_id": "team24",
          "name": "Лира Team 2024"
        },
        {
          "category_id": "team25",
          "name": "Лира Team 2025"
        }
      ],
      "products": [
        {
          "product_key": "group:synthetic-team24",
          "name": "Лира Team 2024",
          "price": 1,
          "price_label": "1 ₽",
          "url": "https://example.test/team24",
          "picture": null,
          "explanation": "Совпадение префикса",
          "mechanism": "exact",
          "sources": []
        },
        {
          "product_key": "group:synthetic-team25",
          "name": "Лира Team 2025",
          "price": 2,
          "price_label": "2 ₽",
          "url": "https://example.test/team25",
          "picture": null,
          "explanation": "Совпадение префикса",
          "mechanism": "exact",
          "sources": []
        }
      ]
    }
  },
  {
    "query": "лира team 202",
    "expected_keys": [
      "group:synthetic-team24",
      "group:synthetic-team25"
    ],
    "expected_mechanism": "exact",
    "actual": {
      "queries": [
        {
          "query": "Лира Team 2024",
          "explanation": "Совпадение префикса",
          "mechanism": "exact",
          "sources": []
        },
        {
          "query": "Лира Team 2025",
          "explanation": "Совпадение префикса",
          "mechanism": "exact",
          "sources": []
        }
      ],
      "categories": [
        {
          "category_id": "team24",
          "name": "Лира Team 2024"
        },
        {
          "category_id": "team25",
          "name": "Лира Team 2025"
        }
      ],
      "products": [
        {
          "product_key": "group:synthetic-team24",
          "name": "Лира Team 2024",
          "price": 1,
          "price_label": "1 ₽",
          "url": "https://example.test/team24",
          "picture": null,
          "explanation": "Совпадение префикса",
          "mechanism": "exact",
          "sources": []
        },
        {
          "product_key": "group:synthetic-team25",
          "name": "Лира Team 2025",
          "price": 2,
          "price_label": "2 ₽",
          "url": "https://example.test/team25",
          "picture": null,
          "explanation": "Совпадение префикса",
          "mechanism": "exact",
          "sources": []
        }
      ]
    }
  },
  {
    "query": "лира team 2024",
    "expected_keys": [
      "group:synthetic-team24"
    ],
    "expected_mechanism": "exact",
    "actual": {
      "queries": [
        {
          "query": "Лира Team 2024",
          "explanation": "Совпадение префикса",
          "mechanism": "exact",
          "sources": []
        }
      ],
      "categories": [
        {
          "category_id": "team24",
          "name": "Лира Team 2024"
        }
      ],
      "products": [
        {
          "product_key": "group:synthetic-team24",
          "name": "Лира Team 2024",
          "price": 1,
          "price_label": "1 ₽",
          "url": "https://example.test/team24",
          "picture": null,
          "explanation": "Совпадение префикса",
          "mechanism": "exact",
          "sources": []
        }
      ]
    }
  },
  {
    "query": "лира team 2026",
    "expected_keys": [],
    "expected_mechanism": "exact",
    "actual": {
      "queries": [],
      "categories": [],
      "products": []
    }
  },
  {
    "query": "лира team 2024 Professional Edition",
    "expected_keys": [],
    "expected_mechanism": "exact",
    "actual": {
      "queries": [],
      "categories": [],
      "products": []
    }
  },
  {
    "query": "лира team 2024 Extra",
    "expected_keys": [],
    "expected_mechanism": "exact",
    "actual": {
      "queries": [],
      "categories": [],
      "products": []
    }
  },
  {
    "query": "лира tean",
    "expected_keys": [
      "group:synthetic-team24",
      "group:synthetic-team25",
      "group:synthetic-teams24"
    ],
    "expected_mechanism": "typo",
    "actual": {
      "queries": [
        {
          "query": "Лира Team 2024",
          "explanation": "Исправлена опечатка",
          "mechanism": "typo",
          "sources": []
        },
        {
          "query": "Лира Team 2025",
          "explanation": "Исправлена опечатка",
          "mechanism": "typo",
          "sources": []
        },
        {
          "query": "Лира Teams 2024",
          "explanation": "Исправлена опечатка",
          "mechanism": "typo",
          "sources": []
        }
      ],
      "categories": [
        {
          "category_id": "team24",
          "name": "Лира Team 2024"
        },
        {
          "category_id": "team25",
          "name": "Лира Team 2025"
        },
        {
          "category_id": "teams24",
          "name": "Лира Teams 2024"
        }
      ],
      "products": [
        {
          "product_key": "group:synthetic-team24",
          "name": "Лира Team 2024",
          "price": 1,
          "price_label": "1 ₽",
          "url": "https://example.test/team24",
          "picture": null,
          "explanation": "Исправлена опечатка",
          "mechanism": "typo",
          "sources": []
        },
        {
          "product_key": "group:synthetic-team25",
          "name": "Лира Team 2025",
          "price": 2,
          "price_label": "2 ₽",
          "url": "https://example.test/team25",
          "picture": null,
          "explanation": "Исправлена опечатка",
          "mechanism": "typo",
          "sources": []
        },
        {
          "product_key": "group:synthetic-teams24",
          "name": "Лира Teams 2024",
          "price": 3,
          "price_label": "3 ₽",
          "url": "https://example.test/teams24",
          "picture": null,
          "explanation": "Исправлена опечатка",
          "mechanism": "typo",
          "sources": []
        }
      ]
    }
  },
  {
    "query": "\t  \n",
    "expected_keys": [],
    "expected_mechanism": "exact",
    "actual": {
      "queries": [],
      "categories": [],
      "products": []
    }
  }
]
```

Complete top-1 controls:

```json
[
  {
    "query": "лира team",
    "limit": 1,
    "actual": {
      "queries": [
        {
          "query": "Лира Team 2024",
          "explanation": "Совпадение префикса",
          "mechanism": "exact",
          "sources": []
        }
      ],
      "categories": [
        {
          "category_id": "team24",
          "name": "Лира Team 2024"
        }
      ],
      "products": [
        {
          "product_key": "group:synthetic-team24",
          "name": "Лира Team 2024",
          "price": 1,
          "price_label": "1 ₽",
          "url": "https://example.test/team24",
          "picture": null,
          "explanation": "Совпадение префикса",
          "mechanism": "exact",
          "sources": []
        }
      ]
    }
  },
  {
    "query": "лира teams",
    "limit": 1,
    "actual": {
      "queries": [
        {
          "query": "Лира Teams 2024",
          "explanation": "Совпадение префикса",
          "mechanism": "exact",
          "sources": []
        }
      ],
      "categories": [
        {
          "category_id": "teams24",
          "name": "Лира Teams 2024"
        }
      ],
      "products": [
        {
          "product_key": "group:synthetic-teams24",
          "name": "Лира Teams 2024",
          "price": 3,
          "price_label": "3 ₽",
          "url": "https://example.test/teams24",
          "picture": null,
          "explanation": "Совпадение префикса",
          "mechanism": "exact",
          "sources": []
        }
      ]
    }
  }
]
```

Complete HTTP alias control (expected only group:synthetic-teams24, alias reason):

```json
{
  "query": "лира tean",
  "status": 200,
  "actual": {
    "queries": [
      {
        "query": "лира tean",
        "explanation": "Алиас",
        "mechanism": "alias",
        "sources": [
          {
            "source": "https://example.test/evidence",
            "date": "2026-11-27",
            "verified_by": "synthetic-test",
            "relation": "alias",
            "from": "лира tean",
            "to": "group:synthetic-teams24",
            "scope": "Synthetic exact alias control",
            "evidence_status": "proposed",
            "note": "Synthetic vocabulary, not a production claim"
          }
        ]
      }
    ],
    "categories": [
      {
        "category_id": "teams24",
        "name": "Лира Teams 2024"
      }
    ],
    "products": [
      {
        "product_key": "group:synthetic-teams24",
        "name": "Лира Teams 2024",
        "price": 3,
        "price_label": "3 ₽",
        "url": "https://example.test/teams24",
        "picture": null,
        "explanation": "Алиас",
        "mechanism": "alias",
        "sources": [
          {
            "source": "https://example.test/evidence",
            "date": "2026-11-27",
            "verified_by": "synthetic-test",
            "relation": "alias",
            "from": "лира tean",
            "to": "group:synthetic-teams24",
            "scope": "Synthetic exact alias control",
            "evidence_status": "proposed",
            "note": "Synthetic vocabulary, not a production claim"
          }
        ]
      }
    ]
  }
}
```
