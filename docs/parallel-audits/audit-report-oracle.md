# T-1308 independent evaluation accounting audit

All ten regression instances pass. No new production defect was observed in
these bounded controls. These are **synthetic ranked observations over genuine
committed fixture rows**, not measurements of current search quality, customer
traffic, genuine website coverage or full-catalogue performance. T-1155 retains
the final integrated measurement responsibility.

Observed production revision: `e34b26438f4332638a120a73b070df3d977b3173`.
Regression commit: `f7612e9` (production code unchanged). On 2026-11-26,
`git fetch origin main && git merge --no-edit origin/main` returned
`Already up to date.` Runtime: CPython 3.15.0, Clang 21.0.0,
`macOS-26.6.2-arm64-arm-64bit-Mach-O`.

Only `tests/test_audit_report_oracle.py` and this report are owned/changed.
No production, configuration, frozen CSV/manifest, historical report, source
catalogue or baseline capture was edited. No server or network acquisition ran.

## Independent expectations and novel combinations

The existing `test_metrics.py`, `test_metric_boundary_oracle.py`, `test_eval.py`
and `test_compare_reports.py` were read first. The new combinations extend their
simple cutoff, short permutation and sparse-cohort controls into the following
specific cases. All caller orderings, flags and labels below are synthetic.

Metric vector order throughout is Hit@1, Recall@4, nDCG@10, MRR, empty rate,
four-card rate, intent accuracy. `null` means unavailable, never zero.
The frozen contract uses binary gains and acceptable-target success@4; it
does not define graded category/product gains or full-set recall. Synthetic
grade annotations deliberately cannot change that contract.

1. **Three acceptable families at strict ranks 4, 10, 11, tied scores and an
   inserted duplicate.** Use the first twelve fixture products in feed order;
   labels select indices 3, 9, 10. Insert a second copy of the first card at raw
   index 1. Expected DCG is `d4+d10`, IDCG is `1+d2+d3`, MRR is `1/4`, Hit is
   zero and Recall is one. The rank-11 hit contributes to neither cutoff-10
   nDCG nor the first-hit reciprocal. Display counts are 12 unique/13 raw/1
   duplicate. A large score edit leaves caller order authoritative.
2. **Reverse that tied order before inserting the duplicate.** Acceptable
   ranks become 2, 3, 9. DCG is `d2+d3+d9`, the same IDCG applies, and MRR is
   `1/2`. This simultaneously checks multiple judged hits, duplicate handling,
   tie ordering and the full strict ranking.
3. **Different real SKUs in one fallback-only displayed family.** AnyDesk's
   first fixture SKU is explicitly fallback, its second SKU explicitly retrieved;
   append three distinct Cyberprotect fallback families. First occurrence wins
   before filtering, so the later AnyDesk observation cannot rescue quality:
   `(0,0,0,0,0,1,1)`, with 4 unique/5 raw/1 duplicate. Swap the two observations
   as an altered control: expected `(1,1,1,1,0,1,1)`. SKU source data stay intact.
4. **Category vs vendor scope vs one product on the same five-family ranking.**
   Real category 1033 in this fixture comprises Retrospect followed here by the
   four Cyberprotect families. Category-only labels yield binary perfect quality
   and relevant-set size 5. Explicit four-family Cyberprotect labels plus category
   1033 override the broader category: Hit 0, Recall 1, MRR `1/2`, nDCG
   `(d2+d3+d4+d5)/(1+d2+d3+d4)`. A sole label for the last family gives Hit 0,
   Recall 0, MRR `1/5`, nDCG `d5`. Arbitrary synthetic grades `(3,0,1,2,9)` and
   an altered all-100 grade vector leave all judgments unchanged.
5. **Observed empty category with a known zero-size universe, missing target,
   observed no-answer empty set and unavailable observation together.** Only
   the first row supplies Hit/Recall/MRR zero. nDCG has no nonzero ideal and
   remains unavailable. Three observed rows supply cardinality and intent.
   Expected denominator vector `(1,1,0,1,3,3,3)`, metric coverage
   `(1/3,1/3,0,1/3,3/4,3/4,3/4)`. Every AC threshold verdict is unavailable
   because its eligible population lacks complete evidence.
6. **Real evaluator orchestration into a tiny report comparison.** Both sides
   contain answerable left/right and a no-answer row. Before: left is a hit,
   right empty; after: both are hits. Both no-answer observations are empty.
   Intent evidence is left+no-answer before and right+no-answer after. Quality
   averages independently move `1/2 -> 1`, with denominators 2 and deltas +1/2.
   Intent is `1 -> 1` with denominator 2 on each side, but different observed
   IDs suppress the delta. Empty rate moves `2/3 -> 1/3`; four-card rate stays
   zero. Real `WebsiteBaseline([], products)` has three unavailable observations,
   no paired website queries, blocked superiority and all website deltas null.
   The dataset name is `synthetic-audit`, so no v1/test headline is available.
7. **One-shot serialized CLI and a valid-digest false denominator control.**
   `python -m search.compare_reports SYNTHETIC-before.json SYNTHETIC-after.json
   --output comparison.md` exits 0 for the valid reports. Increment only the
   after engine MRR denominator and recompute its quality digest: expected exit
   1, incomparable status, no datasets/deltas and the exact reason
   `Invalid measured report: Denominator contradicts per-query evidence: mrr`.
   Both input files retain their bytes during each command.
