# Measured search evaluation

Quality is deterministic for the recorded artifacts. Latency is measured separately.
Recall@4 is acceptable-target success@4; no-answer rows have no relevance score.

Catalogue: 12538 products / 136040 variants; scope: frozen full feed.

## v1

CSV SHA256: `c8f7c5f369a0f205c0f1249d47795555e2fd85c5c251f5383abcd9296884239c`; manifest SHA256: `fe2db0dffb5757d8ee39bdb4f2f6a9242c6c698b80f5206fe6a416a8e32ce7f3`; population: 635; freeze: verified.

### dev (466 queries)

| System | Observed | Hit@1 | Recall@4 | nDCG@10 | MRR | Empty | ≥4 | Intent |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| engine | 466/466 | 0.954348 | 0.965217 | 0.965539 | 0.959369 | 0.000000 | 1.000000 | 0.924893 |
| naive | 466/466 | 0.108696 | 0.113043 | 0.110979 | 0.110664 | 0.866953 | 0.019313 | unavailable |
| website | 0/466 | unavailable | unavailable | unavailable | unavailable | unavailable | unavailable | unavailable |

Per-metric denominators (metric order follows the table):

- engine: hit_at_1=460, recall_at_4=460, ndcg_at_10=457, mrr=460, empty_rate=466, four_card_rate=466, intent_accuracy=466
- naive: hit_at_1=460, recall_at_4=460, ndcg_at_10=457, mrr=460, empty_rate=466, four_card_rate=466, intent_accuracy=0
- website: hit_at_1=0, recall_at_4=0, ndcg_at_10=0, mrr=0, empty_rate=0, four_card_rate=0, intent_accuracy=0

Thresholds (engine, with eligible coverage):

- hit_at_1: 0.954348; target 0.8; passed=True; n=460; coverage=1.000000
- recall_at_4: 0.965217; target 0.9; passed=True; n=460; coverage=1.000000
- empty_rate: 0.000000; target 0; passed=True; n=466; coverage=1.000000
- four_card_rate: 1.000000; target 1; passed=True; n=466; coverage=1.000000
- intent_accuracy: 0.924893; target 0.9; passed=True; n=466; coverage=1.000000

Paired comparisons (engine minus baseline):

- naive: measured; n=466; ΔHit@1=0.845652; ΔRecall@4=0.852174
- website: blocked; n=0; ΔHit@1=unavailable; ΔRecall@4=unavailable

Superiority unsupported: need >=100 actual test snapshots and complete unique name mapping; unavailable records are excluded

Per-phenomenon engine quality (overlapping tags):

| Phenomenon | Queries | Quality n | Hit@1 | Recall@4 | Intent |
|---|---:|---:|---:|---:|---:|
| acceptance | 10 | 10 | 0.800000 | 0.900000 | 0.600000 |
| alias | 4 | 4 | 0.750000 | 1.000000 | 0.500000 |
| brand | 5 | 5 | 1.000000 | 1.000000 | 0.000000 |
| catalog | 264 | 264 | 1.000000 | 1.000000 | 1.000000 |
| category | 6 | 6 | 0.666667 | 0.666667 | 1.000000 |
| devices | 0 | 0 | unavailable | unavailable | unavailable |
| exact_name | 66 | 66 | 1.000000 | 1.000000 | 1.000000 |
| former_name | 5 | 5 | 1.000000 | 1.000000 | 0.400000 |
| generated | 161 | 161 | 0.906832 | 0.925466 | 0.869565 |
| intent | 6 | 6 | 0.500000 | 0.666667 | 0.833333 |
| layout | 66 | 66 | 0.878788 | 0.893939 | 0.848485 |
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
| translit | 31 | 31 | 0.838710 | 0.870968 | 0.806452 |
| typo | 66 | 66 | 0.969697 | 0.984848 | 0.924242 |
| users | 0 | 0 | unavailable | unavailable | unavailable |
| version | 2 | 2 | 1.000000 | 1.000000 | 1.000000 |
| year | 1 | 1 | 1.000000 | 1.000000 | 1.000000 |

Engine failures (full per-query evidence in metrics.json):

