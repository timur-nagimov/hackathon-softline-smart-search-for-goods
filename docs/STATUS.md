# Requirement evidence ledger

Demo check **T-1587**, 2026-11-27. Started from clean main **d1918db** using the
documented install/build/demo commands. Merged origin/main **7a6cdfc** as **b196ff8**
before final validation. That merge adds independent edition/capacity helpers and
tests; it changes no served API, page, retrieval, suggestion or recommendation code.
Normative scope is [SPEC §§0–7](../SPEC.md); appended research is reference material.

**working** means observed within the stated scope; **broken** means behavior
contradicts a requirement; **missing** means unavailable through the product,
including merged libraries that are not served yet and explicitly optional omissions.
Inventory: **114 rows; 65 working, 28 broken,
21 missing**. This is not a complete-delivery or website-superiority claim.
No product fix, test addition, skipped test, weakened assertion or shared wiring was made.

## Evidence

| ID | Observation and reproducible artifact |
| --- | --- |
| E1 | [Install](qa/2026-11-27-1215/install.log), [fixture build](qa/2026-11-27-1215/build-fixture.log) 348 products/2263 SKUs, [fixture smoke](qa/2026-11-27-1215/smoke.log), [full smoke](qa/2026-11-27-1215/smoke-full.log), [install after merge](qa/2026-11-27-1215/install-after-merge.log): completed successfully. |
| E2 | [Real fixture walk](qa/2026-11-27-1215/fixture-observations.json): 116 screenshots, 90 flow records, 11 suggestion prefixes, all ten official queries, AC-2/3/5/18 cases, fresh task/constraint inputs, empty/whitespace/symbol/script/SQL/emoji/overlong input, keyboard, licence selection, same-query toggle, mobile, transport failure/recovery and 22 HTTP edges. No page errors; one accepted long-token overflow. Child reaped, port refused. |
| E3 | [Real full-catalogue walk](qa/2026-11-27-1215/full-observations.json): 118 screenshots and 92 flows plus [12 additional HTTP probes](qa/2026-11-27-1215/full-probes.json). All ten official first targets correct; Cyberprotect top four all category 1033 and МТС products first. No page errors. Long-token desktop/mobile overflow; child reaped and port refused. Both walks launch actual scripts/demo.sh, with external images blocked. |
| E4 | [Scripted fetch](qa/2026-11-27-1215/fetch.log), [independent SHA verification](qa/2026-11-27-1215/feed-verification.json), [full build](qa/2026-11-27-1215/build-full.log): ordinary consumer-owned feed, SHA 27eaec9e… equals docs/data-handoff.md; 12538 products/136040 SKUs, 75.628 s, peak RSS 1.596 GB. Products JSON also passes the independent f59dc02c… hash used by the genuine-site projection (E9). Raw/index data remain ignored. |
| E5 | [Current full evaluation](qa/2026-11-27-1215/full-metrics.md) ([JSON](qa/2026-11-27-1215/full-metrics.json), [CLI](qa/2026-11-27-1215/eval-full.log)): v1/test Hit@1 0.958084, Recall@4 0.958084, intent 0.946746; challenge intent 0.857143. After explicit archive restoration the evaluator recursively discovers 155/169 website records (541/565 mapped rows); its complete-mapping gate still blocks superiority. The README path does not restore these inputs. README/report refresh is T-1155/1157. |
| E6 | [Current warmed full benchmark](qa/2026-11-27-1215/full-bench.json): suggestion p95 14.648 ms / 240 calls; rules search p95 2136.496 ms / 280 calls. The broader evaluator records engine-suggest p95 51.565 ms and HTTP-search p95 2898.927 ms. Cold imports/loading/first calls are excluded by search.bench. Shared host under heavy concurrent load; [resource observations](qa/2026-11-27-1215/resource-observations.jsonl), no isolated-capacity claim. |
| E7 | [Report CLI commands](qa/2026-11-27-1215/reports.sh), [results](qa/2026-11-27-1215/reports.log): [five-section analytics](qa/2026-11-27-1215/analytics-full.html), [with 12 mock audit events](qa/2026-11-27-1215/analytics-full-events.html), [missing-events input](qa/2026-11-27-1215/analytics-missing-events.html), bad index and standalone [business report](qa/2026-11-27-1215/business/business_agents.html). [Report browser observations](qa/2026-11-27-1215/report-observations.json) and report-*.jpg cover every report section and mobile view. Mock audit events are not customer demand. |
| E8 | [Fresh fixture agent-library probes](qa/2026-11-27-1215/fixture-agent-modules.json): rules/none/replay/fake provider modes, timeout/error/schema fallbacks, tools, clarification, bundles, synthetic profiles and telemetry. Library tests are also covered by E10. Historical full-library edge/verifier observations from [T-1522](qa/2026-11-27-1025/agent-edges.json) / [verifier](qa/2026-11-27-1025/agent-verify.json) remain scoped historical evidence; no fresh full-library measurement is claimed. /agent is still 404. |
| E9 | [Offline genuine restore/finalization](qa/2026-11-27-1215/site-restore.log): 823 hash-verified archive paths, all 155 full response/parser matches, independently pinned full catalogue. Final manifests written only under [this audit](qa/2026-11-27-1215/site-evidence/site_results_manifest.json), not shared evidence. [Actual site-toggle walk](qa/2026-11-27-1215/site-observations.json): eight screenshots, saved Astra/антивирь/MaxPatrol ranking and smart search switch both work with SEARCH_BASELINE_DIR set; сервер remains unavailable. Child reaped, port refused. The evaluator recursively discovers the historical imported/manual_import cache in the restored archive; E9 serves the separately finalized authorized cache. No new acquisition or live LLM calls. |
| E10 | [Final unfiltered check after merging main](qa/2026-11-27-1215/check-final.log): Ruff and 8046 passed, 3 warnings in 569.15s (0:09:29), exit0. Earlier [unfiltered check](qa/2026-11-27-1215/check.log) passed 7515 tests in 458.20 s; [focused integration check](qa/2026-11-27-1215/check-after-merge.log) passed 1028 in 26.12 s. Focused file list is in the audit README. Latest standing rule #6205 required and received the final unfiltered run. |
| E11 | [Merged history](qa/2026-11-27-1215/merged-history.txt), [starting task board](qa/2026-11-27-1215/task-board.txt), [final deduplication board](qa/2026-11-27-1215/task-board-final.txt). Existing owners are excluded from submission DEFECT lines. |
| E12 | Static review of SPEC, docs/architecture.md, docs/agent-architecture.md, agent modules, web/app.js and route registration. Planned F9 user flows are missing from the served page/API, rather than inferred working from library presence. |
| E13 | New integration evidence: [category membership and request](qa/2026-11-27-1215/category-scope.json), [selection screenshot](qa/2026-11-27-1215/full-109-category-home-antivirus-result.jpg); accepted 256-character token [desktop](qa/2026-11-27-1215/full-110-long-token-desktop.jpg) / [mobile](qa/2026-11-27-1215/full-111-long-token-mobile.jpg) overflow ([measured geometry](qa/2026-11-27-1215/layout-overflow.json)). The auxiliary inspector remains unchanged from its [historical narrow-screen check](qa/2026-11-27-1025/inspector-observations.json); it is not a new screenshot flow. |

