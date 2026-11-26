"""Independent unit audit; all arithmetic examples are synthetic, never estimates."""

import json
import subprocess
import sys
from decimal import Decimal
from pathlib import Path
from xml.etree import ElementTree

import pytest

from search.build import build_index
from search.effect import effect_scenarios
from search.models import Product, Variant


def test_synthetic_same_traffic_in_daily_and_monthly_units():
    # 240/day for 30 days and 7200 over one modeled period represent equal traffic.
    # 7200 searches -> 1800 failures -> 225/900 recovered -> 18..45 / 72..180 orders.
    # Basket proxy (120 + 480) / 2 = 300; monthly revenue = 5400..13500 / 21600..54000.
    common = dict(failure_rate=.25, conversion_range=(.08, .20), recovery_rates=(.125, .5))
    daily = effect_scenarios([120, 480, None, 0], searches_per_day=240, days=30, **common)
    monthly = effect_scenarios([120, 480], searches_per_day=7200, days=1, **common)
    expected = [
        ({"low": 18, "high": 45}, {"low": 5400, "high": 13500}),
        ({"low": 72, "high": 180}, {"low": 21600, "high": 54000}),
    ]
    for by_day, by_month, (orders, money) in zip(
        daily["scenarios"], monthly["scenarios"], expected, strict=True,
    ):
        assert by_day["modeled_incremental_orders"]["period"] == orders
        assert by_month["modeled_incremental_orders"]["daily"] == orders
        assert by_month["modeled_incremental_orders"]["period"] == orders
        assert by_day["modeled_incremental_revenue"]["period"] == money
        assert by_month["modeled_incremental_revenue"]["period"] == money
    assert daily["assumptions"]["days"] == 30
    assert monthly["assumptions"]["days"] == 1
    assert daily["assumptions"]["searches_per_day"] == 240
    assert monthly["assumptions"]["searches_per_day"] == 7200


def test_synthetic_conversion_denominator_is_recovered_queries_and_horizon_is_explicit():
    # A 28-day February: 125/day -> 25 failed/day -> 10 recovered/day.
    # 0..15% conversion of those TEN gives 0..1.5 orders/day, 0..42 per period.
    # Deliberately descending recovery assumptions also check scenario association.
    result = effect_scenarios(
        [20, 80], searches_per_day=125, failure_rate=.2,
        recovery_rates=(.4, .1), conversion_range=(0, .15), days=28,
    )
    first, second = result["scenarios"]
    assert first["daily_recovered_queries"] == 10
    assert first["modeled_incremental_orders"] == {
        "daily": {"low": 0, "high": 1.5}, "period": {"low": 0, "high": 42},
    }
    assert first["modeled_incremental_revenue"]["period"] == {"low": 0, "high": 2100}
    assert second["recovery_rate"] == .1
    assert second["modeled_incremental_orders"]["period"] == {"low": 0, "high": 10.5}
    assert second["modeled_incremental_revenue"]["period"] == {"low": 0, "high": 525}


@pytest.mark.parametrize("zero_factor", [
    {"searches_per_day": 0}, {"failure_rate": 0},
    {"recovery_rates": [0]}, {"conversion_range": (0, 0)},
], ids=["no-traffic", "no-failures", "no-recovery", "no-conversion"])
@pytest.mark.parametrize("prices", [[25], [None, 0]], ids=["known", "unknown"])
def test_synthetic_individual_zero_factors_preserve_price_uncertainty(zero_factor, prices):
    result = effect_scenarios(prices, **zero_factor)
    zero = {"low": 0, "high": 0}
    for scenario in result["scenarios"]:
        assert scenario["modeled_incremental_orders"] == {"daily": zero, "period": zero}
        if prices == [25]:
            assert scenario["modeled_incremental_revenue"] == {"daily": zero, "period": zero}
        else:
            assert scenario["modeled_incremental_revenue"] == {"daily": None, "period": None}
            assert scenario["unavailable_reason"]
    assert result["assumptions"]["measured_order_data_available"] is False
    assert result["assumptions"]["causal_uplift_claimed"] is False


