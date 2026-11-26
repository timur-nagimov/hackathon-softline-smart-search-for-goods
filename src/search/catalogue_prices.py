"""SKU-scoped price evidence for catalogue financial models, without row mutation."""

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal
from math import isfinite

from search.models import Product


@dataclass(frozen=True)
class CataloguePricePopulation:
    prices: tuple[int | float | None, ...]
    diagnostics: dict


def catalogue_price_population(products: Iterable[Product]) -> CataloguePricePopulation:
    """One observation per exact SKU across all products, in sorted SKU order.

    Unknown/zero rows cannot contradict or confirm a known price. Distinct positive
    (amount, currency) evidence excludes the entire SKU. RUB and RUR are aliases;
    no other currency equivalence or conversion is inferred. Nonconflicting known
    non-RUB evidence still rejects the population, as the existing CLIs did.
    """
    evidence = defaultdict(set)
    raw_rows = raw_unknown = 0
    currencies = set()
    for product in products:
        for variant in product.variants:
            if not isinstance(variant.sku, str) or not variant.sku.strip():
                raise ValueError("Catalogue price evidence requires a nonempty SKU identity")
            known = evidence[variant.sku]
            raw_rows += 1
            price = variant.price
            if price is None or (not isinstance(price, bool) and price == 0):
                raw_unknown += 1
                continue
            if (isinstance(price, bool) or not isinstance(price, (int, float))
                    or not isfinite(price) or price < 0):
                raise ValueError("Catalogue price must be finite and nonnegative or None")
            currency = "RUB" if variant.currency in {"RUB", "RUR"} else variant.currency
            currencies.add(variant.currency)
            known.add((Decimal(str(price)), currency))

    prices, conflicts = [], []
    unknown = known_count = 0
    unsupported = set()

    def number(amount):
        # Preserve integral amounts exactly, including integers above float precision.
        return int(amount) if amount == amount.to_integral_value() else float(amount)

    for sku, known in sorted(evidence.items()):
        if len(known) > 1:
            conflicts.append({
                "sku": sku,
                "reason": "contradictory_known_price_or_currency",
                "known_evidence": [
                    {"amount": number(amount), "currency": currency}
                    for amount, currency in sorted(known)
                ],
            })
            prices.append(None)
        elif known:
            amount, currency = next(iter(known))
            if currency != "RUB":
                unsupported.add(currency)
            prices.append(number(amount))
            known_count += 1
        else:
            prices.append(None)
            unknown += 1
    if unsupported:
        raise ValueError("Catalogue model requires RUB/RUR prices; "
                         "currency conversion is not modeled")
    return CataloguePricePopulation(tuple(prices), {
        "identity": "exact SKU across all catalogue products",
        "raw_row_count": raw_rows,
        "raw_known_row_count": raw_rows - raw_unknown,
        "raw_unknown_row_count": raw_unknown,
        "unique_sku_count": len(evidence),
        "duplicate_row_count": raw_rows - len(evidence),
        "known_sku_count": known_count,
        "unknown_sku_count": unknown,
        "excluded_conflict_count": len(conflicts),
        "conflicts": conflicts,
        "observed_known_currencies": sorted(currencies),
        "currency_policy": "RUB and RUR are aliases; no FX; conflicting SKUs excluded",
        "unknown_policy": "Missing/zero rows stay unknown; known evidence is counted once",
        "denominator": "unique_sku_count = known + unknown + excluded conflicts",
    })
