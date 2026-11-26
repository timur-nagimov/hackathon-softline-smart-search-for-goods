# Duplicate typed-knowledge field audit — T-1372

Observed 2026-11-26 UTC (2026-11-27 local), actual hostname `nagimov-timur-x`, R1001,
checkout `T-1372-e2-a1`. Application revision:
`b90c404f9b9f756b3f0a9c90e27d14eb5cc9887f`; owned test commit `358a612`.
Python 3.15.0, uv 0.13.8, installed PyYAML 6.0.4. No application, shared contract,
knowledge source, catalogue or frozen evaluation file was edited.

Both knowledge paths silently replace repeated field names before consumer resolution.
This holds for block YAML and JSON-shaped text in the runtime's `.yaml` input files;
the JSON cases use the same actual PyYAML loader, not an invented JSON endpoint.
The final scalar determines alias provenance and compatibility eligibility. Identical
repeats and reordered unique fields produce the same substantive claims. Final invalid
SKU subjects, missing source identities, future dates, unsafe source URLs and unverified
status suppress compatibility. Final malformed alias evidence raises a named-file error.

An earlier wrong SKU/future date/unsafe URL/unverified value followed by a fully matching
configuration **does produce a compatibility badge**. This is an explicit observed positive
claim, not merely successful parsing or browser export. Earlier contradictory values are
absent from the returned provenance. This audit has no independently verified certificate
showing that the surviving configuration is false: all inputs are labelled synthetic,
`.invalid` URLs are never fetched, and the synthetic certificate-shaped positive control is
deliberately supplied as trusted local evidence. Therefore this is evidence of silent
replacement, not a demonstrated false real-world certificate or a proposed blanket schema
prohibition. No repair request or failing truth regression is justified by these inputs alone.

The parser behavior is established from installed implementation, not attributed to a YAML
standard guarantee. `yaml/constructor.py:132–145` constructs a dictionary by assigning
`mapping[key] = value` in input order; `SafeConstructor.construct_mapping` delegates after
flattening at lines 218–221. Project `search.knowledge._load` and `search.recommend._load`
both use `yaml.safe_load`. SPEC F2 requires typed, directed, attributed evidence; F4 requires
configuration checks and suppression of unknown/contradictory characteristics. Neither
specifies a generic repeated-key input policy. Stricter ingestion could be a separate
design decision; this bounded audit does not implement or imply one.

## Independent claim boundaries and observed cases

The products have distinct keys, names and SKUs; this avoids the identical-display-name and
reverse-direction cases already covered by T-1361. Exact configuration subjects are
`source`/version `1` and `target`/version `2`, both Linux/Audit/x86_64. Dates are compared
with the fixed aware clock `2026-11-26T12:00:00+00:00`. The oracle requires the actual
target key and SKU, original final provenance, and the complete compatibility badge in
positive controls; it requires an empty recommendation list in negative controls. Alias
evidence must use canonical `source_url`, `verified_on`, `source`, `target`; extra runtime
lookalikes `date`, `from`, `to` cannot override those canonical bindings.

Every row below ran in **both** YAML and JSON syntax. `S` = `group:source`, `T` =
`group:target`. A browser exit 0 means evidence was exported; it never certifies a relation.

| Case | Complete change relative to labelled baseline | Expected claim boundary and actual result | CLI exit |
| --- | --- | --- | --- |
| alias-reordered | Reverse all unique mapping fields | Same canonical alias, S; no recommendation | 0 |
| alias-identical | Repeat source, target, source_url, verified_on exactly | Same canonical alias, S; no recommendation | 0 |
| alias-conflicting-first | Prefix retired source/target/URL/date, then baseline | Final canonical alias, S; original date/URL not retained | 0 |
| alias-conflicting-target-last | Append target=T | Entity and evidence `to` both T; no cross-binding to S | 0 |
| alias-malformed-first | Prefix source=null, source_url=false, verified_on=123 | Final canonical alias, S; discarded invalid fields are not validated | 0 |
| alias-malformed-last | Append verified_on=false | Loader/understand/recommend reject; no HTML/JSON export | 2 |
| alias-runtime-field-names | Repeat from/to/date as optional fields | Loaded extras retained with final values; runtime evidence stays S, 2026-11-20 | 0 |
| matrix-reordered | Reverse all unique fields | One T card, selected SKU target, one configuration badge | 0 |
| matrix-identical | Repeat source, target, source_sku, verified_on exactly | Same positive configuration claim | 0 |
| matrix-conflicting-first | Prefix wrong source_sku, future date, javascript URL, unverified status | Final matching configuration produces one badge; earlier values lost | 0 |
| matrix-wrong-subject-last | Append source_sku=wrong-subject | No card or compatibility badge | 0 |
| matrix-wrong-endpoint-last | Append source=group:absent | No card or compatibility badge; missing source cannot resolve | 0 |
| matrix-future-date-last | Append verified_on=2099-01-01 | No card or compatibility badge | 0 |
| matrix-malformed-date-last | Append verified_on=false | No recommendation; browser rejects incomplete string evidence | 2 |
| matrix-hostile-url-last | Append source_url=javascript:alert(1) | No card or compatibility badge; browser displays inert evidence | 0 |
| matrix-unverified-last | Append evidence_status=unverified | No card or compatibility badge | 0 |

The exact ordered duplicate-containing input bytes for each case are constructed in
`tests/test_independent_knowledge_duplicate_fields.py`; a dictionary serializer is deliberately
not used for those mappings. Seven complete input/output records are retained below, including
unique reordered, identical duplicate, conflicting alias, runtime-name collision, malformed
alias, positive conflicting matrix and negative subject controls. Complete outputs for all
32 observations are available from the one-shot command below. No output is abbreviated in
the retained records; only temporary directory names become `<knowledge>`/`<output>`.

## Reproduction and verification

From the checkout, using already-installed dependencies and no network:

```bash
uv run --offline --no-sync pytest -q tests/test_independent_knowledge_duplicate_fields.py
uv run --offline --no-sync ruff check tests/test_independent_knowledge_duplicate_fields.py
uv run --offline --no-sync python tests/test_independent_knowledge_duplicate_fields.py > .agflow/run/knowledge-duplicate-fields-transcript.json
```

The last command exits after generating tiny temporary inputs, invoking public
`load_knowledge`, `understand`, `recommend` and the real module CLI for every case, and
printing a JSON transcript. It starts no server. Its subprocess entry point is exactly:

```bash
uv run --offline --no-sync python -m search.explore_knowledge --knowledge-dir /absolute/path/to/synthetic-knowledge --output /absolute/path/to/browse.html --json-output /absolute/path/to/browse.json
```

