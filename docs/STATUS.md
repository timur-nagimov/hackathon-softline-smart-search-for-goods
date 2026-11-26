# Requirement evidence ledger

Demo check **T-1041**, 2026-11-26. Authority: [SPEC §§0–7](../SPEC.md).
Reference appendices add no requirements. Started with a clean working tree at
main `215944d2a062d5db4db5bff51c74c972137ad766` on the assigned branch.
Previous demo checked main `2a4955c`; its preserved evidence is
[here](qa/2026-11-26-1207/README.md).
Final checked product revision: `beac4c3761018bf2b318aea2fe07a2ecbf9604d9`, incorporating main `dce2fc272138192e55799c13d368742616c78723`.
Current evidence and reproduction: [QA manifest](qa/2026-11-26-1225/README.md).

**working** means the stated scope was observed; **broken** means an implemented
entry point violates the requirement; **missing** means implementation or required
evidence is absent. Data, interpreter, ranking and HTTP claims have separate scopes.
Optional features marked missing do not block mandatory acceptance.
AC-6 and AC-7 work through public component entry points; end-to-end search
remains incomplete. Passing component tests do not establish search quality. No site comparison, search/suggest p95 or measured business uplift
is available.

## Evidence and integration history

| ID | Command / artifact | Observed result and limit |
| --- | --- | --- |
| E1 | `bash scripts/install.sh`; `bash scripts/check.sh` | Locked install exit 0; ruff passed; **362 tests passed in 20.15s**, Python 3.15.0. Includes real fixture and explicitly synthetic tests; no runtime quality claim. |
| E2 | [Playwright capture](qa/2026-11-26-1225/capture_demo.py) and [observations](qa/2026-11-26-1225/demo-observations.json) | Real `scripts/demo.sh --host 127.0.0.1 --port 0`; eight screenshots, 55 endpoint probes. Landing 200, no input/button; all search/suggest probes 404. Both desktop/mobile and error screens inspected. Server process group stopped and reaped. |
| E3 | [CLI probe and facts](qa/2026-11-26-1225/cli-observations.json) | Smoke prints landing response 200 and exits. Bad port exits 2. Fixture index build succeeds. Eval/bench/analytics each exit 1, module absent. Fixture validation and baseline help succeed; help does not prove genuine website import. |
| E4 | E3 independent XML/CSV inspection | Fixture **2,263 offers / 337 categories / 4,213,999 bytes**, SHA256 `33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678`, matches provenance. Corpus **635 rows: dev 466 / test 169**, SHA256 `c8f7c5f369a0f205c0f1249d47795555e2fd85c5c251f5383abcd9296884239c`. |
| E5 | [Interpreter probe](qa/2026-11-26-1225/probe_understanding.py), [fixture](qa/2026-11-26-1225/fixture-understanding.json) / [full-source observations](qa/2026-11-26-1225/full-understanding.json) | 53 official/phenomenon/intent/novel/empty/wrong inputs through public `understand()`. Organiser entity resolution and hardware/software intents work; scope failures detailed below. These are interpreter observations, not ranked results or HTTP metrics. |
| E6 | [Final module inventory](qa/2026-11-26-1225/module-inventory.json) | Rank, suggest, API, eval, analytics and bench absent; recommend/badges/catalog_audit/effect and static web assets now present. README, pitch and generated reports absent. Promo/price arrays remain empty honestly. |
| E7 | `bash scripts/fetch_data.sh`; [full build](qa/2026-11-26-1225/full-build-observations.json) | Genuine 291,988,701-byte feed, independently matching source SHA256 `27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148`. Build exit 0, **31.92s / 1,599,045,632 peak RSS bytes (<2GB)**; **12,538 unique products / 136,040 variants / 12,538 FTS rows**; 4,413 software and 8,125 hardware products. Real CSP 4.0/5.0 variants retained. |
| E8 | Final `git fetch origin main`; `git merge origin/main`; [check.log](qa/2026-11-26-1225/check.log) | Merged main `dce2fc2` at local `beac4c3`; ruff and **547 tests passed in 11.92s**. Final browser recapture still eight screens / 55 search-suggest 404 probes, server reaped. Earlier UI-only merge passed 364 tests. Live serving remains T-1014. |
| E9 | [Final component probe](qa/2026-11-26-1225/new-components.json), [helper](qa/2026-11-26-1225/probe_new_components.py) | Genuine fixture: Astra four related products / three categories; Office two required alternatives; CSP/token; novel unavailable FineReader PDF17→ContentReader; incidental, empty and nonsense requests return no fabricated relations. Twenty genuine discounted variants return feed-evidenced badges. Full-index effect/catalogue CLI outputs plus explicitly synthetic model empty/invalid boundaries recorded. |

