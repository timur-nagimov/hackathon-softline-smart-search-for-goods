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
  own name. Within a tier, eligible cards precede restricted ones.
- The note is appended to `explanation`, which every demo card renders. Restricted cards add
  «Ранжируется после подходящих покупателю лицензий.». Fallback filler cards keep their order
  but also show a restriction note.
- Identity without buyer words: when a query names a non-commercial buyer and the original
  reading found no product (an unknown qualifier such as 'р 7 офис для вуза', or no entity
  as in 'kaspersky для дома'), the identity is read again from `residual`. That reading is
  adopted only if the products it finds include that buyer's edition. Otherwise an absent
  edition stays honestly absent ('МойОфис для вуза', 'Microsoft Office 2021 для дома и бизнеса').

## Payload

- Response: `buyer = {segments, explicit, phrases, label}`.
- Card: `buyer_eligibility = {status, segments, evidence, buyer, buyer_explicit, note}`.

## Measured on the fixture

The frozen dev queries whose targets exist in the fixture number 174. Before → after: Hit@1
0.958333 → 0.940476, Recall@4 0.982143 → 0.982143, nDCG@10 0.975275 → 0.965108,
MRR 0.970238 → 0.956845, intent, empty and four-card rates unchanged. The three Hit@1 changes
are 'windows server', 'operatsionnaya sistema microsoft windows server standard' and its
keyboard-layout twin. They resolve to the "windows server" category, where Standard,
Essentials and Datacenter tie. The fixture keeps only the first SKU of Windows groups. For
Windows Server Standard (group:161664) that SKU is 235429, «бессрочная лицензия для
государственных организаций», `Тип организации: Государственная`. So the government-only
edition ranks 4th, still relevant and labelled. The full catalogue is measured separately.
Eighteen other first cards keep their product and now select an eligible SKU instead of an
academic one. For example, Кибер Бэкап Стандартная редакция selects 499972 instead of 530623.

## Known limits

- Evidence is the catalogue's. `Microsoft 365 Family` is `Тип организации: Коммерческая` in
  the feed and is therefore eligible.
- `recommend` builds its own catalogue-category alternatives without buyer eligibility. For
  'офис' it can offer «Microsoft Office 2024 для дома и учёбы» as an alternative to an
  unavailable business suite.
- The agent layer re-ranks rank cards on its own; applying buyer eligibility there is T-1688.