- `q-16dc9a16e9d0169f` / `ьшскщыщае щаашсу 2024 lkz ljvf b ,bpytcf`: hit_at_1, ndcg_at_10, mrr
- `q-181088b4b1b68a8b` / `ьшскщыщае цштвщцы 11 зкщ (ghjatccbjyfkmyfz)`: intent_accuracy
- `q-1e5ef27f8a3d7b82` / `винда`: intent_accuracy
- `q-2196f88ccc48120b` / `sike. elektronnyy kurs dorozhnaya tekhnika: avtotoplivozapravschik`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-225c81f4a7d20a79` / `ноутбук для работы`: intent_accuracy
- `q-22e3b83d772f5d9c` / `tekhnosoft pv-bezopasnost dlya windows 3.x`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-2a682801fc6698ab` / `нужно хранить резервные копии на сетевом диске`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-2d2e273047f1a917` / `етхнософт пв-безопасность для windows 3.x`: intent_accuracy
- `q-31381925da0b6ea0` / `'ktrnhjyyst dbpbnrb lkz ,bpytcf ьнйксфквы`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-3f21779ea9907ddf` / `серверная лицензия`: hit_at_1, recall_at_4, mrr
- `q-4338e0419ce90e66` / `резервное копирование`: ndcg_at_10, intent_accuracy
- `q-46e913366c2e14ac` / `microsoft office 2024 dlya doma i biznesa`: hit_at_1, ndcg_at_10, mrr
- `q-4c14e4b78da4a019` / `autosoft normyvremeni`: intent_accuracy
- `q-5cb3df0276b4e412` / `rjl ,tpjgfcyjcnb: оштт-сдшуте lkz gjlrk.xtybz r afe «ukfdujc'rcgthnbpf»`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-620ad521df123d52` / `virtualnaya laboratoriya obschey fiziki: termodinamika i molekulyarnaya fizika`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-637b72b69243a23a` / `поерационная система microsoft windows server standard`: intent_accuracy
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
- `q-a383671ece87ac59` / `imcrosoft windows 11 pro (профессиональная)`: intent_accuracy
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
- `q-e7a57e6fee3aedb1` / `scad arbat`: hit_at_1, recall_at_4, ndcg_at_10, mrr
- `q-e7bd6113b0f9bc1e` / `кибербэкап`: intent_accuracy
- `q-f1bb4d5f4c275a8f` / `р7 офис`: hit_at_1, ndcg_at_10, mrr
- `q-fbea65d031a5f243` / `nt[yjcjan gd-,tpjgfcyjcnm lkz цштвщцы 3.ч`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-fd894732cb323d00` / `Webinar.ru`: intent_accuracy

### test (169 queries)

| System | Observed | Hit@1 | Recall@4 | nDCG@10 | MRR | Empty | ≥4 | Intent |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| engine | 169/169 | 0.964072 | 0.964072 | 0.960568 | 0.964820 | 0.000000 | 1.000000 | 0.946746 |
| naive | 169/169 | 0.119760 | 0.143713 | 0.136383 | 0.131936 | 0.852071 | 0.029586 | unavailable |
| website | 0/169 | unavailable | unavailable | unavailable | unavailable | unavailable | unavailable | unavailable |

Per-metric denominators (metric order follows the table):

- engine: hit_at_1=167, recall_at_4=167, ndcg_at_10=167, mrr=167, empty_rate=169, four_card_rate=169, intent_accuracy=169
- naive: hit_at_1=167, recall_at_4=167, ndcg_at_10=167, mrr=167, empty_rate=169, four_card_rate=169, intent_accuracy=0
- website: hit_at_1=0, recall_at_4=0, ndcg_at_10=0, mrr=0, empty_rate=0, four_card_rate=0, intent_accuracy=0

Thresholds (engine, with eligible coverage):

- hit_at_1: 0.964072; target 0.8; passed=True; n=167; coverage=1.000000
- recall_at_4: 0.964072; target 0.9; passed=True; n=167; coverage=1.000000
- empty_rate: 0.000000; target 0; passed=True; n=169; coverage=1.000000
- four_card_rate: 1.000000; target 1; passed=True; n=169; coverage=1.000000
- intent_accuracy: 0.946746; target 0.9; passed=True; n=169; coverage=1.000000

Paired comparisons (engine minus baseline):

- naive: measured; n=169; ΔHit@1=0.844311; ΔRecall@4=0.820359
- website: blocked; n=0; ΔHit@1=unavailable; ΔRecall@4=unavailable

Superiority unsupported: need >=100 actual test snapshots and complete unique name mapping; unavailable records are excluded

Per-phenomenon engine quality (overlapping tags):

| Phenomenon | Queries | Quality n | Hit@1 | Recall@4 | Intent |
|---|---:|---:|---:|---:|---:|
| acceptance | 4 | 4 | 1.000000 | 1.000000 | 1.000000 |
| alias | 0 | 0 | unavailable | unavailable | unavailable |
| catalog | 96 | 96 | 1.000000 | 1.000000 | 1.000000 |
| category | 5 | 5 | 0.800000 | 0.800000 | 0.600000 |
| devices | 0 | 0 | unavailable | unavailable | unavailable |
| exact_name | 24 | 24 | 1.000000 | 1.000000 | 1.000000 |
| former_name | 0 | 0 | unavailable | unavailable | unavailable |
| generated | 56 | 56 | 0.928571 | 0.928571 | 0.910714 |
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
| translit | 10 | 10 | 0.900000 | 0.900000 | 0.900000 |
| typo | 24 | 24 | 0.958333 | 0.958333 | 0.916667 |
| users | 0 | 0 | unavailable | unavailable | unavailable |
| version | 0 | 0 | unavailable | unavailable | unavailable |
| year | 0 | 0 | unavailable | unavailable | unavailable |

Engine failures (full per-query evidence in metrics.json):

- `q-01050842144cba87` / `шерудзук dthcbz щзешьшяук lkz ,bpytcf`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-2bf23800406dc84b` / `защита компьютеров от вирусов`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-36dccae536f2db81` / `альт сервер`: intent_accuracy
- `q-396604e9cc6001b7` / `ivrtualmetric for vmware`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-73a4534289d12f74` / `точка доступа`: intent_accuracy
- `q-9ad9a38253404c23` / `navitel navigator. velikobritaniya, ostrov men`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-a0b65e2ed7e889f2` / `wifi роутер`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-b36f73ad792ec1c7` / `satra linux special edition`: intent_accuracy
- `q-b3f19cddd6856b3f` / `офис на 10 человек на линуксе`: ndcg_at_10
- `q-c2989fdc5ae95347` / `антивирус`: ndcg_at_10
- `q-cb780b2200f144c8` / `антивирь`: ndcg_at_10
- `q-f15fa52172e5de93` / `yfdbntk yfdbufnjh. dtkbrj,hbnfybz, jcnhjd v'y`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy

