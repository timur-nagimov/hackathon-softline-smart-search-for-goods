# Requirement evidence ledger

Demo check **T-1181**, 2026-11-26; normative [SPEC §§0–7](../SPEC.md).
Started clean main e72694f. Evaluator/backend at72fe480 is unchanged by later main
d2a8c39 (pitch) and36a2919 (IME frontend). N5/N11 browser evidence was refreshed
after the IME merge; the initial negative captures are explicitly historical.
The [previous ledger](qa/2026-11-26-1538/STATUS-before-T1181.txt) is historical.
**working** is observed within stated scope; **broken** is implemented contrary behavior;
**missing** is absent evidence/capability. Optional omissions are labelled.
Current counts: **61 working, 11 broken, 14 missing**,86 rows.
No current website superiority, complete SPEC delivery, confirmed unknown SKU suitability or revenue uplift is claimed.

## Current evidence

| ID | Evidence and scope |
| --- | --- |
| N1 | [Install](qa/2026-11-26-1538/install.log), [initial check](qa/2026-11-26-1538/check-initial.log), [final post-IME check](qa/2026-11-26-1538/check-final.log). Initial ruff+2458passed/202.90s; final ruff+2460passed/216.03s on f56126e integration. One existing upstream warning. No audit test added/altered. |
| N2 | [Clean actual demo](qa/2026-11-26-1538/clean/live-observations.json):348 genuine fixture products,81screens/60nonempty searches;0JS errors/overflow;server reaped/port61. |
| N3 | [Independent lead1967 handoff verification](qa/2026-11-26-1538/data-verification.json):4ordinary owned files,expected=observed SHA,SQLite integrityok/12538rows; feed2026-11-25. |
| N4 | [CLI](qa/2026-11-26-1538/cli-observations.json), [current metrics](qa/2026-11-26-1538/current-metrics.md), [JSON](qa/2026-11-26-1538/current-metrics.json):full build/eval/analytics/catalog/effect/READMEcheck0;empty eval1,invalidsplit2,mismatchedanalytics2/no success outputs. Shared reports unchanged. |
| N5 | [Full actual demo](qa/2026-11-26-1538/live-observations.json):12538products/136040SKUs,81screens/60nonempty searches;0JS errors/overflow;reaped/port61. QA observes compact copies of real UI-parsed JSON and returns original objects unchanged. |
| N6 | [SKU/vendor follow-up](qa/2026-11-26-1538/version-refresh.json):20screens;version/year/term/seats/OS/renewal and five hardware-vendor controls. All selected price/URL equal actual SKU;0JS errors/overflow;reaped/port61. |
| N7 | [Full component benchmark](qa/2026-11-26-1538/full-bench.json):5rounds/1warmup,60suggest/70searchcalls. Suggestp95=13.555ms,cold=18460.406ms;searchp95=1432.147ms. Shared runner, not network p95. |
| N8 | [Report browser observations](qa/2026-11-26-1538/report-observations.json):14screens,5sections in each published/current HTML,expanded detail/mobile,0JS errors/overflow. [All198 completed screens](qa/2026-11-26-1538/screens.md). |
| N9 | [Board](qa/2026-11-26-1538/task-board-final.txt), [merged history](qa/2026-11-26-1538/merged-history-final.txt), [audit narrative](qa/2026-11-26-1538/README.md). New finding deduplicated against open scopes. |
| N10 | [Semantic checks](qa/2026-11-26-1538/semantic-observations.json), [structural summary](qa/2026-11-26-1538/observation-summary.json):10organiser checks pass clean/full;empty/truncated/emptied-card controls cannot pass;all4data hashes unchanged. Structural success does not certify every constraint. |
| N11 | [Known owned gaps through real fixture API](qa/2026-11-26-1538/known-owned-gaps.json):fractional query years and feed-badge date reproduced. [Actual-demo composition](qa/2026-11-26-1538/ime-observations.json):2screens,no interim request/exactly one committed suggestion after main36a2919,0JSerrors,server reaped/port61. Original failure archived; synthetic DOM events, not physical keyboard evidence. |

## Every normative requirement