The audit [README](qa/2026-11-27-1215/README.md) explains interrupted attempts, completed
retries and commands. Interrupted probes are retained as failed/incomplete evidence only.
[Artifact verification](qa/2026-11-27-1215/artifact-verification.json) checks screenshot
hashes, ledger coverage and completed child-server cleanup.

## Every normative requirement

| Requirement | Status | Current evidence / limit |
| --- | --- | --- |
| AC-1 | working | E2/E3: all ten organiser queries put the expected product first on fixture and full; «кибер бэкап» top 4 are the four 1033 Киберпротект groups; «мтс» shows the three МТС Линк products first. |
| AC-2 | working | E2/E3: «сервер», «серверы», «купить сервер» top 4 are complete INFERIT servers; «ПО для сервера», «windows server», «серверная лицензия», «альт сервер» return software. Family diversity is AC-4. |
| AC-3 | working | E2/E3: all fourteen forms put the expected product in the top 4 with a named mechanism (alias/layout/translit/typo). Other brand spellings fail («drweb», «др веб», «kasperski»: T-1558). |
| AC-4 | broken | E2/E3: every nonempty query returns ≥4 distinct keys with section and reason; nonsense gets «Популярное». But «сервер» top 4 is four INFERIT RS108 configurations and «ноутбук» two ASUS B1503CVA + two Lenovo Thinkbook (T-1244). |
| AC-5 | broken | E2/E3: CSP 5.0 stays above 4.0 and SKU terms/devices are checked, but Windows 10 Pro still ranks Windows 11 first (T-1578); compound terms and licence negation remain T-1350/T-1357; unknown/conflicting claims T-1435. |
| AC-6 | working | E3: «astra linux» shows МойОфис, Р7-Офис, Кибер Бэкап and RuDesktop (≥2 categories) with source/date; Microsoft Office shows МойОфис and Р7-Офис as alternatives with reasons. Selected-SKU certificate binding remains T-1253. |
| AC-7 | working | E2/E3: «Акция» badges appear only with feed oldprice>price>0 and the snapshot date; no competitor-price badge without evidence; selection re-fetches the selected SKU's badges. |
| AC-8 | broken | E2/E3/E6: all six required prefixes give product/category suggestions with prices; named-workload p95 14.648 ms, broader evaluator p95 51.565 ms. Category selection loses its scope (E13); suggestion ordering/scope/latency are T-1565/T-1600/T-1564. |
| AC-9 | missing | E5: current v1/test Hit@1=0.958084, Recall@4=0.958084, intent=0.946746, empty rate 0 and four-card rate 1.0; naive beaten. After archive restoration, 155 website responses are observed, but comparison is blocked by 24 unmapped rows; published report/README refresh T-1155/T-1157. |
| AC-10 | working | E7: `python -m search.analytics` writes all five F6 sections on the full index, plus the business-agents section. |
| AC-11 | working | E1/E2/E3: scripts/demo.sh serves /, /search, /suggest and the site/our-search toggle. The README path still has no site captures (T-1577/T-1595); the restored-cache path works (E9). |
| AC-12 | missing | docs/pitch.md still says the «сервер» screenshot is missing and website 0/169, though T-1036 merged docs/assets/server-before.png; pitch refresh is T-1157. |
| AC-13 | working | E1/E4/E10: README three commands, scripted verified fetch, dated sources, locked offline install and check; no DB service, frontend build or key. |
| F1 index | working | E1/E4: fixture 348/2263 and full 12538/136040; full build 75.628 s, peakRSS 1.596 GB. Grouping, source params, ancestry and SKU URLs retained. |
| F2 understanding | broken | E3: Windows version (T-1578), disjunctions (T-1579), and B2B categories (T-1581) still fail; identity/negation integration T-1436, spellings T-1558, replacement intent T-1549, compound terms T-1350/T-1357. |
| F3 ranking | broken | E2/E3: products not SKUs, explainable sections, ≥4 cards; but wrong version ranks first, hardware model duplicates fill top 4 (T-1244) and meaningful queries are padded with irrelevant «Популярное». |
| F4 recommendations | broken | E3: sourced Astra/Office/AnyDesk complements work, but Office may offer Project/Visio as alternatives (T-1582); upsell exclusions T-1233 and selected-SKU compatibility proof T-1253 remain open. |
| F5 suggestions | broken | E2/E3/E6/E13: live prefix, keyboard, typo/layout and mobile suggestions work; selecting the leaf category Антивирусы для дома discards category_id=3775 and returns enterprise category 650 products (new DEFECT). |
| F6 analytics | missing | E5/E7: fresh generated analytics has all five sections and a 155-response website column with comparison caveats. The checked-in report is older; refresh remains T-1155/T-1156. |
| F7 demo | broken | E1/E2/E3/E13: one unbuilt page, cards, reasons, badges, upsell and toggle work; selecting a category loses its scope, and accepted unbroken queries overflow desktop/mobile layouts (new DEFECTs). |
| F8 evaluation | working | E5: frozen corpus, quality, component/HTTP latency, naive and 155 website responses measured after explicit archive restoration. Incomplete mapping blocks superiority, and this setup is outside the three-command README path. |
| F1 lxml.iterparse, full-feed memory <2GB, build <10 minutes | working | E4: 12,538 products/136,040 SKUs built in 75.628 s, peak RSS 1.596 GB. |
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
| F2 thresholded fuzzy dictionary candidates over names/vendors/aliases | broken | E3: «kasperski» (one letter from Kaspersky) finds nothing (T-1558); «межсетевой экран» is "corrected" to a product name (already assigned; see open-task mapping). |
| F2 explicit longer edition/version/product identity and family scope exclude incidental mentions | broken | E3: «windows 10 pro» keeps no version and ranks Windows 11 first (already assigned; see open-task mapping); «satra linux special edition», «макс патрол epp» unknown (T-1462). |
| F2 product, vendor, hardware/software category and task intents from source type/tree | broken | E3: «kaspersky»/«касперский» are not vendor intents, so «антивирус, не касперский» excludes nothing (spellings T-1558); «сервер dell» keeps hardware intent but shows software (T-1559); «схд», «laptop», «межсетевой экран» are not category intents (already assigned; see open-task mapping). |
| F2 hard version/year/term/users/devices/OS/new/renewal extracted before fuzzy | broken | E3: «dr.web на 1 год» loses the vendor once a term is added; Windows version dropped; compound terms T-1350. |
| F2 optional JSON-schema LLM, pluggable provider/env, timeout/rules fallback | missing | E8: parse agent, provider and fallbacks work as libraries; the demo never calls them (T-1457/1458). |
| F3 exact entities + weighted BM25 name>vendor>alias>category>description + fuzzy candidates | working | E3: exact/alias/typo/full-text sections and score components visible. |
| F3 explainable exact>alias>typo>FTS>optional semantic score; intent, constraints, stock and known price components | broken | E2/E3: score components and reasons are visible; Windows version selection T-1578 and raw English constraint keys T-1583 remain wrong. |
| F3 deduplicated products, variants within card, matching selected SKU and price “от”/unknown | working | E2/E3: one card per product; selected SKU changes price, URL and claims. Default cross-grade SKU for KSOS is T-1515's base-SKU scope. |
| F3 ≥4 distinct real products for every nonempty query; exact/alternative/compatible/popular sections and reason per card | broken | E2/E3: at least four distinct keys always; model duplicates T-1244, disjunctions T-1579 and replacement-intent mislabelling T-1549 prevent honest family diversity/relevance. |
| F4 certified compatibility only from certificate/matrix; no “frequently bought” without order data | working | E3: compatibility labelled «может понадобиться» with sources; no «часто покупают». |
| F4 five templates with reasons: OS/office/AV/backup, CSP/token, remote access, backup/storage, scanner/endpoint | working | E3/E8: templates appear with reasons in results and in bundle kits. |
| F4 Office→МойОфис/Р7; Windows→Astra/РЕД/Альт; TeamViewer/AnyDesk→RuDesktop/RMS; FineReader→ContentReader with suitability caveats | working | E3: all four alternatives observed (FineReader absent → ContentReader). |
| F4 unavailable-product same-business-category alternatives and Astra ≥3/≥2 categories with reason/source/date | broken | E3: Astra complements have reasons/source/date; Office still offers Project/Visio as alternatives (T-1582). |
| F4 “Акция” only oldprice>price>0 or dated active specials evidence; expired hidden | working | E2/E3: only feed discounts with date; hidden on unavailable SKUs. |
| F4 ≤6 dated URL/store price observations, same article/term/devices and comparable conditions; ≤24h freshness | working | E2/E3: no comparison badge without complete fresh evidence (none present). |
| F4 hide incomplete/stale comparisons; named-store dated N-ruble saving, no market-wide cheapest claim | working | E2/E3: no unsupported comparison or «cheapest» claim. |
| F5 GET /suggest from first character; prefix/layout/typo; query/category/product groups with price/image | broken | E2/E3/E13: groups render from the first letter, with prices and offline image placeholders. Category choice becomes a label-only unscoped search; home antivirus returns enterprise products. |
| F5 in-process full-index p95 <50ms | broken | E5/E6: named-workload p95 14.648 ms; broader evaluator p95 51.565 ms, above 50 ms; cold startup excluded. Full-index follow-up T-1564. |
| F6.1 computation: SKU explosion, unknown/zero prices, truncation, duplicates, misleading branches | working | E7: section 1 on the full index. |
| F6.2 phenomenon and intent distribution | working | E7: section 2. |
| F6.3 naive/site/ours before-after by phenomenon and ten characteristic failures | working | E5/E7: current generated report includes the observed 155-response website cohort alongside naive/ours, per-phenomenon results and failure examples. Incomplete mapping remains explicit. |
| F6.4 missing aliases/descriptions/categories and naturally unfindable products | working | E7: section 4. |
| F6.5 computation: 500 searches/day, 40% failures, 5–10% conversion, feed basket proxy and model caveats | working | E7: all scenario assumptions and model caveats render; unreadable raw float formatting is already T-1584. |
| F6 all five sections rendered into reports/analytics.html | working | E7: generated to the audit folder; the published reports/analytics.html is the pinned older render without the business section (T-1156). |
| F7 one unbuilt page with search, live suggestions, ≥4 sectioned cards, badges, reasons and upsell | broken | E2/E3/E13: all components render; T-1550 replaces the old 1001-character HTTP422 failure with trimming, but accepted long tokens stretch the document to 2177 px at 1280 px and 2107 px at 390 px (new DEFECT). |
| F7 same-query cached site/our-search toggle | broken | E2/E3/E9: default README startup says unavailable_missing; restoring genuine captures and setting SEARCH_BASELINE_DIR enables saved rankings. T-1577/T-1595 cover wiring; сервер remains unavailable. |
| F7 demo launches, prints actual address and scenario, forwards host/port, smoke exits once | working | E1/E2/E13: after T-1539 it prints the 15-query scenario table from docs/pitch.md. The landing shows the absolute index path (T-1291). |
| F8 ≥400 query/target key-or-category/intent/phenomenon/dev-test/rationale rows | working | E5: frozen 635-query corpus. |
| F8 all ten organiser, “18 stress”, names/brands, deterministic typo/layout/translit, slang/rename, category/task/no-answer coverage | working | E5. |
| F8 hash/family split, test frozen before tuning, sourced general aliases | working | E5: freeze verified. |
| F8 pure Hit@1, Recall@4, nDCG@10, MRR, empty/≥4 rates, intent, p95 and phenomenon grouping calculations | working | E5. |
| F8 strict retrieval quality before fallback padding | working | E5: relevant:false padding excluded. |
| F8 actual integrated search/suggest p95, relevance, cardinality/intent and phenomenon report | working | E5/E6. |
| F8 naive substring baseline; ≥100 cached frozen-test website responses mapped conservatively by name | working | E5/E9: 155 genuine responses after archive restoration, 541 unique-name mapped rows and 24 null rows. Complete-mapping superiority gate remains blocked; default UI cache wiring T-1577/T-1595. |
| F8 eval CLI prints table/writes reports/metrics.md; README generated numbers equal report under test | working | E5: CLI writes Markdown/JSON; README block matches the pinned report it cites. |
| §0 semantic hardware intent and slang/typos, useful upsell/promo/alternatives, ≥4 products | broken | E2/E3: core flows work, but four-family diversity, versions, constrained relevance and selected category scope fail as recorded above. |
| §0 pitch evidence: live suggestions/cards/reasons, before-after against site/substring, five-section analytics/effect model | missing | E2/E3/E5/E7: live flow and fresh reports exist; website comparison remains gated and published pitch is older (T-1157). |
| §1.1 genuine dated feed, scripted fetch, ignored raw/index/cache; committed fixture ≤5MB | working | E1/E4. |
| §1.2 ten organiser targets by product_key, Cyberprotect/category scope and МТС vendor; real selected SKU URL | working | E2/E3. |
| §1.3 robots, ≥2s shared request interval, dated cache, atomic queued captcha/429 stop, no login/captcha bypass | working | E12: T-1036 records the shared 2 s limiter, no login or captcha bypass, and person #3210's authorization despite robots disallow. |
| §1.3 cached snapshot provenance remains verifiable before replay | working | E9: restore verifies the archive SHA; replay validates each record. |
| §1.3 genuine site responses/manual fallback and dated public vendor/compatibility/register sources | working | E9/E12: 155 genuine dated captures and the server screenshot are committed; knowledge sources dated. |
| §4 Python≥3.12, uv/ruff/pytest; lxml/FastAPI/uvicorn/rapidfuzz/pymorphy3/PyYAML; SQLite, no DB service/Docker | working | E1/E10. |
| §4 source, scripts, knowledge/data/tests layout; network-free offline check | working | E10. |
| §4 deterministic fixture includes all mandatory organiser SKUs, server/laptop/storage scopes, AC-3 and root strata | working | E2: fixture answers all organiser and AC-3 queries. It has no switches («коммутатор» pads with software), which SPEC does not require. |
| §4 optional LLM enrichment cached in knowledge with llm/date/human review | missing | Not present; knowledge/agent_replay holds only a README (no recordings). |
| §4 optional downloaded-at-build embeddings, no model/network in tests, use only if dev/test improves | missing | Optional; not present. |
| §5 27.11 schema/tool API/replay provider/B2B set/SPEC; 28.11 parse, tool loop, verifier, trace UI; 29.11 bundles, profiles, «Опишите задачу»; 30.11 business agents, economics, full eval, site snapshots; 01.12 freeze and pitch with agent trace | missing | E8/E11: 27.11 items, parse, verifier, bundles, profiles, clarify, business agents and site snapshots merged as libraries/data; tool loop T-1457, trace UI T-1458, agent eval T-1459 and pitch replay T-1468 open. |
| §5 freeze 2026-12-01 18:00 UTC; pitch 2026-12-02 | working | SPEC §5 unchanged; delivery not declared. |
| §6 seven Q&A questions: logs, orders/carts, competitor permission, LLM/keys, weights/demo format, target validation, catalogue completeness | working | Questions retained; answers curated in docs/organizer-answers-20261126.md. |
| §7 frozen evaluation/baselines before tuning; each improvement measured dev/test; README numbers only from generated report | missing | E5: frozen queries preserved and README matches its pinned report. New measurements and partial website mapping still need final report refresh; agent comparison remains T-1459. |
| §7 per-result reason and per-relation/badge source/date, honest exact/alternative/compatible/popular sections | broken | E2/E3: reasons and sources render; disjunction T-1579, replacement intent T-1549 and raw labels T-1583 remain open. |
| §7 readable Python, rule tests, YAML knowledge; no invented popularity/stock/promos | working | E2/E3: «Популярное» says no sales data exists; profiles labelled synthetic (E8). |
| §7 obey robots, no login/captcha bypass, minimal dated snapshots | working | E12: robots disallow overridden only by recorded person authorization; no bypass. |
| §0 four distinct families; correct edition/platform and compatible upsell | broken | E3/E8: duplicates T-1244 in the demo; wrong Windows version; the verifier passes consumer Kaspersky for «антивирус для astra linux» with platform unknown (T-1499/T-1397 platform evidence). |
| §0 B2B/software buyer; six judging criteria and operating economics | working | SPEC/pitch keep the framing; telemetry and cost helpers exist (E8). |
| §1.3 supplied feed commercial snapshot sufficient, source/date kept; no live-market claim | working | E2/E3: snapshot date 2026-11-25 shown with badges. |
| §1.3 optional explicitly synthetic category/segment/procurement context | missing | E8: two separate synthetic profile sets exist as libraries (T-1586 duplicate profiles); no switcher or API (T-1217/T-1458). |
| F2 novel compound queries, typos, transliteration and negation robustness | broken | E3: «МойОфис или Р7-Офис» fails (already assigned; see open-task mapping); «dr.web на 1 год», «kasperski», «антивирус, не касперский» (T-1558) and «вместо teamviewer» (T-1549) fail. |
| F3 appropriate priced/available SKU before unpriced/unavailable, without overriding hard relevance | broken | E2/E3: price/stock preferred among matches, but hard version relevance is overridden for Windows. |
| F4 programmatic selected-SKU version/edition/OS/term/seats/new-renewal proof; unknown caveated | broken | E2/E3: per-SKU claims shown and unknown caveated, but in raw English keys; conflicting/unknown claims T-1435/1253. |
| F6 real demo events separate from synthetic evaluation queries | missing | E7: the business agents read a JSONL log, but the API records no events (T-1221); this audit used mock-labelled events. |
| §4 required offline canonical ruff and pytest check passes before submission | working | E10. |
| Auxiliary product licence evidence HTML remains readable on a narrow screen | working | E13: after T-1445 the CSP inspector page is 390 px wide at a 390 px viewport (was 603 px) and the products.json hash wraps. |
| AC-14 | working | E5: current full v1/test Hit@1=0.958084; Recall@4=0.958084. |
| AC-15 | broken | E5: challenge intent 0.857143; target 0.90. |
| AC-16 | missing | data/eval/agent_b2b has 60 free B2B queries with dev/test; agent-versus-rules and zero-unsuitable measurement is T-1459. |
| AC-17 | broken | E6: warmed rules search p95 2136.496 ms on the shared loaded host. Agent path cannot be measured through the product: /agent is 404 (T-1458/T-1459). Catalogue loading/GC and filtered tools are T-1563/T-1603/T-1576. |
| AC-18 | broken | E3/E8: Office 2019 now found and the verifier library collapses DEPO/INFERIT duplicates and removes Kaspersky for «кроме Kaspersky», but the served demo still ranks Kaspersky first, repeats one server model, and leaves «satra linux special edition»/«макс патрол epp» unknown (T-1462/1244/1458); AnyDesk SKU T-1515. |
| AC-19 | missing | E2/E3: «Агентский подбор» leads to HTTP 404 /agent; trace, economics, profiles, «Опишите задачу», bundles are not served (T-1457/1458). Without a key the rules path works. |
| F9 scheme and module table in docs/agent-architecture.md | working | E12. |
| F9.1 parse agent: strict JSON schema, ~3s timeout, normalized-query cache, complete task record | missing | E8/E10: library schema/cache/fallback behavior is exercised, but the served product has no parse-agent flow or route (T-1458). |
| F9.2 rules fast path skips the LLM when confident; no key, timeout or error leaves rules only | working | E8: confident products take the fast path; no key, timeout, error and invalid output fall back to rules; the demo works without a key. |
| F9.3 tool loop of at most 3 rounds over search_catalog/get_product/select_sku/find_analogs/cross_sell; strategy by intent | missing | E3/E8: no served loop; T-1457 remains open. Tool libraries are present; filtered-tool performance/relevance is T-1576. |
| F9.4 verifier: zero unsuitable in top4, 4 distinct families with at most 2 exact, no irrelevant padding for meaningful queries | missing | E8/E10: verifier library and historical edge probes exist, but no verification flow is served. Version/platform proof remains with T-1578/T-1397 and page integration with T-1458. |
| F9.5 upsell agent: task bundles with «почему вместе» and promo badges | missing | E8/E10: sourced bundle library and tests exist; no task-bundle UI/API is served (T-1458). Optional-role negation is already T-1588. |
| F9.6 «Опишите задачу» mode with at most 2 clarifying questions | missing | E3/E8: clarify library and its tests support at most two questions, but no page mode is served (T-1458); fallback intent repair is T-1580. |
| F9.7 synthetic B2B profiles, profile switcher, different results per profile | missing | E8: fixture library probes reorder antivirus by gov/smb/enterprise with synthetic defaults. No page switcher; profile unification T-1586 and page integration T-1458/T-1598. |
| F9.8 business agents on the analytics page | working | E7: generated analytics and standalone report contain analyst/content/product/e-com sections from 12 explicitly mock-labelled audit events. Readability/input diagnostics T-1509, money formatting T-1584, alias proposals T-1585; HTTP routing T-1510. |
| F9.9 agent trace and economics shown in the interface | missing | /agent 404 (T-1458); telemetry library aggregates fast-path share, tokens, cost and p95 (E8). |
| F9.10 pluggable OpenAI-compatible provider via SEARCH_LLM_*, record/replay in knowledge/agent_replay, fake | working | E8: none/replay/openai modes and errors; replay without recordings falls back; fake works. No recordings yet (T-1468). |
| F9.11 audits not prioritised; F1–F8 and AC-1…AC-13 retained | working | SPEC keeps F1–F8 and AC-1…AC-13; this contract-mandated check creates no task. |

