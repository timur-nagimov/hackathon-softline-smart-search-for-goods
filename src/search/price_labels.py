"""Display supported numeric prices without rounding their decimal values."""

from decimal import Decimal


def decimal_price_text(price: int | float) -> str:
    """Expand the public numeric value to fixed point, independent of context precision."""
    return format(Decimal(str(price)), "f")
