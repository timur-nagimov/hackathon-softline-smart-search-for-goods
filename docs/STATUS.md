# Requirement evidence ledger

Demo check **T-1106**, 2026-11-26. Authority: [SPEC §§0–7](../SPEC.md);
appendices are reference material. Started clean at main
`f2f4d920303780e4ed237325fc2fa07baf88851e`. Integrated origin/main through
`ca84a76` at `b1ab3d7`; ranking and named-software fixes are now available.
Previous audit: [T-1075](qa/2026-11-26-1318/README.md).
Current evidence: [manifest](qa/2026-11-26-1337/README.md).
[Review correction](qa/2026-11-26-1337/review-correction.md) records the retained
CSP version failure and supersedes the original compliance claims. Measurements
remain tied to their recorded code revisions; later integration checks are separate.
Evidence artifacts identify actual revisions or implementation hashes, data
populations and measurement times.

**working** means observed within the stated scope; **broken** means implemented
behavior violates a requirement; **missing** means required implementation or
evidence is absent. Component success does not prove HTTP/ranked quality.
Optional missing features do not block mandatory acceptance. Website baseline,
HTTP search quality/latency and measured revenue uplift remain unavailable.

## Evidence and merged-feature review

| ID | Command / artifact | Observed result and limit |
| --- | --- | --- |
| E1 | [Install](qa/2026-11-26-1337/install.log), [initial check](qa/2026-11-26-1337/check-initial.log) | Locked install exit0; ruff+871tests pass in33.21s. No tests added/changed by this audit, per contract. |
| E2 | [Capture](qa/2026-11-26-1337/capture_demo.py), [observations](qa/2026-11-26-1337/demo-observations.json) | Real scripts/demo.sh/ephemeral loopback;12PNGs/59probes; root200/zero controls, search/suggest404. Official/phenomenon/constrained/novel/empty/wrong inputs; server stopped/reaped. |
| E3 | [CLI observations](qa/2026-11-26-1337/cli-observations.json) | Smoke200/exit0; invalid port2; fixture build/validation/bench0. Eval/analytics1 (modules absent); baseline help0 with no genuine snapshots. |
| E4 | E3 independent XML/CSV facts | Fixture2263offers/337categories/4213999bytes,SHA33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678. Corpus635rows(dev466/test169),SHAc8f7c5f369a0f205c0f1249d47795555e2fd85c5c251f5383abcd9296884239c,unchanged. |
| E5 | [Fixture interpreter](qa/2026-11-26-1337/fixture-understanding.json) | 57 public official/phenomenon/hardware/software/task/licence/empty/wrong cases; genuine fixture. No ranked-quality claim. |
| E6 | [Integration inventory](qa/2026-11-26-1337/integration-audit.json) | Rank present after main integration; API/eval/analytics and README/pitch/metrics/HTML absent; static UI exists. Explicit synthetic metric controls: fallback relevance0/fourcards1; strict/unflagged1; unavailable site null/zero coverage. External promos/prices empty. |
| E7 | [Full build](qa/2026-11-26-1337/full-build-observations.json), [source SHA](qa/2026-11-26-1337/source-sha256.txt), [index SHA](qa/2026-11-26-1337/index-sha256.txt) | Lead-confirmed source copied to durable owned regular file; SHA27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148 verified before build. Real CLI31.153543s/1603616768peakRSSbytes;12538unique products/136040variants/12538FTSrows. Products f59dc02c…f4ab and SQLite7b1ba7d9…2e74 match independently supplied canonical hashes. |
| E8 | [Final merged history](qa/2026-11-26-1337/merged-history-final.txt), [integration check](qa/2026-11-26-1337/check-after-integration.log), [final check](qa/2026-11-26-1337/check-final.log) | Merged main ca84a76 at b1ab3d7; ruff and1035tests pass (integration117.59s; final84.01s). Initial871tests evidence retained E1. No authored test or product change. |
| E9 | [Components](qa/2026-11-26-1337/components.json) | Genuine fixture: Astra4complements/3categories, Office2required alternatives,CSP/token,remote-access,backup/storage,scanner/endpoint,unavailable FineReader alternative;20feed discounts. Catalogue/effect CLIs0 on fixture; model edge arithmetic explicitly synthetic. |
| E10 | [Full benchmark](qa/2026-11-26-1337/full-bench.json) | Own full-index hashes verified before use;240 warmed calls/12queries,p9513.613333ms,cold20161.525125ms. Search unavailable; no HTTP timing claim. |
| E11 | [Final full interpreter](qa/2026-11-26-1337/final-full-understanding.json) | Final57public inputs/full12538catalogue: Common/corrected Common unresolved with edition retained; Office365 excludes F-Secure; WindowsServer4OSkeys; attached v5.0/17devices/36months/renewal retained. Novel48-port switch and Office13users/macOS inputs included. |
| E12 | [Identity follow-ups](qa/2026-11-26-1337/final-plan-identity.json), [helper](qa/2026-11-26-1337/probe_plan_identity.py) | SHA-verified full catalogue. Explicit Microsoft365 plans lose specificity; absent Office2021 HomeBusiness also broadens; T-1105 owns both. Canonical names and merged named-software/platform fixes are controls. Punctuation-layout ht,ec remains T-1085. |
| E14 | [Ranked manual flows](qa/2026-11-26-1337/ranked-observations.json), [helper](qa/2026-11-26-1337/probe_rank.py) | Real full index/public search,64 manual cases including novel and empty/wrong inputs, selected-SKU evidence and fallback. No heldout quality evaluation. |
| E15 | [Final benchmark](qa/2026-11-26-1337/final-full-bench.json) | After main integration:60 warmed suggest calls,p9515.903250ms,cold34849.140916ms;70 warmed search calls,p951999.921042ms,first819.780459ms after suggestion startup. Shared runner/concurrent checks; no HTTP timing claim. |
| E13 | [Full suggestions](qa/2026-11-26-1337/suggestion-observations.json), [helper](qa/2026-11-26-1337/probe_suggestions.py) | 23 public full-catalogue prefix/layout/typo/empty/wrong/absent-identity probes, including all six prefixes and first character. Component responses are distinct from missing HTTP integration. |

