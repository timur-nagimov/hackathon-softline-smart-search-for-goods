# Measured search evaluation

Quality is deterministic for the recorded artifacts. Latency is measured separately.
Recall@4 is acceptable-target success@4; no-answer rows have no relevance score.

Catalogue: 12538 products / 136040 variants; scope: frozen full feed.

## v1

CSV SHA256: `c8f7c5f369a0f205c0f1249d47795555e2fd85c5c251f5383abcd9296884239c`; manifest SHA256: `fe2db0dffb5757d8ee39bdb4f2f6a9242c6c698b80f5206fe6a416a8e32ce7f3`; population: 635; freeze: verified.

### dev (466 queries)

| System | Observed | Hit@1 | Recall@4 | nDCG@10 | MRR | Empty | ≥4 | Intent |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| engine | 466/466 | 0.958696 | 0.965217 | 0.967154 | 0.961542 | 0.000000 | 1.000000 | 0.924893 |
| naive | 466/466 | 0.108696 | 0.113043 | 0.110979 | 0.110664 | 0.866953 | 0.019313 | unavailable |
| website | 0/466 | unavailable | unavailable | unavailable | unavailable | unavailable | unavailable | unavailable |

Per-metric denominators (metric order follows the table):

- engine: hit_at_1=460, recall_at_4=460, ndcg_at_10=457, mrr=460, empty_rate=466, four_card_rate=466, intent_accuracy=466
- naive: hit_at_1=460, recall_at_4=460, ndcg_at_10=457, mrr=460, empty_rate=466, four_card_rate=466, intent_accuracy=0
- website: hit_at_1=0, recall_at_4=0, ndcg_at_10=0, mrr=0, empty_rate=0, four_card_rate=0, intent_accuracy=0

Thresholds (engine, with eligible coverage):

- hit_at_1: 0.958696; target 0.8; passed=True; n=460; coverage=1.000000
- recall_at_4: 0.965217; target 0.9; passed=True; n=460; coverage=1.000000
- empty_rate: 0.000000; target 0; passed=True; n=466; coverage=1.000000
- four_card_rate: 1.000000; target 1; passed=True; n=466; coverage=1.000000
- intent_accuracy: 0.924893; target 0.9; passed=True; n=466; coverage=1.000000

Paired comparisons (engine minus baseline):

- naive: measured; n=466; ΔHit@1=0.850000; ΔRecall@4=0.852174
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
| generated | 161 | 161 | 0.919255 | 0.925466 | 0.869565 |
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
| translit | 31 | 31 | 0.870968 | 0.870968 | 0.806452 |
| typo | 66 | 66 | 0.969697 | 0.984848 | 0.924242 |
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
- `q-4338e0419ce90e66` / `резервное копирование`: ndcg_at_10, intent_accuracy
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

## challenge

CSV SHA256: `391108ea2ecbdb6d8c09268fd27f4dd5449c98bdb6bce58a28b9f6ed2866e9ac`; manifest SHA256: `3fb8ba97dc229872945756bd806faf708539657a2b0ec16e77944e0321ee3f5f`; population: 70; freeze: verified.

## Latency

perf_counter_ns; nearest-rank p95; startup excluded; initial calls separate; engine timings after quality evaluation; TestClient includes routing/JSON; initial calls may already be warm

{"platform": "macOS-26.3.1-arm64-arm-64bit-Mach-O", "processor": "arm", "python": "3.14.7 (main, Aug  5 2026, 10:29:49) [Clang 21.0.0 (clang-2100.1.1.101)]"}

- engine_search: measured; p95_ms=221.843208; samples=1; initial_call_ms=290.265583
- engine_suggest: measured; p95_ms=9.782833; samples=1; initial_call_ms=7431.157166
- route_search: measured; p95_ms=311.602041; samples=1; initial_call_ms=335.961292
- route_suggest: measured; p95_ms=10.516167; samples=1; initial_call_ms=181.736667

## Limitations

- Frozen query sets are curated/synthetic variants, not observed customer search logs.
- V1 raw intent labels are unchanged; label_audit.json documents MTS/Webinar inconsistencies.
- Challenge is frozen supplemental held-out evidence, never used here for tuning; not v1 headline.
- Product/group year relevance does not certify selected-SKU version/year/term/seat compliance. See the separate selected-SKU audit (T-1035).
- Missing website evidence is unavailable, never an empty or zero-quality observation. Unknown website names retain positions and count as nonmatches: conservative mapped quality.
- Explicit relevant:false fallback cards count for display cardinality, not retrieval quality.

