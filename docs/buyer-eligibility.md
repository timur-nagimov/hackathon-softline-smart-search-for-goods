# Buyer eligibility: business buyers first

SPEC §0: the main buyer is a legal entity buying software for a business. Without buyer
words, a query is read for a commercial organisation. Academic, home, individual,
government-only and non-profit editions are real catalogue products. Ranking never hides
them. It orders them after the licences this buyer may use and labels them. When a query
names the buyer ('для вуза', 'для дома', 'для госучреждения'), that buyer's editions come first.

Code: `src/search/buyer_eligibility.py` (pure) and its wiring in `src/search/rank.py`.
Tests: `tests/test_buyer_eligibility.py`.

## Who may buy a SKU

`sku_evidence(variant, product)` returns the buyer segments the SKU is licensed for and the
source text that says so, or `None` when the catalogue does not say. The first source that
names a segment wins:

1. Organisation type parameter (`Тип организации`, `Тип покупателя`): `Коммерческая`,
   `Академическая`, `Для дома`, `Государственная`, `Некоммерческая`. The parameter can repeat;
   all values count (Kaspersky Password Manager lists all five).
2. Customer type parameter (`Пользователь`, `Тип клиента`): `Юрлицо`, `Физлицо`, `НКО`.
   It is consulted only without an organisation type. Many commercial Adobe and Microsoft
   SKUs say `Коммерческая` together with `Пользователь: Физлицо`. The organisation type wins.
3. The SKU name, then the product name: «для образовательных организаций», «академическая»,
   «для государственных организаций», «для дома», «домашн…», «для физических лиц»,
   «некоммерческ…», and commercial wording («для коммерческих организаций», «для юридических
   лиц», «для бизнеса»). «Для дома и бизнеса» (Home & Business) names both home and commercial.

Hardware has no buyer restriction: `Назначение: Для дома` on a router describes use, not a
licence. Unknown parameter values and missing evidence restrict nothing.

Segments: `commercial`, `academic`, `home`, `individual`, `government`, `nonprofit`.
Home and individual purchases are treated as the same buyer.

## Who is buying

`buyer_request(query)` reads Russian buyer words. Specific buyers are matched before generic ones,
so «для образовательной организации» is academic, not commercial:

| Segment | Examples |
| --- | --- |
| academic | для вуза, университета, школы, студентов, образовательных организаций, академическая |
| home | для дома, для дома и учёбы, домашний, для семьи, для себя, для личного использования |
| individual | для физических лиц, физлица, частных лиц |
| government | для госучреждения, госсектора, бюджетной организации, государственных, гос |
| nonprofit | для некоммерческой организации, НКО, благотворительной |
| commercial | для ООО/АО/ИП, компании, организации, предприятия, бизнеса, юрлица, для дома и бизнеса |

A training centre ('для учебного центра') is an organisation, not an educational institution,
so it names no academic buyer and the query is read for the default buyer.

Negated words ('не для дома', 'кроме академических') name no buyer. English Home, Education,
Business, Personal and Family are catalogue edition labels (Windows 11 Home, Microsoft 365
Business Premium), not buyer words. «Государственная тайна» and «государственный реестр»
do not name a government buyer. Without buyer words the buyer is `commercial` and not
explicit. `residual` is the query without its buyer phrases.

## Status of a SKU for a buyer

`eligibility(evidence, buyer)`:

- `preferred`: the query names the buyer and the SKU is made only for that buyer, for
  example the academic Р7-Офис for 'для вуза' or a `Коммерческая` SKU for 'для ООО'. Without
  buyer words nothing is preferred, so the default reading only moves restricted editions down.
- `eligible`: no evidence, a commercial licence (usable by every buyer), or a licence that
  lists this buyer among others.
- `restricted`: the evidence names only other buyers.

`assess(variant, product, buyer)` returns the JSON verdict with a Russian note for
`preferred` and `restricted` SKUs.

## Ranking effects

- SKU selection (`_select_variants(..., buyer=...)`): after the identity checks (version,
  year, edition), preferred SKUs come first, restricted SKUs last. Seat, term, add-on role,
  availability and price follow. Callers that pass no buyer (recommend, suggest, agent
  tools) keep their previous order.
- A family is demoted only when its selected SKU is still restricted, that is when it has no
  eligible SKU. The relevant card gets `score_components.buyer_eligibility`: +500
  (preferred) or −1000 (restricted). Both stay inside the smallest gap between identity
  tiers (2000 points). Eligibility therefore orders cards within an identity tier and does
  not by itself move a card across tiers: an exactly named home edition stays first for its
  own name. Within a tier, eligible cards precede restricted ones, unless the query names the
  restricted edition (next item).
- A named edition outranks the assumed buyer (`rank._named_editions`). The commercial
  buyer of SPEC §0 is an assumption, and the product or edition a query names is what the
  person asked for. So, for the default buyer only, a restricted card keeps its place (its
  component is 0, not −1000) when its name carries a query word that no eligible relevant
  card of the same identity tier carries. Example: 'windows server standard', where Standard
  is sold only to government organisations and Essentials/Datacenter share its tier. The query
  word may be typed, layout-corrected or transliterated. Edition evidence is the product name
  without buyer phrases and parenthesised licence terms (`edition_name`). Descriptions,
  category words, constraint values (OS), stop words and digits are not evidence. The
  restriction note stays, and nothing claims the buyer is eligible. The card adds «Редакция
  названа в запросе, поэтому не понижена; проверьте, подходит ли покупателю это
  ограничение.». An explicit buyer ('windows server standard для ООО') keeps the demotion, as
  does a query that names no edition ('windows server', 'р 7 офис').
