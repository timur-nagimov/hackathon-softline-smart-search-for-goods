"""Synthetic SKU price evidence controls through both actual financial CLIs."""

import json
import subprocess
import sys

import pytest
from lxml import html

from search.analytics import render_report
from search.catalogue_prices import catalogue_price_population
from search.effect import effect_scenarios
from search.models import Product, Variant


def _product(key, *observations):
    return Product(f"synthetic:{key}", f"Synthetic {key}", variants=[
        Variant(sku, f"Synthetic {sku}", f"https://example.test/{sku}",
                price=price, currency=currency)
        for sku, price, currency in observations
    ])


def _run_both(tmp_path, products):
    tmp_path.mkdir(parents=True, exist_ok=True)
    index = tmp_path / "products.json"
    index.write_text(json.dumps([p.to_dict() for p in products]), encoding="utf-8")
    metrics = tmp_path / "metrics.json"
    metrics.write_text(json.dumps({"schema_version": 1, "quality": {"datasets": {}}}))
    output = tmp_path / "analytics.html"
    effect = subprocess.run(
        [sys.executable, "-m", "search.effect", "--index", str(index)],
        capture_output=True, text=True, check=False,
    )
    analytics = subprocess.run(
        [sys.executable, "-m", "search.analytics", "--index", str(index),
         "--metrics", str(metrics), "--output", str(output),
         "--source-population", "synthetic"],
        capture_output=True, text=True, check=False,
    )
    return effect, analytics, output


def _models(tmp_path, products):
    effect, analytics, output = _run_both(tmp_path, products)
    assert effect.returncode == 0, effect.stderr
    assert analytics.returncode == 0, analytics.stderr
    document = html.fromstring(output.read_text(encoding="utf-8"))
    financial = document.get_element_by_id("financial")
    model = json.loads(financial.xpath(".//details/pre")[0].text_content())
    return json.loads(effect.stdout), model, document


def test_a1_identical_cross_product_repeat_does_not_weight_basket(tmp_path):
    baseline = [_product("a", ("A", 100, "RUB")), _product("b", ("B", 400, "RUR"))]
    duplicate = baseline + [_product("repeat", ("A", 100, "RUR"))]
    base_cli, base_report, _ = _models(tmp_path / "base", baseline)
    cli, report, document = _models(tmp_path / "duplicate", duplicate)
    for model in (base_cli, base_report, cli, report):
        assert model["prices"]["total_count"] == 2
        assert model["prices"]["known_count"] == 2
        assert model["prices"]["mean"] == model["prices"]["median"] == 250
        assert model["scenarios"][0]["modeled_incremental_revenue"]["daily"] == {
            "low": 250, "high": 500,
        }
    assert cli["scenarios"] == base_cli["scenarios"] == report["scenarios"]
    assert "repeated_skus" in document.get_element_by_id("catalog").text_content()
    assert cli["catalogue_price_population"]["raw_row_count"] == 3
    assert cli["catalogue_price_population"]["unique_sku_count"] == 2
    assert cli["catalogue_price_population"]["duplicate_row_count"] == 1
    rows = document.xpath("//section[@id='catalog']//tr[td[1]='repeated_skus']/td")
    assert [cell.text_content() for cell in rows][1:3] == ["2", "3"]


