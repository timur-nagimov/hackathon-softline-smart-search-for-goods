# Typed knowledge across public consumers — T-1307

Dated observation: 2026-11-26. Initial production revision:
`e34b26438f4332638a120a73b070df3d977b3173`; captured-output integrated revision:
`037141568ea55a34d50fecaa404dffe2933a51c3`, merging origin/main
`4b88025` and dedicated regression revision `eb5e05b`.
This task changes only its dedicated test/report paths; the merge includes the
production owner's separately reviewed optical-measurement change T-1260.
After the runner restart, reviewed origin/main `955b45e63fa8896894d4091d3faa5596225176c8`
was merged at `a69286f8f071b390231edce52cc851fe9bd8b931`. That merge adds
optical-measurement evidence and tests; application code and the four source
files below are unchanged from the captured-output revision.
The audit uses the real `load_knowledge`, `understand`, `recommend`, and
`python -m search.explore_knowledge` entry points. Each CLI invocation exits;
no server, network request, full-feed benchmark or new certificate was used.

Runtime: CPython 3.15.0, Clang 21.0.0, macOS 26.6.2 arm64, PyYAML 6.0.4,
pytest 9.2.0. Recommendation time is explicitly fixed at
`2026-11-26T12:00:00+00:00`; source observation dates are never replaced with it.

## Inputs and independently stated expectations

Product objects come exclusively from committed `tests/fixtures/feed_sample.xml`.
Genuine knowledge records are copied without edits from the committed YAML;
synthetic changes, IDs, checker values and `.invalid` URLs are controls, never
external observations. The original catalogue and knowledge files are unchanged.

| Source | SHA-256 at the observed revision |
| --- | --- |
| `tests/fixtures/feed_sample.xml` | `33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678` |
| `knowledge/aliases.yaml` | `9ccb3701532c0864ff9ec465b3b7dcc0a46d486f950a27012579b3e8ba11dfbf` |
| `knowledge/intents.yaml` | `0b3410e37848a08a01c09200bb1d0112a6c4139c608e0250115e0b5a4bfa6d92` |
| `knowledge/relations.yaml` | `470745eaa3bd94439ae566027aa0950e7a5b85cf423f587140c1c26828c715d3` |

Expected behavior follows SPEC F2/F4, AC6/AC13, the directed-evidence contract in
`docs/architecture.md`, and the explicit reader-versus-eligibility distinction in
`docs/explore-knowledge.md`. Export is inspection of original records, not a
claim that each edge is usable. There is no documented checker-ID grammar beyond
string shape in vocabulary and nonblank string eligibility in recommendations;
an unfamiliar string must not be rejected merely because it is unfamiliar.

The following combinations add cross-consumer and multi-edge coverage beyond
T-1145's single-row loader/cache controls. Every row below has a dedicated test
or parameter in `tests/test_audit_knowledge_types.py`.

