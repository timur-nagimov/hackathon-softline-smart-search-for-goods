# Catalogue prices in financial scenarios

`search.effect` and `search.analytics` use the shared
`search.catalogue_prices.catalogue_price_population(products)` through
`search.effect.catalogue_effect_scenarios(products)`. This is an adapter over
catalogue evidence, not an order-value measurement. The pure
`effect_scenarios(prices)` still accepts scalar observations: equal scalar values
remain separate observations, because they carry no SKU identity.

The adapter groups by the exact SKU string across all products, independently of
product key, row order, names, URLs, availability and product minimum price.
Identical known evidence contributes one price. Missing/zero rows stay unknown;
they neither contradict nor confirm a price. A SKU with one known price and some
unknown rows contributes that known price once. A SKU with no positive known
price contributes no basket value. Source zero remains unknown, never free.

RUB and RUR explicitly denote the same ruble unit. Two different positive amounts
or normalized currencies for one SKU exclude that whole SKU, with reason
`contradictory_known_price_or_currency` and sorted known evidence. No first,
cheapest or average contradictory price is chosen. Nonconflicting known evidence
in any currency other than RUB/RUR rejects both entry points; there is no FX.
A conflicting RUB/USD SKU is excluded and disclosed, rather than converted.
Currencies attached only to unknown rows do not establish a monetary amount.

The model's `catalogue_price_population` records these denominators:

| Field | Definition |
| --- | --- |
| `raw_row_count` | All retained variant rows, including repeats |
| `raw_known_row_count`, `raw_unknown_row_count` | Positive and missing/zero source rows |
| `unique_sku_count` | Distinct SKU identities across products |
| `duplicate_row_count` | Raw rows minus unique SKUs; excess rows, not participating rows |
| `known_sku_count` | Nonconflicting positive-price SKUs used in mean/median |
| `unknown_sku_count` | SKUs with only missing/zero prices |
| `excluded_conflict_count` | SKUs excluded for contradictory known evidence |
| `conflicts` | Deterministic SKU, reason and normalized amount/currency evidence |

`unique_sku_count = known_sku_count + unknown_sku_count + excluded_conflict_count`.
Model `prices.total_count` counts unique SKUs, `known_count` counts usable SKUs,
`excluded_unknown_count` excludes conflicts, and `excluded_conflict_count` counts
conflicts separately. All these fields appear in the HTML's financial model;
its visible table distinguishes raw rows, excess repeats and unique SKU counts.
Catalogue audit diagnostics still operate on original rows. In particular,
audit `repeated_skus` counts participating rows, unlike `duplicate_row_count`.
No catalogue objects or source rows are modified.

Synthetic control: A=100 RUB and B=400 RUR have mean/median 250 RUB. Adding
another A=100 RUR anywhere leaves that population and the default 10% recovery
scenario (250–500 RUB/day) unchanged, while raw rows increase from two to three.
Conflicting A evidence excludes A; missing evidence never becomes zero revenue.
If all SKUs are unknown or excluded, revenue and basket proxy are unavailable
(`null`) with a reason, while assumed order scenarios remain calculable.

Amounts are compared using their exact decimal representation, without monetary
rounding or a tolerance that might hide contradictions. Model calculations retain
the scalar function's Decimal arithmetic and finite JSON numeric outputs; HTML
displays modelled money in whole rubles with grouped thousands. Other displayed
decimals use a comma. The observed median catalogue price retains kopecks;
the basket-proxy mean and scenario revenue use whole rubles. JSON details
retain exact numeric values without presentation rounding.
The model still assumes traffic, recovery and conversion; it claims no measured
orders, average order value, revenue uplift or causal effect.

`uv run --offline --no-sync pytest tests/test_catalogue_price_population.py`
exercises both actual module CLIs, the HTML renderer, cross-product and within-product
repeats, reversed order, conflicts, all-unknown inputs, mixed currencies and fractional
amounts. These are labelled synthetic controls. No historical full-feed delta is
claimed: the previously measured genuine full catalogue had zero repeated SKUs.
Published report regeneration remains with T-1156 after reviewed integration.
