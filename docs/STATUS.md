# Requirement evidence ledger

Demo check **T-1140**, 2026-11-26. Authority: [SPEC §§0–7](../SPEC.md);
appendices are reference material. Started clean at main
`0bdaa86f129c5139c23282986764baec3106e1bd`. Current evidence:
[manifest](qa/2026-11-26-1404/README.md).
Previous ledger is preserved as an explicitly historical
[T-1106 snapshot](qa/2026-11-26-1404/STATUS-before-T1140.txt).

**working** means observed within its stated scope; **broken** means implemented
behavior violates a requirement; **missing** means required implementation or
evidence is absent. Component success does not prove HTTP quality. Optional
missing features do not block mandatory acceptance. Website comparison and
measured revenue uplift remain unavailable.

## Current evidence and historical references

The clause tables cite this run's N1–N15 observations. Historical measurements
and conclusions remain in the archived T-1106 ledger and are not current proof.
Current manual observations are distinct from a frozen-test quality evaluation.

| ID | Current evidence | Observation and scope |
| --- | --- | --- |
| N1 | [Install](qa/2026-11-26-1404/install.log), [initial check](qa/2026-11-26-1404/check-initial.log) | Locked install succeeds; ruff and1351tests pass in95.37s. Includes merged layout, badge-capacity, baseline row/cache and focus regressions. No test authored, altered or skipped. |
| N2 | [Browser capture](qa/2026-11-26-1404/demo-observations.json), [helper](qa/2026-11-26-1404/capture_demo.py) | Actual scripts/demo.sh,12screens/59requests; desktop/mobile landing has zero inputs/buttons; search/suggest404. All official/phenomenon/intent/task/constraint/prefix and novel/empty/wrong flows attempted. Browser and server stopped/reaped. |
| N3 | [CLI and source facts](qa/2026-11-26-1404/cli-observations.json) | Smoke0; bad-port2; fixture build/bench/validation0; eval/analytics1 because modules absent. Fixture2263offers/337categories/4213999bytes; corpus635(dev466/test169). Fixture SHA33f98a92…f678 and frozen corpus SHAc8f7c5f3…239c unchanged. |
| N4 | [Full build](qa/2026-11-26-1404/full-build-observations.json), [source SHA](qa/2026-11-26-1404/source-sha256.txt), [index SHA](qa/2026-11-26-1404/index-sha256.txt) | Lead message1622 supplied durable ordinary feed and expected SHA27eaec9e…cb148; copied into owned ignored data and verified before build.33.6199s/1612152832peakRSSbytes;12538products/136040variants/12538FTSrows. Products f59dc02c…f4ab and SQLite7b1ba7d9…2e74 match independently recorded canonical hashes before use. |
| N5 | [Components](qa/2026-11-26-1404/components.json) | Genuine fixture: Astra4complements/3categories, Office2required alternatives; all five task templates and unavailable FineReader controls.20feed discounts. Catalogue/effect CLI0; financial edge inputs explicitly synthetic. No genuine competitor observations. |
| N6 | [Inventory and metric controls](qa/2026-11-26-1404/integration-audit.json) | API is now present after T-1014 integration. Eval/analytics/README/pitch/metrics/analyticsHTML remain absent; initial inventory is separately archived. Pure metric synthetic fallback exclusion and unavailable-site null controls; no measured product-quality claim. |
| N7 | [Ranked manual flows](qa/2026-11-26-1404/ranked-observations.json), [helper](qa/2026-11-26-1404/probe_rank.py) | Dated pre-T1123 public-search observations on own SHA-verified full index. Manual official/phenomenon/intent/constraint/novel cases; no frozen-test replay or tuning. Selected SKU evidence retained independently from price/URL agreement. Version/year follow-up is N15. |
| N8 | [Identity follow-ups](qa/2026-11-26-1404/final-plan-identity.json) | Own SHA-verified full catalogue; explicit suite identities, absent editions, named-software controls and punctuation-layout controls. Known remaining suite specificity is T-1105. |
| N9 | [Suggestions](qa/2026-11-26-1404/suggestion-observations.json) | Public full-catalogue prefixes, first letter, typo/layout, absent edition, nonsense/empty/wrong controls. Component content is separate from live HTTP/browser proof N11. |
| N10 | [Dated benchmark](qa/2026-11-26-1404/full-bench.json) | Earlier full-index component timing, retained at its recorded revision; no new resume timing claim. HTTP latency/frozen quality remain unavailable. Suggestion60calls/p9515.867459ms/cold28530.354667ms; search70calls/p951741.056416ms. Complete component calls on shared runner; sample/cold/warm scope in artifact. |

