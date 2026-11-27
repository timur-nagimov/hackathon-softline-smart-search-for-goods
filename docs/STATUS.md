# Requirement evidence ledger

Demo check **T-1622**, 2026-11-27. Started from clean main **49c03e6** and merged
origin/main before validation. Final checked main revision: **13654d2** (T-1628, tests
and docs only, on top of ec8a5a7); complete walk on **4a01052** (branch merge 53fdcf6). Normative scope:
[SPEC §§0–7](../SPEC.md); appended source research is reference material.
Between 4a01052 and e1a6b24 only agent modules, `web/agent/` and the new
`scripts/record_agent_demo.py` changed (T-1458, T-1468, T-1545, T-1640, T-1646); the
served rules path is identical, and E20 rechecks the served routes, the replay CLI and
a preview of the still-unmounted agent page. Main f92f109 then merged T-1462
(understand.py) and ec8a5a7 merged T-1515 (rank.py base-SKU choice); E21 replays all
100 walked queries through the real demo against E17 after each, including selected
SKUs after T-1515, and screenshots every changed flow.
Attempt a4 merged the late a1/a2 work and main 4a01052 (T-1436, T-1603, T-1615, T-1625,
T-1585, T-1604, T-1633, T-1639). On that revision it re-fetched and SHA-verified the
feed, rebuilt the full index, walked **every screen again** (E17), probed new inputs
over HTTP and regenerated evaluation, analytics, business report and benchmark (E18).
Rows below cite E17/E18 where the final revision changed or confirmed them. Earlier
E2–E16 measurements keep their own revisions; none is relabelled as a later run.
S-1568 and S-1577 were refused only because the hub's check timed out (T-1628, now
merged, shortens the check); no assertion failed. E19 is the canonical check of this final merge.

**working** means observed within the stated scope; **broken** means observed behavior
contradicts the requirement; **missing** means unavailable through the product (including
unserved libraries and explicitly optional omissions). Inventory: **114 rows;
67 working, 27 broken, 20 missing** (F5 suggest p95 moved from broken to working
on the final measurement). [Artifact verification](qa/2026-11-27-1326/artifact-verification.json)
checks all 560 screenshot hashes, the ledger counts and the pinned feed hash.
No production fix, added test, skipped test, weakened assertion or shared wiring.
Historical evidence is labelled; it is not a claim of fresh measurement.

## Evidence

All current artifacts below are under [this audit](qa/2026-11-27-1326/README.md).

