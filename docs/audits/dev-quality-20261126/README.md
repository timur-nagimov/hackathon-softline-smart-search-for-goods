# Development quality audit — 2026-11-26

This is a dated diagnosis for T-1209, covering **all 466 frozen DEV inputs**.
It is neither the final integrated evaluation nor a heldout result. No test or
challenge labels were inspected. Application code, knowledge, frozen queries and
labels are unchanged. The new product defect has formal owner **T-1243**; its
active regressions currently fail, so this audit is blocked rather than submitted
as passing.

## Snapshot and reproduction

The actual public `search.rank.search` replay ran from **17:13:54 to 17:19:36 UTC**
on reviewed main `196a81ca2b00ac8f14ffc597d5d61c1121aa058b`, with audit-only commit
`167265e576d1f891132022ad2109c14305ab00e1`. All application/knowledge/input hashes
were equal before and after the run. [report.json](report.json) records each one,
the corpus and DEV-row hashes, all per-query responses' digests, official metrics,
and all 466 query/outcome records in original order.

The consumer-owned ordinary files are at
`data/dev-quality-20261126/full/`. Expected hashes were supplied independently
in handoffs #1862 and #2257, before copying from the active T-1132 consumer.
The original feed is dated **2026-11-25 14:12**. The producer's completed build
had 12,538 products, 136,040 variants, and elapsed 81.159 seconds; this audit did
not claim that build time as its own measurement. SQLite integrity and row count
were verified before search. All four files remain ignored and independent of
another workspace's lifetime.

| Canonical file | Independently expected and observed SHA-256 |
| --- | --- |
| feed.xml | `27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148` |
| index/products.json | `f59dc02ce25f843b2b735a3ab2ff0526926881ad0d3c98549cce9da64d21f4ab` |
| index/search.sqlite3 | `7b1ba7d9b205f2eeb2eca3c8065a0a1a2aeb2ceb66bb7c05dfc4a7de2dcb2e74` |
| index/metadata.json | `b40d49c937f07c22336ff9ad55ba286a04481d3dcbf35cbc61c8c75668c6b62a` |

The whole-response gzip is retained in own ignored storage:
`data/dev-quality-20261126/run-196a81c/responses.jsonl.gz`, SHA-256
`6a301f7b3b5b21209d657cfc89868dd4f89e31e77cc049e6ec85ce8e0a480006`.
It contains 466 original complete responses, including SKU/evidence details.
The ordered `(query_id, response_sha256)` commitment is
`04efad21358377b23f9c46a23062b9850c354d99770f31c786b419291c6af9e5`.
The frozen corpus hash is
`c8f7c5f369a0f205c0f1249d47795555e2fd85c5c251f5383abcd9296884239c`;
the DEV-row hash is
`199d36f8f54ee63209513874bff9763e1ed47b58408c7e5a4181d03e5181fb58`.

After a verified handoff and with the pinned runtime, reproduce into a fresh
ignored output directory:

```sh
uv run --offline --no-sync python docs/audits/dev-quality-20261126/replay.py --full data/dev-quality-20261126/full --output data/dev-quality-20261126/repeat-196a81c
uv run --offline --no-sync python docs/audits/dev-quality-20261126/verify.py --report docs/audits/dev-quality-20261126/report.json --full data/dev-quality-20261126/full
uv run --offline --no-sync pytest -q tests/test_dev_quality_20261126.py
```

`replay.py` filters out other splits before any interpretation or label analysis,
rejects incomplete/nonunique populations, verifies the independently supplied
source manifest, and writes its report only after all calls and frozen-input
checks succeed. An interrupted run retains partial raw evidence without a
success report. Empty or corrupt observations are covered by negative tests.

`verify.py` independently rereads the gzip to EOF, verifies every whole-response
digest, rebuilds a complete thin product/category mapping directly from original
XML, and recomputes `search.metrics.evaluate`. Its output,
[source-verification.json](source-verification.json), confirms **466 observations,
12,538 source products, and exact equality of every official metric**, including
per-query and phenomenon records. It also retains raw offer witnesses for each
available expected target of the 41 intent/Hit@1 cases below. An empty witness
list for the three root-ID labels is explicit, rather than invented evidence.

## Observed metrics

