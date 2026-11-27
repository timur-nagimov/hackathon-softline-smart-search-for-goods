# Measured search evaluation

Quality is deterministic for the recorded artifacts. Latency is measured separately.
Recall@4 is acceptable-target success@4; no-answer rows have no relevance score.

Catalogue: 348 products / 2263 variants; scope: other catalogue; not full-feed quality evidence.

## v1

CSV SHA256: `c8f7c5f369a0f205c0f1249d47795555e2fd85c5c251f5383abcd9296884239c`; manifest SHA256: `fe2db0dffb5757d8ee39bdb4f2f6a9242c6c698b80f5206fe6a416a8e32ce7f3`; population: 635; freeze: verified.

### test (169 queries)

| System | Observed | Hit@1 | Recall@4 | nDCG@10 | MRR | Empty | ≥4 | Intent |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| engine | 169/169 | 0.203593 | 0.203593 | 0.202874 | 0.203593 | 0.000000 | 1.000000 | 0.218935 |
| naive | 169/169 | 0.029940 | 0.041916 | 0.034937 | 0.034930 | 0.958580 | 0.005917 | unavailable |
| website | 0/169 | unavailable | unavailable | unavailable | unavailable | unavailable | unavailable | unavailable |

Per-metric denominators (metric order follows the table):

- engine: hit_at_1=167, recall_at_4=167, ndcg_at_10=163, mrr=167, empty_rate=169, four_card_rate=169, intent_accuracy=169
- naive: hit_at_1=167, recall_at_4=167, ndcg_at_10=163, mrr=167, empty_rate=169, four_card_rate=169, intent_accuracy=0
- website: hit_at_1=0, recall_at_4=0, ndcg_at_10=0, mrr=0, empty_rate=0, four_card_rate=0, intent_accuracy=0

Thresholds (engine, with eligible coverage):

- hit_at_1: 0.203593; target 0.8; passed=False; n=167; coverage=1.000000
- recall_at_4: 0.203593; target 0.9; passed=False; n=167; coverage=1.000000
- empty_rate: 0.000000; target 0; passed=True; n=169; coverage=1.000000
- four_card_rate: 1.000000; target 1; passed=True; n=169; coverage=1.000000
- intent_accuracy: 0.218935; target 0.9; passed=False; n=169; coverage=1.000000

Paired comparisons (engine minus baseline):

- naive: measured; n=169; ΔHit@1=0.173653; ΔRecall@4=0.161677
- website: blocked; n=0; ΔHit@1=unavailable; ΔRecall@4=unavailable

Superiority unsupported: need >=100 actual test snapshots and complete unique name mapping; unavailable records are excluded

Per-phenomenon engine quality (overlapping tags):

| Phenomenon | Queries | Quality n | Hit@1 | Recall@4 | Intent |
|---|---:|---:|---:|---:|---:|
| acceptance | 4 | 4 | 1.000000 | 1.000000 | 1.000000 |
| alias | 0 | 0 | unavailable | unavailable | unavailable |
| catalog | 96 | 96 | 0.166667 | 0.166667 | 0.166667 |
| category | 5 | 5 | 0.200000 | 0.200000 | 0.600000 |
| devices | 0 | 0 | unavailable | unavailable | unavailable |
| exact_name | 24 | 24 | 0.166667 | 0.166667 | 0.166667 |
| former_name | 0 | 0 | unavailable | unavailable | unavailable |
| generated | 56 | 56 | 0.142857 | 0.142857 | 0.142857 |
| intent | 1 | 1 | 1.000000 | 1.000000 | 0.000000 |
| layout | 25 | 25 | 0.200000 | 0.200000 | 0.200000 |
| license_type | 1 | 1 | 1.000000 | 1.000000 | 1.000000 |
| natural | 72 | 72 | 0.166667 | 0.166667 | 0.166667 |
| no_answer | 2 | 0 | unavailable | unavailable | 1.000000 |
| nonsense | 2 | 0 | unavailable | unavailable | 1.000000 |
| official | 2 | 2 | 1.000000 | 1.000000 | 1.000000 |
| os | 1 | 1 | 1.000000 | 1.000000 | 1.000000 |
| seats | 1 | 1 | 1.000000 | 1.000000 | 1.000000 |
| slang | 1 | 1 | 1.000000 | 1.000000 | 1.000000 |
| stress | 5 | 5 | 1.000000 | 1.000000 | 1.000000 |
| task | 2 | 2 | 0.500000 | 0.500000 | 0.500000 |
| term | 0 | 0 | unavailable | unavailable | unavailable |
| translit | 10 | 10 | 0.300000 | 0.300000 | 0.300000 |
| typo | 24 | 24 | 0.125000 | 0.125000 | 0.125000 |
| users | 0 | 0 | unavailable | unavailable | unavailable |
| version | 0 | 0 | unavailable | unavailable | unavailable |
| year | 0 | 0 | unavailable | unavailable | unavailable |

