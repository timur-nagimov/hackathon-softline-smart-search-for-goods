"""Genuine feed evidence and explicitly synthetic procurement/catalogue scenarios."""

import json
from copy import deepcopy
from pathlib import Path

import pytest

from search import project_path
from search.context import apply_context
from search.feed import parse_feed
from search.models import Product, Variant
from search.rank import _constraint_status, search
from search.recommend import recommend


def profile(**preferences):
    return {
        "schema_version": 1,
        "id": "synthetic-test",
        "label": "Синтетический тестовый сценарий",
        "synthetic": True,
        **preferences,
    }


def parameter(name, value):
    return {"name": name, "value": value, "unit": None}


@pytest.fixture
def synthetic_products():
    """Controlled fake products, never represented as genuine feed observations."""
    products = []
    for key, os, users, devices in (
        ("a", "Windows", "10", "5"),
        ("b", "Linux", "25", "50"),
        ("c", None, None, None),
        ("d", "Windows", "10", "5"),
    ):
        params = [parameter("Повторяемое поле", "один"), parameter("Повторяемое поле", "два")]
        if os:
            params.append(parameter("Операционная система", os))
        if users:
            params.append(parameter("К-во пользователей до", users))
        if devices:
            params.append(parameter("К-во узлов", devices))
        products.append(
            Product(
                f"synthetic:{key}",
                f"Антивирус Synthetic {key}",
                category_path=["Антивирусы"],
                variants=[
                    Variant(
                        f"synthetic-sku-{key}",
                        f"Synthetic licence {key}" + (" на 25 пользователей" if key == "d" else ""),
                        f"https://example.test/{key}",
                        params=params,
                        price=None if key == "c" else 100,
                        raw_fields={"nested": [{"original": True}]},
                    )
                ],
            )
        )
    return products


@pytest.fixture(scope="module")
def genuine_products():
    return parse_feed(Path(__file__).parent / "fixtures/feed_sample.xml")


def keys(response, field="results"):
    return [card["product_key"] for card in response[field]]


def assert_original_cards_preserved(original, contextual):
    assert {
        k: v for k, v in contextual.items() if k not in {"context", "results", "recommendations"}
    } == {k: v for k, v in original.items() if k not in {"results", "recommendations"}}
    for field in ("results", "recommendations"):
        assert set(keys(original, field)) == set(keys(contextual, field))
        originals = {card["product_key"]: card for card in original[field]}
        for card in contextual[field]:
            assert {k: v for k, v in card.items() if not k.startswith("context_")} == originals[
                card["product_key"]
            ]


@pytest.mark.parametrize(
    ("first", "second"),
    [
        ({"preferred_os": ["Windows"]}, {"preferred_os": ["Linux"]}),
        ({"users": 10}, {"users": 25}),
        ({"devices": 5}, {"devices": 50}),
        (
            {"preferred_os": ["Windows"], "users": 10},
            {"preferred_os": ["Linux"], "users": 25},
        ),
    ],
)
def test_a1_source_backed_broad_query_changes_peer_order(synthetic_products, first, second):
    response = search("антивирус", synthetic_products)
    assert response["understanding"]["sources"]
    assert response["relevant_count"] == 4
    windows = apply_context(response, synthetic_products, profile(**first))
    linux = apply_context(response, synthetic_products, profile(**second))
    assert keys(windows)[0] == "synthetic:a"
    assert keys(linux)[0] == "synthetic:b"
    assert set(windows["results"][0]["context_status"].values()) == {"match"}
    assert set(linux["results"][0]["context_status"].values()) == {"match"}
    for contextual in (windows, linux):
        assert_original_cards_preserved(response, contextual)
        assert "Синтетический" in contextual["results"][0]["context_explanation"]
        unknown = next(c for c in contextual["results"] if c["product_key"] == "synthetic:c")
        assert set(unknown["context_status"].values()) == {"unknown"}
        assert unknown["price"] is None


def test_a1_genuine_feed_os_preferences_and_unknown_remain_honest(genuine_products):
    response = search("антивирус", genuine_products)
    windows = apply_context(response, genuine_products, profile(preferred_os=["Windows"]))
    linux = apply_context(response, genuine_products, profile(preferred_os=["Linux"]))
    assert keys(windows) != keys(linux)
    assert response["understanding"]["sources"]
    assert_original_cards_preserved(response, windows)
    assert_original_cards_preserved(response, linux)
    catalogue = {p.product_key: p for p in genuine_products}
    for contextual in (windows, linux):
        for card in contextual["results"]:
            selected = next(
                v for v in catalogue[card["product_key"]].variants if v.sku == card["selected_sku"]
            )
            assert card["context_status"] == _constraint_status(
                selected, contextual["context"]["applied_preferences"]
            )
            assert card["context_evidence"]["params"] == selected.params


