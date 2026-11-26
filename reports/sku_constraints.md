# Selected-SKU constraint compliance (separate from product relevance)

Frozen cases: `9151ebeceda97c4aad0e6a09643c89ff0f8f609ade211de2c5646b2950b7ae8b`; version sku-constraints-v1.
Manifest: `d86e4d834aa737cd2f98cf4c7cb839b0a677728dcbb80f8d5851d6c9ae2fe0b6`. Frozen at 2026-11-26T12:46:36.469187+00:00.
Original full source: `27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148` (2026-11-25 14:12).

Target product card within top10; product Hit@1 separately descriptive. Satisfied includes honest unavailable handling, never a licence match. Exact advertised counts; unknown fields unverified. No product-metric changes. Only SKU names/parameters certify fields under the frozen evidence policy. Descriptions are recorded as context: an unverified OS verdict does not disprove a runtime match supported by a platform description (e.g. Linux/Windows).

Scope: Provided source only; no claim about other catalogue snapshots
Measured catalogue: 12538 products / 136040 SKUs; SHA-256 `f59dc02ce25f843b2b735a3ab2ff0526926881ad0d3c98549cce9da64d21f4ab`.
Code revision: `078ad9fac35c0433e9f482a49b624ebf4232ce6a`; rank SHA-256 `8f2c33924c1267f910d5dcf82bb4de06ae7926dd5a6c807e31efe6b585a96e0c`.

Audit outcome (including honest handling of unavailable requests):

| Audit outcome | Count | Rate |
|---|---:|---:|
| satisfied | 23 | 76.67% |
| violated | 3 | 10.00% |
| unverified | 4 | 13.33% |

Selected-SKU field matching (unavailable configurations cannot match):

| SKU match | Count | Rate |
|---|---:|---:|
| satisfied | 22 | 73.33% |
| violated | 4 | 13.33% |
| unverified | 4 | 13.33% |

Independent raw XML verification: 136040 offers, 319 exact frozen SKU witnesses, 9 complete groups.