Reviewed every first-parent merge after the previous audit's checked main1817512:
handoff conventions T-1072, dev intent audit T-1073, selected-SKU commercial
identity T-1092, financial units/boundaries T-1076, previous demo audit T-1075,
and cached baseline provenance T-1093. Also reviewed named-software/platform
T-1084, recommendation-provenance T-1064, model serialization T-1097,
checkout-root resolution T-1087 and offline setup T-1094 in the integrated history.
Rank T-1009 now supplies the existing shared search contract, exercised at E14;
The merged features extend existing interfaces; no duplicate engine or competing
UI was introduced. T-1092 and T-1093 close formerly documented defects;
the remaining cache row-shape boundary has its own open T-1108.
Neither code path adds real external observations or completes the live search
entry point. Browser captures use the actual demo, without synthetic responses.

## SPEC §3 acceptance criteria

| Criterion | Status | Evidence / remaining work |
| --- | --- | --- |
| AC-1 | working | E14 genuine full catalogue/public search: all eight single-product targets first, Cyberprotect four category1033 products and three МТС products first. Merged official-query tests pass E8. Live HTTP integration remains AC-11. |
| AC-2 | working | E14 full search: three bare-server forms return four complete hardware servers; four software forms return software. Source workstation/accessory negative controls pass E8. Raw ancestry is preserved, not used as identity proof. |
| AC-3 | working | All fourteen phenomenon queries return relevant expected products in top4 with mechanism explanations through full-catalogue public search E14; genuine fixture official tests E8. Page display remains absent. |
| AC-4 | working | E14 public full-catalogue search returns four distinct real products for every manual case, including nonsense, whitespace and novel values; fallback cards have honest popular/no-sales-data reasons. Entire corpus/random fixture property checks pass E8. HTTP serving remains absent. |
| AC-5 | broken | E14 fails CSP version selection: «крипто про csp 5.0» and «КриптоПро CSP версии 5» select SKU197905 explicitly named CSP4.0. Returned version=unknown is an incorrect classification of known contradictory title evidence, not proof of missing support. T-1123 owns the version/year fix. Selected price/URL bindings and specific Kaspersky term/count cases hold; these do not establish general constraint compliance. Suite specificity remains T-1105. |
| AC-6 | working | Final recommend() E9: Astra four products in three categories, dated sources/reasons/caveats; Office→МойОфис group:344604 and Р7 group:222227. Endpoint/category integrity tests pass E8. Task complements, not certified compatibility. Display integration remains F7/T-1014. |
| AC-7 | working | Feed, active-expiry, freshness and selected-SKU identity gates pass E1/E8/E9. Twenty genuine fixture discounts. T-1092 now merged: explicit version/licence/edition/OS requires independent consistent SKU evidence. Commercial observations remain empty; no real competitor saving claimed. Live attachment remains F7. |
| AC-8 | broken | Full-index suggestions E13 work for all six prefixes and first letter. Initial240calls p9513.613333ms E10; post-merge60calls p9515.903250ms E15. Cold timings separate. HTTP /suggest still404,T-1014. |
| AC-9 | missing | Targets Hit@1≥0.80, Recall@4≥0.90, empty=0%, ≥4=100%, intent≥0.90 and beating both baselines are unmeasured. Frozen corpus/pure metrics work (E1/E4); manual ranked scores and component timing E14/E15 do not replace frozen-test evaluation or README/report consistency. No ≥100 genuine site test responses; comparison unavailable, not zero quality. T-1012/T-1015/T-1036. |
| AC-10 | missing | `python -m search.analytics` exits 1; no five-section HTML report to inspect. T-1013; merged catalogue/model components verified E9. |
| AC-11 | broken | Demo starts and root responds, but no search control/toggle and `/search`, `/suggest` 404. Twelve screenshots E2. T-1014 (static UI T-1037 merged). |
| AC-12 | missing | Pitch absent: no genuine server-before screenshot, solution diagram, five-minute ten-official/five-hard demo, metrics, three insights, effect model or next steps. T-1015; genuine screenshot T-1036. |
| AC-13 | missing | Locked install/demo, fetch/fixture, sources/dates and robots safeguards work (E1–E4); README ≤3-command reproduction absent. External baseline/promo/price unavailability remains explicit. T-1015/T-1036. |