| N11 | [Live browser](qa/2026-11-26-1404/live-observations.json), [commercial screens](qa/2026-11-26-1404/commercial-browser-observations.json), [actual smoke](qa/2026-11-26-1404/live-smoke.log) | Integrated real demo on own full index:65screens/44nonempty UI searches +2commercialscreens;10HTTPedgeprobes. Licence option changes actual SKU/price/link, smart/site restores same query, keyboard/mobile/error recovery.0JSerrors/0horizontaloverflow. External images blocked only by QA; genuine feed-badges shown. Server stopped/reaped. |

| N12 | [Isolated smoke regression](qa/2026-11-26-1404/isolated-smoke-test.json), [mid-merge check](qa/2026-11-26-1404/check-during-merge.log) | Historical pre-T1151 failure: unchanged30s shellsmoke test consumed ambient fullindex and timed out without competing QA cold startup; exit1 after30.9512s. Reviewed T1151 now isolates genuine fixture selection; ordinary ambient-full-index check passes N14. Original cold timings remain separate N10. |

| N13 | [Integrated API/web regressions](qa/2026-11-26-1404/api-web-check.log) | Earlier integrated revision:64existing API/web tests pass in34.91s, including provenance/schema/isolation and real asset/search routes. One upstream deprecation warning. Final ordinary check is N14. |

| N14 | [Restored data verification](qa/2026-11-26-1404/resumed-data-verification.json), [ordinary check after T1151](qa/2026-11-26-1404/check-after1151.log), [final check](qa/2026-11-26-1404/check-final.log), [final provenance/hashes](qa/2026-11-26-1404/final-project-check.json) | Resume lost ignored files. Copied four ordinary files from active lead backup, independently verified expected hashes from message1799 before use;12538FTSrows/integrity=ok. Ordinary check at5080ca6 passes ruff+1649tests/220.50s. After audit-only mergefde8ab3, final ordinary check passes ruff+1679tests/171.22s (one upstream deprecation warning), with full default index present and no global fixture override. All four hashes unchanged afterward; frozen eval unchanged. |

| N15 | [Version/year and constraint follow-up](qa/2026-11-26-1404/version-refresh.json), [helper](qa/2026-11-26-1404/capture_version_refresh.py) | Actual scripts/demo.sh/full owned index at3858813:12HTTP/browser queries/12new screenshots,10distinct real cards each, no JS errors/overflow; process reaped/listener errno61. Literal CSP5.0 selects197894 explicitly5.0; CSP4.0 selects197905/match. Major-only “КриптоПро CSP версии5” still selects4.0 SKU197905/conflict ahead available5.0; decimal identity comparison does not recognize the requested major version. New unowned defect below; no false unknown/exact claim remains for it. Office2024 selects473582/yearmatch, Office2019 selects192180/yearmatch. Absent Office2021HomeBusiness selects Outlook2021/yearmatch: year fixed, suite identity still wrong T1105/T1153. Targetprocess329months/BotMek9856months incorrectly match fractional source terms; FormReturn1user/PRO32 21users remain unknown T1148. |

## Merged-feature review