## challenge

CSV SHA256: `391108ea2ecbdb6d8c09268fd27f4dd5449c98bdb6bce58a28b9f6ed2866e9ac`; manifest SHA256: `3fb8ba97dc229872945756bd806faf708539657a2b0ec16e77944e0321ee3f5f`; population: 70; freeze: verified.

### test (70 queries)

| System | Observed | Hit@1 | Recall@4 | nDCG@10 | MRR | Empty | ≥4 | Intent |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| engine | 70/70 | 0.919355 | 0.919355 | 0.915570 | 0.919355 | 0.000000 | 1.000000 | 0.857143 |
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
- intent_accuracy: 0.857143; target 0.9; passed=False; n=70; coverage=1.000000

Paired comparisons (engine minus baseline):

- naive: measured; n=70; ΔHit@1=0.919355; ΔRecall@4=0.919355
- website: blocked; n=0; ΔHit@1=unavailable; ΔRecall@4=unavailable

Superiority unsupported: need >=100 actual test snapshots and complete unique name mapping; unavailable records are excluded

Per-phenomenon engine quality (overlapping tags):

| Phenomenon | Queries | Quality n | Hit@1 | Recall@4 | Intent |
|---|---:|---:|---:|---:|---:|
| alias | 8 | 8 | 1.000000 | 1.000000 | 1.000000 |
| ambiguous | 8 | 0 | unavailable | unavailable | 0.500000 |
| brand | 8 | 8 | 0.375000 | 0.375000 | 0.250000 |
| devices | 8 | 8 | 1.000000 | 1.000000 | 1.000000 |
| former_name | 8 | 8 | 0.375000 | 0.375000 | 0.250000 |
| layout | 0 | 0 | unavailable | unavailable | unavailable |
| no_answer | 8 | 0 | unavailable | unavailable | 0.500000 |
| seats | 18 | 18 | 1.000000 | 1.000000 | 1.000000 |
| slang | 0 | 0 | unavailable | unavailable | unavailable |
| term | 10 | 10 | 1.000000 | 1.000000 | 1.000000 |
| translit | 0 | 0 | unavailable | unavailable | unavailable |
| typo | 0 | 0 | unavailable | unavailable | unavailable |
| users | 10 | 10 | 1.000000 | 1.000000 | 1.000000 |
| version | 8 | 8 | 1.000000 | 1.000000 | 1.000000 |
| year | 10 | 10 | 1.000000 | 1.000000 | 1.000000 |

