"""Public constraint regressions; novel products are explicitly synthetic.

Genuine witnesses below project raw fields from full products SHA-256
f59dc02ce25f843b2b735a3ab2ff0526926881ad0d3c98549cce9da64d21f4ab,
independently verified against the task handoff before extracting them.
"""

import pytest

from search.models import Product, Variant
from search.rank import search


def parameter(name, value, unit=None):
    return {"name": name, "value": value, "unit": unit}


def synthetic_card(title, params, query):
    product = Product(
        "synthetic:ledger",
        "Synthetic Ledger",
        variants=[Variant("synthetic", title, "https://example.test/ledger", params=params)],
    )
    response = search(f"Synthetic Ledger {query}", [product])
    return response["results"][0]


@pytest.mark.parametrize(
    "sku,key,product,title,value,months,url",
    [
        (
            "159142", "group:110618", "Targetprocess",
            "Targetprocess (лицензия), On-Site workshop на 1 день", "0.0329 мес.", 329,
            "https://store.softline.ru/targetprocess/-159142/",
        ),
        (
            "369662", "group:302483", "BotMek",
            "ИП Зеркалий BotMek (лицензионный ключ), на 30 дней", "0.9856 мес.", 9856,
            "https://store.softline.ru/ipzerkaliy/-369662/",
        ),
    ],
)
def test_genuine_fractional_months_do_not_match_integer_suffix(
    sku, key, product, title, value, months, url
):
    catalog = [Product(key, product, variants=[Variant(
        sku, title, url, params=[parameter("Срок действия", value)]
    )])]
    response = search(f"{product} на {months} месяцев", catalog)
    assert response["understanding"]["constraints"] == {"duration_months": months}
    card = response["results"][0]
    assert card["selected_sku"] == sku
    assert card["constraint_status"] == {"duration_months": "unknown"}
    assert "duration_months (unknown)" in card["explanation"]


@pytest.mark.parametrize("in_parameter", [True, False])
@pytest.mark.parametrize(
    "value,months",
    [("0.2468 мес.", 2468), ("0,753 months", 753), ("3.75 years", 900),
     (".75 months", 75), (",75 мес.", 75), ("0.9856 мес.", 1),
     ("1.0 month", 1), ("12monthly", 12), ("7yearsabc", 84), ("item12months", 12),
     ("-12months", 12), ("1/12months", 12)],
)
def test_synthetic_whole_number_and_unit_boundaries(value, months, in_parameter):
    params = [parameter("Срок действия", value)] if in_parameter else []
    title = "Synthetic Ledger" if in_parameter else f"Synthetic Ledger на {value}"
    card = synthetic_card(title, params, f"на {months} месяцев")
    assert card["constraint_status"] == {"duration_months": "unknown"}


@pytest.mark.parametrize("in_parameter", [True, False])
@pytest.mark.parametrize("value,months", [("12 мес.", 12), ("2 года", 24), ("12months", 12)])
def test_synthetic_explicit_integer_terms_still_match(value, months, in_parameter):
    params = [parameter("Срок действия", value)] if in_parameter else []
    title = "Synthetic Ledger" if in_parameter else f"Synthetic Ledger на {value}"
    card = synthetic_card(title, params, f"на {months} месяцев")
    assert card["constraint_status"] == {"duration_months": "match"}


def test_synthetic_integer_term_with_separate_unit_matches():
    card = synthetic_card(
        "Synthetic Ledger", [parameter("Срок действия", "12", "мес.")], "на 1 год"
    )
    assert card["constraint_status"] == {"duration_months": "match"}


@pytest.mark.parametrize("values", [("12 мес.", "24 мес."), ("24 мес.", "12 мес."),
                                    ("12 мес.", "бессрочная")])
def test_synthetic_repeated_known_term_contradictions_are_not_hidden(values):
    card = synthetic_card(
        "Synthetic Ledger на 12 месяцев",
        [parameter("Срок действия", value) for value in values], "на 12 месяцев",
    )
    assert card["constraint_status"] == {"duration_months": "conflict"}


