# Measured search evaluation

Quality is deterministic for the recorded artifacts. Latency is measured separately.
Recall@4 is acceptable-target success@4; no-answer rows have no relevance score.

Catalogue: 12538 products / 136040 variants; scope: frozen full feed.

## v1

CSV SHA256: `c8f7c5f369a0f205c0f1249d47795555e2fd85c5c251f5383abcd9296884239c`; manifest SHA256: `fe2db0dffb5757d8ee39bdb4f2f6a9242c6c698b80f5206fe6a416a8e32ce7f3`; population: 635; freeze: verified.

### dev (466 queries)

| System | Observed | Hit@1 | Recall@4 | nDCG@10 | MRR | Empty | ≥4 | Intent |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| engine | 466/466 | 0.963043 | 0.967391 | 0.971705 | 0.964622 | 0.000000 | 1.000000 | 0.931330 |
| naive | 466/466 | 0.108696 | 0.113043 | 0.110979 | 0.110664 | 0.866953 | 0.019313 | unavailable |
| website | 0/466 | unavailable | unavailable | unavailable | unavailable | unavailable | unavailable | unavailable |

Per-metric denominators (metric order follows the table):

- engine: hit_at_1=460, recall_at_4=460, ndcg_at_10=457, mrr=460, empty_rate=466, four_card_rate=466, intent_accuracy=466
- naive: hit_at_1=460, recall_at_4=460, ndcg_at_10=457, mrr=460, empty_rate=466, four_card_rate=466, intent_accuracy=0
- website: hit_at_1=0, recall_at_4=0, ndcg_at_10=0, mrr=0, empty_rate=0, four_card_rate=0, intent_accuracy=0

Thresholds (engine, with eligible coverage):

- hit_at_1: 0.963043; target 0.8; passed=True; n=460; coverage=1.000000
- recall_at_4: 0.967391; target 0.9; passed=True; n=460; coverage=1.000000
- empty_rate: 0.000000; target 0; passed=True; n=466; coverage=1.000000
- four_card_rate: 1.000000; target 1; passed=True; n=466; coverage=1.000000
- intent_accuracy: 0.931330; target 0.9; passed=True; n=466; coverage=1.000000

Paired comparisons (engine minus baseline):

- naive: measured; n=466; ΔHit@1=0.854348; ΔRecall@4=0.854348
- website: blocked; n=0; ΔHit@1=unavailable; ΔRecall@4=unavailable

Superiority unsupported: need >=100 actual test snapshots and complete unique name mapping; unavailable records are excluded

Per-phenomenon engine quality (overlapping tags):

| Phenomenon | Queries | Quality n | Hit@1 | Recall@4 | Intent |
|---|---:|---:|---:|---:|---:|
| acceptance | 10 | 10 | 0.900000 | 0.900000 | 0.600000 |
| alias | 4 | 4 | 1.000000 | 1.000000 | 0.500000 |
| brand | 5 | 5 | 1.000000 | 1.000000 | 0.000000 |
| catalog | 264 | 264 | 1.000000 | 1.000000 | 1.000000 |
| category | 6 | 6 | 0.666667 | 0.666667 | 1.000000 |
| devices | 0 | 0 | unavailable | unavailable | unavailable |
| exact_name | 66 | 66 | 1.000000 | 1.000000 | 1.000000 |
| former_name | 5 | 5 | 1.000000 | 1.000000 | 0.400000 |
| generated | 161 | 161 | 0.925466 | 0.931677 | 0.888199 |
| intent | 6 | 6 | 0.500000 | 0.666667 | 0.833333 |
| layout | 66 | 66 | 0.893939 | 0.893939 | 0.848485 |
| license_type | 1 | 1 | 1.000000 | 1.000000 | 1.000000 |
| natural | 198 | 198 | 1.000000 | 1.000000 | 1.000000 |
| no_answer | 6 | 0 | unavailable | unavailable | 1.000000 |
| nonsense | 6 | 0 | unavailable | unavailable | 1.000000 |
| official | 8 | 8 | 1.000000 | 1.000000 | 0.875000 |
| seats | 1 | 1 | 1.000000 | 1.000000 | 1.000000 |
| slang | 3 | 3 | 0.666667 | 0.666667 | 0.333333 |
| stress | 13 | 13 | 0.923077 | 0.923077 | 0.846154 |
| task | 4 | 4 | 0.750000 | 0.750000 | 0.000000 |
| term | 1 | 1 | 1.000000 | 1.000000 | 1.000000 |
| translit | 31 | 31 | 0.903226 | 0.903226 | 0.838710 |
| typo | 66 | 66 | 0.969697 | 0.984848 | 0.954545 |
| users | 0 | 0 | unavailable | unavailable | unavailable |
| version | 2 | 2 | 1.000000 | 1.000000 | 1.000000 |
| year | 1 | 1 | 1.000000 | 1.000000 | 1.000000 |

Engine failures (full per-query evidence in metrics.json):