Use the `inputs` strings in any transcript record to reconstruct its three local files;
the record also contains complete Product/Variant inputs, exact query, caller matched keys,
clock and all consumer results. The browser is textual and does not certify exported rows.
Its JSON export includes SHA-256 of raw files, preserving a way to distinguish inputs whose
parsed mappings are identical.

Observed checks: **37 passed in 2.70s**, owned ruff exit 0, one-shot transcript exit 0
(32 observations), `git diff --check` exit 0. The initial focused attempt had 36 passes and
one audit assertion error: a filter containing literal quotes cannot match those same quotes
escaped inside serialized JSON. The corrected test uses the literal `<script>` substring
and still requires the full hostile field to remain inert and unaltered. No application
behavior or existing test was changed.

Every case checks source content conservation and caller Product/Variant/matched-key
conservation. Successful exports check hashes against the exact duplicate-containing raw
inputs. Edits to returned loader rows and understanding source dictionaries cannot poison
later calls. Five additional tests exercise duplicate hostile note/URL text through the
actual CLI and four direct/symlink/shared output collisions. They require escaped text,
no executable tags/event attributes/unsafe links, no overwritten inputs and no partial output
on alias rejection. There are no xfails, skips or weakened existing assertions.

**Required canonical `bash scripts/check.sh`: not verified.** No unfiltered suite, install,
full-feed run or network operation was started. Lead messages #3837/#3843 reserve R1001
for T-1368 and R1002 for T-1355 recovery; canonical admission has been requested separately
in #3858. Submission/publication remains gated on explicit admission and the required
integrated unfiltered exit 0. These focused results are not a canonical or full-catalogue
quality claim.

Lead #3865 confirms the bounded interpretation and directs committed report/handoff followed
by blocking on canonical scheduling. `git merge --no-edit origin/main` reported already up
to date at the pinned application revision; the cached tracking ref was used without a
network fetch. All seven retained JSON records were compared structurally with the captured
transcript and matched exactly. The 32-observation transcript SHA-256 is
`d3a9717b0e36867271220398e91a2734f6ed08f46dc829ba671281225c0d67d7`.

## Complete retained observations

### alias-reordered (yaml)

```json
{
  "case": "alias-reordered",
  "format": "yaml",
  "inputs": {
    "aliases.yaml": "schema_version: 1\nentries:\n  - note: \"Synthetic fixture, no external verification\"\n    scope: \"Synthetic alias scope\"\n    evidence_status: \"synthetic-test-only\"\n    verified_by: \"synthetic audit only\"\n    verified_on: \"2026-11-20\"\n    source_url: \"https://audit.invalid/alias\"\n    direction: \"source_to_target\"\n    target: \"group:source\"\n    source: \"quartzsignal\"\n    type: \"alias\"\n",
    "intents.yaml": "schema_version: 1\nentries: []\n",
    "relations.yaml": "schema_version: 1\nentries: []\n"
  },
  "products": [
    {
      "product_key": "group:source",
      "name": "Synthetic source application",
      "vendor": "",
      "vendor_url": null,
      "category_ids": [],
      "category_path": [],
      "product_type": "софт",
      "variants": [
        {
          "sku": "source",
          "name": "Synthetic source SKU",
          "url": "https://audit.invalid/source",
          "price": null,
          "oldprice": null,
          "currency": "RUR",
          "available": true,
          "params": [
            {
              "name": "Версия",
              "value": "1",
              "unit": null
            },
            {
              "name": "ОС",
              "value": "Linux",
              "unit": null
            },
            {
              "name": "Редакция",
              "value": "Audit",
              "unit": null
            },
            {
              "name": "Архитектура",
              "value": "x86_64",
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
      "available": true,
      "picture": null,
      "description": "",
      "raw_fields": {}
    },
    {
      "product_key": "group:target",
      "name": "Synthetic target application",
      "vendor": "",
      "vendor_url": null,
      "category_ids": [],
      "category_path": [],
      "product_type": "софт",
      "variants": [
        {
          "sku": "target",
          "name": "Synthetic target SKU",
          "url": "https://audit.invalid/target",
          "price": null,
          "oldprice": null,
          "currency": "RUR",
          "available": true,
          "params": [
            {
              "name": "Версия",
              "value": "2",
              "unit": null
            },
            {
              "name": "ОС",
              "value": "Linux",
              "unit": null
            },
            {
              "name": "Редакция",
              "value": "Audit",
              "unit": null
            },
            {
              "name": "Архитектура",
              "value": "x86_64",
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
      "available": true,
      "picture": null,
      "description": "",
      "raw_fields": {}
    }
  ],
  "query": "quartzsignal",
  "matched_keys": [
    "group:source"
  ],
  "now": "2026-11-26T12:00:00+00:00",
  "actual": {
    "load_knowledge": {
      "value": [
        {
          "note": "Synthetic fixture, no external verification",
          "scope": "Synthetic alias scope",
          "evidence_status": "synthetic-test-only",
          "verified_by": "synthetic audit only",
          "verified_on": "2026-11-20",
          "source_url": "https://audit.invalid/alias",
          "direction": "source_to_target",
          "target": "group:source",
          "source": "quartzsignal",
          "type": "alias"
        }
      ]
    },
    "understand": {
      "value": {
        "normalized": "quartzsignal",
        "intent": "product",
        "entities": [
          {
            "target": "group:source",
            "relation": "alias",
            "scope": "Synthetic alias scope",
            "evidence_status": "synthetic-test-only",
            "kind": "product",
            "product_key": "group:source",
            "name": "Synthetic source application",
            "matched": "quartzsignal",
            "mechanism": "alias"
          }
        ],
        "constraints": {},
        "mechanisms": [
          "alias"
        ],
        "sources": [
          {
            "source": "https://audit.invalid/alias",
            "date": "2026-11-20",
            "verified_by": "synthetic audit only",
            "relation": "alias",
            "from": "quartzsignal",
            "to": "group:source",
            "scope": "Synthetic alias scope",
            "evidence_status": "synthetic-test-only",
            "note": "Synthetic fixture, no external verification"
          }
        ]
      }
    },
    "recommend": {
      "value": []
    },
    "cli": {
      "returncode": 0,
      "stdout": "matched 1 of 1: <output>/browse.html\n",
      "stderr": "",
      "json": {
        "entries": [
          {
            "collection": "aliases/intents",
            "record": {
              "direction": "source_to_target",
              "evidence_status": "synthetic-test-only",
              "note": "Synthetic fixture, no external verification",
              "scope": "Synthetic alias scope",
              "source": "quartzsignal",
              "source_url": "https://audit.invalid/alias",
              "target": "group:source",
              "type": "alias",
              "verified_by": "synthetic audit only",
              "verified_on": "2026-11-20"
            }
          }
        ],
        "filter": {
          "mode": "casefold_json_substring",
          "query": "",
          "type": null
        },
        "inputs": [
          {
            "path": "aliases.yaml",
            "sha256": "b07d7488dc023f0327126e264215611984e499df4b6adb6a0d92bdc39e5b7463"
          },
          {
            "path": "intents.yaml",
            "sha256": "4511250f4407bf8e3d4c66deaea468602e8faf5734b4f9b5a57d93bf54ab68cc"
          },
          {
            "path": "relations.yaml",
            "sha256": "4511250f4407bf8e3d4c66deaea468602e8faf5734b4f9b5a57d93bf54ab68cc"
          }
        ],
        "matched_entries": 1,
        "schema_version": 1,
        "task_templates": [],
        "total_entries": 1
      }
    }
  }
}
```

