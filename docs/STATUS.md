# Requirement evidence ledger

Demo check **T-1075**, 2026-11-26. Authority: [SPEC §§0–7](../SPEC.md);
appendices are reference material. Started clean at main
0cb6dac26c1b87658023be96be8ab96ce15ee37a. Previous audit:
[T-1052](qa/2026-11-26-1245/README.md). Current evidence:
[manifest](qa/2026-11-26-1318/README.md). Merged origin/main through 1817512;
each JSON records its actual revision, population and timestamp.

**working** means observed in the stated scope; **broken** means implemented
behavior violates the requirement; **missing** means implementation or required
evidence is absent. Component success does not prove HTTP/ranked quality.
Optional missing features do not block mandatory acceptance. Genuine website
quality, integrated search latency and measured revenue uplift remain unavailable.

## Evidence and merged-feature review

| ID | Command / artifact | Observed result and limit |
| --- | --- | --- |
| E1 | [Install](qa/2026-11-26-1318/install.log), [initial check](qa/2026-11-26-1318/check-initial.log) | Locked install exit0; ruff+639tests pass at initial main. No tests added/changed by this audit, per contract. |
| E2 | [Real demo capture](qa/2026-11-26-1318/capture_demo.py), [observations](qa/2026-11-26-1318/demo-observations.json) | Actual scripts/demo.sh on ephemeral loopback port;12 PNGs,59 endpoint probes; root200/zero controls, search/suggest404. Official, phenomenon, constrained, novel, empty and malformed inputs; server stopped/reaped. |
| E3 | [CLI observations](qa/2026-11-26-1318/cli-observations.json) | Smoke200/exit0; invalid port2; genuine fixture build/validation and bench succeed. Eval/analytics absent (exit1); baseline help works but supplies no genuine snapshots. |
| E4 | E3 independent XML/CSV facts | Fixture2,263offers/337categories/4,213,999bytes,SHA33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678. Corpus635rows(dev466/test169),SHAc8f7c5f369a0f205c0f1249d47795555e2fd85c5c251f5383abcd9296884239c,unchanged. |
| E5 | [Initial fixture interpreter](qa/2026-11-26-1318/fixture-understanding.json) | 57 public official/phenomenon/hardware/software/task/licence/empty/wrong cases. Initial scope/version failures superseded by E11 where fixed; no ranked-quality claim. |
| E6 | [Integration audit](qa/2026-11-26-1318/integration-audit.json) | Rank/API/eval/analytics and README/pitch/metrics/HTML absent; static UI exists. Explicit synthetic metric controls: fallback quality0/fourcard1; strict/unflagged quality1; unavailable site null/zero coverage. External promos/prices empty. |
| E7 | [Full build](qa/2026-11-26-1318/full-build-observations.json), [source SHA](qa/2026-11-26-1318/source-sha256.txt), [index SHA](qa/2026-11-26-1318/index-sha256.txt) | Durable owned source copied/dereferenced from lead backup; SHA27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148 verified before build. Real CLI32.1606s/1,591,574,528peakRSSbytes;12,538unique products/136,040variants/12,538FTSrows. Products f59dc02c…f4ab and SQLite7b1ba7d9…2e74 independently match canonical hashes. |
| E8 | Origin/main merges; [integration check](qa/2026-11-26-1318/check-after-integration.log), [final check](qa/2026-11-26-1318/check-final.log) | Integration check ruff+683tests after scope/UI merges. Final check: ruff and 715 tests pass in 23.01s after normalization, audit and recommendation-isolation merges. No test weakened/skipped. |
| E9 | [Components](qa/2026-11-26-1318/components.json) | Genuine fixture: Astra4complements/3categories, Office2required alternatives,CSP/token,remote-access,backup/storage,scanner/endpoint,unavailable FineReader alternative;20genuine feed-discount badges. Catalogue/effect CLIs exit0 on fixture; money edge cases explicitly synthetic. Response mutation boundary fixed by merged T-1082; final check includes its public-entry regressions. |
| E10 | [Final full bench](qa/2026-11-26-1318/final-full-bench.json), [initial suggestions](qa/2026-11-26-1318/suggestion-observations.json) | Own full-index hashes verified;240 warmed calls/12 queries,p95=13.173458ms,cold20.109s. Search unavailable. Initial fixture21cases; fresh bench all six prefixes,first letters,typo/unknown/absent-VM controls. No HTTP timing claim. |
| E11 | [Final full interpreter](qa/2026-11-26-1318/final-full-understanding.json) | 57 public inputs at d79dfa9(mainfa65a38): absent Common/corrected Common unresolved with edition retained; Office365 excludes F-Secure; WindowsServer4OSkeys versus161broad server keys; attached v5.0 and17devices/36months/renewal retained. |
| E12 | [Named-plan reproduction](qa/2026-11-26-1318/final-plan-identity.json), [helper](qa/2026-11-26-1318/probe_plan_identity.py) | Genuine full catalogue SHA-verified before use: English Business Standard/Personal and absent Business Premium expand to all six plans,first Basic, no plan constraint. Full canonical names resolve individually. No ranked/HTTP impact inferred. |

