"""Synthetic selected-SKU metadata; no catalogue or query labels are modified."""

from itertools import permutations

import pytest

from search.edition_evidence import edition_status


@pytest.mark.parametrize("label", ["Special Edition", "Common Edition", "Nebula Edition",
                                   "Northern Lights Edition", "редакция Северная"])
def test_unambiguous_generic_positive_labels(label):
    assert edition_status(label, [label]) == "match"
    assert edition_status(label.upper(), [f"  {label.lower()}  "]) == "match"
    assert edition_status(label, [], f"Synthetic Product {label}") == "match"


@pytest.mark.parametrize("source", [
    "not Special Edition", "не Special Edition", "Special Edition excluded",
    "unsupported Special Edition", "Special Edition не поддерживается",
    "исключая Special Edition", "Special Edition исключена", "without Special Edition",
    "not supported for Special Edition", "Special Edition: unsupported",
    "Special Edition (unsupported)", "Special Edition, excluded",
    "Special Edition [не поддерживается]", "unsupported: Special Edition",
])
def test_explicit_exclusions_never_confirm_requested_edition(source):
    assert edition_status("Special Edition", [source]) in {"conflict", "unknown"}
    assert edition_status("Special Edition", [source], "Product Special Edition") != "match"
    assert edition_status("Special Edition", [], f"Product {source}") != "match"


@pytest.mark.parametrize("source", [
    "not only Special Edition", "не только Special Edition",
    "not only Special Edition but also Common Edition",
    '"Special Edition"', "«Special Edition»", "'not' Special Edition",
    "Special Edition / Common Edition", "Common Edition -> Special Edition",
    "upgrade to Special Edition", "переход на Special Edition",
    "Special Edition; not Special Edition", "Special Edition; Common Edition",
])
def test_ambiguous_quotes_transitions_and_mixed_clauses_are_unknown(source):
    assert edition_status("Special Edition", [source]) == "unknown"


@pytest.mark.parametrize("fields", [
    ["Special Edition", "not Special Edition"],
    ["Special Edition", "Common Edition"],
    ["Special Edition", "unknown"],
    ["Special Edition", "не только Special Edition"],
])
def test_repeated_fields_preserve_order_and_values(fields):
    original_fields = fields.copy()
    for ordered in permutations(fields):
        values = list(ordered)
        original = values.copy()
        assert edition_status("Special Edition", values, "Product Special Edition") == "unknown"
        assert values == original
        assert edition_status("Special Edition", values, "Product Special Edition") == "unknown"
    assert fields == original_fields


def test_repetitions_and_negative_other_edition_do_not_invent_conflicts():
    assert edition_status("Special Edition", ["Special Edition"] * 2) == "match"
    assert edition_status("Special Edition", ["Common Edition"]) == "conflict"
    assert edition_status("Special Edition", ["Special Edition; not Common Edition"]) == "match"
    assert edition_status("Special Edition", ["not Common Edition"]) == "unknown"


@pytest.mark.parametrize("title", [
    "Product Common Edition", "Product not Special Edition", 'Product "Special Edition"',
    "Product Special Edition; Common Edition",
])
def test_title_contradictions_veto_positive_fields(title):
    assert edition_status("Special Edition", ["Special Edition"], title) == "unknown"


@pytest.mark.parametrize("fields", [[], [""], [" ", "\n"]])
def test_only_absent_or_blank_fields_allow_title_fallback(fields):
    assert edition_status("Special Edition", fields, "Product Special Edition") == "match"
    assert edition_status("Special Edition", fields) == "unknown"


@pytest.mark.parametrize("source", ["unknown", "не указана", "SE", "—", "N/A"])
def test_opaque_explicit_fields_cannot_be_repaired_by_title(source):
    assert edition_status("Special Edition", [source], "Product Special Edition") == "unknown"


def test_word_boundaries_and_independent_clauses():
    assert edition_status("Special Edition", ["notebook Special Edition"]) == "match"
    assert edition_status("Special Edition", ["неоновая Special Edition"]) == "match"
    assert edition_status("Special Edition", ["not supported; Special Edition"]) == "match"
    assert edition_status("Special Edition", ["Special EditionPlus"]) == "unknown"
    assert edition_status("", ["Special Edition"]) == "unknown"