8. **Rejected engine evidence is distinct from unavailable observation.**
   A real AnyDesk source card with synthetic `relevant: true`, count 1 is valid.
   Remove the count or replace boolean relevance with integer 1: expected
   `ValueError: Engine requires relevant_count and boolean card.relevant evidence`.
   Keep the true flag but understate count as 0: expected
   `ValueError: Engine relevant_count contradicts displayed retrieval cards`.
   Error controls are copied; the valid source/caller data remain intact.

Independent tabulated discounts used by assertions:
`d2=0.6309297535714575`, `d3=0.5`, `d4=0.43067655807339306`,
`d5=0.38685280723454163`, `d9=0.3010299956639812`,
`d10=0.2890648263178879`; `IDCG3=2.1309297535714578`,
`IDCG4=2.5616063116448506`. Expected values are not derived by calling
production metric helpers or copying published metrics.

## Entry points, reproducibility and checks

The new tests call `search.metrics.evaluate`, `search.eval.evaluate_split`,
`thresholds`, `validate_engine_response`, `search.compare_reports.compare_reports`
and its real subprocess CLI. Orchestration uses the real feed-backed
`LiteralBaseline` and real missing-cache `WebsiteBaseline`. Synthetic rankings
are caller inputs; no search function is monkeypatched. In-memory report
envelopes are labelled synthetic and contain freshly hashed inputs. Their
`products.json` role hashes the synthetic envelope's actual catalogue mapping;
it is not an assertion that a built index exists or a publication certificate.

Commands run from the checkout:

```text
uv run --offline --no-sync ruff check tests/test_audit_report_oracle.py
uv run --offline --no-sync pytest -q tests/test_audit_report_oracle.py
git fetch origin main && git merge --no-edit origin/main
bash scripts/check.sh
```

Focused result: ruff passed; **10 passed in 2.24s**, exit 0. Initial local test
construction called `LiteralBaseline` with the wrong signature; corrected the
test to pass the real fixture feed and catalogue, then reran all ten cases.
No checks were skipped, weakened or marked xfail. The successful canonical
check result is recorded below.

### Restart and merge verification

On 2026-11-26, both earlier canonical sessions were unavailable after runner
restarts; neither is claimed as a successful run. The resumed clean branch
contained test commit `f7612e9`, report commit `e75d9b9` and merge `29bbdc0`.
After `git fetch origin main && git merge origin/main`, the checked revision is
`9f7076085fa6393d6aec9bae2c0f7932742b6966`, incorporating upstream
`955b45e63fa8896894d4091d3faa5596225176c8`. Upstream adds optical-measurement
evidence and tests; this task still changes only its two owned paths.

All four captured source SHA-256 values below still match the merged checkout.
Read-only replay verified the 19 captured fixture SKU/URL/parameter rows and
all 12 saved result/status sections against fresh public entry-point calls.
The mixed-cohort capture includes every result section and omits only the
static `definitions` dictionary. The comparison capture includes every quality
metric/status and omits only the ancillary `latency` and `provenance` blocks.
The original observations and source bytes remain unchanged.

A fresh unfiltered `bash scripts/check.sh` was started at the merged revision:
Ruff passed and pytest collected 4,590 tests, including the ten dedicated audit
instances. It completed on 2026-11-26 at approximately 20:22 UTC with exit 0:

```text
All checks passed!
platform darwin -- Python 3.15.0, pytest-9.2.0, pluggy-1.7.0
collected 4590 items
4590 passed, 1 warning in 683.58s (0:11:23)
exit_code: 0
```

The warning is FastAPI/Starlette's dependency deprecation notice about `httpx`
in `TestClient`. The run used the complete merged source/test tree, without
filters or disabled checks. Only this report's documentation changed after
the command started. Whole owned-path diff review and `git diff --check`
passed. No server was left running.

A1 evidence: independent expectations above match public outputs/statuses below;
ten regression instances include positive, altered and rejected controls.
A2 evidence: fresh-checkout regressions use only committed fixture input and
temporary CLI output; assertions protect source/caller values and CLI input
bytes; unfiltered canonical result is recorded below.

## Captured relevant output and source identities

The following JSON captures all per-query metric records for the ranked
controls, mixed-cohort summary/thresholds, every engine/naive/website comparison
metric, rejected-control statuses and the source SKU/URL/parameter identities.
Definitions are those of the pinned metric implementation. Full synthetic
caller inputs are constructed explicitly in the dedicated test file. These
outputs are accounting observations, not full-population claims.

### capture

```json
{
  "elapsed_seconds": 1.250115,
  "revision": "f7612e9f2380611c568b9fdcbda5b816ea02676e",
  "runtime": "3.15.0",
  "sha256": {
    "src/search/compare_reports.py": "3aa701110bf293837a6a973dbb20ba6f16f3fca3e8fd504d11728119def09947",
    "src/search/eval.py": "d0336af9497f6ebd5e0bcd1b535a0ef6e08fb3334da1159cb06c7fac5afb5524",
    "src/search/metrics.py": "ab6b0ff3a6dd7df1f8c1084e3beb87137a4ca6c07db598ae1e5dec6d5eb63fcb",
    "tests/fixtures/feed_sample.xml": "33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678"
  },
  "utc": "2026-11-26T19:45:55.375366+00:00"
}
```

### source_cards