### alias-conflicting-first (yaml)

```json
{
  "case": "alias-conflicting-first",
  "format": "yaml",
  "inputs": {
    "aliases.yaml": "schema_version: 1\nentries:\n  - source: \"retired opaque label\"\n    target: \"group:target\"\n    source_url: \"https://retired.invalid/alias\"\n    verified_on: \"2020-01-01\"\n    type: \"alias\"\n    source: \"quartzsignal\"\n    target: \"group:source\"\n    direction: \"source_to_target\"\n    source_url: \"https://audit.invalid/alias\"\n    verified_on: \"2026-11-20\"\n    verified_by: \"synthetic audit only\"\n    evidence_status: \"synthetic-test-only\"\n    scope: \"Synthetic alias scope\"\n    note: \"Synthetic fixture, no external verification\"\n",
    "intents.yaml": "schema_version: 1\nentries: []\n",
    "relations.yaml": "schema_version: 1\nentries: []\n"
  },
  "products": [
    {
      "product_key": "group:source",
      "name": "Synthetic source application",
      "vendor": "",
      "vendor_url": null,
      "category_ids": [],
      "category_path": [],
      "product_type": "софт",
      "variants": [
        {
          "sku": "source",
          "name": "Synthetic source SKU",
          "url": "https://audit.invalid/source",
          "price": null,
          "oldprice": null,
          "currency": "RUR",
          "available": true,
          "params": [
            {
              "name": "Версия",
              "value": "1",
              "unit": null
            },
            {
              "name": "ОС",
              "value": "Linux",
              "unit": null
            },
            {
              "name": "Редакция",
              "value": "Audit",
              "unit": null
            },
            {
              "name": "Архитектура",
              "value": "x86_64",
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
      "available": true,
      "picture": null,
      "description": "",
      "raw_fields": {}
    },
    {
      "product_key": "group:target",
      "name": "Synthetic target application",
      "vendor": "",
      "vendor_url": null,
      "category_ids": [],
      "category_path": [],
      "product_type": "софт",
      "variants": [
        {
          "sku": "target",
          "name": "Synthetic target SKU",
          "url": "https://audit.invalid/target",
          "price": null,
          "oldprice": null,
          "currency": "RUR",
          "available": true,
          "params": [
            {
              "name": "Версия",
              "value": "2",
              "unit": null
            },
            {
              "name": "ОС",
              "value": "Linux",
              "unit": null
            },
            {
              "name": "Редакция",
              "value": "Audit",
              "unit": null
            },
            {
              "name": "Архитектура",
              "value": "x86_64",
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
      "available": true,
      "picture": null,
      "description": "",
      "raw_fields": {}
    }
  ],
  "query": "quartzsignal",
  "matched_keys": [
    "group:source"
  ],
  "now": "2026-11-26T12:00:00+00:00",
  "actual": {
    "load_knowledge": {
      "value": [
        {
          "source": "quartzsignal",
          "target": "group:source",
          "source_url": "https://audit.invalid/alias",
          "verified_on": "2026-11-20",
          "type": "alias",
          "direction": "source_to_target",
          "verified_by": "synthetic audit only",
          "evidence_status": "synthetic-test-only",
          "scope": "Synthetic alias scope",
          "note": "Synthetic fixture, no external verification"
        }
      ]
    },
    "understand": {
      "value": {
        "normalized": "quartzsignal",
        "intent": "product",
        "entities": [
          {
            "target": "group:source",
            "relation": "alias",
            "scope": "Synthetic alias scope",
            "evidence_status": "synthetic-test-only",
            "kind": "product",
            "product_key": "group:source",
            "name": "Synthetic source application",
            "matched": "quartzsignal",
            "mechanism": "alias"
          }
        ],
        "constraints": {},
        "mechanisms": [
          "alias"
        ],
        "sources": [
          {
            "source": "https://audit.invalid/alias",
            "date": "2026-11-20",
            "verified_by": "synthetic audit only",
            "relation": "alias",
            "from": "quartzsignal",
            "to": "group:source",
            "scope": "Synthetic alias scope",
            "evidence_status": "synthetic-test-only",
            "note": "Synthetic fixture, no external verification"
          }
        ]
      }
    },
    "recommend": {
      "value": []
    },
    "cli": {
      "returncode": 0,
      "stdout": "matched 1 of 1: <output>/browse.html\n",
      "stderr": "",
      "json": {
        "entries": [
          {
            "collection": "aliases/intents",
            "record": {
              "direction": "source_to_target",
              "evidence_status": "synthetic-test-only",
              "note": "Synthetic fixture, no external verification",
              "scope": "Synthetic alias scope",
              "source": "quartzsignal",
              "source_url": "https://audit.invalid/alias",
              "target": "group:source",
              "type": "alias",
              "verified_by": "synthetic audit only",
              "verified_on": "2026-11-20"
            }
          }
        ],
        "filter": {
          "mode": "casefold_json_substring",
          "query": "",
          "type": null
        },
        "inputs": [
          {
            "path": "aliases.yaml",
            "sha256": "56f2e67c8087472b94bee2ea7317d4b9af5c24c68b31db8aaada335a292fd3ac"
          },
          {
            "path": "intents.yaml",
            "sha256": "4511250f4407bf8e3d4c66deaea468602e8faf5734b4f9b5a57d93bf54ab68cc"
          },
          {
            "path": "relations.yaml",
            "sha256": "4511250f4407bf8e3d4c66deaea468602e8faf5734b4f9b5a57d93bf54ab68cc"
          }
        ],
        "matched_entries": 1,
        "schema_version": 1,
        "task_templates": [],
        "total_entries": 1
      }
    }
  }
}
```

### alias-malformed-last (yaml)

