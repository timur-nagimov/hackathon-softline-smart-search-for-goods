# Measured search evaluation

Quality is deterministic for the recorded artifacts. Latency is measured separately.
Recall@4 is acceptable-target success@4; no-answer rows have no relevance score.

Catalogue: 12538 products / 136040 variants; scope: frozen full feed.

## v1

CSV SHA256: `c8f7c5f369a0f205c0f1249d47795555e2fd85c5c251f5383abcd9296884239c`; manifest SHA256: `fe2db0dffb5757d8ee39bdb4f2f6a9242c6c698b80f5206fe6a416a8e32ce7f3`; population: 635; freeze: verified.

### test (169 queries)

| System | Observed | Hit@1 | Recall@4 | nDCG@10 | MRR | Empty | ≥4 | Intent |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| engine | 169/169 | 0.958084 | 0.958084 | 0.954070 | 0.958832 | 0.000000 | 1.000000 | 0.946746 |
| naive | 169/169 | 0.119760 | 0.143713 | 0.136383 | 0.131936 | 0.852071 | 0.029586 | unavailable |
| website | 0/169 | unavailable | unavailable | unavailable | unavailable | unavailable | unavailable | unavailable |

Per-metric denominators (metric order follows the table):

- engine: hit_at_1=167, recall_at_4=167, ndcg_at_10=167, mrr=167, empty_rate=169, four_card_rate=169, intent_accuracy=169
- naive: hit_at_1=167, recall_at_4=167, ndcg_at_10=167, mrr=167, empty_rate=169, four_card_rate=169, intent_accuracy=0
- website: hit_at_1=0, recall_at_4=0, ndcg_at_10=0, mrr=0, empty_rate=0, four_card_rate=0, intent_accuracy=0

Thresholds (engine, with eligible coverage):

- hit_at_1: 0.958084; target 0.8; passed=True; n=167; coverage=1.000000
- recall_at_4: 0.958084; target 0.9; passed=True; n=167; coverage=1.000000
- empty_rate: 0.000000; target 0; passed=True; n=169; coverage=1.000000
- four_card_rate: 1.000000; target 1; passed=True; n=169; coverage=1.000000
- intent_accuracy: 0.946746; target 0.9; passed=True; n=169; coverage=1.000000

Paired comparisons (engine minus baseline):

- naive: measured; n=169; ΔHit@1=0.838323; ΔRecall@4=0.814371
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
| generated | 56 | 56 | 0.910714 | 0.910714 | 0.910714 |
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
| typo | 24 | 24 | 0.916667 | 0.916667 | 0.916667 |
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
- `q-b36f73ad792ec1c7` / `satra linux special edition`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-b3f19cddd6856b3f` / `офис на 10 человек на линуксе`: ndcg_at_10
- `q-c2989fdc5ae95347` / `антивирус`: ndcg_at_10
- `q-cb780b2200f144c8` / `антивирь`: ndcg_at_10
- `q-f15fa52172e5de93` / `yfdbntk yfdbufnjh. dtkbrj,hbnfybz, jcnhjd v'y`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy

## challenge

CSV SHA256: `391108ea2ecbdb6d8c09268fd27f4dd5449c98bdb6bce58a28b9f6ed2866e9ac`; manifest SHA256: `3fb8ba97dc229872945756bd806faf708539657a2b0ec16e77944e0321ee3f5f`; population: 70; freeze: verified.

### test (70 queries)

| System | Observed | Hit@1 | Recall@4 | nDCG@10 | MRR | Empty | ≥4 | Intent |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| engine | 70/70 | 0.903226 | 0.903226 | 0.899441 | 0.903226 | 0.000000 | 1.000000 | 0.857143 |
| naive | 70/70 | 0.000000 | 0.000000 | 0.000000 | 0.000000 | 1.000000 | 0.000000 | unavailable |
| website | 0/70 | unavailable | unavailable | unavailable | unavailable | unavailable | unavailable | unavailable |

Per-metric denominators (metric order follows the table):

- engine: hit_at_1=62, recall_at_4=62, ndcg_at_10=62, mrr=62, empty_rate=70, four_card_rate=70, intent_accuracy=70
- naive: hit_at_1=62, recall_at_4=62, ndcg_at_10=62, mrr=62, empty_rate=70, four_card_rate=70, intent_accuracy=0
- website: hit_at_1=0, recall_at_4=0, ndcg_at_10=0, mrr=0, empty_rate=0, four_card_rate=0, intent_accuracy=0