@pytest.mark.parametrize(
    ("query", "preferences", "expected"),
    [
        (
            "антивирус на Linux на 25 пользователей",
            {"preferred_os": ["Windows"], "users": 10},
            {"os", "users"},
        ),
        (
            "антивирус на Windows на 5 устройств",
            {"preferred_os": ["Linux"], "devices": 50},
            {"os", "devices"},
        ),
    ],
)
def test_a1_explicit_query_overrides_conflicting_profile(
    synthetic_products, query, preferences, expected
):
    response = search(query, synthetic_products)
    contextual = apply_context(response, synthetic_products, profile(**preferences))
    assert keys(response) == keys(contextual)
    assert contextual["context"]["applied_preferences"] == {}
    assert set(contextual["context"]["ignored_preferences"]) == expected
    for card in contextual["results"]:
        assert card["context_status"] == {}
        assert "Явные условия запроса" in card["context_explanation"]
    assert_original_cards_preserved(response, contextual)


def test_a1_partial_override_and_contradictory_capacity(synthetic_products):
    response = search("антивирус на Linux", synthetic_products)
    contextual = apply_context(
        response, synthetic_products, profile(preferred_os=["Windows"], users=10)
    )
    assert contextual["context"]["applied_preferences"] == {"users": 10}
    assert contextual["context"]["ignored_preferences"]["os"]["reason"] == "explicit_query"
    contradictory = next(c for c in contextual["results"] if c["product_key"] == "synthetic:d")
    assert contradictory["context_status"]["users"] == "conflict"
    assert keys(contextual)[0] == keys(response)[0]  # hard Linux preference retains precedence


def test_a2_no_profile_is_independent_equal_snapshot(synthetic_products):
    response = search("антивирус", synthetic_products)
    response["recommendations"] = deepcopy(response["results"])
    before = deepcopy(response)
    snapshot = apply_context(response, synthetic_products, None)
    assert snapshot == response
    snapshot["results"][0]["variants"][0]["raw_fields"]["nested"][0]["original"] = False
    snapshot["recommendations"][0]["variants"][0]["params"][0]["value"] = "edited"
    snapshot["understanding"]["sources"][0]["source"] = "edited"
    assert response == before
    assert apply_context(response, synthetic_products) == before


def test_a2_interleaved_profiles_response_and_catalogue_isolation(synthetic_products):
    response = search("антивирус", synthetic_products)
    original_response, original_products = deepcopy(response), deepcopy(synthetic_products)
    preferences = profile(preferred_os=["Linux"], users=25)
    expected = apply_context(response, synthetic_products, preferences)
    edited = apply_context(response, synthetic_products, preferences)
    edited["context"]["applied_preferences"]["os"].append("Windows")
    edited["context"]["limits"].append("edited")
    edited["results"][0]["context_evidence"]["params"][0]["value"] = "edited"
    edited["results"][0]["variants"][0]["params"][0]["value"] = "edited"
    edited["understanding"]["sources"][0]["source"] = "edited"
    apply_context(response, synthetic_products, profile(preferred_os=["Windows"], users=10))
    assert apply_context(response, synthetic_products, preferences) == expected
    assert response == original_response
    assert synthetic_products == original_products
    assert preferences == profile(preferred_os=["Linux"], users=25)
    assert search("антивирус", synthetic_products) == original_response
    json.dumps(expected, ensure_ascii=False, allow_nan=False)


def test_a2_genuine_recommendations_keep_all_sku_and_relation_claims(genuine_products):
    response = search("astra linux", genuine_products)
    response["recommendations"] = recommend(
        "astra linux",
        genuine_products,
        [c["product_key"] for c in response["results"] if c["relevant"]],
    )
    assert len(response["recommendations"]) >= 3
    contextual = apply_context(
        response, genuine_products, profile(preferred_os=["Windows"], devices=50)
    )
    assert_original_cards_preserved(response, contextual)
    assert all("context_status" in c for c in contextual["recommendations"])
    # Exact identity and fallbacks keep their original relevance positions.
    assert [c["relevant"] for c in contextual["results"]] == [
        c["relevant"] for c in response["results"]
    ]
    assert keys(response)[0] == keys(contextual)[0]


