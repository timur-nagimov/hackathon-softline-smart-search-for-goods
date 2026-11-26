"""Financial model checks: synthetic arithmetic plus genuine feed CLI integration."""

import json
import subprocess
import sys
from pathlib import Path
from statistics import mean, median

import pytest

from search.build import build_index, load_products
from search.effect import effect_scenarios
from search.models import Product, Variant


def test_handcomputed_case_and_displayed_assumptions():
    result = effect_scenarios([100, 300, None, 0])
    assert result["kind"] == "financial_scenario_model"
    assert result["prices"] == {
        "total_count": 4, "known_count": 2, "excluded_unknown_count": 2,
        "mean": 200, "median": 200, "basket_proxy": 200, "unavailable_reason": None,
    }
    assert result["daily_failed_queries"] == 200
    first = result["scenarios"][0]
    assert first["daily_recovered_queries"] == 20
    assert first["modeled_incremental_orders"] == {
        "daily": {"low": 1, "high": 2}, "period": {"low": 30, "high": 60},
    }
    assert first["modeled_incremental_revenue"] == {
        "daily": {"low": 200, "high": 400}, "period": {"low": 6000, "high": 12000},
    }
    assumptions = result["assumptions"]
    assert assumptions["searches_per_day"] == 500
    assert assumptions["failure_rate"] == .4
    assert assumptions["conversion_range"] == [.05, .10]
    assert assumptions["recovery_rates"] == [.1, .25, .5]
    assert assumptions["days"] == 30
    assert assumptions["basket_proxy"] == "mean_positive_catalog_variant_price"
    assert assumptions["recovery_is_assumed"] is True
    assert assumptions["measured_order_data_available"] is False
    assert assumptions["causal_uplift_claimed"] is False
    for key in ("searches_per_day", "failure_rate", "conversion_range", "recovery_rates",
                "days", "basket_proxy"):
        assert assumptions["sources"][key]
    assert len(assumptions["formulas"]) == 5
    assert "not measured average order value" in " ".join(result["limitations"])
    json.dumps(result, allow_nan=False)


@pytest.mark.parametrize("prices", [[], [None], [0, None, 0]])
def test_unknown_prices_leave_money_unavailable_but_orders_available(prices):
    result = effect_scenarios(prices)
    assert result["prices"]["known_count"] == 0
    assert result["prices"]["excluded_unknown_count"] == len(prices)
    for field in ("mean", "median", "basket_proxy"):
        assert result["prices"][field] is None
    assert result["prices"]["unavailable_reason"]
    for scenario in result["scenarios"]:
        assert scenario["modeled_incremental_revenue"] == {"daily": None, "period": None}
        assert scenario["modeled_incremental_orders"]["daily"]["low"] > 0
        assert scenario["unavailable_reason"]


def test_novel_decimal_case_and_conversion_recovery_sensitivity():
    # Independently calculated: 80 * .25 * .2 * [.03,.07] = [.12,.28].
    result = effect_scenarios(
        iter([.10, .20, .90, None]), searches_per_day=80, failure_rate=.25,
        conversion_range=(.03, .07), recovery_rates=(0, .2, .7, 1), days=7,
    )
    assert result["prices"]["mean"] == pytest.approx(.4)
    assert result["prices"]["median"] == .2
    chosen = result["scenarios"][1]
    assert chosen["modeled_incremental_orders"]["daily"] == {"low": .12, "high": .28}
    assert chosen["modeled_incremental_revenue"]["period"] == {"low": .336, "high": .784}
    for field in ("modeled_incremental_orders", "modeled_incremental_revenue"):
        for horizon in ("daily", "period"):
            for bound in ("low", "high"):
                values = [s[field][horizon][bound] for s in result["scenarios"]]
                assert values == sorted(values)
                assert len(set(values)) == len(values)
    lower = effect_scenarios([100], conversion_range=(.01, .02))
    higher = effect_scenarios([100], conversion_range=(.1, .2))
    assert (lower["scenarios"][0]["modeled_incremental_revenue"]["daily"]["high"]
            < higher["scenarios"][0]["modeled_incremental_revenue"]["daily"]["low"])
    assert result["assumptions"]["conversion_range"] == [.03, .07]
    assert result["assumptions"]["recovery_rates"] == [0, .2, .7, 1]