Engine failures (full per-query evidence in metrics.json):

- `ch-00d1b7a65173cdf6` / `КриптоПро CSP на 12 месяцев и строго на 24 месяца одновременно`: intent_accuracy
- `ch-094e4b78f534eb09` / `MaxPatrol EPP или SIEM пока не решил`: intent_accuracy
- `ch-11c8ad685fc0202a` / `решения Webinar`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `ch-18ae5d014557fc59` / `продукты Webinar Group`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `ch-88abddfefd0f8310` / `Office 365 какой именно план я не знаю`: intent_accuracy
- `ch-9d40c349724d0a10` / `КриптоПро CSP строго версии 4.0 и одновременно строго версии 5.0`: intent_accuracy
- `ch-9f621572e81eacb4` / `лицензии Webinar.ru`: ndcg_at_10, intent_accuracy
- `ch-dedd35b526a7da53` / `каталог Webinar Group`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `ch-e38d83263d9cfafe` / `платформа бывший Webinar.ru`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `ch-fc465572e6faaa25` / `Webinar после ребрендинга`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy

## Latency

perf_counter_ns; nearest-rank p95; startup excluded; initial calls separate; engine timings after quality evaluation; TestClient includes routing/JSON; initial calls may already be warm

{"platform": "macOS-26.6.2-arm64-arm-64bit-Mach-O", "processor": "arm", "python": "3.15.0 (main, Oct  9 2026, 11:16:41) [Clang 21.0.0 (clang-2100.3.34.2)]"}

- engine_search: measured; p95_ms=2059.233875; samples=100; initial_call_ms=5229.309208
- engine_suggest: measured; p95_ms=20.492792; samples=100; initial_call_ms=25576.351916
- route_search: measured; p95_ms=2300.324750; samples=100; initial_call_ms=742.647792
- route_suggest: measured; p95_ms=11.455167; samples=100; initial_call_ms=13.450416

## Limitations

- Frozen query sets are curated/synthetic variants, not observed customer search logs.
- V1 raw intent labels are unchanged; label_audit.json documents MTS/Webinar inconsistencies.
- Challenge is frozen supplemental held-out evidence, never used here for tuning; not v1 headline.
- Product/group year relevance does not certify selected-SKU version/year/term/seat compliance. See the separate selected-SKU audit (T-1035).
- Missing website evidence is unavailable, never an empty or zero-quality observation. Unknown website names retain positions and count as nonmatches: conservative mapped quality.
- Explicit relevant:false fallback cards count for display cardinality, not retrieval quality.

## Artifacts

