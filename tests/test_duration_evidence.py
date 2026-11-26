"""Synthetic selected-source assertions; these are not catalogue observations."""

from copy import deepcopy
from itertools import permutations

import pytest

from search.duration_evidence import duration_status


@pytest.mark.parametrize(
    "value",
    [
        "не12месяцев", "not12months", "не 12 месяцев", "NOT 12 MONTHS",
        "кроме 12 месяцев", "исключая 12 месяцев", "без 12 месяцев",
        "не поддерживается 12 месяцев", "не включает срок 12 месяцев",
        "excluding 12 months", "unsupported 12 months", "without 12 months",
        "not for 12 months", "12 месяцев не поддерживается",
        "12 months not supported", "12 months excluded", "12 months unsupported",
        "не1год", "not1year",
    ],
)
def test_a1_explicit_exclusion_is_never_positive_evidence(value):
    assert duration_status(12, [value]) == "conflict"
    assert duration_status(12, ["12 months", value]) == "conflict"
    assert duration_status(12, [value, "12 months"]) == "conflict"
    assert duration_status(12, ["12 months"], f"Synthetic Ledger {value}") == "conflict"


@pytest.mark.parametrize(
    "value,months",
    [
        ("12 месяцев", 12), ("12months", 12), ("12 мес.", 12), ("1 год", 12),
        ("18 месяцев", 18), ("18 MONTHS", 18), ("24 мес", 24), ("2 года", 24),
        ("2years", 24), ("3 лет", 36), ("7 months", 7), ("31 месяц", 31),
    ],
)
def test_a1_integer_controls_and_title_fallback(value, months):
    assert duration_status(months, [value]) == "match"
    assert duration_status(months + 1, [value]) == "conflict"
    assert duration_status(months, [], f"Synthetic Ledger на {value}") == "match"
    assert duration_status(months, ["", " \t"], f"Synthetic Ledger {value}") == "match"


@pytest.mark.parametrize(
    "value",
    [
        "0.9856 мес.", "0,75 months", ".75 months", ",75 мес.", "1.0 month",
        "1.5 years", "12monthly", "7yearsabc", "item12months", "-12months",
        "–12months", "1/12months", "12", "12 GB", "неизвестно12месяцев",
        "unknown12months", "не определено", "неизвестно 12 месяцев",
        "unknown 12 months", "0 months",
    ],
)
def test_a2_unknown_fractional_or_malformed_source_cannot_prove_integer_period(value):
    assert duration_status(12, [value]) == "unknown"
    assert duration_status(12, [], f"Synthetic Ledger {value}") == "unknown"


@pytest.mark.parametrize(
    "values,status",
    [
        (["12 months", "12 months"], "match"),
        (["12 months", "1 year"], "match"),
        (["12 months", "24 months"], "conflict"),
        (["12 months", "perpetual"], "conflict"),
        (["12 months", "0.0012 мес."], "unknown"),
        (["12 months", "not12months"], "conflict"),
        (["12 months", "not24months"], "match"),
        (["not24months"], "unknown"),
        (["12 months", "не определено"], "match"),
        (["unknown12months"], "unknown"),
    ],
)
def test_a2_repeated_fields_are_independent_and_preserve_order_and_contents(values, status):
    for ordered in permutations(values):
        fields = list(ordered)
        original = deepcopy(fields)
        assert duration_status(12, fields) == status
        assert fields == original


@pytest.mark.parametrize("value", ["бессрочная", "perpetual", "PERPETUAL licence"])
def test_a2_positive_perpetual_is_a_finite_term_conflict(value):
    assert duration_status(12, [value]) == "conflict"
    assert duration_status(12, ["12 months"], f"Synthetic Ledger {value}") == "conflict"


@pytest.mark.parametrize(
    "value",
    ["не бессрочная", "небессрочная", "not perpetual", "notperpetual",
     "perpetual not supported", "кроме бессрочной"],
)
def test_a2_negative_perpetual_never_establishes_a_finite_term(value):
    assert duration_status(12, [value]) == "unknown"
    assert duration_status(12, [value, "12 months"]) == "unknown"
    assert duration_status(12, ["12 months"], f"Synthetic Ledger {value}") == "unknown"


@pytest.mark.parametrize(
    "value",
    ["не менее 12 месяцев", "не более 12 месяцев", "до 12 месяцев", "от 12 месяцев",
     "at least 12 months", "up to 12 months", "not less than 12 months",
     "not more than 12 months", "минимум 12 месяцев"],
)
def test_a2_quantifiers_are_not_exact_terms_or_direct_exclusions(value):
    assert duration_status(12, [value]) == "unknown"
    assert duration_status(12, ["12 months", value]) == "unknown"


@pytest.mark.parametrize(
    "value",
    ["1 год 6 месяцев", "1год+6месяцев", "12+6 months", "12 months +6 months",
     "12 months or 24 months", "12 months plus 12 months", "12/24months",
     "12 months and 6 months", "12 months; 12 months", "12 or 24 months",
     "12 или 24 месяца", "12 до 24 месяцев"],
)
@pytest.mark.parametrize("requested", [12, 18, 24])
def test_a2_compound_source_terms_are_not_summed_or_matched_by_a_component(value, requested):
    assert duration_status(requested, [value]) == "unknown"


def test_a2_title_cannot_override_field_evidence():
    assert duration_status(12, ["не определено"], "Synthetic Ledger 12 months") == "unknown"
    assert duration_status(12, ["24 months"], "Synthetic Ledger 12 months") == "conflict"
    assert duration_status(12, ["12 months"], "Synthetic Ledger 24 months") == "conflict"
    assert duration_status(12, [], "Synthetic Ledger not12months") == "conflict"


def test_a2_negation_in_an_unrelated_clause_does_not_negate_an_exact_term():
    assert duration_status(12, ["12 months; Windows not supported"]) == "match"
    assert duration_status(12, ["не для Windows; 12 месяцев"]) == "match"


@pytest.mark.parametrize("requested", [0, -12, True, 12.0, "12", None])
def test_a2_invalid_requested_months_are_unknown(requested):
    assert duration_status(requested, ["12 months"]) == "unknown"