| Input combination | Expected and observed output |
| --- | --- |
| Genuine `astra_myoffice` twice, followed by a synthetic second observation of the same edge dated 2026-11-25 | CLI status 0, counts 3/3, records remain `[original, original, second]`. Recommendations contain exactly one `group:344604` card with the complete first eligible row as provenance, original URL/date/checker, selected SKU 420216 and null price. |
| Query the opposite endpoint before and after appending an explicit synthetic reverse edge | Before: `[]`. After: one `group:121231` card with the reverse row's own 2026-11-25 source/date, never the forward row's provenance. Matching both endpoints returns `[]`. No implicit reverse traversal. |
| Invalid first edge with date `2025-02-29`; then add the genuine valid edge | CLI status 0 preserves both original strings for inspection. First-only recommendations are `[]`; after the addition exactly one genuine card appears. Invalid evidence does not mark the target as already seen. |
| Same sequence with future date `2026-11-27` | Same outputs; preserved in export, unavailable for recommendations at the fixed clock. |
| Same sequence with checker `" \t\n"` | Same outputs; renderable string remains literal in export, but blank checker is unavailable at runtime. |
| Same sequence with `source: group:missing-audit-source`, or `target: group:missing-audit-target` | Export preserves the missing key, runtime emits no invented product; valid second row still works. These are two independently exercised cases. |
| Same sequence with `direction: target_to_source` | Browser retains the literal direction; runtime suppresses the row rather than reversing it. The later valid directed row is usable. |
| Valid alias in aliases plus malformed former-name row in intents, CLI filter `--type alias` | For checker `false`, checker `[synthetic:T-1307]`, or checker `""`, loader/understanding reject the whole tree and CLI exits 2. A filter does not hide malformed input. Exact error: `<case-dir>/intents.yaml: evidence fields must be nonempty strings`. |
| Same cross-file/filter control with `verified_on: '2025-02-29'` | Loader rejects with `<case-dir>/intents.yaml: invalid verified_on date`; CLI exits 2. No HTML/JSON output is created. |
| Synthetic `zirconbridge → group:missing-audit-target`, then same phrase resolving to real `group:344604` in intents | Loader and CLI retain the missing target. Before adding the resolvable row, understanding returns `entities: [], sources: []`. Afterwards the only resolved key is `group:344604`, using the valid row's own source/date. |
| Same synthetic phrase is `former_name → group:344604` and duplicated `successor → group:222227` across aliases/intents | Loader/CLI retain all three rows. Understanding emits exactly `(product, group:344604, former_name)` and `(successor, group:222227, successor)`, with two distinct complete evidence objects. `--type successor` exports two original records, total 3. Current product names do not acquire historical source evidence. |
| Genuine `webinar-history-1` and `kaspersky-successor` each repeated across aliases/intents | CLI keeps four records. Understanding deduplicates each observation to one entity/source: Webinar is a vendor former-name interpretation; Kaspersky Internet Security is a successor candidate, with intent `unknown`, never an exact product alias. Webinar's effective date remains 2023-10-19, independently of observation date 2026-11-26. |
| Hostile closing-tag/SVG/link literal in checker and note; duplicated former-name rows; three URL forms below | JSON retains all original fields. Parsed HTML contains the literal text, no SVG/script/iframe/img element and no event attribute. Credentialed hostile HTTPS and data URLs produce no link; ordinary HTTPS query parameters produce exactly two links with the original URL. |

The hostile literal is
`</pre><svg onload="alert(1)"><a href="javascript:alert(2)"> & Ω`.
URL controls are exactly:

```text
https://user:password@audit.invalid/" onmouseover="alert(1)
data:text/html,<svg onload=alert(1)>
https://audit.invalid/evidence?a=1&b=%22literal%22
```

Raw hostile text containing quotes does not match its JSON-escaped representation:
CLI status 0, matched/total 0/2, empty `entries`. Searching the JSON-escaped
literal matches both records, 2/2, without executing them. The first exploratory
test run incorrectly expected a raw quoted substring to match serialized JSON
(14 passes, 3 assertion failures). This was an audit expectation error against
the documented filter, not a production defect. The regression now explicitly
requires both raw no-match and escaped match outcomes; no boundary was disabled.

## Exact status and integrity checks

Successful CLI runs have empty stderr and stdout
`matched N of T: <case-dir>/out.html\n`; no-match runs prepend `No matches; `.
Rejected cross-file cases have empty stdout and exact stderr
`Knowledge export failed: <case-dir>/intents.yaml: <message>\n`, status 2,
and neither output exists. `<case-dir>` denotes only the pytest temporary directory;
the test compares the actual absolute path, without normalizing its assertion.

Every exported record is compared in full to its supplied row, in source order,
including duplicates. Counts are independently compared to input collection lengths;
all three input hashes must match exact bytes. CLI calls assert unchanged source
bytes. Each test asserts the entire catalogue equals a pre-call deep copy. Cards
are compared to actual selected SKU URLs, prices and complete variant dictionaries,
including original repeated parameters and raw fields. Returned provenance must
equal the complete eligible input row; no certificate/badge is inferred.

## Verification

```sh
uv run --offline --no-sync pytest -q tests/test_audit_knowledge_types.py
git fetch origin main
git merge --no-edit origin/main
bash scripts/check.sh
git diff --check
```

The final focused run before integration passed all 17 collected cases in
6.37 seconds, exit 0; ruff passed. Origin/main was fetched and merged before
the final canonical check, incorporating reviewed T-1260. The canonical result
is recorded in the final validation paragraph below.

