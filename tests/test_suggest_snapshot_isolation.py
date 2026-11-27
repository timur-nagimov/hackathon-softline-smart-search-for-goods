"""Public-result snapshot audit; fabricated controls are explicitly synthetic."""

from pathlib import Path

import pytest

from search.feed import parse_feed
from search.models import Product, Variant
from search.suggest import suggest


def synthetic_product(key, snapshot, *, name="Nebula Suite", price=17, picture=True):
    """Distinguishable synthetic payload, never catalogue or performance evidence."""
    base = f"https://example.test/{snapshot}/{key}"
    return Product(
        product_key=f"synthetic:{key}",
        name=name,
        category_ids=[f"synthetic:{snapshot}"],
        category_path=[f"Synthetic {snapshot}"],
        picture=f"{base}/product.png",
        variants=[
            Variant(
                sku=f"{snapshot}:{key}",
                name=name,
                url=base,
                price=price,
                picture=f"{base}/sku.png" if picture else None,
                available=True,
            )
        ],
    )


def assert_snapshot(result, products, expected_keys):
    """Use only returned fields and the supplied catalogue as the oracle."""
    cards = result["products"]
    keys = [card["product_key"] for card in cards]
    assert set(keys) == set(expected_keys)
    assert len(keys) == len(set(keys))
    by_key = {p.product_key: p for p in products}
    for card in cards:
        product = by_key[card["product_key"]]
        assert card["name"] == product.name
        assert any(
            (card["url"], card["price"], card["picture"])
            == (v.url, v.price, v.picture or product.picture)
            for v in product.variants
        )


@pytest.mark.parametrize("query", ["n", "nebu", "nebual"])
@pytest.mark.parametrize("shared_keys", [False, True])
def test_a1_equal_size_interleaved_synthetic_snapshots(tmp_path, query, shared_keys):
    # Same query vocabulary; distinguish by keys OR payloads behind shared keys.
    a = [synthetic_product("shared", "A"), synthetic_product("a-only", "A")]
    b = [
        synthetic_product("shared" if shared_keys else "b-first", "B", price=None),
        synthetic_product("a-only" if shared_keys else "b-second", "B", price=91, picture=False),
    ]
    assert len(a) == len(b)
    retained = []
    for snapshot in (a, b, a, b, b, a):
        result = suggest(query, snapshot, knowledge_dir=tmp_path)
        assert_snapshot(result, snapshot, [p.product_key for p in snapshot])
        assert result["categories"] == [
            {
                "category_id": snapshot[0].category_ids[0],
                "name": snapshot[0].category_path[0],
                "count": len({
                    p.product_key for p in snapshot
                    if snapshot[0].category_ids[0] in p.category_ids
                    and any(v.price is not None for v in p.variants)
                }),
            }
        ]
        retained.append((result, snapshot))
    # Later requests must not rewrite responses retained by earlier callers.
    for result, snapshot in retained:
        assert_snapshot(result, snapshot, [p.product_key for p in snapshot])


@pytest.mark.parametrize("sequence", [list, tuple])
def test_a1_repeated_products_interleaved_with_replacement(sequence, tmp_path):
    a_product = synthetic_product("repeated", "A", price=11)
    b_product = synthetic_product("repeated", "B", price=82, picture=False)
    a = sequence([a_product, a_product, a_product])
    b = sequence([b_product, b_product, b_product])
    for snapshot in (a, b, a, b):
        result = suggest("nebu", snapshot, knowledge_dir=tmp_path)
        assert_snapshot(result, snapshot, ["synthetic:repeated"])
        assert len(result["queries"]) == len(result["categories"]) == 1


def test_a1_genuine_fixture_subsets_interleave_with_equal_cardinality():
    products = parse_feed(Path(__file__).parent / "fixtures/feed_sample.xml")
    by_key = {p.product_key: p for p in products}
    a = [by_key["group:121231"], by_key["group:306539"]]
    b = [by_key["group:22268"], by_key["group:3761"]]
    # Genuine rows unchanged; subset selection is a test control, not a full feed.
    for query, snapshot, expected in [
        ("аст", a, ["group:121231"]),
        ("криптоп", b, ["group:22268"]),
        ("ани", a, ["group:306539"]),
        ("каспер", b, ["group:3761"]),
        ("фыек", a, ["group:121231"]),
        ("криптоп", b, ["group:22268"]),
    ]:
        assert_snapshot(suggest(query, snapshot), snapshot, expected)


def test_a2_explicit_identity_disappears_between_equal_size_snapshots():
    # Synthetic availability transition extends existing static absent-VM tests.
    vm = synthetic_product("vm", "A", name="MaxPatrol VM")
    epp = synthetic_product("epp", "B", name="MaxPatrol EPP")
    a, b = [vm], [epp]
    for snapshot in (a, b, a, b):
        result = suggest("max patrol vm", snapshot)
        assert_snapshot(result, snapshot, [vm.product_key] if snapshot is a else [])
        if snapshot is b:
            assert result == {"queries": [], "categories": [], "products": []}