Reviewed first-parent merges since the previous demo's checked main:
T-1007 (`c45ad62`), T-1029 (`2d624a0`), T-1027 (`31a0ecf`),
T-1008 (`1eea4a1`) and T-1038 (`215944d`).
Feed/build contracts align: JSON products plus SQLite FTS5, source ancestry retained.
Interpreter category entities supply resolved keys separately from feed categories;
rank must consume them conservatively. Commercial import is offline and validates
dated originals; it adds no eligible evidence by itself. Pure metrics distinguish
unavailable observations from observed empty rankings and use explicit denominators.
No duplicate runtime search UI exists. Newly observed interpreter family/edition
scope failures mean the semantic-scope standing rule is not fully implemented.
Final merge additionally includes T-1037 static UI (`9f03018`), T-1042 catalogue
diagnostics (`f91227a`), T-1010 recommendations/badges (`56ba7d5`) and T-1043
financial model (`dce2fc2`). E8/E9 verify these additions. They expose component
entry points and static assets, while the live demo still serves the skeleton.
Interpreter/build/metrics code is unchanged by this final merge; earlier evidence
for those components retains its original revision rather than being relabelled.

## SPEC §3 acceptance criteria

| Criterion | Status | Evidence / remaining work |
| --- | --- | --- |
| AC-1 | missing | All ten organiser HTTP queries return 404 (E2). Interpreter resolves the expected entity/scope (E5), including four Cyberprotect keys/category 1033 and МТС vendor; no ranked first product. T-1009/T-1014. |
| AC-2 | missing | Interpreter distinguishes three bare-server and four software expressions (E5), excludes explicit workstation identities; no ranked top four or HTTP response. T-1009. Raw “Rack-серверы” ancestry is not semantic identity proof. |
| AC-3 | missing | All fourteen required phenomenon inputs probed (E2/E5); mechanisms present in interpreter but no top-four cards or displayed explanation. Family alias contamination also observed below. Ranking T-1009. |
| AC-4 | missing | 404 for nonempty, nonsense, novel, empty and wrong inputs (E2). No ≥4 distinct sectioned/explained products or honest popular fallback. T-1009/T-1014. |
| AC-5 | missing | CSP 5.0/4.0, year, term, devices/users, OS and new/renewal extraction work in E5. No selected-SKU card, suitable-price proof or ordering; T-1009, independent compliance T-1035. Product-year labels alone do not certify SKU rights. |
| AC-6 | working | Final recommend() E9: Astra four products in three categories, dated sources/reasons/caveats; Office→МойОфис group:344604 and Р7 group:222227. Endpoint/category integrity tests pass E8. Task complements, not certified compatibility. Display integration remains F7/T-1014. |
| AC-7 | working | E8 runtime gating tests cover positive feed discounts, active/expired promos, article/configuration/conditions/freshness and missing evidence; E9 twenty genuine fixture discount badges. External examples in tests are labelled synthetic; current external arrays remain empty. API attachment/display remains F7/T-1014. |
| AC-8 | missing | All six prefixes plus one character, empty and wrong prefix return 404 (E2); bench absent (E3). No full-index suggestion p95. T-1011. |
| AC-9 | missing | Targets Hit@1≥0.80, Recall@4≥0.90, empty=0%, ≥4=100%, intent≥0.90 and beating both baselines are unmeasured. Frozen corpus and pure metric calculations work (E1/E4); no end-to-end evaluator, ranked scores, timing or README/report consistency. No ≥100 genuine site test responses; comparison unavailable, not zero quality. T-1012/T-1015/T-1036. |
| AC-10 | missing | `python -m search.analytics` exits 1; no five-section HTML report to inspect. T-1013; merged catalogue/model components verified E9. |
| AC-11 | broken | Demo starts and root responds, but no search control/toggle and `/search`, `/suggest` 404. Eight screenshots E2. T-1014 (static UI T-1037 merged). |
| AC-12 | missing | Pitch absent: no genuine server-before screenshot, solution diagram, five-minute ten-official/five-hard demo, metrics, three insights, effect model or next steps. T-1015; genuine screenshot T-1036. |
| AC-13 | missing | Locked install/demo, fetch/fixture, sources/dates and robots safeguards work (E1–E4); README ≤3-command reproduction absent. External baseline/promo/price unavailability remains explicit. T-1015/T-1036. |