```json
{
  "case": "alias-malformed-last",
  "format": "yaml",
  "inputs": {
    "aliases.yaml": "schema_version: 1\nentries:\n  - type: \"alias\"\n    source: \"quartzsignal\"\n    target: \"group:source\"\n    direction: \"source_to_target\"\n    source_url: \"https://audit.invalid/alias\"\n    verified_on: \"2026-11-20\"\n    verified_by: \"synthetic audit only\"\n    evidence_status: \"synthetic-test-only\"\n    scope: \"Synthetic alias scope\"\n    note: \"Synthetic fixture, no external verification\"\n    verified_on: false\n",
    "intents.yaml": "schema_version: 1\nentries: []\n",
    "relations.yaml": "schema_version: 1\nentries: []\n"
  },
  "products": [
    {
      "product_key": "group:source",
      "name": "Synthetic source application",
      "vendor": "",
      "vendor_url": null,
      "category_ids": [],
      "category_path": [],
      "product_type": "софт",
      "variants": [
        {
          "sku": "source",
          "name": "Synthetic source SKU",
          "url": "https://audit.invalid/source",
          "price": null,
          "oldprice": null,
          "currency": "RUR",
          "available": true,
          "params": [
            {
              "name": "Версия",
              "value": "1",
              "unit": null
            },
            {
              "name": "ОС",
              "value": "Linux",
              "unit": null
            },
            {
              "name": "Редакция",
              "value": "Audit",
              "unit": null
            },
            {
              "name": "Архитектура",
              "value": "x86_64",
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
      "available": true,
      "picture": null,
      "description": "",
      "raw_fields": {}
    },
    {
      "product_key": "group:target",
      "name": "Synthetic target application",
      "vendor": "",
      "vendor_url": null,
      "category_ids": [],
      "category_path": [],
      "product_type": "софт",
      "variants": [
        {
          "sku": "target",
          "name": "Synthetic target SKU",
          "url": "https://audit.invalid/target",
          "price": null,
          "oldprice": null,
          "currency": "RUR",
          "available": true,
          "params": [
            {
              "name": "Версия",
              "value": "2",
              "unit": null
            },
            {
              "name": "ОС",
              "value": "Linux",
              "unit": null
            },
            {
              "name": "Редакция",
              "value": "Audit",
              "unit": null
            },
            {
              "name": "Архитектура",
              "value": "x86_64",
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
      "available": true,
      "picture": null,
      "description": "",
      "raw_fields": {}
    }
  ],
  "query": "quartzsignal",
  "matched_keys": [
    "group:source"
  ],
  "now": "2026-11-26T12:00:00+00:00",
  "actual": {
    "load_knowledge": {
      "error": "<knowledge>/aliases.yaml: evidence fields must be nonempty strings"
    },
    "understand": {
      "error": "<knowledge>/aliases.yaml: evidence fields must be nonempty strings"
    },
    "recommend": {
      "error": "<knowledge>/aliases.yaml: evidence fields must be nonempty strings"
    },
    "cli": {
      "returncode": 2,
      "stdout": "",
      "stderr": "Knowledge export failed: <knowledge>/aliases.yaml: evidence fields must be nonempty strings\n",
      "json": null
    }
  }
}
```

### matrix-wrong-subject-last (yaml)

