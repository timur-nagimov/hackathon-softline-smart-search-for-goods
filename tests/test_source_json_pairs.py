"""Synthetic source-fidelity controls for the standard JSON decoding callback."""

import json
from copy import deepcopy
from decimal import Decimal

import pytest

from search.source_json import unique_object_pairs


@pytest.mark.parametrize("field", ["sku", "product_key", "url", "version", "price", "currency"])
@pytest.mark.parametrize("values", [('"first"', '"last"'), ('null', 'null')])
def test_a1_rejects_duplicate_fields_even_with_equal_values(field, values):
    payload = f'{{"{field}":{values[0]},"{field}":{values[1]}}}'
    with pytest.raises(ValueError, match=f"Duplicate JSON field: '{field}'"):
        json.loads(payload, object_pairs_hook=unique_object_pairs)


@pytest.mark.parametrize(
    ("payload", "field"),
    [
        (r'{"sku":"first","\u0073ku":"last"}', "sku"),
        (r'{"\u0073ku":"first","sku":"last"}', "sku"),
        (r'{"цена":1,"\u0446ена":1}', "цена"),
        ('{"":0,"":1}', ""),
        ('[{"variants":[{"sku":"one","sku":"two"}]}]', "sku"),
        ('{"raw_fields":{"identity":{"url":null,"url":null}}}', "url"),
    ],
)
def test_a1_decoder_rejects_escaped_unicode_empty_and_nested_duplicates(payload, field):
    with pytest.raises(ValueError) as error:
        json.loads(payload, object_pairs_hook=unique_object_pairs)
    assert str(error.value) == f"Duplicate JSON field: {field!r}"


def test_a2_decoder_preserves_values_order_and_independent_object_keys():
    payload = r'''{"цена":null,"sku":"\u0073ku","SKU":false,"items":[
        {"sku":"one","data":[0,-1,1.25,true,null]},
        {"sku":"two","raw_fields":{"z":{},"a":[]}}
    ],"é":1,"e\u0301":2}'''
    result = json.loads(payload, object_pairs_hook=unique_object_pairs)
    assert result == json.loads(payload)
    assert list(result) == ["цена", "sku", "SKU", "items", "é", "e\u0301"]
    assert list(result["items"][0]) == ["sku", "data"]
    assert list(result["items"][1]["raw_fields"]) == ["z", "a"]


@pytest.mark.parametrize("duplicate", [False, True])
def test_a2_direct_callback_preserves_pair_containers_and_value_identity(duplicate):
    nested = [None, {"sku": "untouched", "values": [1, 2]}]
    opaque = object()
    pairs = [["items", nested], ["opaque", opaque], ["price", Decimal("0.00")]]
    if duplicate:
        pairs.append(["items", nested])
    before = deepcopy(pairs[:1])
    pair_ids = [id(pair) for pair in pairs]
    value_ids = [id(pair[1]) for pair in pairs]
    if duplicate:
        with pytest.raises(ValueError, match="Duplicate JSON field"):
            unique_object_pairs(pairs)
    else:
        result = unique_object_pairs(pairs)
        assert list(result) == ["items", "opaque", "price"]
        assert result["items"] is nested
        assert result["opaque"] is opaque
        assert result["price"] is pairs[2][1]
    assert pairs[:1] == before
    assert [id(pair) for pair in pairs] == pair_ids
    assert [id(pair[1]) for pair in pairs] == value_ids
    assert [pair[0] for pair in pairs] == ["items", "opaque", "price"] + (
        ["items"] if duplicate else []
    )


def test_a2_empty_and_immutable_pairs_and_custom_numeric_decoder():
    assert unique_object_pairs(()) == {}
    pairs = (("null", None), ("list", []), ("object", {}))
    result = unique_object_pairs(pairs)
    assert list(result) == ["null", "list", "object"]
    assert all(result[key] is value for key, value in pairs)
    decoded = json.loads(
        '{"price":0.00,"oldprice":-2.50}',
        parse_float=Decimal,
        object_pairs_hook=unique_object_pairs,
    )
    assert decoded == {"price": Decimal("0.00"), "oldprice": Decimal("-2.50")}
    assert all(isinstance(value, Decimal) for value in decoded.values())
