"""Public comparison badges at the limits of the supported numeric prices."""

import re
from decimal import Decimal, localcontext

import pytest
from test_badge_savings_precision import NOW, synthetic_comparison

from search import project_path
from search.badges import badges_for_variant


@pytest.mark.parametrize(
    "own,competitor,decimal_saving",
    [
        (1_152_921_504_606_847_201, 1.1529215046068472e18, -1),
        (1_000_000_000_000_000_100, 1.0000000000000001e18, 0),
    ],
    ids=["negative-decimal-saving", "zero-decimal-saving"],
)
def test_binary_price_order_cannot_create_decimal_savings(own, competitor, decimal_saving):
    assert competitor > own
    assert Decimal(str(competitor)) - Decimal(own) == decimal_saving
    product, variant, row = synthetic_comparison(own, competitor)
    assert badges_for_variant(product, variant, prices=[row], now=NOW) == []


def test_savings_ignore_callers_decimal_exponent_limits():
    product, variant, row = synthetic_comparison(100, 8325352900.0)
    expected, = badges_for_variant(product, variant, prices=[row], now=NOW)
    assert expected["delta"] == 8325352800
    with localcontext(prec=3, Emax=5, Emin=-5) as context:
        before = repr(context)  # Includes exponent limits, rounding, flags and traps.
        assert badges_for_variant(product, variant, prices=[row], now=NOW) == [expected]
        assert repr(context) == before


def test_precision_document_omits_machine_and_agflow_run_details():
    document = project_path("docs/badge-savings-precision.md").read_text(encoding="utf-8")
    for pattern in (
        r"/(?:Users|home)/[^/\s]+/|[A-Z]:\\Users\\",
        r"\b(?:PID|PGID)\s*[:=#]?\s*\d+\b",
        r"\bhost(?:name)?\s*(?:[:=]|was\b|is\b)\s*`?[\w.-]+",
        r"\b(?:messages?|admission)\s+#\d+",
    ):
        assert not re.search(pattern, document, re.IGNORECASE)