## SPEC §2 feature requirements

| Feature | Overall status | Working foundation / remaining work |
| --- | --- | --- |
| F1 index | working | Streaming/grouping/JSON/FTS build implemented; resource/full-source scope stated separately at E7. |
| F2 understanding | broken | Normalization, entities, constraints and intents implemented; family/edition scope violations remain. |
| F3 ranking | missing | No rank module or scored/product cards; T-1009. |
| F4 recommendations | working | Sourced recommendation and selected-variant badge entry points/tests verified E8/E9; no live UI attachment yet. |
| F5 suggestions | missing | No suggest/bench module, T-1011. |
| F6 analytics | missing | Catalogue diagnostics and financial model components work E9; integrated five-section HTML missing T-1013. |
| F7 demo | broken | Skeleton launches; static UI exists but is not served, API integration T-1014. |
| F8 evaluation | missing | Frozen corpus, baseline acquisition/import tools and pure metrics work; integrated CLI/reports/bench missing, T-1012. |

Each row below applies its status to all listed clauses. Data-only compliance
does not imply runtime compliance.

| Requirement | Status | Evidence / limit |
| --- | --- | --- |
| F1 lxml.iterparse, full-feed memory <2GB, build <10 minutes | working | Production parser releases XML subtrees; E1 parser/build resource tests. Full-source measurement E7. |
| F1 software group_id and hardware full-URL grouping | working | E1 real fixture grouping/round-trip tests; full-source product counts E7. |
| F1 optional hardware model families | missing | Optional family grouping absent; original full hardware URL identity preserved. |
| F1 software leaf-category name; normalized vendor with raw source retained; category ancestry and software/hardware/service type | working | E1/E3; feed.py preserves raw vendor and ancestry. Derived semantic classification is separate. |
| F1 variants: SKU, ordered repeated licence params/units, versions, price, stock, URL | working | E1/E3 real fixture round trips, mixed CSP versions retained. Zero price becomes unknown, source raw fields retained. |
| F1 aggregate minimum positive price, availability, feed discount evidence | working | E1 verifies aggregates and original oldprice/price; badge eligibility remains runtime F4. |
| F1 `python -m search.build data/feed.xml` → ignored products.json and search.sqlite3 | working | E3 fixture CLI and E7 full build; directory/JSON loading, weighted unicode61 FTS, atomic generation publication and failed-rebuild preservation tested E1. |
| F2 case, ё→е, punctuation, hyphens/spaces, join/split | working | E1 normalize/interpreter tests and E5 split-name examples; dotted versions preserved. |
| F2 wrong layout, RU↔EN transliteration, morphology | working | E1/E5: фыекф дштгч, мдаемон, анидеск, серверы/сервера/ноутбуки. |
| F2 typed directed alias/slang/former_name/successor/alternative/compatible_with/complements with source/date/checker | working | Knowledge integrity tests E1; synthetic typos separate, no invented certified-compatibility relation. |
| F2 former names retain historical identity; successors distinct; exact ahead of typo | working | E1 exact historical, successor, fuzzy and malformed/scope evidence tests; E5 AnyDsek and exact AnyDesk. This does not establish all family-specific scope behavior below. |
| F2 thresholded fuzzy dictionary candidates over names/vendors/aliases | working | rapidfuzz cutoff and unknown suppression tested E1; empty/nonsense probes E5 have no entities. |
| F2 explicit longer edition/version/product identity and family scope exclude incidental mentions | broken | E5: `офис 365` includes third-party F-Secure Elements for Microsoft 365 as a family product; `Astra Linux Common Edition` redirects to Special Edition in fixture where Common is absent. Same failures on all 12,538 full-source products (E5); [identity audit](qa/2026-11-26-1225/family-catalog-audit.json) confirms Common Edition absent and F-Secure belongs to security, not Office. |
| F2 product, vendor, hardware/software category and task intents from source type/tree | working | E1/E5 includes official queries, servers versus server software, laptop, switch and office task; resolved hardware candidate count is not catalogue completeness or top-four proof. |
| F2 hard version/year/term/users/devices/OS/new/renewal extracted before fuzzy | working | E5 novel CSP 4.0 / 36 months / 21 devices / renewal and Office / 18 months / 7 users / macOS / new; no claim about downstream SKU selection. |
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
| F4 ≤6 dated URL/store price observations, same article/term/devices and comparable conditions; ≤24h freshness | working | Empty array and strict offline importer E1; runtime helper gating E8. No actual qualifying comparison observation; live UI attachment remains F7. |
| F4 hide incomplete/stale comparisons; named-store dated N-ruble saving, no market-wide cheapest claim | working | Runtime helper tests E8 enforce full evidence and conservative gating; selected-SKU attachment still T-1014. External comparison fixtures are synthetic; no real competitor saving claimed. |
| F5 GET /suggest from first character; prefix/layout/typo; query/category/product groups with price/image | missing | E2 all prefix cases 404; T-1011/T-1014. |
| F5 in-process full-index p95 <50ms | missing | Bench absent E3; no fixture timing substituted. T-1011. |
| F6.1 computation: SKU explosion, unknown/zero prices, truncation, duplicates, misleading branches | working | Full-source catalogue audit CLI E9, declared full_catalog with source metadata and explicit denominators; tests E8 include genuine fixture and synthetic edge cases. HTML integration remains missing below. |
| F6.2 phenomenon and intent distribution | missing | Corpus exists E4; no report. Generated evaluation distribution must not be called real demand. T-1013. |
| F6.3 naive/site/ours before-after by phenomenon and ten characteristic failures | missing | No integrated evaluator/report; site baseline unavailable. T-1012/T-1013/T-1036. |
| F6.4 missing aliases/descriptions/categories and naturally unfindable products | missing | No report; T-1013. |
| F6.5 computation: 500 searches/day, 40% failures, 5–10% conversion, feed basket proxy and model caveats | working | Full-index effect CLI E9 uses 136,040 variant rows, 55,771 known positive prices, explicit recovery sensitivity/formulas; unknown-price money unavailable and invalid inputs rejected. It is a scenario model, not measured uplift. |
| F6 all five sections rendered into reports/analytics.html | missing | No analytics module/HTML; component JSON from catalogue/model cannot substitute for integrated report, T-1013. |
| F7 one unbuilt page with search, live suggestions, ≥4 sectioned cards, badges, reasons and upsell | missing | Static UI and synthetic asset/contract tests merged T-1037 at E8; live entry still landing with no controls. Serving/integration T-1014. |
| F7 same-query cached site/our-search toggle | missing | No toggle/cache cohort, E2. T-1014/T-1037/T-1036; unavailable must not become zero-quality site results. |
| F7 demo launches, prints actual address and scenario, forwards host/port, smoke exits once | working | E2 ephemeral port and E3 smoke/bad-port validation. No server left running. |
| F8 ≥400 query/target key-or-category/intent/phenomenon/dev-test/rationale rows | working | 635 frozen rows and schema/label checks E1/E4; curated/generated, not customer logs. |
| F8 all ten organiser, “18 stress”, names/brands, deterministic typo/layout/translit, slang/rename, category/task/no-answer coverage | working | Corpus/freeze tests E1; 70-case supplemental challenge separate. Manifest resolves ambiguous “18 stress” reference as ten organiser + eight feed-profile cases. |
| F8 hash/family split, test frozen before tuning, sourced general aliases | working | Frozen hashes E4, generator/challenge checks E1. No tuning or label changes by this task. Unverified proposed vocabulary remains distinguishable. |
| F8 pure Hit@1, Recall@4, nDCG@10, MRR, empty/≥4 rates, intent, p95 and phenomenon grouping calculations | working | T-1038's independent hand-ranked synthetic metric tests pass E1: dedup before cutoffs, unavailable/empty/no-answer/category denominators explicit. Recall@4 is binary acceptable-target success, not set recall. |
| F8 strict retrieval quality before fallback padding | broken | [Synthetic integration spot-check](qa/2026-11-26-1225/metrics-integration.json) returns quality=1 when the only expected product has relevant:false. Display cardinality correctly stays four. Already owned T-1047, excluded from new defects. |
| F8 actual integrated search/suggest p95, relevance, cardinality/intent and phenomenon report | missing | No engine/eval/bench E3/E6; no measured catalogue-quality score. T-1012/T-1011. |
| F8 naive substring baseline; ≥100 cached frozen-test website responses mapped conservatively by name | missing | Baseline safety/import/audit tooling works E1; genuine 0/169 responses and no original screenshot. Adapter/evaluation T-1012; lawful manual acquisition T-1036. |
| F8 eval CLI prints table/writes reports/metrics.md; README generated numbers equal report under test | missing | Eval exit 1 E3; README/report absent E6. T-1012/T-1015. |

