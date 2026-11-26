# External Knowledge for Softline Smart Search

Research date: **2026-11-26**. Market: Russian business software licences and IT hardware. This is a research and implementation brief, not a measured analysis of Softline search logs.

## Evidence and scope

The catalogue size (~200,000 items), traffic (~500 searches/day), the 414-result «сервер» failure, ten target URLs, and the minimum of four products are **organiser inputs supplied in the request**, not independently measured facts. Product availability, prices and vendor packaging can change. A source's publication date is given where established; otherwise the date means “consulted on 2026-11-26”, not “published today”. Search-index extracts may be older than the research date.

References such as [S01] link directly to public sources. The source register below supplies dates and limitations. **Verified** means the cited source supports the particular fact; it does not mean that every product is sold by Softline or that a licence is valid for a particular customer. **Proposed** means our design or a deliberately constructed test query. No frequency claim is made for proposed spelling/slang examples. No private APIs, logins, keys or `.env` files were used. Direct HTTP requests were limited to small `robots.txt` samples; content research used public web search and page reads. No catalogue or forum was bulk downloaded.

The central design decision is to keep distinct relations: `alias_of`, `misspelling_of`, `former_name_of`, `successor_to`, `alternative_to`, and `compatible_with`. A synonym is not a licence upgrade; compatibility is not evidence of sales co-occurrence.

## 1. Query phenomena and concrete examples

### 1.1 Russian jargon and slang — 24 examples

These are **candidate dictionary entries**, not a claim that all occur in this store's traffic. `F` marks directly observed forum/community vocabulary: «антивирь» occurs in an iXBT comment; «проц» and «видюха» occur in an iXBT forum FAQ. The sources establish usage, not frequency or product suitability. [S01][S02] `B` marks vocabulary explicitly supplied in the brief. `P` marks a proposed entry needing a second usage source or subsequent query-log confirmation before promotion to a verified production synonym.

| Query | Proposed interpretation | Evidence / constraint |
|---|---|---|
| антивирь | Antivirus category | F, B; not automatically Kaspersky. [S01] |
| антивирусник | Antivirus category | P; retain OS and device-count filters. |
| каспер | Kaspersky vendor / antivirus family | P; do not choose consumer vs business edition silently. [S08] |
| доктор веб | Dr.Web brand candidate | P; verify official entity before enabling. |
| винда | Windows OS | B; edition and commercial rights remain unresolved. |
| виндоза | Windows OS | P; no automatic Windows Server expansion. |
| офис | Office suites; often Microsoft Office candidate | B; also a generic workplace intent. [S06][S12][S13] |
| ворд | Word / word-processing task | P; exact Microsoft app and alternatives are different result groups. [S06] |
| эксель | Excel / spreadsheet task | P; preserve explicit Microsoft intent. [S06] |
| пдф-редактор | PDF editing category | P; distinguish viewing, editing and OCR. [S24] |
| бэкап | Backup software | P; vendor itself uses «Бэкап» in product names. [S17] |
| удалёнка | Remote access OR remote-work tools | P; offer category choices. [S14][S18] |
| железо | Hardware | P; broad category, not a product. |
| сервак | Server hardware OR a server application | P; needs context. |
| системник | Desktop system unit | P; not just the chassis. |
| ноут | Notebook | P; preserve model and configuration. |
| видюха | Graphics card | F; not a display. [S02] |
| проц | CPU | F; not a whole computer. [S02] |
| оперативка | RAM | P; capacity, generation and ECC matter. |
| мать | Motherboard in hardware context | P; extremely ambiguous without context. |
| винт | HDD / disk drive candidate | P; not a guaranteed SSD synonym. |
| ссд | SSD | P; mixed Cyrillic/Latin candidate. |
| бесперебойник | UPS | P; load and runtime still required. |
| сетевуха | Network adapter | P; not router or switch. |

**Collection rule:** store the short expression, canonical entity/category, source URL, observed date, relation type, confidence, locale and context. Do not import entire posts, author profiles or signatures. Vendor pages verify product identity; forums establish how people refer to it. Three observed words do not validate the other proposed entries.

### 1.2 Transliteration and keyboard-layout errors — 24 examples

The first 12 are proposed phonetic/transliteration candidates. The last 12 are **deterministic US QWERTY ↔ Russian ЙЦУКЕН keyboard transformations**, mechanically checked during this research. These are test fixtures, not externally observed misspellings. Canonical targets are grounded in vendor sources [S03][S06][S08][S09][S14][S17][S19][S20][S21]; «астра линукс» and «мдаемон» were also supplied by the organisers.

| Query | Candidate target | Important distinction |
|---|---|---|
| астра линукс | Astra Linux | Edition unresolved. |
| astra linuks | Astra Linux | Transliteration candidate. |
| касперски | Kaspersky | Vendor, not one SKU. |
| kasperskiy | Kaspersky | Transliteration candidate. |
| майкрософт офис | Microsoft Office | Version/edition unresolved. |
| kriptopro | КриптоПро | Brand candidate. |
| крипто про си эс пи | КриптоПро CSP | Product, not JCP or NGate. |
| энидеск | AnyDesk | Canonical product name. |
| anydesk для бизнеса | AnyDesk, commercial intent | Preserve the commercial constraint. |
| мдаемон | MDaemon | Official vendor gives pronunciation “M-Day-mon”. [S19] |
| кибер бэкап | Кибер Бэкап | Backup family, not all Киберпротект products. |
| макс патрол | MaxPatrol | Family ambiguity: EPP / SIEM / VM. [S21] |
| фыекф | astra | Layout, not phonetic transliteration. |
| лфызукылн | kaspersky | Layout. |
| цштвщцы | windows | Layout. |
| щаашсу | office | Layout. |
| фтнвуыл | anydesk | Layout. |
| скнзещзкщ | cryptopro | Layout. |
| ьвфуьщт | mdaemon | Layout. |
| дштгч | linux | Layout. |
| cthdth | сервер | Reverse layout. |
| yjen,er | ноутбук | The comma is the key for «б»; preserve it until candidate generation. |
| rfcgthcrbq | касперский | Reverse layout. |
| rhbgnj | крипто | Reverse layout; still an incomplete brand/product phrase. |

**Proposed handling:** preserve the original query; generate a small number of alternatives; accept a correction only when it leads to a known entity or materially better catalogue match. Do not keyboard-convert every mixed-language query: `Astra Linux 1.8`, `CSP 5.0`, `DDR5` and `1С` are legitimate mixed/alphanumeric strings. Display «Возможно, вы искали …» when ambiguous.

### 1.3 Vendor and product typos — 20 examples

These are **synthetic errors modelling deletion, insertion, transposition, doubled letters and character confusion**. They should be called a robustness set, not “the top real typos”. The canonical names come from [S03][S06][S08][S09][S14][S17][S19][S20][S21]. Edit-distance and trigram recovery are supported by documented search implementations. [S40][S43][S44]

| Synthetic query | Expected candidate | Error / guard |
|---|---|---|
| astr linux | Astra Linux | Missing letter. |
| astra linxu | Astra Linux | Transposition. |
| астар линукс | Astra Linux | Transposition. |
| kaspersy | Kaspersky | Missing letter. |
| kapersky | Kaspersky | Missing letter. |
| kasperskky | Kaspersky | Repeated letter. |
| касперсикй | Касперский | Transposition. |
| micorsoft office | Microsoft Office | Transposition. |
| microsoft ofice | Microsoft Office | Missing letter. |
| microsoft offcie | Microsoft Office | Transposition. |
| widnows | Windows | Transposition. |
| windwos | Windows | Transposition. |
| anydsek | AnyDesk | Transposition. |
| anydesck | AnyDesk | Insertion. |
| crypropro csp | КриптоПро CSP | Wrong character. |
| криптопор csp | КриптоПро CSP | Transposition. |
| mdaemom | MDaemon | Wrong final character. |
| кибер бекапп | Кибер Бэкап | Spelling variant plus repetition. |
| maxpatroll | MaxPatrol | Repeated letter; family still ambiguous. |
| сканнер вс | Сканер-ВС | Repeated letter and separator variant. |

**Proposed guardrails:** exact article number and product-name matches precede fuzzy matches; permit conservative fuzziness on long name tokens, not version numbers, prices, quantities or short codes. `CSP 4.0` must not be corrected to `5.0`; `R7` must not become `R9`; `10 ПК` must not become `100 ПК`. Meilisearch explicitly allows disabling typo tolerance on selected words/attributes, and Typesense documents special handling for identifiers. [S43][S44]

### 1.4 Abbreviations and version shorthand — 20 examples

This is a proposed interpretation table anchored to published names/editions, not a list of unconditional synonyms. Microsoft documents separate perpetual Office and subscription products; КриптоПро distinguishes releases and server licensing; Positive Technologies documents several MaxPatrol products. [S06][S07][S09][S10][S21]

