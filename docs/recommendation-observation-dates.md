# Observation dates for catalogue alternatives

`search.recommend.recommend(query, products, matched_keys, knowledge_dir="knowledge", *, now=None)`
keeps its signature. This policy applies only to generated `catalog_category`
alternatives for real unavailable catalogue products. Their functional category
overlap suggests a possible alternative; it does not certify compatibility,
equivalence, a current offer or a discount. SKU selection, prices and URLs retain
the existing recommendation behavior.

The evidence comes from both products' `raw_fields.catalog_date`, preserved by
the feed parser from the YML root. The request clock never supplies an observation.
The recommendation's `source` remains the unavailable source product's selected
SKU URL, and its `url` remains the target's selected SKU URL.

Each generated row's `provenance.catalog_observations` records `source` and
`target` separately, each with `product_key`, selected `sku`, `url`, original
`catalog_date` and validated calendar `date`. Original values, including malformed
JSON values, are copied without alteration. Missing values are represented by
null. All nested metadata are response-owned snapshots.

Validation follows the existing feed badge observation policy in
[`search.badges._feed_observation_date`](../src/search/badges.py): extended ISO
`YYYY-MM-DD`, optionally followed by a space or `T` and hours/minutes, optional
seconds/fraction and `Z` or an explicit offset. YML timestamps without a timezone
are supported. Impossible dates, other formats and nonstrings are unknown. An
aware timestamp after `now` is unknown; a date or naive timestamp whose calendar
day is after the UTC request day is unknown. A timestamp's calendar day is kept
as reported, without shifting it to another timezone.

The deterministic aggregation policy is:

- Two valid observations on the same calendar day: card `date` and
  `provenance.verified_on` equal that day. Different times on that day remain
  visible in the original observation fields.
- Missing, malformed or future observation on either side: those fields are
  null. Any independently valid observation remains in `catalog_observations`.
- Two valid but differing days: those fields are null; both supplied dates
  remain in `catalog_observations`. Neither newer nor older evidence is chosen
  to imply a shared observation.

Unknown dates keep the alternative visible, with the explicit caveat
“Дата общего наблюдения каталога неизвестна.” Moving the clock within or after
the observation day does not refresh a date. Moving it before an observation
can make the date unknown, without rewriting the original evidence. No freshness
claim is attached to the catalogue relation.

Curated relations keep their supplied `source_url`, `verified_on` and provenance.
They still require valid nonfuture evidence and the existing evidence-status
checks. Certified compatibility still requires a current `valid_until`, matrix
URL and exact SKU/configuration bindings. Commercial badges independently retain
their runtime active-interval and freshness checks. Unknown catalogue dates do
not bypass any of these checks.

Run `uv run --offline --no-sync pytest -q tests/test_recommend_observation_dates.py`.
The genuine feed fixture passes through `/search` for Adobe Acrobat Standard,
Stimulsoft PDF Forms and Microsoft Office Outlook for Mac 2021 under historical,
current and future injected clocks. Separately labeled synthetic controls cover
missing, malformed, future and differing dates, leap-day and timezone timestamps,
SKU price/URL preservation, curated dates and compatibility expiry, and nested
mutation isolation. These are fixture correctness checks, not live offer evidence.
