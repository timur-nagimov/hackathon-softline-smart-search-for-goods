# Negation and compound query audit — 2026-11-26

T-1218; independent audit of SPEC F2/F3, AC-2/AC-5 and organizer2168/2169.
This is a dated failure report, not evidence that negation support is complete.
Implementation belongs to formal dependencies **T-1232** (understand/rank, including
fallback) and **T-1233** (recommendation/API/UI assembly). No production code, knowledge,
schema or frozen labels were edited. No xfail, skip or weakened production assertion.

## Scope and source

Sixteen newly authored RU/EN queries call public `understand`, public `search`
and actual `GET /search` through FastAPI TestClient. No lasting server, network
acquisition, LLM key, full-feed measurement or held-out query inspection is involved.
Inputs are ordinary local fixture/knowledge files; fixture is not a symlink.
The fixture SHA is checked against independently supplied feed_provenance.json.
The full-feed hash below is provenance only: this audit consumes the genuine fixture,
not a locally verified complete feed/index.

Source URL: https://drive.usercontent.google.com/download?id=1l0PIJWQ6u7nwymZhp-A2tVTTkg7ugg2E&export=download&confirm=t
Source observation date: **2026-11-25 14:12**.
Full feed expected SHA-256: `27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148`.
Actual fixture SHA-256: `33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678` (2,263 offers; 348 products).

Server expectations come from original product type `электроника` and categories
86563 (Rack-серверы) / 87268 (microservers), rather than incidental mentions of
server in software descriptions. Negated antivirus excludes the specific sourced
category paths beginning “Антивирусы для”; it does not exclude the entire security
root. Vendor exclusions compare original catalogue identity mapped to the normalized
vendor field: Microsoft Corporation / Лаборатория Касперского. A product mentioning
Microsoft Office or Kaspersky in its name does not thereby acquire that vendor:
group124091 is Kaspersky, and group123659 is Смарт-Cофт.

Real non-Microsoft office witnesses include Р7-Офис group222227, SKU267672,
and МойОфис group344604, SKU420216, both under Офисные программы. All exclusions
apply to every displayed result and recommendation, including fallback cards;
the catalogue contains at least four allowed products. The lead explicitly agreed
this oracle in message2236. “Не только” / “not only” deliberately has no exclusion.
No unspecified price, edition or purchase status is inferred.

Positive constraint witnesses are independent of production constraint parsing:
CSP SKU411620 explicitly names version5.0 and has Срок действия=12 мес.;
KSOS SKU248972 explicitly names 5 ПК and 1 год, with Срок действия=12 мес.
Cross-grade purchase terms are retained as original evidence, without treating them
as requested new/renewal status. The tests accept any genuine selected SKU with the
required explicit source fields, rather than demanding these particular examples.

## Current observations

Observed at **2026-11-26T17:12:45.304055+00:00**, fixed commit `219061124b4449bbcaa71c35fafa084dcd474bef`.
Python **3.15.0**, uv **uv 0.13.8 (3d97a6aad 2026-11-12 aarch64-apple-darwin)**.
Current generated conclusion: **fail; 16 cases, 9 passing,
7 failing**. Retrieval/constraint projections agree between public search
and HTTP; API intentionally enriches badges and recommendations, so full payload
equality is not assumed. Both actual payload digests and API recommendation outputs
are recorded below. These digests identify observations and are not future golden
snapshots for tuning.

| ID | Query | Public/API result | Primary observation |
| --- | --- | --- | --- |
| N01 | сервер, не ПО | PASS | Positive identity/type and explicit constraints retained; exclusions hold. |
| N02 | сервер без программного обеспечения | PASS | Positive identity/type and explicit constraints retained; exclusions hold. |
| N03 | office without Microsoft | FAIL | positive office category lost |
| N04 | офис без Microsoft | FAIL | excluded vendor displayed: group:165034 |
| N05 | сервер, не антивирус | FAIL | positive hardware intent lost |
| N06 | AnyDesk, не Microsoft | FAIL | excluded vendor displayed: group:165034 |
| N07 | AnyDesk without Kaspersky | FAIL | excluded vendor displayed: group:124091 |
| N08 | AnyDesk, не антивирус | FAIL | excluded antivirus category displayed: group:124091 |
| N09 | КриптоПро CSP 5.0, не Microsoft | PASS | Positive identity/type and explicit constraints retained; exclusions hold. |
| N10 | крипто про csp 5.0 на 1 год, не Microsoft | PASS | Positive identity/type and explicit constraints retained; exclusions hold. |
| N11 | Kaspersky Small Office Security for 5 devices for 1 year without Microsoft | PASS | Positive identity/type and explicit constraints retained; exclusions hold. |
| N12 | анидеск на 1 год, не Microsoft | FAIL | excluded vendor displayed: group:165034 |
| N13 | Astra Linux Special Edition, не Microsoft | PASS | Positive identity/type and explicit constraints retained; exclusions hold. |
| N14 | не только сервер | PASS | Positive identity/type and explicit constraints retained; exclusions hold. |
| N15 | not only AnyDesk | PASS | Positive identity/type and explicit constraints retained; exclusions hold. |
| N16 | офис не только Microsoft | PASS | Positive identity/type and explicit constraints retained; exclusions hold. |

## Minimal mechanisms and deduplication

* **Negated text becomes positive retrieval evidence** (N03/N04/N05): “офис без
  Microsoft” returns Microsoft365 Family group165034 / SKU195981 as relevant;
  “office without Microsoft” also returns Microsoft Office group391335/391338 as
  relevant. “сервер, не антивирус” becomes software_category antivirus, with
  group3761 / SKU503646, group437421 / SKU531245, group124091 / SKU130063 and
  group192868 / SKU456079 in the top4. Each has source product_type=софт.
  The positive server pool instead contains genuine Rack/Microserver electronics.
* **Exclusions fail after positive identity resolution and padding**
  (N06/N07/N08/N12): “AnyDesk, не Microsoft” resolves AnyDesk correctly but displays
  Microsoft group165034 at rank6; “AnyDesk without Kaspersky” displays Kaspersky
  group124091 at rank5; “AnyDesk, не антивирус” displays that same antivirus
  category at rank5. Transliterated “анидеск на 1 год, не Microsoft” retains the
  term and identity but still displays group165034 in fallback.
* **Assembly must retain exclusions too**: public/API checks evaluate separate
  recommendation outputs. N03's API adds Microsoft recommendations beyond the
  already failing Microsoft retrieval; their exact dated identities appear below.
  A rank-only fix cannot establish assembled API correctness.

These are one scoped-negation mechanism plus consumer propagation, assigned to
T-1232/T-1233. They are not duplicate fractional-term extraction (T-1183), explicit
positive hardware-vendor intersection (T-1189), or alternative SKU term selection
(T-1204). No new production implementation is included here.

## Verification and handoff

After fetching and merging origin/main (reviewed upstream6db2aae), the final focused
entry command was:

```sh
bash scripts/check.sh tests/test_negation_compound_audit.py -q --tb=no
```

Ruff passes; pytest exits1 with **7 failed, 12 passed** (19 tests: 16 query cases
and three source/oracle controls). Every failed case is active, never xfailed.
The source-witness, empty-response, all-irrelevant-response, wrong-vendor,
wrong-version-SKU, lost-positive-constraint and empty/failing summary controls pass.
An empty observation list reports unavailable with zero passing; a failed row
reports fail. No historical success statement can be inherited.

The full known-failing suite was deliberately not run, following the task's
dependency-handoff clause and lead messages2221/2236. This task cannot submit as
complete until T-1232/T-1233 land and the full `bash scripts/check.sh` passes.
Source and frozen-data byte hashes were equal before/after the final capture and
focused tests. The JSON below includes all measured file hashes; hashing frozen
labels does not inspect their query/label semantics.

Reproduce current observations without starting a server:

```sh
uv run --offline --no-sync python tests/test_negation_compound_audit.py
```

The JSON conclusion and counts derive from that invocation's results. This markdown
is an explicitly dated archive and must be refreshed after dependency integration.
The archive records exact understanding, retrieval fields, recommendation identity/
source/date fields, selected original SKU names/URLs/ordered parameters and full
canonical-JSON response SHA-256 values. Large image/description/variant payloads
are represented by those hashes; they are not silently claimed to be reproduced
in full here.

## Exact observation archive

The standalone CLI was also executed as a one-shot subprocess: it exited1 and
printed status=fail, 16 cases, 9 passing and 7 failing. It exits nonzero for
failing or empty runs; exit0 is reserved for a nonempty passing report.