| Requirement | Status | Current evidence / limit |
| --- | --- | --- |
| AC-1 | working | N1/N2/N5/N10: all ten current product-key checks pass; Cyberprotect first4/category1033 and MTS first3. |
| AC-2 | working | N1/N2/N5: all three hardware-server and four software-server forms pass; complete-source identities exclude chassis/parts/software. |
| AC-3 | working | N1 normalization/layout/translit/morphology/knowledge tests; N2/N5 fourteen AC3 forms plus exact/typo/novel controls. Sources/date/checker retained; synthetic typos remain evaluation data. |
| AC-4 | working | N1 properties; N2/N5/N6: 140 completed nonempty UI searches each show >=4 distinct real explained products. Empty clears; nonsense uses honest popular fallback. Relevance is separate. |
| AC-5 | broken | N5/N6: Common-edtion can resolve Special; Office2021 HomeBusiness can resolve2024 with year conflict (T1153/T1125). N10: absent Dell server qualifier drops while other vendors remain; assigned T1189. |
| AC-6 | working | N1 relation/source/certificate/template/isolation tests; N2/N5 Astra4 complements across3 categories, Office MyOffice/R7 alternatives, reasons/source/date/caveats. No order-frequency or certified-installation claim. |
| AC-7 | broken | N1 eligibility/price/SKU gates; N2/N5 readable feed badges. N11 genuine SKU195981 feed2026-11-25 wrongly displays request-day2026-11-26; external active promo age check also absent (T1185). No genuine external captures. |
| AC-8 | working | N1/N2/N5 six required prefixes, first character/groups/keyboard. N7 full-index warmed suggest p95=13.555ms/60calls; cold separately recorded. Translated plan recall remains T1149. N11 after main36a2919: no interim composition request, exactly one committed suggestion. Original failure archived; synthetic DOM events only. |
| AC-9 | missing | N4 actual169test: Hit/Recall=0.964072/0.964072, intent=0.946746,empty0,>=4=100%; naive=0.119760/0.143713. Website0/169 unavailable; >=100 genuine comparison and website superiority remain missing T1036. |
| AC-10 | working | N4/N8: real analytics CLI0, published/current standalone HTML all five sections, navigation/expanded evidence/mobile; no JS error/overflow. Site evidence still unavailable. |
| AC-11 | working | N2/N5: actual demo/search/licence/keyboard/mobile/error/toggle flows work. N11 after main36a2919: no interim composition request, exactly one committed suggestion. Original failure archived; synthetic DOM events only. |
| AC-12 | missing | Current pitch has scheme,5min10official+5hard,metrics,3insights,money/next steps. T1180 now clarifies unknown suitability. Genuine original server screenshot remains missing T1036; final sync T1157. |
| AC-13 | working | N1/N4 README3commands, actual locked install/build/demo and generator --check0; source/date/robots checks. Published numbers match their pinned report, not a claim of current final quality. |
| F1 index | working | N4 fresh full build: 33.23s, 1598324736 peakRSSbytes,12538products/136040variants; below10min/2GB. |
| F2 understanding | broken | N5/N6: Common-edtion can resolve Special; Office2021 HomeBusiness can resolve2024 with year conflict (T1153/T1125). N10: absent Dell server qualifier drops while other vendors remain; assigned T1189. |
| F3 ranking | broken | N5/N6: Common-edtion can resolve Special; Office2021 HomeBusiness can resolve2024 with year conflict (T1153/T1125). N10: absent Dell server qualifier drops while other vendors remain; assigned T1189. |
| F4 recommendations | broken | N1 eligibility/price/SKU gates; N2/N5 readable feed badges. N11 genuine SKU195981 feed2026-11-25 wrongly displays request-day2026-11-26; external active promo age check also absent (T1185). No genuine external captures. |
| F5 suggestions | working | N1/N2/N5 six required prefixes, first character/groups/keyboard. N7 full-index warmed suggest p95=13.555ms/60calls; cold separately recorded. Translated plan recall remains T1149. N11 after main36a2919: no interim composition request, exactly one committed suggestion. Original failure archived; synthetic DOM events only. |
| F6 analytics | missing | N4/N8: real analytics CLI0, published/current standalone HTML all five sections, navigation/expanded evidence/mobile; no JS error/overflow. Site evidence still unavailable. Full three-system before/after evidence remains incomplete because no genuine website cohort T1036. |
| F7 demo | working | N2/N5: actual demo/search/licence/keyboard/mobile/error/toggle flows work. N11 after main36a2919: no interim composition request, exactly one committed suggestion. Original failure archived; synthetic DOM events only. |
| F8 evaluation | missing | N4 actual169test: Hit/Recall=0.964072/0.964072, intent=0.946746,empty0,>=4=100%; naive=0.119760/0.143713. Website0/169 unavailable; >=100 genuine comparison and website superiority remain missing T1036. |
| F1 lxml.iterparse, full-feed memory <2GB, build <10 minutes | working | N4 fresh full build: 33.23s, 1598324736 peakRSSbytes,12538products/136040variants; below10min/2GB. |
| F1 software group_id and hardware full-URL grouping | working | N1 field/grouping/fidelity/serialization tests; N3 four verified ordinary copies/12538FTS rows; N4 real fixture/full CLI. Raw ancestry, repeated params and unknown prices retained. N6 selected price/URL equals original selected variant; that alone does not prove suitability. |
| F1 optional hardware model families | missing | Optional capability absent; no LLM, embedding or model-family uplift claimed. |
| F1 software leaf-category name; normalized vendor with raw source retained; category ancestry and software/hardware/service type | working | N1 field/grouping/fidelity/serialization tests; N3 four verified ordinary copies/12538FTS rows; N4 real fixture/full CLI. Raw ancestry, repeated params and unknown prices retained. N6 selected price/URL equals original selected variant; that alone does not prove suitability. |
| F1 variants: SKU, ordered repeated licence params/units, versions, price, stock, URL | working | N1 field/grouping/fidelity/serialization tests; N3 four verified ordinary copies/12538FTS rows; N4 real fixture/full CLI. Raw ancestry, repeated params and unknown prices retained. N6 selected price/URL equals original selected variant; that alone does not prove suitability. |
| F1 aggregate minimum positive price, availability, feed discount evidence | working | N1 field/grouping/fidelity/serialization tests; N3 four verified ordinary copies/12538FTS rows; N4 real fixture/full CLI. Raw ancestry, repeated params and unknown prices retained. N6 selected price/URL equals original selected variant; that alone does not prove suitability. |
| F1 `python -m search.build data/feed.xml` → ignored products.json and search.sqlite3 | working | N1 field/grouping/fidelity/serialization tests; N3 four verified ordinary copies/12538FTS rows; N4 real fixture/full CLI. Raw ancestry, repeated params and unknown prices retained. N6 selected price/URL equals original selected variant; that alone does not prove suitability. |
| F2 case, ё→е, punctuation, hyphens/spaces, join/split | working | N1 normalization/layout/translit/morphology/knowledge tests; N2/N5 fourteen AC3 forms plus exact/typo/novel controls. Sources/date/checker retained; synthetic typos remain evaluation data. |
| F2 wrong layout, RU↔EN transliteration, morphology | working | N1 normalization/layout/translit/morphology/knowledge tests; N2/N5 fourteen AC3 forms plus exact/typo/novel controls. Sources/date/checker retained; synthetic typos remain evaluation data. |
| F2 typed directed alias/slang/former_name/successor/alternative/compatible_with/complements with source/date/checker | working | N1 normalization/layout/translit/morphology/knowledge tests; N2/N5 fourteen AC3 forms plus exact/typo/novel controls. Sources/date/checker retained; synthetic typos remain evaluation data. |
| F2 former names retain historical identity; successors distinct; exact ahead of typo | working | N1 normalization/layout/translit/morphology/knowledge tests; N2/N5 fourteen AC3 forms plus exact/typo/novel controls. Sources/date/checker retained; synthetic typos remain evaluation data. |
| F2 thresholded fuzzy dictionary candidates over names/vendors/aliases | working | N1 normalization/layout/translit/morphology/knowledge tests; N2/N5 fourteen AC3 forms plus exact/typo/novel controls. Sources/date/checker retained; synthetic typos remain evaluation data. |
| F2 explicit longer edition/version/product identity and family scope exclude incidental mentions | broken | N5/N6: Common-edtion can resolve Special; Office2021 HomeBusiness can resolve2024 with year conflict (T1153/T1125). N10: absent Dell server qualifier drops while other vendors remain; assigned T1189. |
| F2 product, vendor, hardware/software category and task intents from source type/tree | broken | N5/N6: Common-edtion can resolve Special; Office2021 HomeBusiness can resolve2024 with year conflict (T1153/T1125). N10: absent Dell server qualifier drops while other vendors remain; assigned T1189. |
| F2 hard version/year/term/users/devices/OS/new/renewal extracted before fuzzy | broken | N11 real fixture API: AnyDesk1,5years/0.5years becomes60months plus invented version1.5/0.5; CSP5.0+1,5years also60months,18-month control works. Existing T1183. |
| F2 optional JSON-schema LLM, pluggable provider/env, timeout/rules fallback | missing | Optional capability absent; no LLM, embedding or model-family uplift claimed. |
| F3 exact entities + weighted BM25 name>vendor>alias>category>description + fuzzy candidates | working | N1 exact/weighted BM25/fuzzy tests; N6 numeric identity/fulltext/intent/constraints/stock/price components recorded. Optional semantics absent; ordering defects are separate. |
| F3 explainable exact>alias>typo>FTS>optional semantic score; intent, constraints, stock and known price components | broken | N5/N6: Common-edtion can resolve Special; Office2021 HomeBusiness can resolve2024 with year conflict (T1153/T1125). N10: absent Dell server qualifier drops while other vendors remain; assigned T1189. |
| F3 deduplicated products, variants within card, matching selected SKU and price “от”/unknown | working | N1 field/grouping/fidelity/serialization tests; N3 four verified ordinary copies/12538FTS rows; N4 real fixture/full CLI. Raw ancestry, repeated params and unknown prices retained. N6 selected price/URL equals original selected variant; that alone does not prove suitability. |
| F3 ≥4 distinct real products for every nonempty query; exact/alternative/compatible/popular sections and reason per card | working | N1 properties; N2/N5/N6: 140 completed nonempty UI searches each show >=4 distinct real explained products. Empty clears; nonsense uses honest popular fallback. Relevance is separate. |
| F4 certified compatibility only from certificate/matrix; no “frequently bought” without order data | working | N1 relation/source/certificate/template/isolation tests; N2/N5 Astra4 complements across3 categories, Office MyOffice/R7 alternatives, reasons/source/date/caveats. No order-frequency or certified-installation claim. |
| F4 five templates with reasons: OS/office/AV/backup, CSP/token, remote access, backup/storage, scanner/endpoint | working | N1 relation/source/certificate/template/isolation tests; N2/N5 Astra4 complements across3 categories, Office MyOffice/R7 alternatives, reasons/source/date/caveats. No order-frequency or certified-installation claim. |
| F4 Office→МойОфис/Р7; Windows→Astra/РЕД/Альт; TeamViewer/AnyDesk→RuDesktop/RMS; FineReader→ContentReader with suitability caveats | working | N1 relation/source/certificate/template/isolation tests; N2/N5 Astra4 complements across3 categories, Office MyOffice/R7 alternatives, reasons/source/date/caveats. No order-frequency or certified-installation claim. |
| F4 unavailable-product same-business-category alternatives and Astra ≥3/≥2 categories with reason/source/date | working | N1 relation/source/certificate/template/isolation tests; N2/N5 Astra4 complements across3 categories, Office MyOffice/R7 alternatives, reasons/source/date/caveats. No order-frequency or certified-installation claim. |
| F4 “Акция” only oldprice>price>0 or dated active specials evidence; expired hidden | broken | N1 eligibility/price/SKU gates; N2/N5 readable feed badges. N11 genuine SKU195981 feed2026-11-25 wrongly displays request-day2026-11-26; external active promo age check also absent (T1185). No genuine external captures. |
| F4 ≤6 dated URL/store price observations, same article/term/devices and comparable conditions; ≤24h freshness | working | N1 <=6 comparison observations,article/term/devices/conditions and <=24h freshness gates. Unknown/stale hidden; positive controls synthetic, genuine external prices absent. |
| F4 hide incomplete/stale comparisons; named-store dated N-ruble saving, no market-wide cheapest claim | working | N1 <=6 comparison observations,article/term/devices/conditions and <=24h freshness gates. Unknown/stale hidden; positive controls synthetic, genuine external prices absent. |
| F5 GET /suggest from first character; prefix/layout/typo; query/category/product groups with price/image | working | N1/N2/N5 six required prefixes, first character/groups/keyboard. N7 full-index warmed suggest p95=13.555ms/60calls; cold separately recorded. Translated plan recall remains T1149. N11 after main36a2919: no interim composition request, exactly one committed suggestion. Original failure archived; synthetic DOM events only. |
| F5 in-process full-index p95 <50ms | working | N1/N2/N5 six required prefixes, first character/groups/keyboard. N7 full-index warmed suggest p95=13.555ms/60calls; cold separately recorded. Translated plan recall remains T1149. |
| F6.1 computation: SKU explosion, unknown/zero prices, truncation, duplicates, misleading branches | working | N4/N8 current full diagnostics and HTML: SKU explosion,80269unknown prices,truncation,duplicate names,category anomalies; source denominators explicit. |
| F6.2 phenomenon and intent distribution | working | N4/N8: real analytics CLI0, published/current standalone HTML all five sections, navigation/expanded evidence/mobile; no JS error/overflow. Site evidence still unavailable. |
| F6.3 naive/site/ours before-after by phenomenon and ten characteristic failures | missing | N4/N8: real analytics CLI0, published/current standalone HTML all five sections, navigation/expanded evidence/mobile; no JS error/overflow. Site evidence still unavailable. Full three-system before/after evidence remains incomplete because no genuine website cohort T1036. |
| F6.4 missing aliases/descriptions/categories and naturally unfindable products | working | N4/N8: real analytics CLI0, published/current standalone HTML all five sections, navigation/expanded evidence/mobile; no JS error/overflow. Site evidence still unavailable. |
| F6.5 computation: 500 searches/day, 40% failures, 5–10% conversion, feed basket proxy and model caveats | working | N4/N8 scenario only:500search/day,40%failures,5-10%conversion;55771positive prices/80269unknown,mean404346.84/median63100RUB. Basket proxy is not observed order value or revenue uplift. |
| F6 all five sections rendered into reports/analytics.html | working | N4/N8: real analytics CLI0, published/current standalone HTML all five sections, navigation/expanded evidence/mobile; no JS error/overflow. Site evidence still unavailable. |
| F7 one unbuilt page with search, live suggestions, ≥4 sectioned cards, badges, reasons and upsell | working | N2/N5: actual demo/search/licence/keyboard/mobile/error/toggle flows work. N11 after main36a2919: no interim composition request, exactly one committed suggestion. Original failure archived; synthetic DOM events only. |
| F7 same-query cached site/our-search toggle | working | N2/N5 same-query unavailable site/smart restore; host/port/scenario and smoke0 work; all servers reaped/ports refused. |
| F7 demo launches, prints actual address and scenario, forwards host/port, smoke exits once | working | N2/N5 same-query unavailable site/smart restore; host/port/scenario and smoke0 work; all servers reaped/ports refused. |
| F8 ≥400 query/target key-or-category/intent/phenomenon/dev-test/rationale rows | working | N1 frozen635-row corpus/generator/split/metric tests; N4 unchanged query/challenge/fixture hashes. Labels preserved, no tuning; fallback excluded from relevance, unavailable website metrics null. |
| F8 all ten organiser, “18 stress”, names/brands, deterministic typo/layout/translit, slang/rename, category/task/no-answer coverage | working | N1 frozen635-row corpus/generator/split/metric tests; N4 unchanged query/challenge/fixture hashes. Labels preserved, no tuning; fallback excluded from relevance, unavailable website metrics null. |
| F8 hash/family split, test frozen before tuning, sourced general aliases | working | N1 frozen635-row corpus/generator/split/metric tests; N4 unchanged query/challenge/fixture hashes. Labels preserved, no tuning; fallback excluded from relevance, unavailable website metrics null. |
| F8 pure Hit@1, Recall@4, nDCG@10, MRR, empty/≥4 rates, intent, p95 and phenomenon grouping calculations | working | N1 frozen635-row corpus/generator/split/metric tests; N4 unchanged query/challenge/fixture hashes. Labels preserved, no tuning; fallback excluded from relevance, unavailable website metrics null. |
| F8 strict retrieval quality before fallback padding | working | N1 frozen635-row corpus/generator/split/metric tests; N4 unchanged query/challenge/fixture hashes. Labels preserved, no tuning; fallback excluded from relevance, unavailable website metrics null. |
| F8 actual integrated search/suggest p95, relevance, cardinality/intent and phenomenon report | working | N4 current frozen test/challenge CLI writes phenomenon/quality/timing reports.10sample TestClient timings include routing/JSON, not real-network p95; shared-runner scope stated. |
| F8 naive substring baseline; ≥100 cached frozen-test website responses mapped conservatively by name | missing | N4 actual169test: Hit/Recall=0.964072/0.964072, intent=0.946746,empty0,>=4=100%; naive=0.119760/0.143713. Website0/169 unavailable; >=100 genuine comparison and website superiority remain missing T1036. |
| F8 eval CLI prints table/writes reports/metrics.md; README generated numbers equal report under test | working | N4 real evaluator CLI0 and owned output overrides; published report+README generated block --check0 and N1 consistency tests. Published runtime remains pinned; final refresh T1155/1157. |
| §0 semantic hardware intent and slang/typos, useful upsell/promo/alternatives, ≥4 products | working | N1/N2/N5 standard semantic/slang/upsell/>=4 examples and sourced knowledge work. Explicit identity/vendor failures are marked separately; no invented catalogue, stock, orders or external observations. |
| §0 pitch evidence: live suggestions/cards/reasons, before-after against site/substring, five-section analytics/effect model | missing | N4/N8 current reports/docs are implemented; genuine website cohort/screenshot remains missing T1036. Final runtime fixes/evaluation/analytics/docs refresh T1153/T1155-57 pending; no complete-delivery or causal-uplift claim. |
| §1.1 genuine dated feed, scripted fetch, ignored raw/index/cache; committed fixture ≤5MB | working | N1 fixture/acquisition tests; N3 original2026-11-25 feed independent SHA verified. Fixture4213999bytes; raw/index/cache ignored, frozen labels unchanged. No fresh download/policy verification claimed. |
| §1.2 ten organiser targets by product_key, Cyberprotect/category scope and МТС vendor; real selected SKU URL | working | N1/N2/N5/N10: all ten current product-key checks pass; Cyberprotect first4/category1033 and MTS first3. |
| §1.3 robots, ≥2s shared request interval, dated cache, atomic queued captcha/429 stop, no login/captcha bypass | working | N1 robots/rate-limit/atomic captcha-stop/cache provenance/schema/isolation tests. This audit uses local data/loopback only; no denied website acquisition or bypass, no new live-policy claim. |
| §1.3 cached snapshot provenance remains verifiable before replay | working | N1 robots/rate-limit/atomic captcha-stop/cache provenance/schema/isolation tests. This audit uses local data/loopback only; no denied website acquisition or bypass, no new live-policy claim. |
| §1.3 genuine site responses/manual fallback and dated public vendor/compatibility/register sources | missing | N4/N8 current reports/docs are implemented; genuine website cohort/screenshot remains missing T1036. Final runtime fixes/evaluation/analytics/docs refresh T1153/T1155-57 pending; no complete-delivery or causal-uplift claim. |
| §4 Python≥3.12, uv/ruff/pytest; lxml/FastAPI/uvicorn/rapidfuzz/pymorphy3/PyYAML; SQLite, no DB service/Docker | working | N1 locked install; offline ruff+2458tests initially. Python3.15/uv/src/search/pytest, required dependencies/SQLite; no DB service/Docker/frontend build. Final integrated check linked below. |
| §4 source, scripts, knowledge/data/tests layout; network-free offline check | working | N1 locked install; offline ruff+2458tests initially. Python3.15/uv/src/search/pytest, required dependencies/SQLite; no DB service/Docker/frontend build. Final integrated check linked below. |
| §4 deterministic fixture includes all mandatory organiser SKUs, server/laptop/storage scopes, AC-3 and root strata | working | N1 frozen635-row corpus/generator/split/metric tests; N4 unchanged query/challenge/fixture hashes. Labels preserved, no tuning; fallback excluded from relevance, unavailable website metrics null. |
| §4 optional LLM enrichment cached in knowledge with llm/date/human review | missing | Optional capability absent; no LLM, embedding or model-family uplift claimed. |
| §4 optional downloaded-at-build embeddings, no model/network in tests, use only if dev/test improves | missing | Optional capability absent; no LLM, embedding or model-family uplift claimed. |
| §5 26–27 foundations/eval baseline/Q&A; 28 understanding/rank; 29 upsell; 30 UI/analytics; 01 final metrics/pitch | missing | N4/N8 current reports/docs are implemented; genuine website cohort/screenshot remains missing T1036. Final runtime fixes/evaluation/analytics/docs refresh T1153/T1155-57 pending; no complete-delivery or causal-uplift claim. |
| §5 freeze 2026-12-01 18:00 UTC / 21:00 MSK; pitch 2026-12-02 | working | SPEC/docs retain freeze2026-12-01 18:00UTC/21:00MSK and pitch2026-12-02; no early completion declaration. |
| §6 seven Q&A questions: logs, orders/carts, competitor permission, LLM/keys, weights/demo format, target validation, catalogue completeness | working | docs/qa.md retains all seven questions, explicitly unanswered. No logs/orders/permissions/answers or outbound messages fabricated. |
| §7 frozen evaluation/baselines before tuning; each improvement measured dev/test; README numbers only from generated report | missing | N4/N8 current reports/docs are implemented; genuine website cohort/screenshot remains missing T1036. Final runtime fixes/evaluation/analytics/docs refresh T1153/T1155-57 pending; no complete-delivery or causal-uplift claim. |
| §7 per-result reason and per-relation/badge source/date, honest exact/alternative/compatible/popular sections | broken | N5/N6: Common-edtion can resolve Special; Office2021 HomeBusiness can resolve2024 with year conflict (T1153/T1125). N10: absent Dell server qualifier drops while other vendors remain; assigned T1189. |
| §7 readable Python, rule tests, YAML knowledge; no invented popularity/stock/promos | working | N1/N2/N5 standard semantic/slang/upsell/>=4 examples and sourced knowledge work. Explicit identity/vendor failures are marked separately; no invented catalogue, stock, orders or external observations. |
| §7 obey robots, no login/captcha bypass, minimal dated snapshots | working | N1 robots/rate-limit/atomic captcha-stop/cache provenance/schema/isolation tests. This audit uses local data/loopback only; no denied website acquisition or bypass, no new live-policy claim. |

