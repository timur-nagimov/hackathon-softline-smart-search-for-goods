"""SKU identity regressions; fabricated catalogues are explicitly synthetic."""

from copy import deepcopy
from pathlib import Path

import pytest

from search.feed import parse_feed
from search.models import Product, Variant
from search.rank import search


def parameter(value, name="Версия"):
    return {"name": name, "value": value, "unit": None}


def synthetic_variant(sku, name, params, **kwargs):
    return Variant(sku, name, f"https://example.test/{sku}", params=params, **kwargs)


@pytest.mark.parametrize("placeholder", ["другое или отсутствует", "CSP", "не определено"])
@pytest.mark.parametrize("requested,other", [("7.3", "6.2"), ("6.2", "7.3")])
def test_synthetic_placeholder_does_not_hide_explicit_sku_version(placeholder, requested, other):
    variants = [
        synthetic_variant(
            "wrong",
            f"Synthetic Vault версии {other}",
            [parameter(placeholder)],
            available=True,
            price=1,
        ),
        synthetic_variant(
            "correct", f"Synthetic Vault версии {requested}", [parameter(placeholder)], price=90
        ),
    ]
    product = Product("synthetic:vault", f"Synthetic Vault {requested}", variants=variants)
    before = deepcopy(product)
    response = search(f"Synthetic Vault {requested}", [product])
    card = response["results"][0]
    assert response["understanding"]["constraints"] == {"version": requested}
    assert card["selected_sku"] == "correct"
    assert card["constraint_status"] == {"version": "match"}
    assert [v["sku"] for v in card["variants"]] == ["correct", "wrong"]
    assert card["price"] == 90 and card["url"].endswith("/correct")
    assert product == before


@pytest.mark.parametrize("requested,other", [(2027, 2025), (2025, 2027)])
def test_synthetic_mixed_year_group_selects_sku_year_before_price(requested, other):
    product = Product(
        "synthetic:writer",
        f"Synthetic Writer {requested}",
        variants=[
            synthetic_variant(
                "wrong",
                f"Synthetic Writer {other}",
                [parameter("не определено")],
                available=True,
                price=1,
            ),
            synthetic_variant(
                "correct", f"Synthetic Writer {requested}", [parameter("не определено")], price=200
            ),
        ],
    )
    card = search(f"Synthetic Writer {requested}", [product])["results"][0]
    assert card["selected_sku"] == "correct"
    assert card["constraint_status"] == {"year": "match"}
    assert card["price"] == 200


@pytest.mark.parametrize(
    "requested,wrong,key", [("7.3", "6.2", "version"), ("2027", "2025", "year")]
)
def test_synthetic_wrong_identity_is_conflict_even_in_matching_group(requested, wrong, key):
    product = Product(
        "synthetic:vault",
        f"Synthetic Vault {requested}",
        variants=[
            synthetic_variant(
                "wrong", f"Synthetic Vault {wrong}", [parameter("другое или отсутствует")]
            ),
        ],
    )
    card = search(f"Synthetic Vault {requested}", [product])["results"][0]
    assert card["constraint_status"] == {key: "conflict"}
    assert card["section"] == "Требует проверки ограничений"
    assert f"{key} (conflict)" in card["explanation"]


@pytest.mark.parametrize("requested,key", [("7.3", "version"), ("2027", "year")])
def test_synthetic_group_identity_does_not_certify_unknown_sku(requested, key):
    product = Product(
        "synthetic:vault",
        f"Synthetic Vault {requested}",
        variants=[
            synthetic_variant(
                "unknown", "Synthetic Vault на 7 устройств", [parameter("другое или отсутствует")]
            ),
        ],
    )
    card = search(f"Synthetic Vault {requested}", [product])["results"][0]
    assert card["constraint_status"] == {key: "unknown"}
    assert f"{key} (unknown)" in card["explanation"]


@pytest.mark.parametrize(
    "requested,wrong,key", [("7.3", "6.2", "version"), ("2027", "2025", "year")]
)
def test_synthetic_matching_parameter_cannot_hide_contradictory_sku_name(requested, wrong, key):
    product = Product(
        "synthetic:vault",
        f"Synthetic Vault {requested}",
        variants=[
            synthetic_variant("contradictory", f"Synthetic Vault {wrong}", [parameter(requested)]),
        ],
    )
    card = search(f"Synthetic Vault {requested}", [product])["results"][0]
    assert card["constraint_status"] == {key: "conflict"}


@pytest.mark.parametrize(
    "requested,wrong,key,field",
    [("7.3", "6.2", "version", "Версия"), ("2027", "2025", "year", "Year")],
)
def test_synthetic_repeated_parameters_preserve_all_numeric_identity_evidence(
    requested, wrong, key, field
):
    params = [parameter(value, field) for value in ("не определено", requested, wrong)]
    product = Product(
        "synthetic:vault",
        "Synthetic Vault",
        variants=[
            synthetic_variant("contradictory", "Synthetic Vault", params, price=1),
            synthetic_variant("correct", "Synthetic Vault", params[:2], price=80),
        ],
    )
    card = search(f"Synthetic Vault {wrong}", [product])["results"][0]
    assert card["constraint_status"] == {key: "conflict"}
    card = search(f"Synthetic Vault {requested}", [product])["results"][0]
    assert card["selected_sku"] == "correct"
    assert card["constraint_status"] == {key: "match"}
    assert product.variants[0].params == params


