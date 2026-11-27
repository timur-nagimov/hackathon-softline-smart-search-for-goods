"""Private products.json decoder guarding source members and exact money."""

import json
from decimal import Decimal, InvalidOperation
from math import isfinite

from search.source_json import unique_object_pairs


class _FloatToken(str):
    """Retain a JSON fractional/exponent token until its field is known."""


def _check(value, location):
    if not isinstance(value, _FloatToken):
        return  # Integers stay exact; constructors handle null and invalid types.
    number = float(value)
    try:
        supported = isfinite(number) and Decimal(value) == Decimal(str(number))
    except InvalidOperation:
        supported = False
    if not supported:
        raise ValueError(
            f"Unsupported monetary precision at {location}: "
            "source decimal cannot be represented without value loss"
        )


def _restore_numbers(value):
    """Return ordinary JSON types, including for unvalidated raw metadata."""
    if isinstance(value, _FloatToken):
        return float(value)
    if isinstance(value, list):
        for index, item in enumerate(value):
            value[index] = _restore_numbers(item)
    elif isinstance(value, dict):
        for key, item in value.items():
            value[key] = _restore_numbers(item)
    return value


def _loads_products(payload: str | bytes, **decoder_options):
    """Reject duplicate members and monetary loss before returning product rows.

    Only Product.min_price and Variant.price/oldprice are monetary evidence.
    Integers keep json's exact int decoding. Fractional/exponent tokens must equal
    Decimal(str(float(token))), the existing downstream decimal-value semantics;
    this intentionally accepts 0.1 without requiring exact binary representation.
    Every object, including raw metadata, must have unique decoded member names.
    Caller strictness hooks (including the inspector's duplicate hook) survive.
    Other JSON data retains normal decoding.
    """
    decoder_options.setdefault("object_pairs_hook", unique_object_pairs)
    rows = json.loads(payload, parse_float=_FloatToken, **decoder_options)
    if isinstance(rows, list):
        for index, row in enumerate(rows):
            if not isinstance(row, dict):
                continue
            _check(row.get("min_price"), f"products[{index}].min_price")
            variants = row.get("variants", [])
            if isinstance(variants, list):
                for variant_index, variant in enumerate(variants):
                    if isinstance(variant, dict):
                        for field in ("price", "oldprice"):
                            _check(variant.get(field),
                                   f"products[{index}].variants[{variant_index}].{field}")
    return _restore_numbers(rows)