| Case / actual query | Selected SKU | Configuration | SKU match | Audit outcome | Product Hit@1 | Fields |
|---|---|---|---|---|---|---|
| sku-v1-01: КриптоПро CSP 4.0 | 197905 | satisfiable | satisfied | satisfied | True | {"version":"satisfied"} |
| sku-v1-02: КриптоПро CSP 5.0 | 197894 | satisfiable | satisfied | satisfied | True | {"version":"satisfied"} |
| sku-v1-03: КриптоПро CSP 4.0 новая лицензия | 365874 | satisfiable | satisfied | satisfied | True | {"license_type":"satisfied","version":"satisfied"} |
| sku-v1-04: КриптоПро CSP 5.0 новая лицензия на 1 год | 411620 | satisfiable | satisfied | satisfied | True | {"duration_months":"satisfied","license_type":"satisfied","version":"satisfied"} |
| sku-v1-05: Microsoft Office Excel 2019 | None | satisfiable | violated | violated | False | {} |
| sku-v1-06: Microsoft Office Excel 2021 | 350760 | satisfiable | satisfied | satisfied | True | {"year":"satisfied"} |
| sku-v1-07: Microsoft Office Word 2019 | None | satisfiable | violated | violated | False | {} |
| sku-v1-08: Microsoft Office Word 2021 | 264137 | satisfiable | satisfied | satisfied | True | {"year":"satisfied"} |
| sku-v1-09: Microsoft Office Outlook 2019 | None | satisfiable | violated | violated | False | {} |
| sku-v1-10: Microsoft Office Outlook 2021 | 350804 | satisfiable | satisfied | satisfied | True | {"year":"satisfied"} |
| sku-v1-11: Microsoft Office для дома и бизнеса 2024 на 1 ПК | 473582 | satisfiable | satisfied | satisfied | True | {"devices":"satisfied","year":"satisfied"} |
| sku-v1-12: Kaspersky Small Office Security новая лицензия на 5 устройств на 1 год | 248970 | satisfiable | satisfied | satisfied | True | {"devices":"satisfied","duration_months":"satisfied","license_type":"satisfied"} |
| sku-v1-13: Kaspersky Small Office Security продление на 5 устройств на 1 год | 248971 | satisfiable | satisfied | satisfied | True | {"devices":"satisfied","duration_months":"satisfied","license_type":"satisfied"} |
| sku-v1-14: Kaspersky Small Office Security новая лицензия на 9 пользователей на 2 года | 503614 | satisfiable | satisfied | satisfied | True | {"duration_months":"satisfied","license_type":"satisfied","users":"satisfied"} |
| sku-v1-15: Kaspersky Small Office Security продление на 9 пользователей на 2 года | 503634 | satisfiable | satisfied | satisfied | True | {"duration_months":"satisfied","license_type":"satisfied","users":"satisfied"} |
| sku-v1-16: Kaspersky Small Office Security новая лицензия на 14 пользователей на 1 год | 503610 | satisfiable | satisfied | satisfied | True | {"duration_months":"satisfied","license_type":"satisfied","users":"satisfied"} |
| sku-v1-17: Kaspersky Small Office Security продление на 24 пользователя на 2 года | 503631 | satisfiable | satisfied | satisfied | True | {"duration_months":"satisfied","license_type":"satisfied","users":"satisfied"} |
| sku-v1-18: Kaspersky Small Office Security продление на 19 пользователей на 1 год | 503621 | satisfiable | satisfied | satisfied | True | {"duration_months":"satisfied","license_type":"satisfied","users":"satisfied"} |
| sku-v1-19: Kaspersky Small Office Security на 2 года | 503657 | satisfiable | satisfied | satisfied | True | {"duration_months":"satisfied"} |
| sku-v1-20: Kaspersky Small Office Security на 1 год | 503646 | satisfiable | satisfied | satisfied | True | {"duration_months":"satisfied"} |
| sku-v1-21: Kaspersky Small Office Security новая лицензия | 503607 | satisfiable | satisfied | satisfied | True | {"license_type":"satisfied"} |
| sku-v1-22: Kaspersky Small Office Security продление лицензии | 503622 | satisfiable | satisfied | satisfied | True | {"license_type":"satisfied"} |
| sku-v1-23: AnyDesk новая лицензия на 1 год | 402265 | satisfiable | satisfied | satisfied | True | {"duration_months":"satisfied","license_type":"satisfied"} |
| sku-v1-24: AnyDesk на 2 года | 494431 | unverified | unverified | unverified | True | {"duration_months":"unverified"} |
| sku-v1-25: AnyDesk для Linux | 494431 | unverified | unverified | unverified | True | {"os":"unverified"} |
| sku-v1-26: AnyDesk на 2 пользователя | 494431 | unverified | unverified | unverified | True | {"users":"unverified"} |
| sku-v1-27: Кибер Бэкап Стандартная редакция для Windows | 530623 | satisfiable | unverified | unverified | True | {"os":"unverified"} |
| sku-v1-28: Кибер Бэкап Стандартная редакция для Windows новая лицензия | 530606 | satisfiable | satisfied | satisfied | True | {"license_type":"satisfied","os":"satisfied"} |
| sku-v1-29: MaxPatrol Endpoint Protection Platform продление на 1 год | 531245 | satisfiable | satisfied | satisfied | True | {"duration_months":"satisfied","license_type":"satisfied"} |
| sku-v1-30: MaxPatrol Endpoint Protection Platform новая лицензия | 531245 | unavailable | violated | satisfied | True | {"license_type":"violated"} |

Exact names, parameter locations, requested/observed values, card explanations and unavailable handling are in the companion JSON. No baseline/product score is certified by this audit.

Reproduce: `uv run python scripts/audit_sku_constraints.py --index data/refresh --verify-source data/refresh/feed.xml`

## Dated independent refresh

Measured 2026-11-26T18:18:34.394518+00:00 on `078ad9fac35c0433e9f482a49b624ebf4232ce6a`.
Baseline report commit `2123025` (2026-11-26 16:52:21 +03:00), measured code `2210dfb42e09ac3864369a1224faa8fc60869db4`. JSON SHA-256 `1790198bdc28bbd9f75c8757fb293e112ae9a48e5829826f4d1f3e7a2a06cadc`; Markdown SHA-256 `5aa8013d5c513948e5a90f7769d5bb75d640fe34a750fc839ca2ce075e9c5fdc`.

| Dated measurement | SKU satisfied/violated/unverified | Handling satisfied/violated/unverified |
|---|---|---|
| Original T1035 baseline | 20/6/4 | 21/5/4 |
| Current refresh | 22/4/4 | 23/3/4 |

All 30 cases remain in both denominators. Missing target cards are violations with no selected SKU, not proof of a wrong selected year. The single unavailable MaxPatrol new-licence request remains SKU-violated but honestly handled. The four unverified cases are unchanged. No product relevance metric is revised.

| Case | Before SKU / field status | Current SKU / field status |
|---|---|---|
| sku-v1-02 | 197905 / violated | 197894 / satisfied |
| sku-v1-04 | 365874 / violated | 411620 / satisfied |
| sku-v1-05 | 1550 / satisfied | None / violated |
| sku-v1-06 | 1550 / violated | 350760 / satisfied |
| sku-v1-07 | 1520 / satisfied | None / violated |
| sku-v1-08 | 1520 / violated | 264137 / satisfied |
| sku-v1-09 | 1580 / satisfied | None / violated |
| sku-v1-10 | 1580 / violated | 350804 / satisfied |