Reviewed first-parent history since the previous audit, plus the latest
T-1106 merge. T-1083 adds root scroll-padding to preserve native focus outlines
without replacing the existing keyboard/heading layout. T-1085 recovers raw
punctuation keyboard keys before destructive normalization, validates a stripped
fallback, and reapplies identity/edition/OS guards to the whole corrected query.
T-1117 requires canonical/raw/repeated seat and term evidence to agree and parses
explicit duration units; it extends T-1092 rather than introducing a second
commercial gate. T-1108 rejects malformed cached result rows; T-1118 makes cache
audit rejection explicit. T-1111 reports missing/malformed optional alias knowledge
instead of silently claiming a complete index. T-1035 separates product hit rates
from actual selected-SKU compliance. T-1121 audits full-catalogue suggestions;
T-1142 fixes its historical conclusion-generation gap and is now merged. T-1120 full-index
fidelity audit was merged into this branch from main b097159. These changes
extend existing interfaces; no duplicate search engine or UI flow was introduced.
T-1014 API/shared cache replay is now integrated from main c76e0bd; T-1112
concise index CLI failures and T-1134 XML boundaries also merged. N11 exercises
actual page keyboard/mobile/search/licence behavior; no synthetic search response
was served. Initial skeleton captures remain historical. Reviewed T1151 fixture
isolation and T1123 SKU version/year evidence fixes are merged at5080ca6;
T1133 raw vocabulary census and T1158 timestamp-independent audit-test oracle
also merged. N15 distinguishes repaired literal version/year handling from remaining
term/capacity and suite-identity gaps. T1135 real-browser audit and T1146 seeded
identity-order audit merged atfde8ab3; these add independent evidence/tests, with
no runtime changes. No timeout or test is changed by this task. The
[pre-resume ledger](qa/2026-11-26-1404/STATUS-at-56d3be7.txt) preserves prior conclusions.

## SPEC §3 acceptance criteria

| Criterion | Status | Evidence / remaining work |
| --- | --- | --- |
| AC-1 | working | N7 genuine full catalogue/public search: all eight single-product targets first, Cyberprotect four category1033 products and three МТС products first. Merged official-query tests pass N1. Actual HTTP/page integration observed N11. |
| AC-2 | working | N7 full search: three bare-server forms return four complete hardware servers; four software forms return software. Source workstation/accessory negative controls pass N1. Raw ancestry is preserved, not used as identity proof. |
| AC-3 | working | All fourteen phenomenon queries return relevant expected products in top4 with mechanism explanations through full-catalogue public search N7; genuine fixture official tests N1. Page display observed N11. |
| AC-4 | working | N7 public full-catalogue search returns four distinct real products for every manual case, including nonsense, whitespace and novel values; fallback cards have honest popular/no-sales-data reasons. Entire corpus/random fixture property checks pass N1. HTTP/page assembly observed N11. |
| AC-5 | broken | N15 confirms merged T1123 repairs literal CSP5.0 selection (197894/versionmatch) and SKU year evidence. Major-only “версии5” still selects4.0/conflict ahead5.0 (new defect). Actual fractional terms falsely match329/9856months; explicit FormReturn1user and PRO32 21users remain unknown (T1148). A constrained CSP renewal selects5.0 but honestly reports durationconflict/devicesunknown/licenceunknown. Specific Kaspersky successes do not establish general compliance. Suite specificity remains T1105/T1153. |
| AC-6 | working | Final recommend() N5: Astra four products in three categories, dated sources/reasons/caveats; Office→МойОфис group:344604 and Р7 group:222227. Endpoint/category integrity tests pass N1. Task complements, not certified compatibility. Actual page display observed N11. |
| AC-7 | working | Feed, active-expiry, freshness and selected-SKU identity gates pass N1/N5. Twenty genuine fixture discounts. T-1092/T-1117 merged: explicit version/licence/edition/OS requires independent consistent SKU evidence. Commercial observations remain empty; no real competitor saving claimed. Actual page badges observed N11. |
| AC-8 | working | N9/N11 real full-catalogue prefix/layout/typo suggestions and first letter. N10 component p95=15.867459ms over60warmed calls; cold28530.354667ms separately. No HTTP p95 claim. |
| AC-9 | missing | Targets Hit@1≥0.80, Recall@4≥0.90, empty=0%, ≥4=100%, intent≥0.90 and beating both baselines are unmeasured. Frozen corpus/pure metrics work (N1/N3); manual ranked scores and component timing N7/N10 do not replace frozen-test evaluation or README/report consistency. No ≥100 genuine site test responses; comparison unavailable, not zero quality. T-1012/T-1015/T-1036. |
| AC-10 | missing | `python -m search.analytics` exits 1; no five-section HTML report to inspect. T-1013; merged catalogue/model components verified N5. |
| AC-11 | working | N11 real scripts/demo.sh serves/,/search,/suggest and assets200; real page searches, licence selection, keyboard suggestions and same-query smart/site toggle work. Site cache genuinely unavailable and honestly labelled; no invented rows. |
| AC-12 | missing | Pitch absent: no genuine server-before screenshot, solution diagram, five-minute ten-official/five-hard demo, metrics, three insights, effect model or next steps. T-1015; genuine screenshot T-1036. |
| AC-13 | missing | Locked install/demo, fetch/fixture, sources/dates and robots safeguards work (N1–N3); README ≤3-command reproduction absent. External baseline/promo/price unavailability remains explicit. T-1015/T-1036. |