Engine failures (full per-query evidence in metrics.json):

- `q-01050842144cba87` / `шерудзук dthcbz щзешьшяук lkz ,bpytcf`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-0172003f0acaa732` / `Инфокрафт: Расчет квартплаты`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-03b5b6b171ca087b` / `лицензия 3-Heights PDF to Image Converter`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-052cd2a94bb81f78` / `цена Сборник типовых моделей процессов для организаций всех отраслей`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-0691a2732d46341f` / `лицензия Сборник типовых моделей процессов для организаций всех отраслей`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-073fb4d5628c8890` / `ithelper versiya optimizer dlya biznesa`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-078bf68cf99feb8a` / `10-tsrike lanstate`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-08b828188924bf64` / `цена 3-Heights PDF to Image Converter`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-09a614c5efeace8c` / `купить Clearswift SECURE Email Gateway`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-0cacc7b359174e9b` / `Сборник типовых моделей процессов для организаций всех отраслей`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-0e4676dd17dad0ca` / `ящрщ ьфтфпуутпшту сдщгввты`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-1335bb5ed5462a5e` / `лицензия 10-Strike LANState`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-148b3372772f536d` / `Clearswift SECURE Email Gateway`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-19045d26a6ab7dd5` / `лицензия Clearswift SECURE Email Gateway`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-1ca44a5413a73eae` / `fotomaster`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-1ce24c4fdd74e2bb` / `купить Навител Навигатор. Великобритания, Остров Мэн`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-218f2935ba8db6a3` / `10-Strike LANState`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-23b6390307847d22` / `imcrosurvey fieldgenius 2012`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-2bf23800406dc84b` / `защита компьютеров от вирусов`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-2c8a60567388e7d6` / `3-Heights PDF to Image Converter`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-2e5cb2dcfb4a5c0a` / `цена CSoft Spotlight Pro`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-31a9cf6f7d642458` / `miageprinter pro`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-35ff7d9b76104019` / `fkmn-bydtcn cevv 7`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-36dccae536f2db81` / `альт сервер`: intent_accuracy
- `q-396604e9cc6001b7` / `ivrtualmetric for vmware`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-3a23ed3c8980d8f2` / `scoft spotlight pro`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-3b716bd313f45415` / `лицензия Инфокрафт: Расчет квартплаты`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-3ede72acf99adfb6` / `анвител навигатор. великобритания, остров мэн`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-42c7514d326e397e` / `Norman Security for SMB`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-462c54cbdac594e3` / `poen it licenseoptimizer`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-468b7a654649d48f` / `лицензия Visual Paradigm Animated Explainer`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-4953a04d12ad3842` / `ImagePrinter Pro`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-4afbe38c208d8828` / `щзут ше дшсутыущзешьшяук`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-4b2f81b578a7779c` / `Visual Paradigm Animated Explainer`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-4c186cb60dab7fc2` / `VirtualMetric for VMware`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-50abf8303f0032b4` / `afrstone total backup recovery server`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-5114cfe9dd8ce85c` / `купить ImagePrinter Pro`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-51fbdc12c6c7ca99` / `ajnjvfcnth`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-54075fc106429b94` / `лицензия ItHelper версия Optimizer для бизнеса`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-546f672b7893641a` / `сыщае ызщедшпре зкщ`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-562d929e822b55fa` / `Альт-Инвест Сумм 7`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-56f3d9bc18201f8d` / `купить CSoft Spotlight Pro`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-589ee39458ec1b54` / `infokraft: raschet kvartplaty`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-5bcf06c3dfd3164e` / `купить MicroSurvey FieldGenius 2012`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-5d48aad3b699c99b` / `нитерактивные карты по географии. география россии. 8–9 классы`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-5e0afd965ad369b5` / `цена Norman Security for SMB`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-5eb96312b72345db` / `3-ehights pdf to image converter`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-5f56bb04f40fcb6d` / `купить Open iT LicenseOptimizer`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-62d40b6368a2ae46` / `цена ФотоМАСТЕР`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-637109ed49bfcf19` / `цена Навител Навигатор. Великобритания, Остров Мэн`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-641f511f1391d92b` / `купить FarStone Total Backup Recovery Server`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-64d492aef697b6dc` / `Интерактивные карты по географии. География России. 8–9 классы`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-6587089774b70c33` / `купить Альт-Инвест Сумм 7`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-6b964be52431f9b7` / `ьшскщыгкмун ашудвпутшгы 2012`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-6bf4f44190731409` / `купить Сборник типовых моделей процессов для организаций всех отраслей`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-6df7d64f6e2c5fcf` / `цена ImagePrinter Pro`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-6ee2421f30a62736` / `ozho manageengine clouddns`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-72a0e6d5174774f1` / `лицензия Интерактивные карты по географии. География России. 8–9 классы`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-72e6088677863c46` / `CSoft Spotlight Pro`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-73200d4dedf3dd97` / `alt-invest summ 7`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-73a4534289d12f74` / `точка доступа`: hit_at_1, recall_at_4, mrr, intent_accuracy
- `q-75eb8188dd691c34` / `цена Open iT LicenseOptimizer`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-761db392f627ded7` / `купить Visual Paradigm Animated Explainer`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-767f31e3d800565b` / `ьсвыз сдфыышс зфсл`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-789b19c6a50a7a3c` / `cmdsp classic pack`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-7a12363b5a4b00f3` / `мшыгфд зфкфвшпь фтшьфеув учздфштук`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-7d94d60225d78956` / `interaktivnye karty po geografii. geografiya rossii. 8–9 klassy`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-80efaa481bb34f66` / `афкыещту ещефд ифслгз кусщмукн ыукмук`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-843c9d04206bbc26` / `лицензия ФотоМАСТЕР`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-850ef294b6c30b01` / `лицензия Open iT LicenseOptimizer`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-8781e222da0980f9` / `тщкьфт ыусгкшен ащк ыьи`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-89ec9a372d9ad239` / `коммутатор`: hit_at_1, recall_at_4, mrr
- `q-8b20d53919cb8df6` / `Open iT LicenseOptimizer`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-8baceb4b254f3b0b` / `лаьт-инвест сумм 7`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-8bc8413ed6a2fd10` / `лицензия VirtualMetric for VMware`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-8dcfd131ba771e2f` / `купить McDSP Classic Pack`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-8f179756df8f9e4f` / `купить VirtualMetric for VMware`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-8f541b586f3f5eab` / `tihelper версия optimizer для бизнеса`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-90f10985aa9fb51e` / `лицензия CSoft Spotlight Pro`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-9562d716a845d7ce` / `цена Инфокрафт: Расчет квартплаты`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-968bda220232eae8` / `сетевой коммутатор`: hit_at_1, recall_at_4, mrr
- `q-969f2e58611e1892` / `цена Альт-Инвест Сумм 7`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-9978950dda28fe89` / `ivsual paradigm animated explainer`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-99df2e7c44675358` / `купить Zoho ManageEngine CloudDNS`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-9ad9a38253404c23` / `navitel navigator. velikobritaniya, ostrov men`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-9b02d3477b4d7ea5` / `c,jhybr nbgjds[ vjltktq ghjwtccjd lkz jhufybpfwbq dct[ jnhfcktq`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-9ba0b0bc45f5c604` / `ФотоМАСТЕР`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-9ee0bd3612fd5f5c` / `шьфпузкштеук зкщ`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-a0b65e2ed7e889f2` / `wifi роутер`: hit_at_1, recall_at_4, mrr, intent_accuracy
- `q-a0d58e118eb61938` / `3-рушпреы зва ещ шьфпу сщтмукеук`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-a61233d705811590` / `лицензия Norman Security for SMB`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-a697b5f7bf295f70` / `купить 10-Strike LANState`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-a7ca7d17dfeff83f` / `купить Norman Security for SMB`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-aaed48e80b20362c` / `цена Интерактивные карты по географии. География России. 8–9 классы`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-ab541201e043cace` / `McDSP Classic Pack`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-b2f73e815648a33d` / `бсорник типовых моделей процессов для организаций всех отраслей`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-b36a6b554731b418` / `лицензия Альт-Инвест Сумм 7`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-b36f73ad792ec1c7` / `satra linux special edition`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-b3f19cddd6856b3f` / `офис на 10 человек на линуксе`: ndcg_at_10
- `q-bc24e97a811b51b5` / `bynthfrnbdyst rfhns gj utjuhfabb. utjuhfabz hjccbb. 8–9 rkfccs`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-be785ac57c834bfb` / `купить Инфокрафт: Расчет квартплаты`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-c047867a6f92b9b9` / `лицензия FarStone Total Backup Recovery Server`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-c04d07648f5e103d` / `нифокрафт: расчет квартплаты`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-c1ab7748e21de69b` / `цена Visual Paradigm Animated Explainer`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-c1b1f64418f31d7a` / `цена Zoho ManageEngine CloudDNS`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-c2032caf492c9046` / `лицензия MicroSurvey FieldGenius 2012`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-c2989fdc5ae95347` / `антивирус`: ndcg_at_10
- `q-c8bf5985b123518e` / `цена McDSP Classic Pack`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-c8f813b60225dcf2` / `byajrhfan: hfcxtn rdfhngkfns`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-cb583b0737d984d7` / `лицензия Zoho ManageEngine CloudDNS`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-cb780b2200f144c8` / `антивирь`: ndcg_at_10
- `q-cd76f970ddf31b47` / `лицензия ImagePrinter Pro`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-d2356c89be962211` / `цена ItHelper версия Optimizer для бизнеса`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-d3d46076c6087887` / `сдуфкыцшае ыусгку уьфшд пфеуцфн`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-d5d2253d26e68e50` / `lcearswift secure email gateway`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-d6e5b2f6fc2308ad` / `sbornik tipovykh modeley protsessov dlya organizatsiy vsekh otrasley`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-d8bdd27a9b565e92` / `цена VirtualMetric for VMware`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-d919ae20bc8df895` / `купить Интерактивные карты по географии. География России. 8–9 классы`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-d9ad2ace018d2539` / `цена 10-Strike LANState`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-da1cb4f5f8296eca` / `лицензия McDSP Classic Pack`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-dc619cea645a8a8f` / `10-ыекшлу дфтыефеу`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-de12e5c870380a39` / `купить 3-Heights PDF to Image Converter`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-e18dafcaa887c981` / `цена FarStone Total Backup Recovery Server`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-e277581a8fd60aa4` / `Zoho ManageEngine CloudDNS`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-e44c08d5d92811a4` / `купить ФотоМАСТЕР`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-e4fc40c81945d702` / `лицензия Навител Навигатор. Великобритания, Остров Мэн`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-e5f0c97607d269bd` / `onrman security for smb`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-e5f5bd13e85f1d56` / `цена MicroSurvey FieldGenius 2012`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-e66c28ff76e8664d` / `мшкегфдьуекшс ащк мьцфку`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-e901ff3a4e775af5` / `MicroSurvey FieldGenius 2012`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-f15fa52172e5de93` / `yfdbntk yfdbufnjh. dtkbrj,hbnfybz, jcnhjd v'y`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-f24d9b988cee7126` / `FarStone Total Backup Recovery Server`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-f25f6e40e3bcd731` / `ItHelper версия Optimizer для бизнеса`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-f31c21b57dac17e9` / `офтомастер`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-f3edcd9858f11c14` / `купить ItHelper версия Optimizer для бизнеса`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-f585ff574d9123bc` / `Навител Навигатор. Великобритания, Остров Мэн`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy
- `q-fda9ace6f82149c9` / `цена Clearswift SECURE Email Gateway`: hit_at_1, recall_at_4, ndcg_at_10, mrr, intent_accuracy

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

- engine_search: measured; p95_ms=19.750875; samples=1; initial_call_ms=25.959208
- engine_suggest: measured; p95_ms=0.445750; samples=1; initial_call_ms=210.695792
- route_search: measured; p95_ms=131.299750; samples=1; initial_call_ms=131.306000
- route_suggest: measured; p95_ms=1.285167; samples=1; initial_call_ms=3.002166

## Limitations

- Frozen query sets are curated/synthetic variants, not observed customer search logs.
- V1 raw intent labels are unchanged; label_audit.json documents MTS/Webinar inconsistencies.
- Challenge is frozen supplemental held-out evidence, never used here for tuning; not v1 headline.
- Product/group year relevance does not certify selected-SKU version/year/term/seat compliance. See the separate selected-SKU audit (T-1035).
- Missing website evidence is unavailable, never an empty or zero-quality observation. Unknown website names retain positions and count as nonmatches: conservative mapped quality.
- Explicit relevant:false fallback cards count for display cardinality, not retrieval quality.

## Artifacts

- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1442-e2-a1/data/eval/label_audit.json`: SHA256 `e3ade437a85259d5d98079b1993486b6d8bcb9acd6509dca743d55628fbf0a5d`, 5076 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1442-e2-a1/data/index/products.json`: SHA256 `2e7c5762dcec25043ff1dfa635fc53862d6cf87865a8c4dce459f2a60e39d7dc`, 6832165 bytes
- `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1442-e2-a1/data/index/search.sqlite3`: SHA256 `a9701455170df7eed8f9b41edac4cfe5e9e46c12c7462bd53466205187095d5f`, 278528 bytes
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
- `tests/fixtures/feed_sample.xml`: SHA256 `33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678`, 4213999 bytes

## Reproduce

```sh
uv run python -m search.eval --split test --feed tests/fixtures/feed_sample.xml --output docs/qa/2026-11-27-0746/fixture-metrics.md --json-output docs/qa/2026-11-27-0746/fixture-metrics.json --latency-samples 1
```

Repeat `--baseline-cache PATH` to consume capture and genuine manual-import roots.
No website acquisition is performed. Do not tune against test or challenge.