```json
{
  "case": "matrix-wrong-subject-last",
  "format": "yaml",
  "inputs": {
    "aliases.yaml": "schema_version: 1\nentries:\n  - type: \"alias\"\n    source: \"quartzsignal\"\n    target: \"group:source\"\n    direction: \"source_to_target\"\n    source_url: \"https://audit.invalid/alias\"\n    verified_on: \"2026-11-20\"\n    verified_by: \"synthetic audit only\"\n    evidence_status: \"synthetic-test-only\"\n    scope: \"Synthetic alias scope\"\n    note: \"Synthetic fixture, no external verification\"\n",
    "intents.yaml": "schema_version: 1\nentries: []\n",
    "relations.yaml": "schema_version: 1\nentries:\n  - id: \"synthetic-matrix\"\n    type: \"compatible_with\"\n    source: \"group:source\"\n    target: \"group:target\"\n    direction: \"source_to_target\"\n    source_url: \"https://audit.invalid/evidence\"\n    verified_on: \"2026-11-20\"\n    verified_by: \"synthetic audit only\"\n    evidence_status: \"verified_matrix\"\n    compatibility_badge_eligible: true\n    reason: \"Synthetic configuration control\"\n    caveat: \"Synthetic, not a certificate\"\n    matrix_url: \"https://audit.invalid/matrix\"\n    valid_until: \"2026-12-01\"\n    source_sku: \"source\"\n    source_version: \"1\"\n    source_platform: \"Linux\"\n    source_edition: \"Audit\"\n    source_architecture: \"x86_64\"\n    target_sku: \"target\"\n    target_version: \"2\"\n    target_platform: \"Linux\"\n    target_edition: \"Audit\"\n    target_architecture: \"x86_64\"\n    source_sku: \"wrong-subject\"\n"
  },
  "products": [
    {
      "product_key": "group:source",
      "name": "Synthetic source application",
      "vendor": "",
      "vendor_url": null,
      "category_ids": [],
      "category_path": [],
      "product_type": "софт",
      "variants": [
        {
          "sku": "source",
          "name": "Synthetic source SKU",
          "url": "https://audit.invalid/source",
          "price": null,
          "oldprice": null,
          "currency": "RUR",
          "available": true,
          "params": [
            {
              "name": "Версия",
              "value": "1",
              "unit": null
            },
            {
              "name": "ОС",
              "value": "Linux",
              "unit": null
            },
            {
              "name": "Редакция",
              "value": "Audit",
              "unit": null
            },
            {
              "name": "Архитектура",
              "value": "x86_64",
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
      "available": true,
      "picture": null,
      "description": "",
      "raw_fields": {}
    },
    {
      "product_key": "group:target",
      "name": "Synthetic target application",
      "vendor": "",
      "vendor_url": null,
      "category_ids": [],
      "category_path": [],
      "product_type": "софт",
      "variants": [
        {
          "sku": "target",
          "name": "Synthetic target SKU",
          "url": "https://audit.invalid/target",
          "price": null,
          "oldprice": null,
          "currency": "RUR",
          "available": true,
          "params": [
            {
              "name": "Версия",
              "value": "2",
              "unit": null
            },
            {
              "name": "ОС",
              "value": "Linux",
              "unit": null
            },
            {
              "name": "Редакция",
              "value": "Audit",
              "unit": null
            },
            {
              "name": "Архитектура",
              "value": "x86_64",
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
      "available": true,
      "picture": null,
      "description": "",
      "raw_fields": {}
    }
  ],
  "query": "quartzsignal",
  "matched_keys": [
    "group:source"
  ],
  "now": "2026-11-26T12:00:00+00:00",
  "actual": {
    "load_knowledge": {
      "value": [
        {
          "type": "alias",
          "source": "quartzsignal",
          "target": "group:source",
          "direction": "source_to_target",
          "source_url": "https://audit.invalid/alias",
          "verified_on": "2026-11-20",
          "verified_by": "synthetic audit only",
          "evidence_status": "synthetic-test-only",
          "scope": "Synthetic alias scope",
          "note": "Synthetic fixture, no external verification"
        }
      ]
    },
    "understand": {
      "value": {
        "normalized": "quartzsignal",
        "intent": "product",
        "entities": [
          {
            "target": "group:source",
            "relation": "alias",
            "scope": "Synthetic alias scope",
            "evidence_status": "synthetic-test-only",
            "kind": "product",
            "product_key": "group:source",
            "name": "Synthetic source application",
            "matched": "quartzsignal",
            "mechanism": "alias"
          }
        ],
        "constraints": {},
        "mechanisms": [
          "alias"
        ],
        "sources": [
          {
            "source": "https://audit.invalid/alias",
            "date": "2026-11-20",
            "verified_by": "synthetic audit only",
            "relation": "alias",
            "from": "quartzsignal",
            "to": "group:source",
            "scope": "Synthetic alias scope",
            "evidence_status": "synthetic-test-only",
            "note": "Synthetic fixture, no external verification"
          }
        ]
      }
    },
    "recommend": {
      "value": []
    },
    "cli": {
      "returncode": 0,
      "stdout": "matched 2 of 2: <output>/browse.html\n",
      "stderr": "",
      "json": {
        "entries": [
          {
            "collection": "aliases/intents",
            "record": {
              "direction": "source_to_target",
              "evidence_status": "synthetic-test-only",
              "note": "Synthetic fixture, no external verification",
              "scope": "Synthetic alias scope",
              "source": "quartzsignal",
              "source_url": "https://audit.invalid/alias",
              "target": "group:source",
              "type": "alias",
              "verified_by": "synthetic audit only",
              "verified_on": "2026-11-20"
            }
          },
          {
            "collection": "relations.entries",
            "record": {
              "caveat": "Synthetic, not a certificate",
              "compatibility_badge_eligible": true,
              "direction": "source_to_target",
              "evidence_status": "verified_matrix",
              "id": "synthetic-matrix",
              "matrix_url": "https://audit.invalid/matrix",
              "reason": "Synthetic configuration control",
              "source": "group:source",
              "source_architecture": "x86_64",
              "source_edition": "Audit",
              "source_platform": "Linux",
              "source_sku": "wrong-subject",
              "source_url": "https://audit.invalid/evidence",
              "source_version": "1",
              "target": "group:target",
              "target_architecture": "x86_64",
              "target_edition": "Audit",
              "target_platform": "Linux",
              "target_sku": "target",
              "target_version": "2",
              "type": "compatible_with",
              "valid_until": "2026-12-01",
              "verified_by": "synthetic audit only",
              "verified_on": "2026-11-20"
            }
          }
        ],
        "filter": {
          "mode": "casefold_json_substring",
          "query": "",
          "type": null
        },
        "inputs": [
          {
            "path": "aliases.yaml",
            "sha256": "cbc3629c1e8ec78512a89d5f7a4285db78d3005f4f549f5f259a25d6219a8483"
          },
          {
            "path": "intents.yaml",
            "sha256": "4511250f4407bf8e3d4c66deaea468602e8faf5734b4f9b5a57d93bf54ab68cc"
          },
          {
            "path": "relations.yaml",
            "sha256": "fcdd3b8713649892b563953c06eb0d619d8f61c6488a94585e0da7f0a633e1f9"
          }
        ],
        "matched_entries": 2,
        "schema_version": 1,
        "task_templates": [],
        "total_entries": 2
      }
    }
  }
}
```

### alias-identical (json)

