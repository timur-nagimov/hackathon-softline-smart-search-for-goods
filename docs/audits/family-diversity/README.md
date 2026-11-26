# Four-family source audit — T-1240

The product does **not** meet four-family diversity for the audited server
responses. Three distinct URL cards are configurations of the explicitly named
DEPO Storm 3470E2A model. This research task changes no runtime code, knowledge,
canonical keys, evaluation queries, splits or labels. Lead message 2321 assigns
the serialized runtime repair to T-1244. Passing detector tests do not certify
product compliance.

## Reproduce

From the checkout, with the locked dependencies installed:

```bash
uv run --offline --no-sync python docs/audits/family-diversity/audit.py --output data/family-diversity-local.json
uv run --offline --no-sync pytest -q tests/test_family_diversity_audit.py
bash scripts/check.sh
```

The one-shot tool calls the actual FastAPI `/search?q=` entry point with the
genuine committed fixture, then joins `results[:4]` to an independent stdlib XML
reader by `selected_sku`. No server remains running. The production parser
supplies the application's catalogue; its grouping is **not** the family oracle.
The UI renders these API result cards grouped by their sections; no browser
execution or screenshot verification is claimed. Top4 here means API rank order.

The checked-in [responses.json](responses.json) records every card field except
the potentially enormous variants array, retaining its count. It includes each
selected original offer's complete supplied fields, ordered/repeated parameters,
attributes, category/group leaf names, and an extracted-row hash. Supplied titles
are not expanded or repaired when the feed itself truncates them. The report
records SHA-256 values for the source fixture, provenance, audit tool, relevant
runtime modules, UI and knowledge YAML. The base runtime revision was
`702640b4476625afe473eafdf5ecd7c72e2d1c36`.

Population: 2,263 genuine offers / 348 parsed products in the stratified fixture,
not a full-catalogue benchmark. Fixture SHA-256 independently pinned by the
committed provenance and integrity audit:
`33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678`.
The source catalogue is dated `2026-11-25 14:12`; its full-feed hash is declared
in provenance but was **not reverified** here. No full feed/index handoff was
available or needed for this explicitly fixture-scoped audit. This does not
measure frozen held-out quality, latency, live website behaviour or revenue.

## Findings

| Query | Selected original SKUs, API order | Family verdict | Positive identity/constraint review |
|---|---|---|---|
| сервер | 531625, 467607, 467608, 467609 | source-proven-duplicate | Complete DEPO servers supported |
| ноутбук | 496936, 541868, 496935, 496397 | supported-distinct | Explicit laptop series; relevance not fully reviewed |
| система хранения данных | 4072, 450422, 535896, 535893 | ambiguous | Software appears first; no claim that all cards are storage appliances |
| коммутатор | 531861, 37824, 130063, 195981 | supported-distinct | All four are nonrelevant fallback software; no suitable switches claimed |
| антивирус | 503646, 531245, 130063, 456079 | supported-distinct | Family audit only |
| офис | 195981, 473582, 195982, 473568 | supported-distinct | Family audit only |
| операционная система | 447373, 531861, 470010, 469679 | supported-distinct | Family audit only; includes support SKU |
| резервное копирование | 530623, 530285, 536461, 539763 | supported-distinct | Original distinct group/edition leaves; support/storage offers remain visible |
| удаленный доступ | 494431, 173820, 487234, 272978 | supported-distinct | Family audit only; add-on/monitoring suitability not certified |
| astra linux | 517991, 447373, 470010, 469679 | supported-distinct | Expected group 121231 first; one exact family |
| anydesk | 494431, 61065, 531861, 37824 | supported-distinct | Expected group 306539 first; one exact family, selected SKU is an add-on |
| мтс | 535950, 541589, 541591, 531861 | supported-distinct | Three sourced MTS groups first; fourth is fallback |
| крипто про csp 5.0 | 197894, 205735, 205829, 224311 | supported-distinct | Group 22268 first; source selected title explicitly says version 5.0 |
| офис на 10 человек на линуксе | 3040, 2962, 1894, 335766 | supported-distinct | Suitability ambiguous; four families do not prove Linux/ten-user support |
| сервер Depo | 531625, 467607, 467608, 467609 | source-proven-duplicate | Complete DEPO servers supported |
| ноутбук Lenovo | 496936, 541868, 496935, 496397 | supported-distinct | Source-proven vendor failure: Acer/ASUS instead of Lenovo |

