# Explicit hardware vendor scope — T-1189

Public search intersects a complete hardware category with the requested source-backed
vendor. It keeps an empty intersection as a resolved empty scope, so neither lexical
retrieval nor SQLite FTS can present other vendors as requested matches. Public signatures,
schemas and frozen evaluation inputs are unchanged. No shared wiring was needed.

Vendor evidence comes from supplied canonical/raw names, legal-name normalization,
mechanical transliteration, curated vendor aliases, and vendor-page slugs corroborated
by complete token spans in those source names. A slug alone or arbitrary substring is
insufficient. Category and vendor evidence must occupy independent token spans: a vendor
such as WebServer cannot supply both its own name and the requested hardware category.
Exact models retain priority. Software scopes retain their existing
canonical vendor matching, including Microsoft versus Microsoft Corporation.

## Genuine full-source controls

The consumer independently checked the original feed and all three files of one completed
index against expected hashes supplied in agflow message 2595 **before copying**. All copies
are ordinary consumer-owned files. The feed source is the supplied Google Drive file
`1l0PIJWQ6u7nwymZhp-A2tVTTkg7ugg2E`, acquired 2026-11-26, catalogue date
2026-11-25 14:12. The completed producer index was built at `c7b4f24`; its SQLite/metadata
hashes are the actual R1002 generation, rather than the different older R1001 generation.
`comparison.json` preserves all four independently expected hashes. SQLite integrity,
the metadata source hash and all 12,538 FTS rows were checked separately.

The source oracle streams all 136,040 XML offers and retains all 33 Dell offers and all
22 raw rack/microserver rows, independently of semantic membership. No Dell offer occurs
among those 22 rows. Two raw rack rows are workstations; ancestry is not evidence that
they are complete servers. Retained names/vendors/URLs are checked against the selected
source SKUs in the 12,538-product / 136,040-variant index.

| Request | Complete matching products |
| --- | ---: |
| сервер Dell | 0 |
| сервер DEPO | 11 |
| сервер INFERIT / Инферит | 7 |
| ноутбук Lenovo | 23 |
| ноутбук ASUS | 7 |
| коммутатор D-Link / DLink | 68 |

All eight spellings were checked with category/vendor order, reversed order and a purchase
verb, in both public memory and SQLite search: 48 complete responses. Dell gets at least
four distinct genuine fallback cards, all nonrelevant and honestly labelled. Lenovo and
ASUS exclude the Acer cards seen in the archived audit. Positive scopes exclude unrelated
vendors, parts, support and incidental mentions. Synthetic tests add a curated vendor alias,
legal forms, a misleading URL on a substring vendor, and deliberately broad FTS results;
synthetic inventory is explicitly identified in the test module.

## Durable comparison and reproduction

`before-dev.jsonl.gz` and `after-dev.jsonl.gz` contain all 466 complete DEV public response
bodies, including variants, recommendations, selected SKUs, badges, scores and evidence.
No fields are removed for equality comparison. `manifest.json` records every response's
canonical JSON SHA-256, plus every artifact's byte length and file SHA-256. `comparison.json`
records exact changed queries and official metric aggregates with their denominators.
Only DEV rows were evaluated; frozen queries, labels and splits were not changed.

The final comparison found **zero changed fields in all 466 complete response pairs**.
Metric aggregates and denominators are identical: Hit@1 0.9586956522, Recall@4 0.9652173913,
nDCG@10 0.9671539575, MRR 0.9615424431, intent accuracy 0.9248927039, zero empty responses,
and 100% four-card compliance. The explicit vendor requests above are independent source
controls rather than edits to the frozen corpus; their intended change is to remove
wrong-vendor relevance and retain complete requested hardware or honest fallback.

The final capture uses `PYTHONHASHSEED=0`, identical source/catalogue/query order and fixed
runtime inputs. Both arms share the merged pure normalization implementation; the before
arm loads the retained original rank and understanding modules. `comparison.json` records
their source hashes and all runtime/knowledge/evaluation inputs. Runtime source revision
is `99cf694` (after merging main `a9e0c0d`); subsequent commits preserve that application
source and add this evidence. Earlier `data/hardware-vendor` captures were interrupted,
preliminary results and are **not** final evidence. The intermediate `7d5500f` capture,
retained locally as `data/hardware-vendor-7d5500f-preliminary`, found a WebServer overlap
regression despite unchanged metrics; the final independent-span control corrects it.

`official.json.gz` retains all complete before/after responses for the ten organiser cases
and seven server hardware/software intent controls, in both backends. It verifies each
organiser target, the four Cyber Backup families, all three MTS families, CSP 5.0 SKU
evidence, honest cardinality and unchanged complete responses in both arms.

Verify the committed durable artifacts without the full feed:

```sh
uv run --offline --no-sync python docs/hardware-vendor-scope-evidence/audit.py
```

To reproduce the capture, first follow `docs/data-handoff.md` to obtain ordinary, independently
SHA-verified copies of the same four source files under `data/hardware-vendor-final/` with
their supplied `expected.json`. Restore the baseline modules from the parent of the first
test commit (`f9e4bbe^`), then run:

```sh
git show f9e4bbe^:src/search/rank.py > data/hardware-vendor-final/before_rank.py
git show f9e4bbe^:src/search/understand.py > data/hardware-vendor-final/before_understand.py
PYTHONHASHSEED=0 uv run --offline --no-sync python tests/test_hardware_vendor_scope.py --full-catalog-root data/hardware-vendor-final
PYTHONHASHSEED=0 uv run --offline --no-sync python docs/hardware-vendor-scope-evidence/audit.py --official-root data/hardware-vendor-final --output data/hardware-vendor-final/official.json.gz
bash scripts/check.sh
```

The check includes 61 new normal pytest cases, plus the existing search/HTTP/organiser
regressions. The full-source commands exit after printing their observations; no server is
left running. No timing, live-site superiority, sales or compatibility claim is made here.