@pytest.mark.parametrize("observations, expected", [
    ([("C", 37.125, "RUB"), ("C", 37.125, "RUR"), ("D", 62.875, "RUB")],
     (3, 2, 2, 0, 0, 50, 50)),
    ([("C", 37.125, "RUB"), ("C", 37.125, "RUR"), ("D", 37.125, "RUB")],
     (3, 2, 2, 0, 0, 37.125, 37.125)),
    ([("C", None, "USD"), ("C", 37.125, "RUB"), ("D", None, "RUR")],
     (3, 2, 1, 1, 0, 37.125, 37.125)),
    ([("C", None, "RUB"), ("C", None, "USD"), ("D", None, "EUR")],
     (3, 2, 0, 2, 0, None, None)),
    ([("C", 100.01, "RUB"), ("C", 100.02, "RUR"), ("D", 75, "RUB")],
     (3, 2, 1, 0, 1, 75, 75)),
    ([("C", 9007199254740992, "RUB"), ("C", 9007199254740993, "RUR"),
      ("D", 75, "RUB")], (3, 2, 1, 0, 1, 75, 75)),
    ([("C", .1, "RUB"), ("C", .10000000000000002, "RUR"), ("D", 75, "RUB")],
     (3, 2, 1, 0, 1, 75, 75)),
    ([("C", 100, "USD"), ("C", 100, "RUB"), ("C", None, "RUB"),
      ("D", 75, "RUB"), ("E", None, "RUR")],
     (5, 3, 1, 1, 1, 75, 75)),
    ([("C", 10, "EUR"), ("C", 20, "USD"), ("D", None, "RUB")],
     (3, 2, 0, 1, 1, None, None)),
])
def test_a2_population_conflicts_unknowns_and_reversed_order(tmp_path, observations, expected):
    # Repeats occur both within a family and across families; never edit ingestion.
    products = [_product("first", *observations[:2]), _product("second", *observations[2:])]
    before = [p.to_dict() for p in products]
    cli, report, document = _models(tmp_path / "forward", products)
    assert [p.to_dict() for p in products] == before
    direct = html.fromstring(render_report(products, source_population="synthetic"))
    direct_model = json.loads(direct.xpath("//section[@id='financial']//details/pre")[0].text)
    assert direct_model == report
    reversed_products = [Product.from_dict(p) for p in reversed(before)]
    for product in reversed_products:
        product.variants.reverse()
    reverse_cli, reverse_report, _ = _models(tmp_path / "reverse", reversed_products)
    cli.pop("input")
    reverse_cli.pop("input")
    assert cli == report == reverse_cli == reverse_report
    population, prices = cli["catalogue_price_population"], cli["prices"]
    raw, unique, known, unknown, conflicts, mean, median = expected
    assert [population[field] for field in (
        "raw_row_count", "unique_sku_count", "known_sku_count", "unknown_sku_count",
        "excluded_conflict_count")] == [raw, unique, known, unknown, conflicts]
    assert population["duplicate_row_count"] == raw - unique
    assert unique == known + unknown + conflicts
    assert population["raw_known_row_count"] + population["raw_unknown_row_count"] == raw
    assert prices["total_count"] == unique
    assert prices["known_count"] == known
    assert prices["excluded_unknown_count"] == unknown
    assert prices["excluded_conflict_count"] == conflicts
    assert (prices["mean"], prices["median"]) == (mean, median)
    if conflicts:
        assert population["conflicts"][0]["sku"] == "C"
        assert population["conflicts"][0]["reason"] == "contradictory_known_price_or_currency"
        normalized = {(price, "RUB" if currency in {"RUB", "RUR"} else currency)
                      for sku, price, currency in observations if sku == "C" and price}
        assert population["conflicts"][0]["known_evidence"] == [
            {"amount": price, "currency": currency} for price, currency in sorted(normalized)]
    if not known:
        assert prices["basket_proxy"] is None and prices["unavailable_reason"]
        for scenario in cli["scenarios"]:
            assert scenario["modeled_incremental_revenue"] == {"daily": None, "period": None}
            assert scenario["unavailable_reason"]
        assert "Недоступно" in document.get_element_by_id("financial").text_content()
    else:
        assert cli["scenarios"][0]["modeled_incremental_revenue"]["daily"]["low"] == mean
    assert cli["assumptions"]["measured_order_data_available"] is False
    assert cli["assumptions"]["causal_uplift_claimed"] is False
    assert "не измерение и не обещание роста выручки" in document.text_content()


