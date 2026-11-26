"""Synthetic source evidence through the helper's public entry point."""

from copy import deepcopy
from itertools import permutations

import pytest

from search.release_evidence import release_status


@pytest.mark.parametrize("kind,requested", [("version", "5.0"), ("year", 2024)])
@pytest.mark.parametrize(
    "template",
    [
        "not{n}", "не{n}", "NOT {n}", "не {n}", "unsupported {n}",
        "excluded{n}", "release {n} is not supported", "{n} excluded",
        "версия {n} не поддерживается", "исключена версия {n}",
        "кроме{n}", "без {n}", "не является версией {n}",
        "{n} isn't supported", "{n} is unavailable, not supported",
        "{n} can't be used", "{n} aren’t included", "недоступна версия {n}",
    ],
)
def test_a1_explicit_negative_release_never_confirms_even_with_positive_title(
    kind, requested, template
):
    field = template.format(n=requested)
    for title in ("", f"Synthetic Orbit {requested}"):
        assert release_status(requested, kind=kind, fields=[field], identity_title=title) == (
            "conflict"
        )


@pytest.mark.parametrize(
    "kind,requested,field",
    [
        ("version", "5.0", "5.0"),
        ("version", "5.0", "Version: 5.0"),
        ("version", "5.0", "ВЕРСИЯ = 5.0"),
        ("version", "5.0", "release 5.0 supported"),
        ("version", "5.0", "поддерживается версия 5.0"),
        ("version", "5.0", "5.0, 5.0"),
        ("year", 2024, "2024"),
        ("year", "2024", "Год: 2024"),
        ("year", 2024, "version 2024"),
        ("year", 2024, "2024 год"),
    ],
)
def test_a1_genuine_positive_controls(kind, requested, field):
    assert release_status(requested, kind=kind, fields=[field]) == "match"


@pytest.mark.parametrize("major_release", ["5", "5.0", "5.2", "5.20", "5.2.7"])
def test_a2_major_request_accepts_only_one_release_of_requested_major(major_release):
    assert release_status("5", kind="version", fields=[major_release]) == "match"
    assert release_status("15", kind="version", fields=[major_release]) == "conflict"


@pytest.mark.parametrize("other", ["5", "5.00", "5.20", "5.0.1", "15.0", "4.0"])
def test_a2_dotted_request_is_exact(other):
    assert release_status("5.0", kind="version", fields=[other]) == "conflict"


@pytest.mark.parametrize("other", ["2023", "2025"])
def test_a2_year_is_exact_and_not_taken_from_dotted_version(other):
    assert release_status(2024, kind="year", fields=[other]) == "conflict"
    assert release_status(2024, kind="year", fields=["2024.1"]) == "unknown"


@pytest.mark.parametrize("kind,requested,other", [("version", "5.0", "4.0"),
                                               ("version", "5", "5.2"),
                                               ("year", 2024, "2023")])
def test_a2_repeated_contradictions_preserve_order_and_input(kind, requested, other):
    matching = "5.0" if kind == "version" else "2024"
    fields = [matching, other, f"not {matching}"]
    for ordered in permutations(fields):
        original = list(ordered)
        before = deepcopy(original)
        assert release_status(requested, kind=kind, fields=original) == "conflict"
        assert original == before


@pytest.mark.parametrize("fields,title,status", [
    (["5.0", "5.0"], "Synthetic Orbit 5.0", "match"),
    (["4.0"], "Synthetic Orbit 5.0", "conflict"),
    (["5.0"], "Synthetic Orbit 4.0", "conflict"),
    (["not5.0"], "Synthetic Orbit 5.0", "conflict"),
    (["5.0"], "Synthetic Orbit not5.0", "conflict"),
    (["5.0"], "Synthetic Orbit 5.0; unsupported 5.0", "conflict"),
    (["not4.0", "5.0"], "", "match"),
    (["not4.0"], "", "unknown"),
    (["not specified"], "Synthetic Orbit 5.0", "match"),
    (["не определено", "N/A", ""], "Synthetic Orbit 5.0", "match"),
    ([], "Synthetic Orbit 5.0", "match"),
    ([], "Synthetic Orbit версия: 5", "conflict"),
    ([], "Synthetic Orbit 5 устройств", "unknown"),
    ([], "Synthetic Orbit 5 лет", "unknown"),
    ([], "Synthetic Orbit 15.0", "conflict"),
    ([], "Synthetic Orbit 5.0; Synthetic Orbit 5.2", "conflict"),
])
def test_a2_title_and_repeated_field_controls(fields, title, status):
    before = deepcopy(fields)
    assert release_status("5.0", kind="version", fields=fields, identity_title=title) == status
    assert fields == before