Reviewed merges since previous checked main a9aff1d: independent field fidelity,
keyboard/rendering, normalization and suggestion-snapshot audits, then UI fixes
T-1057/T-1058, response-ordering T-1068, identity T-1051 and attached-version
T-1071. UI fixes share the existing page/API contract; no duplicate search engine
or interface was introduced. Live demo code is unchanged, so the 12 actual captures
remain current. Browser-only synthetic UI evidence stays distinguished in owners'
notes. Final merges additionally bring T-1059 native keyboard evidence, T-1062 rebuild-failure isolation, T-1065 metric-boundary audit, and T-1082 recommendation isolation. None changes the live demo. Initial observations are retained with fixed final outputs at E11.

## SPEC §3 acceptance criteria

| Criterion | Status | Evidence / remaining work |
| --- | --- | --- |
| AC-1 | missing | All ten organiser HTTP queries return 404 (E2). Interpreter resolves the expected entity/scope (E5), including four Cyberprotect keys/category 1033 and МТС vendor; no ranked first product. T-1009/T-1014. |
| AC-2 | missing | Interpreter distinguishes three bare-server and four software expressions (E5), excludes explicit workstation identities; no ranked top four or HTTP response. T-1009. Raw “Rack-серверы” ancestry is not semantic identity proof. |
| AC-3 | missing | All fourteen required phenomenon inputs probed (E2/E5); mechanisms present in interpreter but no top-four cards or displayed explanation. Family alias contamination also observed below. Ranking T-1009. |
| AC-4 | missing | 404 for nonempty, nonsense, novel, empty and wrong inputs (E2). No ≥4 distinct sectioned/explained products or honest popular fallback. T-1009/T-1014. |
| AC-5 | missing | Numeric/OS/licence constraints extracted E11, including attached v5.0 after T-1071. Selected-SKU selection/order absent T-1009/T-1035. English Microsoft365 plan identity remains broken E12. |
| AC-6 | working | Final recommend() E9: Astra four products in three categories, dated sources/reasons/caveats; Office→МойОфис group:344604 and Р7 group:222227. Endpoint/category integrity tests pass E8. Task complements, not certified compatibility. Display integration remains F7/T-1014. |
| AC-7 | broken | Ordinary feed/active-expiry/freshness gates pass E8/E9; 20 genuine fixture discounts. Independent T-1066 audit found raw price-comparison configuration can contradict selected SKU version/licence while emitting a saving; fix owned T-1092, not merged at this snapshot. External examples are synthetic and current external arrays empty; no real saving claim. |
| AC-8 | broken | Fresh full-index E10:240 warmed samples,p95=13.173458ms; all six prefixes and first letter return groups. Cold20.109s reported separately. HTTP /suggest still404,T-1014. Windows source scope fixed E11. |
| AC-9 | missing | Targets Hit@1≥0.80, Recall@4≥0.90, empty=0%, ≥4=100%, intent≥0.90 and beating both baselines are unmeasured. Frozen corpus and pure metric calculations work (E1/E4); no end-to-end evaluator, ranked scores, timing or README/report consistency. No ≥100 genuine site test responses; comparison unavailable, not zero quality. T-1012/T-1015/T-1036. |
| AC-10 | missing | `python -m search.analytics` exits 1; no five-section HTML report to inspect. T-1013; merged catalogue/model components verified E9. |
| AC-11 | broken | Demo starts and root responds, but no search control/toggle and `/search`, `/suggest` 404. Twelve screenshots E2. T-1014 (static UI T-1037 merged). |
| AC-12 | missing | Pitch absent: no genuine server-before screenshot, solution diagram, five-minute ten-official/five-hard demo, metrics, three insights, effect model or next steps. T-1015; genuine screenshot T-1036. |
| AC-13 | missing | Locked install/demo, fetch/fixture, sources/dates and robots safeguards work (E1–E4); README ≤3-command reproduction absent. External baseline/promo/price unavailability remains explicit. T-1015/T-1036. |