## SPEC §§0–1, 4–7 and evidence constraints

| Requirement | Status | Evidence / limit |
| --- | --- | --- |
| §0 semantic hardware intent and slang/typos, useful upsell/promo/alternatives, ≥4 products | missing | Component understanding exists; complete ranked user response absent. F2 scope broken; F3/F4 missing. |
| §0 pitch evidence: live suggestions/cards/reasons, before-after against site/substring, five-section analytics/effect model | missing | F5–F8/AC-8–12 above; no product-quality or revenue claim. |
| §1.1 genuine dated feed, scripted fetch, ignored raw/index/cache; committed fixture ≤5MB | working | E1/E4 and E7; prior source/fixture replay retained in previous QA evidence. No invented catalogue rows. |
| §1.2 ten organiser targets by product_key, Cyberprotect/category scope and МТС vendor; real selected SKU URL | missing | Target labels and interpreter resolution work; ranked identity/selected URL unverified, T-1009. No guessed canonical URL substituted. |
| §1.3 robots, ≥2s shared request interval, dated cache, atomic queued captcha/429 stop, no login/captcha bypass | working | Existing baseline safety/concurrency tests E1; this audit used loopback and authorized Google feed only, no automated store /search/. Saved policy is not a new live-policy check. |
| §1.3 genuine site responses/manual fallback and dated public vendor/compatibility/register sources | missing | Knowledge provenance works E1, but genuine site cohort/screenshot absent T-1036. Marketing does not certify compatibility or registry status. |
| §4 Python≥3.12, uv/ruff/pytest; lxml/FastAPI/uvicorn/rapidfuzz/pymorphy3/PyYAML; SQLite, no DB service/Docker | working | pyproject/lock/install/check E1; Python 3.15.0. Installed FastAPI does not imply implemented API routes. |
| §4 source, scripts, knowledge/data/tests layout; network-free offline check | working | E1 and shared architecture; runtime modules/reports still missing are explicitly itemized. |
| §4 deterministic fixture includes all mandatory organiser SKUs, server/laptop/storage scopes, AC-3 and root strata | working | Independent actual-XML scope/membership/corruption tests E1; E4 checksum/provenance. Storage scope is 43 equipment rows + 8 options, not 51 complete systems. |
| §4 optional LLM enrichment cached in knowledge with llm/date/human review | missing | Optional enrichment absent; no enrichment or human verification fabricated. Rules work without keys E5. |
| §4 optional downloaded-at-build embeddings, no model/network in tests, use only if dev/test improves | missing | Optional feature absent; no semantic uplift claim. |
| §5 26–27 foundations/eval baseline/Q&A; 28 understanding/rank; 29 upsell; 30 UI/analytics; 01 final metrics/pitch | missing | Staged deliverables incomplete above; these are future milestones, not proof of completion. |
| §5 freeze 2026-12-01 18:00 UTC / 21:00 MSK; pitch 2026-12-02 | working | Deadline recorded; no freeze/delivery completion claimed ahead of time. |
| §6 seven Q&A questions: logs, orders/carts, competitor permission, LLM/keys, weights/demo format, target validation, catalogue completeness | working | [qa.md](qa.md) retains all seven, explicitly unanswered. No messages sent or answers/data/permission invented. |
| §7 frozen evaluation/baselines before tuning; each improvement measured dev/test; README numbers only from generated report | missing | Frozen corpus precedes rank, but integrated evaluation/metrics/README absent T-1012/T-1015. |
| §7 per-result reason and per-relation/badge source/date, honest exact/alternative/compatible/popular sections | missing | Static knowledge provenance works E1; no results or badges exist. T-1009/T-1010/T-1014. |
| §7 readable Python, rule tests, YAML knowledge; no invented popularity/stock/promos | working | E1 check and explicit synthetic labels; task adds only QA observations/docs, no fabricated commercial evidence. |
| §7 obey robots, no login/captcha bypass, minimal dated snapshots | working | E1 safety tests; no denied website search request by this audit. Missing evidence stays unavailable. |