| Query | Interpretation | Required constraint / ambiguity |
|---|---|---|
| 365 | Microsoft 365 candidates | Organiser preference: Family; retain business alternatives. |
| office 365 | Microsoft 365 / remaining Office 365 plans | Not all Office 365 plans were renamed. [S23] |
| m365 | Microsoft 365 | Proposed abbreviation; family not edition. |
| 2024 | Version/year facet | Too broad without a product. |
| office 2024 | Office 2024 family | Home vs Home & Business vs other channels. |
| h&b 2024 | Office Home & Business 2024 | Proposed shorthand; commercial-use edition. [S06] |
| home 2024 | Office Home 2024 candidate | Do not silently substitute Home & Business. [S06] |
| SE | Special Edition with Astra context | Outside that context, ambiguous. [S03] |
| astra 1.8 | Astra Linux release 1.8 | Preserve release and security configuration. [S04][S12] |
| csp | КриптоПро CSP in crypto context | Also a generic acronym elsewhere. |
| csp 5.0 | КриптоПро CSP 5.0 | Version is mandatory. |
| csp 5 r3 | КриптоПро CSP 5.0 R3 | Release distinction preserved. [S10] |
| КС3 | Crypto security-class facet | Not a product name or a substitute for КС1. [S09] |
| KSOS | Kaspersky Small Office Security | Proposed dictionary expansion. [S08] |
| KES | Kaspersky Endpoint Security candidate | Do not equate to KSOS. [S08] |
| EPP | Endpoint protection platform | Category; MaxPatrol EPP only with brand context. [S21] |
| SIEM | Security monitoring category | Not the same SKU as endpoint protection. [S21] |
| R7 | Р7-Офис candidate | Also occurs in hardware identifiers; require context. [S13] |
| 10 ПК 1 год | Device count=10, term=1 year | Structured constraints, not extra keywords. |
| 1 ТБ NVMe | Storage capacity + interface/protocol intent | Keep exact manufacturer part number if supplied. [S35][S36] |

### 1.5 Split, merged and punctuated words — 16 examples

All left-hand forms are proposed normalization tests; official spellings on the right are supported by [S03][S06][S09][S13][S14][S17][S18][S19][S20][S21]. Keep the original string for display. Normalize separators for retrieval without destroying the tokenization of model numbers.

| Query | Canonical candidate |
|---|---|
| крипто про | КриптоПро |
| крипто-про csp | КриптоПро CSP |
| cryptopro csp5.0 | КриптоПро CSP 5.0 |
| crypto pro | КриптоПро |
| кибербэкап | Кибер Бэкап |
| кибер-бэкап | Кибер Бэкап |
| кибер протект | Киберпротект |
| astralinux | Astra Linux |
| astra-linux | Astra Linux |
| any desk | AnyDesk |
| m daemon | MDaemon |
| max patrol | MaxPatrol family |
| сканер вс | Сканер-ВС |
| р7 офис | Р7-Офис |
| мтслинк | МТС Линк |
| microsoftoffice2024 | Microsoft Office 2024 |

### 1.6 Brand and product renames — 12 concrete mappings

Historical aliases need direction, effective date and scope. These are documented relationships, unlike the synthetic typo tables. A rename of a company does not rename every historical SKU it sold.

| Historical query | Current destination / relation | Evidence and boundary |
|---|---|---|
| Акронис Инфозащита | Киберпротект; company rename | Effective 2021-10-18, documented in distributor MONT's announcement of 2021-11-01. This is the Russian company, not a claim that global Acronis renamed itself. [S16] |
| Webinar / Webinar.ru | МТС Линк; brand transition | Vendor announcement says 2023-10-19; previous Webinar Group products are under МТС Линк. [S18] |
| Alt-N Technologies | MDaemon Technologies; company rename | Vendor explicitly states its former name. [S19] |
| Office 365 Business Essentials | Microsoft 365 Business Basic | Vendor naming table; keep licence attributes. [S22] |
| Office 365 Business Premium | Microsoft 365 Business Standard | Especially important: old “Premium” does not mean new “Premium”. [S22] |
| Office 365 Business | Microsoft 365 Apps for business | Vendor naming table. [S22] |
| Microsoft 365 Business | Microsoft 365 Business Premium | Historical product-name transition; distinguish generic “Microsoft 365 for business”. [S22] |
| Office 365 ProPlus | Microsoft 365 Apps for enterprise | Effective 2020-04-21 in Microsoft documentation. [S25] |
| Azure Active Directory / Azure AD | Microsoft Entra ID | Vendor naming guidance; not a rename of on-premises Active Directory. [S26] |
| Kaspersky Internet Security | Kaspersky Standard; migration path | Vendor offers transition; not proof all licence terms/features are identical. [S27] |
| Кибер Бэкап Персональный | Кибер Бэкап Старт; successor candidate | Vendor describes consolidation of two earlier products; not a universal entitlement to upgrade. [S28] |
| Кибер Бэкап Малый бизнес | Кибер Бэкап Старт; successor candidate | Same documented consolidation; inspect current licensing. [S28] |

**Acronis → Кибер Бэкап needs a qualified edge.** Historical reporting quotes the company describing «Кибер Бэкап» as formerly «Акронис Защита Данных». [S29] Use that exact former product name as a historical alias, with the secondary-source flag. Broad `Acronis` should offer the historical Russian product family and an explicitly labelled alternative, not rewrite all Acronis True Image / Cyber Protect / cloud licences as the same SKU. Current Киберпротект product pages establish the current portfolio. [S17]

**Why «мтс» leads to `/webinar/`.** The supplied catalogue target is a retained vendor URL; the vendor's 2023 rebranding explains the semantic bridge `МТС Линк ↔ Webinar`. [S18] It does not prove that every “МТС” query means conferencing, or that this is the canonical URL on the vendor's own site. Store the legacy Softline URL separately from the display name. Suggestions should show «МТС Линк — встречи и вебинары (ранее Webinar)».

**Two dangerous false renames:** ABBYY FineReader → ContentReader is an alternative relationship, not an unconditional alias; Content AI's FAQ calls FineReader a product of international ABBYY. [S24] MaxPatrol EPP, SIEM and VM coexist in the vendor documentation and are different products. [S21]

### 1.7 Generic intents requiring category understanding — 20 examples

These are proposed judgement-set queries. Interpretations are design choices to validate with the organiser; cited product/compatibility sources justify candidate categories, not measured buying behaviour.

| Query | Retrieval intent | Constraint or clarification |
|---|---|---|
| сервер | Hardware servers first; expose “ПО для серверов” scope | Do not rank an incidental description mention above product type. |
| серверная операционная система | Server OS | Here software is the primary intent. |
| сервер для 1С на 20 пользователей | Server hardware + sizing workflow | Do not promise performance from user count alone. |
| почтовый сервер | Mail-server software; possible hardware ambiguity | MDaemon is a software candidate. [S19] |
| ноутбук для бухгалтера | Notebook hardware / office workload | Budget, applications, OS and peripherals matter; no invented universal minimum. |
| компьютер для дизайнера | Workstation / graphics workload | Ask workload, monitor and budget before hard filtering. |
| антивирус для 10 компьютеров | Business endpoint protection | Count, OS, term, server coverage. [S08] |
| антивирус для линукс сервера | Linux server protection | Never recommend a Windows-only desktop licence as exact match. |
| замена microsoft office | Alternative office suites | МойОфис / Р7-Офис candidates; test documents/macros. [S12][S13] |
| российская замена windows | Russian desktop OS alternatives | Astra / РЕД ОС / Альт; application and device compatibility. [S03][S05][S12] |
| аналог anydesk | Remote-support alternatives | RuDesktop and RMS candidates; concurrency and platform filters. [S14][S15] |
| резервное копирование сервера | Backup software + storage need | Physical/virtual machine, OS and application coverage. [S17] |
| бэкап виртуальных машин | Virtual infrastructure backup | Hypervisor and workload-specific compatibility. [S17] |
| электронная подпись для торгов | Signing workflow | CSP, token and certificate are different components. [S09][S11] |
| vpn для филиалов | Business VPN infrastructure | Network topology and vendor compatibility, not consumer VPN by default. [S30] |
| удалённый доступ без облака | On-premises remote administration | Hosting model is a hard constraint. [S14] |
| сканер уязвимостей | Security scanning software | Distinguish from document scanners; Сканер-ВС candidate. [S20] |
| сканер документов с распознаванием | Scanner hardware + OCR software | Hardware and software are separate result sections. [S24] |
| бесперебойник для сервера | UPS hardware | Load, connectors, form factor and runtime; verify selected model. |
| офис без подписки для бизнеса | Perpetual commercial office licence | Distinguish Office Home & Business from subscriptions and home-only editions. [S06][S07] |

**Proposed category scoring:** exact entity/part-number match → product type and title → attributes → validated aliases → description. For generic requests, route by category and purpose before semantic ranking. Baymard's research specifically describes irrelevant-category pollution and the usefulness of suggested category scopes. [S38]

### 1.8 Preserve the organiser's ten target answers

These links and expected mappings are **brief-provided acceptance fixtures**, not independently verified stock or canonical-URL claims. Use an explicit `catalogue_entity_id → destination_url` table; a model must not invent URLs.