```json
[
  {"category_ids": ["127"], "name": "Adobe InCopy", "params": [{"name": "Срок действия", "unit": null, "value": "12 мес."}, {"name": "Способ доставки", "unit": null, "value": "Электронный"}, {"name": "Тип лицензии", "unit": null, "value": "Подписка"}, {"name": "Лицензионная программа", "unit": null, "value": "VIP"}, {"name": "Тип организации", "unit": null, "value": "Коммерческая"}, {"name": "Язык интерфейса", "unit": null, "value": "Русская версия"}, {"name": "Язык интерфейса", "unit": null, "value": "Мультиязычный"}, {"name": "Пользователь", "unit": null, "value": "Физлицо"}, {"name": "Тип продукта", "unit": null, "value": "софт"}, {"name": "Тип поставки", "unit": null, "value": "электронная"}], "product_key": "group:556", "score": 7, "selected_sku": "504", "url": "https://store.softline.ru/adobe/65272676ba01a12-504/"},
  {"category_ids": ["127"], "name": "ContentReader PDF 15 Standard", "params": [{"name": "Способ доставки", "unit": null, "value": "Электронный"}, {"name": "Тип лицензии", "unit": null, "value": "Полная версия"}, {"name": "Срок действия", "unit": null, "value": "12 мес."}, {"name": "Тип организации", "unit": null, "value": "Некоммерческая"}, {"name": "Пользователь", "unit": null, "value": "Физлицо"}, {"name": "Назначение", "unit": null, "value": "Средний и малый бизнес"}, {"name": "Язык интерфейса", "unit": null, "value": "Английский"}, {"name": "Тип продукта", "unit": null, "value": "софт"}, {"name": "Тип поставки", "unit": null, "value": "электронная"}], "product_key": "group:205517", "score": 7, "selected_sku": "324027", "url": "https://store.softline.ru/contentai/cr15-1s1w01-324027/"},
  {"category_ids": ["127"], "name": "ContentReader PDF 15 Corporate", "params": [{"name": "Способ доставки", "unit": null, "value": "Электронный"}, {"name": "Тип лицензии", "unit": null, "value": "Полная версия"}, {"name": "Тип организации", "unit": null, "value": "Коммерческая"}, {"name": "Срок действия", "unit": null, "value": "12 мес."}, {"name": "Язык интерфейса", "unit": null, "value": "Английский"}, {"name": "Назначение", "unit": null, "value": "Для офиса"}, {"name": "Назначение", "unit": null, "value": "Средний и малый бизнес"}, {"name": "Пользователь", "unit": null, "value": "Физлицо"}, {"name": "Тип продукта", "unit": null, "value": "софт"}, {"name": "Тип поставки", "unit": null, "value": "электронная"}], "product_key": "group:205543", "score": 7, "selected_sku": "324029", "url": "https://store.softline.ru/contentai/cr15-3s1w01-324029/"},
  {"category_ids": ["127"], "name": "ContentReader PDF 16 Standard", "params": [{"name": "Способ доставки", "unit": null, "value": "Электронный"}, {"name": "Тип организации", "unit": null, "value": "Коммерческая"}, {"name": "Тип лицензии", "unit": null, "value": "Подписка"}, {"name": "Срок действия", "unit": null, "value": "12 мес."}, {"name": "Пользователь", "unit": null, "value": "Физлицо"}, {"name": "Назначение", "unit": null, "value": "Для дома"}, {"name": "Тип продукта", "unit": null, "value": "софт"}, {"name": "Тип поставки", "unit": null, "value": "электронная"}], "product_key": "group:433206", "score": 7, "selected_sku": "525822", "url": "https://store.softline.ru/contentai/cr16-sds1-525822/"},
  {"category_ids": ["127"], "name": "ContentReader PDF 16 Corporate", "params": [{"name": "Способ доставки", "unit": null, "value": "Электронный"}, {"name": "Тип организации", "unit": null, "value": "Коммерческая"}, {"name": "Тип продукта", "unit": null, "value": "софт"}, {"name": "Тип поставки", "unit": null, "value": "электронная"}], "product_key": "group:433210", "score": 7, "selected_sku": "525824", "url": "https://store.softline.ru/contentai/cr16-cds1-525824/"},
  {"category_ids": ["180"], "name": "Adobe Acrobat Standard", "params": [{"name": "Срок действия", "unit": null, "value": "12 мес."}, {"name": "Способ доставки", "unit": null, "value": "Электронный"}, {"name": "Тип лицензии", "unit": null, "value": "Продление"}, {"name": "Лицензионная программа", "unit": null, "value": "VIP"}, {"name": "Тип организации", "unit": null, "value": "Коммерческая"}, {"name": "Язык интерфейса", "unit": null, "value": "Русская версия"}, {"name": "Пользователь", "unit": null, "value": "Физлицо"}, {"name": "Тип продукта", "unit": null, "value": "софт"}, {"name": "Тип поставки", "unit": null, "value": "электронная"}], "product_key": "group:437", "score": 7, "selected_sku": "444", "url": "https://store.softline.ru/adobe/65234087ba01a12-444/"},
  {"category_ids": ["3101"], "name": "C360 Multi-Forms for Microsoft Dynamics CRM 4.0", "params": [{"name": "Способ доставки", "unit": null, "value": "Электронный"}, {"name": "Тип продукта", "unit": null, "value": "софт"}, {"name": "Тип поставки", "unit": null, "value": "электронная"}], "product_key": "group:12018", "score": 7, "selected_sku": "14532", "url": "https://store.softline.ru/c360-solutions-incorporated/-14532/"},
  {"category_ids": ["2942"], "name": "KWizCom Forms", "params": [{"name": "Способ доставки", "unit": null, "value": "Электронный"}, {"name": "Тип лицензии", "unit": null, "value": "Полная версия"}, {"name": "Тип организации", "unit": null, "value": "Коммерческая"}, {"name": "Тип продукта", "unit": null, "value": "софт"}, {"name": "Тип поставки", "unit": null, "value": "электронная"}], "product_key": "group:229471", "score": 7, "selected_sku": "275933", "url": "https://store.softline.ru/kwizcom-corporation/ksfe-std-275933/"},
  {"category_ids": ["180"], "name": "ContentReader PDF 15 Business", "params": [{"name": "Срок действия", "unit": null, "value": "12 мес."}, {"name": "Способ доставки", "unit": null, "value": "Электронный"}, {"name": "Тип лицензии", "unit": null, "value": "Полная версия"}, {"name": "Тип организации", "unit": null, "value": "Коммерческая"}, {"name": "Тип продукта", "unit": null, "value": "софт"}, {"name": "Тип поставки", "unit": null, "value": "электронная"}], "product_key": "group:205525", "score": 7, "selected_sku": "324024", "url": "https://store.softline.ru/contentai/cr15-2p1v03-324024/"},
  {"category_ids": ["180"], "name": "Stimulsoft Forms.WEB", "params": [{"name": "Способ доставки", "unit": null, "value": "Электронный"}, {"name": "Срок действия", "unit": null, "value": "бессрочная"}, {"name": "Тип организации", "unit": null, "value": "Коммерческая"}, {"name": "Тип лицензии", "unit": null, "value": "Полная версия"}, {"name": "Тип продукта", "unit": null, "value": "софт"}, {"name": "Тип поставки", "unit": null, "value": "электронная"}], "product_key": "group:370848", "score": 7, "selected_sku": "448774", "url": "https://store.softline.ru/stimulsoft/-448774/"},
  {"category_ids": ["180"], "name": "Stimulsoft PDF Forms", "params": [{"name": "Способ доставки", "unit": null, "value": "Электронный"}, {"name": "Тип организации", "unit": null, "value": "Коммерческая"}, {"name": "Тип лицензии", "unit": null, "value": "Полная версия"}, {"name": "Тип продукта", "unit": null, "value": "софт"}, {"name": "Тип поставки", "unit": null, "value": "электронная"}], "product_key": "group:378725", "score": 7, "selected_sku": "457942", "url": "https://store.softline.ru/stimulsoft/-457942/"},
  {"category_ids": ["180"], "name": "ContentReader PDF 16 Business", "params": [{"name": "Способ доставки", "unit": null, "value": "Электронный"}, {"name": "Тип лицензии", "unit": null, "value": "Подписка"}, {"name": "Тип организации", "unit": null, "value": "Коммерческая"}, {"name": "Срок действия", "unit": null, "value": "12 мес."}, {"name": "Тип продукта", "unit": null, "value": "софт"}, {"name": "Тип поставки", "unit": null, "value": "электронная"}], "product_key": "group:433180", "score": 7, "selected_sku": "525816", "url": "https://store.softline.ru/contentai/cr16-bcs1-v11-525816/"},
  {"category_ids": ["1033"], "name": "Retrospect for Windows", "params": [{"name": "Способ доставки", "unit": null, "value": "Электронный"}, {"name": "Тип лицензии", "unit": null, "value": "Полная версия"}, {"name": "Тип продукта", "unit": null, "value": "софт"}, {"name": "Тип поставки", "unit": null, "value": "электронная"}], "product_key": "group:158326", "score": 7, "selected_sku": "246022", "url": "https://store.softline.ru/retrospect/bcx16r1wn-246022/"},
  {"category_ids": ["1033"], "name": "Кибер Бэкап Стандартная редакция", "params": [{"name": "Способ доставки", "unit": null, "value": "Электронный"}, {"name": "Срок действия", "unit": null, "value": "бессрочная"}, {"name": "Тип лицензии", "unit": null, "value": "Полная версия"}, {"name": "Тип лицензии", "unit": null, "value": "Техподдержка"}, {"name": "Тип организации", "unit": null, "value": "Коммерческая"}, {"name": "Пользователь", "unit": null, "value": "Юрлицо"}, {"name": "Тип продукта", "unit": null, "value": "софт"}, {"name": "Тип поставки", "unit": null, "value": "электронная"}], "product_key": "group:173614", "score": 7, "selected_sku": "418697", "url": "https://store.softline.ru/cyberprotect/ps16nl-418697/"},
  {"category_ids": ["1033"], "name": "Кибер Бэкап Расширенная редакция", "params": [{"name": "Способ доставки", "unit": null, "value": "Электронный"}, {"name": "Срок действия", "unit": null, "value": "бессрочная"}, {"name": "Тип лицензии", "unit": null, "value": "Полная версия"}, {"name": "Тип организации", "unit": null, "value": "Коммерческая"}, {"name": "Пользователь", "unit": null, "value": "Юрлицо"}, {"name": "Тип продукта", "unit": null, "value": "софт"}, {"name": "Тип поставки", "unit": null, "value": "электронная"}], "product_key": "group:173615", "score": 7, "selected_sku": "418698", "url": "https://store.softline.ru/cyberprotect/pa16nl-418698/"},
  {"category_ids": ["1033"], "name": "Кибер Бэкап Облачный", "params": [{"name": "Способ доставки", "unit": null, "value": "Электронный"}, {"name": "Срок действия", "unit": null, "value": "бессрочная"}, {"name": "Тип лицензии", "unit": null, "value": "Полная версия"}, {"name": "Тип организации", "unit": null, "value": "Коммерческая"}, {"name": "Тип продукта", "unit": null, "value": "софт"}, {"name": "Тип поставки", "unit": null, "value": "электронная"}], "product_key": "group:442025", "score": 7, "selected_sku": "536456", "url": "https://store.softline.ru/cyberprotect/speam1-536456/"},
  {"category_ids": ["1033"], "name": "Кибер Бэкап Старт", "params": [{"name": "Способ доставки", "unit": null, "value": "Электронный"}, {"name": "Тип организации", "unit": null, "value": "Коммерческая"}, {"name": "Тип лицензии", "unit": null, "value": "Подписка"}, {"name": "Срок действия", "unit": null, "value": "12 мес."}, {"name": "Тип продукта", "unit": null, "value": "софт"}, {"name": "Тип поставки", "unit": null, "value": "электронная"}], "product_key": "group:444870", "score": 7, "selected_sku": "539763", "url": "https://store.softline.ru/cyberprotect/bss1pc0gb-1y-sub-539763/"},
  {"category_ids": ["327030"], "name": "AnyDesk", "params": [{"name": "Тип организации", "unit": null, "value": "Коммерческая"}, {"name": "Тип лицензии", "unit": null, "value": "Полная версия"}, {"name": "Способ доставки", "unit": null, "value": "Электронный"}, {"name": "Срок действия", "unit": null, "value": "12 мес."}, {"name": "Тип продукта", "unit": null, "value": "софт"}, {"name": "Тип поставки", "unit": null, "value": "электронная"}], "product_key": "group:306539", "score": 7, "selected_sku": "402265", "url": "https://store.softline.ru/anydesk/-402265/"},
  {"category_ids": ["327030"], "name": "AnyDesk", "params": [{"name": "Тип организации", "unit": null, "value": "Коммерческая"}, {"name": "Тип лицензии", "unit": null, "value": "Полная версия"}, {"name": "Способ доставки", "unit": null, "value": "Электронный"}, {"name": "Срок действия", "unit": null, "value": "12 мес."}, {"name": "Тип продукта", "unit": null, "value": "софт"}, {"name": "Тип поставки", "unit": null, "value": "электронная"}], "product_key": "group:306539", "score": 7, "selected_sku": "402266", "url": "https://store.softline.ru/anydesk/-402266/"}
]
```

