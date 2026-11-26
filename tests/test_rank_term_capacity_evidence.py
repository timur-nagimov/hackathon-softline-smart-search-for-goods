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
     ("1.0 month", 1), ("12monthly", 12), ("7yearsabc", 84), ("item12months", 12)],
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