| Input | Target path at `https://store.softline.ru` | Interpretation guard |
|---|---|---|
| astra linux | `/astralinux/astra-linux-special-edition/` | Fixture chooses SE; generic query could otherwise mean several editions. |
| Microsoft Office для дома и бизнеса | `/microsoft/microsoft-office-dlya-doma-i-biznesa-2024/` | Fixture chooses 2024; retain explicit older versions when requested. |
| kaspersky small office security | `/kaspersky/kaspersky-small-office-security/` | Exact family before other Kaspersky products. |
| крипто про csp 5.0 | `/kripto-pro/cryptopro-csp/` | Product page may contain several licence variants. |
| anydesk | `/anydesk/anydesk/` | Exact product before alternatives. |
| кибер бэкап | `/cyberprotect/?filter[category][]=1033` | Category-filter destination, not one product SKU. |
| сканер-вс | `/npo-echelon/eshelon-skaner-vs/` | Security software, not scanner hardware. |
| мтс | `/webinar/` | Catalogue-specific prior; explain former brand. |
| max patrol | `/positive-technologies/maxpatrol-endpoint-protection-platform/` | Fixture chooses EPP; show other MaxPatrol products as distinct choices. |
| 365 | `/microsoft/microsoft-365-for-family/` | Fixture chooses Family; not evidence of suitability for all business requests. |

Keep this small acceptance set separate from a held-out evaluation. Passing ten aliases is necessary but does not establish good search over 200,000 items.

## 2. Verified external sources and permitted acquisition

### 2.1 Public source inventory

“Public” below means readable without an account in the observed page or public search extract. It **does not mean open-licensed**. `No grant verified` means that the pages examined did not establish a reusable dataset or scraping licence; it is not a legal finding that permission is absent everywhere. Product EULAs usually govern the software, not copying the website. Use a few attributed facts and links for this demo; obtain an appropriate feed/licence before building a replicated commercial catalogue. The legal distinctions are supported by [S54][S55][S56].

| Source | Useful knowledge | Access and observed format | Terms / reuse status |
|---|---|---|---|
| Astra Linux product site and Ready for Astra docs [S03][S04] | Official editions; OS/software/hardware compatibility programme | Public HTML documentation; links to software/hardware catalogues and certificates. Linked `astra.ru` catalogue pages timed out during this run. | No open-data grant verified. `astralinux.ru/robots.txt` allows general pages but excludes `/api/` and press-filter queries. Use individual certificates, version-scoped. |
| BaseALT compatibility policy [S05] | What “compatible” means and who supports it | Public HTML; partner compatibility evidence | No bulk-reuse grant verified. A partner relationship alone is not certification of every combination. |
| Microsoft product and naming documentation [S06][S07][S22][S23][S25][S26] | Editions, subscription vs perpetual, former names | Public HTML; no account needed for documentation | No catalogue-republication grant verified. Use canonical names/facts and links; public documentation does not prove availability or licensing rights in Russia. |
| Kaspersky official product/migration pages [S08][S27] | Small-business plans, protected-device scope, predecessor migration | Public HTML; dynamic pricing/selectors possible | No bulk-reuse grant verified. Preserve plan, period and customer conditions; never treat a download as a purchased licence. |
| КриптоПро product/compatibility/token pages and price PDF [S09][S10][S11][S31] | CSP 5.0 releases, workstation/server distinction, token pairing, licence nomenclature | Public HTML and publicly linked PDF; no authenticated downloads needed | `robots.txt` requests a 10-second crawl delay and excludes login/search/download-account paths. No broad data licence verified. The 2026 price PDF says prices exclude VAT and other indirect taxes. |
| МойОфис support [S12] | OS requirements by component/version | Public HTML; detailed PDF manuals linked elsewhere | No open-data grant verified. Use exact product documentation; generic requirements are not a blanket compatibility certificate. |
| Р7-Офис product site [S13] | Desktop/server offerings, editors and platforms | Public HTML; public support docs | No bulk-reuse grant verified; robots excludes internal Bitrix, login and action/filter parameters. |
| RuDesktop [S14] and RMS [S15] | Remote-control functionality, deployment and licensing dimensions | Public HTML; RuDesktop partner page explains concurrent-connection vs managed-device licensing | No open-data grant verified. Partner registration is unnecessary; do not submit forms or collect personal data. |
| Киберпротект [S17][S28] | Current backup/storage/DLP product families; documented successor relationships | Public HTML; public manuals exist | No bulk-reuse grant verified. Robots has many route exclusions; check the exact URL, not just the domain. |
| МТС Линк help [S18] | Webinar rebranding and product scope | Public HTML announcement | No open-data grant verified. Robots excludes some help articles; the cited rebranding article is not among the listed exclusions inspected. |
| MDaemon official site and partner list [S19] | Former Alt-N name, pronunciation, product identity; legacy Softline partner URL | Public HTML | No bulk-reuse grant verified. A partner listing is evidence of a listed relationship, not current stock or price. |
| НПО Эшелон [S20]; Positive Technologies docs [S21] | Сканер-ВС and distinct MaxPatrol products | Public HTML documentation and release notices | No bulk-reuse grant verified. Product lifecycle matters: Эшелон announced end of sales of certified Сканер-ВС 5/6 from 2025-09-08. [S20] |
| Content AI [S24] | PDF/OCR alternative to ABBYY/Adobe; explicit product distinction | Public HTML FAQ and customer case | No bulk-reuse grant verified. Vendor replacement claims are candidate evidence, not independent equivalence tests. |
| Russian software register [S32] | Record identifier, software name, rights holder, class, inclusion/status information | Official public register is identified by statute; direct HTML timed out and local robots fetch failed TLS verification in this environment | **No working public API, CSV export or dataset reuse terms verified.** Do not invent endpoints, disable TLS validation or treat a mirror as authoritative. Use a few manually verifiable record links if access becomes available. |
| Vendor/distributor partner pages [S16][S19] | Historical naming announcements and channel relationships | Public HTML | Attribute the distributor when it is the source; no blanket compatibility or resale-rights inference. |
| iXBT community/forum [S01][S02] | Real shorthand vocabulary | Public indexed text; a few snippets only | No dataset licence verified. Avoid bulk crawling, user identifiers and post redistribution; forum assertions cannot certify product compatibility. |

**Register interpretation:** inclusion helps establish Russian origin/status within the register's legal framework; it does not establish feature parity with Office, interoperability with Astra, hardware origin, or blanket eligibility in every procurement. Article 12.1 identifies the register and the origin effect. Product-level alternatives still need functional comparison. [S32]

**Open data conclusion:** the official pages are useful as public evidence, but this research did not verify an unrestricted open dataset for vendor catalogues or the software register. Open-source search engines/model weights have separate licences, documented in section 5. They are not licences for the websites being indexed.

### 2.2 Minimal evidence records

Proposed records for a small curated knowledge base:

```text
Alias:
  surface, canonical_entity_id, relation_type, language, context_category,
  source_url, source_date, observed_at, evidence_status, confidence

Compatibility:
  product_a, version_a, edition_a, product_b, version_b, edition_b,
  architecture, certified_configuration, certificate_url, certificate_date,
  observed_at, evidence_status

Alternative:
  source_product, candidate_product, matched_use_case,
  supported_platforms, known_gaps, migration_requirements, source_url
```

“Unknown” must remain unknown. A missing version field is not a wildcard. Expire/review assertions after product changes. Prefer a vendor support matrix or certificate to a marketing phrase; preserve contradictory evidence for review.

### 2.3 Acquisition policy for the demo

Proposed limit: 30–50 manually selected product/compatibility/name records, plus 6–10 price observations total. Start from specific known URLs. Check `robots.txt` and the exact path; obey stricter site terms and crawl delays; use an honest agent string, cache once, and stop on 403, 429, CAPTCHA or repeated failures. Do not traverse faceted navigation, enumerate record IDs, reverse-engineer private endpoints, rotate proxies or bypass login/TLS problems. Robots rules are expressly not access authorization. [S54]

Direct robots observations on **2026-11-26**: Astra, МТС Линк help, КриптоПро, МойОфис, Р7, RuDesktop, Allsoft, Syssoft, NIX, Citilink, DNS, Softline and Softmagazin returned HTTP 200; Softkey timed out; the register failed certificate verification. These are access observations, not permissions. Allsoft requests `Crawl-delay: 3`, disallows `/search/` and many query-parameter URLs; NIX excludes several price-export/internal paths; DNS excludes certain collection/description paths. For Citilink and other sites with user-agent-specific groups, evaluate the applicable group before retrieval. Recheck before any later collection.

## 3. Cross-sell and import-substitution patterns

### 3.1 Evidence labels instead of invented buying behaviour

Use three separate labels:

1. **«Совместимо с выбранной конфигурацией»** — exact certificate/support-matrix evidence exists.
2. **«Может понадобиться для вашей задачи»** — proposed complementary workflow; explain why and what remains to check.
3. **«Часто покупают вместе»** — only after actual order/basket evidence establishes co-purchase. None was supplied or collected here.

Ready for Astra tests software and hardware; BaseALT defines compatibility in terms of reproducible functioning and partner support. Neither is a transaction dataset. [S04][S05] A sensible category bundle is therefore a recommendation hypothesis, not a measured market basket.

### 3.2 Eight useful bundle patterns

