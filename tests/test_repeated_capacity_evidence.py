"""Synthetic SKU assertions must remain separate evidence in public search."""

from copy import deepcopy

import pytest

from search.models import Product, Variant
from search.rank import search


def parameter(field, value, unit=None):
    return {"name": field, "value": value, "unit": unit}


def card(key, params, requested=20, *, title="", description=""):
    product = Product(
        "synthetic:capacity",
        "Synthetic Capacity",
        variants=[
            Variant(
                "synthetic:sku",
                "Synthetic Capacity " + title,
                "https://example.test/sku",
                params=params,
                description=description,
            )
        ],
    )
    original = deepcopy(product)
    noun = "устройств" if key == "devices" else "пользователей"
    response = search(f"Synthetic Capacity на {requested} {noun}", [product])
    assert response["understanding"]["constraints"][key] == requested
    assert product == original  # Ordered repeated source parameters survive unchanged.
    result = response["results"][0]
    assert result["variants"][0]["params"] == params
    return result


@pytest.mark.parametrize("key,field", [("devices", "К-во узлов"), ("users", "Users")])
@pytest.mark.parametrize(
    "values,status",
    [
        (["5", "50"], "conflict"),
        (["50", "5"], "conflict"),
        (["5-50", "5"], "conflict"),
        (["5", "5-50"], "conflict"),
        (["5-50"], "match"),
        (["от 5 до 50"], "match"),
        (["5"], "conflict"),
        ([], "unknown"),
        (["20", "20"], "match"),
    ],
)
def test_a1_repeated_exact_counts_never_manufacture_a_range(key, field, values, status):
    result = card(key, [parameter(field, value) for value in values])
    assert result["constraint_status"] == {key: status}


@pytest.mark.parametrize(
    "key,field,suffix",
    [
        ("devices", "К-во узлов", "узлов"),
        ("devices", "Devices", "devices"),
        ("devices", "Количество компьютеров", "компьютеров"),
        ("users", "Users", "users"),
        ("users", "Число пользователей", "человек"),
    ],
)
@pytest.mark.parametrize("requested", [7, 19, 31])
@pytest.mark.parametrize("reverse", [False, True])
def test_a1_novel_unit_suffixed_assertions_conflict_even_at_endpoints(
    key,
    field,
    suffix,
    requested,
    reverse,
):
    params = [parameter(field, f"7 {suffix}"), parameter(field, f"31 {suffix}")]
    result = card(key, params[::-1] if reverse else params, requested)
    assert result["constraint_status"] == {key: "conflict"}


@pytest.mark.parametrize(
    "key,field,suffix",
    [
        ("devices", "Devices", "devices"),
        ("users", "Users", "users"),
    ],
)
@pytest.mark.parametrize("source", ["params", "title", "description"])
def test_a1_ranges_do_not_override_independent_exact_evidence(key, field, suffix, source):
    params = [parameter(field, "7", suffix)]
    kwargs = {}
    if source == "params":
        params.append(parameter(field, f"7–31 {suffix}"))
    elif source == "title":
        kwargs["title"] = f"7–31 {suffix}"
    else:
        kwargs["description"] = f"{suffix} от 7 до 31"
    assert card(key, params, 19, **kwargs)["constraint_status"] == {key: "conflict"}


@pytest.mark.parametrize(
    "key,field,suffix",
    [
        ("devices", "К-во узлов", "устройств"),
        ("users", "Users", "пользователей"),
    ],
)
def test_a1_title_contradictions_are_not_hidden_by_parameters(key, field, suffix):
    for requested in (7, 19, 31):
        assert card(key, [parameter(field, "31")], requested, title=f"7 {suffix}")[
            "constraint_status"
        ] == {key: "conflict"}
        assert card(key, [], requested, title=f"7 {suffix}; 31 {suffix}")["constraint_status"] == {
            key: "conflict"
        }


@pytest.mark.parametrize(
    "key,field,suffix",
    [
        ("devices", "К-во узлов", "devices"),
        ("users", "Users", "users"),
    ],
)
@pytest.mark.parametrize("value", ["7-31", "от 7 до 31", "7—31"])
@pytest.mark.parametrize("requested,status", [(6, "conflict"), (19, "match"), (32, "conflict")])
def test_a2_genuine_unit_ranges_preserve_both_bounds(key, field, suffix, value, requested, status):
    assert card(key, [parameter(field, value, suffix)], requested)["constraint_status"] == {
        key: status,
    }


@pytest.mark.parametrize(
    "key,field,suffix",
    [
        ("devices", "Devices", "devices"),
        ("users", "Users", "users"),
    ],
)
@pytest.mark.parametrize("source", ["title", "description", "upper_field", "upper_value"])
def test_a2_existing_title_description_and_upper_bound_evidence(key, field, suffix, source):
    params, kwargs = [], {}
    if source == "title":
        kwargs["title"] = f"7–31 {suffix}"
    elif source == "description":
        kwargs["description"] = f"{suffix} от 7 до 31"
    elif source == "upper_field":
        params = [parameter(field + " до", "31", suffix)]
    else:
        params = [parameter(field, f"до 31 {suffix}")]
    assert card(key, params, 19, **kwargs)["constraint_status"] == {key: "match"}