## Merged interactions and uncovered defects

Compared with the previous demo-check snapshot, the meaningful interactions are:

- T-1538 adds leaf-category completions. T-1565/T-1600 cover suggestion precedence and
  scope presentation, but clicking a leaf still sends its text alone and loses category_id.
- T-1550 fixes the old overlong-input HTTP422 presentation. Once a token is accepted,
  status/understanding text does not wrap; T-1575 covers paste editing, not this layout.
- T-1557 removes the previous fragile dependency on an exact pitch heading. The printed
  guide works. T-1315 rejects corrupt FTS files at startup; the actual full build starts.
- T-1499 improves positive platform proof but does not close selected-SKU source
  exclusions/certificate binding (T-1397/T-1253). T-1412/T-1416 are independent evidence
  helpers; their merge does not wire them into SKU selection or repair existing claims.
- T-1543 refreshes the agent vocabulary, but agent loop/page/evaluation/replay are still
  T-1457/T-1458/T-1459/T-1468. Two profile systems remain (T-1586). Business reports are
  generated files; HTTP routing/readability remain T-1510/T-1509.

Open-task deduplication: parser identity/negation T-1436, versions T-1578, disjunctions
T-1579, categories T-1581, spellings T-1558, replacements T-1549, hardware families
T-1244/vendor scope T-1559, base SKU T-1515, licence constraints
T-1350/T-1357/T-1397/T-1408/T-1415/T-1417/T-1434/T-1435, recommendation exclusions
T-1233 and source binding T-1253, Office alternatives T-1582, event capture T-1221,
baseline T-1577/T-1595/T-1398, index label T-1291, money formatting T-1584, aliases
T-1585, stock wording T-1589, suggestions T-1564/T-1565/T-1600, timing T-1590,
catalogue loading/GC T-1563/T-1602/T-1603, raw labels T-1583, paste semantics T-1575,
and final reports/pitch T-1155/T-1156/T-1157. These are not new submission defects.

DEFECT: Category selection loses its selected leaf scope. On the documented demo,
type «анти», then click the category «Антивирусы для дома» (3775).
The request has only q=<label>, and the first two returned products are MaxPatrol EPP
and Kaspersky Small Office Security, both from enterprise category 650. Reproduces on
fixture and full catalogue; see E13. This is distinct from suggestion ordering T-1600
and B2B category-vocabulary T-1581.

DEFECT: Accepted unbroken queries overflow the desktop/mobile page. At a 390 px or
1280 px viewport, submit 256 consecutive x characters (below the input limit).
Status and understanding text stay unwrapped; screenshots are respectively 2107 px
and 2177 px wide, with horizontal scrolling. See E13. No paste or over-limit input is
needed; T-1575 does not cover this case.