- The note is appended to `explanation`, which every demo card renders. Other restricted
  relevant cards add «Ранжируется после подходящих покупателю лицензий.». Fallback filler
  cards keep their order but also show a restriction note.
- Identity without buyer words: when a query names a non-commercial buyer and the original
  reading found no product (an unknown qualifier such as 'р 7 офис для вуза', or no entity
  as in 'kaspersky для дома'), the identity is read again from `residual`. That reading is
  adopted only if it finds the product, and the products it finds include that buyer's
  edition. Otherwise the original reading stays, and an absent edition stays honestly absent
  ('МойОфис для вуза', 'р7 офис центра для вуза').
- The same re-read serves an explicit commercial buyer. On main, 'microsoft office для ООО' and
  'microsoft office для коммерческой организации' read as an absent product and showed 0
  relevant cards, while 'microsoft office' shows 19. Now the buyer phrase is set aside when
  the original reading found nothing, the re-read finds the product, and a found SKU is not
  restricted for this buyer. The matched products are the same as for 'microsoft office';
  only the strict explicit-buyer order applies. A phrase that is part of a catalogue product
  name names an edition and is kept ('Microsoft Office 2021 для дома и бизнеса' stays absent:
  Home & Business exists only as 2024). None of the 16 frozen DEV queries with explicit
  commercial buyer words takes this path: all of them already resolve their product.

## Payload

- Response: `buyer = {segments, explicit, phrases, label}`.
- Card: `buyer_eligibility = {status, segments, evidence, buyer, buyer_explicit, note}`.

## Measured on the full catalogue

Paired frozen DEV on the SHA-verified full catalogue, with the same index and inputs on both
sides; baseline main 6e63a0b8 (merged into this branch). Feed 27eaec9e…cb148 was fetched
2026-11-27 by `scripts/fetch_data.sh` (12538 products, 136040 SKUs, catalogue 2026-11-25 14:12)
and built locally: search.sqlite3 7b1ba7d9…2e74 matches the earlier independent record;
products.json e586e9ed…202b8. Frozen `data/eval/queries.csv` c8f7c5f3…239c is unchanged; v1
DEV has 466 queries (460 answerable), and the challenge set has no DEV rows. Command, per side:
`uv run --offline --no-sync python -m search.eval --split dev --index data/full-handoff/index
--feed data/full-handoff/feed.xml --latency-samples 1 --output … --json-output …`, with
PYTHONHASHSEED=0. The baseline ran from a main worktree via PYTHONPATH/SEARCH_PROJECT_ROOT.

| v1 DEV | main 6e63a0b8 | first version 0802baa1 | 996ff428 | main 77b8cb86 | ecf452f9 |
| --- | --- | --- | --- | --- | --- |
| Hit@1 | 0.960870 | 0.958696 | 0.963043 | 0.960870 | 0.963043 |
| Recall@4 | 0.967391 | 0.967391 | 0.967391 | 0.967391 | 0.967391 |
| nDCG@10 | 0.971049 | 0.969213 | 0.971705 | 0.971049 | 0.971705 |
| MRR | 0.963716 | 0.961361 | 0.964622 | 0.963716 | 0.964622 |
| intent accuracy | 0.931330 | 0.931330 | 0.931330 | 0.931330 | 0.931330 |

The last two columns repeat the pair after main 77b8cb86 (T-1677 changes `understand.py`)
was merged into the branch as ecf452f9.

The first version lost Hit@1 on two queries that name Windows Server Standard:
'operatsionnaya sistema microsoft windows server standard' (q-6608167fd131ae77) and its
keyboard-layout twin (q-d7fa585e1441cec2). In the full catalogue too, group:161664 has only two
SKUs, 235429 and 235430, both «бессрочная лицензия для государственных организаций»
(`Тип организации: Государственная`). The −1000 moved it from 1st to 4th behind Essentials
and Datacenter, which share its identity tier; only the word 'standard' had put it first.
The named-edition rule restores both: card 1 is again group:161664 / 235429, restricted and
labelled. 'windows server' (q-7c2a02d1abb9074e) names no edition: Hit@1 is 0 on both sides,
and Standard stays in the top 4. The final version gains 'р7 офис' (q-f1bb4d5f4c275a8f):
«Р7-Офис» для юридических лиц 267672 now leads the academic 267744. No query loses Hit@1 or
Recall@4. Card 1 changes on 25 of 466 queries; 24 of them keep the product and select an
eligible SKU (Кибер Бэкап 530623 → 499972 and 530285 → 530217, МойОфис Стандартный 3
463500 → 463432, РЕД ОС 499436 → 499381), all from `Тип организации: Академическая` to
`Коммерческая`.

The first fixture measurement (174 dev queries with fixture targets) lost the same queries.
Lead #6684 accepted that as a sampling artefact of the fixture's first-SKU rule. The full
catalogue showed it was not one, and the named-edition rule fixes it.

## Known limits

- Evidence is the catalogue's. `Microsoft 365 Family` is `Тип организации: Коммерческая` in
  the feed and is therefore eligible.
- `recommend` builds its own catalogue-category alternatives without buyer eligibility. For
  'офис' it can offer «Microsoft Office 2024 для дома и учёбы» as an alternative to an
  unavailable business suite.
- The agent layer re-ranks rank cards on its own; applying buyer eligibility there is T-1688.
- 'р7 офис для учебного центра' finds nothing, as on main: the identity reader treats the
  trailing words as part of the product name (`unavailable_identity`). This helper no longer
  reads a training centre as an academic buyer, so the response equals main's.
- 'р7 офис для государственной организации' finds nothing, as on main. A non-commercial
  buyer asks for that buyer's edition, and the catalogue has no government Р7 edition. The
  commercial Р7 licences would be eligible, but this reading does not offer them.