- `q-181088b4b1b68a8b` / `ьшскщыщае цштвщцы 11 зкщ (ghjatccbjyfkmyfz)`: intent_accuracy
- `q-1e5ef27f8a3d7b82` / `винда`: intent_accuracy
- `q-2196f88ccc48120b` / `sike. elektronnyy kurs dorozhnaya tekhnika: avtotoplivozapravschik`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-225c81f4a7d20a79` / `ноутбук для работы`: intent_accuracy
- `q-22e3b83d772f5d9c` / `tekhnosoft pv-bezopasnost dlya windows 3.x`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-2a682801fc6698ab` / `нужно хранить резервные копии на сетевом диске`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-2d2e273047f1a917` / `етхнософт пв-безопасность для windows 3.x`: intent_accuracy
- `q-31381925da0b6ea0` / `'ktrnhjyyst dbpbnrb lkz ,bpytcf ьнйксфквы`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-3f21779ea9907ddf` / `серверная лицензия`: hit_at_1, recall_at_4, mrr
- `q-4338e0419ce90e66` / `резервное копирование`: intent_accuracy
- `q-5cb3df0276b4e412` / `rjl ,tpjgfcyjcnb: оштт-сдшуте lkz gjlrk.xtybz r afe «ukfdujc'rcgthnbpf»`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-620ad521df123d52` / `virtualnaya laboratoriya obschey fiziki: termodinamika i molekulyarnaya fizika`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-6608167fd131ae77` / `operatsionnaya sistema microsoft windows server standard`: intent_accuracy
- `q-6db2ad34fbb190fd` / `каспер`: intent_accuracy
- `q-7433aa089b89b238` / `microsoft windows 11 pro (professionalnaya)`: intent_accuracy
- `q-7c2a02d1abb9074e` / `windows server`: hit_at_1, ndcg_at_10, mrr, intent_accuracy
- `q-817b396c0580149b` / `дб «гранд-стройматериалы»`: hit_at_1, ndcg_at_10, mrr, intent_accuracy
- `q-820cc58495be201b` / `зщыепкуы зкщ сукешашув (acn'r)`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-846413694275c41a` / `ысфв fh,fn`: hit_at_1, recall_at_4, ndcg_at_10, mrr
- `q-883c0915e7c7ed07` / `крипто про`: intent_accuracy
- `q-9ef4488faf05b706` / `кибер бэкап`: intent_accuracy
- `q-a3077dec46e50b12` / `операционная система российского производства`: ndcg_at_10, intent_accuracy
- `q-b075d6e40ccc96f2` / `фгещыщае yjhvsdhtvtyb`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-b7cda69caea34876` / `ышлу. 'ktrnhjyysq rehc ljhj;yfz nt[ybrf: fdnjnjgkbdjpfghfdobr`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-b9a3452e548299ad` / `ghjuhfvvf rhbgnjghj сыз 5.0`: intent_accuracy
- `q-cb4ba6e61bda9610` / `rd.web server security suite base price`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-cfa9f4cd56c6acf1` / `МТС Линк`: intent_accuracy
- `q-d33c8ed4d25c5434` / `Акронис-Инфозащита`: ndcg_at_10, intent_accuracy
- `q-d7fa585e1441cec2` / `jgthfwbjyyfz cbcntvf ьшскщыщае цштвщцы ыукмук ыефтвфкв`: intent_accuracy
- `q-da0ef5dcf6c62181` / `Webinar`: intent_accuracy
- `q-e30908c39edd6815` / `vnc kbyr щзешьгь 30`: intent_accuracy
- `q-e3bd8671e05c4366` / `ПО для сервера`: hit_at_1, recall_at_4, mrr
- `q-e69fac8c12800259` / `офис`: hit_at_1, recall_at_4, mrr
- `q-e7bd6113b0f9bc1e` / `кибербэкап`: intent_accuracy
- `q-fbea65d031a5f243` / `nt[yjcjan gd-,tpjgfcyjcnm lkz цштвщцы 3.ч`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-fd894732cb323d00` / `Webinar.ru`: intent_accuracy

### test (169 queries)

| System | Observed | Hit@1 | Recall@4 | nDCG@10 | MRR | Empty | ≥4 | Intent |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| engine | 169/169 | 0.976048 | 0.976048 | 0.970564 | 0.976796 | 0.000000 | 1.000000 | 0.970414 |
| naive | 169/169 | 0.119760 | 0.143713 | 0.136383 | 0.131936 | 0.852071 | 0.029586 | unavailable |
| website | 155/169 | 0.758170 | 0.941176 | 0.865528 | 0.844071 | 0.000000 | 0.400000 | unavailable |

Per-metric denominators (metric order follows the table):

- engine: hit_at_1=167, recall_at_4=167, ndcg_at_10=167, mrr=167, empty_rate=169, four_card_rate=169, intent_accuracy=169
- naive: hit_at_1=167, recall_at_4=167, ndcg_at_10=167, mrr=167, empty_rate=169, four_card_rate=169, intent_accuracy=0
- website: hit_at_1=153, recall_at_4=153, ndcg_at_10=153, mrr=153, empty_rate=155, four_card_rate=155, intent_accuracy=0

Thresholds (engine, with eligible coverage):

- hit_at_1: 0.976048; target 0.8; passed=True; n=167; coverage=1.000000
- recall_at_4: 0.976048; target 0.9; passed=True; n=167; coverage=1.000000
- empty_rate: 0.000000; target 0; passed=True; n=169; coverage=1.000000
- four_card_rate: 1.000000; target 1; passed=True; n=169; coverage=1.000000
- intent_accuracy: 0.970414; target 0.9; passed=True; n=169; coverage=1.000000

Paired comparisons (engine minus baseline):

- naive: measured; n=169; ΔHit@1=0.856287; ΔRecall@4=0.832335
- website: blocked; n=155; ΔHit@1=0.215686; ΔRecall@4=0.032680

Superiority unsupported: need >=100 actual test snapshots and complete unique name mapping; unavailable records are excluded

Per-phenomenon engine quality (overlapping tags):

| Phenomenon | Queries | Quality n | Hit@1 | Recall@4 | Intent |
|---|---:|---:|---:|---:|---:|
| acceptance | 4 | 4 | 1.000000 | 1.000000 | 1.000000 |
| alias | 0 | 0 | unavailable | unavailable | unavailable |
| catalog | 96 | 96 | 1.000000 | 1.000000 | 1.000000 |
| category | 5 | 5 | 0.800000 | 0.800000 | 0.800000 |
| devices | 0 | 0 | unavailable | unavailable | unavailable |
| exact_name | 24 | 24 | 1.000000 | 1.000000 | 1.000000 |
| former_name | 0 | 0 | unavailable | unavailable | unavailable |
| generated | 56 | 56 | 0.964286 | 0.964286 | 0.964286 |
| intent | 1 | 1 | 1.000000 | 1.000000 | 0.000000 |
| layout | 25 | 25 | 0.920000 | 0.920000 | 0.920000 |
| license_type | 1 | 1 | 1.000000 | 1.000000 | 1.000000 |
| natural | 72 | 72 | 1.000000 | 1.000000 | 1.000000 |
| no_answer | 2 | 0 | unavailable | unavailable | 1.000000 |
| nonsense | 2 | 0 | unavailable | unavailable | 1.000000 |
| official | 2 | 2 | 1.000000 | 1.000000 | 1.000000 |
| os | 1 | 1 | 1.000000 | 1.000000 | 1.000000 |
| seats | 1 | 1 | 1.000000 | 1.000000 | 1.000000 |
| slang | 1 | 1 | 1.000000 | 1.000000 | 1.000000 |
| stress | 5 | 5 | 1.000000 | 1.000000 | 1.000000 |
| task | 2 | 2 | 0.500000 | 0.500000 | 0.500000 |
| term | 0 | 0 | unavailable | unavailable | unavailable |
| translit | 10 | 10 | 1.000000 | 1.000000 | 1.000000 |
| typo | 24 | 24 | 1.000000 | 1.000000 | 1.000000 |
| users | 0 | 0 | unavailable | unavailable | unavailable |
| version | 0 | 0 | unavailable | unavailable | unavailable |
| year | 0 | 0 | unavailable | unavailable | unavailable |

Engine failures (full per-query evidence in metrics.json):

- `q-01050842144cba87` / `шерудзук dthcbz щзешьшяук lkz ,bpytcf`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-2bf23800406dc84b` / `защита компьютеров от вирусов`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-36dccae536f2db81` / `альт сервер`: intent_accuracy
- `q-73a4534289d12f74` / `точка доступа`: intent_accuracy
- `q-a0b65e2ed7e889f2` / `wifi роутер`: hit_at_1, recall_at_4, ndcg_at_10, mrr
- `q-b3f19cddd6856b3f` / `офис на 10 человек на линуксе`: ndcg_at_10
- `q-c2989fdc5ae95347` / `антивирус`: ndcg_at_10
- `q-cb780b2200f144c8` / `антивирь`: ndcg_at_10
- `q-f15fa52172e5de93` / `yfdbntk yfdbufnjh. dtkbrj,hbnfybz, jcnhjd v'y`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy

## challenge

CSV SHA256: `391108ea2ecbdb6d8c09268fd27f4dd5449c98bdb6bce58a28b9f6ed2866e9ac`; manifest SHA256: `3fb8ba97dc229872945756bd806faf708539657a2b0ec16e77944e0321ee3f5f`; population: 70; freeze: verified.

### test (70 queries)

| System | Observed | Hit@1 | Recall@4 | nDCG@10 | MRR | Empty | ≥4 | Intent |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| engine | 70/70 | 0.919355 | 0.919355 | 0.915570 | 0.919355 | 0.000000 | 1.000000 | 0.900000 |
| naive | 70/70 | 0.000000 | 0.000000 | 0.000000 | 0.000000 | 1.000000 | 0.000000 | unavailable |
| website | 0/70 | unavailable | unavailable | unavailable | unavailable | unavailable | unavailable | unavailable |

Per-metric denominators (metric order follows the table):

- engine: hit_at_1=62, recall_at_4=62, ndcg_at_10=62, mrr=62, empty_rate=70, four_card_rate=70, intent_accuracy=70
- naive: hit_at_1=62, recall_at_4=62, ndcg_at_10=62, mrr=62, empty_rate=70, four_card_rate=70, intent_accuracy=0
- website: hit_at_1=0, recall_at_4=0, ndcg_at_10=0, mrr=0, empty_rate=0, four_card_rate=0, intent_accuracy=0

Thresholds (engine, with eligible coverage):

- hit_at_1: 0.919355; target 0.8; passed=True; n=62; coverage=1.000000
- recall_at_4: 0.919355; target 0.9; passed=True; n=62; coverage=1.000000
- empty_rate: 0.000000; target 0; passed=True; n=70; coverage=1.000000
- four_card_rate: 1.000000; target 1; passed=True; n=70; coverage=1.000000
- intent_accuracy: 0.900000; target 0.9; passed=True; n=70; coverage=1.000000

Paired comparisons (engine minus baseline):

- naive: measured; n=70; ΔHit@1=0.919355; ΔRecall@4=0.919355
- website: blocked; n=0; ΔHit@1=unavailable; ΔRecall@4=unavailable

Superiority unsupported: need >=100 actual test snapshots and complete unique name mapping; unavailable records are excluded

Per-phenomenon engine quality (overlapping tags):

| Phenomenon | Queries | Quality n | Hit@1 | Recall@4 | Intent |
|---|---:|---:|---:|---:|---:|
| alias | 8 | 8 | 1.000000 | 1.000000 | 1.000000 |
| ambiguous | 8 | 0 | unavailable | unavailable | 0.875000 |
| brand | 8 | 8 | 0.375000 | 0.375000 | 0.250000 |
| devices | 8 | 8 | 1.000000 | 1.000000 | 1.000000 |
| former_name | 8 | 8 | 0.375000 | 0.375000 | 0.250000 |
| layout | 0 | 0 | unavailable | unavailable | unavailable |
| no_answer | 8 | 0 | unavailable | unavailable | 0.875000 |
| seats | 18 | 18 | 1.000000 | 1.000000 | 1.000000 |
| slang | 0 | 0 | unavailable | unavailable | unavailable |
| term | 10 | 10 | 1.000000 | 1.000000 | 1.000000 |
| translit | 0 | 0 | unavailable | unavailable | unavailable |
| typo | 0 | 0 | unavailable | unavailable | unavailable |
| users | 10 | 10 | 1.000000 | 1.000000 | 1.000000 |
| version | 8 | 8 | 1.000000 | 1.000000 | 1.000000 |
| year | 10 | 10 | 1.000000 | 1.000000 | 1.000000 |

Engine failures (full per-query evidence in metrics.json):

- `ch-11c8ad685fc0202a` / `решения Webinar`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `ch-18ae5d014557fc59` / `продукты Webinar Group`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `ch-5f50485ceaf5ef50` / `Office 2024 строго выпуск 2021 без замены года`: intent_accuracy
- `ch-9f621572e81eacb4` / `лицензии Webinar.ru`: ndcg_at_10, intent_accuracy
- `ch-dedd35b526a7da53` / `каталог Webinar Group`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `ch-e38d83263d9cfafe` / `платформа бывший Webinar.ru`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `ch-fc465572e6faaa25` / `Webinar после ребрендинга`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy

## Latency

perf_counter_ns; nearest-rank p95; startup excluded; initial calls separate; engine timings after quality evaluation; TestClient includes routing/JSON; initial calls may already be warm

Final first-use typing witness:634 distinct prefixes from the predeclared40-query docs/suggest-full-latency.md protocol, one real API-loaded full catalogue after vocabulary-only prewarm. Each query was absent from the resolution cache before its sole timed call. Wall p95=21.200ms, max30.978791ms,0/634>=50ms: AC-8/F5 budget passes for this workload. Startup27,432.104125ms is excluded and reported separately; full samples/hashes in final_evaluation.first_use_suggest. This is separate from evaluator repeated-query cache-hit timings.

Run2 repeated-query p95 engine_search1094.989625ms, engine_suggest0.396ms, route_search1014.311083ms, route_suggest1.543167ms; full second samples in final_evaluation.reproducibility.runs[1]. No blanket sub-second fast-path claim: engine search p95 exceeds1000ms in both runs, route search in run2 also exceeds1000ms. T-1631 performance work missed freeze. Shared8GB runner limits and sampled RSS caveats are in final_evaluation.shared_runner_policy.

{"platform": "macOS-26.3.1-arm64-arm-64bit-Mach-O", "processor": "arm", "python": "3.14.7 (main, Aug  5 2026, 10:29:49) [Clang 21.0.0 (clang-2100.1.1.101)]"}

- engine_search: measured; p95_ms=1094.000959; samples=100; initial_call_ms=1134.829042
- engine_suggest: measured; p95_ms=0.390917; samples=100; initial_call_ms=21881.275042
- route_search: measured; p95_ms=967.605125; samples=100; initial_call_ms=305.219916
- route_suggest: measured; p95_ms=1.550875; samples=100; initial_call_ms=1.781291

## Limitations

- Frozen query sets are curated/synthetic variants, not observed customer search logs.
- V1 raw intent labels are unchanged; label_audit.json documents MTS/Webinar inconsistencies.
- Challenge is frozen supplemental held-out evidence, never used here for tuning; not v1 headline.
- Product/group year relevance does not certify selected-SKU version/year/term/seat compliance. See the separate selected-SKU audit (T-1035).
- Missing website evidence is unavailable, never an empty or zero-quality observation. Unknown website names retain positions and count as nonmatches: conservative mapped quality.
- Explicit relevant:false fallback cards count for display cardinality, not retrieval quality.
- Final KEYLESS rules implementation: frozen main 1d213d3e405c764afcfa9a4e2f91bcb8a03a4ebe (2026-11-28 03:00 UTC). Two unchanged official evaluator runs have identical entire raw quality objects and digest 70624c71c3b63ad3041ccadd0d6681f6e4385da57ef3d7d55db76d1ceb1722f4. Publication adds only these explicit context/limitation notes to quality; original datasets, scores, definitions, artifacts and labels are unmodified. Raw digest and complete retained run hashes are in final_evaluation.reproducibility; the published quality digest also covers these notes.
- Independent full-source/index manifest docs/audits/catalogue-name-sample/expected.json SHA256 47a8928bddaf7c508e40d9876017f06834df2f5373c36c7469a5aa16004c8b90. Four ordinary files are owned and hash-verified both at data/t1155/full and durable /Users/mikemoiseev/Documents/Codex/2026-11-26/new-chat/outputs/hackathon-softline-smart-search-for-goods/data/t1155-freeze-1d213d3e. Feed SHA25627eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148;12538 families/136040 SKUs. Index metadata is historical build provenance, not a dependency on its expired source path. All four start/end input manifests are byte-identical; complete commands/logs/samples/terminal records were copied and re-read/hash-verified durably.
- Genuine website cohort:155 observed frozen-test requests,153 answerable and2 no-answer;14 HTTP302 exact-product redirects excluded, never empty/zero-quality evidence.541/565 rows uniquely name-mapped;24 unknown rows retain original positions. The original full HTML cache was restored and offline-finalized,155 full-response parser matches; capture dates2026-11-26, collector agent:A-1355, explicit authorization person:3210 despite recorded robots disallow. Capture/source/authorization hashes are in final_evaluation.website_source. No genuine empty page observed: qzxvplm123 and !!!??? each contained five real AI-assisted cards.
- Separate SAME observed155-query cohort (quality denominator153): engine Hit@1/Recall@4=149/153 each; naive7/153 and11/153; conservative site116/153 and144/153. Optimistic site bounds are119/153 and147/153, allowing every unknown row to be relevant at its retained rank.149 exceeds both bounds for this dated observed cohort only. Standard unchanged comparisons.website remains blocked because mapping is incomplete; this bounded comparison does not establish complete mapping, live-site quality, causal uplift or customer traffic.
- AC-9 minimum test targets and AC-14 Hit@1/Recall@4 >=0.95 pass:163/167 each. Test intent164/169. AC-15 challenge intent >=0.90 passes exactly63/70; challenge Hit@1/Recall@4=57/62. These corpora are separate. Per-query misses and all original thresholds remain visible; success@4 does not certify every displayed card or selected SKU.
- Unmerged at freeze: T-1682 base-licence selection and T-1631 top-candidate card construction/performance are NOT implemented. Actual public/search defaults: Kaspersky Small Office Security SKU503646 Cross-grade; Сканер-ВС SKU487069 update to version7; TeamViewer SKU272983 ServiceCamp. These are source-real offers but not proof of a new base licence. Existing narrower AnyDesk preference does not close these gaps.
- Full Windows Server Standard group:161664 has two SKUs235429/235430, both government-only, no commercial-eligible SKU. Frozen dev transliteration q-6608167fd131ae77 and layout q-d7fa585e1441cec2 retain Hit@1=1 with restricted source labels; broad windows server q-7c2a02d1abb9074e has Hit@1=0/Recall@4=1, Standard fourth behind eligible Essentials/Datacenter. Seven of eight frozen dev queries targeting this family hit at1; this is not eight commercial eligibility successes.
- Full-data public FTS controls retain first identities for Lenovo Thinkbook16/512, Acer Aspire8/512, InfortrendJBOD2U/25bay, HPEMSL1/8, Lahey/GNU and TP-LINK3G/LTE; office/OS choices retain both recognized halves, Kaspersky/qzxv explains the unknown half. New shared users13/devices17 conditions remain explicitly unknown where not source-proven. These26 controls are not full-catalogue parity or a broad audit; T1579 705-query fixture parity remains fixture-only.
- Unmet full-data controls: Acer Aspire8/512 also marks an Extensa and monitor relevant in top4; laptop slash numeric capacities have no extracted capacity constraints. Lenovo shows multiple URL-level variants of the same Thinkbook model. Astra Linux или неизвестная QZXOS77 loses the known identity and returns fallback; Kaspersky или Dr.Web для37пользователей still displays a Dr.Web37-user conflict as relevant; Office2024 commercial query also displays restricted home/education. Frozen rules do not establish zero unsuitable top4 products. Actual inputs, selected SKUs, constraints and outputs are retained in final_evaluation.integration_controls and durable complete payloads; no labels or rules were tuned.
- Historical evidence boundaries: normalization-profile.json predates integrated T-1183 and is not final pipeline provenance; older first-prefix~355ms and older suggest cache-hit-only timings are dated evidence. Final integrated pipeline and fresh first-use-prefix measurements are recorded separately under latency/final_evaluation. Later agent/provider work is outside this keyless freeze; no live LLM/network calls or recordings were made.

## Artifacts

- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/data/eval/label_audit.json`: SHA256 `e3ade437a85259d5d98079b1993486b6d8bcb9acd6509dca743d55628fbf0a5d`, 5076 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_profiles.yaml`: SHA256 `de313347b91337589d249bfd2d6ef4f7f5439255ae6027a89817a4c422e261bb`, 5857 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/baseline/00d35c3a3be8c108b7172e9f6e3979ab1e7353fe5ef0cee8280a8c268ce39469.json`: SHA256 `99353070c13c463bf580e06c57aad304362eac03b35e0299e941ad8038ad66b9`, 15953 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/baseline/02bc17362d9fa75448b17138df58c1ef13ea9e8ec033bed29942a5db0fe39c88.json`: SHA256 `21b52991bcd17c180e41e615255f133b59ee672b9e67e14dee0928510f1f2394`, 15856 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/baseline/059ca1985445ac4ce87ff4838260e32320fc9f1a250d6d7b7e76449d08ae8a3e.json`: SHA256 `f7d880ef14b30dfcf2634c9bf0a7240d03c1937596ea9485ee2fbf653eaa1ac5`, 15954 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/baseline/0d347756923600d15a1f2288765b1ecb438a22003ddfe6cc1a0d1d3395b58214.json`: SHA256 `0a41d528c4fd862f9388ee5704ce8000f836caacf494768cd2198db9b976f3ca`, 15883 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/baseline/15c4122ddbf3a9d4cf3d10806b89016fe39476a06bf4e3708252ab5b7de51090.json`: SHA256 `06c0474aae223fbb0375fcbcdd963ebe022df4f00b7a1c667242c8f9b45d381d`, 15975 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/baseline/182cee3af82d1f8b5f7a2b51ab80f7a8769c379112b9e921877052d28db51f87.json`: SHA256 `5c71e32471a4525e6084df826c8f880bca15a39d70df949813c8fe57dde26e91`, 16056 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/baseline/1c3287a123635f930d5c691dceb1b154101c4f82ecfe1bdf107021cf841d8ef8.json`: SHA256 `19ab6beee05d2b188e2d6a5f2354cac6ed0a90e6dc17e74ab6df7db0c8cb162b`, 15873 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/baseline/2e6d75d0bc5d8053879b19bb1ff9a0d46afddb5fc7b5e5eab8ba80f8f2299e0b.json`: SHA256 `9f9ab61f90a027a3cbda90dcb91028104d70713c2488defb976b5adece719d54`, 15706 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/baseline/364babee06113a09b98b72d37eb3700cd410e1e2f0674be1dcfdfb45c561a0d1.json`: SHA256 `b10b512f5cdf52b919e9e3412208352dfcce3cd4d562644341cf4ddf8e7be861`, 15861 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/baseline/427231b4f9c69bf978c7e003c7aaf70bbec66ad37ee0335f862459cdd392f805.json`: SHA256 `36a9224ec2a0d784a3250febe9f991c11252b298795f9ecbe2f5a7fde741bf8f`, 15921 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/baseline/450f3ee28b9ff5a385f30104e5d9d9004e05e992fa989c094ecaf4d155011445.json`: SHA256 `7fb845003574fe579e128be6f27bf2099f2f84b8dfe192e869e54938dbc2732f`, 15883 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/baseline/4ca8c3f9e369af092d7d1e09fab04f5ca25881cd4626cec32864913b118f4155.json`: SHA256 `c7151d9fd34d4c591ef36e853b5f564c4e2e1331d3716945f64d2ea49dddb357`, 16003 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/baseline/500ff107932d85bbf904fe03ccb75fb393475005d510d4848a62c6b05df2a060.json`: SHA256 `2de9501d3f1090cbe08cdb5c4b699a2a00e86a45c565a46912b41e85478268d6`, 15964 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/baseline/504d5bcb050bf321d0fdcc29834a7e54e7bb34d308677ba5da5127467ceb763f.json`: SHA256 `6dcf1b7f1fc9b7dc8763b76de25988b10f97d77ac2f47e27ba4908a723fd3cbd`, 15925 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/baseline/5244b5fcfa941296bf2bee2db67852d487f07e1d3a88162a743bfb2908aaa1a1.json`: SHA256 `fadf2eae9680ee72bad045760ab16c9bee027d9989ac9f33ab0d27cbaebd436b`, 15864 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/baseline/5a8811343a95731362406e1ed433921325ce0180a3a621c0a99289322f3f9214.json`: SHA256 `548df18e64c3e1076b17046c06e69b049420bf6eda5245c8370fa21a6274af11`, 15959 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/baseline/7303600548993cf500c74345b9703ead86c58d8f75493d353b5ac3a5471a784c.json`: SHA256 `d0bbe032a6a00c57e5c20d98344165f7c36239c0116c954d095bd5b202c00059`, 15945 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/baseline/759cb35c441c5d8e71a7ea6ca7d9a1429671e7c6ec4b8e1f955cbefcd8aa4dfa.json`: SHA256 `7bcd1ba4328cf3359023ec71d3ed040d8765e1330eb43b6056ecd3fb1992b661`, 15992 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/baseline/7ea320d91d6e6517afb31641abe3e4e549408243e49da1d34c7c1f8a971c5695.json`: SHA256 `4800f2c19622bf860da98b6547a4322db4821077e4530723645ddd11c1906fa1`, 15988 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/baseline/84d482bb1806e50804ac51d46b8fdb8ad3e752c944ea3e0c0c022ba101f6269d.json`: SHA256 `193a78eb76159cf3381763b1c0aaf261ea232f5821563f7190f6a1438bca5e41`, 15943 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/baseline/94f01825b3ec0d117fd84425e6d1864cfe5c7858dcc58984978ac137388ab1f1.json`: SHA256 `0617a7962e97a55c900153290097416c447fd17f9ea650a98333175824458c5a`, 16043 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/baseline/97ffa037b50b5c6233bc8e8de7f72c7b035e21f3e812538483f6066d85b390b0.json`: SHA256 `28f9190f3c9c00267f3c661b4026f8b8c848d5d5a301c39f374c57e50ec7cb34`, 16051 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/baseline/9cc064e11d079cfe657faa93a6f7de0633e884e8754dd520d52106bf4c7b2e12.json`: SHA256 `c0904ca392fdecfdf71f28664bb8c07919e44971a67595f8a3a996456923742b`, 15923 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/baseline/a3e0f72f882de6d59310d84e2992e6f24920e9d2aba25f48d1a97fc86c221fad.json`: SHA256 `3e73811cc55d3e3c0e5309681d71968bc63ddf81051787e02bacb5a85cb186b2`, 15967 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/baseline/aba8ea0d5d25f6ad9a000b9434e00780a772c031b218694d537683b45c6f65d5.json`: SHA256 `3b4d52800784a12cb797670bd0c23a3d4103fb90ec224d281c7aed83c9dfcf63`, 15953 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/baseline/df50e1edddbcbff6258f45c05d0fdfc566fc7b7c9902f8ad8a156d22d311d994.json`: SHA256 `1db294a106e7d4def80c7c0667b545c188ad4d902ed7f5875d84f5344cbc91d8`, 15936 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/baseline/eab96067dc9c2eca0a44a000fb215467c96936081e7962ef5fd2300574c742bb.json`: SHA256 `e562f0aaab865781597552e06cacf04028b6e0092937ce8fb83095b2b6a64c39`, 15915 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/baseline/f3e347bf08799c08f95a64c3096af4ec6ab05f04ea041e8f81fe353f4b71e97d.json`: SHA256 `b051e14244bdc8aeaf830c4ab20f7286dd2fdb6ea00bd0350a3f895cd20db0ef`, 16058 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/baseline/f642cef005c2e5fe2843fb9ba7a9fc39c9b367f08854bd4c56761e7aaee0b679.json`: SHA256 `40f2e39d8db925b0934be840256de40d0cf230cd4dc96eba56d3c60ea280803f`, 16034 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/baseline/fd3db1642f08677e1208ff4284ee023130c76253669c822c317adc0adef3dccc.json`: SHA256 `5f05ddb26e6044b3b15c5ef44e9d67fc331bd55921da9bac06f8a81c11503092`, 15913 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r1/018cd90bcd901b6c3b565ee4015c3a690850ba0e58b834cbf89010c7e9469eed.json`: SHA256 `17b18a1b76cd128840dbbc0815baecb8cc29934bb9ee7d183acc73ee2780e409`, 18970 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r1/06f2752e287c2f64276eaa75b73c4fec530043cb6023298fbd805a03e262c92e.json`: SHA256 `df41768200b57c7afe004879f5ad8470a41e60344ceff95c198809abf18286ec`, 19141 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r1/10228fbf273345980804a16e58c5e360ae5c3a744404a9a420c4adac4c7d2c10.json`: SHA256 `9fbe35791f88eadf3a48a1b2fa1bc53c1deb010114c9e6c239345e8f2b6779ce`, 19231 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r1/1167f141c908cbfa281ba29ca9065d5083dc296da76dad8ab4659413be552a94.json`: SHA256 `23fc59a6c62149ff3680ad1a406a6a523228f7c5af45c7df65c9e864f2f1618c`, 19284 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r1/2257d867ec19c232426bfb995a249cbf7ad5249fd5019d94a80dcd53e9b29e1e.json`: SHA256 `9a982fcd4a59826db119b972fe618e9ab24513c3dda611ba37a0d56347501099`, 19185 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r1/24f885fda81b2472e7c95d7a520feb271f5b9b5d1b3af9c33982a3b9c2f040a9.json`: SHA256 `ead0b98b5db852380728822df80cdf5cdaf2f3d7c11a48ad27cb99e14e810f16`, 19094 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r1/2ef33a560332d7203e1a31c4dff112ba2be867711a7ca3568a5a52a3d9add994.json`: SHA256 `4610a7ab519cdf987a0d4121492dd01b4e97b5cf3ce7b0d9185acff0d1b17e68`, 19211 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r1/30a9ede3ee67a7126e89d14cf8bedb6bf1a973e6306ac8f77fcd3f8266848c91.json`: SHA256 `8060acf5012dbf9d3b762e197c3295a03135a0d0c997bca0c1afc815027d624b`, 19280 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r1/322ae8f90a24e170c97aa3275bdd00ba6ba0f5e847c6c3635248f26ecb6243b9.json`: SHA256 `357d82aba28ed3693525827711418a76ea31045116c3fc3473b48c27612db3e7`, 19182 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r1/3573c299f8727ed18a7072de79ddab22a80e59afd24ca7570ac12cd0f6fb961c.json`: SHA256 `de6b503d30a221b21cc078a40fbfc352b45530b58ce23e88e3ad61b9ee98be54`, 19147 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r1/37c9a6b37f2eb3233f944489d04333c356341c6a23ec84727442f0cd4dd9fd7c.json`: SHA256 `768a3f90f442268885ca696b7b8d244efa834994ff5dab0594e0472391285081`, 19187 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r1/3b6ed7cc6e82aa36022b500d3402ad71d057b5ac2ddf128c85c7812d99f2ce40.json`: SHA256 `b1161adefd6478bbcfd36c8c44dace647c725538ee039cc8ccdde1c5edfcb3d7`, 19175 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r1/3ef6ee796d34305ce9041961b7ed8abe9f373d830579e2f4307e6d24329d7116.json`: SHA256 `1fd64d44f3450d568463d5776bfad54d4fcaaa7117a802b9cb9f8cfc9ac0da91`, 19165 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r1/432f7cf38c7db9fe37204b592a0fee32f5ce10e9da66863ebf71a9b0cc1e6832.json`: SHA256 `9b228f45c1bbba0b267bcdba3ad131c8ff60b5bf00f5567d724b8d21261a37a5`, 19086 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r1/4ba977741dd06019915f3d18f68c665ea473d1521e596d5f68761cc003796b09.json`: SHA256 `38ac25707fcb2fba1ffdf1edc4174cfdd55e1c327a84f33625a1fcbf900395d0`, 19115 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r1/539e400b00aa83d08c2be9f20aeaa5636fa0b687d7dee883652dd4a35a6ba042.json`: SHA256 `0445078845bbd878d22c6a61c173c5dbcb532b32c68d20d662609b25af6a3f46`, 19102 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r1/5a8531cc7f658881b9d853929eb964cab2dc2a0e6b9174c60a8c660ffa16cd03.json`: SHA256 `c3e6e8836259d791690432146a1a097368d816d3ae94dda51e76c5c477816fe3`, 19163 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r1/6950da45d206bd6cea9f20971954b3989b4a11515577d10c9f93f3a85521b2f2.json`: SHA256 `3857dbe4c5a5cda9683e198a1e39978ce43b60cf1c4b3b4b17104c848801b2d4`, 19254 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r1/69f1c04abfcb3f1036476719739ecfac509ce4acad7350e23690e5c66a4fc478.json`: SHA256 `e2c66d9edce6151ba95d24e1b8abe716da53fa856396b3893b68ca0e375e5821`, 19108 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r1/7e4992f6d03dda047affafea9e813507040248d30f75f86454c477ea42f07010.json`: SHA256 `0eb8ca7095299ac7f2c4948669b6ca514ecc7da0b26af5ac2078c0dcf986a03c`, 19167 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r1/9603c711e34bdd384e91b135629e15085054b5ed24df44b67ef7f4244a1af867.json`: SHA256 `f64eebf2e37aaa1d35a1967f9a6e5ed21c36cde3c4d0aa2ee6a5e23bbd7dd8ec`, 19253 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r1/a7228b72bffac9f7c9132dd6d2a6b940c822ae4303303e4dcddd99f19c8ed4f0.json`: SHA256 `1b4157157de399a6811601c1f2591fe1fd3c93519946a5e288252efeb603dcf2`, 19246 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r1/a85a9e79bea117963516b942eb940b09214089030a4b316e3de71255487bf26d.json`: SHA256 `4f3b228130d015bc02941c637bf36fe4bca9a1a4049bdb338a209cc0fcc39418`, 19145 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r1/a8e4d67643f59c92066d78e9c9d2246b88d6d5b8759ff9005d35295584876513.json`: SHA256 `721a4b3ab405d76bd092675c6a759f38bd7d6b8c625a632c362731f38f8a6524`, 19151 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r1/a94641e4c99e61122afc673ac1cf3ceb2b4df764a26bbffe3933328c2dde59d4.json`: SHA256 `6599f8a61bd33ae4f80c5f496f81c2ec2655faa875fb4557560d20c478a26a30`, 19060 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r1/b040e25d929a439eafc7e3c18a8472455e822e2d836061b09a15caaa84f1a207.json`: SHA256 `dc0605b140d2c5dce583e1801e2fb8379f17d47c196a1d9d49eb20d964b1cd27`, 19156 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r1/b5c133207b1c5794421ed81ba6989ca3efa694f5b9f015d64708d986cc2ce3a5.json`: SHA256 `9b60eb265c432de61164e205d9809c42558df062787cf9fd61b4da20c5e0e505`, 19124 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r1/c1b4c631a4d6d9bb3afc57ae5fb0df6a86905964f5e8c08dff095e96dce14c56.json`: SHA256 `5c371078ae22d98cd5147e95de0988aef4eeda37b649643b1dc1817330a14843`, 19217 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r1/c71c173f564c0f8428b146cc02e762077febc70a4f5ce1e510d64fe441d8feff.json`: SHA256 `033cd642cca49cd5d2137acd49f81eb6bcfda99fd9f10fc594b12e6bda230742`, 19149 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r1/da1e2c8b008c8b4b793f54f11bad684b7c7ae47d21cf75563a5f5934b183ee18.json`: SHA256 `fb82389357fb14a451a9ff67178c920acbcb4544f8b6d585fea12f2d0f1d23de`, 19176 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r1/e575977a92001619c5674d4850ed90d6beae145fcace980bb9feda7dd33f309c.json`: SHA256 `aacf7554c04198a47b663fd79bb56dee5611c44bc22b54053bd9bd3e784aa13e`, 19153 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r1/f19db0d83fbbc647c49963e869c8082ecec0992ca52e6ee96e8024e61dade53a.json`: SHA256 `b0cb08ea90cc2216fe29ad3e291682e7f66f0c351d150604978e65586e386a5b`, 19224 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r1/f1eb2c671577052ece0a51f8913802f9f8365b3ebf6d771d27940f42488f4283.json`: SHA256 `b87f3b80913fe462e3bdb172c153b494eb5bec6a03de5711b0ace5df1ef463b1`, 19261 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r1/f46907cb5adc406af1a1807d47feb9caf4ea6e9a0cc385561a3c78bbc0f8c321.json`: SHA256 `b8d01d8bc5c69249887e6eb2a1c125be7cfeeb93adb06683962c675b344ec488`, 19119 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r1/fc90b711234f861b3dce456a41a1dfd246e90a4f4c39d3b2ce542a44a12a10e4.json`: SHA256 `8be9477a070b84399c72e91b0db376f9077ac4ac443452dff79758226d8c3231`, 19172 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r1/fe8fdb98ce371d3e6cb930751d85127889912b1130de318ee98427236634b5d4.json`: SHA256 `d664be3d6913c64592214d68d19f49dacaf193fca38f928cdc1d8989f632a44f`, 18926 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r2/0a9fb1c506b0dd9b1da39a047ad62498106ec0e88742e1b1b576d428f348629e.json`: SHA256 `1a9a8d65f18957d85bc6fad85956229391850db27613aa1e6bb0e975145a6ed3`, 19555 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r2/0baafc50bc5326b29f2a5ba3d1fe62b362af7b87a18c1ce61aff06a82c8dda87.json`: SHA256 `4dc72a51207562ca24a79d212d50caad5113258ca759140509ca611fe08babca`, 19541 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r2/1d2be8f59b33541ac31ddd12ff471bc922b6e0fd45cbd70c1911dcb1caf1ea16.json`: SHA256 `c4790ff1cb4be8d1bf7953ede3f7a8f93268bcbe0a039d1fb62d9c176d1d74aa`, 19585 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r2/2487c41a8af0bde29bffb19ecdc750b5fd3082bdb4445c6e119fe76641dd46f2.json`: SHA256 `be7ee55025f37a2b80c6335b583d225bb3d93f6c268b61597aaddab4fcb6e5c1`, 19708 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r2/2cb6f86ad21f83dc62ca03339d3aa3390b173cb6629d1bcab51dac15ca6afd7a.json`: SHA256 `284f19f25ad4142f2148197c3184a96c76bf518efbcbb544703f6ad0e0dfbf3f`, 19727 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r2/2cc859aed9581b232618e88b5dc22d1177b8cf3c45867d2f7c29baee62d80698.json`: SHA256 `b7639e6517e53e44d1415557ebb3054f7d1e09075f93e6357e083f800f0f205e`, 19637 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r2/30d07d9e35e8df50e019dc6be80f71f1da428a93dedddc79bd34e55e11cd7185.json`: SHA256 `6c442961628c7038110a14967be0640fe128c82593a672b67191f084eafd77ca`, 19608 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r2/3b4a9aca735f95ede590108f24425bde2cb38762ab0d276668f005e68384b309.json`: SHA256 `9ad9160861ba46dc9e25aaf318862ade304d355e040b71a4ab04c9efd69ec92a`, 19691 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r2/3ec2e34dbb7572dcead627608276e925d831aaa8427620028a280f003a0e81a4.json`: SHA256 `5009f7b8205a60c90602c30e543bbd626f2e185aa46fb667780821339bb11563`, 19582 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r2/4432d1bc313f4be406fd742848deae07636e8a2e01f0c3c597be81e814bc8600.json`: SHA256 `cbb4e9c1e3718afa8beb0e1b7e6f0ef7e32b6f58211529f3d82801205ed679ed`, 19629 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r2/451cacf23489635d09d3e988b940c1cad3e803bfd0751c1819edf91b0b7e6a40.json`: SHA256 `142f375195a5f31c1a5bc68da68b335f4cae11dbf66871cb03640d7748c7a59d`, 19549 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r2/510f68344fe8c34dc9bcb5a1c1cca7694497cb55f8cb837d9c5694d0af0963d4.json`: SHA256 `b63ac3caba4cdb7683ab9575f84d920cc10404131fea5a3bf80250c9fc14b772`, 19711 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r2/746368d022c6bd1fc8cbf4422b6929e53a7908b73d828bebe6471fe1e1268aa7.json`: SHA256 `55790d269d14794da6cb6812e90d497dcf16cc9a53ebd36cc5cf6d7999a6e0e2`, 19632 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r2/755bc32ec29d6bfdce6fceda69c60bd47458b0d74b28b1ceb1daba4a0963ed6b.json`: SHA256 `d4f22b6ae9b0808349f0eb58a58d7ad24f9e7e8c80a6c3a57561f739c2047629`, 19644 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r2/7b54ca180b65efa29c48ef98580896e2ef45f5b0b13c8dff8b643a333d326958.json`: SHA256 `d8eeb22af3a040f60d25938924fa6221874e9520a1187690d72792b16d8d808c`, 19387 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r2/7cdacbc0851e5ed7b8417e4c08c6451190a7efce1dbb7b3fd2febdb55e229c64.json`: SHA256 `ace3d98de6ab077caa277c7ff766a30cc038c3bb4dfd2890ba1b0507d8273a81`, 19686 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r2/814f4242932bef21bd652f2cc6321e5281eb9e75a100571bf65c7610a7e98e57.json`: SHA256 `aaa54160adfab450fc67c6ada77c2015e96ef73d7fe5f09b52d3926812aa2b4f`, 19574 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r2/8611080378be9d9e60a574c7b8e57e342b81c24f45d6a87b1cf3e17eccf10b1d.json`: SHA256 `99ba90e147e371b2312e4c69052cdcb9c0994ea579dd52b681c234189b964b66`, 19580 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r2/8c8dab6a313ae15c4170feaaca804b4255b3864da2f775b5ffafd6c92a4013ca.json`: SHA256 `c748a8a4eb11da9d4e357950d931750305cc84d833f80d8ee4d3ea87e1eefd73`, 19692 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r2/90e3a7482755d662ae4294b0cd3a61ff36c6de66ad48871f7c2d7e6a4dd075e6.json`: SHA256 `bb7a51cf25ff647942673214efb766106228e44642b71915bb678c9d1b99f94b`, 19618 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r2/a0fb7719796e53a49ef4321518a7c13aa2693762327a0c257ad490c56ca0ffb9.json`: SHA256 `b3fd9faab3bc643ddc8df8d40d038a45dea0aa5f0f4083ecefe9d6620ad873e1`, 19578 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r2/b40bb5959f99a5c6e46b567c2f7fe6748da99aee32452ab9e9239a281c37b9e4.json`: SHA256 `9ed5ae75fc77c0fbb361335c5e5c5a99dd0b835d7f47b879ee50684228e9643e`, 19673 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r2/b6edc5a9bda2e1f12eb4d7e4ffac939808859e79a7b3f744fcba2a7890427987.json`: SHA256 `c3b237f754878234500593da60dd312ae6fbaa5b7c38aced145ecfd777700463`, 19522 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r2/b8a956ae905c78ff7fe0c58f366425765ba0a731181ef4ae1e1d4d79881877b9.json`: SHA256 `1269a7fcf804ba366b9529a51556b936af4215657d2f7b7c8f3d6700e4c6f37f`, 19569 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r2/b9650e1fe0b1f1f00e3f1f119cdd12062c37f67170eb6ee4ecda96d75be1ecdf.json`: SHA256 `5153e152d85298942764d3e451e6315400a55bf488306750b03f92ed171b38d8`, 19740 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r2/baebf4d899ba009263c60bffbe3b5099f21f9cd4f287fbe63fda75722d3d2d19.json`: SHA256 `18c5d71f246cccbd4c604e72c7b9bd34f2e482f0fd19bf622dc585fac6b1a053`, 19611 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r2/ccbb89cc80f9cd370a195db0f8d316e993904ed5616c1106a9c2da0b38299071.json`: SHA256 `528db663083fdd5467533d7d257baf778b192ae5e1ac7c4b241fc651f6c4dde6`, 19432 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r2/ceecb96d1fa3212f02bc192f606bfddc7ffb899e1f16086da4a28ef2b555e60e.json`: SHA256 `ee48df9289fe90ea49fb7afd859951c252b1c63683f3030c57e19ac6dd2c2179`, 19564 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r2/d0c71f91953efa1202260d8f0dc920d21b95c4dfb86f705442b9018d37aba57a.json`: SHA256 `1d4a9518afc4ed992b57a5ee91b4127587350d5ac2d03e95642d2088d6d4f75c`, 19714 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r2/d0dcf77c8530a88f77040cf581f7ed758ae54a80e83410384508b0a5984ea83f.json`: SHA256 `c2ca11f5e1204b641a03d71fe0da546b6ab5757e99100eda44b097d3d73f96c4`, 19701 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r2/d6abd60741295b3f59120fcb59abac2e2352cfd1322e209a3cbb31d5247aa20a.json`: SHA256 `836b63f4a935954a426719d2b8c400b43bcab0000053e14f9932de55ce025d80`, 19684 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r2/d9656db4db7fc59371cb5d308059042f86d84b1b59ff98e8a1966aa904ce08c8.json`: SHA256 `170cfe8eaa5a37c960370dbda3ba0cd23b89945ddb1ecc55aecd1cb173503b56`, 19674 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r2/e241686ec71318a992d17c640d9a0d2d51d7bcefffe10e7396f949a9934e6d6a.json`: SHA256 `2e6e3c25606544d37c16cc8b5facd9e712398c0acf01f7f81564d91fc32b8bc5`, 19617 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r2/e546cd713e6586d28c8996fad205b370086953068c88e225a29c3bbb8ef40b45.json`: SHA256 `b8cea944b9b3a3b4ac73daf9086f8d885a6232efc312629263f61293d80b791a`, 19586 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r2/fdd0e442b6b5f195c274f4a52e9df367dbfbdef6eb5db7e5b649334a02287a53.json`: SHA256 `bdec4f3539333519bf2a0c64e4172c9ffe7c071f924737caeed8a9bf6227c35c`, 19659 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r2/ff724c6dd98fefeec27193d6ae1ea2da0bed2fa7966fe66bc217ddaf292e9652.json`: SHA256 `70a7316c1e74da1fe1b1ee2fc1875345db4a1958673b0f6637b4c441d00978d9`, 19616 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r3/089e24beeb94094306ab2a9d638a112b887f2e7787c8e353db26c41f0060130e.json`: SHA256 `10d8bd872b8867a37f7625f285cff6e2194a603ff9d091c90220b21ece6baf45`, 19535 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r3/0e11653f9858ec978a096092f9adc07dbed224ab77cc5710042f5031d54496da.json`: SHA256 `1ed29f79e65332a153fc9ba7166762fb2b322723cbf74221cf704d8e5c99f5fc`, 19441 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r3/116895a23a3413a066f80ab71348075f0e4e383407326b04c2d0e3a09c614af0.json`: SHA256 `cc05da6b2fe09d533e5e99fa4268f129a00e170939a00e6ac73fc9aaee9e0bfe`, 19560 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r3/11f19413d6c07bbce555b1e973ed4c9e5c8500a5fc8765e2811e838ace12223a.json`: SHA256 `90473f4b1d46446fa9a643dd21443a6e04e68f0d933f1b79d8f992b4d721a485`, 19332 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r3/1fb6909f8d9742b3115511ad9ca63d3dd695755eea5055bcf613b74b8e9ca1c3.json`: SHA256 `6658711c5ac28d3c6016a807de943de32e824dc9d9f078af64d2c6ea019e281a`, 19456 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r3/22bde6dfc7de20ac2716201f15369a216cad1c851e753e5b6838312dd251882e.json`: SHA256 `85747688e8cf63e68b7e4e48f4740c153bd3404cdd457aaecfc07d1a65f076b7`, 19615 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r3/2aa77bde4f08511b731b3ca908cded29308abde14d53491ebbe6e06f676406db.json`: SHA256 `bc3c74217f49163e08c10c88f4bfde7635318f44e60b4eeba15ad53df973faee`, 19522 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r3/2bda152f8b28e585eafebed42061427ca879729da9e9b3ec80090e68574b6539.json`: SHA256 `0ffba87d511a99ac7129fb538e9b77cdb31baa6a4aa1853c207bc0b491ecc013`, 19452 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r3/31512033fa2390eea616576dabe6d1f6e682d7d4539ee5580cce148130958afa.json`: SHA256 `6840c32a80e567079de9338020d87de09ca5e390c81cf549da19d4acccc59d19`, 19536 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r3/4048df64ead80f954329c17e5973b57a96708119f0da2b83f00d31c4d3fc325c.json`: SHA256 `a9a71c394b4ba27c840bb7de106f985897d5cc07e64f03f0c2b49602542e5d20`, 19422 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r3/407bc5ef51182fa44abe58f6460a23484a2c1fd5d51bc93d0cc663b7fe0f385a.json`: SHA256 `c3db9d7e285ed6e42290e3881bd9cae4499f1adbd5b857a02e393285c7bf967d`, 19454 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r3/41ddf9eb9ebdf8ef7363159d8f3433672cf2cd280124a9fe7b7a581fc53916c4.json`: SHA256 `9589c3d3238b3415ac440be3d9c2a43918ddc9a2c247a2bdb8dc7c7e14e7932f`, 19287 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r3/50847fa5b527981af847828bf932229f62cfb0803ffda70849b91036b85a4d2a.json`: SHA256 `fc1674d86675d132924c73661bf8a1a97b8bc7e5662b6df19c43b2222eb52405`, 19544 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r3/8026bcc1242fbeafb88515c5073b980eec30bc3839f6700bcec54dfbbf92e073.json`: SHA256 `d8af63d075988529614e63080d47522fab2b75b436645043630e8ff949382558`, 19532 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r3/81d2d715fff85d7503c06f567f69116422b76e21c2846ec490bccfa75af10464.json`: SHA256 `abc7879be8fe7c1192b89aa57dd45fee2192506fb602b6b769bc1ebf0abc0386`, 19593 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r3/84e42d1ce13aa4021aff5e7e790e1f5ff2f3b8c3acf6afd65e7bef4d8a8d48a2.json`: SHA256 `ea2ec3d02b61e3d59b0842eeb6392d6fd02425a79dad682dbac07764e71f6185`, 19585 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r3/8b907408cd92ad558eea7c02eb8650aee9faaedefd8a3d652e2c0dba3de69da4.json`: SHA256 `f6fdecee61dad01151433c4642dcc2ca8b25abd317838239deefc6fe223ff750`, 19614 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r3/99fe15ba4646f3a35c7cfd2afb290ae1901889323f62b0322a629ea4f642732a.json`: SHA256 `6619c0d19499fd6ef3d17b72cfe2aff770369f77309e4ae00381878038bdb4af`, 19496 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r3/a36bed9f9b9e2c4ae7e5468d8be8a1c22cd7c422cce11e7293a0ea30f0dd3b63.json`: SHA256 `b91330d31c24cfc15263718022cc45111703f65e449f46df5acfae6f926efa71`, 19529 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r3/ac9e0e2b3384fc65ffe32268dc5f18aedc969fcac936d15275864937e4c3d5ac.json`: SHA256 `6afa02f2edc77c5ca4d12427607d39270fed191145d49cb81ee125459849835b`, 19501 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r3/af1194824208abfa64167f0bc4c1b6cbcf6d900c70aec42f89a26808cc000651.json`: SHA256 `09f97a1c045d642e2c72c1b9989cfefcfde3f4181f6c7d2d755d72c54ecba3b0`, 19528 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r3/b05af54c435426745e5ada0da3e3d4189fba2ca20405d5ca56cb1e0fa6e63725.json`: SHA256 `caf430ab15f34518142cfdf0b111ebfc863cf1396cf55b5dfdef5fe888a7d10e`, 19604 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r3/b0af431e66e3c480a45355585b3ec87a64a01489e89b2890e8f8fc1a059ad4b9.json`: SHA256 `fe6e47d916c7bd3999f594f5a3d5da918b4260403a52c0be4d725f5e04e0b93d`, 19642 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r3/b2a5e2013d22f3822b40b8e45a7a3ccd23c78dd5b657257f5ee6f88b38cc723a.json`: SHA256 `7a8c7e405bf02ab1ac35a3d5811fafa787d8d18d26df34ed47ab2698d5bc851a`, 19607 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r3/b5758ee04a709584977411cd4f92a07d50346a3f67c2bf50b5c8ad85cf9c3274.json`: SHA256 `d7f216336b6b3e408f0be31e26b8c24345ca663d712ae755cfb1fa9825da3d61`, 19480 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r3/bac1cfd60d564cb8b67b76e4cfbbf976385da8929c2a9ac8aabfae52fa2c2f31.json`: SHA256 `77efc74e3f57ceeb575ab61ece0cddd6d8d584e290aa4659f3cea4229bac95b9`, 19548 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r3/d25656f6fd426d87477cf7331d6b1c2784ddf2095c7eb43be30107bb10fde396.json`: SHA256 `e838da446176c699dcf896da2a3c41bbc3a0ba4e9006f34538419afa0d4514f5`, 19450 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r3/d472cfb8b445779c641d3e7c15262dcc452f2e4fa3e546a3a7cfde63c38e602a.json`: SHA256 `0cf58c28081cb6faad6222903b539b022165cae38c96031d3c93bad310794819`, 19433 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r3/d8c8ffcaa6f4219c6c375eea98249d72a0eba433d4eae42941e0deaded6806fb.json`: SHA256 `e5e8938dc5a9135ed20293fced06b819106415f9040606638b911a3db0ef5eb7`, 19464 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r3/d96a7d5cbaac7c8ba927a7a617a76f2bfb3dccc537506293a7c9aa5e4ee5a46e.json`: SHA256 `aa8dc4f0442f26903102f7fbf1baf9d88340ab3faa545b400c7beb6d571cde74`, 19478 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r3/e13006df5ea75883844a4291988b56b83123519e19f9a820db9dcc1dd36999b4.json`: SHA256 `e86302ba8b5fe1bca6f1b4975400fe05c414c9abe9057a9556179c2bef43bcfe`, 19625 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r3/e273d086a6864406c959bd6f365ba93de965c2e9b1ccb78ab2632b32d074b128.json`: SHA256 `834589c9498c93d6b473b06849a9f19fd8c4e5525774c4360cd662626c4cfe75`, 19623 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r3/e8a43cf5cb14819e7b426aa0c69b1e91bd5cc8e657a909fd1970630a01911fb3.json`: SHA256 `b9a2c2150cf470bcf91a9871d17e6ad50d3c0a77f8efa5364700f05d4c94c44e`, 19507 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r3/ecb8ee58456ba03b9a5c39c31b3ced6e3147687b5ce146b9f599b24709a8562e.json`: SHA256 `13de68f1a516abcda7d457636147e6b881fcd7e3d7b7f13271a58f8a67ec03eb`, 19486 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r3/f2d1c03e295fb04e836fab67a251d1705d0cea662063dd4913c6073f00a7f947.json`: SHA256 `c26c48f5b9085e2882005d959876d713314e3c43ea05aecb25772d2c0962b6f4`, 19496 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_replay/parse_dev/r3/f5bbcc965febcdf1f2405185d13fbcb0eeae98b19b049379112a1a4709916a41.json`: SHA256 `f9b9a574c253ad4dcf7147c142eea0c9c18b72028a30485b47651a4164a9c8e2`, 19531 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_vendor_aliases.yaml`: SHA256 `3378195eef3ea1227a8fcadf018904f27f058f269a6b99f59c775651dfc41754`, 1590 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/agent_vocabulary.json`: SHA256 `0c62ac7ad6f02c152cec1289f30594451bbbb3dae4f8bcc8a8ce97c01fd194ee`, 378712 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/aliases.yaml`: SHA256 `9ccb3701532c0864ff9ec465b3b7dcc0a46d486f950a27012579b3e8ba11dfbf`, 24798 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/bundle_templates.yaml`: SHA256 `6fef8992ac540db3aa886b96781ac91a82a097f857e7b174aea0a40c205a811e`, 9791 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/intents.yaml`: SHA256 `5e7a60f4054fc12c4d7ec2beed50461d4754c752a82a450da15b9df4e52df452`, 24049 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/prices.json`: SHA256 `37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570`, 3 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/promos.json`: SHA256 `37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570`, 3 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/knowledge/relations.yaml`: SHA256 `470745eaa3bd94439ae566027aa0950e7a5b85cf423f587140c1c26828c715d3`, 18131 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/pyproject.toml`: SHA256 `3026da7696782ef5abb065859c18d8e06a87349cfa253446dc50457bf4d64f4f`, 773 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/__init__.py`: SHA256 `792c044530a91f1c245b21a64e2ca7dc0426507a91bd6ec0f7002e55d4a55be4`, 431 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/agent_vocabulary.py`: SHA256 `e8c0ad2e9f0a991ad1773a091147afd42f1b11712d8e64b2199258f82a9a71ca`, 16563 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/alternative_family.py`: SHA256 `19f441749d6bb7d8740841cd2a9ac2f82ec25a01966c56dd5b17e6142956ed9d`, 5059 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/analytics.py`: SHA256 `329c2bc5500783225c8c34e9dc8cf7dfd5c0004a108c09d4a5d42acdb55a202a`, 41854 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/api.py`: SHA256 `79df190f97556b6af6561d681c163806932328377290eff6460e59612fb86fd2`, 20614 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/audit_reachability.py`: SHA256 `fea4973c088fc41bc84d599958eaa3d251f5ac19872095521abec744a96b4f12`, 14839 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/badges.py`: SHA256 `e541089dd0ca42094e15d970958f4bb0d0b481c778b873d3bbdd06c7a1480a02`, 18680 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/baseline.py`: SHA256 `4ec7738d3c0edd0266159c53ea11a55db06315846ab2e581128efcea0e50cdbb`, 19223 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/baseline_cache.py`: SHA256 `4ea1dcf9783f673f2a56973a6f8b4ac852d315095f05e8b49c989f9150bdceeb`, 6725 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/bench.py`: SHA256 `a1e0b8b3aa0a815c4e072780a0c3e128b34a29c22ac08e6cfb45c39bc6b8b5b6`, 7705 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/build.py`: SHA256 `06573ed86afe354adb90456fd5de184a9c2da7ce9fb17726823ec240c89aa626`, 9794 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/buyer_eligibility.py`: SHA256 `64ecab7439efa77dd1e802fd0ed0b1e7b017f8ae95d829ee0307bf056e6ec798`, 15731 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/capacity_evidence.py`: SHA256 `934e49fe93adf3cfe289edb39943663cb989653edaa724758995d6f1eac7508d`, 12176 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/catalog_audit.py`: SHA256 `76fb08ab95ef251ce9ba72d0cdf450b43e8d8ab645be6277b0c32f5466c420ab`, 15657 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/catalogue_prices.py`: SHA256 `cfd3aca8ebe98b4d106b0b0960d5d95b75549426b472fcb82f7c6b5ec167a46c`, 3884 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/catalogue_scope.py`: SHA256 `f363e2dd73d68ad7545f0c1c6d3dcaee3dba9b179bc8007e23410f4c916698db`, 4828 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/catalogue_stock.py`: SHA256 `ac838327a99d27d1358533961a3651faa3b13bd7da4b1f9cc79458a41f4dddf8`, 1265 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/compare_reports.py`: SHA256 `3aa701110bf293837a6a973dbb20ba6f16f3fca3e8fd504d11728119def09947`, 15260 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/compound_terms.py`: SHA256 `b34eb821f50f4ed19fd85fd0c5f3188bff1af0a1ad92054d0df9dc590b8396f6`, 6399 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/context.py`: SHA256 `8d7d5639852ccba4b81a2083dec678c5121bc07995a3f2f7702cd876d8dd92fc`, 7307 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/demo.py`: SHA256 `ae334d90ca5aea6b1dc241f4cc53d1a68db34030738552c5c3cb673c7d7346fd`, 3306 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/edition_evidence.py`: SHA256 `96af803980430fa8716039f8fbc97f03422f9727e3032e57cf67c2aa5a4fbebf`, 5351 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/effect.py`: SHA256 `f48db27c764cac60f069e60d485e11fb35afdcf5df4257bf2d207bfc98cf64d1`, 9785 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/eval.py`: SHA256 `d0336af9497f6ebd5e0bcd1b535a0ef6e08fb3334da1159cb06c7fac5afb5524`, 24192 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/event_analytics.py`: SHA256 `fceb29768a0b8d657ffd24feb85021101fcb6dc83d1ce88ee126fc0c3248be01`, 12879 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/events.py`: SHA256 `c4578c305293ace186a820a016369f92a533a5083158b73bb7948614df3140c9`, 9686 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/exact_sku.py`: SHA256 `d4c0460493641c3d56b46ab204c60230ad51d5cde8b3226be6219d26cc54b277`, 2092 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/explore_knowledge.py`: SHA256 `e44cbd08cdbe2fbc9b8aea0f90f47c30e9bcaa8b26b24adff216190c88a9a775`, 9903 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/export_session.py`: SHA256 `00878c2c15804d63754239e2a25ba4f4548ce1196271418469c3ae22bfab08a2`, 17564 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/families.py`: SHA256 `143c9801940656017a649defafef46b4136bdb15791d35c18c34483373160cdc`, 5423 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/feed.py`: SHA256 `3a4614cd82378ccd35745f053179513bed5cb9c22976c8c4ad39a5396dcbf52c`, 9356 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/heap.py`: SHA256 `8eff23bd98dc80a575d888e25e45692c49825e128ad6facbe77172180a497d54`, 7353 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/identity_candidates.py`: SHA256 `d603871d50a5cb74f8a5cb4f876ea08fbfaffc675cdf3341d69d2963b396c08a`, 9861 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/inspect_product.py`: SHA256 `1cd5e7d43c2ab429fa66e72a260ffac626352670bce784afe403e2aa52a354a5`, 10477 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/knowledge.py`: SHA256 `98182b1e838fd39218adf0818aebf86159af259fae8686f33d859be1c0ba04f7`, 4336 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/license_polarity.py`: SHA256 `e0ee0616a87ec96bd78d9138abdfa471bb081ab5f161a93c52ff89790ab32293`, 8248 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/metrics.py`: SHA256 `ab6b0ff3a6dd7df1f8c1084e3beb87137a4ca6c07db598ae1e5dec6d5eb63fcb`, 13788 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/models.py`: SHA256 `5798d08f6c338913c052bc1b4207921ac4bcce36a3dba8df39700c1839665aba`, 3882 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/monetary_json.py`: SHA256 `7f5fa9160d45aa13fef2da9dd649e0c60c75598c46df49f23e77afe652d28cc1`, 2523 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/normalize.py`: SHA256 `27b740cd84fce88af54eb72a23f1e286370df94c41d2f9f02d76c2aa77b9be48`, 3534 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/operating_cost.py`: SHA256 `95a608fbf83332703cc1b256fa88365d4df80a316cc11fe3c8691871611ed4fc`, 8419 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/platform_evidence.py`: SHA256 `96d99f005a2d6cec7758c9d95efbfd844df96ff47b136eeadec06002c535b299`, 11931 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/price_labels.py`: SHA256 `d68783949bac5814c4d42d40551a62d7fe05074e63e390acdd1a5a75b1340c58`, 296 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/rank.py`: SHA256 `2168ed739e9de64c0062ed1ecade460652a9a95ea3c5dc2945f88ec368a0a045`, 49787 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/recommend.py`: SHA256 `a3b814230cc4576f63e672ce193a7976fb0d7261f63a91ea0359b7445839a34f`, 18305 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/replay_name_sample.py`: SHA256 `168aec36642abb1cb9f240bbca042ed153f66dc65e361f3dc89473dfee21b57e`, 9750 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/router_scope.py`: SHA256 `7e5752567a0c573e0fab38dc6eb81637b7aa4df3c69e1a96e5b5a9af22f17627`, 8959 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/suggest.py`: SHA256 `9c15d93cde4fa0a23ae5c4535ef66f694b861ee947123e87e8b1eb4ed7c0fd37`, 29383 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/understand.py`: SHA256 `bdfede9d6b77a3bd3aadac478d68d9ece5031960480e1dde474d2681a35c7f59`, 101912 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/src/search/validate_feed.py`: SHA256 `d002d66678eef6a18474a7dba1da462d3115ea298d7f549228a93272da027d9c`, 779 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1155-e2-a1/uv.lock`: SHA256 `a9bd4a553be1df36d4ad653250cf5d87d1643a398af0a20c17bd6ddbbb06bea0`, 138705 bytes
- `data/t1155/full/feed.xml`: SHA256 `27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148`, 291988701 bytes
- `data/t1155/full/index/products.json`: SHA256 `f59dc02ce25f843b2b735a3ab2ff0526926881ad0d3c98549cce9da64d21f4ab`, 417135612 bytes
- `data/t1155/full/index/search.sqlite3`: SHA256 `68f6deaae6e917a30c1e9ddffeb55a0606e08544b29d4f10b3d57925c89b04c6`, 7483392 bytes

## Reproduce

```sh
uv run python -m search.eval --split all --index data/t1155/full/index --feed data/t1155/full/feed.xml --baseline-cache data/baseline/authorized-A1355/authorized-imported --latency-samples 100 --json-output data/t1155/evidence/run1.json --output data/t1155/evidence/run1.md
```

Repeat `--baseline-cache PATH` to consume capture and genuine manual-import roots.
No website acquisition is performed. Do not tune against test or challenge.