| Starting intent | Proposed complement | Evidence and required checks |
|---|---|---|
| New Windows office workplace | Commercial office suite + endpoint protection + backup | Microsoft defines Office Home & Business; Kaspersky defines small-business coverage. Verify all selected OS versions and avoid duplicating built-in backup features. [S06][S08] |
| Russian desktop workplace | Astra Linux / РЕД ОС / Альт + МойОфис or Р7-Офис | МойОфис publishes Linux support/requirements; Р7 lists Linux platforms. Exact edition/component/version still required. [S12][S13] |
| New server | Appropriate server OS + backup + compatible storage/UPS | Astra's [OpenYard announcement](https://astralinux.ru/press-center/rasshiryaya-ekosistemu-astra-linux-popolnila-spisok-sovmestimogo-oborudovaniya-serverom-ot-openyard/) covers RS202A with Astra Linux 1.8; it does not cover every OpenYard server. [S04] Backup is a separate use-case recommendation. [S17] |
| Signing and electronic document workflow | КриптоПро CSP + compatible Рутокен + certificate/service as needed | КриптоПро documents the token integration; choose exact token model, driver, OS and licence. Do not imply a token includes a certificate or that every bundle needs another CSP licence. [S09][S10][S11] |
| Remote support | RuDesktop or RMS + appropriate administration/security setup | RuDesktop's [partner product descriptions](https://rudesktop.ru/prd/) distinguish concurrent remote connections from managed-device licensing; RMS documents administration functions. [S14][S15] |
| Remote branch workplace | OS + office + endpoint protection + backup + business VPN + remote support | **Architecture template**, not one pre-validated bundle. ViPNet materials describe a client within a ViPNet network; signing software is not automatically a VPN substitute. [S30] Validate every pair. |
| Backup purchase | Storage target + sufficient capacity + restore/testing service | Киберпротект separates backup and storage products. Avoid claiming all combinations are certified. [S17] |
| Vulnerability management | Сканер-ВС or another appropriate scanner + separately scoped endpoint protection | The scanner and EPP solve different documented functions; do not present both as interchangeable antivirus licences. [S20][S21] |

