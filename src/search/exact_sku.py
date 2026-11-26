"""Conservative, read-only resolution of complete source SKU identifiers."""

import re
from collections.abc import Sequence
from typing import TypedDict

from search.models import Product

_EXPLICIT = re.compile(r"(?ai:sku)\s+(\S+)")
# These bare tokens can name a product family, year or release. This guard
# declines identity selection; it does not extract or change query constraints.
_VERSION_LIKE = re.compile(
    r"(?:\d{1,3}|20\d{2}|[vV]?\d+(?:[.,]\d+)+(?:[-+][\w.+-]+)?|[vV]\d+)"
)


class ExactSkuResolution(TypedDict):
    product_key: str | None
    sku: str
    explicit: bool
    ambiguous: bool


def resolve_exact_sku(
    query: str, products: Sequence[Product]
) -> ExactSkuResolution | None:
    """Resolve one whole identifier, retaining ambiguity instead of choosing a row.

    Only outer whitespace and an optional ASCII case-insensitive ``SKU ``
    marker are removed. Identifier case, punctuation and Unicode stay literal.
    Extra words (including purchase constraints or exclusions) are not consumed.
    Repeated source rows must agree in every Variant field, including raw data.
    Each call reads the current mutable catalogue without caching or editing it.
    """
    token = query.strip()
    marker = _EXPLICIT.fullmatch(token)
    explicit = marker is not None
    if marker:
        token = marker[1]
    if not token or any(char.isspace() for char in token):
        return None

    first = None
    product_key = None
    ambiguous = not explicit and _VERSION_LIKE.fullmatch(token) is not None
    for product in products:
        for variant in product.variants:
            if variant.sku != token:
                continue
            if first is None:
                first = variant
                product_key = product.product_key
            elif product.product_key != product_key or variant != first:
                ambiguous = True
    if first is None:
        return None
    return {
        "product_key": None if ambiguous else product_key,
        "sku": token,
        "explicit": explicit,
        "ambiguous": ambiguous,
    }