## SPEC §2 feature requirements

| Feature | Overall status | Working foundation / remaining work |
| --- | --- | --- |
| F1 index | working | Streaming/grouping/JSON/FTS build implemented; resource/full-source scope stated separately at E7. |
| F2 understanding | broken | Common/Office365-incidental/WindowsServer scopes and attached versions fixed E11. Explicit English Microsoft365 plan qualifiers still expand to contradictory plans E12. Other named-software/layout roots owned T-1084/T-1085. |
| F3 ranking | missing | No rank module or scored/product cards; T-1009. |
| F4 recommendations | broken | Sourced cards and feed badges work E9. Response isolation is fixed by merged T-1082. Selected-SKU comparison identity contradiction is tracked T-1092; current external arrays are empty. Live UI attachment remains absent. |
| F5 suggestions | broken | Public grouped suggestions and benchmark work E10; GET /suggest missing E2, T-1014. |
| F6 analytics | missing | Catalogue diagnostics and financial model components work E9; integrated five-section HTML missing T-1013. |
| F7 demo | broken | Skeleton launches; static UI exists but is not served, API integration T-1014. |
| F8 evaluation | missing | Frozen corpus, baseline acquisition/import tools and pure metrics work; integrated evaluation/reports missing T-1012; suggestion bench now works E10. |

Each row below applies its status to all listed clauses. Data-only compliance
does not imply runtime compliance.