@pytest.mark.parametrize("break_binding", ["product_key", "selected_sku", "params", "price", "url"])
def test_a2_missing_or_inconsistent_binding_never_proves_match(synthetic_products, break_binding):
    response = search("антивирус", synthetic_products)
    card = response["results"][0]
    if break_binding == "params":
        card["variants"][0]["params"].append(parameter("unverified", "value"))
    else:
        card[break_binding] = "absent-or-stale"
    contextual = apply_context(
        response, synthetic_products, profile(preferred_os=["Windows"], users=10)
    )
    unbound = next(c for c in contextual["results"] if c["product_key"] == card["product_key"])
    assert unbound["context_status"] == {"os": "unknown", "users": "unknown"}
    assert unbound["context_evidence"] == {}


@pytest.mark.parametrize(
    "invalid",
    [
        {},
        profile(synthetic=False),
        profile(schema_version=True),
        profile(schema_version=2),
        profile(id=""),
        profile(label=None),
        profile(users=True),
        profile(devices=0),
        profile(users=-1),
        profile(devices=2.5),
        profile(preferred_os="Linux"),
        profile(preferred_os=[]),
        profile(preferred_os=[{}]),
        profile(preferred_os=["Invented OS"]),
        profile(history=[]),
        profile(popularity=1),
        profile(margin=0.2),
        profile(orders=[]),
    ],
)
def test_invalid_or_nonsynthetic_profiles_are_rejected(synthetic_products, invalid):
    response = search("антивирус", synthetic_products)
    before = deepcopy(response)
    with pytest.raises(ValueError):
        apply_context(response, synthetic_products, invalid)
    assert response == before


def test_three_shipped_profiles_are_explicitly_synthetic(genuine_products):
    profiles = json.loads(project_path("data/demo_context_profiles.json").read_text())
    assert {p["id"] for p in profiles} == {
        "smallwindowsbusiness",
        "linuxprocurement",
        "manageddevices",
    }
    response = search("антивирус", genuine_products)
    for scenario in profiles:
        assert scenario["synthetic"] is True
        assert "Синтетический" in scenario["label"]
        contextual = apply_context(response, genuine_products, scenario)
        assert contextual["context"]["synthetic"] is True
        assert_original_cards_preserved(response, contextual)


def test_empty_response_and_profile_without_preferences():
    response = {"query": "", "results": [], "recommendations": []}
    contextual = apply_context(response, [], profile())
    assert contextual["context"]["applied_preferences"] == {}
    assert contextual["results"] == contextual["recommendations"] == []


@pytest.mark.parametrize(
    ("counts", "expected"),
    [
        (["5", "50"], "conflict"),
        (["50", "5"], "conflict"),
        (["5"], "conflict"),
        ([], "unknown"),
        (["5-50"], "match"),
        (["от 5 до 50"], "match"),
        (["20", "20"], "match"),
        (["5-50", "5"], "conflict"),
    ],
)
def test_review_independent_device_counts_do_not_invent_capacity_ranges(counts, expected):
    """S-1224/T-1242: independent repeated counts must not become a range."""
    product = Product(
        "synthetic:review",
        "Антивирус Synthetic",
        category_path=["Антивирусы"],
        variants=[
            Variant(
                "synthetic-review-sku",
                "Synthetic licence",
                "https://example.test/review",
                params=[parameter("К-во узлов", value) for value in counts],
            )
        ],
    )
    response = search("антивирус", [product])
    contextual = apply_context(response, [product], profile(devices=20))
    card = contextual["results"][0]
    assert card["context_status"] == {"devices": expected}
    if expected != "match":
        assert "подтверждено данными выбранного SKU" not in card["context_explanation"]
    else:
        assert "устройства: 20 — подтверждено данными выбранного SKU" in card["context_explanation"]
    assert_original_cards_preserved(response, contextual)
    assert card["context_evidence"]["params"] == product.variants[0].params