## SPEC §2 feature requirements

| Feature | Overall status | Working foundation / remaining work |
| --- | --- | --- |
| F1 index | working | Streaming/grouping/JSON/FTS build implemented; resource/full-source scope stated separately at E7. |
| F2 understanding | broken | Public interpretation E11 and E12 works for organiser cases and corrected absent Common. Named-software/platform fixes verified E12. Microsoft365/perpetual Office qualifiers still widen contradictory families T-1105; punctuation layout T-1085 and switch recall T-1107 remain open. |
| F3 ranking | broken | Public cards, FTS, explanations and fallback are observed E14, but CSP5/5.0 selects explicitly contradictory4.0 SKU197905 as version=unknown; T-1123 owns version/year selection. Family identity remains T-1105, API assembly F7. Price/URL agreement does not prove a matching licence. |
| F4 recommendations | working | Sourced cards, five task templates, feed badges and selected-SKU comparison gates work E1/E9. Response isolation T-1082 and commercial identity T-1092 are merged. Runtime page attachment remains absent F7. |
| F5 suggestions | broken | Public grouped suggestions and benchmark work E10; GET /suggest missing E2, T-1014. |
| F6 analytics | missing | Catalogue diagnostics and financial model components work E9; integrated five-section HTML missing T-1013. |
| F7 demo | broken | Skeleton launches; static UI exists but is not served, API integration T-1014. |
| F8 evaluation | missing | Frozen corpus, baseline acquisition/import tools and pure metrics work; integrated evaluation/reports missing T-1012; suggestion bench now works E10. |

Each row below applies its status to all listed clauses. Data-only compliance
does not imply runtime compliance.