## Merged interactions and deduplication

Reviewed first-parent merges since the prior5dd931f audit and their source/test changes.
T1168 extends the existing SKU version comparison: major5 now selects5.0; decimal4.0/5.0
and Office year controls remain separate from absent-qualified-identity failures.
T1177 changes the existing badge renderer into readable shopper language, preserving
source/date and variant eligibility. T1167 tightens collector validation in the existing
baseline adapter. T1013 adds one standalone report over existing catalogue/effect/evaluator
contracts; its unavailable website cells remain honest. T1015 adds one generated README
metrics block and a report-backed pitch; T1180 corrects unknown-suitability wording.
No competing route, renderer, search widget or selection path was found.

Existing exclusions: T1036 genuine website/screenshot; T1107 vendor-prefixed switch
catalogue identity coverage; T1153 unresolved/corrected qualified software identities;
T1144 retrieval audit; T1149 translated suggestions; T1125 independent SKU audit;
T1132 latency; T1155/1156/1157 final measured reports/docs. Those are not new defects.
T1182 IME composition is now merged and has a fresh positive N11 control. T1183 owns fractional query-year extraction, T1184 future
unavailable-identity metadata display, T1185 badge source dates/promo freshness.
N11 independently reproduces current T1183/1185 behavior; these are excluded.
During final deduplication lead assigned T1189 to the Dell-vendor absence case
below and T1190 to own-discount presentation after variant selection. These are
already owned; **no unowned defects remain** in this audit.