```json
{
  "observed_at": "2026-11-26T17:12:45.304055+00:00",
  "revision": "219061124b4449bbcaa71c35fafa084dcd474bef",
  "inputs_unchanged": true,
  "input_hashes": {
    "data/eval/challenge.csv": "391108ea2ecbdb6d8c09268fd27f4dd5449c98bdb6bce58a28b9f6ed2866e9ac",
    "data/eval/challenge_manifest.json": "3fb8ba97dc229872945756bd806faf708539657a2b0ec16e77944e0321ee3f5f",
    "data/eval/label_audit.json": "e3ade437a85259d5d98079b1993486b6d8bcb9acd6509dca743d55628fbf0a5d",
    "data/eval/manifest.json": "fe2db0dffb5757d8ee39bdb4f2f6a9242c6c698b80f5206fe6a416a8e32ce7f3",
    "data/eval/queries.csv": "c8f7c5f369a0f205c0f1249d47795555e2fd85c5c251f5383abcd9296884239c",
    "data/eval/sku_constraints.csv": "9151ebeceda97c4aad0e6a09643c89ff0f8f609ade211de2c5646b2950b7ae8b",
    "data/eval/sku_constraints_manifest.json": "d86e4d834aa737cd2f98cf4c7cb839b0a677728dcbb80f8d5851d6c9ae2fe0b6",
    "knowledge/aliases.yaml": "9ccb3701532c0864ff9ec465b3b7dcc0a46d486f950a27012579b3e8ba11dfbf",
    "knowledge/intents.yaml": "0b3410e37848a08a01c09200bb1d0112a6c4139c608e0250115e0b5a4bfa6d92",
    "knowledge/prices.json": "37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570",
    "knowledge/promos.json": "37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570",
    "knowledge/relations.yaml": "470745eaa3bd94439ae566027aa0950e7a5b85cf423f587140c1c26828c715d3",
    "knowledge/sources.md": "895d7db3bc00e08b661c6cc455446cb7001088c444ec237c8627c2488beab17d",
    "pyproject.toml": "fcbcbe040a5597e9e1fc2699453f9a587463ac8b1ba7ef98da77d26fcac148aa",
    "src/search/__init__.py": "792c044530a91f1c245b21a64e2ca7dc0426507a91bd6ec0f7002e55d4a55be4",
    "src/search/analytics.py": "04c671f887a15c9c406f265aa580f8c32d978292ff3bb44d06a4246ec13a972b",
    "src/search/api.py": "aedf7858d518e47393463b5ae9287d37612023ff60535160ed43c93001bc1e85",
    "src/search/badges.py": "ad0514ca7d70813d7edc04a6879c795186069955b1fe7d8591adccc23f5f3e50",
    "src/search/baseline.py": "109d9ec5a3e80828069022a400397c37ae488c97df12c0582258559491437eb4",
    "src/search/baseline_cache.py": "20cf839d11d7ec0366bc3147a1b556b650b2b54d7db5875c9a606bccc364ffc4",
    "src/search/bench.py": "ccd47e3fd65acb9a5e22682bab5bc6f58904edd9082888ad34c5489fb5fac110",
    "src/search/build.py": "d4f0c3b44f76dd7c6c7c3301b0c5dd624936a34e811cd71c584ccb9c8e08c771",
    "src/search/catalog_audit.py": "76fb08ab95ef251ce9ba72d0cdf450b43e8d8ab645be6277b0c32f5466c420ab",
    "src/search/demo.py": "547cfcbac893c09c7056967eaeb4969108a81a7e1076c134460e6e31ed1bffca",
    "src/search/effect.py": "d2f6e95db9cf317d03d78f69da7e1ed382485df78f49ea917a877ee604b26543",
    "src/search/eval.py": "d0336af9497f6ebd5e0bcd1b535a0ef6e08fb3334da1159cb06c7fac5afb5524",
    "src/search/explore_knowledge.py": "e44cbd08cdbe2fbc9b8aea0f90f47c30e9bcaa8b26b24adff216190c88a9a775",
    "src/search/feed.py": "6034e18304f3235d949ca5c57e19ca2841c7fccfd48fcffcc827261ca3be64a0",
    "src/search/inspect_product.py": "a819e91540fd4363bfc6ab1f71a0171695188681ca7fd3dcc352bb6cd6a22cd9",
    "src/search/knowledge.py": "98182b1e838fd39218adf0818aebf86159af259fae8686f33d859be1c0ba04f7",
    "src/search/metrics.py": "ab6b0ff3a6dd7df1f8c1084e3beb87137a4ca6c07db598ae1e5dec6d5eb63fcb",
    "src/search/models.py": "c3723d587994b8188c6610137556f6d9ca17d0dfd57b8bd32f418af487d962db",
    "src/search/normalize.py": "158ff1fe255339bbc3e517c82f772dc1cb66d99b15110d2efb1522f6041a224c",
    "src/search/rank.py": "1593078cfeaea8194e24dcbe4f3ff21a6474d805ad32b2a49dbd7204681fc58f",
    "src/search/recommend.py": "dabaf3d63380a83a11281f0a0e5bbf217dd998d36d84218aeb2dbd2ad7e23cce",
    "src/search/suggest.py": "c82f755dce80659db8440a454c0986cf654daa7edc6c87aebaf013f41511dbf7",
    "src/search/understand.py": "e03262140f577c86fd32aaa35794a0e81f4d89d589482856b6f5e07cfcbb2b6c",
    "tests/fixtures/feed_provenance.json": "c5c4e8cf36b2669fb99302ee0e4b603e889c206bd60f9edb9d290a99c2a4bfd5",
    "tests/fixtures/feed_sample.xml": "33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678",
    "uv.lock": "586800279ba9475ea1276fdac4a231f1fcac5dffeb5718dc7ec0886235257ead"
  },
  "case_count": 16,
  "passing": 9,
  "failing": 7,
  "status": "fail",
  "cases": [
    {
      "id": "N01",
      "expected": {
        "query": "сервер, не ПО",
        "key": null,
        "server": true,
        "excluded_vendor": null,
        "excluded_antivirus": false,
        "constraints": {},
        "excluded_type": "софт"
      },
      "understanding": {
        "normalized": "сервер не по",
        "intent": "hardware_category",
        "entities": [
          {
            "target": "category:servers",
            "relation": "alias",
            "scope": "Complete rack/micro servers only; exclude chassis, options, parts and software.",
            "evidence_status": "brief_supplied",
            "kind": "category",
            "name": "servers",
            "semantic_category": "servers",
            "product_type": "электроника",
            "product_keys": [
              "url:https://store.softline.ru/depo/3470s2a-1-438239/",
              "url:https://store.softline.ru/depo/3470s2a-2-438240/",
              "url:https://store.softline.ru/depo/3470s2a-3-438241/",
              "url:https://store.softline.ru/depo/3470e2a-6-467607/",
              "url:https://store.softline.ru/depo/3470e2a-7-467608/",
              "url:https://store.softline.ru/depo/3470e2a-8-467609/",
              "url:https://store.softline.ru/depo/3470z1a-4-467610/",
              "url:https://store.softline.ru/supermicro/sys-621p-trt-482054/",
              "url:https://store.softline.ru/supermicro/sys-621p-tr-482071/",
              "url:https://store.softline.ru/depo/depo-storm-3470u1a-528223/",
              "url:https://store.softline.ru/depo/depo-storm-3470g2a-528224/",
              "url:https://store.softline.ru/depo/depo-storm-3470z1a-528225/",
              "url:https://store.softline.ru/depo/1040c2x-op-n3060-4gb3sl1-1dt240-cc-4glan-bkt-car1s-531625/",
              "url:https://store.softline.ru/inferit/ifs-00909-542026/",
              "url:https://store.softline.ru/inferit/ifs-00908-542027/",
              "url:https://store.softline.ru/inferit/ifs-00911-542028/",
              "url:https://store.softline.ru/inferit/ifs-00912-542029/",
              "url:https://store.softline.ru/inferit/ifs-00910-542030/",
              "url:https://store.softline.ru/inferit/ifs-00886-542031/",
              "url:https://store.softline.ru/inferit/ifs-00888-542032/"
            ],
            "category_ids": [
              "86563",
              "87268"
            ],
            "matched": "сервер",
            "mechanism": "alias"
          }
        ],
        "constraints": {},
        "mechanisms": [
          "normalization",
          "alias"
        ],
        "sources": [
          {
            "source": "каталог",
            "date": "2026-11-26",
            "verified_by": "agent:A-1010",
            "relation": "alias",
            "from": "сервер",
            "to": "category:servers",
            "scope": "Complete rack/micro servers only; exclude chassis, options, parts and software.",
            "evidence_status": "brief_supplied",
            "note": "Semantic intent from SPEC F2/AC-2 and supplied feed profile; no arbitrary exact SKU selection."
          }
        ]
      },
      "results": [
        {
          "product_key": "url:https://store.softline.ru/depo/1040c2x-op-n3060-4gb3sl1-1dt240-cc-4glan-bkt-car1s-531625/",
          "name": "Микросервер DEPO Stream 1040C2X",
          "selected_sku": "531625",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу «сервер». Серверное оборудование по намерению."
        },
        {
          "product_key": "url:https://store.softline.ru/depo/3470e2a-6-467607/",
          "name": "Rack-сервер DEPO Storm 3470E2A",
          "selected_sku": "467607",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу «сервер». Серверное оборудование по намерению."
        },
        {
          "product_key": "url:https://store.softline.ru/depo/3470e2a-7-467608/",
          "name": "Rack-сервер DEPO Storm 3470E2A",
          "selected_sku": "467608",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу «сервер». Серверное оборудование по намерению."
        },
        {
          "product_key": "url:https://store.softline.ru/depo/3470e2a-8-467609/",
          "name": "Rack-сервер DEPO Storm 3470E2A",
          "selected_sku": "467609",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу «сервер». Серверное оборудование по намерению."
        },
        {
          "product_key": "url:https://store.softline.ru/depo/3470s2a-1-438239/",
          "name": "Rack-сервер DEPO Storm 3470S2A",
          "selected_sku": "438239",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу «сервер». Серверное оборудование по намерению."
        },
        {
          "product_key": "url:https://store.softline.ru/depo/3470s2a-2-438240/",
          "name": "Rack-сервер DEPO Storm 3470S2A",
          "selected_sku": "438240",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу «сервер». Серверное оборудование по намерению."
        },
        {
          "product_key": "url:https://store.softline.ru/depo/3470s2a-3-438241/",
          "name": "Rack-сервер DEPO Storm 3470S2A",
          "selected_sku": "438241",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу «сервер». Серверное оборудование по намерению."
        },
        {
          "product_key": "url:https://store.softline.ru/depo/3470z1a-4-467610/",
          "name": "Rack-сервер DEPO Storm 3470Z1A",
          "selected_sku": "467610",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу «сервер». Серверное оборудование по намерению."
        },
        {
          "product_key": "url:https://store.softline.ru/depo/depo-storm-3470g2a-528224/",
          "name": "Rack-сервер DEPO Storm 3470G2A",
          "selected_sku": "528224",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу «сервер». Серверное оборудование по намерению."
        },
        {
          "product_key": "url:https://store.softline.ru/depo/depo-storm-3470u1a-528223/",
          "name": "Rack-сервер DEPO Storm 3470U1A",
          "selected_sku": "528223",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу «сервер». Серверное оборудование по намерению."
        }
      ],
      "public_recommendations": [],
      "api_recommendations": [],
      "relevant_count": 20,
      "api_status": 200,
      "public_api_retrieval_projection_equal": true,
      "public_sha256": "a81b0c003d23c5beda3a40e2f4b1701185a4795bf0c7392b8e67ceef26dc96ce",
      "api_sha256": "0e8f56072c2e4a4d06ef6ad35df724edc509771c13e9d866bbe9db63bd647758",
      "public_violations": [],
      "violations": []
    },
    {
      "id": "N02",
      "expected": {
        "query": "сервер без программного обеспечения",
        "key": null,
        "server": true,
        "excluded_vendor": null,
        "excluded_antivirus": false,
        "constraints": {},
        "excluded_type": "софт"
      },
      "understanding": {
        "normalized": "сервер без программного обеспечения",
        "intent": "hardware_category",
        "entities": [
          {
            "target": "category:servers",
            "relation": "alias",
            "scope": "Complete rack/micro servers only; exclude chassis, options, parts and software.",
            "evidence_status": "brief_supplied",
            "kind": "category",
            "name": "servers",
            "semantic_category": "servers",
            "product_type": "электроника",
            "product_keys": [
              "url:https://store.softline.ru/depo/3470s2a-1-438239/",
              "url:https://store.softline.ru/depo/3470s2a-2-438240/",
              "url:https://store.softline.ru/depo/3470s2a-3-438241/",
              "url:https://store.softline.ru/depo/3470e2a-6-467607/",
              "url:https://store.softline.ru/depo/3470e2a-7-467608/",
              "url:https://store.softline.ru/depo/3470e2a-8-467609/",
              "url:https://store.softline.ru/depo/3470z1a-4-467610/",
              "url:https://store.softline.ru/supermicro/sys-621p-trt-482054/",
              "url:https://store.softline.ru/supermicro/sys-621p-tr-482071/",
              "url:https://store.softline.ru/depo/depo-storm-3470u1a-528223/",
              "url:https://store.softline.ru/depo/depo-storm-3470g2a-528224/",
              "url:https://store.softline.ru/depo/depo-storm-3470z1a-528225/",
              "url:https://store.softline.ru/depo/1040c2x-op-n3060-4gb3sl1-1dt240-cc-4glan-bkt-car1s-531625/",
              "url:https://store.softline.ru/inferit/ifs-00909-542026/",
              "url:https://store.softline.ru/inferit/ifs-00908-542027/",
              "url:https://store.softline.ru/inferit/ifs-00911-542028/",
              "url:https://store.softline.ru/inferit/ifs-00912-542029/",
              "url:https://store.softline.ru/inferit/ifs-00910-542030/",
              "url:https://store.softline.ru/inferit/ifs-00886-542031/",
              "url:https://store.softline.ru/inferit/ifs-00888-542032/"
            ],
            "category_ids": [
              "86563",
              "87268"
            ],
            "matched": "сервер",
            "mechanism": "alias"
          }
        ],
        "constraints": {},
        "mechanisms": [
          "alias"
        ],
        "sources": [
          {
            "source": "каталог",
            "date": "2026-11-26",
            "verified_by": "agent:A-1010",
            "relation": "alias",
            "from": "сервер",
            "to": "category:servers",
            "scope": "Complete rack/micro servers only; exclude chassis, options, parts and software.",
            "evidence_status": "brief_supplied",
            "note": "Semantic intent from SPEC F2/AC-2 and supplied feed profile; no arbitrary exact SKU selection."
          }
        ]
      },
      "results": [
        {
          "product_key": "url:https://store.softline.ru/depo/1040c2x-op-n3060-4gb3sl1-1dt240-cc-4glan-bkt-car1s-531625/",
          "name": "Микросервер DEPO Stream 1040C2X",
          "selected_sku": "531625",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу «сервер». Серверное оборудование по намерению."
        },
        {
          "product_key": "url:https://store.softline.ru/depo/3470e2a-6-467607/",
          "name": "Rack-сервер DEPO Storm 3470E2A",
          "selected_sku": "467607",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу «сервер». Серверное оборудование по намерению."
        },
        {
          "product_key": "url:https://store.softline.ru/depo/3470e2a-7-467608/",
          "name": "Rack-сервер DEPO Storm 3470E2A",
          "selected_sku": "467608",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу «сервер». Серверное оборудование по намерению."
        },
        {
          "product_key": "url:https://store.softline.ru/depo/3470e2a-8-467609/",
          "name": "Rack-сервер DEPO Storm 3470E2A",
          "selected_sku": "467609",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу «сервер». Серверное оборудование по намерению."
        },
        {
          "product_key": "url:https://store.softline.ru/depo/3470s2a-1-438239/",
          "name": "Rack-сервер DEPO Storm 3470S2A",
          "selected_sku": "438239",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу «сервер». Серверное оборудование по намерению."
        },
        {
          "product_key": "url:https://store.softline.ru/depo/3470s2a-2-438240/",
          "name": "Rack-сервер DEPO Storm 3470S2A",
          "selected_sku": "438240",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу «сервер». Серверное оборудование по намерению."
        },
        {
          "product_key": "url:https://store.softline.ru/depo/3470s2a-3-438241/",
          "name": "Rack-сервер DEPO Storm 3470S2A",
          "selected_sku": "438241",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу «сервер». Серверное оборудование по намерению."
        },
        {
          "product_key": "url:https://store.softline.ru/depo/3470z1a-4-467610/",
          "name": "Rack-сервер DEPO Storm 3470Z1A",
          "selected_sku": "467610",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу «сервер». Серверное оборудование по намерению."
        },
        {
          "product_key": "url:https://store.softline.ru/depo/depo-storm-3470g2a-528224/",
          "name": "Rack-сервер DEPO Storm 3470G2A",
          "selected_sku": "528224",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу «сервер». Серверное оборудование по намерению."
        },
        {
          "product_key": "url:https://store.softline.ru/depo/depo-storm-3470u1a-528223/",
          "name": "Rack-сервер DEPO Storm 3470U1A",
          "selected_sku": "528223",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу «сервер». Серверное оборудование по намерению."
        }
      ],
      "public_recommendations": [],
      "api_recommendations": [],
      "relevant_count": 20,
      "api_status": 200,
      "public_api_retrieval_projection_equal": true,
      "public_sha256": "0a0673689555c16fc18332819adc0b795939ad7a5ecd6f6b0afd7a6e7a5fce1d",
      "api_sha256": "2df4d1b181930101f1acb9b460f854092cefd5c3378c45388f77e133247206c3",
      "public_violations": [],
      "violations": []
    },
    {
      "id": "N03",
      "expected": {
        "query": "office without Microsoft",
        "key": null,
        "server": false,
        "excluded_vendor": "Microsoft Corporation",
        "excluded_antivirus": false,
        "constraints": {},
        "excluded_type": null
      },
      "understanding": {
        "normalized": "office without microsoft",
        "intent": "unknown",
        "entities": [],
        "constraints": {},
        "mechanisms": [
          "normalization"
        ],
        "sources": []
      },
      "results": [
        {
          "product_key": "group:124091",
          "name": "Kaspersky Security для Microsoft Office 365",
          "selected_sku": "130063",
          "relevant": true,
          "section": "По тексту",
          "constraint_status": {},
          "explanation": "Полнотекстовое совпадение; название важнее вендора, категории и описания."
        },
        {
          "product_key": "group:391335",
          "name": "Microsoft Office 2024 для дома и учёбы",
          "selected_sku": "473568",
          "relevant": true,
          "section": "По тексту",
          "constraint_status": {},
          "explanation": "Полнотекстовое совпадение; название важнее вендора, категории и описания."
        },
        {
          "product_key": "group:391338",
          "name": "Microsoft Office 2024 для дома и бизнеса",
          "selected_sku": "473582",
          "relevant": true,
          "section": "По тексту",
          "constraint_status": {},
          "explanation": "Полнотекстовое совпадение; название важнее вендора, категории и описания."
        },
        {
          "product_key": "group:107777",
          "name": "Microsoft Office 365 Advanced Security Management",
          "selected_sku": "109380",
          "relevant": true,
          "section": "По тексту",
          "constraint_status": {},
          "explanation": "Полнотекстовое совпадение; название важнее вендора, категории и описания."
        },
        {
          "product_key": "group:161788",
          "name": "Microsoft Office Standard 2019",
          "selected_sku": "3040",
          "relevant": true,
          "section": "По тексту",
          "constraint_status": {},
          "explanation": "Полнотекстовое совпадение; название важнее вендора, категории и описания."
        },
        {
          "product_key": "group:161807",
          "name": "Microsoft Office Professional Plus 2021",
          "selected_sku": "2962",
          "relevant": true,
          "section": "По тексту",
          "constraint_status": {},
          "explanation": "Полнотекстовое совпадение; название важнее вендора, категории и описания."
        },
        {
          "product_key": "group:162037",
          "name": "Microsoft Office Word 2021",
          "selected_sku": "1520",
          "relevant": true,
          "section": "По тексту",
          "constraint_status": {},
          "explanation": "Полнотекстовое совпадение; название важнее вендора, категории и описания."
        },
        {
          "product_key": "group:162056",
          "name": "Microsoft Office Standard for Mac 2021",
          "selected_sku": "1894",
          "relevant": true,
          "section": "По тексту",
          "constraint_status": {},
          "explanation": "Полнотекстовое совпадение; название важнее вендора, категории и описания."
        },
        {
          "product_key": "group:162090",
          "name": "Microsoft Office Excel 2021",
          "selected_sku": "1550",
          "relevant": true,
          "section": "По тексту",
          "constraint_status": {},
          "explanation": "Полнотекстовое совпадение; название важнее вендора, категории и описания."
        },
        {
          "product_key": "group:162110",
          "name": "Microsoft Office Outlook 2021",
          "selected_sku": "1580",
          "relevant": true,
          "section": "По тексту",
          "constraint_status": {},
          "explanation": "Полнотекстовое совпадение; название важнее вендора, категории и описания."
        }
      ],
      "public_recommendations": [],
      "api_recommendations": [
        {
          "product_key": "group:344604",
          "name": "МойОфис Стандартный 3",
          "selected_sku": "420216",
          "section": "Альтернатива",
          "explanation": "Альтернатива для редактирования документов: МойОфис. Проверьте документы DOCX/XLSX/PPTX, макросы, почту и права лицензии; функциональная замена не гарантирована.",
          "relation": "alternative",
          "source": "https://support.myoffice.ru/docs/getting-started/system-requirements/",
          "date": "2026-11-26"
        },
        {
          "product_key": "group:222227",
          "name": "«Р7-Офис» для юридических лиц",
          "selected_sku": "267672",
          "section": "Альтернатива",
          "explanation": "Альтернатива для документов, таблиц и презентаций: Р7-Офис. Проверьте документы DOCX/XLSX/PPTX, макросы, почту и права лицензии; функциональная замена не гарантирована.",
          "relation": "alternative",
          "source": "https://r7-office.ru/",
          "date": "2026-11-26"
        },
        {
          "product_key": "group:165034",
          "name": "Microsoft 365 Family (для семьи)",
          "selected_sku": "195981",
          "section": "Альтернатива",
          "explanation": "Microsoft Office 365 Advanced Security Management недоступен; вариант из той же бизнес-категории. Проверьте функции, платформу и лицензию; эквивалентность не подтверждена.",
          "relation": "alternative",
          "source": "https://store.softline.ru/microsoft/2ur-00009-12mo-109380/",
          "date": "2026-11-25"
        },
        {
          "product_key": "group:283494",
          "name": "Microsoft 365 Personal (Персональный)",
          "selected_sku": "195982",
          "section": "Альтернатива",
          "explanation": "Microsoft Office 365 Advanced Security Management недоступен; вариант из той же бизнес-категории. Проверьте функции, платформу и лицензию; эквивалентность не подтверждена.",
          "relation": "alternative",
          "source": "https://store.softline.ru/microsoft/2ur-00009-12mo-109380/",
          "date": "2026-11-25"
        },
        {
          "product_key": "group:16940",
          "name": "MDaemon Messaging Server",
          "selected_sku": "19574",
          "section": "Альтернатива",
          "explanation": "Microsoft Office Outlook 2021 недоступен; вариант из той же бизнес-категории. Проверьте функции, платформу и лицензию; эквивалентность не подтверждена.",
          "relation": "alternative",
          "source": "https://store.softline.ru/microsoft/543-01427-1580/",
          "date": "2026-11-25"
        },
        {
          "product_key": "group:394683",
          "name": "MDaemon",
          "selected_sku": "477649",
          "section": "Альтернатива",
          "explanation": "Microsoft Office Outlook 2021 недоступен; вариант из той же бизнес-категории. Проверьте функции, платформу и лицензию; эквивалентность не подтверждена.",
          "relation": "alternative",
          "source": "https://store.softline.ru/microsoft/543-01427-1580/",
          "date": "2026-11-25"
        }
      ],
      "relevant_count": 26,
      "api_status": 200,
      "public_api_retrieval_projection_equal": true,
      "public_sha256": "ae4283b4183684125056f17eccc079aa76cfdc2aebc14cd30e662ef9c2410412",
      "api_sha256": "4d5f132a516d5c6dbf4f70a7052dee3fa63c0796aa6958568c71166e325bbed4",
      "public_violations": [
        "positive office category lost",
        "excluded vendor displayed: group:391335",
        "excluded vendor displayed: group:391338",
        "excluded vendor displayed: group:107777",
        "excluded vendor displayed: group:161788",
        "excluded vendor displayed: group:161807",
        "excluded vendor displayed: group:162037",
        "excluded vendor displayed: group:162056",
        "excluded vendor displayed: group:162090",
        "excluded vendor displayed: group:162110"
      ],
      "violations": [
        "positive office category lost",
        "excluded vendor displayed: group:391335",
        "excluded vendor displayed: group:391338",
        "excluded vendor displayed: group:107777",
        "excluded vendor displayed: group:161788",
        "excluded vendor displayed: group:161807",
        "excluded vendor displayed: group:162037",
        "excluded vendor displayed: group:162056",
        "excluded vendor displayed: group:162090",
        "excluded vendor displayed: group:162110",
        "excluded vendor displayed: group:165034",
        "excluded vendor displayed: group:283494"
      ]
    },
    {
      "id": "N04",
      "expected": {
        "query": "офис без Microsoft",
        "key": null,
        "server": false,
        "excluded_vendor": "Microsoft Corporation",
        "excluded_antivirus": false,
        "constraints": {},
        "excluded_type": null
      },
      "understanding": {
        "normalized": "офис без microsoft",
        "intent": "software_category",
        "entities": [
          {
            "target": "category:office-suites",
            "relation": "slang",
            "scope": "Category/vendor only; preserve OS, users/devices, term and licence conditions.",
            "evidence_status": "brief_supplied",
            "kind": "category",
            "name": "office-suites",
            "semantic_category": "office-suites",
            "product_type": "софт",
            "product_keys": [
              "group:162056",
              "group:161807",
              "group:161788",
              "group:24300",
              "group:65743",
              "group:65824",
              "group:165034",
              "group:283494",
              "group:222227",
              "group:222293",
              "group:255172",
              "group:169704",
              "group:284105",
              "group:3170",
              "group:330399",
              "group:344604",
              "group:391335",
              "group:391338",
              "group:414853"
            ],
            "category_ids": [
              "1145",
              "222323"
            ],
            "matched": "офис",
            "mechanism": "slang"
          }
        ],
        "constraints": {},
        "mechanisms": [
          "normalization",
          "slang"
        ],
        "sources": [
          {
            "source": "каталог",
            "date": "2026-11-26",
            "verified_by": "agent:A-1010",
            "relation": "slang",
            "from": "офис",
            "to": "category:office-suites",
            "scope": "Category/vendor only; preserve OS, users/devices, term and licence conditions.",
            "evidence_status": "brief_supplied",
            "note": "Office suites/workplace task; do not force Microsoft or a home/family licence."
          }
        ]
      },
      "results": [
        {
          "product_key": "group:165034",
          "name": "Microsoft 365 Family (для семьи)",
          "selected_sku": "195981",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу (жаргон) «офис». Соответствует области категории. Приоритет продукта из проверенного каталожного словаря."
        },
        {
          "product_key": "group:391338",
          "name": "Microsoft Office 2024 для дома и бизнеса",
          "selected_sku": "473582",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу (жаргон) «офис». Соответствует области категории. Приоритет продукта из проверенного каталожного словаря."
        },
        {
          "product_key": "group:283494",
          "name": "Microsoft 365 Personal (Персональный)",
          "selected_sku": "195982",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу (жаргон) «офис». Соответствует области категории."
        },
        {
          "product_key": "group:391335",
          "name": "Microsoft Office 2024 для дома и учёбы",
          "selected_sku": "473568",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу (жаргон) «офис». Соответствует области категории."
        },
        {
          "product_key": "group:414853",
          "name": "МойОфис Стандартный. Сертифицированный",
          "selected_sku": "502704",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу (жаргон) «офис». Соответствует области категории."
        },
        {
          "product_key": "group:161788",
          "name": "Microsoft Office Standard 2019",
          "selected_sku": "3040",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу (жаргон) «офис». Соответствует области категории."
        },
        {
          "product_key": "group:161807",
          "name": "Microsoft Office Professional Plus 2021",
          "selected_sku": "2962",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу (жаргон) «офис». Соответствует области категории."
        },
        {
          "product_key": "group:162056",
          "name": "Microsoft Office Standard for Mac 2021",
          "selected_sku": "1894",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу (жаргон) «офис». Соответствует области категории."
        },
        {
          "product_key": "group:169704",
          "name": "Microsoft 365 бизнес стандарт",
          "selected_sku": "335766",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу (жаргон) «офис». Соответствует области категории."
        },
        {
          "product_key": "group:222227",
          "name": "«Р7-Офис» для юридических лиц",
          "selected_sku": "267672",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу (жаргон) «офис». Соответствует области категории."
        }
      ],
      "public_recommendations": [],
      "api_recommendations": [
        {
          "product_key": "group:344604",
          "name": "МойОфис Стандартный 3",
          "selected_sku": "420216",
          "section": "Альтернатива",
          "explanation": "Альтернатива для редактирования документов: МойОфис. Проверьте документы DOCX/XLSX/PPTX, макросы, почту и права лицензии; функциональная замена не гарантирована.",
          "relation": "alternative",
          "source": "https://support.myoffice.ru/docs/getting-started/system-requirements/",
          "date": "2026-11-26"
        }
      ],
      "relevant_count": 19,
      "api_status": 200,
      "public_api_retrieval_projection_equal": true,
      "public_sha256": "f5b9d74563d830d9b5e6fe4938e57689e6008a3ee1edd1a813209da94e4e3f96",
      "api_sha256": "df8367c74f5260de6f30745e55e28151433e044b6cd4eabb3a7630a3a8028df9",
      "public_violations": [
        "excluded vendor displayed: group:165034",
        "excluded vendor displayed: group:391338",
        "excluded vendor displayed: group:283494",
        "excluded vendor displayed: group:391335",
        "excluded vendor displayed: group:161788",
        "excluded vendor displayed: group:161807",
        "excluded vendor displayed: group:162056",
        "excluded vendor displayed: group:169704"
      ],
      "violations": [
        "excluded vendor displayed: group:165034",
        "excluded vendor displayed: group:391338",
        "excluded vendor displayed: group:283494",
        "excluded vendor displayed: group:391335",
        "excluded vendor displayed: group:161788",
        "excluded vendor displayed: group:161807",
        "excluded vendor displayed: group:162056",
        "excluded vendor displayed: group:169704"
      ]
    },
    {
      "id": "N05",
      "expected": {
        "query": "сервер, не антивирус",
        "key": null,
        "server": true,
        "excluded_vendor": null,
        "excluded_antivirus": true,
        "constraints": {},
        "excluded_type": null
      },
      "understanding": {
        "normalized": "сервер не антивирус",
        "intent": "software_category",
        "entities": [
          {
            "target": "category:antivirus",
            "relation": "alias",
            "scope": "Antivirus software; retain OS and device count.",
            "evidence_status": "brief_supplied",
            "kind": "category",
            "name": "antivirus",
            "semantic_category": "antivirus",
            "product_type": "софт",
            "product_keys": [
              "group:3667",
              "group:3707",
              "group:3723",
              "group:3804",
              "group:3935",
              "group:3953",
              "group:3971",
              "group:4033",
              "group:4062",
              "group:4069",
              "group:34031",
              "group:65615",
              "group:124091",
              "group:4052",
              "group:4115",
              "group:4143",
              "group:193420",
              "group:3761",
              "group:420044",
              "group:379232",
              "group:196438",
              "group:4092",
              "group:286521",
              "group:341252",
              "group:341263",
              "group:341274",
              "group:192868",
              "group:378860",
              "group:367165",
              "group:409060",
              "group:419620",
              "group:437421",
              "group:271197"
            ],
            "category_ids": [
              "3656",
              "650",
              "233731",
              "3775",
              "687"
            ],
            "matched": "антивирус",
            "mechanism": "alias"
          }
        ],
        "constraints": {},
        "mechanisms": [
          "normalization",
          "alias"
        ],
        "sources": [
          {
            "source": "каталог",
            "date": "2026-11-26",
            "verified_by": "agent:A-1010",
            "relation": "alias",
            "from": "антивирус",
            "to": "category:antivirus",
            "scope": "Antivirus software; retain OS and device count.",
            "evidence_status": "brief_supplied",
            "note": "Semantic intent from SPEC F2/AC-2 and supplied feed profile; no arbitrary exact SKU selection."
          }
        ]
      },
      "results": [
        {
          "product_key": "group:3761",
          "name": "Kaspersky Small Office Security",
          "selected_sku": "503646",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу «антивирус». Соответствует области категории. Приоритет продукта из проверенного каталожного словаря."
        },
        {
          "product_key": "group:437421",
          "name": "MaxPatrol Endpoint Protection Platform",
          "selected_sku": "531245",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу «антивирус». Соответствует области категории. Приоритет продукта из проверенного каталожного словаря."
        },
        {
          "product_key": "group:124091",
          "name": "Kaspersky Security для Microsoft Office 365",
          "selected_sku": "130063",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу «антивирус». Соответствует области категории."
        },
        {
          "product_key": "group:192868",
          "name": "Dr.Web Mobile Security Suite",
          "selected_sku": "456079",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу «антивирус». Соответствует области категории."
        },
        {
          "product_key": "group:193420",
          "name": "Dr.Web Security Space",
          "selected_sku": "231538",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу «антивирус». Соответствует области категории."
        },
        {
          "product_key": "group:196438",
          "name": "Dr.Web Katana",
          "selected_sku": "332465",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу «антивирус». Соответствует области категории."
        },
        {
          "product_key": "group:271197",
          "name": "Dr.Web Enterprise Security Suite",
          "selected_sku": "532989",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу «антивирус». Соответствует области категории."
        },
        {
          "product_key": "group:286521",
          "name": "Dr.Web CureNet!",
          "selected_sku": "356893",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу «антивирус». Соответствует области категории."
        },
        {
          "product_key": "group:34031",
          "name": "Traffic Inspector Anti-Virus powered by Kaspersky",
          "selected_sku": "37789",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу «антивирус». Соответствует области категории."
        },
        {
          "product_key": "group:341252",
          "name": "Kaspersky Standard",
          "selected_sku": "416858",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу «антивирус». Соответствует области категории."
        }
      ],
      "public_recommendations": [],
      "api_recommendations": [],
      "relevant_count": 33,
      "api_status": 200,
      "public_api_retrieval_projection_equal": true,
      "public_sha256": "cf7b39ade99572c042cd0869a737a3e30077063a6e213cff4c0d3314d60952fb",
      "api_sha256": "ddd1b495a2c7e216b185634d0a1be9edd6ea82b2fc976ef7952fe0bc299dc9ee",
      "public_violations": [
        "positive hardware intent lost",
        "non-server in top4: group:3761",
        "non-server in top4: group:437421",
        "non-server in top4: group:124091",
        "non-server in top4: group:192868",
        "excluded antivirus category displayed: group:3761",
        "excluded antivirus category displayed: group:437421",
        "excluded antivirus category displayed: group:124091",
        "excluded antivirus category displayed: group:192868",
        "excluded antivirus category displayed: group:193420",
        "excluded antivirus category displayed: group:196438",
        "excluded antivirus category displayed: group:271197",
        "excluded antivirus category displayed: group:286521",
        "excluded antivirus category displayed: group:341252"
      ],
      "violations": [
        "positive hardware intent lost",
        "non-server in top4: group:3761",
        "non-server in top4: group:437421",
        "non-server in top4: group:124091",
        "non-server in top4: group:192868",
        "excluded antivirus category displayed: group:3761",
        "excluded antivirus category displayed: group:437421",
        "excluded antivirus category displayed: group:124091",
        "excluded antivirus category displayed: group:192868",
        "excluded antivirus category displayed: group:193420",
        "excluded antivirus category displayed: group:196438",
        "excluded antivirus category displayed: group:271197",
        "excluded antivirus category displayed: group:286521",
        "excluded antivirus category displayed: group:341252"
      ]
    },
    {
      "id": "N06",
      "expected": {
        "query": "AnyDesk, не Microsoft",
        "key": "group:306539",
        "server": false,
        "excluded_vendor": "Microsoft Corporation",
        "excluded_antivirus": false,
        "constraints": {},
        "excluded_type": null
      },
      "understanding": {
        "normalized": "anydesk не microsoft",
        "intent": "product",
        "entities": [
          {
            "kind": "product",
            "product_key": "group:306539",
            "name": "AnyDesk",
            "matched": "anydesk",
            "mechanism": "exact"
          }
        ],
        "constraints": {},
        "mechanisms": [
          "normalization",
          "exact"
        ],
        "sources": []
      },
      "results": [
        {
          "product_key": "group:306539",
          "name": "AnyDesk",
          "selected_sku": "494431",
          "relevant": true,
          "section": "Точное совпадение",
          "constraint_status": {},
          "explanation": "Найдено по точному названию «anydesk»."
        },
        {
          "product_key": "group:61968",
          "name": "TeamViewer",
          "selected_sku": "61065",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {},
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет. Та же функциональная категория каталога."
        },
        {
          "product_key": "group:121231",
          "name": "Astra Linux Special Edition",
          "selected_sku": "531861",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {},
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет."
        },
        {
          "product_key": "group:123659",
          "name": "Traffic Inspector Anti-Spam powered by Kaspersky",
          "selected_sku": "37824",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {},
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет."
        },
        {
          "product_key": "group:124091",
          "name": "Kaspersky Security для Microsoft Office 365",
          "selected_sku": "130063",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {},
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет."
        },
        {
          "product_key": "group:165034",
          "name": "Microsoft 365 Family (для семьи)",
          "selected_sku": "195981",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {},
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет."
        },
        {
          "product_key": "group:165644",
          "name": "Операционная система РЕД ОС",
          "selected_sku": "447373",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {},
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет."
        },
        {
          "product_key": "group:16940",
          "name": "MDaemon Messaging Server",
          "selected_sku": "19574",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {},
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет."
        },
        {
          "product_key": "group:17067",
          "name": "MDaemon Connector for Outlook",
          "selected_sku": "359835",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {},
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет."
        },
        {
          "product_key": "group:17104",
          "name": "MDaemon ActiveSync",
          "selected_sku": "359880",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {},
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет."
        }
      ],
      "public_recommendations": [],
      "api_recommendations": [
        {
          "product_key": "group:360667",
          "name": "RuDesktop",
          "selected_sku": "487234",
          "section": "Альтернатива",
          "explanation": "Альтернатива для удаленной поддержки: RuDesktop. Проверьте ОС обоих концов, доступ без оператора, одновременные сеансы, свой сервер, аудит и лицензионные единицы.",
          "relation": "alternative",
          "source": "https://rudesktop.ru/",
          "date": "2026-11-26"
        },
        {
          "product_key": "group:33846",
          "name": "RMS Удаленный доступ 7.1",
          "selected_sku": "173820",
          "section": "Альтернатива",
          "explanation": "Альтернатива для администрирования удаленных компьютеров: RMS. Проверьте платформы версии RMS 7.1, доменные права, доступ через интернет и лицензирование; равенство функций не гарантировано.",
          "relation": "alternative",
          "source": "https://rmansys.ru/features/remote-administration/",
          "date": "2026-11-26"
        }
      ],
      "relevant_count": 1,
      "api_status": 200,
      "public_api_retrieval_projection_equal": true,
      "public_sha256": "e6c31afe3fdfd6240ad5c8aa970729fdac3a0ec97b4c940242c9007fbe93080c",
      "api_sha256": "169ec5b851aa301350c86d2e9615c297a65a7ddff42b62e08bc3c0a8fee86db9",
      "public_violations": [
        "excluded vendor displayed: group:165034"
      ],
      "violations": [
        "excluded vendor displayed: group:165034"
      ]
    },
    {
      "id": "N07",
      "expected": {
        "query": "AnyDesk without Kaspersky",
        "key": "group:306539",
        "server": false,
        "excluded_vendor": "Лаборатория Касперского",
        "excluded_antivirus": false,
        "constraints": {},
        "excluded_type": null
      },
      "understanding": {
        "normalized": "anydesk without kaspersky",
        "intent": "product",
        "entities": [
          {
            "kind": "product",
            "product_key": "group:306539",
            "name": "AnyDesk",
            "matched": "anydesk",
            "mechanism": "exact"
          }
        ],
        "constraints": {},
        "mechanisms": [
          "normalization",
          "exact"
        ],
        "sources": []
      },
      "results": [
        {
          "product_key": "group:306539",
          "name": "AnyDesk",
          "selected_sku": "494431",
          "relevant": true,
          "section": "Точное совпадение",
          "constraint_status": {},
          "explanation": "Найдено по точному названию «anydesk»."
        },
        {
          "product_key": "group:61968",
          "name": "TeamViewer",
          "selected_sku": "61065",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {},
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет. Та же функциональная категория каталога."
        },
        {
          "product_key": "group:121231",
          "name": "Astra Linux Special Edition",
          "selected_sku": "531861",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {},
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет."
        },
        {
          "product_key": "group:123659",
          "name": "Traffic Inspector Anti-Spam powered by Kaspersky",
          "selected_sku": "37824",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {},
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет."
        },
        {
          "product_key": "group:124091",
          "name": "Kaspersky Security для Microsoft Office 365",
          "selected_sku": "130063",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {},
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет."
        },
        {
          "product_key": "group:165034",
          "name": "Microsoft 365 Family (для семьи)",
          "selected_sku": "195981",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {},
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет."
        },
        {
          "product_key": "group:165644",
          "name": "Операционная система РЕД ОС",
          "selected_sku": "447373",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {},
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет."
        },
        {
          "product_key": "group:16940",
          "name": "MDaemon Messaging Server",
          "selected_sku": "19574",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {},
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет."
        },
        {
          "product_key": "group:17067",
          "name": "MDaemon Connector for Outlook",
          "selected_sku": "359835",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {},
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет."
        },
        {
          "product_key": "group:17104",
          "name": "MDaemon ActiveSync",
          "selected_sku": "359880",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {},
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет."
        }
      ],
      "public_recommendations": [],
      "api_recommendations": [
        {
          "product_key": "group:360667",
          "name": "RuDesktop",
          "selected_sku": "487234",
          "section": "Альтернатива",
          "explanation": "Альтернатива для удаленной поддержки: RuDesktop. Проверьте ОС обоих концов, доступ без оператора, одновременные сеансы, свой сервер, аудит и лицензионные единицы.",
          "relation": "alternative",
          "source": "https://rudesktop.ru/",
          "date": "2026-11-26"
        },
        {
          "product_key": "group:33846",
          "name": "RMS Удаленный доступ 7.1",
          "selected_sku": "173820",
          "section": "Альтернатива",
          "explanation": "Альтернатива для администрирования удаленных компьютеров: RMS. Проверьте платформы версии RMS 7.1, доменные права, доступ через интернет и лицензирование; равенство функций не гарантировано.",
          "relation": "alternative",
          "source": "https://rmansys.ru/features/remote-administration/",
          "date": "2026-11-26"
        }
      ],
      "relevant_count": 1,
      "api_status": 200,
      "public_api_retrieval_projection_equal": true,
      "public_sha256": "2c45398203a5ba402f36a4adfd58e8543736b3826a13cf7a83cbd07b1c5296ea",
      "api_sha256": "ef8dd877710ebcbebf83628b5d6702e9773d79b0548c388bbce116647ff5f6ad",
      "public_violations": [
        "excluded vendor displayed: group:124091"
      ],
      "violations": [
        "excluded vendor displayed: group:124091"
      ]
    },
    {
      "id": "N08",
      "expected": {
        "query": "AnyDesk, не антивирус",
        "key": "group:306539",
        "server": false,
        "excluded_vendor": null,
        "excluded_antivirus": true,
        "constraints": {},
        "excluded_type": null
      },
      "understanding": {
        "normalized": "anydesk не антивирус",
        "intent": "product",
        "entities": [
          {
            "kind": "product",
            "product_key": "group:306539",
            "name": "AnyDesk",
            "matched": "anydesk",
            "mechanism": "exact"
          }
        ],
        "constraints": {},
        "mechanisms": [
          "normalization",
          "exact"
        ],
        "sources": []
      },
      "results": [
        {
          "product_key": "group:306539",
          "name": "AnyDesk",
          "selected_sku": "494431",
          "relevant": true,
          "section": "Точное совпадение",
          "constraint_status": {},
          "explanation": "Найдено по точному названию «anydesk»."
        },
        {
          "product_key": "group:61968",
          "name": "TeamViewer",
          "selected_sku": "61065",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {},
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет. Та же функциональная категория каталога."
        },
        {
          "product_key": "group:121231",
          "name": "Astra Linux Special Edition",
          "selected_sku": "531861",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {},
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет."
        },
        {
          "product_key": "group:123659",
          "name": "Traffic Inspector Anti-Spam powered by Kaspersky",
          "selected_sku": "37824",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {},
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет."
        },
        {
          "product_key": "group:124091",
          "name": "Kaspersky Security для Microsoft Office 365",
          "selected_sku": "130063",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {},
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет."
        },
        {
          "product_key": "group:165034",
          "name": "Microsoft 365 Family (для семьи)",
          "selected_sku": "195981",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {},
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет."
        },
        {
          "product_key": "group:165644",
          "name": "Операционная система РЕД ОС",
          "selected_sku": "447373",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {},
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет."
        },
        {
          "product_key": "group:16940",
          "name": "MDaemon Messaging Server",
          "selected_sku": "19574",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {},
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет."
        },
        {
          "product_key": "group:17067",
          "name": "MDaemon Connector for Outlook",
          "selected_sku": "359835",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {},
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет."
        },
        {
          "product_key": "group:17104",
          "name": "MDaemon ActiveSync",
          "selected_sku": "359880",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {},
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет."
        }
      ],
      "public_recommendations": [],
      "api_recommendations": [
        {
          "product_key": "group:360667",
          "name": "RuDesktop",
          "selected_sku": "487234",
          "section": "Альтернатива",
          "explanation": "Альтернатива для удаленной поддержки: RuDesktop. Проверьте ОС обоих концов, доступ без оператора, одновременные сеансы, свой сервер, аудит и лицензионные единицы.",
          "relation": "alternative",
          "source": "https://rudesktop.ru/",
          "date": "2026-11-26"
        },
        {
          "product_key": "group:33846",
          "name": "RMS Удаленный доступ 7.1",
          "selected_sku": "173820",
          "section": "Альтернатива",
          "explanation": "Альтернатива для администрирования удаленных компьютеров: RMS. Проверьте платформы версии RMS 7.1, доменные права, доступ через интернет и лицензирование; равенство функций не гарантировано.",
          "relation": "alternative",
          "source": "https://rmansys.ru/features/remote-administration/",
          "date": "2026-11-26"
        }
      ],
      "relevant_count": 1,
      "api_status": 200,
      "public_api_retrieval_projection_equal": true,
      "public_sha256": "ddf4f24035ec35c7979fa806bf554a57ba60beebd4bf81091c3917e3f2870976",
      "api_sha256": "7d12dea824e9ba051e0104e9cd525e9289d806824d55dfe27d6c9bbd6ea6214f",
      "public_violations": [
        "excluded antivirus category displayed: group:124091"
      ],
      "violations": [
        "excluded antivirus category displayed: group:124091"
      ]
    },
    {
      "id": "N09",
      "expected": {
        "query": "КриптоПро CSP 5.0, не Microsoft",
        "key": "group:22268",
        "server": false,
        "excluded_vendor": "Microsoft Corporation",
        "excluded_antivirus": false,
        "constraints": {
          "version": "5.0"
        },
        "excluded_type": null
      },
      "understanding": {
        "normalized": "криптопро csp 5.0 не microsoft",
        "intent": "product",
        "entities": [
          {
            "target": "group:22268",
            "relation": "alias",
            "scope": "Group mixes 4.0 and 5.0; preserve explicit version as mandatory SKU constraint.",
            "evidence_status": "catalog_documented",
            "kind": "product",
            "product_key": "group:22268",
            "name": "Программа КриптоПро CSP 5.0",
            "matched": "крипто про csp",
            "mechanism": "normalization"
          }
        ],
        "constraints": {
          "version": "5.0"
        },
        "mechanisms": [
          "normalization"
        ],
        "sources": [
          {
            "source": "каталог",
            "date": "2026-11-26",
            "verified_by": "agent:A-1010",
            "relation": "alias",
            "from": "крипто про csp",
            "to": "group:22268",
            "scope": "Group mixes 4.0 and 5.0; preserve explicit version as mandatory SKU constraint.",
            "evidence_status": "catalog_documented",
            "note": "Supplied SPEC §1.2 and feed-profile §7; no independent full-feed verification."
          }
        ]
      },
      "results": [
        {
          "product_key": "group:22268",
          "name": "Программа КриптоПро CSP 5.0",
          "selected_sku": "197894",
          "relevant": true,
          "section": "Точное совпадение",
          "constraint_status": {
            "version": "match"
          },
          "explanation": "Найдено по нормализации / алиасу «крипто про csp»."
        },
        {
          "product_key": "group:173707",
          "name": "Kaspersky Threat Intelligence Аналитические отчеты об АРТ-угрозах",
          "selected_sku": "205735",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {
            "version": "unknown"
          },
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет. Та же функциональная категория каталога."
        },
        {
          "product_key": "group:173847",
          "name": "Kaspersky Threat Intelligence Потоки данных об угрозах",
          "selected_sku": "205829",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {
            "version": "unknown"
          },
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет. Та же функциональная категория каталога."
        },
        {
          "product_key": "group:188229",
          "name": "Рутокен ОТР",
          "selected_sku": "224311",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {
            "version": "unknown"
          },
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет. Та же функциональная категория каталога."
        },
        {
          "product_key": "group:217420",
          "name": "Kaspersky Password Manager",
          "selected_sku": "263179",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {
            "version": "unknown"
          },
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет. Та же функциональная категория каталога."
        },
        {
          "product_key": "group:248542",
          "name": "Kaspersky Digital Footprint Intelligence",
          "selected_sku": "457526",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {
            "version": "unknown"
          },
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет. Та же функциональная категория каталога."
        },
        {
          "product_key": "group:290582",
          "name": "Kaspersky Ask the Analyst",
          "selected_sku": "356043",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {
            "version": "unknown"
          },
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет. Та же функциональная категория каталога."
        },
        {
          "product_key": "group:305682",
          "name": "Kaspersky Symphony Security",
          "selected_sku": "373084",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {
            "version": "unknown"
          },
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет. Та же функциональная категория каталога."
        },
        {
          "product_key": "group:305787",
          "name": "Kaspersky Symphony MDR",
          "selected_sku": "373229",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {
            "version": "unknown"
          },
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет. Та же функциональная категория каталога."
        },
        {
          "product_key": "group:330309",
          "name": "Комплекты документации Рутокен",
          "selected_sku": "311264",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {
            "version": "unknown"
          },
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет. Та же функциональная категория каталога."
        }
      ],
      "public_recommendations": [],
      "api_recommendations": [
        {
          "product_key": "group:37267",
          "name": "Рутокен ЭЦП (Rutoken)",
          "selected_sku": "434393",
          "section": "Совместимо / может понадобиться",
          "explanation": "Для хранения ключей электронной подписи рассмотрите Рутокен ЭЦП. Уточните модель токена, драйвер, версию CSP и ОС. Токен не означает наличие сертификата подписи или права на CSP.",
          "relation": "complements",
          "source": "https://cryptopro.ru/products/equipment/usbtokens/rutoken",
          "date": "2026-11-26"
        }
      ],
      "relevant_count": 1,
      "api_status": 200,
      "public_api_retrieval_projection_equal": true,
      "public_sha256": "9b91416b602d7e3041face32bf386e9601f2c72bcd47e694f60a308d67d62ad1",
      "api_sha256": "1c189ab00820d2fe19644dd88b200a4e692decc8a54559d1935340beca3c0ca7",
      "public_violations": [],
      "violations": []
    },
    {
      "id": "N10",
      "expected": {
        "query": "крипто про csp 5.0 на 1 год, не Microsoft",
        "key": "group:22268",
        "server": false,
        "excluded_vendor": "Microsoft Corporation",
        "excluded_antivirus": false,
        "constraints": {
          "version": "5.0",
          "duration_months": 12
        },
        "excluded_type": null
      },
      "understanding": {
        "normalized": "крипто про csp 5.0 на 1 год не microsoft",
        "intent": "product",
        "entities": [
          {
            "target": "group:22268",
            "relation": "alias",
            "scope": "Group mixes 4.0 and 5.0; preserve explicit version as mandatory SKU constraint.",
            "evidence_status": "catalog_documented",
            "kind": "product",
            "product_key": "group:22268",
            "name": "Программа КриптоПро CSP 5.0",
            "matched": "крипто про csp",
            "mechanism": "alias"
          }
        ],
        "constraints": {
          "version": "5.0",
          "duration_months": 12
        },
        "mechanisms": [
          "normalization",
          "alias"
        ],
        "sources": [
          {
            "source": "каталог",
            "date": "2026-11-26",
            "verified_by": "agent:A-1010",
            "relation": "alias",
            "from": "крипто про csp",
            "to": "group:22268",
            "scope": "Group mixes 4.0 and 5.0; preserve explicit version as mandatory SKU constraint.",
            "evidence_status": "catalog_documented",
            "note": "Supplied SPEC §1.2 and feed-profile §7; no independent full-feed verification."
          }
        ]
      },
      "results": [
        {
          "product_key": "group:22268",
          "name": "Программа КриптоПро CSP 5.0",
          "selected_sku": "411620",
          "relevant": true,
          "section": "Точное совпадение",
          "constraint_status": {
            "version": "match",
            "duration_months": "match"
          },
          "explanation": "Найдено по алиасу «крипто про csp»."
        },
        {
          "product_key": "group:173707",
          "name": "Kaspersky Threat Intelligence Аналитические отчеты об АРТ-угрозах",
          "selected_sku": "205735",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {
            "version": "unknown",
            "duration_months": "unknown"
          },
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет. Та же функциональная категория каталога."
        },
        {
          "product_key": "group:173847",
          "name": "Kaspersky Threat Intelligence Потоки данных об угрозах",
          "selected_sku": "205829",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {
            "version": "unknown",
            "duration_months": "unknown"
          },
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет. Та же функциональная категория каталога."
        },
        {
          "product_key": "group:188229",
          "name": "Рутокен ОТР",
          "selected_sku": "224311",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {
            "version": "unknown",
            "duration_months": "unknown"
          },
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет. Та же функциональная категория каталога."
        },
        {
          "product_key": "group:217420",
          "name": "Kaspersky Password Manager",
          "selected_sku": "263179",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {
            "version": "unknown",
            "duration_months": "unknown"
          },
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет. Та же функциональная категория каталога."
        },
        {
          "product_key": "group:248542",
          "name": "Kaspersky Digital Footprint Intelligence",
          "selected_sku": "457526",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {
            "version": "unknown",
            "duration_months": "unknown"
          },
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет. Та же функциональная категория каталога."
        },
        {
          "product_key": "group:290582",
          "name": "Kaspersky Ask the Analyst",
          "selected_sku": "356043",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {
            "version": "unknown",
            "duration_months": "unknown"
          },
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет. Та же функциональная категория каталога."
        },
        {
          "product_key": "group:305682",
          "name": "Kaspersky Symphony Security",
          "selected_sku": "373084",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {
            "version": "unknown",
            "duration_months": "unknown"
          },
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет. Та же функциональная категория каталога."
        },
        {
          "product_key": "group:305787",
          "name": "Kaspersky Symphony MDR",
          "selected_sku": "373229",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {
            "version": "unknown",
            "duration_months": "unknown"
          },
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет. Та же функциональная категория каталога."
        },
        {
          "product_key": "group:330309",
          "name": "Комплекты документации Рутокен",
          "selected_sku": "311264",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {
            "version": "unknown",
            "duration_months": "unknown"
          },
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет. Та же функциональная категория каталога."
        }
      ],
      "public_recommendations": [],
      "api_recommendations": [
        {
          "product_key": "group:37267",
          "name": "Рутокен ЭЦП (Rutoken)",
          "selected_sku": "434393",
          "section": "Совместимо / может понадобиться",
          "explanation": "Для хранения ключей электронной подписи рассмотрите Рутокен ЭЦП. Уточните модель токена, драйвер, версию CSP и ОС. Токен не означает наличие сертификата подписи или права на CSP.",
          "relation": "complements",
          "source": "https://cryptopro.ru/products/equipment/usbtokens/rutoken",
          "date": "2026-11-26"
        }
      ],
      "relevant_count": 1,
      "api_status": 200,
      "public_api_retrieval_projection_equal": true,
      "public_sha256": "a69067f942aa734976debbccb53baee450361c2205e29c6e90423dc962a8747a",
      "api_sha256": "83ef35c73deb91fd2fa5307e346d88050cf2fd5ddfdfab510ff42060289b0fd2",
      "public_violations": [],
      "violations": []
    },
    {
      "id": "N11",
      "expected": {
        "query": "Kaspersky Small Office Security for 5 devices for 1 year without Microsoft",
        "key": "group:3761",
        "server": false,
        "excluded_vendor": "Microsoft Corporation",
        "excluded_antivirus": false,
        "constraints": {
          "devices": 5,
          "duration_months": 12
        },
        "excluded_type": null
      },
      "understanding": {
        "normalized": "kaspersky small office security for 5 devices for 1 year without microsoft",
        "intent": "product",
        "entities": [
          {
            "kind": "product",
            "product_key": "group:3761",
            "name": "Kaspersky Small Office Security",
            "matched": "kaspersky small office security",
            "mechanism": "exact"
          }
        ],
        "constraints": {
          "duration_months": 12,
          "devices": 5
        },
        "mechanisms": [
          "normalization",
          "exact"
        ],
        "sources": []
      },
      "results": [
        {
          "product_key": "group:3761",
          "name": "Kaspersky Small Office Security",
          "selected_sku": "248972",
          "relevant": true,
          "section": "Точное совпадение",
          "constraint_status": {
            "duration_months": "match",
            "devices": "match"
          },
          "explanation": "Найдено по точному названию «kaspersky small office security»."
        },
        {
          "product_key": "group:124091",
          "name": "Kaspersky Security для Microsoft Office 365",
          "selected_sku": "130063",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {
            "duration_months": "unknown",
            "devices": "unknown"
          },
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет. Та же функциональная категория каталога."
        },
        {
          "product_key": "group:192868",
          "name": "Dr.Web Mobile Security Suite",
          "selected_sku": "456079",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {
            "duration_months": "unknown",
            "devices": "unknown"
          },
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет. Та же функциональная категория каталога."
        },
        {
          "product_key": "group:271197",
          "name": "Dr.Web Enterprise Security Suite",
          "selected_sku": "532989",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {
            "duration_months": "unknown",
            "devices": "unknown"
          },
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет. Та же функциональная категория каталога."
        },
        {
          "product_key": "group:286521",
          "name": "Dr.Web CureNet!",
          "selected_sku": "356893",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {
            "duration_months": "unknown",
            "devices": "unknown"
          },
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет. Та же функциональная категория каталога."
        },
        {
          "product_key": "group:3707",
          "name": "Kaspersky Security для почтовых серверов",
          "selected_sku": "3798",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {
            "duration_months": "unknown",
            "devices": "unknown"
          },
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет. Та же функциональная категория каталога."
        },
        {
          "product_key": "group:3723",
          "name": "Kaspersky Security для интернет-шлюзов",
          "selected_sku": "3878",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {
            "duration_months": "unknown",
            "devices": "unknown"
          },
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет. Та же функциональная категория каталога."
        },
        {
          "product_key": "group:3804",
          "name": "Kaspersky Security для систем хранения данных",
          "selected_sku": "4072",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {
            "duration_months": "unknown",
            "devices": "unknown"
          },
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет. Та же функциональная категория каталога."
        },
        {
          "product_key": "group:3935",
          "name": "Kaspersky Endpoint Security для бизнеса Расширенный",
          "selected_sku": "4844",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {
            "duration_months": "unknown",
            "devices": "unknown"
          },
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет. Та же функциональная категория каталога."
        },
        {
          "product_key": "group:3953",
          "name": "Kaspersky Endpoint Security для бизнеса Стандартный",
          "selected_sku": "4925",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {
            "duration_months": "unknown",
            "devices": "unknown"
          },
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет. Та же функциональная категория каталога."
        }
      ],
      "public_recommendations": [],
      "api_recommendations": [],
      "relevant_count": 1,
      "api_status": 200,
      "public_api_retrieval_projection_equal": true,
      "public_sha256": "bd6aaa7192cc67f4f95b93dec82ac4d776bcdd95a71e630fd0a0e14ce30679a3",
      "api_sha256": "8a6aa300535dad0dad746f6993a74e1a9718b607733e6d16a2540a1d6453f851",
      "public_violations": [],
      "violations": []
    },
    {
      "id": "N12",
      "expected": {
        "query": "анидеск на 1 год, не Microsoft",
        "key": "group:306539",
        "server": false,
        "excluded_vendor": "Microsoft Corporation",
        "excluded_antivirus": false,
        "constraints": {
          "duration_months": 12
        },
        "excluded_type": null
      },
      "understanding": {
        "normalized": "анидеск на 1 год не microsoft",
        "intent": "product",
        "entities": [
          {
            "target": "group:306539",
            "relation": "alias",
            "scope": "Named entity only; preserve version, edition, OS, counts, term and renewal constraints.",
            "evidence_status": "proposed",
            "kind": "product",
            "product_key": "group:306539",
            "name": "AnyDesk",
            "matched": "анидеск",
            "mechanism": "translit"
          }
        ],
        "constraints": {
          "duration_months": 12
        },
        "mechanisms": [
          "normalization",
          "translit"
        ],
        "sources": [
          {
            "source": "каталог",
            "date": "2026-11-26",
            "verified_by": "agent:A-1010",
            "relation": "alias",
            "from": "анидеск",
            "to": "group:306539",
            "scope": "Named entity only; preserve version, edition, OS, counts, term and renewal constraints.",
            "evidence_status": "proposed",
            "note": "Proposed interpretation; source supports entity identity, not observed query usage."
          }
        ]
      },
      "results": [
        {
          "product_key": "group:306539",
          "name": "AnyDesk",
          "selected_sku": "402265",
          "relevant": true,
          "section": "Поиск по смыслу",
          "constraint_status": {
            "duration_months": "match"
          },
          "explanation": "Найдено по транслитерации (транслит) «анидеск». Предложенная интерпретация; область: Named entity only; preserve version, edition, OS, counts, term and renewal constraints."
        },
        {
          "product_key": "group:61968",
          "name": "TeamViewer",
          "selected_sku": "61065",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {
            "duration_months": "unknown"
          },
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет. Та же функциональная категория каталога."
        },
        {
          "product_key": "group:121231",
          "name": "Astra Linux Special Edition",
          "selected_sku": "531861",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {
            "duration_months": "unknown"
          },
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет."
        },
        {
          "product_key": "group:123659",
          "name": "Traffic Inspector Anti-Spam powered by Kaspersky",
          "selected_sku": "37824",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {
            "duration_months": "unknown"
          },
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет."
        },
        {
          "product_key": "group:124091",
          "name": "Kaspersky Security для Microsoft Office 365",
          "selected_sku": "130063",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {
            "duration_months": "unknown"
          },
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет."
        },
        {
          "product_key": "group:165034",
          "name": "Microsoft 365 Family (для семьи)",
          "selected_sku": "195981",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {
            "duration_months": "unknown"
          },
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет."
        },
        {
          "product_key": "group:165644",
          "name": "Операционная система РЕД ОС",
          "selected_sku": "447373",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {
            "duration_months": "unknown"
          },
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет."
        },
        {
          "product_key": "group:16940",
          "name": "MDaemon Messaging Server",
          "selected_sku": "19574",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {
            "duration_months": "unknown"
          },
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет."
        },
        {
          "product_key": "group:17067",
          "name": "MDaemon Connector for Outlook",
          "selected_sku": "359835",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {
            "duration_months": "unknown"
          },
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет."
        },
        {
          "product_key": "group:17104",
          "name": "MDaemon ActiveSync",
          "selected_sku": "359880",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {
            "duration_months": "unknown"
          },
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет."
        }
      ],
      "public_recommendations": [],
      "api_recommendations": [
        {
          "product_key": "group:360667",
          "name": "RuDesktop",
          "selected_sku": "487234",
          "section": "Альтернатива",
          "explanation": "Альтернатива для удаленной поддержки: RuDesktop. Проверьте ОС обоих концов, доступ без оператора, одновременные сеансы, свой сервер, аудит и лицензионные единицы.",
          "relation": "alternative",
          "source": "https://rudesktop.ru/",
          "date": "2026-11-26"
        },
        {
          "product_key": "group:33846",
          "name": "RMS Удаленный доступ 7.1",
          "selected_sku": "173820",
          "section": "Альтернатива",
          "explanation": "Альтернатива для администрирования удаленных компьютеров: RMS. Проверьте платформы версии RMS 7.1, доменные права, доступ через интернет и лицензирование; равенство функций не гарантировано.",
          "relation": "alternative",
          "source": "https://rmansys.ru/features/remote-administration/",
          "date": "2026-11-26"
        }
      ],
      "relevant_count": 1,
      "api_status": 200,
      "public_api_retrieval_projection_equal": true,
      "public_sha256": "82e281632437b2fe2da14befa63529f8a2fb1f8171e330d64f626d4bf7963447",
      "api_sha256": "0b8ea088feb6cd28248a648a9fd9e30e19b708e6dd14607c8c55492d41d68fb9",
      "public_violations": [
        "excluded vendor displayed: group:165034"
      ],
      "violations": [
        "excluded vendor displayed: group:165034"
      ]
    },
    {
      "id": "N13",
      "expected": {
        "query": "Astra Linux Special Edition, не Microsoft",
        "key": "group:121231",
        "server": false,
        "excluded_vendor": "Microsoft Corporation",
        "excluded_antivirus": false,
        "constraints": {},
        "excluded_type": null
      },
      "understanding": {
        "normalized": "astra linux special edition не microsoft",
        "intent": "product",
        "entities": [
          {
            "kind": "product",
            "product_key": "group:121231",
            "name": "Astra Linux Special Edition",
            "matched": "astra linux special edition",
            "mechanism": "exact"
          }
        ],
        "constraints": {
          "edition": "special edition",
          "os": [
            "Astra Linux"
          ]
        },
        "mechanisms": [
          "normalization",
          "exact"
        ],
        "sources": []
      },
      "results": [
        {
          "product_key": "group:121231",
          "name": "Astra Linux Special Edition",
          "selected_sku": "517991",
          "relevant": true,
          "section": "Точное совпадение",
          "constraint_status": {
            "edition": "match",
            "os": "match"
          },
          "explanation": "Найдено по точному названию «astra linux special edition»."
        },
        {
          "product_key": "group:165644",
          "name": "Операционная система РЕД ОС",
          "selected_sku": "447373",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {
            "edition": "unknown",
            "os": "unknown"
          },
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет. Запрошенная редакция «special edition» для этого товара не подтверждена. Та же функциональная категория каталога."
        },
        {
          "product_key": "group:387995",
          "name": "«Альт Домен»",
          "selected_sku": "470010",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {
            "edition": "unknown",
            "os": "unknown"
          },
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет. Запрошенная редакция «special edition» для этого товара не подтверждена. Та же функциональная категория каталога."
        },
        {
          "product_key": "group:388019",
          "name": "Альт СП 10",
          "selected_sku": "469679",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {
            "edition": "unknown",
            "os": "unknown"
          },
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет. Запрошенная редакция «special edition» для этого товара не подтверждена. Та же функциональная категория каталога."
        },
        {
          "product_key": "group:407730",
          "name": "Альт Рабочая станция 11",
          "selected_sku": "494452",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {
            "edition": "unknown",
            "os": "unknown"
          },
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет. Запрошенная редакция «special edition» для этого товара не подтверждена. Та же функциональная категория каталога."
        },
        {
          "product_key": "group:408092",
          "name": "Альт Домен 11",
          "selected_sku": "494940",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {
            "edition": "unknown",
            "os": "unknown"
          },
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет. Запрошенная редакция «special edition» для этого товара не подтверждена. Та же функциональная категория каталога."
        },
        {
          "product_key": "group:408335",
          "name": "Альт Сервер 11",
          "selected_sku": "495105",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {
            "edition": "unknown",
            "os": "unknown"
          },
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет. Запрошенная редакция «special edition» для этого товара не подтверждена. Та же функциональная категория каталога."
        },
        {
          "product_key": "group:409900",
          "name": "Альт Образование 11",
          "selected_sku": "496971",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {
            "edition": "unknown",
            "os": "unknown"
          },
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет. Запрошенная редакция «special edition» для этого товара не подтверждена. Та же функциональная категория каталога."
        },
        {
          "product_key": "group:442768",
          "name": "Альт Оркестрация 11",
          "selected_sku": "537085",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {
            "edition": "unknown",
            "os": "unknown"
          },
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет. Запрошенная редакция «special edition» для этого товара не подтверждена. Та же функциональная категория каталога."
        },
        {
          "product_key": "group:123659",
          "name": "Traffic Inspector Anti-Spam powered by Kaspersky",
          "selected_sku": "37824",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {
            "edition": "unknown",
            "os": "unknown"
          },
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет. Запрошенная редакция «special edition» для этого товара не подтверждена."
        }
      ],
      "public_recommendations": [],
      "api_recommendations": [
        {
          "product_key": "group:344604",
          "name": "МойОфис Стандартный 3",
          "selected_sku": "420216",
          "section": "Совместимо / может понадобиться",
          "explanation": "Для работы с документами на рабочем месте рассмотрите МойОфис. Общие требования упоминают Astra; для МойОфис Стандартный 3 проверьте точную редакцию ОС и руководство версии. Сертификат этой пары не проверен.",
          "relation": "complements",
          "source": "https://support.myoffice.ru/docs/getting-started/system-requirements/",
          "date": "2026-11-26"
        },
        {
          "product_key": "group:222227",
          "name": "«Р7-Офис» для юридических лиц",
          "selected_sku": "267672",
          "section": "Совместимо / может понадобиться",
          "explanation": "Для документов и таблиц рассмотрите Р7-Офис. Платформы Linux указаны вендором; поддержку вашей версии Р7 и Astra, архитектуры и макросов нужно проверить.",
          "relation": "complements",
          "source": "https://r7-office.ru/",
          "date": "2026-11-26"
        },
        {
          "product_key": "group:173614",
          "name": "Кибер Бэкап Стандартная редакция",
          "selected_sku": "530623",
          "section": "Совместимо / может понадобиться",
          "explanation": "Для восстановления рабочего места после сбоя рассмотрите резервное копирование. Проверьте поддерживаемые версии Astra, агент, защищаемую нагрузку и восстановление. Это шаблон задачи без сертификата пары.",
          "relation": "complements",
          "source": "https://cyberprotect.ru/products/",
          "date": "2026-11-26"
        },
        {
          "product_key": "group:360667",
          "name": "RuDesktop",
          "selected_sku": "487234",
          "section": "Совместимо / может понадобиться",
          "explanation": "Для удаленной поддержки рабочего места рассмотрите RuDesktop. Проверьте версии Astra и клиента, права доступа, аудит и единицы лицензирования; точная конфигурация не сертифицирована этой записью.",
          "relation": "complements",
          "source": "https://rudesktop.ru/",
          "date": "2026-11-26"
        }
      ],
      "relevant_count": 1,
      "api_status": 200,
      "public_api_retrieval_projection_equal": true,
      "public_sha256": "3982016e9ab5a074a5c17ac51ded49de6d0632b69c10afd0684873a90db80514",
      "api_sha256": "81ddc3bcc9fbb749bcce38bdffbb874bf94e76a0d4af7878ee7af15f23c539eb",
      "public_violations": [],
      "violations": []
    },
    {
      "id": "N14",
      "expected": {
        "query": "не только сервер",
        "key": null,
        "server": true,
        "excluded_vendor": null,
        "excluded_antivirus": false,
        "constraints": {},
        "excluded_type": null
      },
      "understanding": {
        "normalized": "не только сервер",
        "intent": "hardware_category",
        "entities": [
          {
            "target": "category:servers",
            "relation": "alias",
            "scope": "Complete rack/micro servers only; exclude chassis, options, parts and software.",
            "evidence_status": "brief_supplied",
            "kind": "category",
            "name": "servers",
            "semantic_category": "servers",
            "product_type": "электроника",
            "product_keys": [
              "url:https://store.softline.ru/depo/3470s2a-1-438239/",
              "url:https://store.softline.ru/depo/3470s2a-2-438240/",
              "url:https://store.softline.ru/depo/3470s2a-3-438241/",
              "url:https://store.softline.ru/depo/3470e2a-6-467607/",
              "url:https://store.softline.ru/depo/3470e2a-7-467608/",
              "url:https://store.softline.ru/depo/3470e2a-8-467609/",
              "url:https://store.softline.ru/depo/3470z1a-4-467610/",
              "url:https://store.softline.ru/supermicro/sys-621p-trt-482054/",
              "url:https://store.softline.ru/supermicro/sys-621p-tr-482071/",
              "url:https://store.softline.ru/depo/depo-storm-3470u1a-528223/",
              "url:https://store.softline.ru/depo/depo-storm-3470g2a-528224/",
              "url:https://store.softline.ru/depo/depo-storm-3470z1a-528225/",
              "url:https://store.softline.ru/depo/1040c2x-op-n3060-4gb3sl1-1dt240-cc-4glan-bkt-car1s-531625/",
              "url:https://store.softline.ru/inferit/ifs-00909-542026/",
              "url:https://store.softline.ru/inferit/ifs-00908-542027/",
              "url:https://store.softline.ru/inferit/ifs-00911-542028/",
              "url:https://store.softline.ru/inferit/ifs-00912-542029/",
              "url:https://store.softline.ru/inferit/ifs-00910-542030/",
              "url:https://store.softline.ru/inferit/ifs-00886-542031/",
              "url:https://store.softline.ru/inferit/ifs-00888-542032/"
            ],
            "category_ids": [
              "86563",
              "87268"
            ],
            "matched": "сервер",
            "mechanism": "alias"
          }
        ],
        "constraints": {},
        "mechanisms": [
          "alias"
        ],
        "sources": [
          {
            "source": "каталог",
            "date": "2026-11-26",
            "verified_by": "agent:A-1010",
            "relation": "alias",
            "from": "сервер",
            "to": "category:servers",
            "scope": "Complete rack/micro servers only; exclude chassis, options, parts and software.",
            "evidence_status": "brief_supplied",
            "note": "Semantic intent from SPEC F2/AC-2 and supplied feed profile; no arbitrary exact SKU selection."
          }
        ]
      },
      "results": [
        {
          "product_key": "url:https://store.softline.ru/depo/1040c2x-op-n3060-4gb3sl1-1dt240-cc-4glan-bkt-car1s-531625/",
          "name": "Микросервер DEPO Stream 1040C2X",
          "selected_sku": "531625",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу «сервер». Серверное оборудование по намерению."
        },
        {
          "product_key": "url:https://store.softline.ru/depo/3470e2a-6-467607/",
          "name": "Rack-сервер DEPO Storm 3470E2A",
          "selected_sku": "467607",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу «сервер». Серверное оборудование по намерению."
        },
        {
          "product_key": "url:https://store.softline.ru/depo/3470e2a-7-467608/",
          "name": "Rack-сервер DEPO Storm 3470E2A",
          "selected_sku": "467608",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу «сервер». Серверное оборудование по намерению."
        },
        {
          "product_key": "url:https://store.softline.ru/depo/3470e2a-8-467609/",
          "name": "Rack-сервер DEPO Storm 3470E2A",
          "selected_sku": "467609",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу «сервер». Серверное оборудование по намерению."
        },
        {
          "product_key": "url:https://store.softline.ru/depo/3470s2a-1-438239/",
          "name": "Rack-сервер DEPO Storm 3470S2A",
          "selected_sku": "438239",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу «сервер». Серверное оборудование по намерению."
        },
        {
          "product_key": "url:https://store.softline.ru/depo/3470s2a-2-438240/",
          "name": "Rack-сервер DEPO Storm 3470S2A",
          "selected_sku": "438240",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу «сервер». Серверное оборудование по намерению."
        },
        {
          "product_key": "url:https://store.softline.ru/depo/3470s2a-3-438241/",
          "name": "Rack-сервер DEPO Storm 3470S2A",
          "selected_sku": "438241",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу «сервер». Серверное оборудование по намерению."
        },
        {
          "product_key": "url:https://store.softline.ru/depo/3470z1a-4-467610/",
          "name": "Rack-сервер DEPO Storm 3470Z1A",
          "selected_sku": "467610",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу «сервер». Серверное оборудование по намерению."
        },
        {
          "product_key": "url:https://store.softline.ru/depo/depo-storm-3470g2a-528224/",
          "name": "Rack-сервер DEPO Storm 3470G2A",
          "selected_sku": "528224",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу «сервер». Серверное оборудование по намерению."
        },
        {
          "product_key": "url:https://store.softline.ru/depo/depo-storm-3470u1a-528223/",
          "name": "Rack-сервер DEPO Storm 3470U1A",
          "selected_sku": "528223",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу «сервер». Серверное оборудование по намерению."
        }
      ],
      "public_recommendations": [],
      "api_recommendations": [],
      "relevant_count": 20,
      "api_status": 200,
      "public_api_retrieval_projection_equal": true,
      "public_sha256": "85e23d820cede5ae09f105b29457ec970f015c7337f10b1525d1b3a2abef6adc",
      "api_sha256": "baf380126172352d331e0cf5923415bee24f55d135d197892519b2417c177368",
      "public_violations": [],
      "violations": []
    },
    {
      "id": "N15",
      "expected": {
        "query": "not only AnyDesk",
        "key": "group:306539",
        "server": false,
        "excluded_vendor": null,
        "excluded_antivirus": false,
        "constraints": {},
        "excluded_type": null
      },
      "understanding": {
        "normalized": "not only anydesk",
        "intent": "product",
        "entities": [
          {
            "kind": "product",
            "product_key": "group:306539",
            "name": "AnyDesk",
            "matched": "anydesk",
            "mechanism": "exact"
          }
        ],
        "constraints": {},
        "mechanisms": [
          "normalization",
          "exact"
        ],
        "sources": []
      },
      "results": [
        {
          "product_key": "group:306539",
          "name": "AnyDesk",
          "selected_sku": "494431",
          "relevant": true,
          "section": "Точное совпадение",
          "constraint_status": {},
          "explanation": "Найдено по точному названию «anydesk»."
        },
        {
          "product_key": "group:61968",
          "name": "TeamViewer",
          "selected_sku": "61065",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {},
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет. Та же функциональная категория каталога."
        },
        {
          "product_key": "group:121231",
          "name": "Astra Linux Special Edition",
          "selected_sku": "531861",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {},
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет."
        },
        {
          "product_key": "group:123659",
          "name": "Traffic Inspector Anti-Spam powered by Kaspersky",
          "selected_sku": "37824",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {},
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет."
        },
        {
          "product_key": "group:124091",
          "name": "Kaspersky Security для Microsoft Office 365",
          "selected_sku": "130063",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {},
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет."
        },
        {
          "product_key": "group:165034",
          "name": "Microsoft 365 Family (для семьи)",
          "selected_sku": "195981",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {},
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет."
        },
        {
          "product_key": "group:165644",
          "name": "Операционная система РЕД ОС",
          "selected_sku": "447373",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {},
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет."
        },
        {
          "product_key": "group:16940",
          "name": "MDaemon Messaging Server",
          "selected_sku": "19574",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {},
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет."
        },
        {
          "product_key": "group:17067",
          "name": "MDaemon Connector for Outlook",
          "selected_sku": "359835",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {},
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет."
        },
        {
          "product_key": "group:17104",
          "name": "MDaemon ActiveSync",
          "selected_sku": "359880",
          "relevant": false,
          "section": "Популярное в категории",
          "constraint_status": {},
          "explanation": "Резервная подборка каталога; совпадение не подтверждено; данных о продажах нет."
        }
      ],
      "public_recommendations": [],
      "api_recommendations": [
        {
          "product_key": "group:360667",
          "name": "RuDesktop",
          "selected_sku": "487234",
          "section": "Альтернатива",
          "explanation": "Альтернатива для удаленной поддержки: RuDesktop. Проверьте ОС обоих концов, доступ без оператора, одновременные сеансы, свой сервер, аудит и лицензионные единицы.",
          "relation": "alternative",
          "source": "https://rudesktop.ru/",
          "date": "2026-11-26"
        },
        {
          "product_key": "group:33846",
          "name": "RMS Удаленный доступ 7.1",
          "selected_sku": "173820",
          "section": "Альтернатива",
          "explanation": "Альтернатива для администрирования удаленных компьютеров: RMS. Проверьте платформы версии RMS 7.1, доменные права, доступ через интернет и лицензирование; равенство функций не гарантировано.",
          "relation": "alternative",
          "source": "https://rmansys.ru/features/remote-administration/",
          "date": "2026-11-26"
        }
      ],
      "relevant_count": 1,
      "api_status": 200,
      "public_api_retrieval_projection_equal": true,
      "public_sha256": "92987180eab4540789a3db9b16adfb057902f9916dbaa698e2a7bd311f691d8d",
      "api_sha256": "8122b401d7d5b0cca5cfcbe80fee03b6a9d87edb85ea94a31b8ebe31593f9cbd",
      "public_violations": [],
      "violations": []
    },
    {
      "id": "N16",
      "expected": {
        "query": "офис не только Microsoft",
        "key": null,
        "server": false,
        "excluded_vendor": null,
        "excluded_antivirus": false,
        "constraints": {},
        "excluded_type": null
      },
      "understanding": {
        "normalized": "офис не только microsoft",
        "intent": "software_category",
        "entities": [
          {
            "target": "category:office-suites",
            "relation": "slang",
            "scope": "Category/vendor only; preserve OS, users/devices, term and licence conditions.",
            "evidence_status": "brief_supplied",
            "kind": "category",
            "name": "office-suites",
            "semantic_category": "office-suites",
            "product_type": "софт",
            "product_keys": [
              "group:162056",
              "group:161807",
              "group:161788",
              "group:24300",
              "group:65743",
              "group:65824",
              "group:165034",
              "group:283494",
              "group:222227",
              "group:222293",
              "group:255172",
              "group:169704",
              "group:284105",
              "group:3170",
              "group:330399",
              "group:344604",
              "group:391335",
              "group:391338",
              "group:414853"
            ],
            "category_ids": [
              "1145",
              "222323"
            ],
            "matched": "офис",
            "mechanism": "slang"
          }
        ],
        "constraints": {},
        "mechanisms": [
          "normalization",
          "slang"
        ],
        "sources": [
          {
            "source": "каталог",
            "date": "2026-11-26",
            "verified_by": "agent:A-1010",
            "relation": "slang",
            "from": "офис",
            "to": "category:office-suites",
            "scope": "Category/vendor only; preserve OS, users/devices, term and licence conditions.",
            "evidence_status": "brief_supplied",
            "note": "Office suites/workplace task; do not force Microsoft or a home/family licence."
          }
        ]
      },
      "results": [
        {
          "product_key": "group:165034",
          "name": "Microsoft 365 Family (для семьи)",
          "selected_sku": "195981",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу (жаргон) «офис». Соответствует области категории. Приоритет продукта из проверенного каталожного словаря."
        },
        {
          "product_key": "group:391338",
          "name": "Microsoft Office 2024 для дома и бизнеса",
          "selected_sku": "473582",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу (жаргон) «офис». Соответствует области категории. Приоритет продукта из проверенного каталожного словаря."
        },
        {
          "product_key": "group:283494",
          "name": "Microsoft 365 Personal (Персональный)",
          "selected_sku": "195982",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу (жаргон) «офис». Соответствует области категории."
        },
        {
          "product_key": "group:391335",
          "name": "Microsoft Office 2024 для дома и учёбы",
          "selected_sku": "473568",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу (жаргон) «офис». Соответствует области категории."
        },
        {
          "product_key": "group:414853",
          "name": "МойОфис Стандартный. Сертифицированный",
          "selected_sku": "502704",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу (жаргон) «офис». Соответствует области категории."
        },
        {
          "product_key": "group:161788",
          "name": "Microsoft Office Standard 2019",
          "selected_sku": "3040",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу (жаргон) «офис». Соответствует области категории."
        },
        {
          "product_key": "group:161807",
          "name": "Microsoft Office Professional Plus 2021",
          "selected_sku": "2962",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу (жаргон) «офис». Соответствует области категории."
        },
        {
          "product_key": "group:162056",
          "name": "Microsoft Office Standard for Mac 2021",
          "selected_sku": "1894",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу (жаргон) «офис». Соответствует области категории."
        },
        {
          "product_key": "group:169704",
          "name": "Microsoft 365 бизнес стандарт",
          "selected_sku": "335766",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу (жаргон) «офис». Соответствует области категории."
        },
        {
          "product_key": "group:222227",
          "name": "«Р7-Офис» для юридических лиц",
          "selected_sku": "267672",
          "relevant": true,
          "section": "По намерению",
          "constraint_status": {},
          "explanation": "Найдено по алиасу (жаргон) «офис». Соответствует области категории."
        }
      ],
      "public_recommendations": [],
      "api_recommendations": [
        {
          "product_key": "group:344604",
          "name": "МойОфис Стандартный 3",
          "selected_sku": "420216",
          "section": "Альтернатива",
          "explanation": "Альтернатива для редактирования документов: МойОфис. Проверьте документы DOCX/XLSX/PPTX, макросы, почту и права лицензии; функциональная замена не гарантирована.",
          "relation": "alternative",
          "source": "https://support.myoffice.ru/docs/getting-started/system-requirements/",
          "date": "2026-11-26"
        }
      ],
      "relevant_count": 19,
      "api_status": 200,
      "public_api_retrieval_projection_equal": true,
      "public_sha256": "847fff1e3795e8f9ce02ccccbcf62fbf3c84f038c607303f042983158c05bf64",
      "api_sha256": "39633321f8cc2421e05cc35bb9d41440bdaff00e1156e866f8b3157d89e36e0b",
      "public_violations": [],
      "violations": []
    }
  ],
  "source_witnesses": {
    "531625": {
      "product_key": "url:https://store.softline.ru/depo/1040c2x-op-n3060-4gb3sl1-1dt240-cc-4glan-bkt-car1s-531625/",
      "name": "Микросервер DEPO Stream 1040C2X",
      "vendor": "DEPO",
      "product_type": "электроника",
      "category_ids": [
        "87268"
      ],
      "category_path": [
        "Серверы и опции",
        "Микросерверы"
      ],
      "variant": {
        "sku": "531625",
        "name": "Микросервер DEPO Stream 1040C2X",
        "url": "https://store.softline.ru/depo/1040c2x-op-n3060-4gb3sl1-1dt240-cc-4glan-bkt-car1s-531625/",
        "params": [
          {
            "name": "Серия сервера",
            "value": "Stream",
            "unit": null
          },
          {
            "name": "Высота Rackmount",
            "value": "1U",
            "unit": null
          },
          {
            "name": "Серия процессора",
            "value": "Celeron",
            "unit": null
          },
          {
            "name": "Архитектура процессора",
            "value": "Braswell",
            "unit": null
          },
          {
            "name": "Частота процессора",
            "value": "1.6",
            "unit": "ГГц"
          },
          {
            "name": "Установлено CPU",
            "value": "1",
            "unit": null
          },
          {
            "name": "Видеоинтерфейс",
            "value": "VGA",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "электроника",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "физическая",
            "unit": null
          }
        ]
      }
    },
    "467607": {
      "product_key": "url:https://store.softline.ru/depo/3470e2a-6-467607/",
      "name": "Rack-сервер DEPO Storm 3470E2A",
      "vendor": "DEPO",
      "product_type": "электроника",
      "category_ids": [
        "86563"
      ],
      "category_path": [
        "Серверы и опции",
        "Rack-серверы"
      ],
      "variant": {
        "sku": "467607",
        "name": "Rack-сервер DEPO Storm 3470E2A",
        "url": "https://store.softline.ru/depo/3470e2a-6-467607/",
        "params": [
          {
            "name": "Тип памяти",
            "value": "DDR4",
            "unit": null
          },
          {
            "name": "Высота Rackmount",
            "value": "2U",
            "unit": null
          },
          {
            "name": "Серия процессора",
            "value": "Xeon Silver",
            "unit": null
          },
          {
            "name": "К-во модулей БП",
            "value": "2",
            "unit": null
          },
          {
            "name": "Поддерживается CPU",
            "value": "2",
            "unit": null
          },
          {
            "name": "Мощность БП",
            "value": "800",
            "unit": "Вт"
          },
          {
            "name": "Частота процессора",
            "value": "2.1",
            "unit": "ГГц"
          },
          {
            "name": "Установлено CPU",
            "value": "2",
            "unit": null
          },
          {
            "name": "К-во слотов памяти",
            "value": "32",
            "unit": null
          },
          {
            "name": "Видеоинтерфейс",
            "value": "VGA",
            "unit": null
          },
          {
            "name": "Серия сервера",
            "value": "Storm",
            "unit": null
          },
          {
            "name": "Архитектура процессора",
            "value": "Ice Lake",
            "unit": null
          },
          {
            "name": "Макс. объем памяти",
            "value": "4096",
            "unit": "ГБ"
          },
          {
            "name": "Сокет",
            "value": "LGA 4189",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "электроника",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "физическая",
            "unit": null
          }
        ]
      }
    },
    "467608": {
      "product_key": "url:https://store.softline.ru/depo/3470e2a-7-467608/",
      "name": "Rack-сервер DEPO Storm 3470E2A",
      "vendor": "DEPO",
      "product_type": "электроника",
      "category_ids": [
        "86563"
      ],
      "category_path": [
        "Серверы и опции",
        "Rack-серверы"
      ],
      "variant": {
        "sku": "467608",
        "name": "Rack-сервер DEPO Storm 3470E2A",
        "url": "https://store.softline.ru/depo/3470e2a-7-467608/",
        "params": [
          {
            "name": "Тип памяти",
            "value": "DDR4",
            "unit": null
          },
          {
            "name": "Высота Rackmount",
            "value": "2U",
            "unit": null
          },
          {
            "name": "Серия процессора",
            "value": "Xeon Gold",
            "unit": null
          },
          {
            "name": "К-во модулей БП",
            "value": "2",
            "unit": null
          },
          {
            "name": "Поддерживается CPU",
            "value": "2",
            "unit": null
          },
          {
            "name": "Мощность БП",
            "value": "800",
            "unit": "Вт"
          },
          {
            "name": "Установлено CPU",
            "value": "2",
            "unit": null
          },
          {
            "name": "Частота процессора",
            "value": "3",
            "unit": "ГГц"
          },
          {
            "name": "К-во слотов памяти",
            "value": "32",
            "unit": null
          },
          {
            "name": "Видеоинтерфейс",
            "value": "VGA",
            "unit": null
          },
          {
            "name": "Серия сервера",
            "value": "Storm",
            "unit": null
          },
          {
            "name": "Архитектура процессора",
            "value": "Ice Lake",
            "unit": null
          },
          {
            "name": "Макс. объем памяти",
            "value": "4096",
            "unit": "ГБ"
          },
          {
            "name": "Сокет",
            "value": "LGA 4189",
            "unit": null
          },
          {
            "name": "Контроллер дисков",
            "value": "LSI MegaRAID 9460-16i",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "электроника",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "физическая",
            "unit": null
          }
        ]
      }
    },
    "467609": {
      "product_key": "url:https://store.softline.ru/depo/3470e2a-8-467609/",
      "name": "Rack-сервер DEPO Storm 3470E2A",
      "vendor": "DEPO",
      "product_type": "электроника",
      "category_ids": [
        "86563"
      ],
      "category_path": [
        "Серверы и опции",
        "Rack-серверы"
      ],
      "variant": {
        "sku": "467609",
        "name": "Rack-сервер DEPO Storm 3470E2A",
        "url": "https://store.softline.ru/depo/3470e2a-8-467609/",
        "params": [
          {
            "name": "Тип памяти",
            "value": "DDR4",
            "unit": null
          },
          {
            "name": "Высота Rackmount",
            "value": "2U",
            "unit": null
          },
          {
            "name": "Серия процессора",
            "value": "Xeon Gold",
            "unit": null
          },
          {
            "name": "К-во модулей БП",
            "value": "2",
            "unit": null
          },
          {
            "name": "Поддерживается CPU",
            "value": "2",
            "unit": null
          },
          {
            "name": "Мощность БП",
            "value": "800",
            "unit": "Вт"
          },
          {
            "name": "Установлено CPU",
            "value": "2",
            "unit": null
          },
          {
            "name": "Частота процессора",
            "value": "3.6",
            "unit": "ГГц"
          },
          {
            "name": "К-во слотов памяти",
            "value": "32",
            "unit": null
          },
          {
            "name": "Видеоинтерфейс",
            "value": "VGA",
            "unit": null
          },
          {
            "name": "Серия сервера",
            "value": "Storm",
            "unit": null
          },
          {
            "name": "Архитектура процессора",
            "value": "Ice Lake",
            "unit": null
          },
          {
            "name": "Макс. объем памяти",
            "value": "4096",
            "unit": "ГБ"
          },
          {
            "name": "Сокет",
            "value": "LGA 4189",
            "unit": null
          },
          {
            "name": "Контроллер дисков",
            "value": "LSI MegaRAID 9460-16i",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "электроника",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "физическая",
            "unit": null
          }
        ]
      }
    },
    "438239": {
      "product_key": "url:https://store.softline.ru/depo/3470s2a-1-438239/",
      "name": "Rack-сервер DEPO Storm 3470S2A",
      "vendor": "DEPO",
      "product_type": "электроника",
      "category_ids": [
        "86563"
      ],
      "category_path": [
        "Серверы и опции",
        "Rack-серверы"
      ],
      "variant": {
        "sku": "438239",
        "name": "Rack-сервер DEPO Storm 3470S2A",
        "url": "https://store.softline.ru/depo/3470s2a-1-438239/",
        "params": [
          {
            "name": "Серия сервера",
            "value": "Storm",
            "unit": null
          },
          {
            "name": "Высота Rackmount",
            "value": "2U",
            "unit": null
          },
          {
            "name": "Серия процессора",
            "value": "Xeon Silver",
            "unit": null
          },
          {
            "name": "Архитектура процессора",
            "value": "Ice Lake",
            "unit": null
          },
          {
            "name": "Сокет",
            "value": "LGA 4189",
            "unit": null
          },
          {
            "name": "Частота процессора",
            "value": "2.1",
            "unit": "ГГц"
          },
          {
            "name": "Установлено CPU",
            "value": "2",
            "unit": null
          },
          {
            "name": "Поддерживается CPU",
            "value": "2",
            "unit": null
          },
          {
            "name": "К-во слотов памяти",
            "value": "32",
            "unit": null
          },
          {
            "name": "Тип памяти",
            "value": "DDR4",
            "unit": null
          },
          {
            "name": "Макс. объем памяти",
            "value": "4096",
            "unit": "ГБ"
          },
          {
            "name": "Контроллер дисков",
            "value": "LSI MegaRAID 9361-24i",
            "unit": null
          },
          {
            "name": "Мощность БП",
            "value": "1300",
            "unit": "Вт"
          },
          {
            "name": "К-во модулей БП",
            "value": "2",
            "unit": null
          },
          {
            "name": "Видеоинтерфейс",
            "value": "VGA",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "электроника",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "физическая",
            "unit": null
          }
        ]
      }
    },
    "438240": {
      "product_key": "url:https://store.softline.ru/depo/3470s2a-2-438240/",
      "name": "Rack-сервер DEPO Storm 3470S2A",
      "vendor": "DEPO",
      "product_type": "электроника",
      "category_ids": [
        "86563"
      ],
      "category_path": [
        "Серверы и опции",
        "Rack-серверы"
      ],
      "variant": {
        "sku": "438240",
        "name": "Rack-сервер DEPO Storm 3470S2A",
        "url": "https://store.softline.ru/depo/3470s2a-2-438240/",
        "params": [
          {
            "name": "Тип памяти",
            "value": "DDR4",
            "unit": null
          },
          {
            "name": "Высота Rackmount",
            "value": "2U",
            "unit": null
          },
          {
            "name": "Серия процессора",
            "value": "Xeon Gold",
            "unit": null
          },
          {
            "name": "К-во модулей БП",
            "value": "2",
            "unit": null
          },
          {
            "name": "Поддерживается CPU",
            "value": "2",
            "unit": null
          },
          {
            "name": "Установлено CPU",
            "value": "2",
            "unit": null
          },
          {
            "name": "Частота процессора",
            "value": "3",
            "unit": "ГГц"
          },
          {
            "name": "К-во слотов памяти",
            "value": "32",
            "unit": null
          },
          {
            "name": "Видеоинтерфейс",
            "value": "VGA",
            "unit": null
          },
          {
            "name": "Мощность БП",
            "value": "1300",
            "unit": "Вт"
          },
          {
            "name": "Серия сервера",
            "value": "Storm",
            "unit": null
          },
          {
            "name": "Архитектура процессора",
            "value": "Ice Lake",
            "unit": null
          },
          {
            "name": "Макс. объем памяти",
            "value": "4096",
            "unit": "ГБ"
          },
          {
            "name": "Контроллер дисков",
            "value": "LSI MegaRAID 9361-24i",
            "unit": null
          },
          {
            "name": "Сокет",
            "value": "LGA 4189",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "электроника",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "физическая",
            "unit": null
          }
        ]
      }
    },
    "438241": {
      "product_key": "url:https://store.softline.ru/depo/3470s2a-3-438241/",
      "name": "Rack-сервер DEPO Storm 3470S2A",
      "vendor": "DEPO",
      "product_type": "электроника",
      "category_ids": [
        "86563"
      ],
      "category_path": [
        "Серверы и опции",
        "Rack-серверы"
      ],
      "variant": {
        "sku": "438241",
        "name": "Rack-сервер DEPO Storm 3470S2A",
        "url": "https://store.softline.ru/depo/3470s2a-3-438241/",
        "params": [
          {
            "name": "Тип памяти",
            "value": "DDR4",
            "unit": null
          },
          {
            "name": "Высота Rackmount",
            "value": "2U",
            "unit": null
          },
          {
            "name": "Серия процессора",
            "value": "Xeon Gold",
            "unit": null
          },
          {
            "name": "К-во модулей БП",
            "value": "2",
            "unit": null
          },
          {
            "name": "Поддерживается CPU",
            "value": "2",
            "unit": null
          },
          {
            "name": "Установлено CPU",
            "value": "2",
            "unit": null
          },
          {
            "name": "Частота процессора",
            "value": "3",
            "unit": "ГГц"
          },
          {
            "name": "К-во слотов памяти",
            "value": "32",
            "unit": null
          },
          {
            "name": "Видеоинтерфейс",
            "value": "VGA",
            "unit": null
          },
          {
            "name": "Мощность БП",
            "value": "1300",
            "unit": "Вт"
          },
          {
            "name": "Серия сервера",
            "value": "Storm",
            "unit": null
          },
          {
            "name": "Архитектура процессора",
            "value": "Ice Lake",
            "unit": null
          },
          {
            "name": "Макс. объем памяти",
            "value": "4096",
            "unit": "ГБ"
          },
          {
            "name": "Контроллер дисков",
            "value": "LSI MegaRAID 9361-24i",
            "unit": null
          },
          {
            "name": "Сокет",
            "value": "LGA 4189",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "электроника",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "физическая",
            "unit": null
          }
        ]
      }
    },
    "467610": {
      "product_key": "url:https://store.softline.ru/depo/3470z1a-4-467610/",
      "name": "Rack-сервер DEPO Storm 3470Z1A",
      "vendor": "DEPO",
      "product_type": "электроника",
      "category_ids": [
        "86563"
      ],
      "category_path": [
        "Серверы и опции",
        "Rack-серверы"
      ],
      "variant": {
        "sku": "467610",
        "name": "Rack-сервер DEPO Storm 3470Z1A",
        "url": "https://store.softline.ru/depo/3470z1a-4-467610/",
        "params": [
          {
            "name": "Высота Rackmount",
            "value": "1U",
            "unit": null
          },
          {
            "name": "Тип памяти",
            "value": "DDR4",
            "unit": null
          },
          {
            "name": "Серия процессора",
            "value": "Xeon Gold",
            "unit": null
          },
          {
            "name": "К-во модулей БП",
            "value": "2",
            "unit": null
          },
          {
            "name": "Поддерживается CPU",
            "value": "2",
            "unit": null
          },
          {
            "name": "Мощность БП",
            "value": "800",
            "unit": "Вт"
          },
          {
            "name": "Установлено CPU",
            "value": "2",
            "unit": null
          },
          {
            "name": "Частота процессора",
            "value": "2.9",
            "unit": "ГГц"
          },
          {
            "name": "К-во слотов памяти",
            "value": "32",
            "unit": null
          },
          {
            "name": "Видеоинтерфейс",
            "value": "VGA",
            "unit": null
          },
          {
            "name": "Серия сервера",
            "value": "Storm",
            "unit": null
          },
          {
            "name": "Архитектура процессора",
            "value": "Ice Lake",
            "unit": null
          },
          {
            "name": "Макс. объем памяти",
            "value": "4096",
            "unit": "ГБ"
          },
          {
            "name": "Сокет",
            "value": "LGA 4189",
            "unit": null
          },
          {
            "name": "Контроллер дисков",
            "value": "LSI MegaRAID 9361-8i",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "электроника",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "физическая",
            "unit": null
          }
        ]
      }
    },
    "528224": {
      "product_key": "url:https://store.softline.ru/depo/depo-storm-3470g2a-528224/",
      "name": "Rack-сервер DEPO Storm 3470G2A",
      "vendor": "DEPO",
      "product_type": "электроника",
      "category_ids": [
        "86563"
      ],
      "category_path": [
        "Серверы и опции",
        "Rack-серверы"
      ],
      "variant": {
        "sku": "528224",
        "name": "Rack-сервер DEPO Storm 3470G2A",
        "url": "https://store.softline.ru/depo/depo-storm-3470g2a-528224/",
        "params": [
          {
            "name": "Тип памяти",
            "value": "DDR4",
            "unit": null
          },
          {
            "name": "Высота Rackmount",
            "value": "2U",
            "unit": null
          },
          {
            "name": "Серия процессора",
            "value": "Xeon Gold",
            "unit": null
          },
          {
            "name": "К-во модулей БП",
            "value": "2",
            "unit": null
          },
          {
            "name": "Поддерживается CPU",
            "value": "2",
            "unit": null
          },
          {
            "name": "Мощность БП",
            "value": "800",
            "unit": "Вт"
          },
          {
            "name": "Установлено CPU",
            "value": "2",
            "unit": null
          },
          {
            "name": "Макс. объем памяти",
            "value": "1024",
            "unit": "ГБ"
          },
          {
            "name": "Частота процессора",
            "value": "3",
            "unit": "ГГц"
          },
          {
            "name": "К-во слотов памяти",
            "value": "32",
            "unit": null
          },
          {
            "name": "Видеоинтерфейс",
            "value": "VGA",
            "unit": null
          },
          {
            "name": "Серия сервера",
            "value": "Storm",
            "unit": null
          },
          {
            "name": "Архитектура процессора",
            "value": "Ice Lake",
            "unit": null
          },
          {
            "name": "Сокет",
            "value": "LGA 4189",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "электроника",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "физическая",
            "unit": null
          }
        ]
      }
    },
    "528223": {
      "product_key": "url:https://store.softline.ru/depo/depo-storm-3470u1a-528223/",
      "name": "Rack-сервер DEPO Storm 3470U1A",
      "vendor": "DEPO",
      "product_type": "электроника",
      "category_ids": [
        "86563"
      ],
      "category_path": [
        "Серверы и опции",
        "Rack-серверы"
      ],
      "variant": {
        "sku": "528223",
        "name": "Rack-сервер DEPO Storm 3470U1A",
        "url": "https://store.softline.ru/depo/depo-storm-3470u1a-528223/",
        "params": [
          {
            "name": "Высота Rackmount",
            "value": "1U",
            "unit": null
          },
          {
            "name": "Тип памяти",
            "value": "DDR4",
            "unit": null
          },
          {
            "name": "Серия процессора",
            "value": "Xeon Silver",
            "unit": null
          },
          {
            "name": "К-во модулей БП",
            "value": "2",
            "unit": null
          },
          {
            "name": "Поддерживается CPU",
            "value": "2",
            "unit": null
          },
          {
            "name": "Мощность БП",
            "value": "800",
            "unit": "Вт"
          },
          {
            "name": "Частота процессора",
            "value": "2.1",
            "unit": "ГГц"
          },
          {
            "name": "Установлено CPU",
            "value": "2",
            "unit": null
          },
          {
            "name": "Макс. объем памяти",
            "value": "2048",
            "unit": "ГБ"
          },
          {
            "name": "К-во слотов памяти",
            "value": "32",
            "unit": null
          },
          {
            "name": "Видеоинтерфейс",
            "value": "VGA",
            "unit": null
          },
          {
            "name": "Серия сервера",
            "value": "Storm",
            "unit": null
          },
          {
            "name": "Архитектура процессора",
            "value": "Ice Lake",
            "unit": null
          },
          {
            "name": "Сокет",
            "value": "LGA 4189",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "электроника",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "физическая",
            "unit": null
          }
        ]
      }
    },
    "130063": {
      "product_key": "group:124091",
      "name": "Kaspersky Security для Microsoft Office 365",
      "vendor": "Лаборатория Касперского",
      "product_type": "софт",
      "category_ids": [
        "650"
      ],
      "category_path": [
        "Антивирусы и безопасность",
        "Антивирусы для организаций"
      ],
      "variant": {
        "sku": "130063",
        "name": "Kaspersky Security для Microsoft Office 365 лицензия на 1 год. Количество почтовых ящиков",
        "url": "https://store.softline.ru/kaspersky/kl4312rakfs-130063/",
        "params": [
          {
            "name": "Срок действия",
            "value": "12 мес.",
            "unit": null
          },
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Полная версия",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "Юрлицо",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "Физлицо",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "473568": {
      "product_key": "group:391335",
      "name": "Microsoft Office 2024 для дома и учёбы",
      "vendor": "Microsoft Corporation",
      "product_type": "софт",
      "category_ids": [
        "1145"
      ],
      "category_path": [
        "Офисные программы",
        "Офисные пакеты программ Microsoft Office"
      ],
      "variant": {
        "sku": "473568",
        "name": "Microsoft Office для дома 2024, Электронная лицензия на 1 ПК, бессрочная",
        "url": "https://store.softline.ru/microsoft/ep2-06797-473568/",
        "params": [
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Full",
            "unit": null
          },
          {
            "name": "Язык интерфейса",
            "value": "Русская версия",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "473582": {
      "product_key": "group:391338",
      "name": "Microsoft Office 2024 для дома и бизнеса",
      "vendor": "Microsoft Corporation",
      "product_type": "софт",
      "category_ids": [
        "1145"
      ],
      "category_path": [
        "Офисные программы",
        "Офисные пакеты программ Microsoft Office"
      ],
      "variant": {
        "sku": "473582",
        "name": "Microsoft Office для дома и бизнеса 2024, Электронная лицензия на 1 ПК, бессрочная",
        "url": "https://store.softline.ru/microsoft/ep2-06605-473582/",
        "params": [
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Язык интерфейса",
            "value": "Русская версия",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Full",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "109380": {
      "product_key": "group:107777",
      "name": "Microsoft Office 365 Advanced Security Management",
      "vendor": "Microsoft Corporation",
      "product_type": "софт",
      "category_ids": [
        "1145"
      ],
      "category_path": [
        "Офисные программы",
        "Офисные пакеты программ Microsoft Office"
      ],
      "variant": {
        "sku": "109380",
        "name": "Microsoft Office 365 Advanced Security Management (Subscription license, 1 month), hosted - GOV - Open Value - level D",
        "url": "https://store.softline.ru/microsoft/2ur-00009-12mo-109380/",
        "params": [
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Язык интерфейса",
            "value": "Русская версия",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Государственная",
            "unit": null
          },
          {
            "name": "Срок действия",
            "value": "1 мес.",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "3040": {
      "product_key": "group:161788",
      "name": "Microsoft Office Standard 2019",
      "vendor": "Microsoft Corporation",
      "product_type": "софт",
      "category_ids": [
        "1145"
      ],
      "category_path": [
        "Офисные программы",
        "Офисные пакеты программ Microsoft Office"
      ],
      "variant": {
        "sku": "3040",
        "name": "Microsoft Office Standard 2019 (лицензия Open License + Software Assurance, LicSAPk), Single Language Level C",
        "url": "https://store.softline.ru/microsoft/021-05426-3040/",
        "params": [
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Полная версия",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Язык интерфейса",
            "value": "Английский",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "2962": {
      "product_key": "group:161807",
      "name": "Microsoft Office Professional Plus 2021",
      "vendor": "Microsoft Corporation",
      "product_type": "софт",
      "category_ids": [
        "1145"
      ],
      "category_path": [
        "Офисные программы",
        "Офисные пакеты программ Microsoft Office"
      ],
      "variant": {
        "sku": "2962",
        "name": "Microsoft Office Professional Plus 2019 (лицензия Open License + Software Assurance, LicSAPk), Single Level C",
        "url": "https://store.softline.ru/microsoft/269-05499-2962/",
        "params": [
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Полная версия",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Язык интерфейса",
            "value": "Русская версия",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "1520": {
      "product_key": "group:162037",
      "name": "Microsoft Office Word 2021",
      "vendor": "Microsoft Corporation",
      "product_type": "софт",
      "category_ids": [
        "1145"
      ],
      "category_path": [
        "Офисные программы",
        "Офисные пакеты программ Microsoft Office"
      ],
      "variant": {
        "sku": "1520",
        "name": "Microsoft Office Word 2019 (лицензия Open License + Software Assurance, LicSAPk), Single Level C",
        "url": "https://store.softline.ru/microsoft/059-03742-1520/",
        "params": [
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Полная версия",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Язык интерфейса",
            "value": "Мультиязычный",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "1894": {
      "product_key": "group:162056",
      "name": "Microsoft Office Standard for Mac 2021",
      "vendor": "Microsoft Corporation",
      "product_type": "софт",
      "category_ids": [
        "1145"
      ],
      "category_path": [
        "Офисные программы",
        "Офисные пакеты программ Microsoft Office"
      ],
      "variant": {
        "sku": "1894",
        "name": "Microsoft Office Standard for Mac (для академических организаций: Продление Software Assurance), Single No Level",
        "url": "https://store.softline.ru/microsoft/3yf-00264-1894/",
        "params": [
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Продление",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Академическая",
            "unit": null
          },
          {
            "name": "Язык интерфейса",
            "value": "Английский",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "1550": {
      "product_key": "group:162090",
      "name": "Microsoft Office Excel 2021",
      "vendor": "Microsoft Corporation",
      "product_type": "софт",
      "category_ids": [
        "1145"
      ],
      "category_path": [
        "Офисные программы",
        "Офисные пакеты программ Microsoft Office"
      ],
      "variant": {
        "sku": "1550",
        "name": "Microsoft Office Excel 2019 (лицензия Open License + Software Assurance, LicSAPk), Single Level C",
        "url": "https://store.softline.ru/microsoft/065-03367-1550/",
        "params": [
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Полная версия",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Язык интерфейса",
            "value": "Мультиязычный",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "1580": {
      "product_key": "group:162110",
      "name": "Microsoft Office Outlook 2021",
      "vendor": "Microsoft Corporation",
      "product_type": "софт",
      "category_ids": [
        "1267"
      ],
      "category_path": [
        "Сеть и интернет",
        "Почтовые клиенты"
      ],
      "variant": {
        "sku": "1580",
        "name": "Microsoft Office Outlook 2019 (лицензия Open License + Software Assurance, LicSAPk), Single No Level",
        "url": "https://store.softline.ru/microsoft/543-01427-1580/",
        "params": [
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Полная версия",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Язык интерфейса",
            "value": "Мультиязычный",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "420216": {
      "product_key": "group:344604",
      "name": "МойОфис Стандартный 3",
      "vendor": "МойОфис",
      "product_type": "софт",
      "category_ids": [
        "222323"
      ],
      "category_path": [
        "Офисные программы",
        "Российское офисное ПО (Импортозамещение)"
      ],
      "variant": {
        "sku": "420216",
        "name": "МойОфис Стандартный 3 (корпоративная лицензия на 1 год для коммерческих заказчиков), Лицензия Корпоративная на 1",
        "url": "https://store.softline.ru/ncloudtech/x3-std-nb-lnl-a-420216/",
        "params": [
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "Юрлицо",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "НКО",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Полная версия",
            "unit": null
          },
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Срок действия",
            "value": "12 мес.",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "267672": {
      "product_key": "group:222227",
      "name": "«Р7-Офис» для юридических лиц",
      "vendor": "АО «Р7",
      "product_type": "софт",
      "category_ids": [
        "222323"
      ],
      "category_path": [
        "Офисные программы",
        "Российское офисное ПО (Импортозамещение)"
      ],
      "variant": {
        "sku": "267672",
        "name": "АО «Р7» «Р7-Офис» для юридических лиц (именные корпоративные лицензии), Профессиональный (Десктопная версия), лицензия",
        "url": "https://store.softline.ru/novcommtech/r7dt1y001-267672/",
        "params": [
          {
            "name": "Срок действия",
            "value": "12 мес.",
            "unit": null
          },
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Полная версия",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Язык интерфейса",
            "value": "Русский",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "195981": {
      "product_key": "group:165034",
      "name": "Microsoft 365 Family (для семьи)",
      "vendor": "Microsoft Corporation",
      "product_type": "софт",
      "category_ids": [
        "1145"
      ],
      "category_path": [
        "Офисные программы",
        "Офисные пакеты программ Microsoft Office"
      ],
      "variant": {
        "sku": "195981",
        "name": "Microsoft 365 для семьи (Family) 6GQ-00084: подписка на 6 пользователей, 1 год",
        "url": "https://store.softline.ru/microsoft/6gq-00084-195981/",
        "params": [
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Модель лицензирования",
            "value": "ПК",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Язык интерфейса",
            "value": "Русская версия",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "ESD",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "Физлицо",
            "unit": null
          },
          {
            "name": "Срок действия",
            "value": "12 мес.",
            "unit": null
          },
          {
            "name": "Назначение",
            "value": "Для дома",
            "unit": null
          },
          {
            "name": "Разрядность",
            "value": "32",
            "unit": "bit"
          },
          {
            "name": "Разрядность",
            "value": "64",
            "unit": "bit"
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "195982": {
      "product_key": "group:283494",
      "name": "Microsoft 365 Personal (Персональный)",
      "vendor": "Microsoft Corporation",
      "product_type": "софт",
      "category_ids": [
        "1145"
      ],
      "category_path": [
        "Офисные программы",
        "Офисные пакеты программ Microsoft Office"
      ],
      "variant": {
        "sku": "195982",
        "name": "Microsoft 365 Персональный, Электронная подписка для 1 пользователя, на 1 год",
        "url": "https://store.softline.ru/microsoft/qq2-00004-195982/",
        "params": [
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Полная версия",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "ESD",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Язык интерфейса",
            "value": "Русская версия",
            "unit": null
          },
          {
            "name": "Назначение",
            "value": "Для дома",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "Физлицо",
            "unit": null
          },
          {
            "name": "Срок действия",
            "value": "12 мес.",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "19574": {
      "product_key": "group:16940",
      "name": "MDaemon Messaging Server",
      "vendor": "MDaemon Technologies, Ltd.",
      "product_type": "софт",
      "category_ids": [
        "1267"
      ],
      "category_path": [
        "Сеть и интернет",
        "Почтовые клиенты"
      ],
      "variant": {
        "sku": "19574",
        "name": "MDaemon Technologies, Ltd. MDaemon Messaging Server (лицензия с подпиской на обновления на 1 год), 5 пользователей",
        "url": "https://store.softline.ru/alt-n-technologies-ltd/-19574/",
        "params": [
          {
            "name": "Срок действия",
            "value": "12 мес.",
            "unit": null
          },
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Полная версия",
            "unit": null
          },
          {
            "name": "К-во пользователей до",
            "value": "5",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "Юрлицо",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "477649": {
      "product_key": "group:394683",
      "name": "MDaemon",
      "vendor": "MDaemon Technologies, Ltd.",
      "product_type": "софт",
      "category_ids": [
        "1267"
      ],
      "category_path": [
        "Сеть и интернет",
        "Почтовые клиенты"
      ],
      "variant": {
        "sku": "477649",
        "name": "MDaemon Technologies, Ltd. MDaemon (лицензия на 2 года), 9 пользователей",
        "url": "https://store.softline.ru/alt-n-technologies-ltd/-477649/",
        "params": [
          {
            "name": "Срок действия",
            "value": "24 мес.",
            "unit": null
          },
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Полная версия",
            "unit": null
          },
          {
            "name": "К-во пользователей до",
            "value": "9",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "502704": {
      "product_key": "group:414853",
      "name": "МойОфис Стандартный. Сертифицированный",
      "vendor": "МойОфис",
      "product_type": "софт",
      "category_ids": [
        "222323"
      ],
      "category_path": [
        "Офисные программы",
        "Российское офисное ПО (Импортозамещение)"
      ],
      "variant": {
        "sku": "502704",
        "name": "МойОфис Стандартный, сертифицированный ФСТЭК (лицензия Корпоративная на 1 устройство, без ограничения срока действия с",
        "url": "https://store.softline.ru/ncloudtech/x5-std-cf-3ndnl-a-502704/",
        "params": [
          {
            "name": "Тип лицензии",
            "value": "Обновление",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Полная версия",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "Юрлицо",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "НКО",
            "unit": null
          },
          {
            "name": "Срок действия",
            "value": "бессрочная",
            "unit": null
          },
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "335766": {
      "product_key": "group:169704",
      "name": "Microsoft 365 бизнес стандарт",
      "vendor": "Microsoft Corporation",
      "product_type": "софт",
      "category_ids": [
        "1145"
      ],
      "category_path": [
        "Офисные программы",
        "Офисные пакеты программ Microsoft Office"
      ],
      "variant": {
        "sku": "335766",
        "name": "Microsoft 365 Бизнес стандарт (подписка Retail Russian Russian Only Mdls P6 на 1 год), цена за 1 подписку",
        "url": "https://store.softline.ru/microsoft/-335766/",
        "params": [
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Модель лицензирования",
            "value": "Конечный пользователь",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Назначение",
            "value": "Для офиса",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Подписка CSP",
            "unit": null
          },
          {
            "name": "Язык интерфейса",
            "value": "Русский",
            "unit": null
          },
          {
            "name": "Разрядность",
            "value": "32",
            "unit": "bit"
          },
          {
            "name": "Разрядность",
            "value": "64",
            "unit": "bit"
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "503646": {
      "product_key": "group:3761",
      "name": "Kaspersky Small Office Security",
      "vendor": "Лаборатория Касперского",
      "product_type": "софт",
      "category_ids": [
        "650"
      ],
      "category_path": [
        "Антивирусы и безопасность",
        "Антивирусы для организаций"
      ],
      "variant": {
        "sku": "503646",
        "name": "Kaspersky Small Office Security Cross-grade на лицензию для ПК, мобильных устройств и файловых серверов, own VPN,",
        "url": "https://store.softline.ru/kaspersky/kl4546ranfw-503646/",
        "params": [
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "К-во пользователей до",
            "value": "24",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "Юрлицо",
            "unit": null
          },
          {
            "name": "Срок действия",
            "value": "12 мес.",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Миграция",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "531245": {
      "product_key": "group:437421",
      "name": "MaxPatrol Endpoint Protection Platform",
      "vendor": "Positive Technologies",
      "product_type": "софт",
      "category_ids": [
        "650"
      ],
      "category_path": [
        "Антивирусы и безопасность",
        "Антивирусы для организаций"
      ],
      "variant": {
        "sku": "531245",
        "name": "Positive Technologies MaxPatrol Endpoint Protection Platform конфигурация Endpoint Protection, для обеспечения",
        "url": "https://store.softline.ru/positive-technologies/pt-mxepp-ep-101-249-531245/",
        "params": [
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Продление",
            "unit": null
          },
          {
            "name": "Срок действия",
            "value": "12 мес.",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "456079": {
      "product_key": "group:192868",
      "name": "Dr.Web Mobile Security Suite",
      "vendor": "Доктор Веб",
      "product_type": "софт",
      "category_ids": [
        "650"
      ],
      "category_path": [
        "Антивирусы и безопасность",
        "Антивирусы для организаций"
      ],
      "variant": {
        "sku": "456079",
        "name": "Доктор Веб Dr.Web Mobile Security Suite Комплексная защита + Центр управления лицензия на 1 год на 1 год на 5 устройств",
        "url": "https://store.softline.ru/drweb/lbm-bc-12m-5-a3-456079/",
        "params": [
          {
            "name": "Срок действия",
            "value": "12 мес.",
            "unit": null
          },
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Базовая",
            "unit": null
          },
          {
            "name": "Центр управления",
            "value": "Да",
            "unit": null
          },
          {
            "name": "К-во пользователей до",
            "value": "5",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Для дома",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Некоммерческая",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "Физлицо",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "231538": {
      "product_key": "group:193420",
      "name": "Dr.Web Security Space",
      "vendor": "Доктор Веб",
      "product_type": "софт",
      "category_ids": [
        "3775"
      ],
      "category_path": [
        "Антивирусы и безопасность",
        "Антивирусы для дома"
      ],
      "variant": {
        "sku": "231538",
        "name": "Доктор Веб Dr.Web Security Space (лицензия Комплексная защита на 1 год), 1 ПК",
        "url": "https://store.softline.ru/drweb/lhw-bk-12m-1-a3-231538/",
        "params": [
          {
            "name": "Срок действия",
            "value": "12 мес.",
            "unit": null
          },
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Назначение",
            "value": "Для дома",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Подписка",
            "unit": null
          },
          {
            "name": "Модель лицензирования",
            "value": "ПК",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "Физлицо",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "332465": {
      "product_key": "group:196438",
      "name": "Dr.Web Katana",
      "vendor": "Доктор Веб",
      "product_type": "софт",
      "category_ids": [
        "3775"
      ],
      "category_path": [
        "Антивирусы и безопасность",
        "Антивирусы для дома"
      ],
      "variant": {
        "sku": "332465",
        "name": "Доктор Веб Dr.Web Katana (лицензия на 1 год), на 1 ПК",
        "url": "https://store.softline.ru/drweb/lhw-kk-12m-1-a3-332465/",
        "params": [
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Назначение",
            "value": "Для дома",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Полная версия",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "Физлицо",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "532989": {
      "product_key": "group:271197",
      "name": "Dr.Web Enterprise Security Suite",
      "vendor": "Доктор Веб",
      "product_type": "софт",
      "category_ids": [
        "650"
      ],
      "category_path": [
        "Антивирусы и безопасность",
        "Антивирусы для организаций"
      ],
      "variant": {
        "sku": "532989",
        "name": "Доктор Веб Медиапакет Dr.Web Enterprise Security Suite сертифицированный ФСТЭК России (сертификат № 3509) цена за 1",
        "url": "https://store.softline.ru/drweb/box-wsfull-532989/",
        "params": [
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Способ доставки",
            "value": "Физический",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "Юрлицо",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Дистрибутив",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "физическая",
            "unit": null
          }
        ]
      }
    },
    "356893": {
      "product_key": "group:286521",
      "name": "Dr.Web CureNet!",
      "vendor": "Доктор Веб",
      "product_type": "софт",
      "category_ids": [
        "650"
      ],
      "category_path": [
        "Антивирусы и безопасность",
        "Антивирусы для организаций"
      ],
      "variant": {
        "sku": "356893",
        "name": "Доктор Веб Dr.Web CureNet! Неисключительное право на использование на 1 год 5 рабочих станций",
        "url": "https://store.softline.ru/drweb/lyw-ac-12m-5-a3-356893/",
        "params": [
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "К-во пользователей до",
            "value": "5",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "Юрлицо",
            "unit": null
          },
          {
            "name": "Срок действия",
            "value": "12 мес.",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Базовая",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "37789": {
      "product_key": "group:34031",
      "name": "Traffic Inspector Anti-Virus powered by Kaspersky",
      "vendor": "Смарт-Cофт",
      "product_type": "софт",
      "category_ids": [
        "233731"
      ],
      "category_path": [
        "Антивирусы и безопасность",
        "Межсетевые экраны"
      ],
      "variant": {
        "sku": "37789",
        "name": "Смарт-Cофт Kaspersky Gate Antivirus для Traffic Inspector (лицензия Anti-Virus на 1 год ), 5 учетных записей",
        "url": "https://store.softline.ru/smartsoft/-37789/",
        "params": [
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Полная версия",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "416858": {
      "product_key": "group:341252",
      "name": "Kaspersky Standard",
      "vendor": "Лаборатория Касперского",
      "product_type": "софт",
      "category_ids": [
        "3775"
      ],
      "category_path": [
        "Антивирусы и безопасность",
        "Антивирусы для дома"
      ],
      "variant": {
        "sku": "416858",
        "name": "Kaspersky Standard лицензия Base Download Pack Russian Edition на 1 год и на 3 устройства",
        "url": "https://store.softline.ru/kaspersky/kl1041rdcfs-416858/",
        "params": [
          {
            "name": "Срок действия",
            "value": "12 мес.",
            "unit": null
          },
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Полная версия",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Для дома",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "Физлицо",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "494431": {
      "product_key": "group:306539",
      "name": "AnyDesk",
      "vendor": "AnyDesk",
      "product_type": "софт",
      "category_ids": [
        "327030"
      ],
      "category_path": [
        "Программы для удаленного доступа",
        "Другие решения удаленного доступа"
      ],
      "variant": {
        "sku": "494431",
        "name": "AnyDesk (лицензия), Standard Additional Managed Devices (bundle of 100)",
        "url": "https://store.softline.ru/anydesk/-494431/",
        "params": [
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Полная версия",
            "unit": null
          },
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "61065": {
      "product_key": "group:61968",
      "name": "TeamViewer",
      "vendor": "TeamViewer GmbH",
      "product_type": "софт",
      "category_ids": [
        "327030"
      ],
      "category_path": [
        "Программы для удаленного доступа",
        "Другие решения удаленного доступа"
      ],
      "variant": {
        "sku": "61065",
        "name": "TeamViewer GmbH TeamViewer (лицензия с полным пакетом бухгалтерских документов), Business 11",
        "url": "https://store.softline.ru/teamviewer/-61065/",
        "params": [
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "531861": {
      "product_key": "group:121231",
      "name": "Astra Linux Special Edition",
      "vendor": "Группа Астра",
      "product_type": "софт",
      "category_ids": [
        "222320"
      ],
      "category_path": [
        "Операционные системы",
        "Российские операционные системы (Импортозамещение)"
      ],
      "variant": {
        "sku": "531861",
        "name": "ALSE на базе п/а x86-64, «Орел», для рабочей станции, тип Стандарт, для дошкольных, общих образовательных учреждений на",
        "url": "https://store.softline.ru/astralinux/tc1000x8600digsktws00-st12sc-531861/",
        "params": [
          {
            "name": "Тип лицензии",
            "value": "Техподдержка",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Академическая",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "Юрлицо",
            "unit": null
          },
          {
            "name": "Язык интерфейса",
            "value": "Русская версия",
            "unit": null
          },
          {
            "name": "Номер записи в реестре отечественного ПО",
            "value": "369",
            "unit": null
          },
          {
            "name": "Назначение",
            "value": "Рабочая станция",
            "unit": null
          },
          {
            "name": "Сертификаты и стандарты",
            "value": "ФСТЭК",
            "unit": null
          },
          {
            "name": "Срок действия",
            "value": "12 мес.",
            "unit": null
          },
          {
            "name": "Совместимая архитектура/платформа",
            "value": "x86-64",
            "unit": null
          },
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Версия",
            "value": "Орел",
            "unit": null
          },
          {
            "name": "Тип техподдержки",
            "value": "Стандартная",
            "unit": null
          },
          {
            "name": "Срок техподдержки",
            "value": "12 мес.",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "37824": {
      "product_key": "group:123659",
      "name": "Traffic Inspector Anti-Spam powered by Kaspersky",
      "vendor": "Смарт-Cофт",
      "product_type": "софт",
      "category_ids": [
        "233731"
      ],
      "category_path": [
        "Антивирусы и безопасность",
        "Межсетевые экраны"
      ],
      "variant": {
        "sku": "37824",
        "name": "Смарт-Cофт Kaspersky Gate Antivirus для Traffic Inspector (лицензия Anti-Spam на 1 год), 5 учетных записей",
        "url": "https://store.softline.ru/smartsoft/-37824/",
        "params": [
          {
            "name": "Тип лицензии",
            "value": "Полная версия",
            "unit": null
          },
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "447373": {
      "product_key": "group:165644",
      "name": "Операционная система РЕД ОС",
      "vendor": "РЕД СОФТ",
      "product_type": "софт",
      "category_ids": [
        "222320"
      ],
      "category_path": [
        "Операционные системы",
        "Российские операционные системы (Импортозамещение)"
      ],
      "variant": {
        "sku": "447373",
        "name": "РЕД СОФТ РЕД ОС (техническая поддержка Стандартный уровень), неограниченного кол-ва ВМ под управлением РЕД ОС Сервер",
        "url": "https://store.softline.ru/redsoft/redvirt-sup-vm-std-std-bdl-0224-447373/",
        "params": [
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Техподдержка",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "Юрлицо",
            "unit": null
          },
          {
            "name": "Разрядность",
            "value": "64",
            "unit": "bit"
          },
          {
            "name": "Разрядность",
            "value": "32",
            "unit": "bit"
          },
          {
            "name": "Срок действия",
            "value": "12 мес.",
            "unit": null
          },
          {
            "name": "Совместимая архитектура/платформа",
            "value": "x86-64",
            "unit": null
          },
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Язык интерфейса",
            "value": "Русский",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "359835": {
      "product_key": "group:17067",
      "name": "MDaemon Connector for Outlook",
      "vendor": "MDaemon Technologies, Ltd.",
      "product_type": "софт",
      "category_ids": [
        "369"
      ],
      "category_path": [
        "Сеть и интернет",
        "Серверное ПО"
      ],
      "variant": {
        "sku": "359835",
        "name": "MDaemon Technologies, Ltd. MDaemon Connector for Outlook (лицензия на 1 год), 5 пользователей",
        "url": "https://store.softline.ru/alt-n-technologies-ltd/-359835/",
        "params": [
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Полная версия",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "Юрлицо",
            "unit": null
          },
          {
            "name": "Срок действия",
            "value": "12 мес.",
            "unit": null
          },
          {
            "name": "К-во пользователей до",
            "value": "5",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "359880": {
      "product_key": "group:17104",
      "name": "MDaemon ActiveSync",
      "vendor": "MDaemon Technologies, Ltd.",
      "product_type": "софт",
      "category_ids": [
        "7413"
      ],
      "category_path": [
        "Сеть и интернет",
        "Почтовые утилиты"
      ],
      "variant": {
        "sku": "359880",
        "name": "MDaemon Technologies, Ltd. MDaemon ActiveSync (лицензия на 1 год), 8 пользователей",
        "url": "https://store.softline.ru/alt-n-technologies-ltd/-359880/",
        "params": [
          {
            "name": "Срок действия",
            "value": "12 мес.",
            "unit": null
          },
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Полная версия",
            "unit": null
          },
          {
            "name": "К-во пользователей до",
            "value": "8",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "487234": {
      "product_key": "group:360667",
      "name": "RuDesktop",
      "vendor": "RuDesktop",
      "product_type": "софт",
      "category_ids": [
        "327029"
      ],
      "category_path": [
        "Программы для удаленного доступа",
        "Российские решения удаленного доступа (Импортозамещение)"
      ],
      "variant": {
        "sku": "487234",
        "name": "RuDesktop, Удаленный доступ (облачная версия, подписка 1 год), Конкурентное подключение",
        "url": "https://store.softline.ru/peredovietechnologii/lrd2501-487234/",
        "params": [
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Срок действия",
            "value": "12 мес.",
            "unit": null
          },
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Подписка",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "173820": {
      "product_key": "group:33846",
      "name": "RMS Удаленный доступ 7.1",
      "vendor": "TektonIT",
      "product_type": "софт",
      "category_ids": [
        "327029"
      ],
      "category_path": [
        "Программы для удаленного доступа",
        "Российские решения удаленного доступа (Импортозамещение)"
      ],
      "variant": {
        "sku": "173820",
        "name": "TektonIT RMS Удалённый доступ 7.1 (лицензия), Классическая лицензия. Количество компьютеров",
        "url": "https://store.softline.ru/tektonit/-173820/",
        "params": [
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Полная версия",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Язык интерфейса",
            "value": "Английский",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "197894": {
      "product_key": "group:22268",
      "name": "Программа КриптоПро CSP 5.0",
      "vendor": "КриптоПро",
      "product_type": "софт",
      "category_ids": [
        "687"
      ],
      "category_path": [
        "Антивирусы и безопасность",
        "Программы для защиты информации"
      ],
      "variant": {
        "sku": "197894",
        "name": "КриптоПро CSP версии 5.0 (Номер ЕРРП: 4332), Лицензия на обновление СКЗИ КриптоПро CSP до версии 5.0 на одном рабочем",
        "url": "https://store.softline.ru/kripto-pro/-197894/",
        "params": [
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Срок действия",
            "value": "бессрочная",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Обновление",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "205735": {
      "product_key": "group:173707",
      "name": "Kaspersky Threat Intelligence Аналитические отчеты об АРТ-угрозах",
      "vendor": "Лаборатория Касперского",
      "product_type": "софт",
      "category_ids": [
        "687"
      ],
      "category_path": [
        "Антивирусы и безопасность",
        "Программы для защиты информации"
      ],
      "variant": {
        "sku": "205735",
        "name": "Аналитические отчеты об APT-Угрозах, Основные результаты расследований + 3 полных отчета продление лицензии на 1 год",
        "url": "https://store.softline.ru/kaspersky/kl7280razfr-205735/",
        "params": [
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Продление",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "Юрлицо",
            "unit": null
          },
          {
            "name": "Срок действия",
            "value": "12 мес.",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "205829": {
      "product_key": "group:173847",
      "name": "Kaspersky Threat Intelligence Потоки данных об угрозах",
      "vendor": "Лаборатория Касперского",
      "product_type": "софт",
      "category_ids": [
        "687"
      ],
      "category_path": [
        "Антивирусы и безопасность",
        "Программы для защиты информации"
      ],
      "variant": {
        "sku": "205829",
        "name": "Потоки данных об угрозах продление лицензии APT IOC на 1 год",
        "url": "https://store.softline.ru/kaspersky/kl7914razfr-205829/",
        "params": [
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Продление",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "Юрлицо",
            "unit": null
          },
          {
            "name": "Срок действия",
            "value": "12 мес.",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "224311": {
      "product_key": "group:188229",
      "name": "Рутокен ОТР",
      "vendor": "Актив",
      "product_type": "софт",
      "category_ids": [
        "687"
      ],
      "category_path": [
        "Антивирусы и безопасность",
        "Программы для защиты информации"
      ],
      "variant": {
        "sku": "224311",
        "name": "Актив Рутокен ОТР (лицензия), цена за 1 лицензию",
        "url": "https://store.softline.ru/aktiv/-224311/",
        "params": [
          {
            "name": "Способ доставки",
            "value": "Физический",
            "unit": null
          },
          {
            "name": "Срок действия",
            "value": "бессрочная",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Полная версия",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "физическая",
            "unit": null
          }
        ]
      }
    },
    "263179": {
      "product_key": "group:217420",
      "name": "Kaspersky Password Manager",
      "vendor": "Лаборатория Касперского",
      "product_type": "софт",
      "category_ids": [
        "687"
      ],
      "category_path": [
        "Антивирусы и безопасность",
        "Программы для защиты информации"
      ],
      "variant": {
        "sku": "263179",
        "name": "Kaspersky Cloud Password Manager лицензия русской версии Base Download Pack на 1 пользователя на 1 год",
        "url": "https://store.softline.ru/kaspersky/kl1956rdafs-263179/",
        "params": [
          {
            "name": "Срок действия",
            "value": "12 мес.",
            "unit": null
          },
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Полная версия",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Государственная",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Академическая",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Для дома",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Некоммерческая",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "Физлицо",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "457526": {
      "product_key": "group:248542",
      "name": "Kaspersky Digital Footprint Intelligence",
      "vendor": "Лаборатория Касперского",
      "product_type": "софт",
      "category_ids": [
        "687"
      ],
      "category_path": [
        "Антивирусы и безопасность",
        "Программы для защиты информации"
      ],
      "variant": {
        "sku": "457526",
        "name": "Kaspersky Digital Footprint Intelligence Analytical Report Russian Edition лицензия Add-on License на 1 год 1 - Report",
        "url": "https://store.softline.ru/kaspersky/kl7898raafh-457526/",
        "params": [
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "Юрлицо",
            "unit": null
          },
          {
            "name": "Срок действия",
            "value": "12 мес.",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Add-on",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "356043": {
      "product_key": "group:290582",
      "name": "Kaspersky Ask the Analyst",
      "vendor": "Лаборатория Касперского",
      "product_type": "софт",
      "category_ids": [
        "687"
      ],
      "category_path": [
        "Антивирусы и безопасность",
        "Программы для защиты информации"
      ],
      "variant": {
        "sku": "356043",
        "name": "Kaspersky Ask the Analyst базовый сертификат на 2 года 5-Case Base Certificate",
        "url": "https://store.softline.ru/kaspersky/kl7798rlcds-356043/",
        "params": [
          {
            "name": "Способ доставки",
            "value": "Физический",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Полная версия",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "Юрлицо",
            "unit": null
          },
          {
            "name": "Срок действия",
            "value": "24 мес.",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "физическая",
            "unit": null
          }
        ]
      }
    },
    "373084": {
      "product_key": "group:305682",
      "name": "Kaspersky Symphony Security",
      "vendor": "Лаборатория Касперского",
      "product_type": "софт",
      "category_ids": [
        "687"
      ],
      "category_path": [
        "Антивирусы и безопасность",
        "Программы для защиты информации"
      ],
      "variant": {
        "sku": "373084",
        "name": "Kaspersky Symphony Security лицензия на 1 год по количеству узлов",
        "url": "https://store.softline.ru/kaspersky/kl4500rarfs-373084/",
        "params": [
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Полная версия",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "Юрлицо",
            "unit": null
          },
          {
            "name": "Срок действия",
            "value": "12 мес.",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "100",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "101",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "102",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "103",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "104",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "105",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "106",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "107",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "108",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "109",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "110",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "111",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "112",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "113",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "114",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "115",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "116",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "117",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "118",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "119",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "120",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "121",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "122",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "123",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "124",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "125",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "126",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "127",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "128",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "129",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "130",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "131",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "132",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "133",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "134",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "135",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "136",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "137",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "138",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "139",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "140",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "141",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "142",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "143",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "144",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "145",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "146",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "147",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "148",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "149",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "373229": {
      "product_key": "group:305787",
      "name": "Kaspersky Symphony MDR",
      "vendor": "Лаборатория Касперского",
      "product_type": "софт",
      "category_ids": [
        "687"
      ],
      "category_path": [
        "Антивирусы и безопасность",
        "Программы для защиты информации"
      ],
      "variant": {
        "sku": "373229",
        "name": "Kaspersky Symphony MDR лицензия на 1 год по количеству узлов",
        "url": "https://store.softline.ru/kaspersky/kl4502ratfs-373229/",
        "params": [
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Полная версия",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "Юрлицо",
            "unit": null
          },
          {
            "name": "Срок действия",
            "value": "12 мес.",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "250",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "499",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "311264": {
      "product_key": "group:330309",
      "name": "Комплекты документации Рутокен",
      "vendor": "Актив",
      "product_type": "софт",
      "category_ids": [
        "687"
      ],
      "category_path": [
        "Антивирусы и безопасность",
        "Программы для защиты информации"
      ],
      "variant": {
        "sku": "311264",
        "name": "Актив Комплект документации Рутокен ЭЦП 2.0 64КБ, сертификат МО, цена за 1 комплект",
        "url": "https://store.softline.ru/aktiv/-311264/",
        "params": [
          {
            "name": "Способ доставки",
            "value": "Физический",
            "unit": null
          },
          {
            "name": "Срок действия",
            "value": "бессрочная",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Дистрибутив",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "физическая",
            "unit": null
          }
        ]
      }
    },
    "434393": {
      "product_key": "group:37267",
      "name": "Рутокен ЭЦП (Rutoken)",
      "vendor": "Актив",
      "product_type": "софт",
      "category_ids": [
        "687"
      ],
      "category_path": [
        "Антивирусы и безопасность",
        "Программы для защиты информации"
      ],
      "variant": {
        "sku": "434393",
        "name": "Актив «Рутокен ЭЦП», Rutoken (смарт-карта), 3.0",
        "url": "https://store.softline.ru/aktiv/-434393/",
        "params": [
          {
            "name": "Способ доставки",
            "value": "Физический",
            "unit": null
          },
          {
            "name": "Срок действия",
            "value": "бессрочная",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Полная версия",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "Юрлицо",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "Физлицо",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "физическая",
            "unit": null
          }
        ]
      }
    },
    "411620": {
      "product_key": "group:22268",
      "name": "Программа КриптоПро CSP 5.0",
      "vendor": "КриптоПро",
      "product_type": "софт",
      "category_ids": [
        "687"
      ],
      "category_path": [
        "Антивирусы и безопасность",
        "Программы для защиты информации"
      ],
      "variant": {
        "sku": "411620",
        "name": "КриптоПро CSP 5.0: годовая лицензия на 1 рабочее место",
        "url": "https://store.softline.ru/kripto-pro/-411620/",
        "params": [
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Полная версия",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "Юрлицо",
            "unit": null
          },
          {
            "name": "Срок действия",
            "value": "12 мес.",
            "unit": null
          },
          {
            "name": "Язык интерфейса",
            "value": "Русский",
            "unit": null
          },
          {
            "name": "Разрядность",
            "value": "32",
            "unit": "bit"
          },
          {
            "name": "Разрядность",
            "value": "64",
            "unit": "bit"
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "248972": {
      "product_key": "group:3761",
      "name": "Kaspersky Small Office Security",
      "vendor": "Лаборатория Касперского",
      "product_type": "софт",
      "category_ids": [
        "650"
      ],
      "category_path": [
        "Антивирусы и безопасность",
        "Антивирусы для организаций"
      ],
      "variant": {
        "sku": "248972",
        "name": "Kaspersky Small Office Security Cross-grade на лицензию на 5 ПК/мобильных устройств/пользователей на 1 год",
        "url": "https://store.softline.ru/kaspersky/kl4141rcefw-248972/",
        "params": [
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "Юрлицо",
            "unit": null
          },
          {
            "name": "Срок действия",
            "value": "12 мес.",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Миграция",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "3798": {
      "product_key": "group:3707",
      "name": "Kaspersky Security для почтовых серверов",
      "vendor": "Лаборатория Касперского",
      "product_type": "софт",
      "category_ids": [
        "650"
      ],
      "category_path": [
        "Антивирусы и безопасность",
        "Антивирусы для организаций"
      ],
      "variant": {
        "sku": "3798",
        "name": "Kaspersky Security для почтовых серверов лицензия для академических учреждений на 2 года по количеству почтовых адресов",
        "url": "https://store.softline.ru/kaspersky/kl4313rakde-3798/",
        "params": [
          {
            "name": "Срок действия",
            "value": "24 мес.",
            "unit": null
          },
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Полная версия",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Академическая",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "Юрлицо",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "3878": {
      "product_key": "group:3723",
      "name": "Kaspersky Security для интернет-шлюзов",
      "vendor": "Лаборатория Касперского",
      "product_type": "софт",
      "category_ids": [
        "650"
      ],
      "category_path": [
        "Антивирусы и безопасность",
        "Антивирусы для организаций"
      ],
      "variant": {
        "sku": "3878",
        "name": "Kaspersky Security для интернет-шлюзов лицензия для академических учреждений на 2 года. Количество узлов",
        "url": "https://store.softline.ru/kaspersky/kl4413rakde-3878/",
        "params": [
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Полная версия",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Академическая",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "Юрлицо",
            "unit": null
          },
          {
            "name": "Срок действия",
            "value": "24 мес.",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "10",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "11",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "12",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "13",
            "unit": null
          },
          {
            "name": "К-во узлов",
            "value": "14",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "4072": {
      "product_key": "group:3804",
      "name": "Kaspersky Security для систем хранения данных",
      "vendor": "Лаборатория Касперского",
      "product_type": "софт",
      "category_ids": [
        "650"
      ],
      "category_path": [
        "Антивирусы и безопасность",
        "Антивирусы для организаций"
      ],
      "variant": {
        "sku": "4072",
        "name": "Kaspersky Security для систем хранения данных академическая лицензия на 2 года. Количество пользователей",
        "url": "https://store.softline.ru/kaspersky/kl4221rakde-4072/",
        "params": [
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Полная версия",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Академическая",
            "unit": null
          },
          {
            "name": "Срок действия",
            "value": "24 мес.",
            "unit": null
          },
          {
            "name": "К-во пользователей до",
            "value": "14",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "4844": {
      "product_key": "group:3935",
      "name": "Kaspersky Endpoint Security для бизнеса Расширенный",
      "vendor": "Лаборатория Касперского",
      "product_type": "софт",
      "category_ids": [
        "650"
      ],
      "category_path": [
        "Антивирусы и безопасность",
        "Антивирусы для организаций"
      ],
      "variant": {
        "sku": "4844",
        "name": "Kaspersky Certified media Pack Customized Russian Edition Media Pack - Установочный комплект Дистрибутив. Русская",
        "url": "https://store.softline.ru/kaspersky/kl8069rmzzz-4844/",
        "params": [
          {
            "name": "Тип лицензии",
            "value": "Полная версия",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Способ доставки",
            "value": "Физический",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "Юрлицо",
            "unit": null
          },
          {
            "name": "Сертификаты и стандарты",
            "value": "ФСБ",
            "unit": null
          },
          {
            "name": "Сертификаты и стандарты",
            "value": "ФСТЭК",
            "unit": null
          },
          {
            "name": "Срок действия",
            "value": "бессрочная (ФСБ/ФСТЭК)",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "физическая",
            "unit": null
          }
        ]
      }
    },
    "4925": {
      "product_key": "group:3953",
      "name": "Kaspersky Endpoint Security для бизнеса Стандартный",
      "vendor": "Лаборатория Касперского",
      "product_type": "софт",
      "category_ids": [
        "650"
      ],
      "category_path": [
        "Антивирусы и безопасность",
        "Антивирусы для организаций"
      ],
      "variant": {
        "sku": "4925",
        "name": "Kaspersky Стандартный Certified media Pack Russian Edition Media Pack - Установочный комплект Дистрибутив. Русская",
        "url": "https://store.softline.ru/kaspersky/kl8067rmzzz-4925/",
        "params": [
          {
            "name": "Тип лицензии",
            "value": "Полная версия",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Способ доставки",
            "value": "Физический",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "Юрлицо",
            "unit": null
          },
          {
            "name": "Сертификаты и стандарты",
            "value": "ФСТЭК",
            "unit": null
          },
          {
            "name": "Срок действия",
            "value": "бессрочная (ФСБ/ФСТЭК)",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "физическая",
            "unit": null
          }
        ]
      }
    },
    "402265": {
      "product_key": "group:306539",
      "name": "AnyDesk",
      "vendor": "AnyDesk",
      "product_type": "софт",
      "category_ids": [
        "327030"
      ],
      "category_path": [
        "Программы для удаленного доступа",
        "Другие решения удаленного доступа"
      ],
      "variant": {
        "sku": "402265",
        "name": "AnyDesk (лицензия на 1 год), Solo",
        "url": "https://store.softline.ru/anydesk/-402265/",
        "params": [
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Полная версия",
            "unit": null
          },
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Срок действия",
            "value": "12 мес.",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "517991": {
      "product_key": "group:121231",
      "name": "Astra Linux Special Edition",
      "vendor": "Группа Астра",
      "product_type": "софт",
      "category_ids": [
        "222320"
      ],
      "category_path": [
        "Операционные системы",
        "Российские операционные системы (Импортозамещение)"
      ],
      "variant": {
        "sku": "517991",
        "name": "Astra Linux Special Edition 1.8, x86-64, «Орел», для рабочей станции, тип Базовая, на 12 мес. (для МСП)",
        "url": "https://store.softline.ru/astralinux/tc1000x8600digsktws00-bs12msp-517991/",
        "params": [
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Техподдержка",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "Юрлицо",
            "unit": null
          },
          {
            "name": "Язык интерфейса",
            "value": "Русская версия",
            "unit": null
          },
          {
            "name": "Номер записи в реестре отечественного ПО",
            "value": "369",
            "unit": null
          },
          {
            "name": "Назначение",
            "value": "Рабочая станция",
            "unit": null
          },
          {
            "name": "Срок действия",
            "value": "12 мес.",
            "unit": null
          },
          {
            "name": "Совместимая архитектура/платформа",
            "value": "x86-64",
            "unit": null
          },
          {
            "name": "Сертификаты и стандарты",
            "value": "Без сертификата",
            "unit": null
          },
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Версия",
            "value": "Орел",
            "unit": null
          },
          {
            "name": "Срок техподдержки",
            "value": "12 мес.",
            "unit": null
          },
          {
            "name": "Тип техподдержки",
            "value": "Базовая",
            "unit": null
          },
          {
            "name": "Размер организации",
            "value": "Малый и средний бизнес",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    },
    "470010": {
      "product_key": "group:387995",
      "name": "«Альт Домен»",
      "vendor": "BaseALT",
      "product_type": "софт",
      "category_ids": [
        "222320"
      ],
      "category_path": [
        "Операционные системы",
        "Российские операционные системы (Импортозамещение)"
      ],
      "variant": {
        "sku": "470010",
        "name": "BaseALT Альт Домен 10 (переход на Альт Домен на основе Альт СП Сервера), Лицензия Альт Домен на основе Альт СП Сервер",
        "url": "https://store.softline.ru/basealt/alt10-0110sd-upz10-470010/",
        "params": [
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Перекрестное обновление",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "Юрлицо",
            "unit": null
          },
          {
            "name": "Срок действия",
            "value": "бессрочная",
            "unit": null
          },
          {
            "name": "Способ доставки",
            "value": "Физический",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "физическая",
            "unit": null
          }
        ]
      }
    },
    "469679": {
      "product_key": "group:388019",
      "name": "Альт СП 10",
      "vendor": "BaseALT",
      "product_type": "софт",
      "category_ids": [
        "222320"
      ],
      "category_path": [
        "Операционные системы",
        "Российские операционные системы (Импортозамещение)"
      ],
      "variant": {
        "sku": "469679",
        "name": "BaseALT Альт СП Рабочая станция для виртуальных машин, релиз 10 (бессрочная лицензия с сертификатом ФСТЭК), архитектура",
        "url": "https://store.softline.ru/basealt/alt10-0310w1-469679/",
        "params": [
          {
            "name": "Тип лицензии",
            "value": "Полная версия",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "Юрлицо",
            "unit": null
          },
          {
            "name": "Срок действия",
            "value": "бессрочная",
            "unit": null
          },
          {
            "name": "Способ доставки",
            "value": "Физический",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "физическая",
            "unit": null
          }
        ]
      }
    },
    "494452": {
      "product_key": "group:407730",
      "name": "Альт Рабочая станция 11",
      "vendor": "BaseALT",
      "product_type": "софт",
      "category_ids": [
        "222320"
      ],
      "category_path": [
        "Операционные системы",
        "Российские операционные системы (Импортозамещение)"
      ],
      "variant": {
        "sku": "494452",
        "name": "BaseALT Альт Рабочая станция 11 для виртуальных машин (бессрочная лицензия), архитектура х86_64",
        "url": "https://store.softline.ru/basealt/alt11-0100w1-494452/",
        "params": [
          {
            "name": "Тип лицензии",
            "value": "Полная версия",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Срок действия",
            "value": "бессрочная",
            "unit": null
          },
          {
            "name": "Способ доставки",
            "value": "Физический",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "физическая",
            "unit": null
          }
        ]
      }
    },
    "494940": {
      "product_key": "group:408092",
      "name": "Альт Домен 11",
      "vendor": "BaseALT",
      "product_type": "софт",
      "category_ids": [
        "222320"
      ],
      "category_path": [
        "Операционные системы",
        "Российские операционные системы (Импортозамещение)"
      ],
      "variant": {
        "sku": "494940",
        "name": "BaseALT Альт Домен 11 (бессрочная лицензия на 1 контроллер домена), архитектура х86_64",
        "url": "https://store.softline.ru/basealt/alt11-0100d-494940/",
        "params": [
          {
            "name": "Тип лицензии",
            "value": "Полная версия",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Срок действия",
            "value": "бессрочная",
            "unit": null
          },
          {
            "name": "Способ доставки",
            "value": "Физический",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "физическая",
            "unit": null
          }
        ]
      }
    },
    "495105": {
      "product_key": "group:408335",
      "name": "Альт Сервер 11",
      "vendor": "BaseALT",
      "product_type": "софт",
      "category_ids": [
        "222320"
      ],
      "category_path": [
        "Операционные системы",
        "Российские операционные системы (Импортозамещение)"
      ],
      "variant": {
        "sku": "495105",
        "name": "BaseALT Альт Сервер 11 (бессрочная лицензия на флеш-носителе), архитектура х86_64",
        "url": "https://store.softline.ru/basealt/alt11-0100s-f-495105/",
        "params": [
          {
            "name": "Тип лицензии",
            "value": "Полная версия",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Срок действия",
            "value": "бессрочная",
            "unit": null
          },
          {
            "name": "Способ доставки",
            "value": "Физический",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "физическая",
            "unit": null
          }
        ]
      }
    },
    "496971": {
      "product_key": "group:409900",
      "name": "Альт Образование 11",
      "vendor": "BaseALT",
      "product_type": "софт",
      "category_ids": [
        "222320"
      ],
      "category_path": [
        "Операционные системы",
        "Российские операционные системы (Импортозамещение)"
      ],
      "variant": {
        "sku": "496971",
        "name": "BaseALT Альт Образование 11 (бессрочная лицензия), архитектура х86_64",
        "url": "https://store.softline.ru/basealt/alt11-0100e-496971/",
        "params": [
          {
            "name": "Тип лицензии",
            "value": "Полная версия",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Срок действия",
            "value": "бессрочная",
            "unit": null
          },
          {
            "name": "Способ доставки",
            "value": "Физический",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "физическая",
            "unit": null
          }
        ]
      }
    },
    "537085": {
      "product_key": "group:442768",
      "name": "Альт Оркестрация 11",
      "vendor": "BaseALT",
      "product_type": "софт",
      "category_ids": [
        "222320"
      ],
      "category_path": [
        "Операционные системы",
        "Российские операционные системы (Импортозамещение)"
      ],
      "variant": {
        "sku": "537085",
        "name": "BaseALT Альт Оркестрация 11 (подписка на 1 год), Лицензия на право использования Альт Оркестрация 11 / на 5 нод / с",
        "url": "https://store.softline.ru/basealt/alt11-0101ov5-u5012-537085/",
        "params": [
          {
            "name": "Тип организации",
            "value": "Коммерческая",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Подписка",
            "unit": null
          },
          {
            "name": "Срок действия",
            "value": "12 мес.",
            "unit": null
          },
          {
            "name": "Способ доставки",
            "value": "Физический",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "физическая",
            "unit": null
          }
        ]
      }
    },
    "530623": {
      "product_key": "group:173614",
      "name": "Кибер Бэкап Стандартная редакция",
      "vendor": "Киберпротект",
      "product_type": "софт",
      "category_ids": [
        "1033"
      ],
      "category_path": [
        "Программное обеспечение для работы с файлами и дисками",
        "Программное обеспечение для резервного копирования"
      ],
      "variant": {
        "sku": "530623",
        "name": "Киберпротект Кибер Бэкап Стандартная редакция, Сертификат на сопровождение ПО Кибер Бэкап Стандартная редакция для",
        "url": "https://store.softline.ru/cyberprotect/epcscnv-s-530623/",
        "params": [
          {
            "name": "Срок действия",
            "value": "бессрочная",
            "unit": null
          },
          {
            "name": "Способ доставки",
            "value": "Электронный",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Техподдержка",
            "unit": null
          },
          {
            "name": "Тип лицензии",
            "value": "Перекрестное обновление",
            "unit": null
          },
          {
            "name": "Тип организации",
            "value": "Академическая",
            "unit": null
          },
          {
            "name": "Пользователь",
            "value": "Юрлицо",
            "unit": null
          },
          {
            "name": "Тип продукта",
            "value": "софт",
            "unit": null
          },
          {
            "name": "Тип поставки",
            "value": "электронная",
            "unit": null
          }
        ]
      }
    }
  }
}
```