## User flows, new defects and deduplication

The [eight captures](qa/2026-11-26-1225/README.md) cover every reachable screen:
desktop/mobile landing, ignored root query and shared error state, including
empty/wrong inputs. All ten organiser searches, fourteen phenomenon cases, hardware
versus software, task/licence inputs, nonsense fallback and all six suggestion
prefixes were attempted. Licence selection, upsell, badges and site toggle stop at
missing search controls/routes. Analytics/eval/pitch have no generated screen.
Missing flows are not successful walkthroughs.

Called `list_tasks` and read T-1009/T-1011/T-1035/T-1047 contracts. Existing owners cover
rank/≥4 cards/selected licence (T-1009), runtime recommendations/gating (T-1010),
suggestions/bench (T-1011), evaluator/baselines (T-1012), analytics (T-1013/T-1042/
T-1043), API/UI integration (T-1014; static UI T-1037 merged), README/pitch (T-1015), SKU audit (T-1035), genuine
site responses/original screenshot (externally blocked T-1036). These are excluded
from new-defect submission. Merged T-1007/T-1008/T-1010/T-1029/T-1037/T-1038/T-1042/T-1043 are component work,
not currently open implementation tasks. T-1047 already owns excluding relevant:false fallback from metric quality and is also excluded from new defects.

Interpreter observations and exact new-defect deduplication are recorded in the
QA manifest. They must not be represented as ranked top-one results.
No product fix, test, wiring or change outside the task's allowed paths was made.