def test_review_contradictory_device_evidence_cannot_promote_context_peer():
    products = [
        Product(
            f"synthetic:{key}",
            f"Антивирус Synthetic {key}",
            category_path=["Антивирусы"],
            variants=[
                Variant(
                    f"synthetic-{key}-sku",
                    "Synthetic licence",
                    f"https://example.test/{key}",
                    params=[parameter("К-во узлов", value) for value in counts],
                )
            ],
        )
        for key, counts in (("a-contradictory", ["5", "50"]), ("b-supported", ["5-50"]))
    ]
    response = search("антивирус", products)
    assert keys(response)[0] == "synthetic:a-contradictory"
    contextual = apply_context(response, products, profile(devices=20))
    assert keys(contextual)[0] == "synthetic:b-supported"
    assert contextual["results"][1]["context_status"]["devices"] == "conflict"
    assert_original_cards_preserved(response, contextual)


@pytest.mark.parametrize(
    ("dimension", "field", "noun"),
    [("users", "К-во пользователей", "Пользователи"), ("devices", "К-во узлов", "Устройства")],
)
@pytest.mark.parametrize("separator", [": ", " — "])
@pytest.mark.parametrize("contradictory", [False, True])
def test_context_preserves_punctuated_source_range_evidence(
    dimension, field, noun, separator, contradictory
):
    product = Product(
        "synthetic:punctuated-range",
        "Антивирус Synthetic",
        category_path=["Антивирусы"],
        variants=[
            Variant(
                "synthetic-range-sku",
                "Synthetic licence",
                "https://example.test/range",
                description=f"{noun}{separator}от 7 до 17",
                params=[parameter(field, "19")] if contradictory else [],
            )
        ],
    )
    response = search("антивирус", [product])
    response["recommendations"] = deepcopy(response["results"])
    before = deepcopy(response)
    contextual = apply_context(
        response, [product], profile(**{dimension: 19 if contradictory else 12})
    )
    for section in ("results", "recommendations"):
        card = contextual[section][0]
        assert card["context_status"] == {dimension: "conflict" if contradictory else "match"}
        assert card["context_evidence"]["description"] == product.variants[0].description
        if contradictory:
            assert "подтверждено данными выбранного SKU" not in card["context_explanation"]
    assert_original_cards_preserved(response, contextual)
    assert response == before


@pytest.mark.parametrize("selected_has_evidence", [False, True])
def test_context_cannot_borrow_support_from_unselected_sibling(selected_has_evidence):
    selected = Variant(
        "synthetic-selected",
        "Synthetic licence",
        "https://example.test/selected",
        price=12.34567,
        params=(
            [parameter("К-во узлов", "5"), parameter("Операционная система", "Windows")]
            if selected_has_evidence
            else []
        ),
    )
    sibling = Variant(
        "synthetic-sibling",
        "Synthetic licence",
        "https://example.test/sibling",
        price=98765.4321,
        params=[parameter("К-во узлов", "20"), parameter("Операционная система", "Linux")],
    )
    product = Product(
        "synthetic:sibling-proof",
        "Антивирус Synthetic",
        category_path=["Антивирусы"],
        variants=[selected, sibling],
    )
    response = search("антивирус", [product])
    assert response["results"][0]["selected_sku"] == selected.sku
    contextual = apply_context(response, [product], profile(preferred_os=["Linux"], devices=20))
    card = contextual["results"][0]
    expected = "conflict" if selected_has_evidence else "unknown"
    assert card["context_status"] == {"os": expected, "devices": expected}
    assert card["context_evidence"]["sku"] == selected.sku
    assert card["context_evidence"]["params"] == selected.params
    assert card["price"] == 12.34567
    assert card["url"] == selected.url
    assert "подтверждено данными выбранного SKU" not in card["context_explanation"]
    assert_original_cards_preserved(response, contextual)


@pytest.mark.parametrize(
    "query", ["офис для 13 пользователей на Windows", "фыекф дштгч", "инструмент qzvxyz"]
)
def test_novel_genuine_queries_preserve_payload_under_interleaved_context(genuine_products, query):
    response = search(query, genuine_products)
    before = deepcopy(response)
    assert apply_context(response, genuine_products) == before
    first_profile = profile(preferred_os=["Linux"], users=25)
    first = apply_context(response, genuine_products, first_profile)
    second = apply_context(
        response, genuine_products, profile(preferred_os=["Windows"], devices=50)
    )
    assert_original_cards_preserved(response, first)
    assert_original_cards_preserved(response, second)
    first["results"][0]["context_evidence"].clear()
    assert response == before
    repeated = apply_context(response, genuine_products, first_profile)
    assert_original_cards_preserved(before, repeated)
