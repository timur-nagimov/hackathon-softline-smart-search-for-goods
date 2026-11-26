"""Synthetic source evidence; no catalogue or query-specific exceptions."""

from copy import deepcopy
from itertools import permutations

import pytest

from search.capacity_evidence import capacity_status


def param(value, *, kind="users", unit=None, name=None):
    return {"name": name or kind, "value": value, "unit": unit}


@pytest.mark.parametrize("kind,noun,count", [
    ("users", "пользователей", 10), ("users", "users", 10),
    ("devices", "устройств", 5), ("devices", "devices", 5),
])
@pytest.mark.parametrize("template", [
    "не {count} {noun}", "не{count}{noun}", "not {count} {noun}", "not{count}{noun}",
    "Не поддерживает {count} {noun}", "Unsupported: {count} {noun}",
    "{count} {noun} not supported", "{count} {noun} исключены",
    "except {count} {noun}", "{count} {noun} — excluded",
])
@pytest.mark.parametrize("source", ["title", "description"])
def test_a1_explicit_excluded_source_counts(kind, noun, count, template, source):
    fields = {source: template.format(count=count, noun=noun)}
    assert capacity_status(count, kind=kind, **fields) == "conflict"
    assert capacity_status(count + 1, kind=kind, **fields) == "unknown"


@pytest.mark.parametrize("kind,noun", [("users", "пользователей"), ("devices", "devices")])
@pytest.mark.parametrize("template", [
    "Не поддерживает {noun}: от 7 до 17", "Unsupported {noun}: от 7 до 17",
    "{noun}: от 7 до 17 не поддерживаются", "not 7–17 {noun}",
    "7–17 {noun} excluded",
])
@pytest.mark.parametrize("requested", [7, 13, 17])
def test_a1_unsupported_ranges_conflict_at_each_included_point(kind, noun, template, requested):
    fields = {"description": template.format(noun=noun)}
    assert capacity_status(requested, kind=kind, **fields) == "conflict"
    assert capacity_status(19, kind=kind, **fields) == "unknown"


@pytest.mark.parametrize("kind,noun", [("users", "users"), ("devices", "устройств")])
@pytest.mark.parametrize("source", ["params", "title", "description"])
@pytest.mark.parametrize("requested,expected", [(6, "conflict"), (13, "match"), (18, "conflict")])
def test_a1_positive_ranges_preserve_raw_endpoints(kind, noun, source, requested, expected):
    fields = {"params": [param("от 7 до 17", kind=kind, unit=noun)]} if source == "params" else {
        source: f"7–17 {noun}" if source == "title" else f"Количество {noun}: от 7 до 17",
    }
    assert capacity_status(requested, kind=kind, **fields) == expected


@pytest.mark.parametrize("kind", ["users", "devices"])
@pytest.mark.parametrize("values,requested,expected", [
    (["5", "50"], 20, "conflict"), (["5", "50"], 5, "conflict"),
    (["5-50"], 20, "match"), (["7–31", "19"], 19, "match"),
    (["7–31", "19"], 20, "conflict"), (["7–31", "19–41"], 20, "match"),
    (["7–17", "19–31"], 19, "conflict"), (["19", "19"], 19, "match"),
    (["19 шт.", "19"], 19, "match"), (["до 31"], 13, "match"),
    (["от 7 до 31"], 32, "conflict"), (["от 7 до 31"], 6, "conflict"),
])
def test_a2_independent_assertions_intersect_in_any_order(kind, values, requested, expected):
    for ordered in permutations(values):
        assert capacity_status(requested, kind=kind, params=[
            param(value, kind=kind) for value in ordered
        ]) == expected


@pytest.mark.parametrize("kind", ["users", "devices"])
@pytest.mark.parametrize("source", ["params", "title", "description"])
def test_a2_positive_range_cannot_hide_negative_point(kind, source):
    kwargs = {"params": [param("7–31", kind=kind)]}
    if source == "params":
        kwargs["params"].append(param("not 13", kind=kind))
    else:
        kwargs[source] = f"not 13 {kind}"
    assert capacity_status(13, kind=kind, **kwargs) == "conflict"
    assert capacity_status(19, kind=kind, **kwargs) == "match"