```json
{
  "case": "alias-identical",
  "format": "json",
  "inputs": {
    "aliases.yaml": "{\"schema_version\":1,\"entries\":[{\"type\":\"alias\",\"source\":\"quartzsignal\",\"target\":\"group:source\",\"direction\":\"source_to_target\",\"source_url\":\"https://audit.invalid/alias\",\"verified_on\":\"2026-11-20\",\"verified_by\":\"synthetic audit only\",\"evidence_status\":\"synthetic-test-only\",\"scope\":\"Synthetic alias scope\",\"note\":\"Synthetic fixture, no external verification\",\"source\":\"quartzsignal\",\"target\":\"group:source\",\"source_url\":\"https://audit.invalid/alias\",\"verified_on\":\"2026-11-20\"}]}\n",
    "intents.yaml": "schema_version: 1\nentries: []\n",
    "relations.yaml": "schema_version: 1\nentries: []\n"
  },
  "products": [
    {
      "product_key": "group:source",
      "name": "Synthetic source application",
      "vendor": "",
      "vendor_url": null,
      "category_ids": [],
      "category_path": [],
      "product_type": "софт",
      "variants": [
        {
          "sku": "source",
          "name": "Synthetic source SKU",
          "url": "https://audit.invalid/source",
          "price": null,
          "oldprice": null,
          "currency": "RUR",
          "available": true,
          "params": [
            {
              "name": "Версия",
              "value": "1",
              "unit": null
            },
            {
              "name": "ОС",
              "value": "Linux",
              "unit": null
            },
            {
              "name": "Редакция",
              "value": "Audit",
              "unit": null
            },
            {
              "name": "Архитектура",
              "value": "x86_64",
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
      "available": true,
      "picture": null,
      "description": "",
      "raw_fields": {}
    },
    {
      "product_key": "group:target",
      "name": "Synthetic target application",
      "vendor": "",
      "vendor_url": null,
      "category_ids": [],
      "category_path": [],
      "product_type": "софт",
      "variants": [
        {
          "sku": "target",
          "name": "Synthetic target SKU",
          "url": "https://audit.invalid/target",
          "price": null,
          "oldprice": null,
          "currency": "RUR",
          "available": true,
          "params": [
            {
              "name": "Версия",
              "value": "2",
              "unit": null
            },
            {
              "name": "ОС",
              "value": "Linux",
              "unit": null
            },
            {
              "name": "Редакция",
              "value": "Audit",
              "unit": null
            },
            {
              "name": "Архитектура",
              "value": "x86_64",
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
      "available": true,
      "picture": null,
      "description": "",
      "raw_fields": {}
    }
  ],
  "query": "quartzsignal",
  "matched_keys": [
    "group:source"
  ],
  "now": "2026-11-26T12:00:00+00:00",
  "actual": {
    "load_knowledge": {
      "value": [
        {
          "type": "alias",
          "source": "quartzsignal",
          "target": "group:source",
          "direction": "source_to_target",
          "source_url": "https://audit.invalid/alias",
          "verified_on": "2026-11-20",
          "verified_by": "synthetic audit only",
          "evidence_status": "synthetic-test-only",
          "scope": "Synthetic alias scope",
          "note": "Synthetic fixture, no external verification"
        }
      ]
    },
    "understand": {
      "value": {
        "normalized": "quartzsignal",
        "intent": "product",
        "entities": [
          {
            "target": "group:source",
            "relation": "alias",
            "scope": "Synthetic alias scope",
            "evidence_status": "synthetic-test-only",
            "kind": "product",
            "product_key": "group:source",
            "name": "Synthetic source application",
            "matched": "quartzsignal",
            "mechanism": "alias"
          }
        ],
        "constraints": {},
        "mechanisms": [
          "alias"
        ],
        "sources": [
          {
            "source": "https://audit.invalid/alias",
            "date": "2026-11-20",
            "verified_by": "synthetic audit only",
            "relation": "alias",
            "from": "quartzsignal",
            "to": "group:source",
            "scope": "Synthetic alias scope",
            "evidence_status": "synthetic-test-only",
            "note": "Synthetic fixture, no external verification"
          }
        ]
      }
    },
    "recommend": {
      "value": []
    },
    "cli": {
      "returncode": 0,
      "stdout": "matched 1 of 1: <output>/browse.html\n",
      "stderr": "",
      "json": {
        "entries": [
          {
            "collection": "aliases/intents",
            "record": {
              "direction": "source_to_target",
              "evidence_status": "synthetic-test-only",
              "note": "Synthetic fixture, no external verification",
              "scope": "Synthetic alias scope",
              "source": "quartzsignal",
              "source_url": "https://audit.invalid/alias",
              "target": "group:source",
              "type": "alias",
              "verified_by": "synthetic audit only",
              "verified_on": "2026-11-20"
            }
          }
        ],
        "filter": {
          "mode": "casefold_json_substring",
          "query": "",
          "type": null
        },
        "inputs": [
          {
            "path": "aliases.yaml",
            "sha256": "1bafa994a1d768ca7d9963b1b02e7a3f0d1f2ece889935a655f5b59e32c32962"
          },
          {
            "path": "intents.yaml",
            "sha256": "4511250f4407bf8e3d4c66deaea468602e8faf5734b4f9b5a57d93bf54ab68cc"
          },
          {
            "path": "relations.yaml",
            "sha256": "4511250f4407bf8e3d4c66deaea468602e8faf5734b4f9b5a57d93bf54ab68cc"
          }
        ],
        "matched_entries": 1,
        "schema_version": 1,
        "task_templates": [],
        "total_entries": 1
      }
    }
  }
}
```

### alias-runtime-field-names (json)

```json
{
  "case": "alias-runtime-field-names",
  "format": "json",
  "inputs": {
    "aliases.yaml": "{\"schema_version\":1,\"entries\":[{\"type\":\"alias\",\"source\":\"quartzsignal\",\"target\":\"group:source\",\"direction\":\"source_to_target\",\"source_url\":\"https://audit.invalid/alias\",\"verified_on\":\"2026-11-20\",\"verified_by\":\"synthetic audit only\",\"evidence_status\":\"synthetic-test-only\",\"scope\":\"Synthetic alias scope\",\"note\":\"Synthetic fixture, no external verification\",\"from\":\"old from\",\"from\":\"unrelated from\",\"to\":\"group:source\",\"to\":\"group:target\",\"date\":\"2020-01-01\",\"date\":\"2099-01-01\"}]}\n",
    "intents.yaml": "schema_version: 1\nentries: []\n",
    "relations.yaml": "schema_version: 1\nentries: []\n"
  },
  "products": [
    {
      "product_key": "group:source",
      "name": "Synthetic source application",
      "vendor": "",
      "vendor_url": null,
      "category_ids": [],
      "category_path": [],
      "product_type": "софт",
      "variants": [
        {
          "sku": "source",
          "name": "Synthetic source SKU",
          "url": "https://audit.invalid/source",
          "price": null,
          "oldprice": null,
          "currency": "RUR",
          "available": true,
          "params": [
            {
              "name": "Версия",
              "value": "1",
              "unit": null
            },
            {
              "name": "ОС",
              "value": "Linux",
              "unit": null
            },
            {
              "name": "Редакция",
              "value": "Audit",
              "unit": null
            },
            {
              "name": "Архитектура",
              "value": "x86_64",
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
      "available": true,
      "picture": null,
      "description": "",
      "raw_fields": {}
    },
    {
      "product_key": "group:target",
      "name": "Synthetic target application",
      "vendor": "",
      "vendor_url": null,
      "category_ids": [],
      "category_path": [],
      "product_type": "софт",
      "variants": [
        {
          "sku": "target",
          "name": "Synthetic target SKU",
          "url": "https://audit.invalid/target",
          "price": null,
          "oldprice": null,
          "currency": "RUR",
          "available": true,
          "params": [
            {
              "name": "Версия",
              "value": "2",
              "unit": null
            },
            {
              "name": "ОС",
              "value": "Linux",
              "unit": null
            },
            {
              "name": "Редакция",
              "value": "Audit",
              "unit": null
            },
            {
              "name": "Архитектура",
              "value": "x86_64",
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
      "available": true,
      "picture": null,
      "description": "",
      "raw_fields": {}
    }
  ],
  "query": "quartzsignal",
  "matched_keys": [
    "group:source"
  ],
  "now": "2026-11-26T12:00:00+00:00",
  "actual": {
    "load_knowledge": {
      "value": [
        {
          "type": "alias",
          "source": "quartzsignal",
          "target": "group:source",
          "direction": "source_to_target",
          "source_url": "https://audit.invalid/alias",
          "verified_on": "2026-11-20",
          "verified_by": "synthetic audit only",
          "evidence_status": "synthetic-test-only",
          "scope": "Synthetic alias scope",
          "note": "Synthetic fixture, no external verification",
          "from": "unrelated from",
          "to": "group:target",
          "date": "2099-01-01"
        }
      ]
    },
    "understand": {
      "value": {
        "normalized": "quartzsignal",
        "intent": "product",
        "entities": [
          {
            "target": "group:source",
            "relation": "alias",
            "scope": "Synthetic alias scope",
            "evidence_status": "synthetic-test-only",
            "kind": "product",
            "product_key": "group:source",
            "name": "Synthetic source application",
            "matched": "quartzsignal",
            "mechanism": "alias"
          }
        ],
        "constraints": {},
        "mechanisms": [
          "alias"
        ],
        "sources": [
          {
            "source": "https://audit.invalid/alias",
            "date": "2026-11-20",
            "verified_by": "synthetic audit only",
            "relation": "alias",
            "from": "quartzsignal",
            "to": "group:source",
            "scope": "Synthetic alias scope",
            "evidence_status": "synthetic-test-only",
            "note": "Synthetic fixture, no external verification"
          }
        ]
      }
    },
    "recommend": {
      "value": []
    },
    "cli": {
      "returncode": 0,
      "stdout": "matched 1 of 1: <output>/browse.html\n",
      "stderr": "",
      "json": {
        "entries": [
          {
            "collection": "aliases/intents",
            "record": {
              "date": "2099-01-01",
              "direction": "source_to_target",
              "evidence_status": "synthetic-test-only",
              "from": "unrelated from",
              "note": "Synthetic fixture, no external verification",
              "scope": "Synthetic alias scope",
              "source": "quartzsignal",
              "source_url": "https://audit.invalid/alias",
              "target": "group:source",
              "to": "group:target",
              "type": "alias",
              "verified_by": "synthetic audit only",
              "verified_on": "2026-11-20"
            }
          }
        ],
        "filter": {
          "mode": "casefold_json_substring",
          "query": "",
          "type": null
        },
        "inputs": [
          {
            "path": "aliases.yaml",
            "sha256": "3e81d42eb9247719b9987a63297b75f89df200a0a3c83a30a14cc85845fee06f"
          },
          {
            "path": "intents.yaml",
            "sha256": "4511250f4407bf8e3d4c66deaea468602e8faf5734b4f9b5a57d93bf54ab68cc"
          },
          {
            "path": "relations.yaml",
            "sha256": "4511250f4407bf8e3d4c66deaea468602e8faf5734b4f9b5a57d93bf54ab68cc"
          }
        ],
        "matched_entries": 1,
        "schema_version": 1,
        "task_templates": [],
        "total_entries": 1
      }
    }
  }
}
```