| Requirement | Status | Evidence / limit |
| --- | --- | --- |
| F1 lxml.iterparse, full-feed memory <2GB, build <10 minutes | working | Fresh genuine full-source CLI E7: 31.1535 seconds and 1,603,616,768 peak RSS bytes. Parser releases XML subtrees; build resource tests pass E1. |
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
| F2 explicit longer edition/version/product identity and family scope exclude incidental mentions | broken | E11 excludes incidental F-Secure and narrows WindowsServer to four OS keys. E12 English Business Standard/Personal and absent Premium still expand six plans. Absent Office2021 HomeBusiness expands nineteen Office products with only year retained, no suite edition. T-1105 covers both; canonical names positive. |
| F2 product, vendor, hardware/software category and task intents from source type/tree | broken | Official/hardware/task cases work E11; named MDeamon/OPC typo and purchase-prefixed platform identity fixed by T-1084 and verified E12. Full switch scope has412 keys; three genuine vendor-prefixed switches excluded (existing audit T-1090/fix T-1107). Ranked intent/quality unavailable. |
| F2 hard version/year/term/users/devices/OS/new/renewal extracted before fuzzy | working | E11 extracts CSP v5.0,36months,17devices,renewal; Office2024,13users,macOS; original constraints survive corrected absent Common. This covers numeric/OS/licence fields, not every plan identity or selected-SKU compliance. |
| F2 optional JSON-schema LLM, pluggable provider/env, timeout/rules fallback | missing | Optional provider absent. Mandatory offline/no-key rules work E1/E5. |
| F3 exact entities + weighted BM25 name>vendor>alias>category>description + fuzzy candidates | working | Merged public search uses exact/scoped entities and corrected fuzzy identities plus real weighted SQLite FTS. E14 uses the owned full index; in-memory/JSON-only/FTS controls pass E8. |
| F3 explainable exact>alias>typo>FTS>optional semantic score; intent, constraints, stock and known price components | broken | Score components and reasons are present E14, but CSP4.0 selected for5/5.0 is incorrectly scored as version=unknown despite explicit title evidence. Constraint scoring/compliance fails; T-1123. Other stock/price/tier observations and passing fixture tests do not override this full-catalogue failure. Optional embeddings absent. |
| F3 deduplicated products, variants within card, matching selected SKU and price “от”/unknown | broken | E14 has distinct product keys and selected price/URL matching the listed SKU. That SKU is197905, explicitly CSP4.0, for both5.0 and integer5 requests: matching-version selection fails, while the response incorrectly labels the known contradiction unknown. T-1123 owns the fix. Specific Kaspersky term/count successes do not establish general numeric compliance; visual selector remains T-1014. |
| F3 ≥4 distinct real products for every nonempty query; exact/alternative/compatible/popular sections and reason per card | working | Public search E14 supplies at least4 distinct real cards with sections/reasons; nonsense yields popular fallback with no invented match/popularity. Separate alternatives/complements work E9; combined HTTP/page assembly remains missing F7. |
| F4 certified compatibility only from certificate/matrix; no “frequently bought” without order data | working | Static knowledge makes no unsupported claim E1; runtime matrix/version/platform/SKU gating tests pass E8. No order data received. |
| F4 five templates with reasons: OS/office/AV/backup, CSP/token, remote access, backup/storage, scanner/endpoint | working | Source-backed YAML, real endpoints/category membership and reason/caveat tests E1. Task suggestions do not certify installation compatibility. |
| F4 Office→МойОфис/Р7; Windows→Astra/РЕД/Альт; TeamViewer/AnyDesk→RuDesktop/RMS; FineReader→ContentReader with suitability caveats | working | Static sourced alternative knowledge E1; unavailable source products have no fabricated product IDs. Runtime display absent. |
| F4 unavailable-product same-business-category alternatives and Astra ≥3/≥2 categories with reason/source/date | working | Public recommend() returns real deduplicated cards E9; genuine/explicitly synthetic category fallback and missing family tests E8. Live display remains F7/T-1014. |
| F4 “Акция” only oldprice>price>0 or dated active specials evidence; expired hidden | working | Runtime tests E8, twenty real fixture feed discounts E9. Current external promos empty; no active external offer claimed. |
| F4 ≤6 dated URL/store price observations, same article/term/devices and comparable conditions; ≤24h freshness | working | E1/E8 test cardinality, freshness, article/count/conditions and actual SKU identity. Merged T-1092 validates explicit configuration against SKU params/raw evidence and rejects contradiction or missing support. No qualifying genuine competitor observation exists; external prices remain empty. |
| F4 hide incomplete/stale comparisons; named-store dated N-ruble saving, no market-wide cheapest claim | working | Existing gating and T-1092 identity regressions pass E1/E8. Missing/stale/contradictory evidence hidden; positive synthetic control retains named/date/N-ruble label. No actual competitor-saving badge or live API attachment claimed. |
| F5 GET /suggest from first character; prefix/layout/typo; query/category/product groups with price/image | broken | Public full-catalogue responses E13 and fresh timing E10 work with real SKU fields/unknown prices. Six prefixes, first letter, typo, empty/symbol/absent controls observed. HTTP remains404 E2, T-1014. Explicit plan specificity remains T-1105. |
| F5 in-process full-index p95 <50ms | working | Full12538index: initial240calls p9513.613333ms E10; post-merge60calls p9515.903250ms E15; cold separately20161.525125/34849.140916ms. Product/SQLite hashes independently verified. E13 captures response content; no HTTP latency claim. |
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
| F8 actual integrated search/suggest p95, relevance, cardinality/intent and phenomenon report | missing | Public search/suggest bench E15 works after rank merge. Integrated evaluator/phenomenon report and HTTP timing remain absent. No frozen-test quality claim. T-1012. |
| F8 naive substring baseline; ≥100 cached frozen-test website responses mapped conservatively by name | missing | Baseline safety/import/audit tooling works E1; genuine 0/169 responses and no original screenshot. Adapter/evaluation T-1012; lawful manual acquisition T-1036. |
| F8 eval CLI prints table/writes reports/metrics.md; README generated numbers equal report under test | missing | Eval exit 1 E3; README/metrics report absent E6. T-1012/T-1015. |