@pytest.mark.parametrize("source", ["title", "description"])
@pytest.mark.parametrize("value", [
    "not only 13 users", "не только 13 пользователей", "не только13пользователей",
])
def test_a2_not_only_is_not_an_exclusion(source, value):
    assert capacity_status(13, kind="users", **{source: value}) == "match"


@pytest.mark.parametrize("value", [
    "неизвестно13пользователей", "notknown13users", "неподтверждено13пользователей",
    "maybe 13 users", "unknown 13 users", "not not 13 users", "not 13 users?",
    "неясно 13 пользователей", "not .13users", "not 0.13users", "not 1/13users",
])
def test_a2_ambiguous_negative_syntax_never_confirms_a_matching_parameter(value):
    assert capacity_status(13, kind="users", title=value) == "unknown"
    assert capacity_status(13, kind="users", title=value, params=[param("13")]) == "unknown"


@pytest.mark.parametrize("kind", ["users", "devices"])
@pytest.mark.parametrize("value", [".19", ",19", "0.19", "0,19", "-19", "1/19", "+19"])
def test_a2_invalid_raw_count_boundaries_are_unknown(kind, value):
    assert capacity_status(19, kind=kind, params=[param(value, kind=kind)]) == "unknown"
    assert capacity_status(19, kind=kind, title=f"{value} {kind}") == "unknown"
    assert capacity_status(19, kind=kind, description=f"{kind}: от {value} до 31") == "unknown"


@pytest.mark.parametrize("kind", ["users", "devices"])
@pytest.mark.parametrize("value,unit", [
    ("19", "GB"), ("19", "years"), ("19 plus 7", None), ("0", None),
    ("не ограничено", None), ("", None), ("19", "mystery"),
])
def test_a2_unknown_units_and_forms_do_not_establish_capacity(kind, value, unit):
    assert capacity_status(19, kind=kind, params=[param(value, kind=kind, unit=unit)]) == "unknown"


@pytest.mark.parametrize("kind,other", [("users", "devices"), ("devices", "users")])
def test_a2_wrong_dimension_cannot_prove_or_exclude_count(kind, other):
    assert capacity_status(13, kind=kind, title=f"not 13 {other}", params=[
        param("13", kind=kind, unit=other), param("13", kind=other),
    ]) == "unknown"
    assert capacity_status(13, kind=kind, title=f"not 13 {other}; 13 {kind}") == "match"


@pytest.mark.parametrize("kind,noun", [("users", "пользователей"), ("devices", "устройств")])
@pytest.mark.parametrize("separator", [" ", ": ", " — ", "–", "-", "; ", " = ", "_", "\n:\t"])
def test_a2_punctuated_ranges_and_title_contradictions_remain_independent(kind, noun, separator):
    description = f"Количество {noun}{separator}от 7 до 17"
    assert capacity_status(13, kind=kind, description=description) == "match"
    assert capacity_status(19, kind=kind, title=f"19 {noun}", description=description) == "conflict"


def test_a2_sources_and_ordered_repeated_parameters_are_not_mutated():
    params = [param("7–31"), param("19"), param("not 13"), param("Юрлицо", name="Пользователь")]
    fields = {"params": params, "title": "Synthetic 19 users", "description": "users: от 7 до 31"}
    original = deepcopy(fields)
    for ordered in permutations(params):
        assert capacity_status(19, kind="users", **{**fields, "params": ordered}) == "match"
        assert capacity_status(13, kind="users", **{**fields, "params": ordered}) == "conflict"
    assert fields == original


def test_a2_upper_field_and_combined_licence_remain_supported():
    assert capacity_status(13, kind="users", params=[param("31", name="К-во пользователей до")
                                                  ]) == "match"
    title = "13 ПК, мобильных устройств, пользователей"
    # Raw punctuation is retained, while the combined catalogue phrase is understood.
    assert capacity_status(13, kind="users", title=title) == "match"
    assert capacity_status(13, kind="devices", title=title) == "match"


@pytest.mark.parametrize("requested", [None, True, 0, -1, 1.5, "13"])
def test_a2_invalid_requests_do_not_claim_suitability(requested):
    assert capacity_status(requested, kind="users", title="13 users") == "unknown"


def test_a2_dimension_is_explicit():
    with pytest.raises(ValueError, match="kind"):
        capacity_status(13, kind="seats", title="13 users")