### matrix-conflicting-first (json)

```json
{
  "case": "matrix-conflicting-first",
  "format": "json",
  "inputs": {
    "aliases.yaml": "{\"schema_version\":1,\"entries\":[{\"type\":\"alias\",\"source\":\"quartzsignal\",\"target\":\"group:source\",\"direction\":\"source_to_target\",\"source_url\":\"https://audit.invalid/alias\",\"verified_on\":\"2026-11-20\",\"verified_by\":\"synthetic audit only\",\"evidence_status\":\"synthetic-test-only\",\"scope\":\"Synthetic alias scope\",\"note\":\"Synthetic fixture, no external verification\"}]}\n",
    "intents.yaml": "schema_version: 1\nentries: []\n",
    "relations.yaml": "{\"schema_version\":1,\"entries\":[{\"source_sku\":\"wrong-subject\",\"verified_on\":\"2099-01-01\",\"source_url\":\"javascript:alert(1)\",\"evidence_status\":\"unverified\",\"id\":\"synthetic-matrix\",\"type\":\"compatible_with\",\"source\":\"group:source\",\"target\":\"group:target\",\"direction\":\"source_to_target\",\"source_url\":\"https://audit.invalid/evidence\",\"verified_on\":\"2026-11-20\",\"verified_by\":\"synthetic audit only\",\"evidence_status\":\"verified_matrix\",\"compatibility_badge_eligible\":true,\"reason\":\"Synthetic configuration control\",\"caveat\":\"Synthetic, not a certificate\",\"matrix_url\":\"https://audit.invalid/matrix\",\"valid_until\":\"2026-12-01\",\"source_sku\":\"source\",\"source_version\":\"1\",\"source_platform\":\"Linux\",\"source_edition\":\"Audit\",\"source_architecture\":\"x86_64\",\"target_sku\":\"target\",\"target_version\":\"2\",\"target_platform\":\"Linux\",\"target_edition\":\"Audit\",\"target_architecture\":\"x86_64\"}]}\n"
  },
  "products": [
    {
      "product_key": "group:source",
      "name": "Synthetic source application",
      "vendor": "",
      "vendor_url": null,
      "category_ids": [],
      "category_path": [],
      "product_type": "софт",
      "variants": [
        {
          "sku": "source",
          "name": "Synthetic source SKU",
          "url": "https://audit.invalid/source",
          "price": null,
          "oldprice": null,
          "currency": "RUR",
          "available": true,
          "params": [
            {
              "name": "Версия",
              "value": "1",
              "unit": null
            },
            {
              "name": "ОС",
              "value": "Linux",
              "unit": null
            },
            {
              "name": "Редакция",
              "value": "Audit",
              "unit": null
            },
            {
              "name": "Архитектура",
              "value": "x86_64",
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
      "available": true,
      "picture": null,
      "description": "",
      "raw_fields": {}
    },
    {
      "product_key": "group:target",
      "name": "Synthetic target application",
      "vendor": "",
      "vendor_url": null,
      "category_ids": [],
      "category_path": [],
      "product_type": "софт",
      "variants": [
        {
          "sku": "target",
          "name": "Synthetic target SKU",
          "url": "https://audit.invalid/target",
          "price": null,
          "oldprice": null,
          "currency": "RUR",
          "available": true,
          "params": [
            {
              "name": "Версия",
              "value": "2",
              "unit": null
            },
            {
              "name": "ОС",
              "value": "Linux",
              "unit": null
            },
            {
              "name": "Редакция",
              "value": "Audit",
              "unit": null
            },
            {
              "name": "Архитектура",
              "value": "x86_64",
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
      "available": true,
      "picture": null,
      "description": "",
      "raw_fields": {}
    }
  ],
  "query": "quartzsignal",
  "matched_keys": [
    "group:source"
  ],
  "now": "2026-11-26T12:00:00+00:00",
  "actual": {
    "load_knowledge": {
      "value": [
        {
          "type": "alias",
          "source": "quartzsignal",
          "target": "group:source",
          "direction": "source_to_target",
          "source_url": "https://audit.invalid/alias",
          "verified_on": "2026-11-20",
          "verified_by": "synthetic audit only",
          "evidence_status": "synthetic-test-only",
          "scope": "Synthetic alias scope",
          "note": "Synthetic fixture, no external verification"
        }
      ]
    },
    "understand": {
      "value": {
        "normalized": "quartzsignal",
        "intent": "product",
        "entities": [
          {
            "target": "group:source",
            "relation": "alias",
            "scope": "Synthetic alias scope",
            "evidence_status": "synthetic-test-only",
            "kind": "product",
            "product_key": "group:source",
            "name": "Synthetic source application",
            "matched": "quartzsignal",
            "mechanism": "alias"
          }
        ],
        "constraints": {},
        "mechanisms": [
          "alias"
        ],
        "sources": [
          {
            "source": "https://audit.invalid/alias",
            "date": "2026-11-20",
            "verified_by": "synthetic audit only",
            "relation": "alias",
            "from": "quartzsignal",
            "to": "group:source",
            "scope": "Synthetic alias scope",
            "evidence_status": "synthetic-test-only",
            "note": "Synthetic fixture, no external verification"
          }
        ]
      }
    },
    "recommend": {
      "value": [
        {
          "product_key": "group:target",
          "name": "Synthetic target application",
          "section": "Совместимо / может понадобиться",
          "explanation": "Synthetic configuration control Synthetic, not a certificate",
          "reason": "Synthetic configuration control",
          "caveat": "Synthetic, not a certificate",
          "relation": "compatible_with",
          "source": "https://audit.invalid/evidence",
          "date": "2026-11-20",
          "verified_by": "synthetic audit only",
          "evidence_status": "verified_matrix",
          "compatibility_badge_eligible": true,
          "category": null,
          "category_ids": [],
          "score": 1.0,
          "score_components": {
            "sourced_relation": 1.0
          },
          "variants": [
            {
              "sku": "target",
              "name": "Synthetic target SKU",
              "url": "https://audit.invalid/target",
              "price": null,
              "oldprice": null,
              "currency": "RUR",
              "available": true,
              "params": [
                {
                  "name": "Версия",
                  "value": "2",
                  "unit": null
                },
                {
                  "name": "ОС",
                  "value": "Linux",
                  "unit": null
                },
                {
                  "name": "Редакция",
                  "value": "Audit",
                  "unit": null
                },
                {
                  "name": "Архитектура",
                  "value": "x86_64",
                  "unit": null
                }
              ],
              "picture": null,
              "vendor_code": null,
              "description": "",
              "raw_fields": {}
            }
          ],
          "selected_sku": "target",
          "price": null,
          "url": "https://audit.invalid/target",
          "picture": null,
          "badges": [
            {
              "label": "Совместимость подтверждена для выбранной конфигурации",
              "source": "https://audit.invalid/matrix",
              "date": "2026-11-20",
              "conditions": {
                "source_sku": "source",
                "verified_on": "2026-11-20",
                "source_url": "https://audit.invalid/evidence",
                "evidence_status": "verified_matrix",
                "id": "synthetic-matrix",
                "type": "compatible_with",
                "source": "group:source",
                "target": "group:target",
                "direction": "source_to_target",
                "verified_by": "synthetic audit only",
                "compatibility_badge_eligible": true,
                "reason": "Synthetic configuration control",
                "caveat": "Synthetic, not a certificate",
                "matrix_url": "https://audit.invalid/matrix",
                "valid_until": "2026-12-01",
                "source_version": "1",
                "source_platform": "Linux",
                "source_edition": "Audit",
                "source_architecture": "x86_64",
                "target_sku": "target",
                "target_version": "2",
                "target_platform": "Linux",
                "target_edition": "Audit",
                "target_architecture": "x86_64"
              }
            }
          ],
          "provenance": {
            "source_sku": "source",
            "verified_on": "2026-11-20",
            "source_url": "https://audit.invalid/evidence",
            "evidence_status": "verified_matrix",
            "id": "synthetic-matrix",
            "type": "compatible_with",
            "source": "group:source",
            "target": "group:target",
            "direction": "source_to_target",
            "verified_by": "synthetic audit only",
            "compatibility_badge_eligible": true,
            "reason": "Synthetic configuration control",
            "caveat": "Synthetic, not a certificate",
            "matrix_url": "https://audit.invalid/matrix",
            "valid_until": "2026-12-01",
            "source_version": "1",
            "source_platform": "Linux",
            "source_edition": "Audit",
            "source_architecture": "x86_64",
            "target_sku": "target",
            "target_version": "2",
            "target_platform": "Linux",
            "target_edition": "Audit",
            "target_architecture": "x86_64"
          },
          "task_templates": []
        }
      ]
    },
    "cli": {
      "returncode": 0,
      "stdout": "matched 2 of 2: <output>/browse.html\n",
      "stderr": "",
      "json": {
        "entries": [
          {
            "collection": "aliases/intents",
            "record": {
              "direction": "source_to_target",
              "evidence_status": "synthetic-test-only",
              "note": "Synthetic fixture, no external verification",
              "scope": "Synthetic alias scope",
              "source": "quartzsignal",
              "source_url": "https://audit.invalid/alias",
              "target": "group:source",
              "type": "alias",
              "verified_by": "synthetic audit only",
              "verified_on": "2026-11-20"
            }
          },
          {
            "collection": "relations.entries",
            "record": {
              "caveat": "Synthetic, not a certificate",
              "compatibility_badge_eligible": true,
              "direction": "source_to_target",
              "evidence_status": "verified_matrix",
              "id": "synthetic-matrix",
              "matrix_url": "https://audit.invalid/matrix",
              "reason": "Synthetic configuration control",
              "source": "group:source",
              "source_architecture": "x86_64",
              "source_edition": "Audit",
              "source_platform": "Linux",
              "source_sku": "source",
              "source_url": "https://audit.invalid/evidence",
              "source_version": "1",
              "target": "group:target",
              "target_architecture": "x86_64",
              "target_edition": "Audit",
              "target_platform": "Linux",
              "target_sku": "target",
              "target_version": "2",
              "type": "compatible_with",
              "valid_until": "2026-12-01",
              "verified_by": "synthetic audit only",
              "verified_on": "2026-11-20"
            }
          }
        ],
        "filter": {
          "mode": "casefold_json_substring",
          "query": "",
          "type": null
        },
        "inputs": [
          {
            "path": "aliases.yaml",
            "sha256": "1fb46f85134fc7bb168911fc164c66cee45229aa88befcc18592ed96829eab89"
          },
          {
            "path": "intents.yaml",
            "sha256": "4511250f4407bf8e3d4c66deaea468602e8faf5734b4f9b5a57d93bf54ab68cc"
          },
          {
            "path": "relations.yaml",
            "sha256": "09afe1867aecc4cf2bff0a2b74428235fab926bfda9131422e1394a00ad62322"
          }
        ],
        "matched_entries": 2,
        "schema_version": 1,
        "task_templates": [],
        "total_entries": 2
      }
    }
  }
}
```