**Promotion handling:** Allsoft published real Windows/Office + Kaspersky bundles, but the [examined offer](https://allsoft.ru/offers/vmeste-vygodno-kaspersky-microsoft/) explicitly ended **2026-01-31**. It is evidence that such merchandising exists, not a live promotion on the research date. [S33] Store `starts_at`, `ends_at`, eligible SKUs, quantity, customer type, combinability and source. Never let a promotion override relevance or compatibility.

### 3.3 Alternatives: match the job, disclose the gaps

| Original request | Candidate alternatives | Evidence | Questions before calling it equivalent |
|---|---|---|---|
| Microsoft Office | МойОфис; Р7-Офис | Vendor documentation establishes office applications and supported OS platforms. [S12][S13] | DOCX/XLSX/PPTX fidelity on the customer's files; macros/add-ins; mail/calendar; desktop vs web; concurrent collaboration; subscription/perpetual rights. These are proposed evaluation dimensions. |
| Windows desktop | Astra Linux; РЕД ОС; Альт Рабочая станция | Official Linux vendor/product/compatibility sources. [S03][S05][S57] | Windows-only applications, device drivers, authentication/domain integration, architecture and certified build requirements. Do a migration check, not a string replacement. |
| Windows Server | Relevant server editions of Astra / РЕД ОС / Альт | Vendor compatibility and component requirements distinguish server use. [S05][S12][S57] | Application roles, hypervisor, database, backup agents, client access and operational support. |
| TeamViewer / AnyDesk | RuDesktop; RMS Удаленный доступ | RuDesktop explicitly positions itself as a replacement; RMS documents remote administration. [S14][S15] | Attended/unattended access, OS coverage, self-hosting, sessions, file transfer, auditing and licensing unit. Russian-register status must be checked per product/version; do not infer it from Russian-language marketing. |
| ABBYY FineReader / Adobe Acrobat | ContentReader PDF | Vendor FAQ and deployment case identify this as an alternative. [S24] | OCR languages, PDF editing, batch processing, signature workflows and target OS. |
| Historical Акронис Защита Данных request | Кибер Бэкап family, with history explanation | Historical company statement in reporting plus current vendor portfolio. [S29][S17] | Backup-format migration, restore testing, protected workload, support and entitlement; no automatic licence transfer claim. |
| An unavailable named antivirus | Other products in the same business protection category | Kaspersky's own comparison shows distinct business tiers, not universal equivalence. [S08] | OS, devices/users, servers, central management, term, initial purchase vs renewal. |

Keep the originally requested product visible as unavailable when that is the catalogue state. Label alternatives with a concrete reason: «Альтернатива для редактирования документов; поддержку ваших макросов нужно проверить». A register entry may support a “Russian software” label once verified; it cannot support “identical replacement”. [S32]

### 3.4 Satisfying “at least four products” honestly

Proposed response layout: **exact matches → suitable alternatives → complementary products**, with a clear label on every card. Deduplicate by product/licence identity. Preserve hard constraints in the primary result group. For a unique product, one exact card plus three relevant, real catalogue alternatives/complements is more honest than four fabricated exact matches.

For `сервер`, choose four actual server-hardware records if the organiser's dataset contains them; software belongs below in a separate complement group. For `CSP 5.0`, do not count an incompatible server licence or a token as another exact workstation licence. If the available dataset contains fewer than four defensible products, disclose the shortage and show a labelled broadened selection; do not fabricate stock, prices or URLs. The requirement is impossible to satisfy truthfully with four distinct products when fewer than four exist in the eligible dataset. Build demo coverage from the supplied catalogue before the presentation.

## 4. Competitor price comparison

### 4.1 Public price sources actually found

The values below are **illustrative public-page observations**, not synchronized live quotes, recommendations to buy, or evidence that Softline is cheaper. Search-index freshness, location, customer type and VAT were not normalized. Use these pages to select demo pairs and recheck permitted public pages before making a badge.

| Store/source | Public evidence | Comparability and acquisition limits |
|---|---|---|
| Softmagazin | КриптоПро CSP 5.0 page lists `CR-PRO-2` annual workstation licence at 1,850 RUB; `CR-PRO-1` workstation at 3,700 RUB; server `CR-PRO-3` at 70,000 RUB. [S34] | Excellent demonstration of why family-name equality is insufficient. Match the exact article, term, platform/security class and tax basis. Public HTML; robots obtained. No reuse licence verified. |
| NTS Soft | Public dedicated CSP 5.0 page states a perpetual licence at 3,800 RUB. [S37] | Potential independent software quote; full article, tax, platform and customer terms need verification. Do not compare to the annual 1,850 RUB licence. Public HTML/search evidence; robots/terms not audited in this run, so no automated sample proposed yet. |
| Allsoft | Public KSOS page shows multiple licence variants and a 5,243 RUB starting value; Office catalogue also shows prices. [S33] | Useful structural/reference source, **not automatically an independent competitor**. Softline's corporate history records the launch of Allsoft. [S58] Verify current ownership/legal seller before calling it competitive evidence. A starting price is not a ten-device quote. |
| Citilink | Public Samsung 990 PRO `MZ-V9P1T0BW` listing shows 25,990 RUB and a separate 25,900 RUB club price. [S35] | Hardware article is a strong match key; choose the ordinary price, region, delivery and warranty consistently. Public pages can be dynamic; do not use internal price APIs. |
| DNS | Public page identifies the same Samsung `MZ-V9P1T0BW`; indexed related-product view displays 26,899 RUB. [S36] | Same manufacturer code supports a candidate pair, not a complete comparison. Region, stock, seller warranty and time remain unresolved. Public HTML; robots obtained. |
| NIX | Public indexed price/benchmark pages expose manufacturer part numbers and price ranges for that SSD. [S59] | Candidate hardware source; avoid excluded export/internal-price routes and distinguish regional domains. No normalized price observation retained here. |
| Syssoft; Softkey | Syssoft robots was readable; Softkey robots timed out. | No sufficient current comparable product-price page verified in this run. Do not list them as validated price feeds or pretend a blocked request succeeded. |

**Vendor price anchor:** КриптоПро's dated 2026-10-02 PDF is useful for licence nomenclature, but explicitly excludes VAT/other indirect taxes. Retail totals cannot be compared to it without normalization. It is a vendor list price, not a competitor offer. [S31]

### 4.2 A comparable SKU is a structured record

Proposed software key:

```text
vendor + product + edition + version/release + security class
+ manufacturer article + platform + licence channel
+ new/renewal/upgrade + term + devices/users/servers/cores/concurrent sessions
+ quantity tier + commercial/education/government eligibility + region
+ support entitlement + VAT/tax basis
```

Proposed hardware key: manufacturer part number + exact configuration (CPU/RAM/storage) + form factor/interface + factory bundle + condition + warranty + region + seller + delivery/stock state + tax basis. A matching laptop family name is not a matching configuration. For SSDs, do not merge 1 TB/2 TB or heatsink/no-heatsink variants merely because both are “990 PRO”. [S35][S36]

Store a proposed price observation as:

```text
source_url, seller, observed_at, source_freshness, currency,
manufacturer_article, normalized_configuration, quantity,
price_amount, tax_basis, mandatory_fees, delivery,
eligibility_conditions, stock_state, evidence_status
```

Unknown fields block an exact-price badge. Quantity pricing may have minimum packs; dividing a ten-device pack by ten does not make it purchasable as one seat. An upgrade/renewal price requires the qualifying prior entitlement. The public CSP and KSOS listings illustrate distinct articles/terms and purchase variants. [S33][S34]

### 4.3 Legal and ethical boundaries

This is a cautious demo collection policy, not a legal conclusion that “small scraping is always permitted”. Russian Civil Code article 1334 protects substantial database extraction; article 1335.1 describes limited exceptions, source attribution for public reuse, and restrictions on repeated extraction of small parts that harms normal exploitation. There is no universal safe number of rows. [S55] Do not assume a commercial hackathon deployment qualifies for an educational/noncommercial exception.

The advertising law prohibits misleading/non-objective comparisons and inaccurate price information; competition law separately addresses improper comparisons. A bare “cheaper than competitors” claim without comparable terms and dated evidence is risky. [S56] Public access and robots compliance are separate from copyright, database rights and contractual permission. Robots itself is not authorization. [S54]

Operationally: extract only a few factual fields and the source link, not photos, descriptions, reviews or personal data; honour robots and explicit restrictions; stop at access controls; make one cached pass instead of polling. If reuse terms are unclear, show an internal research comparison or a link-out; do not publish a competitor badge until the evidence and permitted use are settled.

### 4.4 Recommended minimal demo

1. Choose **three exact products** present in the organiser's catalogue: two software licences with known manufacturer articles and one hardware part number. If their attributes are incomplete, use fewer real comparison pairs instead of guessing.
2. Select **two independent permitted public sellers per product**: at most six observations, with up to four additional checks for ambiguities. Allsoft can be a reference but should not be presumed independent of Softline.
3. Record both Softline and competitor conditions at the same demo refresh. Use RUB, identical quantities, comparable tax/delivery basis and ordinary eligible prices. Mark cached/indexed-only values as unsuitable for a live badge.
4. Show a dated statement only where all fields agree: «На 26.11.2026 дешевле предложения магазина X на N ₽; одинаковый артикул, срок и число устройств; условия». Here `N` is computed from actual observations, not the unsynchronized prices in this report.
5. Hide the badge for stale, unavailable, renewal-only, conditional-club or incomplete records. Suggested demo freshness threshold: 24 hours, a project choice rather than a legal standard. Do not claim “lowest market price” from two stores.

Formula: `saving = comparable_competitor_total − comparable_softline_total`; percent denominator is the competitor total. Show only a positive, evidence-backed difference. A static JSON snapshot is sufficient; a live scraping service adds little value in five days.

## 5. Autocomplete, search quality and prototype components

### 5.1 Useful Russian autocomplete

Baymard finds that autocomplete helps users form better queries and discover category scopes; its public research includes product-type, feature, compatibility and natural-language searches. [S38][S39] The following is a proposed Softline design, not a measured optimum:

| Suggestion group | Example for `сер…` / `крипто…` | Required contents |
|---|---|---|
| Query completion | «сервер для офиса», «серверная ОС» | Completed phrase; highlight the distinguishing completion, not only repeated prefix. |
| Category scope | «Серверы — оборудование», «Операционные системы для серверов» | Visible breadcrumb and category identifier. |
| Exact product | «КриптоПро CSP 5.0 — 1 рабочее место, 1 год» | Real product name, edition/licence scope, current price or “по запросу”, destination and availability. |
| Correction / alias | «Астра Linux — по запросу “фыекф”» | Explain correction; preserve ability to search original text. |

Proposed budget: around 6–8 visible suggestions across groups; 150–250 ms debounce; cancel stale requests; handle arrows/Enter/Escape and keyboard focus. These numbers are prototype targets to test, not sourced industry laws. Do not call suggestions “popular” without real aggregated usage. Avoid publishing personal/free-text query history.

Russian handling: normalize case and Unicode; generate `ё/е` variants for retrieval while preserving display spelling; handle mixed-script lookalikes only in validated names/codes (`CSP` vs `СSP`, Latin `C` vs Cyrillic `С` in `1C/1С`); use morphology for generic nouns, preserve brand/version tokens. Autocomplete's prefix index is separate from full-query fuzzy correction: do not repeatedly “correct” an unfinished product name.

For `мт…`, show the former-brand explanation. For `365`, surface the organiser's Family destination alongside clearly labelled other editions when appropriate. For `скан…`, offer “Сканеры документов” and “Сканеры уязвимостей”. A product suggestion without an exact selected licence should say «от …» only when that minimum is genuine and its scope is visible.

### 5.2 Evaluation protocol and metrics

Proposed initial set: **140 unique queries**, covering all seven phenomena above and their intersections. Keep the organiser's ten queries as acceptance cases; use the other 130 for development/held-out evaluation, grouping variants of the same product so that almost identical typos do not leak across splits. A concrete split is 70 development + 60 held-out, plus the separate ten acceptance cases. Include ambiguous queries, absent products, exact SKUs and negative constraints. This is a sample design, not a statistically representative traffic distribution.

Pool the top ten from the baseline and each candidate system; have two reviewers grade the query–product pairs, resolving disagreements. Proposed grades: 3=exact/fully satisfies intent and constraints; 2=suitable alternative; 1=related but incomplete; 0=wrong type or violates a hard constraint. Grade compatible complements separately from primary retrieval relevance. Do not automatically grade every fallback card as relevant.

| Metric | Operational definition | Why it matters |
|---|---|---|
| Raw zero-result rate | Submitted nonempty queries with zero eligible primary matches / all submitted nonempty queries | Measure **before** forced four-card fallback. Otherwise the metric can be made zero by irrelevant padding. |
| Hit@1 | Fraction of exact-target queries whose top primary result is an accepted target | Report on the ten fixtures and the separate held-out exact-target subset. Category targets need an explicit destination-level rule. |
| nDCG@10 | `DCG@10 = Σ(i=1..10) (2^grade_i−1)/log2(i+1)`; divide by ideal DCG for that query | Graded ranking quality; report macro average and by phenomenon. Gain function is this project's chosen convention. [S50] |
| No-relevant-product cases | Queries whose judged ideal DCG is zero | Report separately; do not silently divide by zero or inflate nDCG by inventing relevance. |
| Category accuracy@1 | First primary result has the judged product type | Exposes the server-hardware failure directly. |
| Search CTR | Submitted search sessions with a product click / eligible submitted search sessions | Deduplicate repeat clicks; exclude staff/bots and distinguish autocomplete clicks. |
| Add-to-cart / search conversion | Search sessions followed by cart/order event in a declared attribution window | Commercial usefulness; the window is a documented project choice. |
| Reformulation / abandonment | Sessions with quick query reformulation / no subsequent result interaction | Diagnosis signals; no-click can also mean the answer was visible. |
| Latency | p50/p95 for suggestions and results, including model inference | Declare hardware, index size, concurrency, warm/cold state. |
| Four-card coverage | Responses with ≥4 distinct real catalogue product cards | Check separately from relevant-result precision and exact-match count. |
| Constraint violations | Results violating version, platform, device count or licence eligibility | Wrong licences can look semantically relevant; count explicitly. |

Clicks contain position/trust bias; a high-ranked irrelevant item can get clicked. Do not treat raw clicks as ground-truth relevance. [S51] With the brief's 500 searches/day, five days yield about 2,500 searches before segmentation; that arithmetic is not evidence of statistical power. Prefer a judged offline comparison and instrument later online evaluation instead of promising significant revenue uplift.

Compare: existing description matching → weighted lexical/category baseline → normalization/verified alias layer → optional vector retrieval + fusion. Publish observed results and failure examples, not invented improvements. An initial acceptance objective can be 10/10 target fixtures and zero explicit licence-constraint violations; these are proposed goals, not achieved results.

### 5.3 Open-source building blocks

All options below can be evaluated locally without private vendor APIs. Pin versions/model revisions and record licences; hosted commercial services are optional and were not used here.

| Component | Documented capabilities | Five-day fit and caveats | Licence / source |
|---|---|---|---|
| PostgreSQL FTS + `pg_trgm` | Language dictionaries/stemming; trigram similarity and indexed matching; pg_trgm documentation explicitly discusses spelling assistance alongside FTS | Recommended if PostgreSQL is already familiar. Separate exact fields, Russian text and name aliases. FTS alone does not infer hardware vs server software or solve layout errors. Prefixes with no usable trigrams may degrade to scans. | PostgreSQL licence; official FTS/pg_trgm docs and licence. [S40][S41][S60] |
| `pgvector` | Exact/approximate nearest-neighbour search, HNSW and IVFFlat, filtering considerations | Adds vector candidates without another database. Filtered approximate searches can return too few results; tune candidate counts/iterative scans and verify recall. | PostgreSQL-style licence in repository. [S42] |
| OpenSearch | Keyword + vector hybrid queries, score normalization and rank-based fusion | Good if team already operates it; more setup than one database. Check features against the pinned version rather than assuming every “latest” feature is available. Use Russian analysis for generic terms and exact fields for identifiers. | Apache-2.0 project; official hybrid documentation and repository. [S45][S61] |
| Meilisearch Community Edition | Typo tolerance with word/attribute controls; search-oriented API and hybrid capabilities | Quick UX prototype; normalize catalogue aliases/layout separately. Test numeric/short code preservation and Russian behaviour on the judgement set. | Current repository distinguishes MIT/OpenLDAP Community components from BUSL/commercial Enterprise features. Do not call the entire distribution unconditionally MIT. [S43][S46] |
| Typesense | Typo-tolerant search; special handling of SKU-like data; multilingual/vector features documented by project | Strong autocomplete candidate. Main search index is memory-oriented; measure RAM on actual records. Configure exact identifiers separately. | Server GPL-3.0; client licensing differs. Use the repository's licence for the pinned distribution. [S44][S47] |
| `intfloat/multilingual-e5-base` | Multilingual embeddings, dimension 768; model example limits input to 512 tokens and requires `query:` / `passage:` prefixes even for non-English text | Good first semantic candidate. Encode titles + category + selected attributes, not long marketing text. Benchmark CPU/GPU latency; no proven Softline advantage yet. | Model card MIT. [S48] |
| `BAAI/bge-m3` | Multilingual dense/sparse/multi-vector retrieval; 1024-dimensional dense vectors; up to 8192 tokens; no E5-style query instructions required | Test dense mode first if resources permit; compare with E5, do not add all retrieval modes on day one. Longer input limit does not make long product descriptions desirable. | Model card MIT. [S49] |
| `pymorphy3` | Russian/Ukrainian morphological analysis | Useful for lemmas of generic Russian words; cache analyses. Do not rewrite brand/model tokens based only on morphological guesses. | MIT engine; inspect separately distributed dictionary licences as well. [S52] |
| Snowball Russian stemmer | Rule-based Russian stemming | Small, simple baseline; a stem is not necessarily a dictionary lemma. Does not provide product synonym, transliteration or layout understanding. | Official algorithm; project BSD licence. [S53] |

**Proposed default stack:** PostgreSQL FTS + `pg_trgm` + a curated entity/alias/category table; add `pgvector` and E5 only after baseline failures are understood. Teams already fluent in OpenSearch or Typesense may reasonably choose that instead. Operating all four engines in five days is unnecessary.

Proposed retrieval sequence:

```text
original query
  → normalize and extract version / count / term / platform / price constraints
  → resolve exact SKU or known entity; generate bounded alias/layout candidates
  → retrieve weighted lexical candidates within plausible categories
  → optionally retrieve semantic candidates with the same hard constraints
  → fuse rankings, preserve exact matches, validate licence/category constraints
  → label exact matches, alternatives and complements; attach evidence-backed badges
```

Use reciprocal-rank fusion as a starting heuristic when combining incomparable lexical/vector scores; OpenSearch documents this rank-based approach. [S45] It does not fix wrong candidate generation or missing catalogue attributes. Let an optional local model explain retrieved evidence; do not let it invent products, compatibility certificates, prices or claims of co-purchase.

Capacity sanity check: assuming one float32 dense vector for each of the brief's 200,000 items, E5's vectors alone occupy `200000 × 768 × 4 = 614,400,000 bytes` (~586 MiB); BGE-M3's occupy `819,200,000 bytes` (~781 MiB). These are arithmetic lower bounds using documented dimensions, excluding graph indexes, metadata, text, runtime and model weights. [S48][S49] Do not cite them as measured total RAM or latency.

### 5.4 Five-day implementation outline

1. **Day 1:** inspect the organiser's product data, establish categories and licence fields, reproduce `сервер`, import the ten acceptance fixtures, freeze the judgement protocol. Curate a small evidence set; do not scrape 200,000 external items.
2. **Day 2:** implement exact/weighted lexical retrieval, conservative typo/layout/transliteration candidates and typed alias relations. Preserve versions, counts and editions.
3. **Day 3:** implement grouped autocomplete and card sections; add a handful of version-scoped compatibility edges and disclosed alternative suggestions. Compare optional E5 retrieval with the lexical baseline.
4. **Day 4:** prepare at most six comparable price observations if permitted and sufficiently specified; add promotion expiry and badge gates; run the held-out quality set and record latency.
5. **Day 5:** fix category/licence errors, verify all demo destinations and four-product coverage, publish actual before/after metrics, rehearse the ten fixtures plus unseen paraphrases. Show source/date explanations on demand.

This schedule and all performance targets are recommendations, not claims that implementation or benchmarks have already been completed.

## Source register

All entries were consulted **2026-11-26**. “Undated” means publication date was not established. Indexed content can be stale; price entries require a fresh permitted check for commercial use. Grouped entries support only the facts attributed to them above.

| ID | Public source URL(s) | Publication date / evidence note |
|---|---|---|
| S01 | [iXBT article and comments](https://www.ixbt.com/live/offtopic/chto-proizoydet-esli-izvlech-usb-nakopitel-bez-bezopasnogo-otklyucheniya.html) | Undated here; indexed comment contains «антивирь». Community usage evidence only. |
| S02 | [iXBT forum FAQ](https://forum.ixbt.com/topic.cgi?id=25%3A024131-140) | Undated here; «проц» / «видюха» observed. No user data retained. |
| S03 | [Astra Linux Desktop](https://astralinux.ru/os/astra-linux-desktop/) | Undated product page; current naming and ecosystem context. |
| S04 | [Ready for Astra documentation](https://docs.astralinux.ru/latest/rfa/); [software catalogue](https://astra.ru/ready-for-astra/compatible-software/); [hardware catalogue](https://astra.ru/ready-for-astra/compatible-hardware/); [OpenYard compatibility announcement](https://astralinux.ru/press-center/rasshiryaya-ekosistemu-astra-linux-popolnila-spisok-sovmestimogo-oborudovaniya-serverom-ot-openyard/) | Docs accessible; linked catalogues timed out. OpenYard announcement identifies RS202A + Astra 1.8. Publication dates not established. |
| S05 | [BaseALT compatibility policy](https://www.basealt.ru/product-compatibility) | Undated; defines scope and responsibilities. |
| S06 | [Microsoft Office 2024 choices](https://www.microsoft.com/ru-ru/microsoft-365/get-started-with-office-2024); [Office Home 2024](https://www.microsoft.com/ru-by/microsoft-365/p/office-%D0%B4%D0%BB%D1%8F-%D0%B4%D0%BE%D0%BC%D0%B0-2024/cfq7ttc0pqvj) | Undated; edition and purchase-model facts, not Russian reseller authorization. |
| S07 | [Microsoft 365](https://www.microsoft.com/en-us/microsoft-365) | Undated; current subscription families. |
| S08 | [Kaspersky Small Office Security](https://www.kaspersky.ru/small-business-security/small-office-security) | Undated; business coverage and plan comparison. |
| S09 | [КриптоПро CSP](https://cryptopro.ru/products/csp) | Undated; version/class/product naming. |
| S10 | [CSP release/platform comparison](https://cryptopro.ru/products/csp/compare) | Undated; server-licence requirement explicitly stated. |
| S11 | [КриптоПро: Рутокен](https://cryptopro.ru/products/equipment/usbtokens/rutoken) | Undated; functional pairing, not every model/version combination. |
| S12 | [МойОфис requirements](https://support.myoffice.ru/docs/getting-started/system-requirements/); [server software requirements](https://support.myoffice.ru/docs/for-admin/documents-online/system-requirements/server-components/server-software-requirements/) | Undated; component/version-specific requirements. |
| S13 | [Р7-Офис](https://r7-office.ru/) | Undated; official product/platform descriptions. |
| S14 | [RuDesktop](https://rudesktop.ru/); [partner product/licensing descriptions](https://rudesktop.ru/prd/) | Undated; publicly readable text, no form submitted. |
| S15 | [RMS remote administration](https://rmansys.ru/features/remote-administration/) | Undated; functional evidence; no register-status inference. |
| S16 | [MONT: Акронис Инфозащита → Киберпротект](https://www.mont.ru/ru-ru/news/4657) | Published 2021-11-01; effective rename 2021-10-18. Distributor, not the current vendor website. |
| S17 | [Киберпротект products](https://cyberprotect.ru/products/) | Undated/current portfolio. |
| S18 | [МТС Линк rebranding announcement](https://help.mts-link.ru/article/19379) | October 2023; effective 2023-10-19. Official help centre. |
| S19 | [MDaemon about](https://mdaemon.com/pages/about-us); [partner list](https://mdaemon.com/pages/find-a-partner) | Undated; former Alt-N name, pronunciation and listed Softline destination. |
| S20 | [Сканер-ВС](https://npo-echelon.ru/scaner_vs/); [end-of-sales notice](https://npo-echelon.ru/uvedomlenie-o-snyatii-s-prodazh-skaner-vs-5-i-skaner-vs-6-s-sertifikatami-fstek/) | Product page undated; notice specifies 2025-09-08 effective date for certified versions 5/6. |
| S21 | [Positive Technologies documentation](https://help.ptsecurity.com/) | Undated/current portal; EPP, SIEM, VM are distinct entries. |
| S22 | [Microsoft subscription naming changes](https://www.microsoft.com/en-us/copilot/blog/2020/03/30/new-microsoft-365-offerings-small-and-medium-sized-businesses/) | Published 2020-03-30; the Microsoft Learn naming URL redirects to this announcement. |
| S23 | [Microsoft 365 / Office 365 plan options](https://learn.microsoft.com/en-us/office365/servicedescriptions/office-365-platform-service-description/office-365-plan-options) | Maintained documentation; both naming families remain represented. |
| S24 | [Content AI FAQ](https://contentai.ru/faq); [ContentReader replacement deployment](https://contentai.ru/news/9d1y3ze351-contentreader-pdf-zamenil-inostrannii-so) | Undated here; vendor distinguishes FineReader and ContentReader, describes replacement use. |
| S25 | [Microsoft 365 Apps management](https://learn.microsoft.com/en-us/intune/configmgr/sum/deploy-use/manage-office-365-proplus-updates) | States rename effective 2020-04-21. |
| S26 | [Azure AD → Entra ID naming](https://learn.microsoft.com/azure/active-directory/fundamentals/new-name) | 2023 naming transition; maintained official documentation. |
| S27 | [Kaspersky migration to Standard](https://www.kaspersky.ru/downloads/standard) | Undated; migration restrictions described. |
| S28 | [Кибер Бэкап Старт](https://cyberprotect.ru/blog/cyber-backup-start) | October 2026 per indexed publication metadata; exact day not established. |
| S29 | [ComNews interview/report on Кибер Бэкап](https://www.comnews.ru/content/223293/2022-12-05/2022-w49/grantovaya-podderzhka-pozvolila-kiberprotektu-uvelichit-shtat-i-uskorit-dorabotku-flagmanskogo-produkta) | 2022-12-05; secondary report quoting the company on former product name. |
| S30 | [Infotecs official ViPNet Client presentation](https://infotecs.ru/upload/iblock/87f/veet07ao409kgtw13wb229wqlwuxp3x7/%D0%9C%D0%BE%D0%B1%D0%B8%D0%BB%D1%8C%D0%BD%D0%B0%D1%8F%20%D0%B1%D0%B5%D0%B7%D0%BE%D0%BF%D0%B0%D1%81%D0%BD%D0%BE%D1%81%D1%82%D1%8C.%20ViPNet%20Client%20%D0%B4%D0%BB%D1%8F%20%D0%B7%D0%B0%D1%89%D0%B8%D1%89%D0%B5%D0%BD%D0%BD%D0%BE%D0%B9%20%D0%9E%D0%A1%20%D0%90%D0%B2%D1%80%D0%BE%D1%80%D0%B0_Final.pdf) | Undated PDF; establishes VPN-network role only. |
| S31 | [КриптоПро official price PDF](https://www.cryptopro.ru/sites/default/files/docs/price.pdf) | Formed 2026-10-02; taxes excluded per PDF. |
| S32 | [Official register](https://reestr.digital.gov.ru/reestr/); [149-ФЗ article 12.1](https://www.consultant.ru/document/cons_doc_LAW_61798/2fe6eb6774cbaae1a62e4c317f27a1350b504280/) | Register access failed; statute text identifies its official address and legal role. No export verified. |
| S33 | [Allsoft KSOS](https://allsoft.ru/software/vendors/kaspersky-lab/kaspersky-small-office-security/); [Office catalogue](https://allsoft.ru/software/office-software/ms-office/); [historical bundle offer](https://allsoft.ru/offers/vmeste-vygodno-kaspersky-microsoft/) | Price extracts consulted 2026-11-26, not synchronized live quotes. Bundle ended 2026-01-31. |
| S34 | [Softmagazin CSP 5.0 licences](https://www.softmagazin.ru/kriptopro/kriptopro-csp-versii-5-0/) | Public page read 2026-11-26; listed articles/prices, taxes not normalized. |
| S35 | [Citilink Samsung SSD listing](https://www.citilink.ru/catalog/ssd-nakopiteli/SAMSUNG--pcle-4-0-nakop-sams/) | Indexed public prices consulted 2026-11-26; ordinary vs club price distinguished. |
| S36 | [DNS Samsung part page](https://www.dns-shop.ru/product/39779619c38e0fd2/1000-gb-m2-nvme-nakopitel-samsung-990-pro-mz-v9p1t0bw/); [price-bearing related view](https://www.dns-shop.ru/product/analog/39779619c38e0fd2/1000-gb-m2-nvme-nakopitel-samsung-990-pro-mz-v9p1t0bw/) | Indexed evidence consulted 2026-11-26; region/freshness unresolved. |
| S37 | [NTS Soft CSP 5.0](https://cp5.ntssoft.ru/) | Public indexed offer consulted 2026-11-26; missing comparison fields retained as unknown. |
| S38 | [Baymard: search scopes](https://baymard.com/research-articles/search-scope) | Public original UX research; current page consulted 2026-11-26. |
| S39 | [Baymard: autocomplete](https://baymard.com/ecommerce-design-examples/34-autocomplete-suggestions); [query types](https://baymard.com/research-articles/ecommerce-search-query-types) | Public research summaries; proposed Russian UI is our adaptation, not a Russian-only study. |
| S40 | [PostgreSQL pg_trgm](https://www.postgresql.org/docs/current/pgtrgm.html) | Current official docs; pin deployed version. |
| S41 | [PostgreSQL text-search dictionaries](https://www.postgresql.org/docs/current/textsearch-dictionaries.html) | Current official docs. |
| S42 | [pgvector repository](https://github.com/pgvector/pgvector) | Current README/licence; no local installation or benchmark performed. |
| S43 | [Meilisearch typo tolerance](https://www.meilisearch.com/docs/capabilities/full_text_search/relevancy/typo_tolerance_settings) | Current official docs; redirects from earlier documentation URL. |
| S44 | [Typesense identifier search](https://typesense.org/docs/guide/tips-for-searching-common-types-of-data.html) | Current official docs. |
| S45 | [OpenSearch hybrid search](https://docs.opensearch.org/latest/vector-search/ai-search/hybrid-search/index/) | Current official docs; features vary by release. |
| S46 | [Meilisearch repository/licensing](https://github.com/meilisearch/meilisearch) | Community/Enterprise licence distinction observed 2026-11-26. |
| S47 | [Typesense repository/licensing](https://github.com/typesense/typesense) | GPL-3.0 server and separate client-licence explanation. |
| S48 | [multilingual-e5-base model card](https://huggingface.co/intfloat/multilingual-e5-base) | Public model card; MIT, prefix and dimension details. |
| S49 | [bge-m3 model card](https://huggingface.co/BAAI/bge-m3) | Public model card; MIT, retrieval modes/dimensions/input limits. |
| S50 | [Introduction to Information Retrieval: ranked evaluation](https://nlp.stanford.edu/IR-book/html/htmledition/evaluation-of-ranked-retrieval-results-1.html) | Manning, Raghavan, Schütze, 2008 textbook; online edition. |
| S51 | [Joachims et al.: click feedback bias](https://www.cs.cornell.edu/~tj/publications/joachims_etal_07a.pdf) | 2007 paper, author-hosted PDF. |
| S52 | [pymorphy3 repository](https://github.com/no-plagiarism/pymorphy3) | Current project README/licence; dictionary packages require separate review. |
| S53 | [Snowball Russian algorithm](https://snowballstem.org/algorithms/russian/stemmer.html); [Snowball licence](https://snowballstem.org/license.html) | Official algorithm and 3-clause BSD licence, subject to explicitly noted exceptions; undated here. |
| S54 | [RFC 9309: Robots Exclusion Protocol](https://www.rfc-editor.org/rfc/rfc9309.html) | September 2022; rules are not access authorization. |
| S55 | [Civil Code article 1334](https://www.consultant.ru/document/cons_doc_LAW_64629/c8b26358cbae2a98f328bd8cb495a08f7e11caff/); [article 1335.1](https://www.consultant.ru/document/cons_doc_LAW_64629/6a3a364978a1d1c94fdbf7cbf6d14b5c4bb528a1/) | Current legal text consulted 2026-11-26; no numeric “safe scraping” threshold. |
| S56 | [Advertising law article 5](https://www.consultant.ru/document/cons_doc_LAW_58968/f67f81c57fdcdacc2643d19d59369f7e185e1156/); [Competition law article 14.3](https://www.consultant.ru/document/cons_doc_LAW_61763/adf3179c97539872bf842255d71da198c041c984/) | Current legal text consulted 2026-11-26; limits on comparisons. |
| S57 | [РЕД ОС compatibility announcement](https://redos.red-soft.ru/about/news/novosti/mnogofunktsionalnyy-ocr-sdk-dlya-razrabotchikov-contentreader-engine-sovmestim-s-operatsionnoy-siste/) | Official vendor evidence of compatibility programme; not a complete catalogue export. |
| S58 | [Softline corporate history](https://softline.ru/about/our_history) | Undated/current page; documents launch of Allsoft, not a fresh legal-ownership audit. |
| S59 | [NIX public price/benchmark example](https://www.nix.ru/support/bench/goods_compare.html?cat_id=900&is_cat=1&test_id=368) | Indexed evidence only; no internal/export endpoint used. |
| S60 | [PostgreSQL licence](https://www.postgresql.org/about/licence/) | Official licence; consulted 2026-11-26. |
| S61 | [OpenSearch repository](https://github.com/opensearch-project/OpenSearch) | Official project/licence; consulted 2026-11-26. |

### Robots sources

Each URL below was requested directly on **2026-11-26**; the observed status is described in section 2.3. Robots paths and policies can change.

[Astra](https://astralinux.ru/robots.txt), [Киберпротект](https://cyberprotect.ru/robots.txt), [МТС Линк help](https://help.mts-link.ru/robots.txt), [register](https://reestr.digital.gov.ru/robots.txt), [КриптоПро](https://cryptopro.ru/robots.txt), [МойОфис](https://myoffice.ru/robots.txt), [Р7](https://r7-office.ru/robots.txt), [RuDesktop](https://rudesktop.ru/robots.txt), [Allsoft](https://allsoft.ru/robots.txt), [Syssoft](https://www.syssoft.ru/robots.txt), [Softkey](https://www.softkey.ru/robots.txt), [NIX](https://www.nix.ru/robots.txt), [Citilink](https://www.citilink.ru/robots.txt), [DNS](https://www.dns-shop.ru/robots.txt), [Softline](https://store.softline.ru/robots.txt), [Softmagazin](https://www.softmagazin.ru/robots.txt).

## One-page summary: ten findings for a winning demo

1. **Fix the visible category failure first.** For «сервер», rank actual server hardware above incidental description mentions; give “ПО для серверов” its own scope. This directly addresses the brief and follows established search-scope practice. [S38]
2. **Build typed knowledge, not a flat synonym list.** Separate exact names, slang, generated typos, former names, successors, alternatives and compatibility. Verified vocabulary and synthetic tests need different provenance. [S01][S02][S18][S22]
3. **Make the ten organiser cases explainable.** `мтс → /webinar/` has a documented 2023 rebranding explanation; `365 → Family` and `max patrol → EPP` are catalogue acceptance choices with ambiguity, not universal semantic truths. [S18][S21]
4. **Protect licence attributes before applying fuzzy search.** Preserve version, edition, OS, term, device count and new/renewal status. CSP workstation/server and Office perpetual/subscription are different purchases. [S06][S10][S34]
5. **Show compatibility evidence instead of invented popularity.** Ready for Astra and vendor matrices can justify “compatible with”; only actual order data can justify “frequently bought together”. [S04][S05]
6. **Offer domestic alternatives by use case.** МойОфис/Р7, Astra/РЕД ОС/Альт, RuDesktop/RMS are candidates requiring feature/platform checks. A software-register record supports origin/status, not automatic functional equivalence. [S12][S13][S14][S15][S32]
7. **Meet the four-product requirement visibly and honestly.** Separate exact matches, alternatives and complements, keep real catalogue IDs, and measure relevance before fallback. Never invent stock or four exact matches for a unique product.
8. **Make price badges small and defensible.** Use at most six carefully matched, dated observations; compare complete articles/conditions and hide unsupported claims. Allsoft has historical Softline ties; the observed Kaspersky bundle is already expired. [S33][S34][S56][S58]
9. **Choose one familiar retrieval stack.** PostgreSQL FTS + trigrams + curated entities is a practical baseline; add local E5/pgvector only if held-out queries improve. Check Community/Enterprise licences and preserve exact matching. [S40][S42][S46][S48]
10. **Win with evidence the judges can inspect.** Demonstrate grouped suggestions, the before/after `сервер` case, unseen typo/layout queries, source/date explanations and actual Hit@1/nDCG@10/latency results. Do not claim revenue uplift or search quality from raw clicks alone. [S39][S50][S51]

[S01]: https://www.ixbt.com/live/offtopic/chto-proizoydet-esli-izvlech-usb-nakopitel-bez-bezopasnogo-otklyucheniya.html
[S02]: https://forum.ixbt.com/topic.cgi?id=25%3A024131-140
[S03]: https://astralinux.ru/os/astra-linux-desktop/
[S04]: https://docs.astralinux.ru/latest/rfa/
[S05]: https://www.basealt.ru/product-compatibility
[S06]: https://www.microsoft.com/ru-ru/microsoft-365/get-started-with-office-2024
[S07]: https://www.microsoft.com/en-us/microsoft-365
[S08]: https://www.kaspersky.ru/small-business-security/small-office-security
[S09]: https://cryptopro.ru/products/csp
[S10]: https://cryptopro.ru/products/csp/compare
[S11]: https://cryptopro.ru/products/equipment/usbtokens/rutoken
[S12]: https://support.myoffice.ru/docs/getting-started/system-requirements/
[S13]: https://r7-office.ru/
[S14]: https://rudesktop.ru/
[S15]: https://rmansys.ru/features/remote-administration/
[S16]: https://www.mont.ru/ru-ru/news/4657
[S17]: https://cyberprotect.ru/products/
[S18]: https://help.mts-link.ru/article/19379
[S19]: https://mdaemon.com/pages/about-us
[S20]: https://npo-echelon.ru/scaner_vs/
[S21]: https://help.ptsecurity.com/
[S22]: https://www.microsoft.com/en-us/copilot/blog/2020/03/30/new-microsoft-365-offerings-small-and-medium-sized-businesses/
[S23]: https://learn.microsoft.com/en-us/office365/servicedescriptions/office-365-platform-service-description/office-365-plan-options
[S24]: https://contentai.ru/faq
[S25]: https://learn.microsoft.com/en-us/intune/configmgr/sum/deploy-use/manage-office-365-proplus-updates
[S26]: https://learn.microsoft.com/azure/active-directory/fundamentals/new-name
[S27]: https://www.kaspersky.ru/downloads/standard
[S28]: https://cyberprotect.ru/blog/cyber-backup-start
[S29]: https://www.comnews.ru/content/223293/2022-12-05/2022-w49/grantovaya-podderzhka-pozvolila-kiberprotektu-uvelichit-shtat-i-uskorit-dorabotku-flagmanskogo-produkta
[S30]: https://infotecs.ru/upload/iblock/87f/veet07ao409kgtw13wb229wqlwuxp3x7/%D0%9C%D0%BE%D0%B1%D0%B8%D0%BB%D1%8C%D0%BD%D0%B0%D1%8F%20%D0%B1%D0%B5%D0%B7%D0%BE%D0%BF%D0%B0%D1%81%D0%BD%D0%BE%D1%81%D1%82%D1%8C.%20ViPNet%20Client%20%D0%B4%D0%BB%D1%8F%20%D0%B7%D0%B0%D1%89%D0%B8%D1%89%D0%B5%D0%BD%D0%BD%D0%BE%D0%B9%20%D0%9E%D0%A1%20%D0%90%D0%B2%D1%80%D0%BE%D1%80%D0%B0_Final.pdf
[S31]: https://www.cryptopro.ru/sites/default/files/docs/price.pdf
[S32]: https://www.consultant.ru/document/cons_doc_LAW_61798/2fe6eb6774cbaae1a62e4c317f27a1350b504280/
[S33]: https://allsoft.ru/software/vendors/kaspersky-lab/kaspersky-small-office-security/
[S34]: https://www.softmagazin.ru/kriptopro/kriptopro-csp-versii-5-0/
[S35]: https://www.citilink.ru/catalog/ssd-nakopiteli/SAMSUNG--pcle-4-0-nakop-sams/
[S36]: https://www.dns-shop.ru/product/analog/39779619c38e0fd2/1000-gb-m2-nvme-nakopitel-samsung-990-pro-mz-v9p1t0bw/
[S37]: https://cp5.ntssoft.ru/
[S38]: https://baymard.com/research-articles/search-scope
[S39]: https://baymard.com/ecommerce-design-examples/34-autocomplete-suggestions
[S40]: https://www.postgresql.org/docs/current/pgtrgm.html
[S41]: https://www.postgresql.org/docs/current/textsearch-dictionaries.html
[S42]: https://github.com/pgvector/pgvector
[S43]: https://www.meilisearch.com/docs/capabilities/full_text_search/relevancy/typo_tolerance_settings
[S44]: https://typesense.org/docs/guide/tips-for-searching-common-types-of-data.html
[S45]: https://docs.opensearch.org/latest/vector-search/ai-search/hybrid-search/index/
[S46]: https://github.com/meilisearch/meilisearch
[S47]: https://github.com/typesense/typesense
[S48]: https://huggingface.co/intfloat/multilingual-e5-base
[S49]: https://huggingface.co/BAAI/bge-m3
[S50]: https://nlp.stanford.edu/IR-book/html/htmledition/evaluation-of-ranked-retrieval-results-1.html
[S51]: https://www.cs.cornell.edu/~tj/publications/joachims_etal_07a.pdf
[S52]: https://github.com/no-plagiarism/pymorphy3
[S53]: https://snowballstem.org/algorithms/russian/stemmer.html
[S54]: https://www.rfc-editor.org/rfc/rfc9309.html
[S55]: https://www.consultant.ru/document/cons_doc_LAW_64629/6a3a364978a1d1c94fdbf7cbf6d14b5c4bb528a1/
[S56]: https://www.consultant.ru/document/cons_doc_LAW_58968/f67f81c57fdcdacc2643d19d59369f7e185e1156/
[S57]: https://redos.red-soft.ru/about/news/novosti/mnogofunktsionalnyy-ocr-sdk-dlya-razrabotchikov-contentreader-engine-sovmestim-s-operatsionnoy-siste/
[S58]: https://softline.ru/about/our_history
[S59]: https://www.nix.ru/support/bench/goods_compare.html?cat_id=900&is_cat=1&test_id=368
[S60]: https://www.postgresql.org/about/licence/
[S61]: https://github.com/opensearch-project/OpenSearch