| Metric | Actual value | Official denominator |
| --- | ---: | ---: |
| Hit@1 | 441/460 = 0.9586956521739131 | 460 answerable rows |
| Recall@4 | 444/460 = 0.9652173913043478 | 460 answerable rows |
| nDCG@10 | 0.9671539574701183 | 457 available judgments |
| MRR | 0.9615424430641821 | 460 answerable rows |
| Intent accuracy | 431/466 = 0.924892703862661 | all 466 rows |
| Empty rate | 0/466 = 0 | all 466 observed responses |
| Four-card rate | 466/466 = 1 | all 466 observed responses |

All 466 responses were observed; none is unavailable. Six no-answer rows are
excluded from relevance and included in intent/cardinality. Explicit
`relevant:false` cards count for display cardinality and are removed before
relevance scoring. Recall@4 means any acceptable hit, not set recall. This is a
single DEV quality replay, not a latency benchmark or a baseline comparison.

There are **35 literal intent mismatches, 19 Hit@1 misses, 16 Recall@4 misses,
and 41 distinct rows with an intent or Hit@1 miss**. All 35 intent mismatches
were already among the earlier audit's 48. Thirteen of those earlier intent
mismatches now match; this is a comparison of dated intent observations, not a
new paired ranking experiment.

Three unchanged frozen category targets have no matching product under official
metric semantics: `серверная лицензия` and `ПО для сервера` target root ID `2052`
(Операционные системы), and `офис` targets root ID `872` (Офисные программы).
Those roots genuinely exist in source XML, but `category_ids` contains functional
leaves and `category_path` contains ancestor **names**, not ancestor IDs.
Consequently these rows score zero Hit/Recall and have unavailable nDCG, whose
denominator is 457/460. The independent raw-XML replay reproduces this exactly.
A test demonstrates literal root-ID versus ancestor-name semantics on a genuine
Office product using explicitly synthetic metric rows. No labels or evaluator
rules are changed, and no corrected score is substituted.

The separate version-1 `data/eval/label_audit.json` proposes vendor intent for
МТС Линк/Webinar/Webinar.ru. All three remain literal product-to-vendor errors
in the reported 431/466. Other broad representative choices, including R7 and
Windows Server, are not silently recast as label corrections.

## One new confirmed mechanism: shorter exact product beats complete transliteration

Frozen `scad arbat` returns genuine `group:254115` **SCAD**, rather than genuine
`group:33803` **SCAD Арбат**. Intent remains `product`, explaining why an
intent-only audit did not reveal it. The fresh controls below are absent from
the 466 DEV inputs and reproduce the same mechanism on other source products.

| Input | Expected genuine source identity | Observed first relevant identity |
| --- | --- | --- |
| `scad kristall` | group:33800, SCAD Кристалл; SKU 525221 | group:254115, SCAD |
| `scad dekor` | group:33818, SCAD Декор; SKU 525217 | group:254115, SCAD |
| `SCAD Кристалл` | group:33800 | group:33800 |
| `SCAD Декор` | group:33818 | group:33818 |
| `SCAD` | group:254115 | group:254115 |

Both failing requests return `intent: product`, empty constraints, and the sole
entity `{kind: product, product_key: group:254115, name: SCAD, matched: scad,
mechanism: exact}`. The longer requested product is absent from the strict result
list. The same first identity was observed with all 12,538 products plus actual
FTS, direct in-memory search on four genuine products, and actual HTTP `/search`
using TestClient. No server was left running.

