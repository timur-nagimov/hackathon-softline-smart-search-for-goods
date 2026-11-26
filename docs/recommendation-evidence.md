# Recommendation evidence

Curated on 2026-11-26 by agent A-1011. `SPEC.md` F4 and AC-6/7 govern these
records. These are editorial recommendations, not order or basket statistics.
No order data was supplied; never label them «Часто покупают вместе».

## Consumer contract

`knowledge/relations.yaml` has `schema_version: 1` and an `entries` array.
Each entry has an ID, directed `source` and `target` catalog product keys,
`direction: source_to_target`, `type`, target business `category`, Russian
`reason` and `caveat`, `source_url`, `verified_on`, `verified_by`, and
`evidence_status`. The direction does not imply the reverse recommendation.
Resolve endpoints against the loaded catalog; do not manufacture absent products.
`task_templates` groups entry IDs into the five F4 workflows. A template is a
planning aid, not a validated installation bundle.

`functional_alternative` supports «Альтернатива» with the reason and caveat.
`task_template` supports «Может понадобиться для задачи» with both texts.
Neither status supports a compatibility badge. All current entries explicitly
set `compatibility_badge_eligible: false`. A generic Linux platform list does
not certify every edition/version of a catalog product. Future `compatible_with`
entries must cite a certificate or matrix and scope both product versions,
architectures and editions; consumers must match the chosen SKU configuration.
Unknown configurations, uncertain evidence and stale certificates are unusable
for compatibility badges. No current entry makes a certified compatibility claim.

## Commercial evidence and refresh

`knowledge/promos.json` and `knowledge/prices.json` are deliberately empty arrays:
no current store promotion or complete synchronized competitor comparison has
been verified for this dataset. An empty list means no external badge evidence,
not zero prices or an assertion that the shop has no promotions.

An archived [Allsoft bundle](https://allsoft.ru/offers/vmeste-vygodno-kaspersky-microsoft/)
ended on 2026-01-31 according to the supplied research in
`docs/spec/external-knowledge.md`. It is explicitly unusable for an active
promotion badge and is not imported as a Softline promotion.

Before a demo refresh:

1. Check current robots rules, use permitted public pages only, respect at least
   two seconds between Softline requests, cache dated originals under
   `data/baseline/`, and record retrieval time and page URL. Never automate the
   disallowed Softline `/search/` path or bypass a captcha. A manually saved page
   must retain its real capture provenance.
2. For `/specials/`, verify a specific store product/SKU, start and end timestamps
   with timezone, eligible quantity/customer type, license conditions and
   combinability. Record `source_url`, `observed_at`, `starts_at`, `ends_at`,
   eligible SKU IDs and conditions. Missing dates/eligibility, expired or future
   offers are unusable for badges. A feed discount is independently eligible
   only for a concrete variant with `oldprice > price > 0`.
3. Keep at most six competitor observations. Record store, URL, observation time
   with timezone, exact article, product/edition/version, term, device/user count,
   new/renewal rights, organization eligibility, currency, tax treatment,
   delivery, region, stock, public vs membership price and both actual prices.
   Capture Softline and competitor under the same comparable conditions.
4. Any absent comparison field, mismatch, unknown tax/delivery/customer condition,
   nonpositive price or observation older than 24 hours at display time makes
   a price badge unusable. Future observation timestamps are invalid too.
   Recheck at demo time; a previously valid record can expire. Display a cheaper
   claim only for a positive verified saving, dated and naming the observed shop;
   never claim market-wide lowest price.
5. Update checker/date, retain concise provenance, run `bash scripts/check.sh`,
   and manually inspect reasons, caveats and badges through the demo entry point.

## Evidence limits

Vendor product descriptions establish a function, not feature parity or license
transfer. Office alternatives require customer document/macro testing; Linux
migrations require application and driver checks; remote-access alternatives
require OS/session/security/licensing checks; OCR alternatives require language
and workflow testing. A backup target needs capacity, protocol and restore tests.
Russian-language marketing alone does not establish software-register status.
Sources were reviewed as public vendor pages on the curation date. Astra's
desktop page and Microsoft's Office product function were available through
indexed official-page excerpts; direct overview requests timed out. Those rows
record this verification method and establish only a candidate's function.

## Unavailable source families

`unavailable_source_alternatives` is separate from catalog-to-catalog `entries`.
It has a `source_name` and `source_status: not_in_feed`, with no invented source
product key. FineReader's historical category 36 is not proof of an active offer.
The [vendor replacement case](https://contentai.ru/news/9d1y3ze351-contentreader-pdf-zamenil-inostrannii-so)
supports considering ContentReader for PDF/OCR work; it does not rename FineReader.
The actual target is group 433206, ContentReader PDF 16 Standard. The consumer may
use this row when an unavailable FineReader family is requested, after resolving
the real target against the current catalog. Never show stock or a fabricated
card for the unavailable source.

## Catalog identities

The IDs below were checked against actual offer `group_id` values in the supplied
2026-11-25 feed, not inferred from website slugs or dormant category leaves.
The fixture integrity test checks every directed endpoint against genuine offers.

Independent full-source validation on 2026-11-26 parsed all 136,040 offers,
confirmed all 19 distinct endpoints used here, and confirmed no offer in historical
FineReader group 36. Feed SHA-256:
`27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148`.
The full feed stays outside git. Static tests exercise the same membership rule
on the committed genuine fixture via `uv run pytest tests/test_relation_data.py`.
For an independent genuine feed snapshot, set `RELATION_DATA_FEED=/path/to/feed.xml`
on that command; it changes only the integrity input and never skips any assertion.
The default remains `tests/fixtures/feed_sample.xml`.

| Product key | Leaf product name |
| --- | --- |
| group:121231 | Astra Linux Special Edition |
| group:391338 | Microsoft Office 2024 для дома и бизнеса |
| group:344604 | МойОфис Стандартный 3 |
| group:222227 | «Р7-Офис» для юридических лиц |
| group:286676 | Microsoft Windows 11 Pro (Профессиональная) |
| group:165644 | Операционная система РЕД ОС |
| group:407730 | Альт Рабочая станция 11 |
| group:306539 | AnyDesk |
| group:61968 | TeamViewer |
| group:360667 | RuDesktop |
| group:33846 | RMS Удаленный доступ 7.1 |
| group:433206 | ContentReader PDF 16 Standard |
| group:22268 | КриптоПро CSP 5.0 (contains historical 4.0 SKUs too) |
| group:37267 | Рутокен ЭЦП (Rutoken) |
| group:173614 | Кибер Бэкап Стандартная редакция |
| group:412674 | Кибер Хранилище |
| group:46421 | Эшелон СКАНЕР-ВС |
| group:437421 | MaxPatrol EPP |
| group:3761 | Kaspersky Small Office Security |

Group 399616, Р7-Офис Профессиональный, was rejected as a dormant category;
group 222227 has genuine offers. Group 37267 contains a token product but is
grouped as software by this feed; preserve catalog identity and inspect the
selected SKU/model rather than guessing product type from the name.