| Requirement | Status | Evidence / limit |
| --- | --- | --- |
| F1 lxml.iterparse, full-feed memory <2GB, build <10 minutes | working | Fresh genuine full-source CLI E7: 32.1606 seconds and 1,591,574,528 peak RSS bytes. Parser releases XML subtrees; build resource tests pass E1. |
| F1 software group_id and hardware full-URL grouping | working | E1 real fixture grouping/round-trip tests; full-source product counts E7. |
| F1 optional hardware model families | missing | Optional family grouping absent; original full hardware URL identity preserved. |
| F1 software leaf-category name; normalized vendor with raw source retained; category ancestry and software/hardware/service type | working | E1/E3; feed.py preserves raw vendor and ancestry. Derived semantic classification is separate. |
| F1 variants: SKU, ordered repeated licence params/units, versions, price, stock, URL | working | E1/E3 real fixture round trips, mixed CSP versions retained. Zero price becomes unknown, source raw fields retained. |
| F1 aggregate minimum positive price, availability, feed discount evidence | working | E1 verifies aggregates and original oldprice/price; badge eligibility remains runtime F4. |
| F1 `python -m search.build data/feed.xml` → ignored products.json and search.sqlite3 | working | E3 fixture CLI and E7 full build; directory/JSON loading, weighted unicode61 FTS, atomic generation publication and failed-rebuild preservation tested E1. |
| F2 case, ё→е, punctuation, hyphens/spaces, join/split | working | E1/E11; T-1071 fixes attached dotted versions. CSP v5.0 preserves version5.0 plus17devices/36months/renewal. Existing normalization controls pass. |
| F2 wrong layout, RU↔EN transliteration, morphology | broken | Routine layout/translit/morphology works E11, including corrected unavailable Common. Punctuation-key loss before layout recovery remains covered T-1085; no new duplicate defect. |
| F2 typed directed alias/slang/former_name/successor/alternative/compatible_with/complements with source/date/checker | working | Knowledge integrity tests E1; synthetic typos separate, no invented certified-compatibility relation. |
| F2 former names retain historical identity; successors distinct; exact ahead of typo | working | E1 exact historical, successor, fuzzy and malformed/scope evidence tests; E5 AnyDsek and exact AnyDesk. This does not establish all family-specific scope behavior below. |
| F2 thresholded fuzzy dictionary candidates over names/vendors/aliases | working | rapidfuzz cutoff and unknown suppression tested E1; empty/nonsense probes E5 have no entities. |
| F2 explicit longer edition/version/product identity and family scope exclude incidental mentions | broken | T-1051 fixes Common and corrected Common, incidental F-Secure and WindowsServer membership. Full E11: Office365 six ownfamily keys, WindowsServer4OSkeys. E12 still expands English Business Standard/Personal and absent Premium into all six plans with no plan constraint. Full canonical names are positive controls. |
| F2 product, vendor, hardware/software category and task intents from source type/tree | broken | Official/hardware/task cases work E11; WindowsServer now4OSkeys versus161broad server-software keys. Named software losing to generic server/platform stripping is tracked T-1084; no ranked result proof. |
| F2 hard version/year/term/users/devices/OS/new/renewal extracted before fuzzy | working | E11 extracts CSP v5.0,36months,17devices,renewal; Office2024,11users,macOS; original constraints survive corrected absent Common. This covers numeric/OS/licence fields, not every plan identity or selected-SKU compliance. |
| F2 optional JSON-schema LLM, pluggable provider/env, timeout/rules fallback | missing | Optional provider absent. Mandatory offline/no-key rules work E1/E5. |
| F3 exact entities + weighted BM25 name>vendor>alias>category>description + fuzzy candidates | missing | Build supplies weighted FTS E3, but no rank retrieval entry. T-1009. |
| F3 explainable exact>alias>typo>FTS>optional semantic score; intent, constraints, stock and known price components | missing | No scoring/results. T-1009; optional embeddings absent. |
| F3 deduplicated products, variants within card, matching selected SKU and price “от”/unknown | missing | No cards; matching licence selection cannot be inferred from extraction. T-1009/T-1014. |
| F3 ≥4 distinct real products for every nonempty query; exact/alternative/compatible/popular sections and reason per card | missing | E2 official, novel and gibberish requests all 404. T-1009. Empty input has no guarantee under shared contract. |
| F4 certified compatibility only from certificate/matrix; no “frequently bought” without order data | working | Static knowledge makes no unsupported claim E1; runtime matrix/version/platform/SKU gating tests pass E8. No order data received. |
| F4 five templates with reasons: OS/office/AV/backup, CSP/token, remote access, backup/storage, scanner/endpoint | working | Source-backed YAML, real endpoints/category membership and reason/caveat tests E1. Task suggestions do not certify installation compatibility. |
| F4 Office→МойОфис/Р7; Windows→Astra/РЕД/Альт; TeamViewer/AnyDesk→RuDesktop/RMS; FineReader→ContentReader with suitability caveats | working | Static sourced alternative knowledge E1; unavailable source products have no fabricated product IDs. Runtime display absent. |
| F4 unavailable-product same-business-category alternatives and Astra ≥3/≥2 categories with reason/source/date | working | Public recommend() returns real deduplicated cards E9; genuine/explicitly synthetic category fallback and missing family tests E8. Live display remains F7/T-1014. |
| F4 “Акция” only oldprice>price>0 or dated active specials evidence; expired hidden | working | Runtime tests E8, twenty real fixture feed discounts E9. Current external promos empty; no active external offer claimed. |
| F4 ≤6 dated URL/store price observations, same article/term/devices and comparable conditions; ≤24h freshness | broken | Basic cardinality, freshness and matching gates pass; independent T-1066 audit reports offer-to-offer agreement overriding actual SKU version/licence identity. Open fix T-1092 covers this known boundary; no qualifying real comparison observation exists. |
| F4 hide incomplete/stale comparisons; named-store dated N-ruble saving, no market-wide cheapest claim | broken | Missing/stale evidence is hidden in ordinary controls; selected-SKU identity contradiction remains T-1092. Empty current prices array means no actual competitor-saving badge is emitted. Live API attachment is absent. |
| F5 GET /suggest from first character; prefix/layout/typo; query/category/product groups with price/image | broken | Public component and fresh full benchmark work E10 with real SKU fields and honest unknown prices. HTTP 404 E2, T-1014. T-1051 Windows scope fix is merged and verified E11. |
| F5 in-process full-index p95 <50ms | working | Fresh E10: 240 warmed samples / 12 queries / 12,538 products, p95 13.173458ms. Cold first call 20.109s is separate. Canonical full-index hashes independently verified; search unavailable. |
| F6.1 computation: SKU explosion, unknown/zero prices, truncation, duplicates, misleading branches | working | Current fixture CLI E9 explicitly identifies stratified_fixture and all denominators. Existing tests include genuine fixture and synthetic edge cases. No fresh full-catalogue diagnostics report claimed; HTML integration remains missing below. |
| F6.2 phenomenon and intent distribution | missing | Corpus exists E4; no report. Generated evaluation distribution must not be called real demand. T-1013. |
| F6.3 naive/site/ours before-after by phenomenon and ten characteristic failures | missing | No integrated evaluator/report; site baseline unavailable. T-1012/T-1013/T-1036. |
| F6.4 missing aliases/descriptions/categories and naturally unfindable products | missing | No report; T-1013. |
| F6.5 computation: 500 searches/day, 40% failures, 5–10% conversion, feed basket proxy and model caveats | working | Current fixture effect CLI E9 succeeds with explicit price denominators/scenario caveats; empty/unknown/invalid boundary probes recorded as synthetic. A scenario model, with no measured uplift claim. |
| F6 all five sections rendered into reports/analytics.html | missing | No analytics module/HTML; component JSON from catalogue/model cannot substitute for integrated report, T-1013. |
| F7 one unbuilt page with search, live suggestions, ≥4 sectioned cards, badges, reasons and upsell | missing | Static UI and synthetic asset/contract tests merged T-1037, passing E8; live entry still landing with no controls. Serving/integration T-1014. |
| F7 same-query cached site/our-search toggle | missing | No toggle/cache cohort, E2. T-1014/T-1037/T-1036; unavailable must not become zero-quality site results. |
| F7 demo launches, prints actual address and scenario, forwards host/port, smoke exits once | working | E2 ephemeral port and E3 smoke/bad-port validation. No server left running. |
| F8 ≥400 query/target key-or-category/intent/phenomenon/dev-test/rationale rows | working | 635 frozen rows and schema/label checks E1/E4; curated/generated, not customer logs. |
| F8 all ten organiser, “18 stress”, names/brands, deterministic typo/layout/translit, slang/rename, category/task/no-answer coverage | working | Corpus/freeze tests E1; 70-case supplemental challenge separate. Manifest resolves ambiguous “18 stress” reference as ten organiser + eight feed-profile cases. |
| F8 hash/family split, test frozen before tuning, sourced general aliases | working | Frozen hashes E4, generator/challenge checks E1. No tuning or label changes by this task. Unverified proposed vocabulary remains distinguishable. |
| F8 pure Hit@1, Recall@4, nDCG@10, MRR, empty/≥4 rates, intent, p95 and phenomenon grouping calculations | working | T-1038's independent hand-ranked synthetic metric tests pass E1: dedup before cutoffs, unavailable/empty/no-answer/category denominators explicit. Recall@4 is binary acceptable-target success, not set recall. |
| F8 strict retrieval quality before fallback padding | working | E6 one-shot synthetic boundary: expected product only in relevant:false fallback yields Hit/Recall/nDCG/MRR=0 while four_card_rate=1. Strict and unflagged baseline controls yield 1; unavailable site yields null/zero coverage. T-1047 fix is merged, previous defect closed. |
| F8 actual integrated search/suggest p95, relevance, cardinality/intent and phenomenon report | missing | Suggest full-index benchmark E10 works; rank/eval still absent E3/E6. No search p95, quality or integrated report. T-1012. |
| F8 naive substring baseline; ≥100 cached frozen-test website responses mapped conservatively by name | missing | Baseline safety/import/audit tooling works E1; genuine 0/169 responses and no original screenshot. Adapter/evaluation T-1012; lawful manual acquisition T-1036. |
| F8 eval CLI prints table/writes reports/metrics.md; README generated numbers equal report under test | missing | Eval exit 1 E3; README/metrics report absent E6. T-1012/T-1015. |

