# Requirement evidence ledger

Demo check **T-1522**, 2026-11-27, clean main `5da6138`; then main `ec53bc9`, `19b19ae`,
`f62219c` and `5a4b03d` merged in turn, which leave the served API, page, understanding,
ranking, recommendations, suggestions and badges byte-identical (E10/E13); agent-library
probes were re-run after the merges (E8). Normative scope is
[SPEC §§0–7](../SPEC.md), including the organizer clarifications. Appended research is reference material. **working** means observed
within the stated evidence scope; **broken** means implemented behavior contradicts a
requirement; **missing** means the capability is absent from the product a user can run,
including merged library code that nothing serves yet and explicitly optional omissions.

Current inventory: **114 rows; 69 working, 21 broken, 24 missing**. No complete SPEC
delivery or superiority over the website is claimed. The canonical `bash scripts/check.sh`
result on the merged HEAD is E10. No test was added, weakened, skipped or deleted.
The agent layer (F9) is merged as libraries — parse, tools, verifier, clarify, bundle,
profiles, provider, telemetry, business — but `/agent` is still HTTP 404 and nothing in the
demo calls them (T-1457/T-1458); their library behaviour is recorded in E8.

## Evidence

| ID | Current observation |
| --- | --- |
| E1 | [Install](qa/2026-11-27-1025/install.log), [fixture build](qa/2026-11-27-1025/build-fixture.log) 348 products/2263 SKUs in 0.77 s, [smoke](qa/2026-11-27-1025/smoke.log); after the main merge [install](qa/2026-11-27-1025/install-after-merge.log) and [smoke](qa/2026-11-27-1025/smoke-after-merge.log) exit 0. |
| E2 | [Fixture walk](qa/2026-11-27-1025/fixture-observations.json) through the real `scripts/demo.sh`: 100 screens (`fixture-*.jpg`), 74 non-empty submissions incl. empty/whitespace/symbols/script/SQL/emoji/1001-char inputs, 11 suggestion prefixes, keyboard, licence change, site toggle, mobile, transport failure/recovery, 22 HTTP edges. No page errors or overflow; server reaped, port refused. |
| E3 | [Full walk](qa/2026-11-27-1025/full-observations.json): the same 100 screens (`full-*.jpg`) on our own verified full index, plus [53 own API probes](qa/2026-11-27-1025/full-probes.json) ([second set](qa/2026-11-27-1025/full-probes-2.json)) through the real FastAPI app. |
| E4 | [Fetch](qa/2026-11-27-1025/fetch.log) by `scripts/fetch_data.sh`, [verification](qa/2026-11-27-1025/feed-verification.json): feed SHA-256 equals docs/data-handoff.md; [full build](qa/2026-11-27-1025/build-full.log) 12538 products/136040 SKUs in 40.06 s, peak RSS 1.610 GB; products.json SHA `f59dc02c…` equals the T-1036 pinned mapping hash. |
| E5 | [Full evaluation](qa/2026-11-27-1025/full-metrics.md) ([JSON](qa/2026-11-27-1025/full-metrics.json), [log](qa/2026-11-27-1025/eval-full.log)): v1/test Hit@1 = Recall@4 = 0.958084, nDCG@10 0.954070, intent 0.946746, empty 0, ≥4 cards 1.0; naive 0.119760/0.143713; website 0/169 with default arguments; challenge intent 0.857143. The README's pinned `e2db485` numbers (0.964072) are older (T-1155/1157). |
| E6 | [Full benchmark](qa/2026-11-27-1025/full-bench.json): warmed suggestion p95 17.725 ms over 240 calls; search p50 337.9 ms, p95 1315.8 ms over 280 calls, measured while the shared 12-CPU runner had load average 13–23. |
| E7 | Report CLIs ([script](qa/2026-11-27-1025/reports.sh)): [analytics](qa/2026-11-27-1025/analytics-full.html), [with this audit's 100 mock-labelled events](qa/2026-11-27-1025/analytics-full-events.html), [missing events file](qa/2026-11-27-1025/analytics-missing-events.html) (exit 0, section says no events), bad index exit 2, [business CLI](qa/2026-11-27-1025/business/business_agents.html) and its missing-file error. [23 report screens](qa/2026-11-27-1025/report-observations.json), no page errors/overflow. |
| E8 | Agent libraries on the merged HEAD, no key: [modules](qa/2026-11-27-1025/agent-modules.json), [edges](qa/2026-11-27-1025/agent-edges.json), [verifier](qa/2026-11-27-1025/agent-verify.json); pre-merge runs kept as `*-before-main-merge.json`. Provider modes, parse fallbacks (timeout 0.5 s → 0.84 s wall, error, invalid, valid fake record → `source: llm`), tools, clarify, bundles, profiles, telemetry. |
| E9 | [Genuine site toggle](qa/2026-11-27-1025/site-observations.json), 8 screens (`site-*.jpg`): after `tests/fixtures/genuine_site/restore.py` + `finalize.py` and `SEARCH_BASELINE_DIR=data/baseline/authorized-A1355/authorized-imported`, «astra linux», «антивирь», «max patrol» show the saved site ranking and switch back; «сервер» stays unavailable. Without that setup every query is unavailable (E2/E3). |
| E10 | Canonical unfiltered check, Ruff passed and exit 0 both times: on merged HEAD `75699b5` 6986 passed in 526 s wall (log in commit `6866bd1`); after merging main `19b19ae` (T-1483, T-1512, T-1497) on `5f692f1` 7041 passed in 460 s (log in commit `5fa65b3`); after merging main `f62219c` (T-1482, T-1513) on `1e1b9bd` 7056 passed in 337 s (log in commit `afe192b`); after merging main `5a4b03d` [on `462159e`](qa/2026-11-27-1025/check.log) ([meta](qa/2026-11-27-1025/check.meta)) 7185 passed, 3 existing warnings, in 532 s. `git diff 5da6138 HEAD` is empty for api/rank/understand/recommend/suggest/badges/normalize/feed/build/knowledge/analytics/eval/bench/baseline modules, `web/`, `scripts/` and the F2–F4 knowledge files; `demo.py` changed only its printed scenario (T-1539) and `models.py` only copies input dictionaries (T-1346), see E13. |
| E11 | [Merged history](qa/2026-11-27-1025/merged-history.txt) since the previous check, fourteen later merges listed under «Merged interactions», [open-task board](qa/2026-11-27-1025/task-board.txt); the lead opened T-1549/1550/1558/1559 from this check's progress notes. |
| E12 | Static review of SPEC F9/AC-14…AC-19, docs/agent-architecture.md, src/search/agent/*.py and docs/site-evidence-validation.md. |
| E13 | After merging main `5a4b03d` (T-1539, T-1376, T-1492, T-1445, T-1346): [smoke](qa/2026-11-27-1025/smoke-final.log) exit 0 and prints the pitch scenario; [inspector](qa/2026-11-27-1025/inspector-observations.json) at 390/1280 px (`inspector-*.jpg`); [fixture defect queries](qa/2026-11-27-1025/fixture-defect-repro.json) give the same top-4 keys as before the merge. Then main `e680c8f` (T-1538, category suggestions with member counts) merged as `94e3e80`: Ruff and the 55 suggestion tests (tests/test_suggest.py, test_suggest_categories.py, test_suggest_snapshot_isolation.py) pass, and the [AC-8 prefixes](qa/2026-11-27-1025/suggest-after-T1538.json) answer through `/suggest` in 3–19 ms with priced products and counted categories; the full check was not repeated for this last merge. |

## Every normative requirement

| Requirement | Status | Current evidence / limit |
| --- | --- | --- |
| AC-1 | working | E2/E3: all ten organiser queries put the expected product first on fixture and full; «кибер бэкап» top 4 are the four 1033 Киберпротект groups; «мтс» shows the three МТС Линк products first. |
| AC-2 | working | E2/E3: «сервер», «серверы», «купить сервер» top 4 are complete INFERIT servers; «ПО для сервера», «windows server», «серверная лицензия», «альт сервер» return software. Family diversity is AC-4. |
| AC-3 | working | E2/E3: all fourteen forms put the expected product in the top 4 with a named mechanism (alias/layout/translit/typo). Other brand spellings fail («drweb», «др веб», «kasperski»: T-1558). |
| AC-4 | broken | E2/E3: every nonempty query returns ≥4 distinct keys with section and reason; nonsense gets «Популярное». But «сервер» top 4 is four INFERIT RS108 configurations and «ноутбук» two ASUS B1503CVA + two Lenovo Thinkbook (T-1244). |
| AC-5 | broken | E3: «крипто про csp 5.0» keeps 5.0 over 4.0, and terms/devices are checked per SKU, but «windows 10 pro» ranks Windows 11 Home first (new DEFECT); compound terms and licence-type negation remain T-1350/T-1357; unknown/conflicting SKU claims T-1435. |
| AC-6 | working | E3: «astra linux» shows МойОфис, Р7-Офис, Кибер Бэкап and RuDesktop (≥2 categories) with source/date; Microsoft Office shows МойОфис and Р7-Офис as alternatives with reasons. Selected-SKU certificate binding remains T-1253. |
| AC-7 | working | E2/E3: «Акция» badges appear only with feed oldprice>price>0 and the snapshot date; no competitor-price badge without evidence; selection re-fetches the selected SKU's badges. |
| AC-8 | working | E2/E3/E6/E13: «аст», «фыек», «каспер», «криптоп», «мдае», «серв» give products and categories with prices; suggestion p95 17.7 ms on the full index. On the full index «фыек» offers Astra Pro, Astra.Disk and Astra Automation rather than Astra Linux. |
| AC-9 | missing | E5: v1/test thresholds pass and naive is beaten, but the evaluator still counts website 0/169. T-1036 committed 155 genuine captures (E9) that no default command consumes; refresh is T-1155/1157. |
| AC-10 | working | E7: `python -m search.analytics` writes all five F6 sections on the full index, plus the business-agents section. |
| AC-11 | working | E1/E2/E3: `bash scripts/demo.sh` serves `/`, `/search`, `/suggest`; the page has the site/our-search toggle. The toggle only shows real site rankings after an undocumented restore (DEFECT site toggle). |
| AC-12 | missing | docs/pitch.md still says the «сервер» screenshot is missing and website 0/169, though T-1036 merged docs/assets/server-before.png; pitch refresh is T-1157. |
| AC-13 | working | E1/E4/E10: README three commands, scripted verified fetch, dated sources, locked offline install and check; no DB service, frontend build or key. |
| F1 index | working | E1/E4: fixture 348/2263 and full 12538/136040 in 40 s, peak 1.61 GB; grouping, raw parameters, ancestry and SKU URLs retained. |
| F2 understanding | broken | E3: Windows version, «X или Y» and category phrases like «межсетевой экран» are misread (DEFECT lines); Dr.Web/Kaspersky spellings T-1558, «аналог/вместо X» T-1549; negation/compound gaps remain T-1350/1357/1436/1462. |
| F3 ranking | broken | E2/E3: products not SKUs, explainable sections, ≥4 cards; but wrong version ranks first, hardware model duplicates fill top 4 (T-1244) and meaningful queries are padded with irrelevant «Популярное». |
| F4 recommendations | broken | E3: sourced complements and alternatives work for Astra/Office/AnyDesk; «офис» offers Microsoft Project/Visio as «Альтернатива» to an unavailable Office (DEFECT); exclusions in upsell T-1233; selected-SKU proof T-1253. |
| F5 suggestions | working | E2/E3/E6: first-character, layout, typo, empty/nonsense prefixes, keyboard and mobile flows; p95 17.7 ms. |
| F6 analytics | missing | E5/E7: five sections render, but the before/after section has no website column (0/169) and the published report is pinned at `e2db485` (T-1155/1156). |
| F7 demo | working | E1/E2/E3: one unbuilt page with live suggestions, ≥4 sectioned cards, badges, reasons and upsell; demo.sh prints address and scenario. |
| F8 evaluation | missing | E5: corpus, metrics and naive baseline work; the website baseline is not consumed by the evaluator (0/169). |
| F1 lxml.iterparse, full-feed memory <2GB, build <10 minutes | working | E4: 40.06 s, peak RSS 1.610 GB. |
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
| F2 thresholded fuzzy dictionary candidates over names/vendors/aliases | broken | E3: «kasperski» (one letter from Kaspersky) finds nothing (T-1558); «межсетевой экран» is "corrected" to a product name (DEFECT). |
| F2 explicit longer edition/version/product identity and family scope exclude incidental mentions | broken | E3: «windows 10 pro» keeps no version and ranks Windows 11 first (DEFECT); «satra linux special edition», «макс патрол epp» unknown (T-1462). |
| F2 product, vendor, hardware/software category and task intents from source type/tree | broken | E3: «kaspersky»/«касперский» are not vendor intents, so «антивирус, не касперский» excludes nothing (spellings T-1558); «сервер dell» keeps hardware intent but shows software (T-1559); «схд», «laptop», «межсетевой экран» are not category intents (DEFECT). |
| F2 hard version/year/term/users/devices/OS/new/renewal extracted before fuzzy | broken | E3: «dr.web на 1 год» loses the vendor once a term is added; Windows version dropped; compound terms T-1350. |
| F2 optional JSON-schema LLM, pluggable provider/env, timeout/rules fallback | missing | E8: parse agent, provider and fallbacks work as libraries; the demo never calls them (T-1457/1458). |
| F3 exact entities + weighted BM25 name>vendor>alias>category>description + fuzzy candidates | working | E3: exact/alias/typo/full-text sections and score components visible. |
| F3 explainable exact>alias>typo>FTS>optional semantic score; intent, constraints, stock and known price components | broken | E3: wrong-version exact matches; card text shows raw `devices (unknown)` / `license_type (conflict)` (DEFECT). |
| F3 deduplicated products, variants within card, matching selected SKU and price “от”/unknown | working | E2/E3: one card per product; selected SKU changes price, URL and claims. Default cross-grade SKU for KSOS is T-1515's base-SKU scope. |
| F3 ≥4 distinct real products for every nonempty query; exact/alternative/compatible/popular sections and reason per card | broken | E2/E3: ≥4 keys always, but «МойОфис или Р7-Офис» returns only padding (DEFECT); «аналог teamviewer»/«замена microsoft office» label the named product «Точное совпадение» (T-1549); T-1244 duplicates. |
| F4 certified compatibility only from certificate/matrix; no “frequently bought” without order data | working | E3: compatibility labelled «может понадобиться» with sources; no «часто покупают». |
| F4 five templates with reasons: OS/office/AV/backup, CSP/token, remote access, backup/storage, scanner/endpoint | working | E3/E8: templates appear with reasons in results and in bundle kits. |
| F4 Office→МойОфис/Р7; Windows→Astra/РЕД/Альт; TeamViewer/AnyDesk→RuDesktop/RMS; FineReader→ContentReader with suitability caveats | working | E3: all four alternatives observed (FineReader absent → ContentReader). |
| F4 unavailable-product same-business-category alternatives and Astra ≥3/≥2 categories with reason/source/date | broken | E3: for «офис» Microsoft Project and Visio are «Альтернатива» because Office Standard 2019 is unavailable (DEFECT); Astra complements fine. |
| F4 “Акция” only oldprice>price>0 or dated active specials evidence; expired hidden | working | E2/E3: only feed discounts with date; hidden on unavailable SKUs. |
| F4 ≤6 dated URL/store price observations, same article/term/devices and comparable conditions; ≤24h freshness | working | E2/E3: no comparison badge without complete fresh evidence (none present). |
| F4 hide incomplete/stale comparisons; named-store dated N-ruble saving, no market-wide cheapest claim | working | E2/E3: no unsupported comparison or «cheapest» claim. |
| F5 GET /suggest from first character; prefix/layout/typo; query/category/product groups with price/image | working | E2/E3: «а», «Ф», «ms», «1», nonsense prefixes; image placeholders offline. |
| F5 in-process full-index p95 <50ms | working | E6: 17.725 ms. |
| F6.1 computation: SKU explosion, unknown/zero prices, truncation, duplicates, misleading branches | working | E7: section 1 on the full index. |
| F6.2 phenomenon and intent distribution | working | E7: section 2. |
| F6.3 naive/site/ours before-after by phenomenon and ten characteristic failures | missing | E5/E7: website column unavailable (0/169). |
| F6.4 missing aliases/descriptions/categories and naturally unfindable products | working | E7: section 4. |
| F6.5 computation: 500 searches/day, 40% failures, 5–10% conversion, feed basket proxy and model caveats | working | E7: scenarios with caveats; values print as raw floats such as 404346.8391133385 (DEFECT). |
| F6 all five sections rendered into reports/analytics.html | working | E7: generated to the audit folder; the published reports/analytics.html is the pinned older render without the business section (T-1156). |
| F7 one unbuilt page with search, live suggestions, ≥4 sectioned cards, badges, reasons and upsell | working | E2/E3. Long inputs over 1000 characters end in «HTTP 422 … Попробуйте ещё раз» (T-1550). |
| F7 same-query cached site/our-search toggle | broken | E2/E3/E9: works only after an undocumented restore and environment variable; on the README path every query says the site ranking is unavailable, and «сервер» has no imported capture (DEFECT). |
| F7 demo launches, prints actual address and scenario, forwards host/port, smoke exits once | working | E1/E2/E13: after T-1539 it prints the 15-query scenario table from docs/pitch.md. The landing shows the absolute index path (T-1291). |
| F8 ≥400 query/target key-or-category/intent/phenomenon/dev-test/rationale rows | working | E5: frozen 635-query corpus. |
| F8 all ten organiser, “18 stress”, names/brands, deterministic typo/layout/translit, slang/rename, category/task/no-answer coverage | working | E5. |
| F8 hash/family split, test frozen before tuning, sourced general aliases | working | E5: freeze verified. |
| F8 pure Hit@1, Recall@4, nDCG@10, MRR, empty/≥4 rates, intent, p95 and phenomenon grouping calculations | working | E5. |
| F8 strict retrieval quality before fallback padding | working | E5: relevant:false padding excluded. |
| F8 actual integrated search/suggest p95, relevance, cardinality/intent and phenomenon report | working | E5/E6. |
| F8 naive substring baseline; ≥100 cached frozen-test website responses mapped conservatively by name | missing | E5/E9: 155 mapped captures exist in the repository but the evaluator reports website 0/169 by default (T-1155). |
| F8 eval CLI prints table/writes reports/metrics.md; README generated numbers equal report under test | working | E5: CLI writes Markdown/JSON; README block matches the pinned report it cites. |
| §0 semantic hardware intent and slang/typos, useful upsell/promo/alternatives, ≥4 products | working | E2/E3, within the broken rows above. |
| §0 pitch evidence: live suggestions/cards/reasons, before-after against site/substring, five-section analytics/effect model | missing | E5/E9: site before/after not measured; pitch outdated (T-1157). |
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
| §7 frozen evaluation/baselines before tuning; each improvement measured dev/test; README numbers only from generated report | missing | E5: README numbers come from the pinned report, but the website baseline and agent comparison are not measured (T-1155/1459). |
| §7 per-result reason and per-relation/badge source/date, honest exact/alternative/compatible/popular sections | broken | E3: disjunction queries claim the product is absent (DEFECT) and substitution queries mislabel sections (T-1549); raw internal keys in reasons (DEFECT). |
| §7 readable Python, rule tests, YAML knowledge; no invented popularity/stock/promos | working | E2/E3: «Популярное» says no sales data exists; profiles labelled synthetic (E8). |
| §7 obey robots, no login/captcha bypass, minimal dated snapshots | working | E12: robots disallow overridden only by recorded person authorization; no bypass. |
| §0 four distinct families; correct edition/platform and compatible upsell | broken | E3/E8: duplicates T-1244 in the demo; wrong Windows version; the verifier passes consumer Kaspersky for «антивирус для astra linux» with platform unknown (T-1499/T-1397 platform evidence). |
| §0 B2B/software buyer; six judging criteria and operating economics | working | SPEC/pitch keep the framing; telemetry and cost helpers exist (E8). |
| §1.3 supplied feed commercial snapshot sufficient, source/date kept; no live-market claim | working | E2/E3: snapshot date 2026-11-25 shown with badges. |
| §1.3 optional explicitly synthetic category/segment/procurement context | missing | E8: two separate synthetic profile sets exist as libraries (DEFECT duplicate profiles); no switcher or API (T-1217/T-1458). |
| F2 novel compound queries, typos, transliteration and negation robustness | broken | E3: «МойОфис или Р7-Офис» fails (DEFECT); «dr.web на 1 год», «kasperski», «антивирус, не касперский» (T-1558) and «вместо teamviewer» (T-1549) fail. |
| F3 appropriate priced/available SKU before unpriced/unavailable, without overriding hard relevance | broken | E2/E3: price/stock preferred among matches, but hard version relevance is overridden for Windows. |
| F4 programmatic selected-SKU version/edition/OS/term/seats/new-renewal proof; unknown caveated | broken | E2/E3: per-SKU claims shown and unknown caveated, but in raw English keys; conflicting/unknown claims T-1435/1253. |
| F6 real demo events separate from synthetic evaluation queries | missing | E7: the business agents read a JSONL log, but the API records no events (T-1221); this audit used mock-labelled events. |
| §4 required offline canonical ruff and pytest check passes before submission | working | E10. |
| Auxiliary product licence evidence HTML remains readable on a narrow screen | working | E13: after T-1445 the CSP inspector page is 390 px wide at a 390 px viewport (was 603 px) and the products.json hash wraps. |
| AC-14 | working | E5: full v1/test Hit@1 = Recall@4 = 0.958084 ≥ 0.95 on this HEAD's runtime. |
| AC-15 | broken | E5: challenge intent 0.857143 < 0.90. |
| AC-16 | missing | data/eval/agent_b2b has 60 free B2B queries with dev/test; agent-versus-rules and zero-unsuitable measurement is T-1459. |
| AC-17 | broken | E6: rules search p95 1315.8 ms (> 1 s) under load average 13–23; no agent path to time; agent tools take 12–27 s on selective filters (DEFECT). |
| AC-18 | broken | E3/E8: Office 2019 now found and the verifier library collapses DEPO/INFERIT duplicates and removes Kaspersky for «кроме Kaspersky», but the served demo still ranks Kaspersky first, repeats one server model, and leaves «satra linux special edition»/«макс патрол epp» unknown (T-1462/1244/1458); AnyDesk SKU T-1515. |
| AC-19 | missing | E2/E3: «Агентский подбор» leads to HTTP 404 /agent; trace, economics, profiles, «Опишите задачу», bundles are not served (T-1457/1458). Without a key the rules path works. |
| F9 scheme and module table in docs/agent-architecture.md | working | E12. |
| F9.1 parse agent: strict JSON schema, ~3s timeout, normalized-query cache, complete task record | missing | E8: library works (schema validation, 0.5 s timeout fallback, cache T-1494, LLM record accepted) but is not served. |
| F9.2 rules fast path skips the LLM when confident; no key, timeout or error leaves rules only | working | E8: confident products take the fast path; no key, timeout, error and invalid output fall back to rules; the demo works without a key. |
| F9.3 tool loop of at most 3 rounds over search_catalog/get_product/select_sku/find_analogs/cross_sell; strategy by intent | missing | E8: tools work; loop T-1457 open; filtered search_catalog is too slow (DEFECT). |
| F9.4 verifier: zero unsuitable in top4, 4 distinct families with at most 2 exact, no irrelevant padding for meaningful queries | missing | E8: library drops excluded vendors, duplicates, add-ons and padding, but passes Windows 11 for «windows 10 pro» and consumer antivirus for Astra; not served. |
| F9.5 upsell agent: task bundles with «почему вместе» and promo badges | missing | E8: kits with why_together, sources and checks (Astra workplace, signing); not served. The full-catalogue Astra kit has no office or backup role. |
| F9.6 «Опишите задачу» mode with at most 2 clarifying questions | missing | E8: library asks ≤2 questions, but the rules record calls «рецепт торта» a task and «нужно защитить ПК» nonsense (DEFECT); no page mode. |
| F9.7 synthetic B2B profiles, profile switcher, different results per profile | missing | E8: gov/smb/enterprise reorder «антивирус» differently; no switcher; a second profile set exists (DEFECT). |
| F9.8 business agents on the analytics page | working | E7: section with analyst, content manager, product and e-com outputs from mock events; rendered as raw JSON (T-1509); weak alias proposals (DEFECT). |
| F9.9 agent trace and economics shown in the interface | missing | /agent 404 (T-1458); telemetry library aggregates fast-path share, tokens, cost and p95 (E8). |
| F9.10 pluggable OpenAI-compatible provider via SEARCH_LLM_*, record/replay in knowledge/agent_replay, fake | working | E8: none/replay/openai modes and errors; replay without recordings falls back; fake works. No recordings yet (T-1468). |
| F9.11 audits not prioritised; F1–F8 and AC-1…AC-13 retained | working | SPEC keeps F1–F8 and AC-1…AC-13; this contract-mandated check creates no task. |

## Merged interactions

Since the previous check's base `b48db30`, 32 first-parent merges reached main by
`5da6138` ([history](qa/2026-11-27-1025/merged-history.txt)), then T-1036, T-1508, T-1487,
T-1453, T-1377, T-1498, T-1494, T-1488, T-1511, T-1497, T-1512, T-1483, T-1482, T-1513,
T-1539, T-1376, T-1492, T-1445 and T-1346 (E13). Apart from the agent libraries, analytics
section, site evidence and helpers, none changed the served demo (E10). Interactions found:

- **Duplicate synthetic contexts.** `search.context` with `data/demo_context_profiles.json`
  (smallwindowsbusiness/linuxprocurement/manageddevices, awaiting T-1217) and
  `search.agent.profiles` with `knowledge/agent_profiles.yaml` (gov/smb/enterprise, awaiting
  T-1458) are two independent profile models for the same SPEC §1.3/F9.7 switcher.
- **Committed site evidence not wired.** T-1036's 155 captures are reachable only through
  test-fixture scripts; `finalize.py` rewrites the tracked
  `docs/evidence/site_results_manifest.json` (it dropped `runtime_replay` here, reverted).
- **One business report, three surfaces.** `search.agent.business.render_html`, the
  analytics section (T-1463) and the coming router (T-1510); readability is T-1509.
- **Agent depends on rules recognition.** `parse_task` only rewrites «кроме/за исключением»;
  «не касперский» needs `understand` to know the vendor, which it does not, so neither the
  rules nor the verifier exclude Kaspersky for that wording (vendor spellings: T-1558).
- **Bundles and F4 relations** share roles without conflict (curated roles win).
- **Demo start depends on a pitch heading.** Since T-1539, `search.demo` finds the scenario
  with `lines.index("## Сценарий на пять минут")` in docs/pitch.md; T-1157 is about to
  rewrite that file, and a renamed heading would make `scripts/demo.sh` raise ValueError at
  start. It works today; T-1157 should keep the heading.

Defects owned by open tasks are left out of the new defect lines: T-1244 hardware families;
T-1462 satra/макс патрол; T-1515 base SKU over add-ons/cross-grades; T-1458 /agent;
T-1457 loop; T-1459 agent evaluation; T-1155/1156/1157 reports and pitch; T-1217 context
API; T-1221 events; T-1233 upsell exclusions; T-1253 certificate binding; T-1291 index
path label; T-1350/1357 compound terms and licence negation; T-1435 unknown claims;
T-1436 «кроме» and qualified typos; T-1445 inspector overflow; T-1499/T-1397 platform
evidence; T-1509 business readability and missing event paths; T-1419/1205 suggestion
price labels; T-1468 replay recordings; T-1549 «аналог/вместо/замена X»; T-1550 the
1000-character 422; T-1558 Dr.Web/Kaspersky spellings; T-1559 «сервер dell/hp» padding.