@pytest.mark.parametrize("price", [-1, True, False, float("nan"), float("inf"),
                                  -float("inf"), "100", {}, 10**1000])
def test_reject_invalid_prices(price):
    with pytest.raises(ValueError):
        effect_scenarios([price])


@pytest.mark.parametrize("kwargs", [
    {"searches_per_day": True}, {"searches_per_day": -1},
    {"searches_per_day": float("inf")}, {"failure_rate": False},
    {"failure_rate": -.01}, {"failure_rate": 1.01},
    {"failure_rate": float("nan")}, {"conversion_range": (.2, .1)},
    {"conversion_range": (0,)}, {"conversion_range": (0, .1, .2)},
    {"conversion_range": (True, .2)}, {"conversion_range": (0, float("inf"))},
    {"conversion_range": (-.01, .2)}, {"conversion_range": (0, 1.1)},
    {"recovery_rates": []}, {"recovery_rates": [False]}, {"recovery_rates": [-.1]},
    {"recovery_rates": [1.01]}, {"recovery_rates": [float("nan")]},
    {"days": True}, {"days": 0}, {"days": -1}, {"days": 1.5}, {"days": float("inf")},
])
def test_reject_invalid_assumptions(kwargs):
    with pytest.raises(ValueError):
        effect_scenarios([100], **kwargs)


def test_zero_endpoints_and_large_finite_price_mean():
    result = effect_scenarios([1e308, 1e308], searches_per_day=0,
                              failure_rate=1, conversion_range=(0, 1), recovery_rates=[1])
    assert result["prices"]["mean"] == 1e308
    assert result["scenarios"][0]["modeled_incremental_revenue"]["daily"] == {
        "low": 0, "high": 0,
    }
    with pytest.raises(ValueError, match="finite JSON"):
        effect_scenarios([1e308])


def _cli(index):
    return subprocess.run(
        [sys.executable, "-m", "search.effect", "--index", str(index)],
        check=False, capture_output=True, text=True,
    )


def test_cli_on_genuine_fixture_index_is_deterministic(tmp_path):
    # Versioned sample contains genuine feed rows; no synthetic rows or network.
    index = tmp_path / "index"
    build_index(Path(__file__).parent / "fixtures/feed_sample.xml", index)
    first, second = _cli(index), _cli(index)
    assert first.returncode == second.returncode == 0, first.stderr
    assert first.stdout == second.stdout
    result = json.loads(first.stdout)
    variants = [v for p in load_products(index) for v in p.variants]
    known = [v.price for v in variants if v.price is not None]
    assert result["prices"]["total_count"] == len(variants)
    assert result["prices"]["known_count"] == len(known)
    assert result["prices"]["excluded_unknown_count"] == len(variants) - len(known)
    assert result["prices"]["mean"] == pytest.approx(mean(known))
    assert result["prices"]["median"] == pytest.approx(median(known))
    assert result["input"]["currency"] == "RUB"
    assert result["input"]["product_count"] == len(load_products(index))
    assert result["assumptions"]["causal_uplift_claimed"] is False
    assert json.loads(_cli(index / "products.json").stdout)["prices"] == result["prices"]


def test_cli_uses_actual_variant_prices_not_product_minima(tmp_path):
    # Synthetic: a minimum repeated for all SKUs would give the wrong mean.
    products = [Product("synthetic:1", "Synthetic", min_price=100, variants=[
        Variant("1", "one", "https://example.test/1", price=100),
        Variant("2", "two", "https://example.test/2", price=900),
        Variant("3", "unknown", "https://example.test/3"),
    ]), Product("synthetic:2", "No variants", min_price=200)]
    path = tmp_path / "products.json"
    path.write_text(json.dumps([p.to_dict() for p in products]), encoding="utf-8")
    result = json.loads(_cli(path).stdout)
    assert result["prices"]["total_count"] == 3
    assert result["prices"]["known_count"] == 2
    assert result["prices"]["mean"] == 500
    products[0].variants[0].currency = "USD"
    path.write_text(json.dumps([p.to_dict() for p in products]), encoding="utf-8")
    failed = _cli(path)
    assert failed.returncode != 0
    assert "currency conversion is not modeled" in failed.stderr


def test_cli_missing_index_is_actionable(tmp_path):
    result = _cli(tmp_path / "missing")
    assert result.returncode != 0
    assert "No such file" in result.stderr
