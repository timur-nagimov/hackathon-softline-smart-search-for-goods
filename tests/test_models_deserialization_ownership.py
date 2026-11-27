"""Synthetic regressions for the strengthened deserialization ownership boundary."""

from copy import deepcopy

import pytest

from search.models import Category, Product, QueryUnderstanding, Variant


def variant_mapping():
    return {
        "sku": "synthetic-owned-27",
        "name": "Синтетическая лицензия 7.2 — продление",
        "url": "https://example.invalid/A%2fb/?edition=7.2&n=2#sku",
        "price": 123.45,
        "oldprice": 234,
        "currency": "RUR",
        "available": True,
        "picture": None,
        "vendor_code": "SYNTHETIC-27",
        "description": "Synthetic fixture; not catalogue data",
        "params": [
            {"name": "ОС", "value": "Linux", "unit": None},
            {"name": "ОС", "value": "Windows", "unit": None},
            {"name": "Узлы", "value": "27", "unit": "шт"},
        ],
        "raw_fields": {"feed": [{"tokens": ["7.2", None, True, 0]}]},
    }


def product_mapping():
    return {
        "product_key": "group:synthetic-owned-27",
        "name": "Синтетическое семейство",
        "category_ids": ["27", "11"],
        "category_path": ["ПО", "Защита"],
        "min_price": 123.45,
        "raw_fields": {"provenance": [{"values": ["synthetic", None]}]},
        "variants": [variant_mapping(), {**variant_mapping(), "sku": "synthetic-owned-28"}],
    }


def query_mapping():
    return {
        "normalized": "синтетический запрос",
        "entities": [{"kind": "product", "evidence": {"tokens": ["owned"]}}],
        "constraints": {"os": ["Linux"], "extension": {"values": [27]}},
        "mechanisms": ["exact", "normalization"],
        "sources": [{"source": "каталог", "details": {"dates": ["2026-11-26"]}}],
    }


def mutate_variant(variant):
    variant.params[0]["value"] = "changed"
    variant.params.reverse()
    variant.raw_fields["feed"][0]["tokens"].append("changed")


def mutate_product(product):
    product.category_ids.reverse()
    product.category_path.append("changed")
    product.raw_fields["provenance"][0]["values"].append("changed")
    mutate_variant(product.variants[0])
    product.variants.pop()


def mutate_query(query):
    query.entities[0]["evidence"]["tokens"].append("changed")
    query.constraints["os"].append("changed")
    query.constraints["extension"]["values"].clear()
    query.mechanisms.reverse()
    query.sources[0]["details"]["dates"].clear()


CASES = [
    (Variant, variant_mapping, mutate_variant),
    (Product, product_mapping, mutate_product),
    (QueryUnderstanding, query_mapping, mutate_query),
]


@pytest.mark.parametrize(("model", "mapping", "mutate"), CASES)
def test_reconstructions_own_nested_input_and_sibling_containers(model, mapping, mutate):
    payload = mapping()
    original = deepcopy(payload)
    first = model.from_dict(payload)
    sibling = model.from_dict(payload)
    expected = sibling.to_dict()
    # Supplied values, including repeated params, URLs and prices, remain exact.
    assert {key: expected[key] for key in original} == original
    mutate(first)
    assert payload == original
    assert sibling.to_dict() == expected
    first_before = first.to_dict()
    mutate(sibling)
    assert first.to_dict() == first_before
    assert payload == original
    # Mutating the source also cannot reach either reconstructed instance.
    sibling_before = sibling.to_dict()
    payload.clear()
    assert first.to_dict() == first_before
    assert sibling.to_dict() == sibling_before


@pytest.mark.parametrize(("model", "mapping", "mutate"), CASES)
def test_to_dict_returns_independent_deep_snapshots(model, mapping, mutate):
    instance = model.from_dict(mapping())
    expected = instance.to_dict()
    snapshot = instance.to_dict()
    # Edit the nested snapshot through a direct constructor, without from_dict copying it.
    if model is Product:
        snapshot["variants"] = [Variant(**v) for v in snapshot["variants"]]
    mutate(model(**snapshot))
    assert instance.to_dict() == expected


def test_category_roundtrip_and_defaults_remain_exact():
    payload = {"id": "synthetic-27", "name": "ПО", "parent_id": "root"}
    first, sibling = Category.from_dict(payload), Category.from_dict(payload)
    first.name = "changed"
    assert sibling.to_dict() == payload
    snapshot = sibling.to_dict()
    snapshot["name"] = "changed"
    assert sibling.to_dict() == payload
    assert Category.from_dict({"id": "x", "name": "X"}).parent_id is None
    assert Product.from_dict({"product_key": "x", "name": "X"}).variants == []


@pytest.mark.parametrize(
    ("model", "mapping"),
    [(Category, lambda: {"id": "x", "name": "X"}), (Variant, variant_mapping),
     (Product, product_mapping), (QueryUnderstanding, query_mapping)],
)
def test_unknown_top_level_fields_still_raise(model, mapping):
    with pytest.raises(TypeError, match="unexpected keyword argument 'unknown'"):
        model.from_dict({**mapping(), "unknown": {"nested": []}})


@pytest.mark.parametrize("price", [0, -0.1, True, "123", float("nan"), float("inf")])
@pytest.mark.parametrize("field", ["price", "oldprice", "min_price", "variant_price"])
def test_deserialization_preserves_price_validation(price, field):
    is_product = field in {"min_price", "variant_price"}
    payload = product_mapping() if is_product else variant_mapping()
    model = Product if is_product else Variant
    if field == "variant_price":
        payload["variants"][0]["price"] = price
    else:
        payload[field] = price
    with pytest.raises(ValueError, match="must be a finite positive number or None"):
        model.from_dict(payload)


def test_direct_constructors_still_retain_explicit_container_references():
    params = variant_mapping()["params"]
    variant = Variant("synthetic", "Synthetic", "https://example.invalid/", params=params)
    assert variant.params is params
    variants = [variant]
    assert Product("synthetic", "Synthetic", variants=variants).variants is variants