def test_synthetic_fractional_term_does_not_gain_certainty_from_repeated_integer():
    card = synthetic_card(
        "Synthetic Ledger", [parameter("Срок действия", "12 мес."),
                             parameter("Срок действия", "0.0012 мес.")], "на 12 месяцев",
    )
    assert card["constraint_status"] == {"duration_months": "unknown"}


def test_synthetic_known_term_conflict_survives_matching_title():
    card = synthetic_card(
        "Synthetic Ledger на 12 месяцев", [parameter("Срок действия", "2 года")],
        "на 12 месяцев",
    )
    assert card["constraint_status"] == {"duration_months": "conflict"}


@pytest.mark.parametrize("customer", ["не определено", "Юрлицо", "Физлицо", "НКО", "", "B2B"])
@pytest.mark.parametrize("field", ["Пользователь", "К-во пользователей до"])
def test_synthetic_nonnumeric_parameters_do_not_hide_title_seats(customer, field):
    card = synthetic_card(
        "Synthetic Ledger на 13 пользователей", [parameter(field, customer)],
        "для 13 пользователей",
    )
    assert card["constraint_status"] == {"users": "match"}
    card = synthetic_card(
        "Synthetic Ledger на 13 пользователей", [parameter(field, customer)],
        "для 17 пользователей",
    )
    assert card["constraint_status"] == {"users": "conflict"}


@pytest.mark.parametrize("title", ["на 13пользователей", "13 users", "для 13 человек"])
def test_synthetic_customer_metadata_and_nodes_never_replace_title_proof(title):
    card = synthetic_card(
        f"Synthetic Ledger {title}", [parameter("Пользователь", "Юрлицо"),
                                     parameter("К-во узлов", "17")], "для 13 пользователей",
    )
    assert card["constraint_status"] == {"users": "match"}


@pytest.mark.parametrize("customer", ["Юрлицо", "не определено", "B2B"])
def test_synthetic_nodes_and_customer_type_alone_do_not_prove_users(customer):
    card = synthetic_card(
        "Synthetic Ledger на 17 устройств", [parameter("Пользователь", customer),
                                            parameter("К-во узлов", "17")],
        "для 17 пользователей",
    )
    assert card["constraint_status"] == {"users": "unknown"}


@pytest.mark.parametrize("requested", [7, 11, 17])
@pytest.mark.parametrize("reverse", [True, False])
def test_synthetic_repeated_exact_seat_parameters_cannot_invent_a_range(requested, reverse):
    params = [parameter("Users", "7"), parameter("Users", "17")]
    card = synthetic_card(
        "Synthetic Ledger", params[::-1] if reverse else params, f"для {requested} пользователей"
    )
    assert card["constraint_status"] == {"users": "conflict"}


@pytest.mark.parametrize("requested", [7, 11])
def test_synthetic_title_and_genuine_numeric_seat_parameter_both_count(requested):
    card = synthetic_card(
        "Synthetic Ledger на 7 пользователей", [parameter("Users", "11"),
                                               parameter("Пользователь", "Юрлицо")],
        f"для {requested} пользователей",
    )
    assert card["constraint_status"] == {"users": "conflict"}


@pytest.mark.parametrize("requested", [7, 11])
def test_synthetic_repeated_title_seat_counts_preserve_contradiction(requested):
    card = synthetic_card(
        "Synthetic Ledger на 7 пользователей; лицензия на 11 пользователей", [],
        f"для {requested} пользователей",
    )
    assert card["constraint_status"] == {"users": "conflict"}


@pytest.mark.parametrize("requested,status", [(6, "conflict"), (7, "match"), (10, "match"),
                                             (13, "match"), (14, "conflict")])
def test_synthetic_explicit_user_range_retains_both_bounds(requested, status):
    card = synthetic_card(
        "Synthetic Ledger на 7-13 пользователей", [parameter("К-во пользователей до", "13"),
                                                 parameter("Пользователь", "НКО")],
        f"для {requested} пользователей",
    )
    assert card["constraint_status"] == {"users": status}


@pytest.mark.parametrize("value", ["не определено", "0", "000"])
def test_synthetic_unknown_seat_parameter_without_title_proof_stays_unknown(value):
    card = synthetic_card(
        "Synthetic Ledger", [parameter("К-во пользователей до", value)], "для 5 пользователей"
    )
    assert card["constraint_status"] == {"users": "unknown"}