| ID | Observation and reproducible artifact |
| --- | --- |
| E1 | [Install](qa/2026-11-27-1326/install.log), [fixture build](qa/2026-11-27-1326/build-fixture.log), [fixture smoke](qa/2026-11-27-1326/smoke.log), [full smoke](qa/2026-11-27-1326/smoke-full.log). |
| E2 | [Real fixture walk](qa/2026-11-27-1326/fixture-observations.json): 125 screens, 97 flows; ten official queries, AC-2/3/5/18 cases, task/own/empty/wrong inputs, licence change, suggestions, keyboard, mobile, site toggle, network failure/recovery, synthetic context and HTTP edges. No page exceptions. Child reaped and port refused. |
| E3 | [Real full walk](qa/2026-11-27-1326/full-observations.json): 125 screens, 97 flows, same real demo entry point. External images blocked; no browser page exceptions. Synthetic context responses and HTTP edges are retained. Child reaped and port refused. |
| E4 | [Fetch](qa/2026-11-27-1326/fetch.log), [independent SHA verification](qa/2026-11-27-1326/feed-verification.json), [full build](qa/2026-11-27-1326/build-full.log): ordinary local feed SHA 27eaec9e…cb148 matches docs/data-handoff.md; 12538 products/136040 SKUs, 164.656s, peak RSS 1.593GB. Raw/index/browser files ignored. |
| E5 | [Current full evaluation](qa/2026-11-27-1326/full-metrics.md), [JSON](qa/2026-11-27-1326/full-metrics.json), [CLI](qa/2026-11-27-1326/eval-full.log). Frozen inputs unchanged; default website cache absent. Historical T-1587 restored-cache report remains [separate evidence](qa/2026-11-27-1215/full-metrics.md), not the current default launch. |
| E6 | [Current warmed benchmark](qa/2026-11-27-1326/full-bench.json), actual complete in-process calls with imports/loading/first call/warmup excluded. Shared loaded runner; no isolated-capacity claim. |
| E7 | [Real report CLIs](qa/2026-11-27-1326/reports.sh), [five-section analytics](qa/2026-11-27-1326/analytics-full.html), [explicitly mock-event analytics](qa/2026-11-27-1326/analytics-full-events.html), missing/bad input diagnostics, [business report](qa/2026-11-27-1326/business/business_agents.html), [report screen records](qa/2026-11-27-1326/report-observations.json). |
| E8 | [Fresh fixture library probes](qa/2026-11-27-1326/fixture-agent-modules.json): none/replay/fake, schema/error/timeout fallback, tools, clarify, bundles, separate synthetic profiles and telemetry. Historical full-library edge/verifier evidence remains explicitly historical in [T-1522](qa/2026-11-27-1025/agent-verify.json). Served /agent still 404. |
| E9 | [Merged committed-capture adapter probe](qa/2026-11-27-1326/baseline-adapter.json) versus the actual site toggle in E2/E3. The adapter works offline but is not registered in the current API. Historical T-1587 archive restoration/replay remains [here](qa/2026-11-27-1215/site-restore.log); no restoration or acquisition is claimed for this audit. |
| E10 | [Initial canonical unfiltered check](qa/2026-11-27-1326/check.log): Ruff and 8394 passed in 751.38s. [Final main-merged check](qa/2026-11-27-1326/check-final.log): Ruff clean, 8478 passed, 3 upstream deprecation warnings in 617.30s, exit 0. |
| E11 | [Merged history since prior audit](qa/2026-11-27-1326/merged-history.txt), [final main additions](qa/2026-11-27-1326/merged-after-audit.txt), [open tasks including working](qa/2026-11-27-1326/task-board.txt), [final board](qa/2026-11-27-1326/task-board-final.txt), [a4 board](qa/2026-11-27-1326/task-board-a4.txt), [merges after 7f5f435](qa/2026-11-27-1326/merged-after-retry.txt). |
| E12 | Read SPEC, AGENTS, architecture and contracts; inspected actual API registration, app.js, profile integration, business router, adapter and pitch. Library existence does not establish a served user flow. |
| E13 | E2/E3 contain category-selection request/response, accepted long-token desktop/mobile captures and cleanup evidence. Existing owners T-1620/T-1621 cover those defects. Historical auxiliary inspector evidence is separately labelled below. |
| E14 | [New buyer-eligibility finding](qa/2026-11-27-1326/audience-finding.md), [real HTTP selected-SKU projections](qa/2026-11-27-1326/audience-probes.json), and fixture/full own-04 screenshots: a company office task ranks an academic-only Р7 licence first; an eligible legal-entity family exists. No open task covers this. |
| E15 | [Post-merge real demo walk](qa/2026-11-27-1326/post-merge-observations.json) and post-merge-*.jpg recheck Office alternatives, suitability caveats, exact suggestion price labels and explicit commercial-buyer inputs after merging main 5788f9c. |
| E16 | [Timeout-retry focused checks](qa/2026-11-27-1326/check-retry-focused.log), [actual retry demo walk](qa/2026-11-27-1326/retry-observations.json) and retry-*.jpg cover main 7f5f435. Long tokens wrap and long paste preserves the existing prefix/suffix. 234 focused tests pass; 36 screens have no overflow or page exceptions. The [retry task board](qa/2026-11-27-1326/task-board-retry.txt) has no eligibility owner. |
| E17 | Final main 4a01052. [Fetch](qa/2026-11-27-1326/final-fetch.log): SHA 27eaec9e…cb148 matches docs/data-handoff.md. [Build](qa/2026-11-27-1326/final-build-full.log): 12,538 products/136,040 SKUs, 38.261s, peak RSS 1.616GB. [Complete real full walk](qa/2026-11-27-1326/final-observations.json): 145 screens (final-*.jpg), 113 flows, every earlier query plus new exclusion, router, year, platform and buyer probes. No page exceptions or horizontal overflow; server reaped and port refused. [Flow diff against E3](qa/2026-11-27-1326/final-vs-full-flows.txt). [HTTP projections](qa/2026-11-27-1326/final-probes.json) for task-intent responses the walk cannot parse, plus 17 suggestion prefixes. [Defect screens](qa/2026-11-27-1326/defects-observations.json) (defects-*.jpg). |
| E18 | [Final report run](qa/2026-11-27-1326/final_reports.sh) on 4a01052: [evaluation](qa/2026-11-27-1326/final-full-metrics.md) ([JSON](qa/2026-11-27-1326/final-full-metrics.json)), [analytics](qa/2026-11-27-1326/final-analytics-full.html), [mock-event analytics](qa/2026-11-27-1326/final-analytics-full-events.html), [business report](qa/2026-11-27-1326/final-business/business_agents.html), [warm benchmark](qa/2026-11-27-1326/final-full-bench.json); missing events/bad index exit 2 without HTML. [20 report screens](qa/2026-11-27-1326/final-report-observations.json) (final-report-*.jpg), no page errors/overflow. Host load average was 20–31 during measurement; latencies are loaded shared-runner values. |
| E19 | [Canonical check](qa/2026-11-27-1326/check-a4.log) of this branch with main e1a6b24 merged: Ruff clean, 9245 passed, 3 upstream deprecation warnings, 576.92s, exit 0. [Recheck after T-1462](qa/2026-11-27-1326/check-a4-final.log) with main f92f109 merged (HEAD 75c995f): Ruff clean, 9279 passed, 3 upstream deprecation warnings, 585.19s, exit 0. [Last check after T-1515](qa/2026-11-27-1326/check-a4-t1515.log) with main ec8a5a7 merged (HEAD 1ba9774): Ruff clean, 9337 passed, 3 upstream deprecation warnings, 473.25s, exit 0. [Check with T-1628 merged](qa/2026-11-27-1326/check-a4-t1628.log) (main 13654d2; only tests/ and docs/check-performance.md changed): Ruff clean, 9339 passed, 3 upstream deprecation warnings, 488.67s, exit 0. |
| E20 | Main e1a6b24. [Served routes through scripts/demo.sh](qa/2026-11-27-1326/agent-merge-observations.json) (agent-merge-*.jpg): the landing link «Агентский подбор» and every /agent, /agent/profiles, /agent/search, /agent/business route return 404 (T-1638 owns the one mounting line); [smoke](qa/2026-11-27-1326/smoke-a4.log) passes. [Replay CLI](qa/2026-11-27-1326/agent-cli.log): dry-run works, replay without recordings exits 1 with a Russian list of unrecorded queries (recordings T-1647), empty/missing query files and bad modes fail clearly. [Agent page preview](qa/2026-11-27-1326/preview-agent-observations.json) (preview-agent-*.jpg, QA-only mount identical to tests/test_agent_routes.py, no key): 19 screens, no page errors or overflow; 3 profiles change the «антивирус» results; task mode asks ≤2 questions with options and answers refine the cards; trace shows fast path, rounds, LLM calls, tokens, cost, cache, latency, tools and rejections; economics panel aggregates. Not the product's entry point until T-1638. |
| E21 | Main f92f109 (T-1462). [Regression replay](qa/2026-11-27-1326/regress-observations.json) through scripts/demo.sh: 100 walked smart-mode queries; of the 97 whose top four E17 recorded (task-intent pages record none), all are identical except «макс патрол epp», now MaxPatrol Endpoint Protection Platform first (regress-01.jpg). No page errors; server reaped. [Re-probe of every DEFECT query and suggestion prefix](qa/2026-11-27-1326/t1462-probes.json) on the same merge: all DEFECT lines below still reproduce. Main ec8a5a7 (T-1515): [replay with selected SKUs](qa/2026-11-27-1326/regress-t1515-observations.json) (regress-t1515-*.jpg): product line-ups unchanged; default SKU changed for AnyDesk (100-device add-on 494431 → «лицензия на 1 год, Solo» 402265), Сканер-ВС (extra-IP add-on 519523 → upgrade 487069), TeamViewer (Salesforce Add-on 272982 → ServiceCamp 272983) and Windows 10 Enterprise (buy-out fee → 1-month E3/E5). Kaspersky Small Office Security still defaults to Cross-grade 503646. |