[scad-source-products.json](scad-source-products.json) contains unchanged complete
product dictionaries selected by key from the independently hashed full index;
the short SCAD has 17 genuine variants and each named target has one. These are
retained source data, not synthetic products.
[scad-xml-witnesses.json](scad-xml-witnesses.json) independently records original
offer names, URLs, group/category IDs and raw vendor from XML. For example,
Кристалл is [SKU 525221](https://store.softline.ru/scad-soft/-525221/) and Декор
is [SKU 525217](https://store.softline.ru/scad-soft/-525217/).
[novel-probes.json](novel-probes.json) records the minimal observed direct results.

Static reading explains the boundary: `_match` admits the whole longer name by
transliteration, but `_prefer_specific` only lets exact/separator recognition
suppress a shorter identity. The short product's exact tier wins. This differs
from the earlier F group's incidental **vendor/category** preemption and from
T-1235's mistyped brand: the brand here is intact, and both complete identities
exist. Exact short requests and unavailable editions still need independent
protection; this audit makes no production change.

Lead handoff #2307 reported the new mechanism and novel controls. Lead #2320
assigned **T-1243**, serialized after T-1236, and requested retaining the failures.
Four asserted memory/HTTP regressions remain active with no xfail or weakened
oracle. The mixed-layout SCAD row is recorded separately as an additional
instance of known mixed-alphabet coverage; fixing the transliteration precedence
does not by itself promise recovery of that mixed input.

## Deduplication and remaining groups

The earlier [intent audit](../dev-intent-errors.md), source-backed
[hardware-scope audit](../hardware-scope-identities.md), active board, and T-1193
handoff were read before discovery. Vendor filtering T-1189, switches T-1107,
fractional terms T-1183, suggestions T-1149/T-1214/T-1205, recommendation terms
T-1204 and selected explanations T-1206 are existing work. T-1232/T-1233 own
negation, T-1235 brand typos, T-1236 routers, and T-1237 absent-year alternatives.
None is claimed as a new finding here. T-1155 retains final integrated reporting.

For an additive account of the 41 rows, historical group letters below retain
their previous IDs; they are not independent impact estimates. L's remaining
rows are mixed-script names, not evidence that ordinary punctuation-key recovery
is still absent. The surviving P row is an intent miss while lexical search now
returns the correct product. The extra mixed SCAD row and R7 representative
ordering are included in their existing general groups, not new mechanisms.

| Primary diagnostic group | Rows | Intent misses | Hit@1 misses | Recall@4 misses |
| --- | ---: | ---: | ---: | ---: |
| A: existing scope/representative ambiguity, plus broad R7 ordering | 13 | 12 | 2 | 0 |
| M: known mixed-alphabet layout, including SCAD mixed input | 7 | 6 | 3 | 3 |
| T: known sch/shch transliteration convention | 2 | 2 | 2 | 2 |
| F: residual known vendor/category versus corrected identity | 8 | 8 | 3 | 2 |
| G: known natural task scope/intent coverage | 2 | 2 | 1 | 1 |
| P: known platform-bearing typo's intent, product retrieved | 1 | 1 | 0 | 0 |
| L: remaining mixed-script rows from historical punctuation group | 4 | 4 | 4 | 4 |
| Frozen root-ID category targets under unchanged official semantics | 3 | 0 | 3 | 3 |
| S: new complete transliteration versus shorter exact product | 1 | 0 | 1 | 1 |
| **Total** | **41** | **35** | **19** | **16** |

## Verification and handoff status

Ruff passes. The owned test module currently reports **19 passed, 4 failed**:
the four failures are exactly the two novel SCAD identities through memory and
HTTP. The 19 passing tests cover diagnostic corruption/empty-run controls,
every published DEV observation and aggregate denominator, root-ID semantics,
native SCAD controls, and fresh source-supported MDaemon/Windows/AnyDesk inputs.
Product recognition and extracted 36-month terms do not certify selected-SKU
term suitability.

No full successful `scripts/check.sh` claim is made while those required
regressions are red. No production edit is authorized to this task. After
T-1243 merges, merge reviewed main, run the unchanged owned regressions and
`bash scripts/check.sh`, review the whole diff, and submit. Preserve this report's
dated runtime and measurements; later final-runtime evaluation belongs to
T-1155. No shared wiring is needed.

## Exact affected DEV rows

The complete 466-row ledger remains in report.json. This table lists the union
of intent and Hit@1 misses; `—` denotes an excluded no-answer relevance judgment
(none occur in this affected table). Source witnesses and actual returned cards
are linked above and retained per query ID.

| query_id / query | Group | Expected → actual intent | Hit@1 | Recall@4 |
| --- | --- | --- | ---: | ---: |
| q-181088b4b1b68a8b / ьшскщыщае цштвщцы 11 зкщ (ghjatccbjyfkmyfz) | M | product → software_category | 1 | 1 |
| q-1e5ef27f8a3d7b82 / винда | A | product → software_category | 1 | 1 |
| q-2196f88ccc48120b / sike. elektronnyy kurs dorozhnaya tekhnika: avtotoplivozapravschik | T | product → unknown | 0 | 0 |
| q-225c81f4a7d20a79 / ноутбук для работы | A | task → hardware_category | 1 | 1 |
| q-22e3b83d772f5d9c / tekhnosoft pv-bezopasnost dlya windows 3.x | F | product → software_category | 0 | 0 |
| q-2a682801fc6698ab / нужно хранить резервные копии на сетевом диске | G | task → unknown | 0 | 0 |
| q-2d2e273047f1a917 / етхнософт пв-безопасность для windows 3.x | P | product → unknown | 1 | 1 |
| q-31381925da0b6ea0 / 'ktrnhjyyst dbpbnrb lkz ,bpytcf ьнйксфквы | L | product → unknown | 0 | 0 |
| q-3f21779ea9907ddf / серверная лицензия | root-ID | software_category → software_category | 0 | 0 |
| q-4338e0419ce90e66 / резервное копирование | A | task → product | 1 | 1 |
| q-4c14e4b78da4a019 / autosoft normyvremeni | F | product → vendor | 1 | 1 |
| q-5cb3df0276b4e412 / rjl ,tpjgfcyjcnb: оштт-сдшуте lkz gjlrk.xtybz r afe «ukfdujc'rcgthnbpf» | L | product → vendor | 0 | 0 |
| q-620ad521df123d52 / virtualnaya laboratoriya obschey fiziki: termodinamika i molekulyarnaya fizika | T | product → unknown | 0 | 0 |
| q-637b72b69243a23a / поерационная система microsoft windows server standard | F | product → software_category | 1 | 1 |
| q-6608167fd131ae77 / operatsionnaya sistema microsoft windows server standard | F | product → software_category | 1 | 1 |
| q-6db2ad34fbb190fd / каспер | A | product → vendor | 1 | 1 |
| q-7433aa089b89b238 / microsoft windows 11 pro (professionalnaya) | F | product → software_category | 1 | 1 |
| q-7c2a02d1abb9074e / windows server | A | product → software_category | 0 | 1 |
| q-817b396c0580149b / дб «гранд-стройматериалы» | F | product → vendor | 0 | 1 |
| q-820cc58495be201b / зщыепкуы зкщ сукешашув (acn'r) | L | product → unknown | 0 | 0 |
| q-846413694275c41a / ысфв fh,fn | M | product → product | 0 | 0 |
| q-883c0915e7c7ed07 / крипто про | A | product → vendor | 1 | 1 |
| q-9ef4488faf05b706 / кибер бэкап | A | product → software_category | 1 | 1 |
| q-a3077dec46e50b12 / операционная система российского производства | G | task → unknown | 1 | 1 |
| q-a383671ece87ac59 / imcrosoft windows 11 pro (профессиональная) | F | product → software_category | 1 | 1 |
| q-b075d6e40ccc96f2 / фгещыщае yjhvsdhtvtyb | M | product → vendor | 0 | 0 |
| q-b7cda69caea34876 / ышлу. 'ktrnhjyysq rehc ljhj;yfz nt[ybrf: fdnjnjgkbdjpfghfdobr | L | product → unknown | 0 | 0 |
| q-b9a3452e548299ad / ghjuhfvvf rhbgnjghj сыз 5.0 | M | product → vendor | 1 | 1 |
| q-cb4ba6e61bda9610 / rd.web server security suite base price | F | product → vendor | 0 | 0 |
| q-cfa9f4cd56c6acf1 / МТС Линк | A | product → vendor | 1 | 1 |
| q-d33c8ed4d25c5434 / Акронис-Инфозащита | A | product → vendor | 1 | 1 |
| q-d7fa585e1441cec2 / jgthfwbjyyfz cbcntvf ьшскщыщае цштвщцы ыукмук ыефтвфкв | M | product → software_category | 1 | 1 |
| q-da0ef5dcf6c62181 / Webinar | A | product → vendor | 1 | 1 |
| q-e30908c39edd6815 / vnc kbyr щзешьгь 30 | M | product → vendor | 1 | 1 |
| q-e3bd8671e05c4366 / ПО для сервера | root-ID | software_category → software_category | 0 | 0 |
| q-e69fac8c12800259 / офис | root-ID | software_category → software_category | 0 | 0 |
| q-e7a57e6fee3aedb1 / scad arbat | S | product → product | 0 | 0 |
| q-e7bd6113b0f9bc1e / кибербэкап | A | product → software_category | 1 | 1 |
| q-f1bb4d5f4c275a8f / р7 офис | A | product → product | 0 | 1 |
| q-fbea65d031a5f243 / nt[yjcjan gd-,tpjgfcyjcnm lkz цштвщцы 3.ч | M | product → software_category | 0 | 0 |
| q-fd894732cb323d00 / Webinar.ru | A | product → vendor | 1 | 1 |