These are 13 source-supported distinct responses, two duplicate responses for
the **same** defect, and one ambiguous response. These counts are observations
on this audit's inputs, not an evaluation quality score. Different software
groups/leaf categories are the task's source family boundary; editions in
different original groups are not merged by this audit.

## Minimal server failure witness

Request: `GET /search?q=сервер`. All cards below are marked relevant and section
`По намерению`; these same selected SKUs occur for `сервер Depo`.

| Position | Original SKU | Original full `name` | `Серия сервера` | `Серия процессора` |
|---|---|---|---|---|
| 1 | 531625 | Микросервер DEPO Stream 1040C2X | Stream | Celeron |
| 2 | 467607 | Rack-сервер DEPO Storm 3470E2A | Storm | Xeon Silver |
| 3 | 467608 | Rack-сервер DEPO Storm 3470E2A | Storm | Xeon Gold |
| 4 | 467609 | Rack-сервер DEPO Storm 3470E2A | Storm | Xeon Gold |

The last three original vendor fields are `DEPO`, original `categoryId=86563`,
`Тип продукта=электроника`, and there is no software `group_id`. Their card keys
are respectively:

- `url:https://store.softline.ru/depo/3470e2a-6-467607/`
- `url:https://store.softline.ru/depo/3470e2a-7-467608/`
- `url:https://store.softline.ru/depo/3470e2a-8-467609/`

The complete source titles explicitly name the same model; the CPU difference
does not create a new model family. There are two evidenced models among these
four cards. URLs and SKUs distinguish configurations, not families. The JSON
contains the full source parameters and hashes to inspect RAM/CPU and other
configuration differences without relying on this summary. This witness was
sent to the lead as message 2314; remediation is T-1244.

## Evidence rules and controls

Software identity uses original `group_id` and the named original leaf category.
The AnyDesk control checks all 11 genuine licence URLs belong to the same group
and remain variants of one exact response card. Separate original groups count
as separate source families, even when a broad brand is shared.

For hardware, the audit compares explicit `Серия ноутбука` or `Модель` fields,
or individually reviewed complete DEPO model titles corroborated by server
series/vendor/category. Laptop series differ across all four selected laptops.
The DEPO review is deliberately limited to the four witnessed source SKUs:
neither a common vendor nor `Storm` alone establishes a global family key.
CPU-model/series parameters never establish product-family distinctness.

Storage SKU 535896 (Атлас SA) has no explicit `Модель` parameter, while 450422
has `AS6512RD` and 535893 has `SE-series SE`. AS6512RD and SE have source-supported
different models; comparisons involving SA remain ambiguous. Its distinct URL
and suggestive display name are not sufficient proof. A synthetic local
corruption control removes server-series evidence while retaining equal titles;
the detector must then report ambiguity, not infer a family from title prefixes.

Hard-positive checks run before family classification. One exact family plus
three sourced, honestly labelled other families is a diverse response, not four
exact matches. Likewise the three MTS families do not justify inventing a fourth
MTS group. Vendor mismatch and unknown task constraints are separate findings;
diversity cannot excuse them. The persisted detector witness tests an actual
bad output without requiring that future runtime code keep producing that bug.

## Remaining work

- T-1244 must repair the source-proven server duplicate and recheck actual top4
  without sacrificing complete-server identity or collapsing different models.
- T-1189 owns the Lenovo vendor mismatch (lead message 2350). Linux/task
  suitability still needs owner review; this task does not change their behavior.
- Full-catalogue coverage and source-insufficient hardware grouping remain
  unverified; do not promote ambiguity or this fixture audit to a global proof.