def test_synthetic_contradictory_sku_does_not_beat_clear_seats_on_price_or_stock():
    product = Product("synthetic:ledger", "Synthetic Ledger", variants=[
        Variant("contradictory", "Synthetic Ledger на 7 пользователей", "https://example.test/a",
                price=1, available=True, params=[parameter("Users", "13")]),
        Variant("correct", "Synthetic Ledger на 13 пользователей", "https://example.test/b",
                price=100, params=[parameter("Пользователь", "Юрлицо")]),
    ])
    card = search("Synthetic Ledger для 13 пользователей", [product])["results"][0]
    assert card["selected_sku"] == "correct"
    assert card["constraint_status"] == {"users": "match"}
    assert card["price"] == 100


def test_genuine_formreturn_customer_placeholder_does_not_hide_one_user():
    product = Product("group:60728", "EB Strada FormReturn", variants=[Variant(
        "59983", "EB Strada Pty Ltd. FormReturn (лицензия на 1 пользователя),",
        "https://store.softline.ru/ebstrada/-59983/",
        params=[parameter("Пользователь", "не определено")],
    )])
    card = search("EB Strada FormReturn для 1 пользователя", [product])["results"][0]
    assert card["selected_sku"] == "59983"
    assert card["constraint_status"] == {"users": "match"}
    card = search("EB Strada FormReturn для 2 пользователей", [product])["results"][0]
    assert card["constraint_status"] == {"users": "conflict"}


def test_genuine_pro32_selects_explicit_21_user_sku_before_cheaper_5_user_sku():
    product = Product("group:325675", "PRO32 Endpoint Security Advanced", "PRO32", variants=[
        Variant(
            "509942", "PRO32 Endpoint Security Advanced миграция 1 год  и 5 пользователей",
            "https://store.softline.ru/pro32/pro32-psa-sn-1-5-509942/", price=9450, available=True,
            params=[parameter("К-во узлов", "5"), parameter("Пользователь", "Юрлицо")],
        ),
        Variant(
            "509958", "PRO32 Endpoint Security Advanced миграция 1 год  и 21 пользователь",
            "https://store.softline.ru/pro32/pro32-psa-sn-1-21-509958/",
            price=35280, available=True,
            params=[parameter("Пользователь", "Юрлицо"), parameter("К-во узлов", "21")],
        ),
    ])
    card = search("PRO32 Endpoint Security Advanced для 21 пользователя", [product])["results"][0]
    assert card["selected_sku"] == "509958"
    assert card["constraint_status"] == {"users": "match"}
    assert card["price"] == 35280
    assert [v["sku"] for v in card["variants"]] == ["509958", "509942"]


def test_synthetic_multiple_upper_bounds_and_description_cannot_hide_conflict():
    product = Product("synthetic:ledger", "Synthetic Ledger", variants=[Variant(
        "synthetic", "Synthetic Ledger", "https://example.test/ledger",
        params=[parameter("К-во пользователей до", "7"),
                parameter("К-во пользователей до", "17"), parameter("Пользователь", "Юрлицо")],
        description="К-во пользователей от 10 до 17",
    )])
    for number in (7, 11, 17):
        card = search(f"Synthetic Ledger для {number} пользователей", [product])["results"][0]
        assert card["constraint_status"] == {"users": "conflict"}


def test_synthetic_repeated_agreeing_seats_and_customer_types_remain_match():
    card = synthetic_card(
        "Synthetic Ledger на 13 пользователей", [parameter("Users", "13"),
            parameter("Users", "13"), parameter("Пользователь", "Юрлицо"),
            parameter("Пользователь", "Физлицо")], "для 13 пользователей",
    )
    assert card["constraint_status"] == {"users": "match"}


@pytest.mark.parametrize("field", ["Срок действия", "Users"])
def test_synthetic_empty_parameter_preserves_explicit_title_evidence(field):
    card = synthetic_card(
        "Synthetic Ledger на 13 пользователей на 12 месяцев", [parameter(field, "")],
        "для 13 пользователей на 12 месяцев",
    )
    assert card["constraint_status"] == {"users": "match", "duration_months": "match"}