### tail_forward

```json
{
  "answerable": true,
  "duplicate_count": 1,
  "empty_rate": 0.0,
  "expected_intent": "product",
  "four_card_rate": 1.0,
  "hit_at_1": 0.0,
  "intent_accuracy": 1.0,
  "mrr": 0.25,
  "ndcg_at_10": 0.33775931993299535,
  "observed": true,
  "phenomena": [
    "audit"
  ],
  "query_id": "tail",
  "raw_result_count": 13,
  "recall_at_4": 1.0,
  "relevance_status": "available",
  "relevant_set_size": 3,
  "result_count": 12,
  "target": "product_keys"
}
```

### tail_reverse

```json
{
  "answerable": true,
  "duplicate_count": 1,
  "empty_rate": 0.0,
  "expected_intent": "product",
  "four_card_rate": 1.0,
  "hit_at_1": 0.0,
  "intent_accuracy": 1.0,
  "mrr": 0.5,
  "ndcg_at_10": 0.6719882468370725,
  "observed": true,
  "phenomena": [
    "audit"
  ],
  "query_id": "tail",
  "raw_result_count": 13,
  "recall_at_4": 1.0,
  "relevance_status": "available",
  "relevant_set_size": 3,
  "result_count": 12,
  "target": "product_keys"
}
```

