"""A1/A2: synthetic sparse population composition, beyond isolated FX/duplicate cases."""

import json
import subprocess
import sys
from collections import Counter
from decimal import Decimal
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest

from search.catalogue_prices import catalogue_price_population
from search.effect import catalogue_effect_scenarios
from search.feed import parse_feed

EVIDENCE = Path(__file__).resolve().parents[1] / "docs/qa/effect_currency_populations"
EXPECTED = json.loads((EVIDENCE / "expected.json").read_text(encoding="utf-8"))


def _case(tmp_path, case):
    tree = ET.parse(EVIDENCE / "synthetic.xml")
    offers = tree.findall("./shop/offers/offer")
    if case == "no_eligible":
        for offer in offers:
            if offer.get("id") == "K" and offer.find("price") is not None:
                offer.find("price").text = "0.00"
    elif case == "independent_foreign":
        # X's contradictory foreign evidence cannot hide a separate valid EUR SKU.
        extra = ET.SubElement(tree.find("./shop/offers"), "offer", id="F", group_id="c")
        for tag, value in {"name": "Synthetic independent EUR", "price": "0.125",
                           "currencyId": "EUR", "categoryId": "root",
                           "url": "https://example.test/F"}.items():
            ET.SubElement(extra, tag).text = value
    source = tmp_path / "synthetic.xml"
    tree.write(source, encoding="utf-8", xml_declaration=True)
    return source


def test_a1_independent_source_currency_ledger():
    # Count source tokens directly, independently of ingestion or the financial adapter.
    offers = ET.parse(EVIDENCE / "synthetic.xml").findall("./shop/offers/offer")
    assert len(offers) == 12
    assert sorted({o.get("id") for o in offers}) == EXPECTED["unique_skus"]
    assert Counter(o.findtext("currencyId") for o in offers) == EXPECTED["currency_rows"]
    for key, predicate in (
        ("positive_currency_rows", lambda p: p is not None and Decimal(p) > 0),
        ("zero_currency_rows", lambda p: p is not None and Decimal(p) == 0),
        ("missing_currency_rows", lambda p: p is None),
    ):
        assert Counter(o.findtext("currencyId") for o in offers
                       if predicate(o.findtext("price"))) == EXPECTED[key]


@pytest.mark.parametrize("case", ["sparse", "no_eligible", "independent_foreign"])
def test_a1_a2_sparse_currency_composition_public_and_cli(tmp_path, case):
    source = _case(tmp_path, case)
    source_before = source.read_bytes()
    fixture_before = (EVIDENCE / "synthetic.xml").read_bytes()
    products = parse_feed(source)
    before = [p.to_dict() for p in products]
    # Ingestion preserves literal zero tokens as raw evidence, with unknown model price.
    zero_rows = [v for p in products for v in p.variants
                 if v.raw_fields["fields"].get("price") in (["0"], ["0.00"])]
    assert len(zero_rows) == (5 if case == "no_eligible" else 3)
    assert all(v.price is None for v in zero_rows)
    index = tmp_path / "products.json"
    index.write_text(json.dumps(before, allow_nan=False), encoding="utf-8")
    index_before = index.read_bytes()

    if case == "independent_foreign":
        for public_call in (catalogue_price_population, catalogue_effect_scenarios):
            with pytest.raises(ValueError, match="currency conversion is not modeled"):
                public_call(products)
    else:
        expected = EXPECTED[case]
        population = catalogue_price_population(products)
        model = catalogue_effect_scenarios(products)
        diagnostics = model["catalogue_price_population"]
        assert diagnostics == population.diagnostics
        for field, key in (("raw_row_count", "raw"), ("raw_known_row_count", "raw_known"),
                           ("raw_unknown_row_count", "raw_unknown"),
                           ("unique_sku_count", "unique"), ("known_sku_count", "known"),
                           ("unknown_sku_count", "unknown"),
                           ("excluded_conflict_count", "excluded")):
            assert diagnostics[field] == expected[key]
        assert diagnostics["duplicate_row_count"] == 5
        assert diagnostics["conflicts"] == EXPECTED["conflicts"]
        assert diagnostics["observed_known_currencies"] == ["EUR", "RUB", "RUR", "USD"]
        assert expected["unique"] == expected["known"] + expected["unknown"] + expected["excluded"]
        assert population.prices == ((37.5,) if case == "sparse" else (None,)) + (None,) * 6
        assert model["prices"] == {
            "total_count": 7, "known_count": expected["known"],
            "excluded_unknown_count": expected["unknown"], "excluded_conflict_count": 2,
            "mean": expected["proxy"], "median": expected["proxy"],
            "basket_proxy": expected["proxy"],
            "unavailable_reason": (None if case == "sparse" else
                                   "No positive nonconflicting catalogue SKU prices; "
                                   "basket proxy unavailable"),
        }
        assumptions = model["assumptions"]
        assert assumptions["price_unit"] == "RUB"
        assert assumptions["conversion_range"] == [.05, .1]
        assert "assumed" in assumptions["sources"]["conversion_range"]
        assert assumptions["recovery_is_assumed"] is True
        assert assumptions["measured_order_data_available"] is False
        assert assumptions["causal_uplift_claimed"] is False
        for i, scenario in enumerate(model["scenarios"]):
            assert scenario["modeled_incremental_orders"]["period"] == EXPECTED["period_orders"][i]
            if case == "sparse":
                assert scenario["modeled_incremental_revenue"]["period"] == (
                    EXPECTED["sparse_period_revenue"][i])
            else:
                assert scenario["modeled_incremental_revenue"] == {"daily": None, "period": None}
                assert scenario["unavailable_reason"]
        json.dumps(model, allow_nan=False)

    process = subprocess.run(
        [sys.executable, "-m", "search.effect", "--index", str(index)],
        capture_output=True, text=True, check=False, timeout=20,
    )
    if case == "independent_foreign":
        assert process.returncode == 2
        assert process.stdout == ""
        assert "currency conversion is not modeled" in process.stderr
        print(json.dumps({"case": case, "returncode": process.returncode,
                          "stdout": process.stdout, "stderr": process.stderr}))
    else:
        assert process.returncode == 0, process.stderr
        cli_model = json.loads(process.stdout)
        assert cli_model.pop("input") == {
            "index": str(index), "product_count": 3,
            "price_population": "actual_catalog_variants_once_per_sku; no product minima",
            "currency": "RUB" if case == "sparse" else None,
        }
        assert cli_model == model
        print(json.dumps({"case": case, "returncode": process.returncode, "model": cli_model},
                         allow_nan=False))
    assert [p.to_dict() for p in products] == before
    assert source.read_bytes() == source_before
    assert index.read_bytes() == index_before
    assert (EVIDENCE / "synthetic.xml").read_bytes() == fixture_before