## SPEC §2 feature requirements

| Feature | Overall status | Working foundation / remaining work |
| --- | --- | --- |
| F1 index | working | Streaming/grouping/JSON/FTS build implemented; resource/full-source scope stated separately at N4. |
| F2 understanding | broken | Public interpretation N7 and N8 works for organiser cases and corrected absent Common. Named-software/platform fixes verified N8. Microsoft365/perpetual Office qualifiers still widen contradictory families T-1105; T-1085 punctuation-layout fix is merged and verified; Microsoft suite and switch scope remain T-1105/T-1107. |
| F3 ranking | broken | Cards/FTS/explanations/fallback N7/N11 hold. Literal CSP5.0 and year selection repaired by merged T1123, observed N15; fractional duration falsematches/user evidence still fail T1148. Suite identity remains T1105/T1153. Price/URL agreement alone does not prove a matching licence. |
| F4 recommendations | working | Sourced cards, five task templates, feed badges and selected-SKU comparison gates work N1/N5. Response isolation T-1082 and commercial identity T-1092 are merged. Actual page attachment observed N11. |
| F5 suggestions | working | N9/N10 component scope and N11 actual browser groups/prefixes/keyboard selection. Full-index warmed p95<50ms. |
| F6 analytics | missing | Catalogue diagnostics and financial model components work N5; integrated five-section HTML missing T-1013. |
| F7 demo | working | N11 actual integrated page/API, search/suggest, licence selectors, badges/upsell, keyboard/mobile and same-query toggle; deliberate transport error and recovery observed. Genuine site cohort remains missing under F8. |
| F8 evaluation | missing | Frozen corpus, baseline acquisition/import tools and pure metrics work; integrated evaluation/reports missing T-1012; suggestion bench now works N10. |

Each row below applies its status to all listed clauses. Data-only compliance
does not imply runtime compliance.