### fallback_first

```json
{
  "answerable": true,
  "duplicate_count": 1,
  "empty_rate": 0.0,
  "expected_intent": "product",
  "four_card_rate": 1.0,
  "hit_at_1": 0.0,
  "intent_accuracy": 1.0,
  "mrr": 0.0,
  "ndcg_at_10": 0.0,
  "observed": true,
  "phenomena": [
    "audit"
  ],
  "query_id": "fallback",
  "raw_result_count": 5,
  "recall_at_4": 0.0,
  "relevance_status": "available",
  "relevant_set_size": 1,
  "result_count": 4,
  "target": "product_keys"
}
```

### fallback_swapped

```json
{
  "answerable": true,
  "duplicate_count": 1,
  "empty_rate": 0.0,
  "expected_intent": "product",
  "four_card_rate": 1.0,
  "hit_at_1": 1.0,
  "intent_accuracy": 1.0,
  "mrr": 1.0,
  "ndcg_at_10": 1.0,
  "observed": true,
  "phenomena": [
    "audit"
  ],
  "query_id": "fallback",
  "raw_result_count": 5,
  "recall_at_4": 1.0,
  "relevance_status": "available",
  "relevant_set_size": 1,
  "result_count": 4,
  "target": "product_keys"
}
```

### category_scope