@pytest.mark.parametrize("currency", ["USD", "EUR", "", "rub"])
def test_a2_unconflicted_non_ruble_evidence_rejects_both_clis(tmp_path, currency):
    products = [_product("a", ("A", 100, "RUB"), ("B", 400, currency))]
    for reverse in (False, True):
        if reverse:
            products[0].variants.reverse()
        effect, analytics, output = _run_both(tmp_path / str(reverse), products)
        for process in (effect, analytics):
            assert process.returncode != 0
            assert "currency conversion is not modeled" in process.stderr
        assert not output.exists()
    with pytest.raises(ValueError, match="RUB/RUR"):
        render_report(products, source_population="synthetic")


def test_a2_scalar_observations_keep_repeats_and_zero_unknown_behavior():
    scalar = effect_scenarios([100, 400, 100, None, 0])
    assert scalar["prices"] == {
        "total_count": 5, "known_count": 3, "excluded_unknown_count": 2,
        "mean": 200, "median": 100, "basket_proxy": 200, "unavailable_reason": None,
    }
    assert "catalogue_price_population" not in scalar
    products = [_product("a", ("A", None, "RUB"), ("A", None, "RUB"))]
    # The feed adapter represents source zero as None. Defensively handle zero
    # in a mutable in-memory model without changing model/ingestion contracts.
    products[0].variants[0].price = 0
    population = catalogue_price_population(products)
    assert population.prices == (None,)
    assert population.diagnostics["unknown_sku_count"] == 1
    assert population.diagnostics["raw_unknown_row_count"] == 2


def test_a2_source_zero_and_missing_rows_stay_unknown_in_both_clis(tmp_path):
    products = [_product("a", ("A", None, "RUR"), ("A", None, "RUB")),
                _product("b", ("B", None, "RUB"))]
    products[0].variants[0].raw_fields = {"fields": {"price": ["0.00"]}}
    cli, report, document = _models(tmp_path, products)
    assert cli["prices"] == report["prices"]
    assert cli["prices"]["known_count"] == 0
    assert cli["prices"]["excluded_unknown_count"] == 2
    assert cli["prices"]["mean"] is None
    rows = document.xpath("//section[@id='catalog']//tr[td[1]='raw_zero_price_variants']/td")
    assert [cell.text_content() for cell in rows][1:3] == ["1", "3"]
    assert cli["scenarios"][0]["modeled_incremental_revenue"]["daily"] is None


def test_a2_fractional_source_amounts_stay_exact_in_json_and_display_kopecks(tmp_path):
    products = [_product("a", ("A", 1234567.89123, "RUB"),
                         ("A", 1234567.89123, "RUR"))]
    cli, report, document = _models(tmp_path, products)
    assert cli["prices"]["mean"] == report["prices"]["median"] == 1234567.89123
    assert cli["scenarios"][0]["modeled_incremental_revenue"]["daily"] == {
        "low": 1234567.89123, "high": 2469135.78246,
    }
    assert "1 234 568 ₽ … 2 469 136 ₽" in document.get_element_by_id(
        "financial").text_content()
    median = document.xpath("//tr[td[1]='Медианная цена, RUB']/td[2]")
    assert [cell.text_content() for cell in median] == ["1 234 567,89 ₽"]


def test_a2_observed_median_keeps_kopecks_through_cli(tmp_path):
    products = [_product("prices", ("A", 100.50, "RUB"), ("B", 200.25, "RUB"),
                         ("C", 300.75, "RUB"))]
    cli, report, document = _models(tmp_path, products)
    assert cli["prices"]["median"] == report["prices"]["median"] == 200.25
    median = document.xpath("//tr[td[1]='Медианная цена, RUB']/td[2]")
    assert [cell.text_content() for cell in median] == ["200,25 ₽"]
    mean = document.xpath("//tr[td[1]='Средняя цена / прокси корзины, RUB']/td[2]")
    assert [cell.text_content() for cell in mean] == ["201 ₽"]