## SPEC §§0–1, 4–7 and evidence constraints

| Requirement | Status | Evidence / limit |
| --- | --- | --- |
| §0 semantic hardware intent and slang/typos, useful upsell/promo/alternatives, ≥4 products | missing | Ranked public component works for official/phenomenon/manual cases E14, recommendations/badges E9. Complete live user flow still absent F7; F2 qualifier/scope gaps remain open. |
| §0 pitch evidence: live suggestions/cards/reasons, before-after against site/substring, five-section analytics/effect model | missing | F5–F8/AC-8–12 above; no product-quality or revenue claim. |
| §1.1 genuine dated feed, scripted fetch, ignored raw/index/cache; committed fixture ≤5MB | working | E1/E4 and E7; prior source/fixture replay retained in previous QA evidence. No invented catalogue rows. |
| §1.2 ten organiser targets by product_key, Cyberprotect/category scope and МТС vendor; real selected SKU URL | working | E14 full-catalogue public search hits all10 targets; selected real SKU URLs/prices agree with variants. No guessed canonical URL substituted. |
| §1.3 robots, ≥2s shared request interval, dated cache, atomic queued captcha/429 stop, no login/captcha bypass | working | Existing baseline safety/concurrency tests E1; this audit used loopback only, no automated store /search/. Saved policy is not a new live-policy check. |
| §1.3 cached snapshot provenance remains verifiable before replay | working | Merged T-1093 original/hash/query/source/date checks pass E1/E8; invalid originals return unavailable_provenance without network or overwriting evidence. Result-row structural boundary already assigned T-1108. This is synthetic cache-regression evidence, not a genuine website observation. |
| §1.3 genuine site responses/manual fallback and dated public vendor/compatibility/register sources | missing | Genuine site cohort/screenshot absent T-1036. Knowledge source/date integrity passes E1; marketing is not compatibility certification or register proof. External promo/price arrays empty. |
| §4 Python≥3.12, uv/ruff/pytest; lxml/FastAPI/uvicorn/rapidfuzz/pymorphy3/PyYAML; SQLite, no DB service/Docker | working | Locked install/check E1/E8; Python3.15 satisfies >=3.12, required dependencies and SQLite installed. No DB service/Docker. FastAPI dependency exists; integrated API module absent. |
| §4 source, scripts, knowledge/data/tests layout; network-free offline check | working | E1 and shared architecture; runtime modules/reports still missing are explicitly itemized. |
| §4 deterministic fixture includes all mandatory organiser SKUs, server/laptop/storage scopes, AC-3 and root strata | working | Independent actual-XML scope/membership/corruption tests E1; E4 checksum/provenance. Storage scope is 43 equipment rows + 8 options, not 51 complete systems. |
| §4 optional LLM enrichment cached in knowledge with llm/date/human review | missing | Optional enrichment absent; no enrichment or human verification fabricated. Rules work without keys E5. |
| §4 optional downloaded-at-build embeddings, no model/network in tests, use only if dev/test improves | missing | Optional feature absent; no semantic uplift claim. |
| §5 26–27 foundations/eval baseline/Q&A; 28 understanding/rank; 29 upsell; 30 UI/analytics; 01 final metrics/pitch | missing | Staged deliverables incomplete above; these are future milestones, not proof of completion. |
| §5 freeze 2026-12-01 18:00 UTC / 21:00 MSK; pitch 2026-12-02 | working | Deadline recorded; no freeze/delivery completion claimed ahead of time. |
| §6 seven Q&A questions: logs, orders/carts, competitor permission, LLM/keys, weights/demo format, target validation, catalogue completeness | working | [qa.md](qa.md) retains all seven, explicitly unanswered. No messages sent or answers/data/permission invented. |
| §7 frozen evaluation/baselines before tuning; each improvement measured dev/test; README numbers only from generated report | missing | Frozen corpus precedes rank, but integrated evaluation/metrics/README absent T-1012/T-1015. |
| §7 per-result reason and per-relation/badge source/date, honest exact/alternative/compatible/popular sections | working | E14 ranked cards carry sections/reasons/components; E9 relation/badge source/date evidence. Fallback explicitly lacks sales evidence. Combined page remains F7/T-1014. |
| §7 readable Python, rule tests, YAML knowledge; no invented popularity/stock/promos | working | E1 check and explicit synthetic labels; task adds only QA observations/docs, no fabricated commercial evidence. |
| §7 obey robots, no login/captcha bypass, minimal dated snapshots | working | E1 safety tests; no denied website search request by this audit. Missing evidence stays unavailable. |


