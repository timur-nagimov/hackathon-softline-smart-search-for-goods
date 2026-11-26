# Selected-SKU constraint compliance (separate from product relevance)

Frozen cases: `9151ebeceda97c4aad0e6a09643c89ff0f8f609ade211de2c5646b2950b7ae8b`; version sku-constraints-v1.
Manifest: `d86e4d834aa737cd2f98cf4c7cb839b0a677728dcbb80f8d5851d6c9ae2fe0b6`. Frozen at 2026-11-26T12:46:36.469187+00:00.
Original full source: `27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148` (2026-11-25 14:12).

Target product card within top10; product Hit@1 separately descriptive. Satisfied includes honest unavailable handling, never a licence match. Exact advertised counts; unknown fields unverified. No product-metric changes. Only SKU names/parameters certify fields under the frozen evidence policy. Descriptions are recorded as context: an unverified OS verdict does not disprove a runtime match supported by a platform description (e.g. Linux/Windows).

Scope: Provided source only; no claim about other catalogue snapshots
Measured catalogue: 12538 products / 136040 SKUs; SHA-256 `f59dc02ce25f843b2b735a3ab2ff0526926881ad0d3c98549cce9da64d21f4ab`.
Code revision: `2210dfb42e09ac3864369a1224faa8fc60869db4`; rank SHA-256 `c77dd7410285df5a81e05a4cb82b831b7e164a436ab3c8cde81048c5823fe00f`.

Audit outcome (including honest handling of unavailable requests):

| Audit outcome | Count | Rate |
|---|---:|---:|
| satisfied | 21 | 70.00% |
| violated | 5 | 16.67% |
| unverified | 4 | 13.33% |

Selected-SKU field matching (unavailable configurations cannot match):

| SKU match | Count | Rate |
|---|---:|---:|
| satisfied | 20 | 66.67% |
| violated | 6 | 20.00% |
| unverified | 4 | 13.33% |

Independent raw XML verification: 136040 offers, 319 exact frozen SKU witnesses, 9 complete groups.

| Case / actual query | Selected SKU | Configuration | SKU match | Audit outcome | Product Hit@1 | Fields |
|---|---|---|---|---|---|---|
| sku-v1-01: КриптоПро CSP 4.0 | 197905 | satisfiable | satisfied | satisfied | True | {"version":"satisfied"} |
| sku-v1-02: КриптоПро CSP 5.0 | 197905 | satisfiable | violated | violated | True | {"version":"violated"} |
| sku-v1-03: КриптоПро CSP 4.0 новая лицензия | 365874 | satisfiable | satisfied | satisfied | True | {"license_type":"satisfied","version":"satisfied"} |
| sku-v1-04: КриптоПро CSP 5.0 новая лицензия на 1 год | 365874 | satisfiable | violated | violated | True | {"duration_months":"satisfied","license_type":"satisfied","version":"violated"} |
| sku-v1-05: Microsoft Office Excel 2019 | 1550 | satisfiable | satisfied | satisfied | False | {"year":"satisfied"} |
| sku-v1-06: Microsoft Office Excel 2021 | 1550 | satisfiable | violated | violated | True | {"year":"violated"} |
| sku-v1-07: Microsoft Office Word 2019 | 1520 | satisfiable | satisfied | satisfied | False | {"year":"satisfied"} |
| sku-v1-08: Microsoft Office Word 2021 | 1520 | satisfiable | violated | violated | True | {"year":"violated"} |
| sku-v1-09: Microsoft Office Outlook 2019 | 1580 | satisfiable | satisfied | satisfied | False | {"year":"satisfied"} |
| sku-v1-10: Microsoft Office Outlook 2021 | 1580 | satisfiable | violated | violated | True | {"year":"violated"} |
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

Reproduce: `uv run python scripts/audit_sku_constraints.py --index .agflow/run/tmp/sku-index --verify-source .agflow/run/tmp/sku-source.xml`
