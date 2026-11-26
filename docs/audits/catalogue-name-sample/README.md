# Fixed original-name diagnostic, T-1256

This is a **70/12538 partial diagnostic** of source-original display names, in
lexicographic product_key order: limit 10 at offsets 0, 2000, 4000, 6000, 8000,
10000 and 12000. It is not a representative sample, held-out quality evaluation,
customer demand, popularity or a statement about every natural query. Failure of
one original name does not prove a product cannot be reached by another query.

The plan and source snapshots were committed in `e456408` before any query.
Measurement code revision was `20fd4dcfa401dc34d1345b407cbc2d7d72bf9668`;
the plan commit changed evidence files only. All seven fresh public CLI processes
used `PYTHONHASHSEED=0`, the same consumer-owned ordinary completed generation,
and unchanged catalogue, knowledge, configuration and runtime hashes. The later
required main merge `3481e15` added unrelated operating-cost functionality after
measurement; these observations retain the original measurement revision.

| Observation | Count |
| --- | ---: |
| Selected / observed / unscored | 70 / 70 / 0 |
| Relevant self at rank 1 | 69 / 70 |
| Relevant self in top 4 | 69 / 70 |
| Selected rows with exact-name collisions | 1 / 70 |
| Unambiguous relevant self at rank 1 / in top 4 | 69 / 69, both |
| Relevant cards in top 4 | 70 / 280 cards |
| Queries with 1 relevant card in top 4 | 70 / 70 |
| Engine unknown intents | 0 / 70 |
| Own cards with no parsed requirements | 67 / 69 own cards |
| Own-card requirement assertions | 2 match, 0 unknown, 0 conflict |
| All top-four requirement assertions, including fallbacks | 2 match, 6 unknown, 0 conflict |
| No own card available for SKU inspection | 1 / 70 |

All responses contain four distinct cards. Relevance here means the engine's
explicit boolean, not independent human relevance judgement. The three fallback
cards per query do not count as relevant reachability. Catalogue metadata from
the existing CLI reports 584 exact-name collision groups involving 1352 identities;
this is an inventory of names, not additional search observations. No extra
catalogue-wide queries or automatic alias tuning were run.

## Identity and selected-SKU suitability

An exact-name self-hit does not certify SKU suitability. Empty constraint maps
mean no requirements were parsed; they do not establish that capacity, platform,
edition or compatibility was checked. The two reported `version: match`
assertions concern camera lens measurements, and require parser review:

The six unknown requirement assertions belong to fallback cards from the two
camera-name queries. They remain unconfirmed. Of 280 returned cards, 272 have
empty constraint-status maps; none establishes general SKU suitability.

* SKU 451723, original name `Камера видеонаблюдения IP Hikvision iDS-TCM203-A/R/2812(850nm)(C) 2.8-12мм цв. корп.:белый`,
  key `url:https://store.softline.ru/hikvision/ids-tcm203-a-r-2812-850nm-c-451723/`.
* SKU 453857, original name `Камера видеонаблюдения аналоговая HiWatch DS-T203L(C)(2.8mm) 2.8-2.8мм цв.`,
  key `url:https://store.softline.ru/hiwatch/ds-t203l-c-2-8mm-453857/`.

Each exact original name produces `constraints={"version":"2.8"}` and selects
its own SKU with `constraint_status={"version":"match"}`. This is observed
identity success with a suspicious requirement interpretation, not evidence of
software-version suitability. Original XML in `witness-source.xml.json` preserves
the source lens values; complete understanding/cards are in `raw-8000.json.gz`.

The one self miss is original `Ламинатор Fellowes Ion A3`, selected source key
`url:https://store.softline.ru/hikvision/fs-45602-446202/`, SKU 446202. The feed
also has exactly that name under `url:https://store.softline.ru/fellowes/fs-45602-399989/`,
SKU 399989. The relevant first card selects the latter (SKU 399989); the sampled
Hikvision-path identity is absent from top four. This is a source-backed
name/identity collision with a vendor-path inconsistency, not an unambiguous
product-name failure. Both original offers are retained in the XML witness file.
No other unambiguous original-name gap was observed in these 70 rows. This does
not establish that the remaining catalogue has no naming gaps.

Both findings were reported immediately to the lead in agflow message **2467**
with exact names, keys, SKUs and outputs. Board searches `Fellowes` and `2.8`
found no assigned matching defect. Lead message **2478** assigned the optical
parser issue to **T-1260**, and the exact queries/source/raw handoff was sent to
that task. The laminator is an upstream catalogue-quality issue: the catalogue
owner should verify the vendor and URL against the original offer and correct
the supplied source upstream if erroneous. No unique-answer runtime defect or
catalogue-preserving grouping correction has been established. This evidence
task makes no production changes.
Known group:12018 / SKU 14532 remains owned by T-1125 and is outside this sample;
the assigned hardware-vendor, capacity and other defect scopes were not retuned.

## Provenance and reproduction

`expected.json` was received independently in agflow message 2454 from A-1250,
before copying all four canonical files. `verification.json` records the source
URL, acquisition/catalogue dates, producer build revision, expected/observed
SHA-256, SQLite integrity and row count. Feed and products hashes independently
match the inherited original feed and 12538-product catalogue. The producer's
fresh SQLite/metadata legitimately differ from the older R1001 generation.
Raw full feed/index remain ignored at `data/catalogue-name-sample/`; no source
files depend on another worker's workspace lifetime or publication symlinks.

Run from the repository root, with that verified local generation available:

```bash
uv run --offline --no-sync python docs/audits/catalogue-name-sample/measure.py measure
uv run --offline --no-sync python docs/audits/catalogue-name-sample/summarize.py
uv run --offline --no-sync pytest -q tests/test_catalogue_name_sample_evidence.py
```

Do not run `prepare` over the frozen plan when replaying. Each `command-*.json`
records exact argv, seed, exit status, stdout and stderr. `raw-*.json.gz` is a
lossless gzip archive of complete CLI response bodies, including variants and
recommendations, never a projection. `report-*.json` retains the CLI's compact
observations and full before/after inventories. `selected-source.json.gz`
contains complete canonical source records for the selected 70 products.
`original-names.json` ties those product names to original XML categories/offers.
`observations.json` joins selected-SKU evidence separately from identity metrics;
`summary.json` aggregates it. `manifest.json` hashes all evidence files.

The artifact tests independently recompute counts, joins, collisions, hash
inventories and source-original names. Explicit synthetic mutations cover missing,
null, malformed, mismatched-query, missing-relevance, duplicate, fallback-only
and observed-empty responses. Missing/invalid evidence is unscored; valid empty
or fallback-only observations are misses and can never be successful reachability.