- `/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1012-e2-a2/data/eval/label_audit.json`: SHA256 `e3ade437a85259d5d98079b1993486b6d8bcb9acd6509dca743d55628fbf0a5d`, 5076 bytes
- `/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1012-e2-a2/data/feed.xml`: SHA256 `27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148`, 291988701 bytes
- `/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1012-e2-a2/knowledge/aliases.yaml`: SHA256 `9ccb3701532c0864ff9ec465b3b7dcc0a46d486f950a27012579b3e8ba11dfbf`, 24798 bytes
- `/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1012-e2-a2/knowledge/intents.yaml`: SHA256 `0b3410e37848a08a01c09200bb1d0112a6c4139c608e0250115e0b5a4bfa6d92`, 7180 bytes
- `/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1012-e2-a2/knowledge/prices.json`: SHA256 `37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570`, 3 bytes
- `/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1012-e2-a2/knowledge/promos.json`: SHA256 `37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570`, 3 bytes
- `/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1012-e2-a2/knowledge/relations.yaml`: SHA256 `470745eaa3bd94439ae566027aa0950e7a5b85cf423f587140c1c26828c715d3`, 18131 bytes
- `/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1012-e2-a2/pyproject.toml`: SHA256 `fcbcbe040a5597e9e1fc2699453f9a587463ac8b1ba7ef98da77d26fcac148aa`, 735 bytes
- `/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1012-e2-a2/src/search/__init__.py`: SHA256 `792c044530a91f1c245b21a64e2ca7dc0426507a91bd6ec0f7002e55d4a55be4`, 431 bytes
- `/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1012-e2-a2/src/search/api.py`: SHA256 `aedf7858d518e47393463b5ae9287d37612023ff60535160ed43c93001bc1e85`, 7268 bytes
- `/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1012-e2-a2/src/search/badges.py`: SHA256 `d6bcf97199537eefe2ef58171063b528a4f9d512cbb7da98169dd937d1d80739`, 15881 bytes
- `/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1012-e2-a2/src/search/baseline.py`: SHA256 `4d373b9472e8fb8f6ccc1abe25866606f0812af4dcdefbb46dd38e835972b749`, 8881 bytes
- `/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1012-e2-a2/src/search/baseline_cache.py`: SHA256 `20cf839d11d7ec0366bc3147a1b556b650b2b54d7db5875c9a606bccc364ffc4`, 5095 bytes
- `/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1012-e2-a2/src/search/bench.py`: SHA256 `ccd47e3fd65acb9a5e22682bab5bc6f58904edd9082888ad34c5489fb5fac110`, 6850 bytes
- `/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1012-e2-a2/src/search/build.py`: SHA256 `d4f0c3b44f76dd7c6c7c3301b0c5dd624936a34e811cd71c584ccb9c8e08c771`, 8715 bytes
- `/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1012-e2-a2/src/search/catalog_audit.py`: SHA256 `76fb08ab95ef251ce9ba72d0cdf450b43e8d8ab645be6277b0c32f5466c420ab`, 15657 bytes
- `/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1012-e2-a2/src/search/demo.py`: SHA256 `547cfcbac893c09c7056967eaeb4969108a81a7e1076c134460e6e31ed1bffca`, 2275 bytes
- `/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1012-e2-a2/src/search/effect.py`: SHA256 `d2f6e95db9cf317d03d78f69da7e1ed382485df78f49ea917a877ee604b26543`, 8613 bytes
- `/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1012-e2-a2/src/search/eval.py`: SHA256 `d0336af9497f6ebd5e0bcd1b535a0ef6e08fb3334da1159cb06c7fac5afb5524`, 24192 bytes
- `/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1012-e2-a2/src/search/feed.py`: SHA256 `6034e18304f3235d949ca5c57e19ca2841c7fccfd48fcffcc827261ca3be64a0`, 6415 bytes
- `/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1012-e2-a2/src/search/knowledge.py`: SHA256 `7f892295097e7f6fae0a2121f3ae7565729bd4c9d73105b3eee8b9a95b32801d`, 3069 bytes
- `/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1012-e2-a2/src/search/metrics.py`: SHA256 `ab6b0ff3a6dd7df1f8c1084e3beb87137a4ca6c07db598ae1e5dec6d5eb63fcb`, 13788 bytes
- `/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1012-e2-a2/src/search/models.py`: SHA256 `c3723d587994b8188c6610137556f6d9ca17d0dfd57b8bd32f418af487d962db`, 2878 bytes
- `/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1012-e2-a2/src/search/normalize.py`: SHA256 `158ff1fe255339bbc3e517c82f772dc1cb66d99b15110d2efb1522f6041a224c`, 2809 bytes
- `/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1012-e2-a2/src/search/rank.py`: SHA256 `c77dd7410285df5a81e05a4cb82b831b7e164a436ab3c8cde81048c5823fe00f`, 25946 bytes
- `/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1012-e2-a2/src/search/recommend.py`: SHA256 `a91cd75d2876edcde0e53d6a0ee5a718ec12e0fdeedef03ac03164261cb5ec53`, 10522 bytes
- `/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1012-e2-a2/src/search/suggest.py`: SHA256 `a59866f92cadfd3a8347c49c06f8ff1246666648e9b139dd7275a286a7e33a29`, 10490 bytes
- `/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1012-e2-a2/src/search/understand.py`: SHA256 `721d4ad478a7e174baeb12f6d0924750aa78832b9088284dc1f656fe071951b7`, 28874 bytes
- `/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1012-e2-a2/uv.lock`: SHA256 `586800279ba9475ea1276fdac4a231f1fcac5dffeb5718dc7ec0886235257ead`, 137155 bytes
- `data/full-index/products.json`: SHA256 `f59dc02ce25f843b2b735a3ab2ff0526926881ad0d3c98549cce9da64d21f4ab`, 417135612 bytes
- `data/full-index/search.sqlite3`: SHA256 `7b1ba7d9b205f2eeb2eca3c8065a0a1a2aeb2ceb66bb7c05dfc4a7de2dcb2e74`, 7483392 bytes

## Reproduce

```sh
uv run python -m search.eval --split all --index data/full-index --baseline-cache tests/fixtures/baseline --baseline-cache data/baseline --latency-samples 100
```

Repeat `--baseline-cache PATH` to consume capture and genuine manual-import roots.
No website acquisition is performed. Do not tune against test or challenge.