```json
{
  "category": {
    "answerable": true,
    "duplicate_count": 0,
    "empty_rate": 0.0,
    "expected_intent": "product",
    "four_card_rate": 1.0,
    "hit_at_1": 1.0,
    "intent_accuracy": 1.0,
    "mrr": 1.0,
    "ndcg_at_10": 1.0,
    "observed": true,
    "phenomena": [
      "audit"
    ],
    "query_id": "category",
    "raw_result_count": 5,
    "recall_at_4": 1.0,
    "relevance_status": "available",
    "relevant_set_size": 5,
    "result_count": 5,
    "target": "category"
  },
  "single": {
    "answerable": true,
    "duplicate_count": 0,
    "empty_rate": 0.0,
    "expected_intent": "product",
    "four_card_rate": 1.0,
    "hit_at_1": 0.0,
    "intent_accuracy": 1.0,
    "mrr": 0.2,
    "ndcg_at_10": 0.38685280723454163,
    "observed": true,
    "phenomena": [
      "audit"
    ],
    "query_id": "single",
    "raw_result_count": 5,
    "recall_at_4": 0.0,
    "relevance_status": "available",
    "relevant_set_size": 1,
    "result_count": 5,
    "target": "product_keys"
  },
  "vendor": {
    "answerable": true,
    "duplicate_count": 0,
    "empty_rate": 0.0,
    "expected_intent": "product",
    "four_card_rate": 1.0,
    "hit_at_1": 0.0,
    "intent_accuracy": 1.0,
    "mrr": 0.5,
    "ndcg_at_10": 0.7606395682357036,
    "observed": true,
    "phenomena": [
      "audit"
    ],
    "query_id": "vendor",
    "raw_result_count": 5,
    "recall_at_4": 1.0,
    "relevance_status": "available",
    "relevant_set_size": 4,
    "result_count": 5,
    "target": "product_keys"
  }
}
```

### mixed_empty

```json
{
  "aggregate": {
    "counts": {
      "answerable": 3,
      "answerable_observed": 2,
      "no_answer": 1,
      "observed": 3,
      "queries": 4,
      "unavailable": 1
    },
    "coverage": 0.75,
    "denominators": {
      "empty_rate": 3,
      "four_card_rate": 3,
      "hit_at_1": 1,
      "intent_accuracy": 3,
      "mrr": 1,
      "ndcg_at_10": 0,
      "recall_at_4": 1
    },
    "empty_rate": 1.0,
    "four_card_rate": 0.0,
    "hit_at_1": 0.0,
    "intent_accuracy": 1.0,
    "metric_coverage": {
      "empty_rate": 0.75,
      "four_card_rate": 0.75,
      "hit_at_1": 0.3333333333333333,
      "intent_accuracy": 0.75,
      "mrr": 0.3333333333333333,
      "ndcg_at_10": 0.0,
      "recall_at_4": 0.3333333333333333
    },
    "mrr": 0.0,
    "ndcg_at_10": null,
    "recall_at_4": 0.0
  },
  "per_phenomenon": {
    "audit": {
      "counts": {
        "answerable": 3,
        "answerable_observed": 2,
        "no_answer": 1,
        "observed": 3,
        "queries": 4,
        "unavailable": 1
      },
      "coverage": 0.75,
      "denominators": {
        "empty_rate": 3,
        "four_card_rate": 3,
        "hit_at_1": 1,
        "intent_accuracy": 3,
        "mrr": 1,
        "ndcg_at_10": 0,
        "recall_at_4": 1
      },
      "empty_rate": 1.0,
      "four_card_rate": 0.0,
      "hit_at_1": 0.0,
      "intent_accuracy": 1.0,
      "metric_coverage": {
        "empty_rate": 0.75,
        "four_card_rate": 0.75,
        "hit_at_1": 0.3333333333333333,
        "intent_accuracy": 0.75,
        "mrr": 0.3333333333333333,
        "ndcg_at_10": 0.0,
        "recall_at_4": 0.3333333333333333
      },
      "mrr": 0.0,
      "ndcg_at_10": null,
      "recall_at_4": 0.0
    }
  },
  "per_query": {
    "empty-category": {
      "answerable": true,
      "duplicate_count": 0,
      "empty_rate": 1.0,
      "expected_intent": "product",
      "four_card_rate": 0.0,
      "hit_at_1": 0.0,
      "intent_accuracy": 1.0,
      "mrr": 0.0,
      "ndcg_at_10": null,
      "observed": true,
      "phenomena": [
        "audit"
      ],
      "query_id": "empty-category",
      "raw_result_count": 0,
      "recall_at_4": 0.0,
      "relevance_status": "available",
      "relevant_set_size": 0,
      "result_count": 0,
      "target": "category"
    },
    "missing-target": {
      "answerable": true,
      "duplicate_count": 0,
      "empty_rate": 1.0,
      "expected_intent": "product",
      "four_card_rate": 0.0,
      "hit_at_1": null,
      "intent_accuracy": 1.0,
      "mrr": null,
      "ndcg_at_10": null,
      "observed": true,
      "phenomena": [
        "audit"
      ],
      "query_id": "missing-target",
      "raw_result_count": 0,
      "recall_at_4": null,
      "relevance_status": "missing_target",
      "relevant_set_size": null,
      "result_count": 0,
      "target": null
    },
    "no-answer": {
      "answerable": false,
      "duplicate_count": 0,
      "empty_rate": 1.0,
      "expected_intent": "unknown",
      "four_card_rate": 0.0,
      "hit_at_1": null,
      "intent_accuracy": 1.0,
      "mrr": null,
      "ndcg_at_10": null,
      "observed": true,
      "phenomena": [
        "audit"
      ],
      "query_id": "no-answer",
      "raw_result_count": 0,
      "recall_at_4": null,
      "relevance_status": "no_answer",
      "relevant_set_size": null,
      "result_count": 0,
      "target": null
    },
    "unavailable": {
      "answerable": true,
      "duplicate_count": null,
      "empty_rate": null,
      "expected_intent": "product",
      "four_card_rate": null,
      "hit_at_1": null,
      "intent_accuracy": null,
      "mrr": null,
      "ndcg_at_10": null,
      "observed": false,
      "phenomena": [
        "audit"
      ],
      "query_id": "unavailable",
      "raw_result_count": null,
      "recall_at_4": null,
      "relevance_status": "unavailable",
      "relevant_set_size": null,
      "result_count": null,
      "target": null
    }
  }
}
```