def test_synthetic_full_recovery_and_conversion_do_not_exceed_failed_queries():
    result = effect_scenarios(
        [2], searches_per_day=7.5, failure_rate=1, recovery_rates=[1],
        conversion_range=(1, 1), days=31,
    )
    scenario = result["scenarios"][0]
    assert scenario["modeled_incremental_orders"]["period"] == {"low": 232.5, "high": 232.5}
    assert scenario["modeled_incremental_revenue"]["period"] == {"low": 465, "high": 465}


@pytest.mark.parametrize("kwargs", [
    {"searches_per_day": float("nan")},
    {"searches_per_day": 10**1000},
    {"conversion_range": (float("nan"), .2)},
    {"conversion_range": (.1, False)},
    {"recovery_rates": [float("inf")]},
    {"days": 30.0},
])
def test_synthetic_invalid_assumptions_even_when_price_is_unavailable(kwargs):
    with pytest.raises(ValueError):
        effect_scenarios([None, 0], **kwargs)


@pytest.mark.parametrize("kwargs", [
    # Finite traffic; period order count overflows even with no money available.
    {"searches_per_day": 1e308, "days": 30},
    # Ordinary daily traffic; the requested horizon cannot be represented in JSON outputs.
    {"searches_per_day": 1, "days": 10**310},
])
def test_synthetic_overflow_of_order_counts_rejected_without_prices(kwargs):
    with pytest.raises(ValueError, match="finite JSON"):
        effect_scenarios(
            [], failure_rate=1, recovery_rates=[1], conversion_range=(1, 1), **kwargs,
        )


def _cli(index):
    return subprocess.run(
        [sys.executable, "-m", "search.effect", "--index", str(index)],
        capture_output=True, text=True, check=False,
    )


@pytest.mark.parametrize("foreign_price", [None, 300], ids=["unpriced", "priced"])
def test_synthetic_cli_currency_population_boundary(tmp_path, foreign_price):
    # RUB and legacy RUR mean the same unit. An unknown USD price needs no exchange rate;
    # a known USD amount must prevent the entire mixed-currency financial calculation.
    product = Product("synthetic:currency-audit", "Synthetic currency audit", variants=[
        Variant("rub", "Synthetic RUB", "https://example.test/rub", price=100, currency="RUB"),
        Variant("rur", "Synthetic RUR", "https://example.test/rur", price=500, currency="RUR"),
        Variant("usd", "Synthetic USD", "https://example.test/usd",
                price=foreign_price, currency="USD"),
    ])
    path = tmp_path / "products.json"
    path.write_text(json.dumps([product.to_dict()]), encoding="utf-8")
    response = _cli(path)
    if foreign_price is not None:
        assert response.returncode != 0
        assert "currency conversion is not modeled" in response.stderr
        assert not response.stdout
    else:
        assert response.returncode == 0, response.stderr
        result = json.loads(response.stdout)
        assert result["input"]["currency"] == "RUB"
        assert result["prices"]["mean"] == 300
        assert result["prices"]["known_count"] == 2
        assert result["prices"]["excluded_unknown_count"] == 1


def test_genuine_fixture_cli_population_against_independent_xml_prices(tmp_path):
    # Genuine catalog sample, not synthetic financial evidence. Read XML directly so the
    # expected population does not share the product loader/aggregation under audit.
    fixture = Path(__file__).parent / "fixtures/feed_sample.xml"
    offers = ElementTree.parse(fixture).findall("./shop/offers/offer")
    positive = [Decimal(o.findtext("price")) for o in offers if o.findtext("price")
                and Decimal(o.findtext("price")) > 0]
    assert 0 < len(positive) < len(offers)  # exercises both priced and unknown genuine SKUs
    assert {o.findtext("currencyId") for o in offers} <= {"RUB", "RUR"}
    index = tmp_path / "index"
    build_index(fixture, index)
    response = _cli(index)
    assert response.returncode == 0, response.stderr
    result = json.loads(response.stdout)
    assert result["prices"]["total_count"] == len(offers)
    assert result["prices"]["known_count"] == len(positive)
    assert result["prices"]["excluded_unknown_count"] == len(offers) - len(positive)
    assert result["prices"]["basket_proxy"] == pytest.approx(float(sum(positive) / len(positive)))
    assert result["assumptions"]["causal_uplift_claimed"] is False
    assert result["assumptions"]["recovery_is_assumed"] is True
