"""Transparent financial scenarios; catalogue prices are a basket proxy, not orders.

Run ``python -m search.effect --index data/index`` for deterministic readable JSON.
The catalogue adapter counts each SKU once, never product minima. The pure function
accepts scalar price observations without identity deduplication.
No traffic, order history, measured conversion or causal revenue uplift is inferred.
"""

import argparse
import json
from collections.abc import Iterable
from decimal import Decimal, localcontext
from math import isfinite
from pathlib import Path
from statistics import median

from search import project_path
from search.catalogue_prices import catalogue_price_population


def _number(value: object, name: str, *, maximum: int | None = None) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite nonnegative number")
    try:
        valid = isfinite(value) and value >= 0
    except OverflowError:
        valid = False
    if not valid or (maximum is not None and value > maximum):
        raise ValueError(f"{name} must be finite and between 0 and {maximum or 'infinity'}")
    return Decimal(str(value))


def _json_number(value: Decimal) -> float:
    result = float(value)
    if not isfinite(result):
        raise ValueError("Calculated output exceeds finite JSON number range")
    return result


def effect_scenarios(
    prices: Iterable[float | None],
    *,
    searches_per_day: float = 500,
    failure_rate: float = .40,
    conversion_range: tuple[float, float] = (.05, .10),
    recovery_rates: Iterable[float] = (.1, .25, .5),
    days: int = 30,
) -> dict:
    """Return JSON values with explicit denominators, assumptions and sensitivity.

    Supply one actual price per variant in one common monetary unit. None and zero
    mean unknown: excluded from the mean/median but counted. Negative, boolean,
    nonnumeric and nonfinite inputs raise ValueError. Rates are in [0, 1]; days is
    a positive integer. Zero searches and zero rates are valid.

    ``prices.mean`` and ``prices.basket_proxy`` are the arithmetic mean of positive
    catalogue variant prices, not measured average order value. Scenarios expose
    daily/period low/high modeled orders and revenue, preserving input recovery
    order. Revenue ranges are null with a reason if no price is known. Assumption
    sources, formulas and limitations travel with the result for report consumers.
    """
    searches = _number(searches_per_day, "searches_per_day")
    failure = _number(failure_rate, "failure_rate", maximum=1)
    if isinstance(days, bool) or not isinstance(days, int) or days <= 0:
        raise ValueError("days must be a positive integer")
    conversions = list(conversion_range)
    if len(conversions) != 2:
        raise ValueError("conversion_range must contain exactly two bounds")
    low, high = [_number(v, "conversion_range", maximum=1) for v in conversions]
    if low > high:
        raise ValueError("conversion_range must be ordered low to high")
    recoveries = [_number(v, "recovery_rates", maximum=1) for v in recovery_rates]
    if not recoveries:
        raise ValueError("recovery_rates must contain at least one assumption")
    known = []
    total = 0
    for price in prices:
        total += 1
        if price is None:
            continue
        value = _number(price, "price")
        if value > 0:
            known.append(value)

    with localcontext() as context:
        context.prec = 40
        mean = sum(known, Decimal(0)) / len(known) if known else None
        unavailable = (
            None if known else "No positive known variant prices; basket proxy unavailable"
        )
        failed = searches * failure

        def bounds(base: Decimal, multiplier: Decimal = Decimal(1)) -> dict:
            return {
                "low": _json_number(base * low * multiplier),
                "high": _json_number(base * high * multiplier),
            }

        scenarios = []
        for recovery in recoveries:
            recovered = failed * recovery
            scenarios.append({
                "recovery_rate": _json_number(recovery),
                "daily_recovered_queries": _json_number(recovered),
                "modeled_incremental_orders": {
                    "daily": bounds(recovered), "period": bounds(recovered, Decimal(days)),
                },
                "modeled_incremental_revenue": {
                    "daily": bounds(recovered, mean) if mean is not None else None,
                    "period": bounds(recovered, mean * days) if mean is not None else None,
                },
                "unavailable_reason": unavailable,
            })
        return {
            "kind": "financial_scenario_model",
            "assumptions": {
                "searches_per_day": _json_number(searches),
                "failure_rate": _json_number(failure),
                "conversion_range": [_json_number(low), _json_number(high)],
                "recovery_rates": [_json_number(v) for v in recoveries],
                "days": days,
                "sources": {
                    "searches_per_day": "SPEC §0 / F6 defaults; caller-configurable assumption",
                    "failure_rate": "SPEC §0 / F6 default; caller-configurable assumption",
                    "conversion_range": "SPEC §0 / F6 defaults; assumed for recovered searches",
                    "recovery_rates": "Scenario assumptions; not observed recovery rates",
                    "days": "Caller-configurable modeling horizon",
                    "basket_proxy": "Arithmetic mean of supplied positive actual variant prices",
                },
                "basket_proxy": "mean_positive_catalog_variant_price",
                "recovery_is_assumed": True,
                "measured_order_data_available": False,
                "causal_uplift_claimed": False,
                "price_unit": "input_price_units",
                "formulas": {
                    "daily_failed_queries": "searches_per_day * failure_rate",
                    "daily_recovered_queries": "daily_failed_queries * recovery_rate",
                    "daily_modeled_incremental_orders":
                        "daily_recovered_queries * conversion_range",
                    "daily_modeled_incremental_revenue":
                        "daily_modeled_incremental_orders * basket_proxy",
                    "period": "daily * days",
                },
            },
            "prices": {
                "total_count": total,
                "known_count": len(known),
                "excluded_unknown_count": total - len(known),
                "mean": _json_number(mean) if mean is not None else None,
                "median": _json_number(median(known)) if known else None,
                "basket_proxy": _json_number(mean) if mean is not None else None,
                "unavailable_reason": unavailable,
            },
            "daily_failed_queries": _json_number(failed),
            "scenarios": scenarios,
            "limitations": [
                "Scenario model, not a measurement or causal revenue uplift claim.",
                "Catalogue basket proxy is not measured average order value; "
                "unknown prices excluded",
                "No order or traffic logs used; conversion and recovery are assumptions.",
                "Known catalogue prices may not represent actual baskets or license quantities.",
                "Revenue is gross modeled value, not profit; costs, taxes and repeats unmodeled.",
            ],
        }