## Artifacts

- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1204-e2-a2/data/eval/label_audit.json`: SHA256 `e3ade437a85259d5d98079b1993486b6d8bcb9acd6509dca743d55628fbf0a5d`, 5076 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1204-e2-a2/knowledge/aliases.yaml`: SHA256 `9ccb3701532c0864ff9ec465b3b7dcc0a46d486f950a27012579b3e8ba11dfbf`, 24798 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1204-e2-a2/knowledge/intents.yaml`: SHA256 `0b3410e37848a08a01c09200bb1d0112a6c4139c608e0250115e0b5a4bfa6d92`, 7180 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1204-e2-a2/knowledge/prices.json`: SHA256 `37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570`, 3 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1204-e2-a2/knowledge/promos.json`: SHA256 `37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570`, 3 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1204-e2-a2/knowledge/relations.yaml`: SHA256 `470745eaa3bd94439ae566027aa0950e7a5b85cf423f587140c1c26828c715d3`, 18131 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1204-e2-a2/pyproject.toml`: SHA256 `fcbcbe040a5597e9e1fc2699453f9a587463ac8b1ba7ef98da77d26fcac148aa`, 735 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1204-e2-a2/src/search/__init__.py`: SHA256 `792c044530a91f1c245b21a64e2ca7dc0426507a91bd6ec0f7002e55d4a55be4`, 431 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1204-e2-a2/src/search/analytics.py`: SHA256 `04c671f887a15c9c406f265aa580f8c32d978292ff3bb44d06a4246ec13a972b`, 27371 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1204-e2-a2/src/search/api.py`: SHA256 `9f705859c663293f995a9cb987959580a4a16ef1fb7f43dd7188c6b575a4eb10`, 9054 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1204-e2-a2/src/search/audit_reachability.py`: SHA256 `fea4973c088fc41bc84d599958eaa3d251f5ac19872095521abec744a96b4f12`, 14839 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1204-e2-a2/src/search/badges.py`: SHA256 `a339b1e1cbf20119cb04dcac5d3ecea53d5d460ee735d26fd06e1f90ca0fa05e`, 17341 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1204-e2-a2/src/search/baseline.py`: SHA256 `109d9ec5a3e80828069022a400397c37ae488c97df12c0582258559491437eb4`, 8941 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1204-e2-a2/src/search/baseline_cache.py`: SHA256 `20cf839d11d7ec0366bc3147a1b556b650b2b54d7db5875c9a606bccc364ffc4`, 5095 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1204-e2-a2/src/search/bench.py`: SHA256 `a1e0b8b3aa0a815c4e072780a0c3e128b34a29c22ac08e6cfb45c39bc6b8b5b6`, 7705 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1204-e2-a2/src/search/build.py`: SHA256 `d4f0c3b44f76dd7c6c7c3301b0c5dd624936a34e811cd71c584ccb9c8e08c771`, 8715 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1204-e2-a2/src/search/catalog_audit.py`: SHA256 `76fb08ab95ef251ce9ba72d0cdf450b43e8d8ab645be6277b0c32f5466c420ab`, 15657 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1204-e2-a2/src/search/compare_reports.py`: SHA256 `3aa701110bf293837a6a973dbb20ba6f16f3fca3e8fd504d11728119def09947`, 15260 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1204-e2-a2/src/search/context.py`: SHA256 `8d7d5639852ccba4b81a2083dec678c5121bc07995a3f2f7702cd876d8dd92fc`, 7307 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1204-e2-a2/src/search/demo.py`: SHA256 `547cfcbac893c09c7056967eaeb4969108a81a7e1076c134460e6e31ed1bffca`, 2275 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1204-e2-a2/src/search/effect.py`: SHA256 `d2f6e95db9cf317d03d78f69da7e1ed382485df78f49ea917a877ee604b26543`, 8613 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1204-e2-a2/src/search/eval.py`: SHA256 `d0336af9497f6ebd5e0bcd1b535a0ef6e08fb3334da1159cb06c7fac5afb5524`, 24192 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1204-e2-a2/src/search/event_analytics.py`: SHA256 `d0405ce27e0fcee7987fd12d9b89fc6cc0f241062e2f999ae117fcfaa0d279ee`, 10901 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1204-e2-a2/src/search/events.py`: SHA256 `10e20b7548579752c5ada66068860b1d7c494db541f1eeeb55d80b819817d438`, 9251 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1204-e2-a2/src/search/explore_knowledge.py`: SHA256 `e44cbd08cdbe2fbc9b8aea0f90f47c30e9bcaa8b26b24adff216190c88a9a775`, 9903 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1204-e2-a2/src/search/export_session.py`: SHA256 `3bd410cd3211b174e50a4eba19de2364e8a8738e4774399abd9abd788b0d61c7`, 16412 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1204-e2-a2/src/search/feed.py`: SHA256 `6034e18304f3235d949ca5c57e19ca2841c7fccfd48fcffcc827261ca3be64a0`, 6415 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1204-e2-a2/src/search/inspect_product.py`: SHA256 `a819e91540fd4363bfc6ab1f71a0171695188681ca7fd3dcc352bb6cd6a22cd9`, 10137 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1204-e2-a2/src/search/knowledge.py`: SHA256 `98182b1e838fd39218adf0818aebf86159af259fae8686f33d859be1c0ba04f7`, 4336 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1204-e2-a2/src/search/metrics.py`: SHA256 `ab6b0ff3a6dd7df1f8c1084e3beb87137a4ca6c07db598ae1e5dec6d5eb63fcb`, 13788 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1204-e2-a2/src/search/models.py`: SHA256 `c3723d587994b8188c6610137556f6d9ca17d0dfd57b8bd32f418af487d962db`, 2878 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1204-e2-a2/src/search/normalize.py`: SHA256 `27b740cd84fce88af54eb72a23f1e286370df94c41d2f9f02d76c2aa77b9be48`, 3534 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1204-e2-a2/src/search/operating_cost.py`: SHA256 `95a608fbf83332703cc1b256fa88365d4df80a316cc11fe3c8691871611ed4fc`, 8419 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1204-e2-a2/src/search/rank.py`: SHA256 `3ec731b1cfaad79207f5762854b7a97f22ab63d2829ceff12f176ccfc30dfa1a`, 31567 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1204-e2-a2/src/search/recommend.py`: SHA256 `e962aebacacacd310e1682000cbeedb8c61be8f61ea78f6248de7175fffceef3`, 14030 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1204-e2-a2/src/search/replay_name_sample.py`: SHA256 `168aec36642abb1cb9f240bbca042ed153f66dc65e361f3dc89473dfee21b57e`, 9750 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1204-e2-a2/src/search/suggest.py`: SHA256 `c82f755dce80659db8440a454c0986cf654daa7edc6c87aebaf013f41511dbf7`, 14418 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1204-e2-a2/src/search/understand.py`: SHA256 `c4a9bba30171e04b656880b89f0b18212a157c550bcd5fb2fa7eff2d6fa9e27b`, 48369 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1204-e2-a2/src/search/validate_feed.py`: SHA256 `d002d66678eef6a18474a7dba1da462d3115ea298d7f549228a93272da027d9c`, 779 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1204-e2-a2/uv.lock`: SHA256 `586800279ba9475ea1276fdac4a231f1fcac5dffeb5718dc7ec0886235257ead`, 137155 bytes
- `data/review-inputs/feed.xml`: SHA256 `27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148`, 291988701 bytes
- `data/review-inputs/index/products.json`: SHA256 `f59dc02ce25f843b2b735a3ab2ff0526926881ad0d3c98549cce9da64d21f4ab`, 417135612 bytes
- `data/review-inputs/index/search.sqlite3`: SHA256 `68f6deaae6e917a30c1e9ddffeb55a0606e08544b29d4f10b3d57925c89b04c6`, 7483392 bytes

## Reproduce

```sh
uv run python -m search.eval --split dev --index data/review-inputs/index --feed data/review-inputs/feed.xml --latency-samples 1 --output data/review-pair/before.md --json-output data/review-pair/before.metrics.json
```

Repeat `--baseline-cache PATH` to consume capture and genuine manual-import roots.
No website acquisition is performed. Do not tune against test or challenge.