## User flows and defect deduplication

The [capture manifest](qa/2026-11-26-1337/README.md) maps all12 desktop/mobile/error
screens. All ten organiser queries,14 AC-3 phenomena, bare-server versus software,
tasks/licences, six suggestion prefixes/first letter, nonsense, empty/whitespace,
HTML-like text and malformed/repeated/omitted query parameters were attempted.
Novel values include a48-port switch and a19-device/four-year CSP renewal.
No controls exist on the actual landing: cards/licence selection, upsell/badges,
and same-query site toggle cannot be reached. Analytics/evaluation/pitch remain
absent; missing flows are never represented as successful.

Called list_tasks; saved [final board](qa/2026-11-26-1337/task-board-final.txt).
Ranking/fourcards/SKU T-1009 is now merged. Existing tasks cover API/static serving/prewarm
T-1014, evaluation/search timing T-1012, analytics T-1013, README/pitch T-1015,
independent SKU audit T-1035, genuine website cohort/screenshot T-1036,
native focus edges T-1083, raw layout punctuation T-1085, Microsoft365 and
perpetual Office qualifier specificity T-1105, vendor-prefixed switches T-1107,
baseline row validation T-1108, selected-SKU version/year selection T-1123. Audits T-1066/T-1067/T-1088/T-1090/T-1094/T-1097/T-1098
cover their published scopes; merged/completed status is in the final board. No duplicate defect is submitted.

Fresh Office2021 HomeBusiness reproduction and2024 canonical control are
retained E12. Lead message1534 explicitly assigned this case to updated T-1105.
The existing Microsoft365 issue and switch omissions are likewise already owned.
Review independently identified the retained CSP4.0-for5.0/5 failure; T-1123
already owns its product fix. Raw observations are retained unchanged; an unknown
runtime label cannot turn explicit contradictory SKU title evidence into uncertainty.
T-1082/T-1084/T-1092/T-1093 fixes are merged and are not listed as open defects.

DEFECTS: none

No product fix, test, wiring, dependency or demo-script change authored.
Only docs/STATUS.md and docs/qa/** are authored here. Upstream main integration
changes are identified separately. Raw source/index stay ignored and owned locally.
