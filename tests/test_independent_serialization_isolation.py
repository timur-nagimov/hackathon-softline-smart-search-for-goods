"""Independent synthetic model/search audit; no catalogue or evaluation data used."""

import json
from copy import deepcopy
from itertools import permutations

import pytest

from search.models import Product, Variant
from search.rank import search


def synthetic_product():
    """Hand-derived values: exact binary fractions and ordered duplicate opaque params."""
    variants = []
    for sku, version, price in [("b-match", "8.6", 43.875),
                                ("a-match", "8.6", 43.875),
                                ("c-conflict", "8.5", 0.125)]:
        variants.append(Variant(
            sku, f"Synthetic Larch {version}",
            f"https://example.invalid/larch/{sku}?literal=%2f&x=2&x=1#original",
            price=price, oldprice=87.75, available=True,
            params=[
                {"name": "Версия", "value": version, "unit": None},
                {"name": "Audit tag", "value": "first", "unit": "µ"},
                {"name": "Audit tag", "value": "second", "unit": None},
            ],
            raw_fields={"source": {"rows": [{"values": [None, False, "001.00"]}]}},
        ))
    return Product(
        "group:synthetic-larch", "Synthetic Larch", variants=variants,
        category_ids=["synthetic-licenses"], category_path=["Synthetic", "Licences"],
        min_price=0.125, available=True,
        raw_fields={"source": {"rows": [{"values": ["untouched", 0, None]}]}},
    )


def edit_snapshot(payload):
    payload["category_ids"].append("edited")
    payload["category_path"][0] = "edited"
    payload["raw_fields"]["source"]["rows"][0]["values"].append("edited")
    variant = payload["variants"][0]
    variant["params"][1]["value"] = "edited"
    variant["raw_fields"]["source"]["rows"][0]["values"].append("edited")


def test_a1_snapshot_and_json_roundtrip_preserve_source_values():
    source = synthetic_product()
    before = deepcopy(source)
    payload = source.to_dict()
    decoded = json.loads(json.dumps(payload, ensure_ascii=False, allow_nan=False))
    restored = Product.from_dict(decoded)
    assert restored == source and restored is not source
    assert restored.variants[0] is not source.variants[0]
    for variant in restored.variants:
        assert variant.url == (
            f"https://example.invalid/larch/{variant.sku}?literal=%2f&x=2&x=1#original"
        )
        assert variant.price == (0.125 if variant.sku == "c-conflict" else 43.875)
        assert variant.oldprice == 87.75
        assert variant.params[1:] == [
            {"name": "Audit tag", "value": "first", "unit": "µ"},
            {"name": "Audit tag", "value": "second", "unit": None},
        ]
    edit_snapshot(payload)
    restored.raw_fields["source"]["rows"][0]["values"].append("restored edit")
    restored.variants[0].params[1]["value"] = "restored edit"
    assert source == before


@pytest.mark.parametrize("field", ["category_ids", "category_path", "raw_fields", "params"])
def test_a1_from_dict_owns_nested_input_and_sibling_state(field):
    payload = synthetic_product().to_dict()
    before = deepcopy(payload)
    first = Product.from_dict(payload)
    second = Product.from_dict(payload)
    if field == "params":
        first.variants[0].params[1]["value"] = "edited"
    elif field == "raw_fields":
        first.raw_fields["source"]["rows"][0]["values"].append("edited")
    else:
        getattr(first, field).append("edited")
    assert payload == before, "Product.from_dict retained caller-owned mutable input"
    assert second.to_dict() == before, "Separate reconstructions share mutable state"


def test_a1_variant_from_dict_owns_nested_source_fields():
    payload = synthetic_product().variants[0].to_dict()
    before = deepcopy(payload)
    restored = Variant.from_dict(payload)
    restored.raw_fields["source"]["rows"][0]["values"].append("edited")
    assert payload == before, "Variant.from_dict retained caller-owned nested raw_fields"


@pytest.mark.parametrize("order", list(permutations(range(3))))
def test_a1_a2_search_variant_permutation_ties_and_response_isolation(order):
    source = synthetic_product()
    source.variants = [source.variants[i] for i in order]
    other = Product(
        "group:synthetic-sedge", "Synthetic Sedge",
        variants=[Variant("sedge", "Synthetic Sedge", "https://example.invalid/sedge")],
    )
    products = [source, other]
    before = deepcopy(products)
    winners = []
    for catalogue in (products, list(reversed(products))):
        response = search("Synthetic Larch 8.6", catalogue)
        assert response["understanding"]["constraints"] == {"version": "8.6"}
        card = next(c for c in response["results"] if c["product_key"] == source.product_key)
        assert card["constraint_status"] == {"version": "match"}
        # Equal stock, price, version and metadata: either matching SKU is valid.
        # Require stable identity across permutations, without choosing a lexical direction.
        winners.append(card["selected_sku"])
        assert card["selected_sku"] in {"a-match", "b-match"}
        selected = next(v for v in source.variants if v.sku == card["selected_sku"])
        assert (card["price"], card["url"]) == (43.875, selected.url)
        assert {v["sku"]: v for v in card["variants"]} == {
            v.sku: v.to_dict() for v in source.variants
        }
        pristine = deepcopy(response)
        card["category_ids"].append("edited")
        card["variants"][0]["params"][1]["value"] = "edited"
        card["variants"][0]["raw_fields"]["source"]["rows"][0]["values"].append("edited")
        assert products == before
        assert search("Synthetic Larch 8.6", catalogue) == pristine
    baseline = search("Synthetic Larch 8.6", [synthetic_product(), other])
    expected = next(c["selected_sku"] for c in baseline["results"]
                    if c["product_key"] == source.product_key)
    assert winners == [expected, expected]