## SPEC §§0–1, 4–7 and evidence constraints

| Requirement | Status | Evidence / limit |
| --- | --- | --- |
| §0 semantic hardware intent and slang/typos, useful upsell/promo/alternatives, ≥4 products | missing | Component understanding exists; complete ranked user response absent. F2 scope broken; Ranking and HTTP remain missing, despite working recommendation components. |
| §0 pitch evidence: live suggestions/cards/reasons, before-after against site/substring, five-section analytics/effect model | missing | F5–F8/AC-8–12 above; no product-quality or revenue claim. |
| §1.1 genuine dated feed, scripted fetch, ignored raw/index/cache; committed fixture ≤5MB | working | E1/E4 and E7; prior source/fixture replay retained in previous QA evidence. No invented catalogue rows. |
| §1.2 ten organiser targets by product_key, Cyberprotect/category scope and МТС vendor; real selected SKU URL | missing | Target labels and interpreter resolution work; ranked identity/selected URL unverified, T-1009. No guessed canonical URL substituted. |
| §1.3 robots, ≥2s shared request interval, dated cache, atomic queued captcha/429 stop, no login/captcha bypass | working | Existing baseline safety/concurrency tests E1; this audit used loopback only, no automated store /search/. Saved policy is not a new live-policy check. |
| §1.3 cached snapshot provenance remains verifiable before replay | broken | T-1067 independent audit found missing/tampered originals and mismatched query/source/date can be replayed as available by capture CLI. Fix T-1093 is open; no genuine website response is claimed by this audit. |
| §1.3 genuine site responses/manual fallback and dated public vendor/compatibility/register sources | missing | Genuine site cohort/screenshot absent T-1036. Knowledge source/date integrity passes E1; marketing is not compatibility certification or register proof. External promo/price arrays empty. |
| §4 Python≥3.12, uv/ruff/pytest; lxml/FastAPI/uvicorn/rapidfuzz/pymorphy3/PyYAML; SQLite, no DB service/Docker | working | Locked install/check E1/E8; Python3.15 satisfies >=3.12, dependencies and SQLite declared/installed. No DB service/Docker. FastAPI dependency present, integrated API module absent. |
| §4 source, scripts, knowledge/data/tests layout; network-free offline check | working | E1 and shared architecture; runtime modules/reports still missing are explicitly itemized. |
| §4 deterministic fixture includes all mandatory organiser SKUs, server/laptop/storage scopes, AC-3 and root strata | working | Independent actual-XML scope/membership/corruption tests E1; E4 checksum/provenance. Storage scope is 43 equipment rows + 8 options, not 51 complete systems. |
| §4 optional LLM enrichment cached in knowledge with llm/date/human review | missing | Optional enrichment absent; no enrichment or human verification fabricated. Rules work without keys E5. |
| §4 optional downloaded-at-build embeddings, no model/network in tests, use only if dev/test improves | missing | Optional feature absent; no semantic uplift claim. |
| §5 26–27 foundations/eval baseline/Q&A; 28 understanding/rank; 29 upsell; 30 UI/analytics; 01 final metrics/pitch | missing | Staged deliverables incomplete above; these are future milestones, not proof of completion. |
| §5 freeze 2026-12-01 18:00 UTC / 21:00 MSK; pitch 2026-12-02 | working | Deadline recorded; no freeze/delivery completion claimed ahead of time. |
| §6 seven Q&A questions: logs, orders/carts, competitor permission, LLM/keys, weights/demo format, target validation, catalogue completeness | working | [qa.md](qa.md) retains all seven, explicitly unanswered. No messages sent or answers/data/permission invented. |
| §7 frozen evaluation/baselines before tuning; each improvement measured dev/test; README numbers only from generated report | missing | Frozen corpus precedes rank, but integrated evaluation/metrics/README absent T-1012/T-1015. |
| §7 per-result reason and per-relation/badge source/date, honest exact/alternative/compatible/popular sections | missing | Static knowledge provenance works E1; ranked results/display remain absent; recommendation badges work. T-1009/T-1010/T-1014. |
| §7 readable Python, rule tests, YAML knowledge; no invented popularity/stock/promos | working | E1 check and explicit synthetic labels; task adds only QA observations/docs, no fabricated commercial evidence. |
| §7 obey robots, no login/captcha bypass, minimal dated snapshots | working | E1 safety tests; no denied website search request by this audit. Missing evidence stays unavailable. |