On the resumed checkout at `a69286f8f071b390231edce52cc851fe9bd8b931`, the same
focused command passed all 17 cases in 12.25 seconds, exit 0. Runtime versions
and all four source hashes above were independently recomputed on that checkout
and matched. Earlier canonical runs interrupted by runner restarts have no
recoverable successful exit and are not counted as passing evidence.

Prior attempt's local canonical validation: unfiltered `bash scripts/check.sh` at
`a69286f8f071b390231edce52cc851fe9bd8b931` exited **0**. Ruff printed
`All checks passed!`; pytest collected and passed **4,597 tests**, with one
upstream Starlette/httpx deprecation warning, in **638.22 seconds**. The durable
wrapper recorded start `2026-11-26T20:11:09.177909+00:00`, completion
`2026-11-26T20:22:05.050367+00:00`, and total elapsed **655.867 seconds**.
The only subsequent changes are this report's validation paragraphs. The complete
owned diff was reviewed and `git diff --check` passed. No server was left running.

### Resume on 2026-11-27

Submission S-1295 was subsequently refused: the R1001 runner's canonical command
timed out after ten minutes, despite printing `4597 passed, 1 warning in 595.05s`.
That runner invocation has no successful exit and is not passing evidence. The
earlier local exit 0 above remains a separate historical observation.

Reviewed main `78b4dbb` was merged into this branch at
`12c41afdc5f2de6a6e902f8bb6eb76bd4063e612`. System message #3454, confirmed by
lead messages #3460/#3473, reports that main revision green on R1001. This does
not establish that R1002's executor configuration has been repaired.

This resumed checkout is on `10.211.59.139-vpn.dhcp.yndx.net`, under
`/Users/mikemoiseev` (R1002). The initial focused invocation could not spawn
pytest because this fresh worktree had no installed dependencies; it exited 2
before collecting tests. Unmodified `bash scripts/install.sh` then exited 0,
installing all 31 locked packages with uv 0.9.27. Runtime is now CPython 3.14.7,
Clang 21.0.0, macOS 26.3.1 arm64, PyYAML 6.0.4 and pytest 9.2.0.

At `12c41af`, `uv run --offline --no-sync pytest -q
tests/test_audit_knowledge_types.py` passed all **17 cases in 5.14 seconds**, exit
0. `uv run --offline --no-sync ruff check .` also exited 0. All four source hashes
were independently recomputed and exactly match the table above. The loader,
explorer and recommendation modules and these source files remain byte-identical
to the captured-output revision. The original inputs, tests and captured outputs
have not been rewritten.

A fresh unfiltered canonical run is still pending explicit serial admission for
this actual runner under the lead's memory-contention rule. Lead message #3489
explicitly withholds R1002 admission while T-1323 repairs an isolated archive
JSON-parse memory failure; it directs this completed audit to block on the serial
slot. The focused result and main's passing check do not substitute for this
branch's final canonical exit. No full suite or server was started in this
resumed attempt.

No new production defect was established by these inputs. The separate exporter
hard-link overwrite reported by T-1304 belongs to repair T-1312; this audit neither
duplicates that repair nor claims it is fixed. Malformed relation records being
visible in an inspection export while unavailable to recommendations is documented
behavior, not contradictory eligibility certification.

This is bounded fixture regression coverage. It establishes no full-catalogue
quality, website coverage, performance or new compatibility certification.

## Captured semantic outputs

Captured again through the public calls above at integrated revision
037141568ea55a34d50fecaa404dffe2933a51c3. The CLI JSON report and understanding
responses below are complete. The card projects identity/provenance/eligibility fields;
its complete selected variant follows, including original SKU parameters.
The tests additionally compare the entire variants array to the catalogue.