Thresholds (engine, with eligible coverage):

- hit_at_1: 0.903226; target 0.8; passed=True; n=62; coverage=1.000000
- recall_at_4: 0.903226; target 0.9; passed=True; n=62; coverage=1.000000
- empty_rate: 0.000000; target 0; passed=True; n=70; coverage=1.000000
- four_card_rate: 1.000000; target 1; passed=True; n=70; coverage=1.000000
- intent_accuracy: 0.857143; target 0.9; passed=False; n=70; coverage=1.000000

Paired comparisons (engine minus baseline):

- naive: measured; n=70; ΔHit@1=0.903226; ΔRecall@4=0.903226
- website: blocked; n=0; ΔHit@1=unavailable; ΔRecall@4=unavailable

Superiority unsupported: need >=100 actual test snapshots and complete unique name mapping; unavailable records are excluded

Per-phenomenon engine quality (overlapping tags):

| Phenomenon | Queries | Quality n | Hit@1 | Recall@4 | Intent |
|---|---:|---:|---:|---:|---:|
| alias | 8 | 8 | 0.875000 | 0.875000 | 0.875000 |
| ambiguous | 8 | 0 | unavailable | unavailable | 0.625000 |
| brand | 8 | 8 | 0.375000 | 0.375000 | 0.250000 |
| devices | 8 | 8 | 1.000000 | 1.000000 | 1.000000 |
| former_name | 8 | 8 | 0.375000 | 0.375000 | 0.250000 |
| layout | 0 | 0 | unavailable | unavailable | unavailable |
| no_answer | 8 | 0 | unavailable | unavailable | 0.625000 |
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
- `ch-11c8ad685fc0202a` / `решения Webinar`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `ch-18ae5d014557fc59` / `продукты Webinar Group`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `ch-5f50485ceaf5ef50` / `Office 2024 строго выпуск 2021 без замены года`: intent_accuracy
- `ch-6def60054b579fc4` / `нужна лицензия макс патрол epp`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `ch-9d40c349724d0a10` / `КриптоПро CSP строго версии 4.0 и одновременно строго версии 5.0`: intent_accuracy
- `ch-9f621572e81eacb4` / `лицензии Webinar.ru`: ndcg_at_10, intent_accuracy
- `ch-dedd35b526a7da53` / `каталог Webinar Group`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `ch-e38d83263d9cfafe` / `платформа бывший Webinar.ru`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `ch-fc465572e6faaa25` / `Webinar после ребрендинга`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy

## Latency

perf_counter_ns; nearest-rank p95; startup excluded; initial calls separate; engine timings after quality evaluation; TestClient includes routing/JSON; initial calls may already be warm

{"platform": "macOS-26.3.1-arm64-arm-64bit-Mach-O", "processor": "arm", "python": "3.14.7 (main, Aug  5 2026, 10:29:49) [Clang 21.0.0 (clang-2100.1.1.101)]"}

- engine_search: measured; p95_ms=403.846583; samples=3; initial_call_ms=432.057541
- engine_suggest: measured; p95_ms=9.200292; samples=3; initial_call_ms=6602.950208
- route_search: measured; p95_ms=533.440625; samples=3; initial_call_ms=541.263250
- route_suggest: measured; p95_ms=10.270000; samples=3; initial_call_ms=1.442458

## Limitations

- Frozen query sets are curated/synthetic variants, not observed customer search logs.
- V1 raw intent labels are unchanged; label_audit.json documents MTS/Webinar inconsistencies.
- Challenge is frozen supplemental held-out evidence, never used here for tuning; not v1 headline.
- Product/group year relevance does not certify selected-SKU version/year/term/seat compliance. See the separate selected-SKU audit (T-1035).
- Missing website evidence is unavailable, never an empty or zero-quality observation. Unknown website names retain positions and count as nonmatches: conservative mapped quality.
- Explicit relevant:false fallback cards count for display cardinality, not retrieval quality.

## Artifacts

- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1442-e2-a1/data/eval/label_audit.json`: SHA256 `e3ade437a85259d5d98079b1993486b6d8bcb9acd6509dca743d55628fbf0a5d`, 5076 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1442-e2-a1/knowledge/aliases.yaml`: SHA256 `9ccb3701532c0864ff9ec465b3b7dcc0a46d486f950a27012579b3e8ba11dfbf`, 24798 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1442-e2-a1/knowledge/intents.yaml`: SHA256 `0b3410e37848a08a01c09200bb1d0112a6c4139c608e0250115e0b5a4bfa6d92`, 7180 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1442-e2-a1/knowledge/prices.json`: SHA256 `37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570`, 3 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1442-e2-a1/knowledge/promos.json`: SHA256 `37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570`, 3 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1442-e2-a1/knowledge/relations.yaml`: SHA256 `470745eaa3bd94439ae566027aa0950e7a5b85cf423f587140c1c26828c715d3`, 18131 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1442-e2-a1/pyproject.toml`: SHA256 `fcbcbe040a5597e9e1fc2699453f9a587463ac8b1ba7ef98da77d26fcac148aa`, 735 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1442-e2-a1/src/search/__init__.py`: SHA256 `792c044530a91f1c245b21a64e2ca7dc0426507a91bd6ec0f7002e55d4a55be4`, 431 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1442-e2-a1/src/search/analytics.py`: SHA256 `a333a5180d406d7ee68b684f8db7de18feadf2e4230cb7b55f829c5203b0d11a`, 28306 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1442-e2-a1/src/search/api.py`: SHA256 `6283ed17200c9a752f75a33052c52c2421b96c4b0cf3cf53a7ef3dcabacfc3dd`, 9293 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1442-e2-a1/src/search/audit_reachability.py`: SHA256 `fea4973c088fc41bc84d599958eaa3d251f5ac19872095521abec744a96b4f12`, 14839 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1442-e2-a1/src/search/badges.py`: SHA256 `becc54a2cfcfe1b68204efcd001297c0eadadf3611dd5715637f651f6df5bcb4`, 17601 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1442-e2-a1/src/search/baseline.py`: SHA256 `109d9ec5a3e80828069022a400397c37ae488c97df12c0582258559491437eb4`, 8941 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1442-e2-a1/src/search/baseline_cache.py`: SHA256 `20cf839d11d7ec0366bc3147a1b556b650b2b54d7db5875c9a606bccc364ffc4`, 5095 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1442-e2-a1/src/search/bench.py`: SHA256 `a1e0b8b3aa0a815c4e072780a0c3e128b34a29c22ac08e6cfb45c39bc6b8b5b6`, 7705 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1442-e2-a1/src/search/build.py`: SHA256 `64b7c07e866113ccb51f17c0da477d183f102c66d883415017e4168a54d84eda`, 8777 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1442-e2-a1/src/search/catalog_audit.py`: SHA256 `76fb08ab95ef251ce9ba72d0cdf450b43e8d8ab645be6277b0c32f5466c420ab`, 15657 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1442-e2-a1/src/search/catalogue_prices.py`: SHA256 `cfd3aca8ebe98b4d106b0b0960d5d95b75549426b472fcb82f7c6b5ec167a46c`, 3884 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1442-e2-a1/src/search/compare_reports.py`: SHA256 `3aa701110bf293837a6a973dbb20ba6f16f3fca3e8fd504d11728119def09947`, 15260 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1442-e2-a1/src/search/context.py`: SHA256 `8d7d5639852ccba4b81a2083dec678c5121bc07995a3f2f7702cd876d8dd92fc`, 7307 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1442-e2-a1/src/search/demo.py`: SHA256 `547cfcbac893c09c7056967eaeb4969108a81a7e1076c134460e6e31ed1bffca`, 2275 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1442-e2-a1/src/search/effect.py`: SHA256 `f48db27c764cac60f069e60d485e11fb35afdcf5df4257bf2d207bfc98cf64d1`, 9785 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1442-e2-a1/src/search/eval.py`: SHA256 `d0336af9497f6ebd5e0bcd1b535a0ef6e08fb3334da1159cb06c7fac5afb5524`, 24192 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1442-e2-a1/src/search/event_analytics.py`: SHA256 `1f0edf31a786dbf61366b7e5e04f2f82f3409651fd66844e9b9789a5ab840f12`, 12797 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1442-e2-a1/src/search/events.py`: SHA256 `10e20b7548579752c5ada66068860b1d7c494db541f1eeeb55d80b819817d438`, 9251 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1442-e2-a1/src/search/explore_knowledge.py`: SHA256 `e44cbd08cdbe2fbc9b8aea0f90f47c30e9bcaa8b26b24adff216190c88a9a775`, 9903 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1442-e2-a1/src/search/export_session.py`: SHA256 `542bf489f31d211e752e92bc7f17704ac13c9331d9e7ac0c193108af2dc1c12a`, 17116 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1442-e2-a1/src/search/feed.py`: SHA256 `de72c5943b6f0ac9aa0c24208694dbb3970e20ab4f262526fad9683be902ef05`, 7355 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1442-e2-a1/src/search/inspect_product.py`: SHA256 `5a060dbc3f57c888408522f24c24035f5a2586e2d2988b9cbc872be0c8bd1796`, 10218 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1442-e2-a1/src/search/knowledge.py`: SHA256 `98182b1e838fd39218adf0818aebf86159af259fae8686f33d859be1c0ba04f7`, 4336 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1442-e2-a1/src/search/metrics.py`: SHA256 `ab6b0ff3a6dd7df1f8c1084e3beb87137a4ca6c07db598ae1e5dec6d5eb63fcb`, 13788 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1442-e2-a1/src/search/models.py`: SHA256 `c3723d587994b8188c6610137556f6d9ca17d0dfd57b8bd32f418af487d962db`, 2878 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1442-e2-a1/src/search/monetary_json.py`: SHA256 `7f5fa9160d45aa13fef2da9dd649e0c60c75598c46df49f23e77afe652d28cc1`, 2523 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1442-e2-a1/src/search/normalize.py`: SHA256 `27b740cd84fce88af54eb72a23f1e286370df94c41d2f9f02d76c2aa77b9be48`, 3534 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1442-e2-a1/src/search/operating_cost.py`: SHA256 `95a608fbf83332703cc1b256fa88365d4df80a316cc11fe3c8691871611ed4fc`, 8419 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1442-e2-a1/src/search/rank.py`: SHA256 `6cdafbdcf64661b0564009413ecb8df34b7a5db723e3db3dc844171290b672e3`, 32405 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1442-e2-a1/src/search/recommend.py`: SHA256 `f61109858d57eceb8444ed0552fbf7f45e48498e9901b31f7291f37d47d1ae93`, 14062 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1442-e2-a1/src/search/replay_name_sample.py`: SHA256 `168aec36642abb1cb9f240bbca042ed153f66dc65e361f3dc89473dfee21b57e`, 9750 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1442-e2-a1/src/search/suggest.py`: SHA256 `c82f755dce80659db8440a454c0986cf654daa7edc6c87aebaf013f41511dbf7`, 14418 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1442-e2-a1/src/search/understand.py`: SHA256 `4acd85be8d5286399a32552757e6650b7dff13250d5f52dc807be5b2f41221a8`, 60327 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1442-e2-a1/src/search/validate_feed.py`: SHA256 `d002d66678eef6a18474a7dba1da462d3115ea298d7f549228a93272da027d9c`, 779 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1442-e2-a1/uv.lock`: SHA256 `586800279ba9475ea1276fdac4a231f1fcac5dffeb5718dc7ec0886235257ead`, 137155 bytes
- `data/feed.xml`: SHA256 `27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148`, 291988701 bytes
- `data/full-index/products.json`: SHA256 `f59dc02ce25f843b2b735a3ab2ff0526926881ad0d3c98549cce9da64d21f4ab`, 417135612 bytes
- `data/full-index/search.sqlite3`: SHA256 `68f6deaae6e917a30c1e9ddffeb55a0606e08544b29d4f10b3d57925c89b04c6`, 7483392 bytes

## Reproduce

```sh
uv run python -m search.eval --split test --index data/full-index --feed data/feed.xml --output docs/qa/2026-11-27-0746/full-metrics.md --json-output docs/qa/2026-11-27-0746/full-metrics.json --latency-samples 3
```

Repeat `--baseline-cache PATH` to consume capture and genuine manual-import roots.
No website acquisition is performed. Do not tune against test or challenge.