The five original failures are individually resolved by actual SKU evidence:

- sku-v1-02 `КриптоПро CSP 5.0`: SKU 197894, {"version": "5.0"}; title: КриптоПро CSP версии 5.0 (Номер ЕРРП: 4332), Лицензия на обновление СКЗИ КриптоПро CSP до версии 5.0 на одном рабочем.
- sku-v1-04 `КриптоПро CSP 5.0 новая лицензия на 1 год`: SKU 411620, {"duration_months": 12, "license_type": "new", "version": "5.0"}; title: КриптоПро CSP 5.0: годовая лицензия на 1 рабочее место.
- sku-v1-06 `Microsoft Office Excel 2021`: SKU 350760, {"year": 2021}; title: Microsoft Office Excel 2021 (лицензия), SLng OLV NL Additional Product LTSC.
- sku-v1-08 `Microsoft Office Word 2021`: SKU 264137, {"year": 2021}; title: Microsoft Office Word 2021 (лицензия + Software Assurance, LicSAPk), Russian OLV D 1Y AqY1 Additional Product.
- sku-v1-10 `Microsoft Office Outlook 2021`: SKU 350804, {"year": 2021}; title: Microsoft Office Outlook 2021 (лицензия), Alng OLVS NL Each Additional Product LTSC.

Three new missing-card failures (05 Excel 2019, 07 Word 2019, 09 Outlook 2019) offset three of those five improvements. Each parsed `unavailable_identity` despite genuine frozen 2019 SKU witnesses. The requested groups are respectively group:162090, group:162037 and group:162110. Reproduce each original query through `search.rank.search(query, load_products(index), index_dir=index, limit=10)`; actual understanding and fallback top SKU are recorded in each JSON case. Reported to lead for production ownership as T-1270; no source or runtime edits in this audit. Initial message2581 had incorrect Word/Outlook group IDs; message2584 corrected them and2586 sent the corrected source witnesses to T-1270. The JSON retains this correction trail.

CyberBackup SKU530623 explicitly says `Платформа: Linux/Windows` in its description. Runtime reports OS match. The frozen name/params-only policy still calls case27 OS unverified: this is an evidence-policy distinction, not a proven runtime OS contradiction or a claimed OS fix. Case28 remains satisfied.

## Supplemental C360 source diagnosis (outside frozen30)

Original-name query: `c360 Solutions Incorporated Лицензия C360 Multi-Forms for Microsoft Dynamics CRM , версия 2011-2016`. Group12018 has one SKU14532. Full description: `Минимальная покупка: от 1 шт.`. The `Версия` parameter exists with placeholder `другое или отсутствует`; there is no numeric version parameter. The full name, ordered parameters and description were independently compared with the SHA-verified raw XML; all agree.

Parsed constraints: `{"version": "2011", "year": 2011}`. Selected SKU14532 status: `{"version": "match", "year": "conflict"}`; target card rank: 2; product Hit@1: False. The parser takes the first year2011 and the explicit integer version2011. Rank reads both title years2011 and2016 and conservatively flags year conflict; its version reader sees the explicit integer after версия. This asymmetric interpretation exposes unsupported range/mixed source semantics. The title alone does not prove a continuous supported interval, and the description supplies no version/platform support. Do not certify 2012–2015 or declare the selected SKU technically wrong. It is also unavailable with price on request. Two novel controls (unqualified family and explicit2016) and complete runtime cards are retained in JSON; they do not change the frozen denominator.

The consumer owns four ordinary copied files under data/refresh. Independent expected hashes came from lead2579/R1001 before measurement; observed hashes, byte lengths, SQLite integrity and FTS row count are in JSON refresh.handoff. The same flat copied index is used for retained products and FTS. Source date 2026-11-25; this is a feed snapshot, not live availability.

Complete reproduction: `PYTHONHASHSEED=0 uv run --offline --no-sync python tests/test_sku_constraint_refresh.py data/refresh data/refresh/feed.xml data/refresh/verification.json`

| Supplemental control | Parsed constraints | Target SKU / status |
|---|---|---|
| C360 Multi-Forms for Microsoft Dynamics CRM версия 2016 | {"version": "2016", "year": 2016} | 14532 / {"version": "conflict", "year": "conflict"} |
| C360 Multi-Forms for Microsoft Dynamics CRM | {} | 14532 / {} |