**Observed defect, assigned T1189 during this audit:** absent hardware-vendor qualifier is silently discarded. Run
`bash scripts/demo.sh`, search `сервер Dell`: full index shows four INFERIT servers
as relevant in “По намерению”; clean fixture shows DEPO. Dell is a genuine catalogue
vendor (33 source products) but has no complete server in the semantic scope.
[Direct XML witness](qa/2026-11-26-1538/dell-source-witness.json) independently
enumerates all33Dell offers and all22 raw server-category offers across vendors;
none is a Dell server. No rank/understand/top-result inference was used for this control.
`сервер DEPO`, `сервер INFERIT`, `ноутбук Lenovo`, `коммутатор D-Link` are positive
controls preserving the requested vendor. Unsupported Dell should be explained and
other vendors honestly offered as alternatives/fallback. See N10 and
[full screenshot](qa/2026-11-26-1538/refresh-16.png). T1107 covers recognition of
vendor-prefixed switch *catalogue names*, not this query-vendor absence case;
T1153 covers sourced qualified software family/edition identity.

Two partial full captures stopped on Chromium inspector-body eviction for a large AV
response. Both are explicitly preliminary archives, with servers reaped/ports refused;
they are not acceptance evidence or product-failure claims. The completed198-screen
replay uses a transparent JSON-observation hook. External images were QA-blocked;
offline placeholders are observed, external images/product-page availability unverified.