```json
{
  "duplicate_relation_export": {
    "entries": [
      {
        "collection": "relations.entries",
        "record": {
          "category": "office",
          "caveat": "Общие требования упоминают Astra; для МойОфис Стандартный 3 проверьте точную редакцию ОС и руководство версии. Сертификат этой пары не проверен.",
          "compatibility_badge_eligible": false,
          "direction": "source_to_target",
          "evidence_status": "task_template",
          "id": "astra_myoffice",
          "reason": "Для работы с документами на рабочем месте рассмотрите МойОфис.",
          "source": "group:121231",
          "source_url": "https://support.myoffice.ru/docs/getting-started/system-requirements/",
          "target": "group:344604",
          "type": "complements",
          "verified_by": "agent:A-1011 (public vendor page review)",
          "verified_on": "2026-11-26"
        }
      },
      {
        "collection": "relations.entries",
        "record": {
          "category": "office",
          "caveat": "Общие требования упоминают Astra; для МойОфис Стандартный 3 проверьте точную редакцию ОС и руководство версии. Сертификат этой пары не проверен.",
          "compatibility_badge_eligible": false,
          "direction": "source_to_target",
          "evidence_status": "task_template",
          "id": "astra_myoffice",
          "reason": "Для работы с документами на рабочем месте рассмотрите МойОфис.",
          "source": "group:121231",
          "source_url": "https://support.myoffice.ru/docs/getting-started/system-requirements/",
          "target": "group:344604",
          "type": "complements",
          "verified_by": "agent:A-1011 (public vendor page review)",
          "verified_on": "2026-11-26"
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
        "sha256": "d058ba5e5b819d57fe8e0c5323994bc1acdddc6ea4711fb430fd4798a303e4d0"
      },
      {
        "path": "intents.yaml",
        "sha256": "d058ba5e5b819d57fe8e0c5323994bc1acdddc6ea4711fb430fd4798a303e4d0"
      },
      {
        "path": "relations.yaml",
        "sha256": "c253627a8c5e68ec4229ad32c9ca42ebad842b623d3c48ca28ff8f6d554c7e18"
      }
    ],
    "matched_entries": 2,
    "schema_version": 1,
    "task_templates": [],
    "total_entries": 2
  },
  "recommended_card_semantics": {
    "product_key": "group:344604",
    "name": "МойОфис Стандартный 3",
    "selected_sku": "420216",
    "url": "https://store.softline.ru/ncloudtech/x3-std-nb-lnl-a-420216/",
    "price": null,
    "relation": "complements",
    "source": "https://support.myoffice.ru/docs/getting-started/system-requirements/",
    "date": "2026-11-26",
    "verified_by": "agent:A-1011 (public vendor page review)",
    "evidence_status": "task_template",
    "compatibility_badge_eligible": false,
    "badges": [],
    "provenance": {
      "category": "office",
      "caveat": "Общие требования упоминают Astra; для МойОфис Стандартный 3 проверьте точную редакцию ОС и руководство версии. Сертификат этой пары не проверен.",
      "compatibility_badge_eligible": false,
      "direction": "source_to_target",
      "evidence_status": "task_template",
      "id": "astra_myoffice",
      "reason": "Для работы с документами на рабочем месте рассмотрите МойОфис.",
      "source": "group:121231",
      "source_url": "https://support.myoffice.ru/docs/getting-started/system-requirements/",
      "target": "group:344604",
      "type": "complements",
      "verified_by": "agent:A-1011 (public vendor page review)",
      "verified_on": "2026-11-26"
    }
  },
  "complete_selected_variant": {
    "sku": "420216",
    "name": "МойОфис Стандартный 3 (корпоративная лицензия на 1 год для коммерческих заказчиков), Лицензия Корпоративная на 1",
    "url": "https://store.softline.ru/ncloudtech/x3-std-nb-lnl-a-420216/",
    "price": null,
    "oldprice": null,
    "currency": "RUR",
    "available": false,
    "params": [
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
        "name": "Пользователь",
        "value": "НКО",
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
    "picture": "https://img.softline.com/mcf/15459bd621d86f9139efe4ea275d7bd1/496446464952f4964e02/scale-dec-168x168.png",
    "vendor_code": null,
    "description": "Срок действия: 12 мес. • Тип лицензии: полная версия • Тип клиента: юрлицо, нко • Минимальная покупка: от 1 шт.",
    "raw_fields": {
      "attributes": {
        "id": "420216",
        "group_id": "344604",
        "available": "false"
      },
      "fields": {
        "name": [
          "МойОфис Стандартный 3 (корпоративная лицензия на 1 год для коммерческих заказчиков), Лицензия Корпоративная на 1"
        ],
        "vendor": [
          "МойОфис"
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
          "Срок действия: 12 мес. • Тип лицензии: полная версия • Тип клиента: юрлицо, нко • Минимальная покупка: от 1 шт."
        ],
        "group_id": [
          "344604"
        ]
      }
    }
  },
  "combined_type_understanding": {
    "normalized": "zirconbridge",
    "intent": "product",
    "entities": [
      {
        "target": "group:344604",
        "relation": "former_name",
        "scope": "Synthetic directed control",
        "evidence_status": "synthetic-test-only",
        "kind": "product",
        "product_key": "group:344604",
        "name": "МойОфис Стандартный 3",
        "matched": "zirconbridge",
        "mechanism": "former_name"
      },
      {
        "target": "group:222227",
        "relation": "successor",
        "scope": "Synthetic directed control",
        "evidence_status": "synthetic-test-only",
        "kind": "successor",
        "product_key": "group:222227",
        "name": "«Р7-Офис» для юридических лиц",
        "matched": "zirconbridge",
        "mechanism": "successor"
      }
    ],
    "constraints": {},
    "mechanisms": [
      "former_name",
      "successor"
    ],
    "sources": [
      {
        "source": "https://audit.invalid/synthetic",
        "date": "2026-11-25",
        "verified_by": "synthetic:T-1307",
        "relation": "former_name",
        "from": "zirconbridge",
        "to": "group:344604",
        "scope": "Synthetic directed control",
        "evidence_status": "synthetic-test-only",
        "note": "No external verification claimed"
      },
      {
        "source": "https://audit.invalid/synthetic",
        "date": "2026-11-25",
        "verified_by": "synthetic:T-1307",
        "relation": "successor",
        "from": "zirconbridge",
        "to": "group:222227",
        "scope": "Synthetic directed control",
        "evidence_status": "synthetic-test-only",
        "note": "No external verification claimed"
      }
    ]
  },
  "genuine_rename_understanding": {
    "normalized": "webinar",
    "intent": "vendor",
    "entities": [
      {
        "target": "vendor:МТС Линк",
        "relation": "former_name",
        "scope": "Former Webinar Group brand only; retain historical SKU names and exact historical matches.",
        "evidence_status": "official_observed",
        "kind": "vendor",
        "vendor": "МТС Линк",
        "name": "МТС Линк",
        "matched": "Webinar",
        "mechanism": "former_name"
      }
    ],
    "constraints": {},
    "mechanisms": [
      "normalization",
      "former_name"
    ],
    "sources": [
      {
        "source": "https://help.mts-link.ru/article/19379",
        "date": "2026-11-26",
        "verified_by": "agent:A-1010",
        "relation": "former_name",
        "from": "Webinar",
        "to": "vendor:МТС Линк",
        "scope": "Former Webinar Group brand only; retain historical SKU names and exact historical matches.",
        "evidence_status": "official_observed",
        "note": "Official transition; excludes unrelated MTS services.",
        "effective_on": "2023-10-19"
      }
    ]
  },
  "genuine_successor_understanding": {
    "normalized": "kaspersky internet security",
    "intent": "unknown",
    "entities": [
      {
        "target": "family:Kaspersky Standard",
        "relation": "successor",
        "scope": "Migration candidate only; check platform restrictions and existing licence terms.",
        "evidence_status": "official_observed",
        "kind": "successor",
        "product_key": "group:341252",
        "name": "Kaspersky Standard",
        "family": "Kaspersky Standard",
        "matched": "Kaspersky Internet Security",
        "mechanism": "successor"
      }
    ],
    "constraints": {},
    "mechanisms": [
      "normalization",
      "successor"
    ],
    "sources": [
      {
        "source": "https://www.kaspersky.ru/downloads/standard",
        "date": "2026-11-26",
        "verified_by": "agent:A-1010",
        "relation": "successor",
        "from": "Kaspersky Internet Security",
        "to": "family:Kaspersky Standard",
        "scope": "Migration candidate only; check platform restrictions and existing licence terms.",
        "evidence_status": "official_observed",
        "note": "Migration has mobile-platform limitations; never an unconditional synonym."
      }
    ]
  }
}
```