## User flows and defect deduplication

[Capture manifest](qa/2026-11-26-1318/README.md) identifies all 12 actual desktop,
mobile and error screens. All ten organiser queries, fourteen AC-3 phenomena, server-versus-
software intents, task/licence queries, all six prefixes, first letter, nonsense,
empty/whitespace, HTML-like text, malformed/repeated query and negative limit
were attempted. Novel cases: 24-port switch, unavailable Common with 17 devices,
CSP 5.0 / 17 devices / 36 months renewal. No controls exist on the actual landing page:
results/licence selection, upsell/badges and site toggle cannot be reached.
Analytics/metrics/pitch are absent. Missing flows are not recorded as successful
or as zero-quality website observations.

Called list_tasks repeatedly; saved [task board](qa/2026-11-26-1318/task-board.txt).
Open owners cover rank/fourcards/SKU T-1009; API/static assets/prewarm T-1014;
eval/search timing T-1012; analytics T-1013; README/pitch T-1015; independent SKU
audit T-1035; genuine website cohort/screenshot T-1036; recommendation mutation
T-1082 (now merged); named-software/server/platform stripping T-1084; punctuation-key layout
recovery T-1085; native focus outlines T-1083. Keyboard/error/licence-label T-1057,
wrapping T-1058, identity T-1051 and attached-version T-1071 fixes are merged;
no duplicate defects requested. T-1082 response isolation is now merged. T-1092 owns the selected-SKU commercial identity defect; T-1093 owns cached baseline original/hash/identity validation. These already owned defects are excluded from the submission. Other audits retain their bounded evidence.
English named-plan E12 is absent from open task contracts; agflow searches for
Business Standard and Microsoft365 found no open fix owner.

DEFECT: Medium — explicit Microsoft365 plan identity is lost by public understand(): build the genuine full feed, then run uv run --offline --no-sync python docs/qa/2026-11-26-1318/probe_plan_identity.py. Microsoft 365 Business Standard (also with 9 users) emits six plans starting group:65743 Business Basic instead of restricting requested group:169704; absent Business Premium likewise emits contradictory plans instead of preserving unavailable identity. Full canonical catalogue names are positive controls; no ranked/HTTP impact is claimed.

No product fix, test, wiring, dependency or demo-script change authored.
Task changes are docs/STATUS.md and docs/qa/**; files received by origin/main
merges are upstream changes. Raw source/index remain ignored and owned locally.