@pytest.mark.parametrize(
    "requested,wrong,key,target",
    [
        ("7.3", "6.2", "version", "Astra Linux 1.8"),
        ("2027", "2025", "year", "Windows Server 2025"),
        ("7.3", "6.2", "version", "Data Engine 16.2"),
    ],
)
@pytest.mark.parametrize("params_known", [True, False])
@pytest.mark.parametrize("qualifier", ["для", "for", "совместимо с", "compatible with"])
def test_synthetic_compatibility_target_does_not_conflict_with_purchased_identity(
    requested, wrong, key, target, params_known, qualifier
):
    def params(value):
        return [parameter(value if params_known else "другое или отсутствует")]

    product = Product(
        "synthetic:vault",
        "Synthetic Vault",
        variants=[
            synthetic_variant(
                "wrong", f"Synthetic Vault {wrong}", params(wrong), available=True, price=1
            ),
            synthetic_variant(
                "correct",
                f"Synthetic Vault {requested} {qualifier} {target}",
                params(requested),
                available=True,
                price=90,
            ),
        ],
    )
    card = search(f"Synthetic Vault {requested}", [product])["results"][0]
    assert card["selected_sku"] == "correct"
    assert card["constraint_status"] == {key: "match"}
    assert [v["sku"] for v in card["variants"]] == ["correct", "wrong"]
    assert card["price"] == 90


@pytest.mark.parametrize(
    "requested,key,target",
    [("7.3", "version", "Astra Linux 7.3"), ("2027", "year", "Windows Server 2027")],
)
def test_synthetic_compatibility_target_alone_cannot_certify_purchased_identity(
    requested, key, target
):
    product = Product(
        "synthetic:vault",
        "Synthetic Vault",
        variants=[
            synthetic_variant(
                "unknown", f"Synthetic Vault для {target}", [parameter("не определено")]
            ),
        ],
    )
    card = search(f"Synthetic Vault {requested}", [product])["results"][0]
    assert card["constraint_status"] == {key: "unknown"}


@pytest.mark.parametrize(
    "requested,wrong,key", [("7.3", "6.2", "version"), ("2027", "2025", "year")]
)
def test_synthetic_repeated_title_identity_conflicts_survive_compatibility_clause(
    requested, wrong, key
):
    product = Product(
        "synthetic:vault",
        "Synthetic Vault",
        variants=[
            synthetic_variant(
                "contradictory",
                f"Synthetic Vault {requested} для Astra Linux 1.8; Synthetic Vault {wrong}",
                [parameter(requested)],
            ),
        ],
    )
    card = search(f"Synthetic Vault {requested}", [product])["results"][0]
    assert card["constraint_status"] == {key: "conflict"}


def test_synthetic_non_platform_product_modifier_preserves_actual_year():
    product = Product(
        "synthetic:vault",
        "Synthetic Vault для дома и бизнеса",
        variants=[
            synthetic_variant(
                "current", "Synthetic Vault для дома и бизнеса 2027", [parameter("не определено")]
            ),
        ],
    )
    card = search("Synthetic Vault для дома и бизнеса 2027", [product])["results"][0]
    assert card["constraint_status"] == {"year": "match"}


def test_synthetic_arbitrary_explicit_compatibility_target_is_not_own_version():
    product = Product(
        "synthetic:vault",
        "Synthetic Vault",
        variants=[
            synthetic_variant(
                "current",
                "Synthetic Vault 7.3 compatible with Data Engine 16.2",
                [parameter("7.3")],
            ),
        ],
    )
    card = search("Synthetic Vault 7.3", [product])["results"][0]
    assert card["constraint_status"] == {"version": "match"}


@pytest.fixture(scope="module")
def genuine_catalog():
    return parse_feed(Path(__file__).parent / "fixtures/feed_sample.xml")


@pytest.mark.parametrize("suffix", ["", " новая лицензия на 1 год"])
def test_genuine_csp_fixture_selects_explicit_5_before_4(genuine_catalog, suffix):
    response = search(f"КриптоПро CSP 5.0{suffix}", genuine_catalog)
    card = response["results"][0]
    assert card["product_key"] == "group:22268"
    selected = next(v for v in card["variants"] if v["sku"] == card["selected_sku"])
    assert "5.0" in selected["name"] and "4.0" not in selected["name"]
    assert set(card["constraint_status"].values()) == {"match"}
    if suffix:
        assert selected["sku"] == "411620"
        assert card["price"] == selected["price"] == 1850
    first_wrong = next(i for i, v in enumerate(card["variants"]) if "4.0" in v["name"])
    last_match = max(i for i, v in enumerate(card["variants"]) if "5.0" in v["name"])
    assert last_match < first_wrong


@pytest.mark.parametrize(
    "application,key",
    [("Excel", "group:162090"), ("Word", "group:162037"), ("Outlook", "group:162110")],
)
def test_genuine_office_fixture_reports_missing_2021_sku(genuine_catalog, application, key):
    # The genuine small fixture has only a 2019 SKU in each 2021-named group.
    card = search(f"Microsoft Office {application} 2021", genuine_catalog)["results"][0]
    assert card["product_key"] == key
    assert "2019" in card["variants"][0]["name"]
    assert card["constraint_status"] == {"year": "conflict"}
    assert card["section"] == "Требует проверки ограничений"
