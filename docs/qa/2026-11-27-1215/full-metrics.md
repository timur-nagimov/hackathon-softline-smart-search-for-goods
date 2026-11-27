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
| website | 155/169 | 0.758170 | 0.941176 | 0.865528 | 0.844071 | 0.000000 | 0.400000 | unavailable |

Per-metric denominators (metric order follows the table):

- engine: hit_at_1=167, recall_at_4=167, ndcg_at_10=167, mrr=167, empty_rate=169, four_card_rate=169, intent_accuracy=169
- naive: hit_at_1=167, recall_at_4=167, ndcg_at_10=167, mrr=167, empty_rate=169, four_card_rate=169, intent_accuracy=0
- website: hit_at_1=153, recall_at_4=153, ndcg_at_10=153, mrr=153, empty_rate=155, four_card_rate=155, intent_accuracy=0

Thresholds (engine, with eligible coverage):

- hit_at_1: 0.958084; target 0.8; passed=True; n=167; coverage=1.000000
- recall_at_4: 0.958084; target 0.9; passed=True; n=167; coverage=1.000000
- empty_rate: 0.000000; target 0; passed=True; n=169; coverage=1.000000
- four_card_rate: 1.000000; target 1; passed=True; n=169; coverage=1.000000
- intent_accuracy: 0.946746; target 0.9; passed=True; n=169; coverage=1.000000

Paired comparisons (engine minus baseline):

- naive: measured; n=169; ΔHit@1=0.838323; ΔRecall@4=0.814371
- website: blocked; n=155; ΔHit@1=0.196078; ΔRecall@4=0.013072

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

- engine_search: measured; p95_ms=2120.556083; samples=100; initial_call_ms=935.692042
- engine_suggest: measured; p95_ms=51.564500; samples=100; initial_call_ms=30552.981292
- route_search: measured; p95_ms=2898.927167; samples=100; initial_call_ms=2435.005292
- route_suggest: measured; p95_ms=25.942583; samples=100; initial_call_ms=22.215959

## Limitations

- Frozen query sets are curated/synthetic variants, not observed customer search logs.
- V1 raw intent labels are unchanged; label_audit.json documents MTS/Webinar inconsistencies.
- Challenge is frozen supplemental held-out evidence, never used here for tuning; not v1 headline.
- Product/group year relevance does not certify selected-SKU version/year/term/seat compliance. See the separate selected-SKU audit (T-1035).
- Missing website evidence is unavailable, never an empty or zero-quality observation. Unknown website names retain positions and count as nonmatches: conservative mapped quality.
- Explicit relevant:false fallback cards count for display cardinality, not retrieval quality.

## Artifacts

- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/data/eval/label_audit.json`: SHA256 `e3ade437a85259d5d98079b1993486b6d8bcb9acd6509dca743d55628fbf0a5d`, 5076 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/knowledge/agent_profiles.yaml`: SHA256 `de313347b91337589d249bfd2d6ef4f7f5439255ae6027a89817a4c422e261bb`, 5857 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/knowledge/agent_vendor_aliases.yaml`: SHA256 `3378195eef3ea1227a8fcadf018904f27f058f269a6b99f59c775651dfc41754`, 1590 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/knowledge/agent_vocabulary.json`: SHA256 `0c62ac7ad6f02c152cec1289f30594451bbbb3dae4f8bcc8a8ce97c01fd194ee`, 378712 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/knowledge/aliases.yaml`: SHA256 `9ccb3701532c0864ff9ec465b3b7dcc0a46d486f950a27012579b3e8ba11dfbf`, 24798 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/knowledge/bundle_templates.yaml`: SHA256 `6fef8992ac540db3aa886b96781ac91a82a097f857e7b174aea0a40c205a811e`, 9791 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/knowledge/intents.yaml`: SHA256 `0b3410e37848a08a01c09200bb1d0112a6c4139c608e0250115e0b5a4bfa6d92`, 7180 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/knowledge/prices.json`: SHA256 `37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570`, 3 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/knowledge/promos.json`: SHA256 `37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570`, 3 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/knowledge/relations.yaml`: SHA256 `470745eaa3bd94439ae566027aa0950e7a5b85cf423f587140c1c26828c715d3`, 18131 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/pyproject.toml`: SHA256 `3026da7696782ef5abb065859c18d8e06a87349cfa253446dc50457bf4d64f4f`, 773 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/src/search/__init__.py`: SHA256 `792c044530a91f1c245b21a64e2ca7dc0426507a91bd6ec0f7002e55d4a55be4`, 431 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/src/search/agent_vocabulary.py`: SHA256 `e8c0ad2e9f0a991ad1773a091147afd42f1b11712d8e64b2199258f82a9a71ca`, 16563 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/src/search/alternative_family.py`: SHA256 `19f441749d6bb7d8740841cd2a9ac2f82ec25a01966c56dd5b17e6142956ed9d`, 5059 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/src/search/analytics.py`: SHA256 `8a9836e45ba7a9af3f83d4e9d8f8b087ec07f6cf3ee57aafbf72ccdc9ec3b6c6`, 31198 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/src/search/api.py`: SHA256 `7dd6e6920cd7f8a7e63d23e72eef07c36ef15fb356df4eed89774a0650af1357`, 11996 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/src/search/audit_reachability.py`: SHA256 `fea4973c088fc41bc84d599958eaa3d251f5ac19872095521abec744a96b4f12`, 14839 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/src/search/badges.py`: SHA256 `becc54a2cfcfe1b68204efcd001297c0eadadf3611dd5715637f651f6df5bcb4`, 17601 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/src/search/baseline.py`: SHA256 `8abbc4312efb273e0723c7eababf0150a8a55e700a4f02b47fd37625908ed116`, 9276 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/src/search/baseline_cache.py`: SHA256 `4ea1dcf9783f673f2a56973a6f8b4ac852d315095f05e8b49c989f9150bdceeb`, 6725 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/src/search/bench.py`: SHA256 `a1e0b8b3aa0a815c4e072780a0c3e128b34a29c22ac08e6cfb45c39bc6b8b5b6`, 7705 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/src/search/build.py`: SHA256 `64b7c07e866113ccb51f17c0da477d183f102c66d883415017e4168a54d84eda`, 8777 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/src/search/capacity_evidence.py`: SHA256 `934e49fe93adf3cfe289edb39943663cb989653edaa724758995d6f1eac7508d`, 12176 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/src/search/catalog_audit.py`: SHA256 `76fb08ab95ef251ce9ba72d0cdf450b43e8d8ab645be6277b0c32f5466c420ab`, 15657 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/src/search/catalogue_prices.py`: SHA256 `cfd3aca8ebe98b4d106b0b0960d5d95b75549426b472fcb82f7c6b5ec167a46c`, 3884 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/src/search/catalogue_stock.py`: SHA256 `ac838327a99d27d1358533961a3651faa3b13bd7da4b1f9cc79458a41f4dddf8`, 1265 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/src/search/compare_reports.py`: SHA256 `3aa701110bf293837a6a973dbb20ba6f16f3fca3e8fd504d11728119def09947`, 15260 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/src/search/compound_terms.py`: SHA256 `b34eb821f50f4ed19fd85fd0c5f3188bff1af0a1ad92054d0df9dc590b8396f6`, 6399 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/src/search/context.py`: SHA256 `8d7d5639852ccba4b81a2083dec678c5121bc07995a3f2f7702cd876d8dd92fc`, 7307 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/src/search/demo.py`: SHA256 `ae334d90ca5aea6b1dc241f4cc53d1a68db34030738552c5c3cb673c7d7346fd`, 3306 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/src/search/edition_evidence.py`: SHA256 `96af803980430fa8716039f8fbc97f03422f9727e3032e57cf67c2aa5a4fbebf`, 5351 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/src/search/effect.py`: SHA256 `f48db27c764cac60f069e60d485e11fb35afdcf5df4257bf2d207bfc98cf64d1`, 9785 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/src/search/eval.py`: SHA256 `d0336af9497f6ebd5e0bcd1b535a0ef6e08fb3334da1159cb06c7fac5afb5524`, 24192 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/src/search/event_analytics.py`: SHA256 `1f0edf31a786dbf61366b7e5e04f2f82f3409651fd66844e9b9789a5ab840f12`, 12797 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/src/search/events.py`: SHA256 `c4578c305293ace186a820a016369f92a533a5083158b73bb7948614df3140c9`, 9686 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/src/search/exact_sku.py`: SHA256 `d4c0460493641c3d56b46ab204c60230ad51d5cde8b3226be6219d26cc54b277`, 2092 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/src/search/explore_knowledge.py`: SHA256 `e44cbd08cdbe2fbc9b8aea0f90f47c30e9bcaa8b26b24adff216190c88a9a775`, 9903 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/src/search/export_session.py`: SHA256 `542bf489f31d211e752e92bc7f17704ac13c9331d9e7ac0c193108af2dc1c12a`, 17116 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/src/search/families.py`: SHA256 `143c9801940656017a649defafef46b4136bdb15791d35c18c34483373160cdc`, 5423 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/src/search/feed.py`: SHA256 `de72c5943b6f0ac9aa0c24208694dbb3970e20ab4f262526fad9683be902ef05`, 7355 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/src/search/identity_candidates.py`: SHA256 `d603871d50a5cb74f8a5cb4f876ea08fbfaffc675cdf3341d69d2963b396c08a`, 9861 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/src/search/inspect_product.py`: SHA256 `1cd5e7d43c2ab429fa66e72a260ffac626352670bce784afe403e2aa52a354a5`, 10477 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/src/search/knowledge.py`: SHA256 `98182b1e838fd39218adf0818aebf86159af259fae8686f33d859be1c0ba04f7`, 4336 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/src/search/license_polarity.py`: SHA256 `e0ee0616a87ec96bd78d9138abdfa471bb081ab5f161a93c52ff89790ab32293`, 8248 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/src/search/metrics.py`: SHA256 `ab6b0ff3a6dd7df1f8c1084e3beb87137a4ca6c07db598ae1e5dec6d5eb63fcb`, 13788 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/src/search/models.py`: SHA256 `2548cd5346d1e2f1c9e8f7b9c24e7e4c5551a36172f32d7afaf248b0f32ff0a7`, 3129 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/src/search/monetary_json.py`: SHA256 `7f5fa9160d45aa13fef2da9dd649e0c60c75598c46df49f23e77afe652d28cc1`, 2523 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/src/search/normalize.py`: SHA256 `27b740cd84fce88af54eb72a23f1e286370df94c41d2f9f02d76c2aa77b9be48`, 3534 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/src/search/operating_cost.py`: SHA256 `95a608fbf83332703cc1b256fa88365d4df80a316cc11fe3c8691871611ed4fc`, 8419 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/src/search/platform_evidence.py`: SHA256 `96d99f005a2d6cec7758c9d95efbfd844df96ff47b136eeadec06002c535b299`, 11931 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/src/search/rank.py`: SHA256 `6cdafbdcf64661b0564009413ecb8df34b7a5db723e3db3dc844171290b672e3`, 32405 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/src/search/recommend.py`: SHA256 `f61109858d57eceb8444ed0552fbf7f45e48498e9901b31f7291f37d47d1ae93`, 14062 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/src/search/replay_name_sample.py`: SHA256 `168aec36642abb1cb9f240bbca042ed153f66dc65e361f3dc89473dfee21b57e`, 9750 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/src/search/router_scope.py`: SHA256 `7e5752567a0c573e0fab38dc6eb81637b7aa4df3c69e1a96e5b5a9af22f17627`, 8959 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/src/search/suggest.py`: SHA256 `5418b7c6a59319611e6778a54a82b9b45bd2e0fceb8333681df835b6b93f6bfe`, 18400 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/src/search/understand.py`: SHA256 `4acd85be8d5286399a32552757e6650b7dff13250d5f52dc807be5b2f41221a8`, 60327 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/src/search/validate_feed.py`: SHA256 `d002d66678eef6a18474a7dba1da462d3115ea298d7f549228a93272da027d9c`, 779 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1587-e2-a1/uv.lock`: SHA256 `a9bd4a553be1df36d4ad653250cf5d87d1643a398af0a20c17bd6ddbbb06bea0`, 138705 bytes
- `data/feed.xml`: SHA256 `27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148`, 291988701 bytes
- `data/index/products.json`: SHA256 `f59dc02ce25f843b2b735a3ab2ff0526926881ad0d3c98549cce9da64d21f4ab`, 417135612 bytes
- `data/index/search.sqlite3`: SHA256 `68f6deaae6e917a30c1e9ddffeb55a0606e08544b29d4f10b3d57925c89b04c6`, 7483392 bytes

## Reproduce

```sh
uv run python -m search.eval --split test --index data/index --feed data/feed.xml --output docs/qa/2026-11-27-1215/full-metrics.md --json-output docs/qa/2026-11-27-1215/full-metrics.json
```

Repeat `--baseline-cache PATH` to consume capture and genuine manual-import roots.
No website acquisition is performed. Do not tune against test or challenge.