@pytest.mark.parametrize(
    "key,suffix",
    [
        ("users", "пользователям"),
        ("users", "пользовательских лицензий"),
        ("devices", "устройствах"),
        ("devices", "компьютерах"),
    ],
)
def test_a2_existing_title_count_inflections_are_preserved(key, suffix):
    result = card(key, [], 19, title=f"19 {suffix}")
    assert result["constraint_status"] == {key: "match"}


@pytest.mark.parametrize(
    "key,field,noun",
    [
        ("devices", "Devices", "устройств"),
        ("users", "Users", "пользователей"),
    ],
)
@pytest.mark.parametrize("separator", [" ", ": ", " — ", "–", "-", "; ", " = ", "_", "\n:\t"])
@pytest.mark.parametrize(
    "exact,requested,status",
    [
        (None, 13, "match"),
        (None, 19, "conflict"),
        ("13", 13, "match"),
        ("19", 19, "conflict"),
    ],
)
def test_a2_punctuated_description_ranges_intersect_exact_parameters(
    key,
    field,
    noun,
    separator,
    exact,
    requested,
    status,
):
    params = [] if exact is None else [parameter(field, exact)]
    result = card(key, params, requested, description=f"Количество {noun}{separator}от 7 до 17")
    assert result["constraint_status"] == {key: status}


@pytest.mark.parametrize("key,noun", [("devices", "устройств"), ("users", "пользователей")])
@pytest.mark.parametrize("separator", [": ", " — ", "; ", "_", " / "])
def test_a2_punctuated_description_range_cannot_hide_a_title_contradiction(key, noun, separator):
    result = card(
        key, [], 19, title=f"19 {noun}", description=f"Количество {noun}{separator}от 7 до 17"
    )
    assert result["constraint_status"] == {key: "conflict"}


@pytest.mark.parametrize("key,noun", [("devices", "устройств"), ("users", "пользователей")])
@pytest.mark.parametrize("requested", [7, 13, 19, 31])
def test_a2_multiple_punctuated_description_ranges_remain_independent(key, noun, requested):
    result = card(
        key,
        [],
        requested,
        description=(f"Количество {noun}: от 7 до 17; количество {noun} — от 19 до 31"),
    )
    assert result["constraint_status"] == {key: "conflict"}


@pytest.mark.parametrize("key,noun", [("devices", "устройств"), ("users", "пользователей")])
@pytest.mark.parametrize("separator", [": ", " — ", "_", " / "])
def test_a2_title_range_separator_does_not_erase_explicit_range_syntax(key, noun, separator):
    result = card(key, [], 13, title=f"7–17{separator}{noun}")
    assert result["constraint_status"] == {key: "match"}


@pytest.mark.parametrize("key,noun", [("devices", "устройств"), ("users", "пользователей")])
@pytest.mark.parametrize("low", ["-7", ".7", "0.7", "1/7"])
def test_a2_separator_support_does_not_normalize_invalid_numeric_bounds(key, noun, low):
    result = card(key, [], 13, description=f"Количество {noun}: от {low} до 17")
    assert result["constraint_status"] == {key: "unknown"}


@pytest.mark.parametrize("key,field", [("devices", "К-во узлов"), ("users", "Users")])
@pytest.mark.parametrize(
    "values,requested,status",
    [
        (["7-31", "19"], 19, "match"),
        (["7-31", "19"], 20, "conflict"),
        (["7-31", "19-41"], 20, "match"),
        (["7-31", "19-41"], 10, "conflict"),
        (["7-17", "19-31"], 19, "conflict"),
        (["19 шт.", "19"], 19, "match"),
    ],
)
def test_a2_repeated_supported_assertions_intersect(key, field, values, requested, status):
    result = card(key, [parameter(field, value) for value in values], requested)
    assert result["constraint_status"] == {key: status}


@pytest.mark.parametrize("key,field", [("devices", "Devices"), ("users", "Users")])
@pytest.mark.parametrize(
    "value,unit",
    [
        (".19", None),
        ("0,19", None),
        ("1/19", None),
        ("19 plus 7", None),
        ("19", "GB"),
        ("не ограничено", None),
        ("0", None),
        ("", None),
    ],
)
def test_a2_absent_or_unbounded_numeric_fragments_do_not_prove_capacity(key, field, value, unit):
    assert card(key, [parameter(field, value, unit)], 19)["constraint_status"] == {
        key: "unknown",
    }


def test_a2_shared_variant_selection_keeps_identity_term_and_capacity_checks():
    params = [parameter("Версия", "5.0"), parameter("Срок действия", "24 мес.")]
    product = Product(
        "synthetic:capacity",
        "Synthetic Capacity",
        variants=[
            Variant(
                "bad",
                "Synthetic Capacity",
                "https://example.test/bad",
                price=1,
                available=True,
                params=params + [parameter("К-во узлов", "7"), parameter("К-во узлов", "31")],
            ),
            Variant(
                "good",
                "Synthetic Capacity",
                "https://example.test/good",
                price=100,
                params=params + [parameter("К-во узлов", "7-31")],
            ),
        ],
    )
    result = search("Synthetic Capacity 5.0 на 19 устройств на 2 года", [product])["results"][0]
    assert result["selected_sku"] == "good"
    assert result["price"] == 100
    assert result["constraint_status"] == {
        "version": "match",
        "duration_months": "match",
        "devices": "match",
    }