## Every normative requirement

| Requirement | Status | Current evidence / limit |
| --- | --- | --- |
| AC-1 | working | E2/E3/E17/E21: all ten organiser queries put the expected product first on fixture and full; «кибер бэкап» top 4 are the four 1033 Киберпротект groups; «мтс» shows the three МТС Линк products first. The default SKU shown for KSOS and Сканер-ВС is a cross-grade/upgrade (separate DEFECT). |
| AC-2 | working | E2/E3/E17: «сервер», «серверы», «купить сервер» top 4 are complete INFERIT servers; «ПО для сервера», «windows server», «серверная лицензия», «альт сервер» return software. Family diversity is AC-4. |
| AC-3 | working | E2/E3/E17: all fourteen mandatory forms put the expected product in top4 and name the alias/layout/transliteration mechanism. The novel spelling 'kasperski' still fails (T-1558); that does not change the fourteen mandatory-case result. |
| AC-4 | broken | E2/E3/E17: every nonempty query returns ≥4 distinct keys with section and reason; nonsense gets «Популярное». But «сервер» top 4 is four INFERIT RS108 configurations and «ноутбук» two ASUS B1503CVA + two Lenovo Thinkbook (T-1244). |
| AC-5 | broken | E2/E3/E17: CSP 5.0 stays above 4.0 and SKU terms/devices are checked, but «windows 10 pro» still ranks Windows 11 Home first on 4a01052 (T-1578); compound terms and licence negation remain T-1350/T-1357; unknown/conflicting claims T-1435. |
| AC-6 | working | E3/E17: «astra linux» shows МойОфис, Р7-Офис, Кибер Бэкап and RuDesktop (≥2 categories) with source/date; Microsoft Office shows МойОфис and Р7-Офис as alternatives with reasons. Selected-SKU certificate binding remains T-1253. |
| AC-7 | working | E2/E3/E17: «Акция» badges appear only with feed oldprice>price>0 and the snapshot date; no competitor-price badge without evidence; selection re-fetches the selected SKU's badges. |
| AC-8 | broken | E2/E3/E17/E18: six mandatory prefixes return products/categories; final warm bench p95=37.991ms, broader evaluator p95=12.620ms (loaded host). Category scope/selection remain T-1600/T-1620. New on 4a01052: a word inside a name gets no suggestion («бэкап», «бекап», «endpoint», «линукс»), and «бэк» is shown as «Исправлена раскладка» RTLS/RAIDIX/Razuna (new DEFECT). |
| AC-9 | missing | E18: full v1/test Hit@1=0.976048, Recall@4=0.976048, intent=0.970414, empty=0.000000, four-card=1.000000 on 4a01052 (E5 before: 0.958084). Naive beaten; current default has no website cache, so superiority is unavailable. Historical restored comparison is also gated by unmapped rows. T-1155/T-1157/T-1595. |
| AC-10 | working | E7: `python -m search.analytics` writes all five F6 sections on the full index, plus the business-agents section. |
| AC-11 | working | E1/E2/E3/E15/E17: scripts/demo.sh serves the page, search, suggestions and the same-query toggle. Default site cache is absent (T-1595). Historical restored-cache toggle evidence remains explicitly historical in E9. |
| AC-12 | missing | docs/pitch.md still says the «сервер» screenshot is missing and website 0/169, though T-1036 merged docs/assets/server-before.png; pitch refresh is T-1157. |
| AC-13 | working | E1/E4/E10: README three commands, scripted verified fetch, dated sources, locked offline install and check; no DB service, frontend build or key. |
| F1 index | working | E17: 12,538 products/136,040 SKUs, 38.261s, peak RSS 1.616GB on 4a01052 (E4 before: 164.656s, 1.593GB). |
| F2 understanding | broken | E17: merged T-1436 now excludes Latin/exact names («антивирус кроме Kaspersky», «антивирус не Kaspersky на 10 пользователей», «офис кроме МойОфис») and resolves «satra linux special edition». Still failing: Windows version (T-1578), disjunctions (T-1579), Cyrillic brand exclusions «не касперский»/«кроме касперского» (T-1558, message #6394), B2B categories (T-1581), replacement intent T-1549, compound terms T-1350/T-1357, and two products joined by «и» (new DEFECT). |
| F3 ranking | broken | E2/E3: products not SKUs, explainable sections, ≥4 cards; but wrong version ranks first, hardware model duplicates fill top 4 (T-1244) and meaningful queries are padded with irrelevant «Популярное». |
| F4 recommendations | broken | E3/E15: sourced complements and alternatives operate. T-1582 is merged and post-merge Office paraphrases no longer offer Project/Visio; caveats render. Recommendation exclusions and selected-source certificate binding remain T-1233/T-1253. Buyer eligibility is still uncovered on 4a01052 (E14/E17 DEFECT). |
| F5 suggestions | broken | E2/E3/E17: groups, prefix/layout/typo and keyboard/mobile flows operate; merged prefix-scoped categories keep «Бэк» off router-only scope. Category selection still loses its scope (T-1620); category coherence T-1600. Words inside product names get no suggestions and «бэк» becomes a false layout correction (new DEFECT). |
| F6 analytics | missing | E5/E7: fresh generated analytics has all five sections; its current website comparison has no observations under the default cache path. The checked-in report is older; final refresh remains T-1155/T-1156. |
| F7 demo | broken | E1/E2/E3/E17: page/API, cards, reasons, stock labels and toggle operate. Selected category still loses scope (T-1620), site default remains unavailable (T-1595). Queries with exclusions now show «Ограничения: excluded_entities: [object Object]» (T-1233 A2 owns readable exclusions). E16 rechecks the later merged wrapping/paste fixes; earlier overflow screenshots remain labelled historical to their checked revisions. |
| F8 evaluation | working | E5: frozen corpus, quality, latency and naive baseline measured through the actual CLI. Missing website cache is reported unavailable; comparisons remain incomplete. |
| F1 lxml.iterparse, full-feed memory <2GB, build <10 minutes | working | E17: 12,538 products/136,040 SKUs, 38.261s, peak RSS 1.616GB on 4a01052 (E4 before: 164.656s, 1.593GB). |
| F1 software group_id and hardware full-URL grouping | working | E1/E4: 4413 software groups and 8125 hardware URL products. |
| F1 optional hardware model families | missing | T-1377 merged `search.families` evidence helper and the agent verifier collapses duplicate families (E8), but ranking and the demo still show one model's configurations (T-1244). |
| F1 software leaf-category name; normalized vendor with raw source retained; category ancestry and software/hardware/service type | working | E1/E4: product names are leaf categories; vendor and ancestry retained. |
| F1 variants: SKU, ordered repeated licence params/units, versions, price, stock, URL | working | E2/E3: cards list every SKU option with parameters, price, stock and own URL. |
| F1 aggregate minimum positive price, availability, feed discount evidence | working | E2/E3: «от»/«цена по запросу» and feed discount evidence shown. |
| F1 `python -m search.build data/feed.xml` → ignored products.json and search.sqlite3 | working | E1/E4. |
| F2 case, ё→е, punctuation, hyphens/spaces, join/split | working | E2/E3: «крипто про», «сканер-вс», «max patrol», padded spaces. «drweb» (merged Dr.Web) is not joined (T-1558). |
| F2 wrong layout, RU↔EN transliteration, morphology | working | E2/E3: «фыекф дштгч», «мдаемон», «анидеск», «астра линукс». |
| F2 typed directed alias/slang/former_name/successor/alternative/compatible_with/complements with source/date/checker | working | E2/E3: understanding box cites source, date and checker. |
| F2 former names retain historical identity; successors distinct; exact ahead of typo | working | E2/E3: «мтс»/Webinar and exact names ahead of typo candidates. |
| F2 thresholded fuzzy dictionary candidates over names/vendors/aliases | broken | E3: the novel one-letter brand spelling 'kasperski' finds no relevant product (T-1558). Fuzzy mechanisms operate on the mandatory cases but miss this case. |
| F2 explicit longer edition/version/product identity and family scope exclude incidental mentions | broken | E17/E21: «satra linux special edition» puts Astra Linux Special Edition first and, after T-1462, «макс патрол epp» puts MaxPatrol Endpoint Protection Platform first. «windows 10 pro» still ranks Windows 11 Home first (T-1578). |
| F2 product, vendor, hardware/software category and task intents from source type/tree | broken | E3/E17: «антивирус кроме Kaspersky» now excludes the vendor, but 'антивирус, не касперский' and «антивирус кроме касперского и dr.web» exclude nothing (T-1558); «маршрутизатор»/«роутер mikrotik» get router intent; 'сервер с двумя процессорами' has hardware intent but software padding (T-1559). 'схд' and 'laptop' are not category intents. Broader B2B vocabulary is T-1581. |
| F2 hard version/year/term/users/devices/OS/new/renewal extracted before fuzzy | broken | E3/E17: «dr.web на 1 год 5 устройств» still loses the vendor once a term is added (T-1558); Windows version dropped; compound terms T-1350. |
| F2 optional JSON-schema LLM, pluggable provider/env, timeout/rules fallback | missing | E8/E10/E20: parse/provider/fallback, loop and the T-1458 page work as merged code; the preview falls back to rules without a key. The actual demo exposes no agent route until T-1638 mounts it. |
| F3 exact entities + weighted BM25 name>vendor>alias>category>description + fuzzy candidates | working | E3: exact/alias/typo/full-text sections and score components visible. |
| F3 explainable exact>alias>typo>FTS>optional semantic score; intent, constraints, stock and known price components | broken | E2/E3: score components and reasons are visible; Windows version selection T-1578 and raw English constraint keys T-1583 remain wrong. |
| F3 deduplicated products, variants within card, matching selected SKU and price “от”/unknown | working | E2/E3/E21: one card per product; selected SKU changes price, URL and claims. T-1515 merged a base-SKU preference, but defaults for KSOS (Cross-grade), Сканер-ВС (upgrade) and TeamViewer (ServiceCamp) are still not base licences (DEFECT). |
| F3 ≥4 distinct real products for every nonempty query; exact/alternative/compatible/popular sections and reason per card | broken | E2/E3: at least four distinct keys always; model duplicates T-1244, disjunctions T-1579 and replacement-intent mislabelling T-1549 prevent honest family diversity/relevance. |
| F4 certified compatibility only from certificate/matrix; no “frequently bought” without order data | working | E3: compatibility labelled «может понадобиться» with sources; no «часто покупают». |
| F4 five templates with reasons: OS/office/AV/backup, CSP/token, remote access, backup/storage, scanner/endpoint | working | E3/E8: templates appear with reasons in results and in bundle kits. |
| F4 Office→МойОфис/Р7; Windows→Astra/РЕД/Альт; TeamViewer/AnyDesk→RuDesktop/RMS; FineReader→ContentReader with suitability caveats | working | E3: all four alternatives observed (FineReader absent → ContentReader). |
| F4 unavailable-product same-business-category alternatives and Astra ≥3/≥2 categories with reason/source/date | working | E3/E15: Astra has sourced cross-category complements; post-merge Office paraphrases offer functional suites with suitability caveats (T-1582 merged). Buyer eligibility and source-SKU proof are separate broken obligations. |
| F4 “Акция” only oldprice>price>0 or dated active specials evidence; expired hidden | working | E2/E3: only feed discounts with date; hidden on unavailable SKUs. |
| F4 ≤6 dated URL/store price observations, same article/term/devices and comparable conditions; ≤24h freshness | working | E2/E3: no comparison badge without complete fresh evidence (none present). |
| F4 hide incomplete/stale comparisons; named-store dated N-ruble saving, no market-wide cheapest claim | working | E2/E3: no unsupported comparison or «cheapest» claim. |
| F5 GET /suggest from first character; prefix/layout/typo; query/category/product groups with price/image | broken | E2/E3/E13/E17: groups render from the first letter, with prices and offline image placeholders. Category choice becomes a label-only unscoped search (T-1620). «бэкап», «endpoint», «линукс» show no list though Кибер Бэкап, Kaspersky Endpoint Security and Astra Linux exist; «бэк» lists RTLS/RAIDIX/Razuna as «Исправлена раскладка» (new DEFECT; defects-01…04). |
| F5 in-process full-index p95 <50ms | working | E18 on 4a01052: warm bench suggest p95=37.991ms, broader evaluator p95=12.620ms, HTTP route p95=24.997ms; all under 50ms on a host at load average 20–31. Earlier E5 evaluator p95 was 52.163ms. Imports/loading/first call excluded; T-1564 still owns a category-suggestion measurement. |
| F6.1 computation: SKU explosion, unknown/zero prices, truncation, duplicates, misleading branches | working | E7: section 1 on the full index. |
| F6.2 phenomenon and intent distribution | working | E7: section 2. |
| F6.3 naive/site/ours before-after by phenomenon and ten characteristic failures | broken | E5/E7/E18: current default eval reports naive/ours and failures, but discovers no website cache. Historical restored-cache comparison exists in T-1587. Committed adapter is not wired into CLI/API defaults (T-1595/T-1155/T-1156). |
| F6.4 missing aliases/descriptions/categories and naturally unfindable products | working | E7: section 4. |
| F6.5 computation: 500 searches/day, 40% failures, 5–10% conversion, feed basket proxy and model caveats | working | E18: scenario assumptions, feed-derived basket proxy and caveats render with readable numbers after T-1615 (40,0%; 5,0% … 10,0%; 404 347 ₽; «2,50 … 5» orders/day). |
| F6 all five sections rendered into reports/analytics.html | working | E7/E18: generated to the audit folder on 4a01052; section 1 advice and some labels remain English and website rows show raw «None» (new low DEFECT); the published reports/analytics.html is the pinned older render without the business section (T-1156). |
| F7 one unbuilt page with search, live suggestions, ≥4 sectioned cards, badges, reasons and upsell | working | E2/E3/E16/E17: all components render; the final walk's 145 screens have no page exception or horizontal overflow, and paste keeps «HEAD…tail» at 1000 characters with a notice. T-1621 now wraps accepted long tokens on desktop/mobile; T-1575 preserves surrounding text on paste. Remaining result-family and scope failures are recorded separately in F3/F5. |
| F7 same-query cached site/our-search toggle | broken | E2/E3: default launch reports unavailable_missing. E9 validates the committed adapter separately; the restored-cache toggle belongs to historical T-1587, not this launch. Current API wiring remains T-1595. |
| F7 demo launches, prints actual address and scenario, forwards host/port, smoke exits once | working | E1/E2/E13: after T-1539 it prints the 15-query scenario table from docs/pitch.md. The landing shows the absolute index path (T-1291). |
| F8 ≥400 query/target key-or-category/intent/phenomenon/dev-test/rationale rows | working | E5: frozen 635-query corpus. |
| F8 all ten organiser, “18 stress”, names/brands, deterministic typo/layout/translit, slang/rename, category/task/no-answer coverage | working | E5. |
| F8 hash/family split, test frozen before tuning, sourced general aliases | working | E5: freeze verified. |
| F8 pure Hit@1, Recall@4, nDCG@10, MRR, empty/≥4 rates, intent, p95 and phenomenon grouping calculations | working | E5. |
| F8 strict retrieval quality before fallback padding | working | E5: relevant:false padding excluded. |
| F8 actual integrated search/suggest p95, relevance, cardinality/intent and phenomenon report | working | E5/E6. |
| F8 naive substring baseline; ≥100 cached frozen-test website responses mapped conservatively by name | broken | E5/E9: current default evaluation sees zero website observations; the committed 155-response adapter works separately. Historical restored-cache evaluation has 24 unmapped rows. No complete-mapping superiority claim (T-1155/T-1595). |
| F8 eval CLI prints table/writes reports/metrics.md; README generated numbers equal report under test | working | E5: CLI writes Markdown/JSON; README block matches the pinned report it cites. |
| §0 semantic hardware intent and slang/typos, useful upsell/promo/alternatives, ≥4 products | broken | E2/E3: core flows work, but four-family diversity, versions, constrained relevance and selected category scope fail as recorded above. |
| §0 pitch evidence: live suggestions/cards/reasons, before-after against site/substring, five-section analytics/effect model | missing | E2/E3/E5/E7: live flow and fresh reports exist; website comparison remains gated and published pitch is older (T-1157). |
| §1.1 genuine dated feed, scripted fetch, ignored raw/index/cache; committed fixture ≤5MB | working | E1/E4. |
| §1.2 ten organiser targets by product_key, Cyberprotect/category scope and МТС vendor; real selected SKU URL | working | E2/E3. |
| §1.3 robots, ≥2s shared request interval, dated cache, atomic queued captcha/429 stop, no login/captcha bypass | working | E12: T-1036 records the shared 2 s limiter, no login or captcha bypass, and person #3210's authorization despite robots disallow. |
| §1.3 cached snapshot provenance remains verifiable before replay | working | E9: merged adapter validates committed source snippets and their hashes offline. Complete archive restoration/replay was verified in historical T-1587, not rerun here. |
| §1.3 genuine site responses/manual fallback and dated public vendor/compatibility/register sources | working | E9/E12: 155 genuine dated captures and the server screenshot are committed; knowledge sources dated. |
| §4 Python≥3.12, uv/ruff/pytest; lxml/FastAPI/uvicorn/rapidfuzz/pymorphy3/PyYAML; SQLite, no DB service/Docker | working | E1/E10. |
| §4 source, scripts, knowledge/data/tests layout; network-free offline check | working | E10. |
| §4 deterministic fixture includes all mandatory organiser SKUs, server/laptop/storage scopes, AC-3 and root strata | working | E2: fixture answers all organiser and AC-3 queries. It has no switches («коммутатор» pads with software), which SPEC does not require. |
| §4 optional LLM enrichment cached in knowledge with llm/date/human review | missing | Not present: knowledge/agent_replay now holds T-1545's parse-prompt replays (parse_dev baseline/r1–r3), not LLM catalogue enrichment. |
| §4 optional downloaded-at-build embeddings, no model/network in tests, use only if dev/test improves | missing | Optional; not present. |
| §5 27.11 schema/tool API/replay provider/B2B set/SPEC; 28.11 parse, tool loop, verifier, trace UI; 29.11 bundles, profiles, «Опишите задачу»; 30.11 business agents, economics, full eval, site snapshots; 01.12 freeze and pitch with agent trace | missing | E8/E10/E16/E20: parser, loop, verifier, bundles, profiles, business agents, the trace/task/profile page (T-1458) and the replay CLI (T-1468) are merged; the page is not mounted (T-1638), agent eval is T-1459 and pitch recordings T-1647. Complete delivery is not claimed. |
| §5 freeze 2026-12-01 18:00 UTC; pitch 2026-12-02 | working | SPEC §5 unchanged; delivery not declared. |
| §6 seven Q&A questions: logs, orders/carts, competitor permission, LLM/keys, weights/demo format, target validation, catalogue completeness | working | Questions retained; answers curated in docs/organizer-answers-20261126.md. |
| §7 frozen evaluation/baselines before tuning; each improvement measured dev/test; README numbers only from generated report | missing | E5: frozen queries preserved and README matches its pinned report. New measurements and partial website mapping still need final report refresh; agent comparison remains T-1459. |
| §7 per-result reason and per-relation/badge source/date, honest exact/alternative/compatible/popular sections | broken | E2/E3/E17: reasons and sources render; disjunction T-1579, replacement intent T-1549, raw card labels T-1583 and the «excluded_entities: [object Object]» understanding line (T-1233) remain open. |
| §7 readable Python, rule tests, YAML knowledge; no invented popularity/stock/promos | working | E2/E3: «Популярное» says no sales data exists; profiles labelled synthetic (E8). |
| §7 obey robots, no login/captcha bypass, minimal dated snapshots | working | E12: robots disallow overridden only by recorded person authorization; no bypass. |
| §0 four distinct families; correct edition/platform and compatible upsell | broken | E2/E3: served hardware duplicates and ignored Windows version persist (T-1244/T-1578). T-1625 merged the verifier's unknown-platform rule as a library; it is not served (T-1458). Selected-SKU proof remains T-1397/T-1253. |
| §0 B2B/software buyer; six judging criteria and operating economics | working | SPEC/pitch keep the framing; telemetry and cost helpers exist (E8). |
| §1.3 supplied feed commercial snapshot sufficient, source/date kept; no live-market claim | working | E2/E3: snapshot date 2026-11-25 shown with badges. |
| §1.3 optional explicitly synthetic category/segment/procurement context | working | E2/E3/E17: context=smallwindowsbusiness/linuxprocurement/manageddevices reorders the same query and is labelled synthetic. Explicit query constraints override preferences; empty/unknown IDs return 404. Page selector remains T-1598; profile unification T-1586. |
| F2 novel compound queries, typos, transliteration and negation robustness | broken | E2/E3/E17: disjunction and spellings still fail (T-1579/T-1558); Latin-name negation now works (T-1436 merged). New on 4a01052: «astra linux и мойофис» returns only padding, «Kaspersky Endpoint Security и Microsoft Office Word 2019» drops Kaspersky, «антивирус и офис для 10 пользователей» drops office (new DEFECT); bare «кроме» returns chairs/shredders marked relevant by full text (new low DEFECT). Own inputs include 'резервное копирование без облака' (T-1581), 'сервер с двумя процессорами' (hardware intent padded with software, T-1559), and a seven-user company office request with an academic-only licence first (new uncovered DEFECT; E14). |
| F3 appropriate priced/available SKU before unpriced/unavailable, without overriding hard relevance | broken | E2/E3/E21: price/stock preferred among matches, but hard version relevance is overridden for Windows (T-1578), and the cheapest priced SKU wins even when it is a cross-grade or upgrade (KSOS 991,8 ₽ Cross-grade, Сканер-ВС 3 795 ₽ upgrade; DEFECT). |
| F4 programmatic selected-SKU version/edition/OS/term/seats/new-renewal proof; unknown caveated | broken | E2/E3/E17: per-SKU claims shown and unknown caveated, but in raw English keys (T-1583); conflicting/unknown claims T-1435/1253. OS «match» claims checked on 4a01052 cite the SKU description (AstraLinux, Apple Mac OS). Buyer type («Академическая», «Для дома»/«Физлицо») is never checked (DEFECT). |
| F6 real demo events separate from synthetic evaluation queries | missing | E7: the business agents read a JSONL log, but the API records no events (T-1221); this audit used mock-labelled events. |
| §4 required offline canonical ruff and pytest check passes before submission | working | E10/E19. |
| Auxiliary product licence evidence HTML remains readable on a narrow screen | working | Historical T-1522 inspector evidence: qa/2026-11-27-1025/inspector-observations.json. No inspector code changed since that observation; this is not a fresh screenshot claim. |
| AC-14 | working | E18: full v1/test Hit@1=0.976048, Recall@4=0.976048 on 4a01052 (E5 before: 0.958084). |
| AC-15 | broken | E18: challenge intent=0.885714 on 4a01052 (E5 before: 0.857143); target 0.90. Existing improvement task T-1626. |
| AC-16 | missing | data/eval/agent_b2b has 60 free B2B queries with dev/test; agent-versus-rules and zero-unsuitable measurement is T-1459. |
| AC-17 | broken | E18 on 4a01052, host load average 20–31: warm bench rules search p95=1561.796ms, broader evaluator=2086.654ms, HTTP=2562.560ms (E6 before: 882.432/5116.586/3769.597ms). T-1603 GC settling is merged. Served agent path remains unavailable (/agent 404 on e1a6b24, T-1638); the E20 preview's rules-fallback agent p95 was 4058.5ms over 11 requests; agent measurement is T-1459. |
| AC-18 | broken | E17/E21: «satra linux special edition» → Astra Linux Special Edition first; «макс патрол epp» → MaxPatrol Endpoint Protection Platform first (T-1462 merged); «антивирус кроме Kaspersky» → no Kaspersky product in the top 4; «Microsoft Office 2019» found; «AnyDesk» first and, after T-1515, its base «лицензия на 1 год, Solo» SKU is selected. Still failing on the served page: «сервер» repeats one INFERIT RS108 model (T-1244). |
| AC-19 | missing | E17/E20: /agent is 404 through scripts/demo.sh on e1a6b24, so no trace/economics, task mode, bundles or profile switcher is served. T-1458 merged the page; the QA preview (E20) shows all of them working without a key. Mounting is T-1638; profile unification T-1586/T-1598. |
| F9 scheme and module table in docs/agent-architecture.md | working | E12. |
| F9.1 parse agent: strict JSON schema, ~3s timeout, normalized-query cache, complete task record | missing | E8/E10/E20: library schema/cache/fallback behavior is exercised and the preview trace shows the complete task record («Что понял»), but the served product has no agent route (T-1638). |
| F9.2 rules fast path skips the LLM when confident; no key, timeout or error leaves rules only | working | E8: confident products take the fast path; no key, timeout, error and invalid output fall back to rules; the demo works without a key. |
| F9.3 tool loop of at most 3 rounds over search_catalog/get_product/select_sku/find_analogs/cross_sell; strategy by intent | missing | E16/E20: T-1457 loop and T-1458 page are merged; the preview trace lists search_catalog/verify calls with timings. The demo still does not register /agent (T-1638). |
| F9.4 verifier: zero unsuitable in top4, 4 distinct families with at most 2 exact, no irrelevant padding for meaningful queries | missing | E8/E10/E17: verifier library (now with T-1625's unproven-platform rule) and historical edge probes exist, but no verification flow is served; /agent is 404 on e1a6b24 (T-1638). In the E20 preview «сервер» shows two RS108 + RS110 + DEPO (no single-model padding), nonsense returns 0 families, but a commercial office request still leads with «для дома и учёбы» (eligibility DEFECT). Version/platform proof remains with T-1578/T-1397. |
| F9.5 upsell agent: task bundles with «почему вместе» and promo badges | missing | E8/E10/E20: sourced bundle library, optional-role negation and T-1640 kit vetoes are merged; the preview renders «Готовый комплект» (Astra Linux, КриптоПро CSP 5.0, RuDesktop) with «почему вместе». Not served until T-1638. |
| F9.6 «Опишите задачу» mode with at most 2 clarifying questions | missing | E8/E20: the preview's «Опишите задачу» asks at most two questions (OS and users for «Нужна защита для офиса», budget for «офис на 10 человек на линуксе») with answer options and «Продолжить без уточнений». Not served until T-1638; «защита для офиса» is read as office suites (T-1641), fallback intents T-1580. |
| F9.7 synthetic B2B profiles, profile switcher, different results per profile | missing | E2/E3/E8/E20: API procurement profiles work on /search; the preview's selector (Госсектор / Малый бизнес / Крупная компания, labelled synthetic) gives four different «антивирус» line-ups. Not served until T-1638; profile unification T-1586/T-1598. |
| F9.8 business agents on the analytics page | working | E7: generated analytics and standalone report show all four business roles from explicitly mock events; no customer demand claim. T-1509 input diagnostics and T-1584 money formatting merged. Route helper is merged but /agent/business is still 404 in the actual demo (T-1638); in the E20 preview without an event log it is an English 503 page (T-1660), default log T-1613. E18: T-1585/T-1615 merged; content-manager now proposes name aliases only («р7 офис год» → «р7офис») with readable percentages. Cells show raw «None» and statuses/notes stay English (new low DEFECT). |
| F9.9 agent trace and economics shown in the interface | missing | E20: the preview shows «Как думал агент» (fast path, rounds, LLM calls, tokens, cost, cache, latency, tools, rejections) and «Экономика этого демо»; served /agent is 404 until T-1638. |
| F9.10 pluggable OpenAI-compatible provider via SEARCH_LLM_*, record/replay in knowledge/agent_replay, fake | working | E8: none/replay/openai modes and errors; replay without recordings falls back; fake works. E20: T-1545 committed parse replays; the T-1468 replay CLI reports missing pitch recordings clearly (recording is T-1647). |
| F9.11 audits not prioritised; F1–F8 and AC-1…AC-13 retained | working | SPEC keeps F1–F8 and AC-1…AC-13; this contract-mandated check creates no task. |

## Merged interactions and defect deduplication

- T-1217 integrates the older procurement-context engine with `/search?context=…`.
  It works with synthetic notices and explicit-query override, but remains separate
  from agent gov/smb/enterprise profiles; no page selector (T-1586/T-1598).
- T-1577 supplies an offline adapter over the committed genuine site snippets.
  Actual default site mode still reads data/baseline; T-1595 owns API wiring.
- T-1510 supplies a composable business router; the demo does not register it.
  Reports work as generated files; route/event integration remains T-1458/T-1613.
- T-1563 improves loading and T-1576 changes filtered catalogue tools. The page
  still serves the rules engine; GC performance is separately owned by T-1603.
- T-1565 adjusts suggestion precedence; clicking a category still loses its scope
  (T-1620). The later T-1621/T-1575 merge fixes wrapping and paste; E16 rechecks it.
- T-1589 shows one stock status for the selected SKU; T-1584 improves money text.
  Broader precision and exact selected-price display remain T-1615/T-1614.
- T-1588 excludes optional bundle roles the buyer already owns or does not want.
  This remains library behavior until T-1457/T-1458 expose the agent flow.
- Final merge 5788f9c includes T-1582 Office-suite alternative filtering, T-1419
  exact ordinary suggestion prices, T-1420 decimal savings, and T-1602 bounded
  warmed catalogue tests. E15 rechecks changed served flows; E10 validates all tests.
- Retry merge 7f5f435 adds T-1457's loop library and T-1621/T-1575 wrapping/paste
  changes. E16 rechecks those changes after the timeout-only hub refusal.
- Final merge 4a01052 adds T-1436's stacked identity/negation fixes, T-1603 GC
  settling, T-1615 analytics precision, T-1625 verifier platform rule, T-1585
  alias-only proposals and test/doc tasks T-1604/T-1633/T-1639. E17/E18 re-walk
  every screen and regenerate every report on it. T-1436's parsed exclusions
  surface through the old app.js constraint renderer as «excluded_entities:
  [object Object]» on more queries than before (T-1233 A2 owns readable exclusions).
  No merged feature duplicates another; the two profile systems remain T-1586.
- Newest merge e1a6b24 adds T-1458's /agent page and router, T-1468's replay CLI,
  T-1545 parse prompt replays, T-1640 kit vetoes and T-1646 Astra/Linux platform
  listings. Nothing mounts the router, so the main page's «Агентский подбор» link
  still opens a 404 (T-1638). The agent page has its own profile selector while
  /search keeps the procurement contexts: two profile systems, owned by T-1586.
- Last merge f92f109 adds T-1462's understand.py fixes; E21 shows it changes only
  «макс патрол epp» among the walked queries and leaves every DEFECT reproducible.
- Last merge ec8a5a7 adds T-1515's base-SKU preference in rank.py. E21 shows it
  fixes AnyDesk's default SKU but leaves KSOS on a Cross-grade, Сканер-ВС on an
  upgrade and TeamViewer on an add-on licence (new DEFECT; no open owner now).

Open-task coverage: version T-1578; disjunction T-1579; category vocabulary
T-1581; spellings and Cyrillic brand exclusions T-1558; replacements T-1549;
hardware model families T-1244/T-1617/T-1618 and vendor hardware T-1559; AnyDesk
suffix qualifiers T-1655; licence evidence T-1350/T-1357/T-1397/T-1408/T-1415/T-1417/T-1434/T-1435;
exclusions in upsell and readable UI T-1233 and source binding T-1253; raw card
labels T-1583; event logging T-1221; baseline T-1595/T-1398; catalogue label
T-1291; suggestions T-1564/T-1600; category selection T-1620;
challenge intent T-1626; Office
year alternatives T-1237; final reports/pitch T-1155/T-1156/T-1157; agent router
mounting T-1638, evaluation T-1459, pitch recordings T-1647, business page wording
T-1660, «защита для офиса» T-1641, fallback intents T-1580.

These remain recorded as broken/missing where appropriate, but are excluded from
new DEFECT lines because they already have open owners. The DEFECT lines below
have no open owner on the [a4 board](qa/2026-11-27-1326/task-board-a4.txt).

DEFECT: Business requests rank licences for another buyer type as suitable. Start
the documented demo, search «офис для коммерческой организации на 7 пользователей»
or «офис для ООО на 7 пользователей»; card 1 is group:222293 «Р7-Офис» для высших
образовательных учреждений, selected SKU 267744, relevant:true, source parameter
«Тип организации: Академическая»; the legal-entity family is card 2. Also «р7
офис» and «офис на 10 человек на линуксе». «нужен антивирус для 10 компьютеров
на Astra» puts Kaspersky Premium + Who Calls first («Пользователь: Физлицо»,
«Тип организации: Для дома»). The merged agent page (E20 preview) puts «Microsoft
Office 2024 для дома и учёбы» first for the commercial request. Buyer eligibility
is neither parsed nor checked (E14, E17 final-probes.json, defects-08/09, preview-agent-05).

DEFECT: Organiser queries still default to a cross-grade or upgrade SKU after T-1515.
Start the documented demo and search «kaspersky small office security»: the card
selects SKU 503646 «…Cross-grade на лицензию…» at 991,8 ₽. Search «сканер-вс»: it
selects SKU 487069 «Обновление до 7-й версии…» at 3 795 ₽, although available base
SKU 486957 «Основная лицензия Enterprise на 1 год … на 256 IP активов» exists. Search
«teamviewer»: it selects SKU 272983 «лицензия ServiceCamp» instead of 272986
«(лицензия), Business». AnyDesk is fixed (E21 regress-t1515-02/07, final-009).

DEFECT: Suggestions miss words inside product names and invent a layout fix.
Type «бэкап», «бекап», «endpoint» or «линукс» in the search box: no suggestion list
appears, although Кибер Бэкап, Kaspersky Endpoint Security and Astra Linux exist
(«кибер бэк», «linux» do suggest them). Type «бэк»: the list shows RTLS, RAIDIX,
Razuna, ruSBSS, Rodstar, REFRIVOL labelled «Исправлена раскладка» (E17,
defects-01…04, final-probes.json suggestions).

DEFECT: Two products joined by «и» lose one or both. Search «astra linux и мойофис»:
intent «не определено», only «Популярное» padding (Отдел Кадров Плюс…). Search
«Kaspersky Endpoint Security и Microsoft Office Word 2019»: only Microsoft Office
cards, no Kaspersky. Search «антивирус и офис для 10 пользователей»: only
antivirus cards (E17 defects-05…07). T-1579 covers only «или»/«or»/«/».

DEFECT: Analytics and business reports show raw «None» and English text. Run
`python -m search.analytics --index data/index --events <mock events>` and open
the HTML: the website rows of the comparison table show «None», section 1 advice
is English («Show price on request; review completeness with supplier.»), and
the content-manager tables show cluster «None», status «proposal, needs human
check» and English product-manager notes (E18 final-report-12).

DEFECT: The merged agent page's status uses wrong Russian plurals and calls an empty
result ready. It shows once T-1638 mounts the router; reproduce now with
`docs/qa/2026-11-27-1326/preview_agent.py`. Search «антивирус кроме Kaspersky»:
status «Подборка готова: 4 семейств.» (should be «4 семейства»). Search
«qwertyzxcv»: «Подборка готова: 0 семейств.» with an empty «Подборка» section
and no hint to rephrase (E20 preview-agent-03/06).

DEFECT: A bare function word returns irrelevant products marked relevant. Search
«кроме»: cards are a Xerox MFP, Бюрократ chairs and a Fellowes shredder in
«По тексту», relevant:true, instead of honest no-answer padding (E17 defects-10).
