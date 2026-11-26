# Financial model units and scenario boundaries

T-1076 independently audits SPEC F6.5 / AC-10's model component through
`search.effect.effect_scenarios` and the one-shot `python -m search.effect --index …`
entry point. It does not validate the final analytics report or measure business uplift.
The implementation and existing `tests/test_effect.py` were inspected before adding
`tests/test_effect_units_audit.py`; existing invalid-price and default-scenario checks
were not duplicated. No product defect was reproduced in the audited cases.

## A1: independent dimensional checks

**Every numeric scenario below is synthetic arithmetic, not a revenue estimate.**
Conversion is a fraction of recovered failed queries; recovery is a fraction of failed
queries. Neither fraction is a percentage-point change in overall search conversion.
Daily quantities become period quantities exactly once, using the explicit `days` input.
A period means a modeled horizon, not necessarily a calendar month.

For synthetic prices 120 and 480, the basket proxy is 300 input monetary units per order.
At 240 searches/day, 25% failures and 30 days, there are 7,200 searches and 1,800 failures
per period. The independently calculated scenarios are:

| Assumed recovery | Recovered queries/month | Orders/month at 8–20% conversion | Gross modeled currency units/month |
| --- | ---: | ---: | ---: |
| 12.5% | 225 | 18–45 | 5,400–13,500 |
| 50% | 900 | 72–180 | 21,600–54,000 |

The test compares those constants with a second call representing the same 7,200 searches
in a single modeled day (`days=1`). Both period totals agree; this single-day call is a
unit-equivalence check, not a recommendation to label monthly traffic as daily traffic.
Adding unknown/zero prices to the daily case does not dilute its basket proxy.

A separate synthetic 28-day case uses 125 searches/day, 20% failures, 40% recovery and
0–15% conversion. Its 10 recovered queries/day produce 0–1.5 orders/day and 0–42 per
period. With a proxy of 50, period value is 0–2,100. The parallel 10% recovery scenario
produces 0–10.5 period orders and 0–525 value. Descending recovery input order retains
the correct association. A 31-day case with full failure, recovery and conversion turns
7.5 searches/day into exactly 232.5 period orders, preserving fractional expectations.

The genuine versioned fixture is checked separately against prices read directly from
XML, independently of the product loader. It contains 2,263 offers: 2,161 positive prices
and 102 unknown prices. Their mean positive SKU price is approximately 393,286.5125 RUR.
This is a fixture price statistic, **not average order value or a full-feed estimate**.
Fixture SHA-256: `33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678`.
The CLI's total, known, unknown and basket-proxy values agree with that independent XML
population. Synthetic CLI currency tests confirm RUB and RUR can share one population;
an unpriced USD variant stays unknown, while a priced USD variant rejects the calculation
without printing financial JSON. The pure function requires callers to supply one common
unit; it has no currency metadata or exchange-rate facility.

## A2: accepted zero scenarios and rejected assumptions

| Boundary | Audited result |
| --- | --- |
| Zero traffic, failures, recovery or conversion individually | Valid; all modeled orders are zero. With known prices, value is zero. With unknown prices, value remains null with a reason, even though orders are zero. |
| Full failure/recovery/conversion, identical conversion bounds | Valid; full conversion cannot create more orders than recovered queries. Fractional expected order counts remain valid. |
| NaN traffic, enormous integer traffic, NaN conversion, boolean conversion, infinite recovery, float-valued days | ValueError, including when prices are unavailable; missing price evidence does not bypass assumption validation. |
| Finite daily traffic whose period orders overflow JSON numbers | ValueError even without price inputs; no nonfinite order output is returned. |
| Ordinary daily traffic with an excessively large integer horizon | ValueError when calculated period outputs overflow. |

Existing tests additionally cover negative prices, nonfinite and boolean prices, zero/missing
price exclusion, rates outside [0,1], empty recovery lists, reversed conversion bounds,
invalid horizons, and revenue overflow. Zero price means unknown, never a free basket;
negative price is invalid. The new tests target combinations not covered there.

All zero/unknown scenarios retain `measured_order_data_available=false` and
`causal_uplift_claimed=false`; the genuine CLI test also confirms recovery remains assumed.
No tested price population, including genuine feed rows, establishes actual revenue uplift.

## Reproduction and handoff

Run `uv run --offline --no-sync pytest -q tests/test_effect_units_audit.py` for the 22 audit
cases. `bash scripts/check.sh` is the required repository-wide lint and test check.
Tests use temporary indexes and one-shot subprocesses, without network acquisition or a
running server. Only the audit tests and this note change; no public interface changes.

T-1013 remains responsible for incorporating the model into the final F6 analytics report,
using genuine price data, explicit units/horizon and the model's assumptions/limitations.
This audit provides regression evidence for the model component, not AC-10 report acceptance.