def catalogue_effect_scenarios(products) -> dict:
    """Adapt catalogue SKU evidence to the unchanged scalar scenario model."""
    population = catalogue_price_population(products)
    result = effect_scenarios(population.prices)
    diagnostics = population.diagnostics
    result["catalogue_price_population"] = diagnostics
    # None placeholders for conflicts must not be described as missing evidence.
    result["prices"]["excluded_unknown_count"] = diagnostics["unknown_sku_count"]
    result["prices"]["excluded_conflict_count"] = diagnostics["excluded_conflict_count"]
    if not diagnostics["known_sku_count"] and diagnostics["excluded_conflict_count"]:
        reason = "No positive nonconflicting catalogue SKU prices; basket proxy unavailable"
        result["prices"]["unavailable_reason"] = reason
        for scenario in result["scenarios"]:
            scenario["unavailable_reason"] = reason
    result["assumptions"]["price_unit"] = "RUB"
    result["assumptions"]["sources"]["basket_proxy"] = (
        "Arithmetic mean of positive nonconflicting catalogue SKU prices, once per SKU"
    )
    result["limitations"].append(
        "Repeated SKU rows do not add weight; contradictory known price/currency "
        "evidence excludes that SKU. Raw catalogue rows are preserved."
    )
    return result


def main() -> None:
    from search.build import load_products

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index", type=Path, default=project_path("data/index"))
    args = parser.parse_args()
    try:
        products = load_products(args.index)
        result = catalogue_effect_scenarios(products)
        result["input"] = {
            "index": str(args.index),
            "product_count": len(products),
            "price_population": "actual_catalog_variants_once_per_sku; no product minima",
            "currency": "RUB" if result["prices"]["known_count"] else None,
        }
    except (OSError, ValueError, TypeError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
