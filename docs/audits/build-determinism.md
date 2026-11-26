# Repeated public index builds: semantic determinism

Task T-1098, audited 2026-11-26 at application revision `495977e`;
regression tests committed as `0e88c19`. This is genuine committed-fixture
evidence for SPEC F1/F8/AC-13, not a full-feed performance or quality measurement.

Two independent `python -m search.build` processes produced identical complete
product evidence, FTS content, weighted scores and ordering. No evaluation-affecting
nondeterminism was observed; there are no differing product/SKU identities to report.
Only the two owned audit/test files changed. No catalogue, production code,
evaluation labels, knowledge or metrics were changed, and no network was used.

## Reproduce

From the checkout, after the normal locked installation:

```bash
uv run --offline --no-sync pytest -q -s tests/test_build_semantic_determinism.py
bash scripts/check.sh
```

The test starts two public CLI subprocesses using the installed Python interpreter:

| Run | Working directory | Feed argument | Hash seed |
| --- | --- | --- | --- |
| 0 | checkout root | absolute `tests/fixtures/feed_sample.xml` | 11 |
| 1 | checkout `tests/fixtures` | `../fixtures/feed_sample.xml` | 29 |

Each process receives `--output` pointing to its own new temporary directory
(`build 0` or `build 1`, including spaces). Neither rebuilds or consumes the other's
index. `.current` is resolved once per completed build before reading artifacts.
The test prints exact commands, cwd, seeds, resolved generation paths, source and
artifact hashes, runtime versions and metadata, and saves the same evidence in
`evidence.json` beside the two temporary outputs. Temporary evidence need not
survive cleanup: the observed artifact hashes from the passing audit run are below.

## Inputs and artifact hashes

Runtime: Python 3.15.0, Clang 21.0.0, Darwin; SQLite 3.54.1.
Source catalog date: `2026-11-25 14:12`.
The fixture contains 4,213,999 bytes and 2,263 genuine offers, derived from the
organizer feed using the committed [provenance](../../tests/fixtures/feed_provenance.json).
Its SHA-256 is independently checked against that manifest before building.
Feed and alias hashes are checked again after both builds to detect input mutation.

| Input | Observed SHA-256 |
| --- | --- |
| `tests/fixtures/feed_sample.xml` | `33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678` |
| `knowledge/aliases.yaml` | `9ccb3701532c0864ff9ec465b3b7dcc0a46d486f950a27012579b3e8ba11dfbf` |

| Artifact | Run 0 SHA-256 | Run 1 SHA-256 |
| --- | --- | --- |
| `products.json` | `2e7c5762dcec25043ff1dfa635fc53862d6cf87865a8c4dce459f2a60e39d7dc` | `2e7c5762dcec25043ff1dfa635fc53862d6cf87865a8c4dce459f2a60e39d7dc` |
| `search.sqlite3` | `f11dbd12d839fc8d9b0b7c7747edb5f29b9c30a12d56cffcc19232102b865c03` | `f11dbd12d839fc8d9b0b7c7747edb5f29b9c30a12d56cffcc19232102b865c03` |
| `metadata.json` | `573dc7c2bd395ad052fb2b4b8bcdc02a8d936aef1e9675da97e0df20624a8b3e` | `976d17fdb673f03e1440e0452147cb5642b0adcbe0813653e9df115a2686064d` |

## Semantic checks (A1)

`test_a1_complete_serialized_product_and_sku_evidence` compares every persisted
dictionary, without dropping fields: product/SKU identities, names, URLs, prices,
availability, ordered repeated parameters and units, categories, raw fields and
all other evidence. It checks product and variant order as well as exact JSON file
hash equality. There are 348 products (205 software and 143 electronics), with
2,263 variants in each build. Failure messages identify differing product keys and
SKU keys before the aggregate comparison.

`test_a1_fts_content_scores_and_order` opens both databases read-only, checks SQLite
integrity, and compares all `rowid,*` FTS rows in insertion order, including aliases.
Each query compares the complete ordered `(product_key, score)` list using
`bm25(products_fts,0,10,5,3,2,1)` and `ORDER BY score`, without adding a tie breaker
that could hide insertion-order effects. Novel probes exercise multiple fields,
hardware, disjunctions, tied scores, aliases and an empty result:

| FTS MATCH query | Matches in each build | First identities in both builds |
| --- | --- | --- |
| `vendor:Microsoft` | 48 | `group:1107`, `group:3549`, `group:24361`, `group:294539` (tied) |
| `name:office OR name:linux` | 28 | `group:12812`, `group:12985`, `group:5601`, `group:161196` |
| `"Rack" OR "СХД"` | 25 | `url:https://store.softline.ru/depo/depo-storm-3470u1a-528223/`, `url:https://store.softline.ru/depo/depo-storm-3470z1a-528225/` (tied) |
| `description:лицензия` | 30 | `group:330309`, `group:360110`, `group:409875` |
| `aliases:Webinar` | 3 | `group:414326`, `group:447242`, `group:447243` |
| `zzunmatched1098zz` | 0 | empty |

This extends existing `tests/test_build.py` (single CLI round trip, AnyDesk FTS,
same-directory publication/rebuild) and `tests/test_index_fidelity.py` (independent
XML source-fidelity oracle). It does not duplicate the XML-fidelity audit or claim
end-to-end search quality from FTS candidate ordering.

## Harmless generation/measurement differences (A2)

The two generation directory names differed (`.build 0-55a8qcuz` and
`.build 1-rsvpilrk`); these random publication identifiers are filesystem metadata,
absent from product evidence and FTS rows. The builder emits no build timestamp.
The catalog date is source evidence and is retained in comparisons.

Only these JSON metadata fields are excluded from semantic comparison:

| Field | Run 0 | Run 1 | Reason |
| --- | --- | --- | --- |
| `source` | checkout + `/tests/fixtures/feed_sample.xml` | checkout + `/tests/fixtures/../fixtures/feed_sample.xml` | Different spelling resolves to the same source file; source hashes match |
| `elapsed_seconds` | 0.2996482909657061 | 0.303294416051358 | Process runtime observation |
| `peak_rss_bytes` | 62341120 | 62406656 | Process memory observation |

`test_a2_generation_and_observational_metadata` checks distinct generation paths,
positive resource measurements, resolved source identity, source byte count/hash,
and unchanged catalog date. It compares every remaining metadata field, including
any future field, so new nondeterminism cannot silently enter a broad exclusion.

The SQLite byte hashes happened to match in this runtime. The regression compares
logical FTS contents and scores rather than requiring portable SQLite byte identity
across different SQLite versions. Metadata hashes are expected to vary per run.
These observations establish determinism for this fixture, alias snapshot and
runtime; they do not establish full-feed or cross-platform determinism.

## Validation

- Focused public-entry-point regression: 3 passed.
- After merging origin/main `374b79f`, `bash scripts/check.sh`: ruff passed;
  942 pytest tests passed in 32.83 seconds, including all three audit tests.