| Requirement | Status | Evidence / limit |
| --- | --- | --- |
| F1 lxml.iterparse, full-feed memory <2GB, build <10 minutes | working | Current genuine full-source CLI N4: 33.6199 seconds and 1,612,152,832 peak RSS bytes. Parser releases XML subtrees; build resource tests pass N1. |
| F1 software group_id and hardware full-URL grouping | working | N1 real fixture grouping/round-trip tests; full-source product counts N4. |
| F1 optional hardware model families | missing | Optional family grouping absent; original full hardware URL identity preserved. |
| F1 software leaf-category name; normalized vendor with raw source retained; category ancestry and software/hardware/service type | working | N1/N3; feed.py preserves raw vendor and ancestry. Derived semantic classification is separate. |
| F1 variants: SKU, ordered repeated licence params/units, versions, price, stock, URL | working | N1/N3 real fixture round trips, mixed CSP versions retained. Zero price becomes unknown, source raw fields retained. |
| F1 aggregate minimum positive price, availability, feed discount evidence | working | N1 verifies aggregates and original oldprice/price; badge eligibility remains runtime F4. |
| F1 `python -m search.build data/feed.xml` → ignored products.json and search.sqlite3 | working | N3 fixture CLI and N4 full build; directory/JSON loading, weighted unicode61 FTS, atomic generation publication and failed-rebuild preservation tested N1. |
| F2 case, ё→е, punctuation, hyphens/spaces, join/split | working | N1/N7; T-1071 fixes attached dotted versions. CSP v5.0 preserves version5.0 plus17devices/36months/renewal. Existing normalization controls pass. |
| F2 wrong layout, RU↔EN transliteration, morphology | working | T-1085 is merged. Current N1 regression suite verifies punctuation-key recovery, ordinary punctuation fallback, preserved native identity and corrected edition/constraint handling. N8 includes genuine ht,ec-cjd/РЕБУС-СОВ positive controls and bare ht,ec/Ребус negatives. |
| F2 typed directed alias/slang/former_name/successor/alternative/compatible_with/complements with source/date/checker | working | Knowledge integrity tests N1; synthetic typos separate, no invented certified-compatibility relation. |
| F2 former names retain historical identity; successors distinct; exact ahead of typo | working | N1 exact historical, successor, fuzzy and malformed/scope evidence tests; N7 AnyDsek and exact AnyDesk. This does not establish all family-specific scope behavior below. |
| F2 thresholded fuzzy dictionary candidates over names/vendors/aliases | working | rapidfuzz cutoff and unknown suppression tested N1; empty/nonsense probes N7 have no entities. |
| F2 explicit longer edition/version/product identity and family scope exclude incidental mentions | broken | N7 excludes incidental F-Secure and narrows WindowsServer to four OS keys. N8 English Business Standard/Personal and absent Premium still expand six plans. Absent Office2021 HomeBusiness expands nineteen Office products with only year retained, no suite edition. T-1105 covers both; canonical names positive. |
| F2 product, vendor, hardware/software category and task intents from source type/tree | broken | Official/hardware/task cases work N7; named MDeamon/OPC typo and purchase-prefixed platform identity fixed by T-1084 and verified N8. Full switch scope has412 keys; three genuine vendor-prefixed switches excluded (existing audit T-1090/fix T-1107). Integrated frozen-test intent/quality remains unavailable. |
| F2 hard version/year/term/users/devices/OS/new/renewal extracted before fuzzy | working | N7 extracts CSP v5.0,36months,17devices,renewal; Office2024,13users,macOS; original constraints survive corrected absent Common. This covers numeric/OS/licence fields, not every plan identity or selected-SKU compliance. |
| F2 optional JSON-schema LLM, pluggable provider/env, timeout/rules fallback | missing | Optional provider absent. Mandatory offline/no-key rules work N1/N7. |
| F3 exact entities + weighted BM25 name>vendor>alias>category>description + fuzzy candidates | working | Merged public search uses exact/scoped entities and corrected fuzzy identities plus real weighted SQLite FTS. N7 uses the owned full index; in-memory/JSON-only/FTS controls pass N1. |
| F3 explainable exact>alias>typo>FTS>optional semantic score; intent, constraints, stock and known price components | broken | N7/N15 retain score components/reasons; T1123 literal version/year evidence fixed. N15 Targetprocess329months and BotMek9856months falsely receive durationmatch from fractional raw terms; constraint scoring still fails T1148. Optional embeddings absent. |
| F3 deduplicated products, variants within card, matching selected SKU and price “от”/unknown | broken | N7/N15 distinct keys, selected price/URL bindings and N11 visual selector work. N15 literal CSP5.0 selects real5.0; year evidence works. PRO32 21users still selects509942 (title5users)/usersunknown ahead explicit21user SKU, and FormReturn1user unknown; T1148. Suite identity T1105/T1153 also remains. |
| F3 ≥4 distinct real products for every nonempty query; exact/alternative/compatible/popular sections and reason per card | working | Public search N7 supplies at least4 distinct real cards with sections/reasons; nonsense yields popular fallback with no invented match/popularity. Separate alternatives/complements work N5; combined HTTP/page assembly observed N11. |
| F4 certified compatibility only from certificate/matrix; no “frequently bought” without order data | working | Static knowledge makes no unsupported claim N1; runtime matrix/version/platform/SKU gating tests pass N1. No order data received. |
| F4 five templates with reasons: OS/office/AV/backup, CSP/token, remote access, backup/storage, scanner/endpoint | working | Source-backed YAML, real endpoints/category membership and reason/caveat tests N1. Task suggestions do not certify installation compatibility. |
| F4 Office→МойОфис/Р7; Windows→Astra/РЕД/Альт; TeamViewer/AnyDesk→RuDesktop/RMS; FineReader→ContentReader with suitability caveats | working | Static sourced alternative knowledge N1; unavailable source products have no fabricated product IDs. Actual page alternatives observed N11. |
| F4 unavailable-product same-business-category alternatives and Astra ≥3/≥2 categories with reason/source/date | working | Public recommend() returns real deduplicated cards N5; genuine/explicitly synthetic category fallback and missing family tests N1. Actual page complements observed N11. |
| F4 “Акция” only oldprice>price>0 or dated active specials evidence; expired hidden | working | Runtime tests N1, twenty real fixture feed discounts N5. Current external promos empty; no active external offer claimed. |
| F4 ≤6 dated URL/store price observations, same article/term/devices and comparable conditions; ≤24h freshness | working | N1 test cardinality, freshness, article/count/conditions and actual SKU identity. Merged T-1092/T-1117 validate explicit configuration against all canonical/repeated SKU params/raw evidence, with explicit duration-unit conversion and reject contradiction or missing support. No qualifying genuine competitor observation exists; external prices remain empty. |
| F4 hide incomplete/stale comparisons; named-store dated N-ruble saving, no market-wide cheapest claim | working | Existing gating and T-1092 identity regressions pass N1. Missing/stale/contradictory evidence hidden; positive synthetic control retains named/date/N-ruble label. No actual competitor-saving badge claimed; feed badges are observed through real API/page N11. |
| F5 GET /suggest from first character; prefix/layout/typo; query/category/product groups with price/image | working | N9 real component fields and N11 real HTTP/browser groups for six prefixes and first character, corrected input and nonsense/empty controls. No invented price/image; external image requests blocked in QA to exercise placeholders. Suite specificity remains T-1105/T-1149. |
| F5 in-process full-index p95 <50ms | working | N10 own12538product full index,60warmed suggestion calls: p95=15.867459ms; cold28530.354667ms separate.70warmed search calls: p95=1741.056416ms. Shared runner; complete component calls, no HTTP p95. |
| F6.1 computation: SKU explosion, unknown/zero prices, truncation, duplicates, misleading branches | working | Current fixture CLI N5 explicitly identifies stratified_fixture and all denominators. Existing tests include genuine fixture and synthetic edge cases. No fresh full-catalogue diagnostics report claimed; HTML integration remains missing below. |
| F6.2 phenomenon and intent distribution | missing | Corpus exists N3; no report. Generated evaluation distribution must not be called real demand. T-1013. |
| F6.3 naive/site/ours before-after by phenomenon and ten characteristic failures | missing | No integrated evaluator/report; site baseline unavailable. T-1012/T-1013/T-1036. |
| F6.4 missing aliases/descriptions/categories and naturally unfindable products | missing | No report; T-1013. |
| F6.5 computation: 500 searches/day, 40% failures, 5–10% conversion, feed basket proxy and model caveats | working | Current fixture effect CLI N5 succeeds with explicit price denominators/scenario caveats; empty/unknown/invalid boundary probes recorded as synthetic. A scenario model, with no measured uplift claim. |
| F6 all five sections rendered into reports/analytics.html | missing | No analytics module/HTML; component JSON from catalogue/model cannot substitute for integrated report, T-1013. |
| F7 one unbuilt page with search, live suggestions, ≥4 sectioned cards, badges, reasons and upsell | working | N11 real integrated entry: ten organiser, fourteen AC-3, intent/task/novel cases;10distinct result cards for each nonempty completed UI search, sectioned upsell, reasons, sources/dates and licence selectors. N11 commercial screenshots show genuine feed badges and Office alternatives. |
| F7 same-query cached site/our-search toggle | working | N11 astra linux remains unchanged across smart→site→smart. Missing genuine cache displays unavailable with zeroobservations; smart restores real results. Current API provenance/schema/isolation controls are in project suite. Successful genuine saved-site replay remains unavailable evidence, not zero quality. |
| F7 demo launches, prints actual address and scenario, forwards host/port, smoke exits once | working | N11 actual uvicorn uses a valid custom loopback port, prints address/scenario and serves the real page/API. Socket-free actual smoke exits0. Initial N2/N3 captures describe the historical skeleton. No server left running. |
| F8 ≥400 query/target key-or-category/intent/phenomenon/dev-test/rationale rows | working | 635 frozen rows and schema/label checks N1/N3; curated/generated, not customer logs. |
| F8 all ten organiser, “18 stress”, names/brands, deterministic typo/layout/translit, slang/rename, category/task/no-answer coverage | working | Corpus/freeze tests N1; 70-case supplemental challenge separate. Manifest resolves ambiguous “18 stress” reference as ten organiser + eight feed-profile cases. |
| F8 hash/family split, test frozen before tuning, sourced general aliases | working | Frozen hashes N3, generator/challenge checks N1. No tuning or label changes by this task. Unverified proposed vocabulary remains distinguishable. |
| F8 pure Hit@1, Recall@4, nDCG@10, MRR, empty/≥4 rates, intent, p95 and phenomenon grouping calculations | working | T-1038's independent hand-ranked synthetic metric tests pass N1: dedup before cutoffs, unavailable/empty/no-answer/category denominators explicit. Recall@4 is binary acceptable-target success, not set recall. |
| F8 strict retrieval quality before fallback padding | working | N6 one-shot synthetic boundary: expected product only in relevant:false fallback yields Hit/Recall/nDCG/MRR=0 while four_card_rate=1. Strict and unflagged baseline controls yield 1; unavailable site yields null/zero coverage. T-1047 fix is merged, previous defect closed. |
| F8 actual integrated search/suggest p95, relevance, cardinality/intent and phenomenon report | missing | Public search/suggest bench N10 works after rank merge. Integrated evaluator/phenomenon report and HTTP timing remain absent. No frozen-test quality claim. T-1012. |
| F8 naive substring baseline; ≥100 cached frozen-test website responses mapped conservatively by name | missing | Baseline safety/import/audit tooling works N1; genuine 0/169 responses and no original screenshot. Adapter/evaluation T-1012; lawful manual acquisition T-1036. |
| F8 eval CLI prints table/writes reports/metrics.md; README generated numbers equal report under test | missing | Eval exit 1 N3; README/metrics report absent N6. T-1012/T-1015. |