@pytest.mark.parametrize("field", [
    "", "unknown", "не указано", "N/A", "future release", "garbage 5.0 garbage",
    "maybe 5.0", "5.0?", "возможно 5.0", ">=5.0", "5.x", "-5.0", ".5.0",
    "5,0", "5.0beta", "prefix5.0", "5.0e1", "5.0.0.0x", "5.0-6.0", "５.０",
    5, 5.0, True, None, {"version": "5.0"}, ["5.0"],
])
def test_a2_unknown_garbage_and_nonstrings_do_not_become_positive(field):
    assert release_status("5.0", kind="version", fields=[field]) == "unknown"


@pytest.mark.parametrize("field", ["maybe 5.0", "garbage 5.0", "-5.0", 5.0, None])
def test_a2_malformed_numeric_field_is_not_rescued_by_title(field):
    assert release_status(
        "5.0", kind="version", fields=[field], identity_title="Synthetic Orbit 5.0"
    ) == "unknown"


@pytest.mark.parametrize("field", ["not 5.0 / 5.2", "5.0, not 5.0", "не 4.0, 5.0"])
def test_a2_negative_clause_lists_cannot_certify_release(field):
    assert release_status("5.0", kind="version", fields=[field]) == "conflict"


def test_a2_separated_negative_other_release_allows_explicit_positive():
    for field in ("not 4.0; version 5.0", "не 4.0, но версия 5.0"):
        assert release_status("5.0", kind="version", fields=[field]) == "match"


@pytest.mark.parametrize("requested", [5, 5.0, True, None, "5.x", " 5.0", "5.0?", "５.０"])
def test_a2_invalid_requested_versions_are_unknown(requested):
    assert release_status(requested, kind="version", fields=["5.0"]) == "unknown"


@pytest.mark.parametrize("requested", [2024.0, True, None, "2024.0", "24", "2024?"])
def test_a2_invalid_requested_years_are_unknown(requested):
    assert release_status(requested, kind="year", fields=["2024"]) == "unknown"


@pytest.mark.parametrize("fields", ["5.0", b"5.0", None, 5.0, {"version": "5.0"}])
def test_a2_invalid_fields_container_is_unknown(fields):
    assert release_status("5.0", kind="version", fields=fields) == "unknown"


def test_a2_major_title_polarity_and_year_fallback():
    assert release_status("5", kind="version", fields=["5"],
                          identity_title="Synthetic Orbit version not5") == "conflict"
    assert release_status(2024, kind="year", fields=["не указано"],
                          identity_title="Synthetic Orbit 2024") == "match"
    assert release_status(2024, kind="year", fields=["not2024"],
                          identity_title="Synthetic Orbit 2024") == "conflict"


def test_a2_invalid_kind_is_an_explicit_programming_error():
    with pytest.raises(ValueError, match="kind"):
        release_status("5.0", kind="platform", fields=["5.0"])


def test_a2_tuple_evidence_and_uncertain_or_invalid_titles():
    assert release_status("5.0", kind="version", fields=("5.0", "5.0")) == "match"
    for title in (None, 5.0, "Synthetic Orbit maybe 5.0", "Synthetic Orbit 5.0?"):
        assert release_status("5.0", kind="version", fields=["5.0"],
                              identity_title=title) == "unknown"
    assert release_status(2024, kind="year", fields=["2024"],
                          identity_title="Synthetic Orbit 2023") == "conflict"


@pytest.mark.parametrize("kind,requested,fields", [
    ("version", "5", ["5.0", "5.2"]),
    ("version", "5.0", ["5.0", "4.0"]),
    ("year", 2024, ["2024", "2023"]),
])
def test_a2_distinct_positive_fields_alone_are_contradictory(kind, requested, fields):
    for ordered in (fields, list(reversed(fields))):
        before = deepcopy(ordered)
        assert release_status(requested, kind=kind, fields=ordered) == "conflict"
        assert ordered == before


def test_a2_large_numeric_input_does_not_raise_or_forge_a_major_match():
    oversized = "9" * 5000
    assert release_status("5", kind="version", fields=[oversized]) == "conflict"
    assert release_status(oversized, kind="version", fields=["5.0"]) == "conflict"
    assert release_status(10 ** 5000, kind="year", fields=["2024"]) == "unknown"
    assert release_status("005", kind="version", fields=["5.0"]) == "match"
