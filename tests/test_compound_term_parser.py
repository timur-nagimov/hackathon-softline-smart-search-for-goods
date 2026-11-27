"""Synthetic public-helper checks; offsets/arithmetic are independent of its lexer."""

from fractions import Fraction

import pytest

from search.compound_terms import parse_compound_duration


def expected(text, terms, months):
    return {
        "duration_months": months,
        "spans": [[text.index(term), text.index(term) + len(term)] for term in terms],
        "ambiguous": months is None,
    }


@pytest.mark.parametrize(("term", "months"), [
    ("на1год и6месяцев", 18),
    ("на1год6месяцев", 18),
    ("6months+1year", 18),
    ("2years+6months", 30),
    ("на 2 годах и 7 месяцах", 31),
    ("for 9 months and 3 years", 45),
    ("НА 1 ГОДУ И 8 МЕСЯЦЕВ", 20),
    ("на 0,25 года и 3 месяца", 6),
    ("на 1.5 years and 2 months", 20),
    ("6 мес. и 1 год", 18),
    ("1 year & 6 months", 18),
])
@pytest.mark.parametrize("prefix", ["Lumen CSP5.0 2024 9 users ", "Люмен ёж 🔎 "])
def test_a1_exact_original_offsets_and_unrelated_numbers(term, months, prefix):
    text = prefix + term + " для 11 устройств v03.009.07"
    original = text[:]
    assert parse_compound_duration(text) == expected(text, [term], months)
    assert text == original


@pytest.mark.parametrize(("years", "months"), [
    ("0.25", "4"), ("1,25", "7"), ("2.75", "10"), ("3", "0.0"),
])
@pytest.mark.parametrize("reverse", [False, True])
def test_a1_independent_arithmetic_oracle(years, months, reverse):
    total = Fraction(years.replace(",", ".")) * 12 + Fraction(months)
    assert total.denominator == 1
    parts = [f"{years} years", f"{months} months"]
    if reverse:
        parts.reverse()
    term = " and ".join(parts)
    text = f"Synthetic release 2025 {term} CSP5.0"
    assert parse_compound_duration(text) == expected(text, [term], int(total))


@pytest.mark.parametrize("term", [
    "на 1 год или 6 месяцев", "1year or6months", "1 year / 6 months",
    "от 1 года до 6 месяцев", "from 1 year to 6 months",
    "1-2 года и 6 месяцев", "1–2 года и 6 месяцев", "1 year - 6 months",
    "-1 год и 6 месяцев", "+1 year and 6 months", "1 год и -6 месяцев",
    "1 год и +6 месяцев", "1.5e-1 5 года и 6 месяцев",
    "1.5e - - 1 года и 6 месяцев", "1.5ee--1 года и 6 месяцев",
    "1 year and 6e+ 2 3 months", "1/2 года и 6 месяцев",
    ".5 года и 6 месяцев", "1..5 года и 6 месяцев",
    "1 . 5 года и 6 месяцев", "1 год и 0.5 месяца",
    "0.1 года и 0.8 месяца", "1 год и месяцев", "год и 6 месяцев",
    "1 год и 6 месяцев и 2 года", "1 год и 6 месяцев или 9 месяцев",
    "0 years and 0 months",
    "between 1 year and 6 months", "между 1 годом и 6 месяцами",
    "1 year through 6 months", "1 год по 6 месяцев",
    "1~2 years and 6 months", "½ года и 6 месяцев", "e1 years and 6 months",
    "1 year and or 6 months", "1 год и+месяцев", "1 год и и 6 месяцев",
])
def test_a2_rejected_regions_are_complete_bounded_and_unchanged(term):
    text = f"Quartz CSP5.0 2024 12 users {term} для 17 устройств"
    original = text[:]
    assert parse_compound_duration(text) == expected(text, [term], None)
    assert text == original


@pytest.mark.parametrize("text", [
    "", "Lumen CSP5.0 2024 9 users", "на 18 месяцев", "на 1,5 года",
    "-1.5e-1 5 years", "yearbook 1 and monthly 6", "year and month",
    "1 год продукт 6 месяцев", "1year edition 6months", "1 год для 6 пользователей",
])
def test_a2_single_and_nonterm_strings_defer_to_existing_parser(text):
    assert parse_compound_duration(text) is None


def test_a2_separate_conflicting_compounds_have_separate_spans():
    terms = ["1 year and 6 months", "2 years and 6 months"]
    text = f"Quartz {terms[0]}; CSP5.0 2024 12 users; {terms[1]}"
    assert parse_compound_duration(text) == expected(text, terms, None)


def test_a1_return_values_are_independent():
    first = parse_compound_duration("1 year 6 months")
    first["spans"][0][0] = 999
    assert parse_compound_duration("1 year 6 months")["spans"] == [[0, 15]]


def test_a1_offsets_survive_case_mapping_and_unicode_spaces():
    # Casefold/NFKC change lengths in this prefix; the helper must not use them.
    prefix = "İß ﬃ CSP5.0 2024 9 users "
    term = "на\u00a01\u202fгод\tи\n6 месяцев"
    text = prefix + term + " 17 devices"
    assert parse_compound_duration(text) == expected(text, [term], 18)


@pytest.mark.parametrize("value", ["9" * 5000, "1e- " + "9 " * 5000])
def test_a2_long_unsupported_numeric_regions_are_rejected_whole(value):
    term = f"{value}years and 6 months"
    text = f"Quartz CSP5.0 {term} 9 users"
    assert parse_compound_duration(text) == expected(text, [term], None)


@pytest.mark.parametrize("term", [
    "на 1 2 года и 6 месяцев",
    "from 2 to 3 years and 7 months",
    "от 2 до 3 лет и 7 месяцев",
    "for 4 5 6 years and 8 months",
    "на\u00a02\u202f3 года и 4 месяца",
    "between 2 and 3 years and 7 months",
    "между 2 и 3 годами и 7 месяцами",
    "на 1 год и 2 3 месяца",
    "for 2 to 3 months and 1 year",
    "2 to 3 years and 7 months",
])
@pytest.mark.parametrize("prefix", [
    "", "Nova CSP5.0 2024 13 users ", "Nova CSP 5.0 2024 ",
])
def test_a2_local_numeric_chains_never_extract_a_suffix(term, prefix):
    text = prefix + term + " для 17 устройств v03.009.07"
    original = text[:]
    assert parse_compound_duration(text) == expected(text, [term], None)
    assert text == original


@pytest.mark.parametrize("prefix", [
    "Nova CSP 5.0 2024 ", "Nova CSP5.0 2024 13 users ",
    "İß ﬃ CSP5.0 2024 ",
])
@pytest.mark.parametrize("term", ["на 2 года и 3 месяца", "2years+3months"])
def test_a1_local_chain_detection_preserves_outside_version_and_year(prefix, term):
    text = prefix + term + " для 17 устройств"
    assert parse_compound_duration(text) == expected(text, [term], 27)