## SPEC §§0–1, 4–7 and evidence constraints

| Requirement | Status | Evidence / limit |
| --- | --- | --- |
| §0 semantic hardware intent and slang/typos, useful upsell/promo/alternatives, ≥4 products | working | N7/N11 public and real-browser official/phenomenon/intent/manual flows return≥4distinct real products; Astra complements, Office alternatives and feed badges visible. Specific suite/selected-SKU failures remain broken under F2/F3/AC5. |
| §0 pitch evidence: live suggestions/cards/reasons, before-after against site/substring, five-section analytics/effect model | missing | F5–F8/AC-8–12 above; no product-quality or revenue claim. |
| §1.1 genuine dated feed, scripted fetch, ignored raw/index/cache; committed fixture ≤5MB | working | N1/N3 and N4; prior source/fixture replay retained in previous QA evidence. No invented catalogue rows. |
| §1.2 ten organiser targets by product_key, Cyberprotect/category scope and МТС vendor; real selected SKU URL | working | N7 full-catalogue public search hits all10 targets; selected real SKU URLs/prices agree with variants. No guessed canonical URL substituted. |
| §1.3 robots, ≥2s shared request interval, dated cache, atomic queued captcha/429 stop, no login/captcha bypass | working | Existing baseline safety/concurrency tests N1; this audit used loopback only, no automated store /search/. Saved policy is not a new live-policy check. |
| §1.3 cached snapshot provenance remains verifiable before replay | working | T1093/T1108/T1014 share installed baseline_cache validator; current API/capture regressions cover rawhash/source/query/date/folder containment, malformed rows and genuine denials. N11 missing cache honestly unavailable. Synthetic regression observations are not genuine website measurements. |
| §1.3 genuine site responses/manual fallback and dated public vendor/compatibility/register sources | missing | Genuine site cohort/screenshot absent T-1036. Knowledge source/date integrity passes N1; marketing is not compatibility certification or register proof. External promo/price arrays empty. |
| §4 Python≥3.12, uv/ruff/pytest; lxml/FastAPI/uvicorn/rapidfuzz/pymorphy3/PyYAML; SQLite, no DB service/Docker | working | Locked install/check N1; Python3.15 satisfies >=3.12, required dependencies and SQLite installed. No DB service/Docker. FastAPI API and actual uvicorn demo integrated and exercised N11. |
| §4 source, scripts, knowledge/data/tests layout; network-free offline check | working | Ordinary offline check with full default index passes N14 after reviewed T1151 genuine-fixture isolation. Full source/index retained and hashes unchanged; task edits no test or timeout. Required missing modules/reports remain explicitly missing in their rows. |
| §4 deterministic fixture includes all mandatory organiser SKUs, server/laptop/storage scopes, AC-3 and root strata | working | Independent actual-XML scope/membership/corruption tests N1; N3 checksum/provenance. Storage scope is 43 equipment rows + 8 options, not 51 complete systems. |
| §4 optional LLM enrichment cached in knowledge with llm/date/human review | missing | Optional enrichment absent; no enrichment or human verification fabricated. Rules work without keys N7. |
| §4 optional downloaded-at-build embeddings, no model/network in tests, use only if dev/test improves | missing | Optional feature absent; no semantic uplift claim. |
| §5 26–27 foundations/eval baseline/Q&A; 28 understanding/rank; 29 upsell; 30 UI/analytics; 01 final metrics/pitch | missing | Staged deliverables incomplete above; these are future milestones, not proof of completion. |
| §5 freeze 2026-12-01 18:00 UTC / 21:00 MSK; pitch 2026-12-02 | working | Deadline recorded; no freeze/delivery completion claimed ahead of time. |
| §6 seven Q&A questions: logs, orders/carts, competitor permission, LLM/keys, weights/demo format, target validation, catalogue completeness | working | [qa.md](qa.md) retains all seven, explicitly unanswered. No messages sent or answers/data/permission invented. |
| §7 frozen evaluation/baselines before tuning; each improvement measured dev/test; README numbers only from generated report | missing | Frozen corpus precedes rank, but integrated evaluation/metrics/README absent T-1012/T-1015. |
| §7 per-result reason and per-relation/badge source/date, honest exact/alternative/compatible/popular sections | working | N7 ranked cards carry sections/reasons/components; N5 relation/badge source/date evidence. Fallback explicitly lacks sales evidence. Combined real page observed N11. |
| §7 readable Python, rule tests, YAML knowledge; no invented popularity/stock/promos | working | N1 check and explicit synthetic labels; task adds only QA observations/docs, no fabricated commercial evidence. |
| §7 obey robots, no login/captcha bypass, minimal dated snapshots | working | N1 safety tests; no denied website search request by this audit. Missing evidence stays unavailable. |