@pytest.mark.parametrize("value", [".13", ",13", "0.13", "-13", "1/13"])
def test_synthetic_noninteger_seat_metadata_cannot_certify_integer_suffix(value):
    card = synthetic_card(
        "Synthetic Ledger", [parameter("Users", value)], "для 13 пользователей"
    )
    assert card["constraint_status"] == {"users": "unknown"}


@pytest.mark.parametrize(
    "field,value,unit",
    [("Users", "7 users", None), ("Users", "7 user", None),
     ("К-во пользователей до", "7 пользователей", None),
     ("Количество пользователей", "7 пользователя", None),
     ("Users", "7", "users")],
)
@pytest.mark.parametrize("with_correct_variant", [True, False])
def test_synthetic_numeric_seat_units_retain_conflict_and_variant_selection(
    field, value, unit, with_correct_variant
):
    bad = Variant(
        "bad", "Synthetic Ledger на 13 пользователей", "https://example.test/bad",
        price=1, available=True, params=[parameter(field, value, unit)],
    )
    correct = Variant(
        "correct", "Synthetic Ledger на 13 пользователей", "https://example.test/correct",
        price=100,
    )
    product = Product("synthetic:ledger", "Synthetic Ledger", variants=[bad])
    if with_correct_variant:
        product.variants.append(correct)
    card = search("Synthetic Ledger для 13 пользователей", [product])["results"][0]
    assert card["selected_sku"] == ("correct" if with_correct_variant else "bad")
    assert card["constraint_status"] == {"users": "match" if with_correct_variant else "conflict"}
    assert card["price"] == (100 if with_correct_variant else 1)
    if not with_correct_variant:
        assert "users (conflict)" in card["explanation"]


@pytest.mark.parametrize(
    "value", ["13 users", "13 USER", "13users", "13 пользователь", "13 пользователя",
              "13 пользователей", "13 человек", "13 человека", "13 users."],
)
def test_synthetic_explicit_seat_unit_suffix_proves_capacity_without_title_count(value):
    card = synthetic_card("Synthetic Ledger", [parameter("Users", value)], "для 13 пользователей")
    assert card["constraint_status"] == {"users": "match"}
    card = synthetic_card("Synthetic Ledger", [parameter("Users", value)], "для 17 пользователей")
    assert card["constraint_status"] == {"users": "conflict"}


@pytest.mark.parametrize("value", ["7-17 users", "от 7 до 17 пользователей", "7–17 человек"])
@pytest.mark.parametrize("requested,status", [(6, "conflict"), (13, "match"), (18, "conflict")])
def test_synthetic_seat_unit_range_preserves_both_bounds(value, requested, status):
    card = synthetic_card(
        "Synthetic Ledger", [parameter("Users", value)], f"для {requested} пользователей"
    )
    assert card["constraint_status"] == {"users": status}


def test_synthetic_seat_suffix_preserves_upper_bound_semantics():
    card = synthetic_card(
        "Synthetic Ledger", [parameter("К-во пользователей до", "17 пользователей")],
        "для 13 пользователей",
    )
    assert card["constraint_status"] == {"users": "match"}


def test_synthetic_repeated_unit_seat_parameters_cannot_hide_contradictions():
    params = [parameter("Users", "7 users"), parameter("Users", "13 users"),
              parameter("Пользователь", "Юрлицо")]
    for ordered in (params, params[::-1]):
        card = synthetic_card(
            "Synthetic Ledger на 13 пользователей", ordered, "для 13 пользователей"
        )
        assert card["constraint_status"] == {"users": "conflict"}


@pytest.mark.parametrize(
    "value", [".13 users", "0,13 пользователей", "1/13users", "13 usergroup", "13 devices",
              "Юрлицо 13", "13 users plus 7 users"],
)
def test_synthetic_seat_suffix_parser_does_not_accept_unbounded_numeric_fragments(value):
    card = synthetic_card("Synthetic Ledger", [parameter("Users", value)], "для 13 пользователей")
    assert card["constraint_status"] == {"users": "unknown"}