### thresholds

```json
{
  "empty_rate": {
    "coverage": 0.75,
    "denominator": 3,
    "passed": null,
    "target": 0,
    "value": 1.0
  },
  "four_card_rate": {
    "coverage": 0.75,
    "denominator": 3,
    "passed": null,
    "target": 1,
    "value": 0.0
  },
  "hit_at_1": {
    "coverage": 0.3333333333333333,
    "denominator": 1,
    "passed": null,
    "target": 0.8,
    "value": 0.0
  },
  "intent_accuracy": {
    "coverage": 0.75,
    "denominator": 3,
    "passed": null,
    "target": 0.9,
    "value": 1.0
  },
  "recall_at_4": {
    "coverage": 0.3333333333333333,
    "denominator": 1,
    "passed": null,
    "target": 0.9,
    "value": 0.0
  }
}
```

### comparison

```json
{
  "datasets": {
    "synthetic-audit": {
      "test": {
        "population": 3,
        "systems": {
          "engine": {
            "empty_rate": {
              "after": 0.3333333333333333,
              "before": 0.6666666666666666,
              "coverage_after": 1.0,
              "coverage_before": 1.0,
              "delta": -0.3333333333333333,
              "denominator_after": 3,
              "denominator_before": 3,
              "status": "measured"
            },
            "four_card_rate": {
              "after": 0.0,
              "before": 0.0,
              "coverage_after": 1.0,
              "coverage_before": 1.0,
              "delta": 0.0,
              "denominator_after": 3,
              "denominator_before": 3,
              "status": "measured"
            },
            "hit_at_1": {
              "after": 1.0,
              "before": 0.5,
              "coverage_after": 1.0,
              "coverage_before": 1.0,
              "delta": 0.5,
              "denominator_after": 2,
              "denominator_before": 2,
              "status": "measured"
            },
            "intent_accuracy": {
              "after": 1.0,
              "before": 1.0,
              "coverage_after": 0.6666666666666666,
              "coverage_before": 0.6666666666666666,
              "delta": null,
              "denominator_after": 2,
              "denominator_before": 2,
              "status": "different observations"
            },
            "mrr": {
              "after": 1.0,
              "before": 0.5,
              "coverage_after": 1.0,
              "coverage_before": 1.0,
              "delta": 0.5,
              "denominator_after": 2,
              "denominator_before": 2,
              "status": "measured"
            },
            "ndcg_at_10": {
              "after": 1.0,
              "before": 0.5,
              "coverage_after": 1.0,
              "coverage_before": 1.0,
              "delta": 0.5,
              "denominator_after": 2,
              "denominator_before": 2,
              "status": "measured"
            },
            "recall_at_4": {
              "after": 1.0,
              "before": 0.5,
              "coverage_after": 1.0,
              "coverage_before": 1.0,
              "delta": 0.5,
              "denominator_after": 2,
              "denominator_before": 2,
              "status": "measured"
            }
          },
          "naive": {
            "empty_rate": {
              "after": 1.0,
              "before": 1.0,
              "coverage_after": 1.0,
              "coverage_before": 1.0,
              "delta": 0.0,
              "denominator_after": 3,
              "denominator_before": 3,
              "status": "measured"
            },
            "four_card_rate": {
              "after": 0.0,
              "before": 0.0,
              "coverage_after": 1.0,
              "coverage_before": 1.0,
              "delta": 0.0,
              "denominator_after": 3,
              "denominator_before": 3,
              "status": "measured"
            },
            "hit_at_1": {
              "after": 0.0,
              "before": 0.0,
              "coverage_after": 1.0,
              "coverage_before": 1.0,
              "delta": 0.0,
              "denominator_after": 2,
              "denominator_before": 2,
              "status": "measured"
            },
            "intent_accuracy": {
              "after": null,
              "before": null,
              "coverage_after": 0.0,
              "coverage_before": 0.0,
              "delta": null,
              "denominator_after": 0,
              "denominator_before": 0,
              "status": "unavailable"
            },
            "mrr": {
              "after": 0.0,
              "before": 0.0,
              "coverage_after": 1.0,
              "coverage_before": 1.0,
              "delta": 0.0,
              "denominator_after": 2,
              "denominator_before": 2,
              "status": "measured"
            },
            "ndcg_at_10": {
              "after": 0.0,
              "before": 0.0,
              "coverage_after": 1.0,
              "coverage_before": 1.0,
              "delta": 0.0,
              "denominator_after": 2,
              "denominator_before": 2,
              "status": "measured"
            },
            "recall_at_4": {
              "after": 0.0,
              "before": 0.0,
              "coverage_after": 1.0,
              "coverage_before": 1.0,
              "delta": 0.0,
              "denominator_after": 2,
              "denominator_before": 2,
              "status": "measured"
            }
          },
          "website": {
            "empty_rate": {
              "after": null,
              "before": null,
              "coverage_after": 0.0,
              "coverage_before": 0.0,
              "delta": null,
              "denominator_after": 0,
              "denominator_before": 0,
              "status": "unavailable"
            },
            "four_card_rate": {
              "after": null,
              "before": null,
              "coverage_after": 0.0,
              "coverage_before": 0.0,
              "delta": null,
              "denominator_after": 0,
              "denominator_before": 0,
              "status": "unavailable"
            },
            "hit_at_1": {
              "after": null,
              "before": null,
              "coverage_after": 0.0,
              "coverage_before": 0.0,
              "delta": null,
              "denominator_after": 0,
              "denominator_before": 0,
              "status": "unavailable"
            },
            "intent_accuracy": {
              "after": null,
              "before": null,
              "coverage_after": 0.0,
              "coverage_before": 0.0,
              "delta": null,
              "denominator_after": 0,
              "denominator_before": 0,
              "status": "unavailable"
            },
            "mrr": {
              "after": null,
              "before": null,
              "coverage_after": 0.0,
              "coverage_before": 0.0,
              "delta": null,
              "denominator_after": 0,
              "denominator_before": 0,
              "status": "unavailable"
            },
            "ndcg_at_10": {
              "after": null,
              "before": null,
              "coverage_after": 0.0,
              "coverage_before": 0.0,
              "delta": null,
              "denominator_after": 0,
              "denominator_before": 0,
              "status": "unavailable"
            },
            "recall_at_4": {
              "after": null,
              "before": null,
              "coverage_after": 0.0,
              "coverage_before": 0.0,
              "delta": null,
              "denominator_after": 0,
              "denominator_before": 0,
              "status": "unavailable"
            }
          }
        }
      }
    }
  },
  "headline": "v1/test",
  "headline_available": false,
  "reasons": [],
  "schema_version": 1,
  "status": "comparable"
}
```

