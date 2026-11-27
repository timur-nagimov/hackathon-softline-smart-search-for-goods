"""Synthetic decoded catalogue records exercise the public pure helper."""

import json
from copy import deepcopy

import pytest

from search.catalogue_stock import validate_stock_fields
from search.models import Product

INVALID_STOCK = [None, 0, 1, -1, 0.0, 1.0, "", "true", "false", [], [True], {},
                 {"available": True}]


@pytest.mark.parametrize("value", INVALID_STOCK)
@pytest.mark.parametrize("nested", [False, True])
def test_a1_explicit_stock_requires_exact_bool(value, nested):
    record = {"available": value}
    path = "product.available"
    if nested:
        record = {"available": False, "variants": [{}, {"available": True}, record]}
        path = "product.variants[2].available"
    before = deepcopy(record)
    encoded = json.dumps(record)
    with pytest.raises(ValueError) as error:
        validate_stock_fields(record)
    assert str(error.value) == f"{path} must be a Boolean"
    assert record == before
    assert json.dumps(record) == encoded


@pytest.mark.parametrize("product_stock", [False, True])
@pytest.mark.parametrize("variant_stock", [False, True])
def test_a1_boolean_controls_do_not_recompute_aggregate(product_stock, variant_stock):
    record = {"available": product_stock, "variants": [{"available": variant_stock}]}
    before = deepcopy(record)
    assert validate_stock_fields(record) is None
    assert record == before
    assert record["available"] is product_stock
    assert record["variants"][0]["available"] is variant_stock


@pytest.mark.parametrize("variants", [None, [], [{}], [{"available": True}, {}]])
def test_a1_missing_stock_stays_absent_and_model_defaults_false(variants):
    record = {"product_key": "synthetic:missing", "name": "Synthetic"}
    if variants is not None:
        record["variants"] = [
            {"sku": str(i), "name": "Synthetic", "url": "", **variant}
            for i, variant in enumerate(variants)
        ]
    before = deepcopy(record)
    assert validate_stock_fields(record) is None
    assert record == before
    product = Product.from_dict(record)
    assert product.available is False
    for supplied, variant in zip(record.get("variants", []), product.variants, strict=True):
        assert variant.available is supplied.get("available", False)
    assert record == before


@pytest.mark.parametrize("value", [None, True, 1, 1.0, "variants", {}, ()])
def test_a2_malformed_variants_shape_reports_custom_path(value):
    record = {"variants": value}
    before = deepcopy(record)
    with pytest.raises(ValueError) as error:
        validate_stock_fields(record, path="catalogue[7]")
    assert str(error.value) == "catalogue[7].variants must be an array"
    assert record == before


@pytest.mark.parametrize("value", [None, False, 0, "variant", [], [True]])
def test_a2_malformed_variant_element_reports_index(value):
    record = {"variants": [{"available": False}, value]}
    encoded = json.dumps(record)
    with pytest.raises(ValueError) as error:
        validate_stock_fields(record)
    assert str(error.value) == "product.variants[1] must be an object"
    assert json.dumps(record) == encoded


@pytest.mark.parametrize("variants", ["bad", [None], [{"available": 1}, {"available": "x"}]])
def test_a2_product_stock_is_checked_before_variants(variants):
    record = {"available": 0, "variants": variants}
    before = deepcopy(record)
    with pytest.raises(ValueError, match=r"^product\.available must be a Boolean$"):
        validate_stock_fields(record)
    assert record == before


def test_a2_first_invalid_variant_stops_validation():
    record = {"available": True, "variants": [{"available": True}, {"available": None},
                                              {"available": 2}, "later"]}
    with pytest.raises(ValueError, match=r"^product\.variants\[1\]\.available must be"):
        validate_stock_fields(record)


@pytest.mark.parametrize("record", [None, [], True, 1, "product"])
def test_a2_malformed_product_has_structural_error(record):
    with pytest.raises(ValueError, match=r"^product must be an object$"):
        validate_stock_fields(record)


@pytest.mark.parametrize("reverse", [False, True])
@pytest.mark.parametrize("invalid", [False, True])
def test_a2_repeated_containers_source_order_and_unrelated_metadata_untouched(reverse, invalid):
    params = [{"name": "stock", "value": "unknown"}, {"name": "stock", "value": "true"}]
    source = {"available": "unknown", "variants": None, "fields": params}
    shared = {"sku": None, "url": 42, "price": -10, "available": False,
              "params": params, "raw_fields": source}
    target = {"available": "unknown" if invalid else True, "raw_fields": source}
    variants = [shared, {}, shared, target]
    if reverse:
        variants.reverse()
    record = {"min_price": "unknown", "available": False, "variants": variants,
              "raw_fields": source, "product_key": None}
    encoded = json.dumps(record, ensure_ascii=False).encode()
    before = deepcopy(record)
    if invalid:
        index = 0 if reverse else 3
        with pytest.raises(ValueError) as error:
            validate_stock_fields(record)
        assert str(error.value) == f"product.variants[{index}].available must be a Boolean"
    else:
        assert validate_stock_fields(record) is None
    assert record == before
    assert json.dumps(record, ensure_ascii=False).encode() == encoded
    assert record["variants"] is variants
    assert variants.count(shared) == 2
    assert all(v is shared for v in variants if v.get("sku", "absent") is None)
    assert record["raw_fields"] is source
    assert shared["params"] is params