## User flows and defect deduplication

The [capture manifest](qa/2026-11-26-1404/README.md) maps every reached screen.
All ten organiser queries, fourteen AC-3 phenomena, bare-server/software forms,
tasks/licences, six prefixes/first character, nonsense, empty/whitespace, HTML-like
input, repeated/omitted query parameters, malformed encoding and invalid limit
were attempted. Novel inputs include48-port and D-Link24-port switches,
a19-device/four-year CSP renewal and a seven-device/three-year antivirus.
After main integration, N11 reaches the actual search controls, cards, licence
selection, upsell/source/date/badges, keyboard/mobile suggestions and same-query
site toggle. Genuine site cache is absent: its unavailable screen is captured.
Transport failure was deliberately induced by aborting one browser request;
the real error UI and successful recovery were captured without fabricated data.
Initial twelve skeleton screens remain dated historical evidence. In N11,
suggestion/recommendation counts count retained DOM nodes even when their
containers are hidden; screenshots and interaction outcomes establish visibility.
No external image or product-page network availability is claimed.

Called list_tasks; [initial board](qa/2026-11-26-1404/task-board-initial.txt) and
final board in the manifest preserve deduplication. API/static serving T-1014 is merged;
evaluation T-1012, analytics T-1013, README/pitch T-1015 and genuine website
cohort/screenshot T-1036 cover the remaining absent reports/evidence. Microsoft suite identities
T-1105, vendor-prefixed switches T-1107, qualified unavailable identity T-1153,
independent SKU refresh T-1125 and search latency T-1132 have open owners.
T-1112 concise CLI errors, T-1142 audit conclusions, T-1123 literal SKU version/year
selection, T-1135 browser validation and T-1151 smoke-test isolation are merged;
the30s timeout remains unchanged. T-1148 owns reproduced fractional-term/user-SKU evidence.
Merged focus/layout/cache/capacity fixes are not
listed as open defects. No product fix, test, dependency, wiring or demo-script
change is authored here; only docs/STATUS.md and docs/qa/**.

DEFECT: Major-only version request picks a different major version: with the genuine full index, run scripts/demo.sh and search “КриптоПро CSP версии 5”. Group22268 selects SKU197905 explicitly4.0, versionconflict, although the same catalogue’s “крипто про csp 5.0” selects explicit5.0 SKU197894/versionmatch. Major-only5 should prefer an available5.x SKU over4.x while retaining honest uncertainty about unspecified minor releases. See N15/refresh-02.png; no open task covers major-only numeric version matching after T1123 merged.