### eval_website_evidence

```json
{
  "mapped_results": 0,
  "per_query": {
    "left": {
      "mapped": 0,
      "results": 0,
      "status": "unavailable_missing"
    },
    "no-answer": {
      "mapped": 0,
      "results": 0,
      "status": "unavailable_missing"
    },
    "right": {
      "mapped": 0,
      "results": 0,
      "status": "unavailable_missing"
    }
  },
  "raw_results": 0,
  "statuses": {
    "unavailable_missing": 3
  }
}
```

### eval_website_comparison

```json
{
  "baseline": {
    "counts": {
      "answerable": 0,
      "answerable_observed": 0,
      "no_answer": 0,
      "observed": 0,
      "queries": 0,
      "unavailable": 0
    },
    "coverage": null,
    "denominators": {
      "empty_rate": 0,
      "four_card_rate": 0,
      "hit_at_1": 0,
      "intent_accuracy": 0,
      "mrr": 0,
      "ndcg_at_10": 0,
      "recall_at_4": 0
    },
    "empty_rate": null,
    "four_card_rate": null,
    "hit_at_1": null,
    "intent_accuracy": null,
    "metric_coverage": {
      "empty_rate": null,
      "four_card_rate": null,
      "hit_at_1": null,
      "intent_accuracy": null,
      "mrr": null,
      "ndcg_at_10": null,
      "recall_at_4": null
    },
    "mrr": null,
    "ndcg_at_10": null,
    "recall_at_4": null
  },
  "better_hit_and_recall": false,
  "delta": {
    "hit_at_1": null,
    "mrr": null,
    "ndcg_at_10": null,
    "recall_at_4": null
  },
  "engine": {
    "counts": {
      "answerable": 0,
      "answerable_observed": 0,
      "no_answer": 0,
      "observed": 0,
      "queries": 0,
      "unavailable": 0
    },
    "coverage": null,
    "denominators": {
      "empty_rate": 0,
      "four_card_rate": 0,
      "hit_at_1": 0,
      "intent_accuracy": 0,
      "mrr": 0,
      "ndcg_at_10": 0,
      "recall_at_4": 0
    },
    "empty_rate": null,
    "four_card_rate": null,
    "hit_at_1": null,
    "intent_accuracy": null,
    "metric_coverage": {
      "empty_rate": null,
      "four_card_rate": null,
      "hit_at_1": null,
      "intent_accuracy": null,
      "mrr": null,
      "ndcg_at_10": null,
      "recall_at_4": null
    },
    "mrr": null,
    "ndcg_at_10": null,
    "recall_at_4": null
  },
  "observed_test_snapshots": 0,
  "paired_queries": 0,
  "reason": "Superiority unsupported: need >=100 actual test snapshots and complete unique name mapping; unavailable records are excluded",
  "status": "blocked",
  "superiority_established": false
}
```

### rehashed_denominator_error

```json
{
  "datasets": {},
  "headline": "v1/test",
  "reasons": [
    "Invalid measured report: Denominator contradicts per-query evidence: mrr"
  ],
  "schema_version": 1,
  "status": "incomparable"
}
```

### engine_validation

```json
{
  "missing-count": {
    "exception": "ValueError",
    "message": "Engine requires relevant_count and boolean card.relevant evidence",
    "status": "rejected"
  },
  "nonbool-flag": {
    "exception": "ValueError",
    "message": "Engine requires relevant_count and boolean card.relevant evidence",
    "status": "rejected"
  },
  "understated-count": {
    "exception": "ValueError",
    "message": "Engine relevant_count contradicts displayed retrieval cards",
    "status": "rejected"
  },
  "valid": {
    "return": null,
    "status": "accepted"
  }
}
```
