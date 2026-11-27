"""Synthetic source evidence; no catalogue or query-specific exceptions."""

from copy import deepcopy
from itertools import permutations
from pathlib import Path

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


@pytest.mark.parametrize("negative", ["not 13 users", "не13пользователей"])
@pytest.mark.parametrize("separator", [", ", "; ", "\n", ". ", " but ", " но "])
@pytest.mark.parametrize("reverse", [False, True])
def test_a2_exclusions_stay_with_their_source_clause(negative, separator, reverse):
    clauses = [negative, "19 users"]
    if reverse:
        clauses.reverse()
    fields = {"title": separator.join(clauses)}
    assert capacity_status(13, kind="users", **fields) == "conflict"
    assert capacity_status(19, kind="users", **fields) == "match"


@pytest.mark.parametrize("value", [
    "not necessarily 13 users", "не обязательно 13 пользователей", "not known 13 users",
    "не менее 13 пользователей", "not more than 13 users", "не исключены 13 пользователей",
])
def test_a2_ambiguous_negation_is_unknown_rather_than_an_explicit_exclusion(value):
    assert capacity_status(13, kind="users", title=value, params=[param("13")]) == "unknown"


@pytest.mark.parametrize("source", ["params", "title", "description"])
@pytest.mark.parametrize("value", ["notonly13users", "нетолько13пользователей"])
def test_a2_compact_not_only_keeps_positive_assertion(source, value):
    fields = {"params": [param(value)]} if source == "params" else {source: value}
    assert capacity_status(13, kind="users", **fields) == "match"


@pytest.mark.parametrize("kind,field,unit", [
    ("users", "Количество пользователей", "пользователей"),
    ("users", "Users", "users"), ("users", "Человек", "человека"),
    ("devices", "К-во узлов", "узлов"), ("devices", "Devices", "devices"),
    ("devices", "Количество компьютеров", "компьютеров"),
])
@pytest.mark.parametrize("source", ["name", "value"])
@pytest.mark.parametrize("reverse", [False, True])
def test_a2_negative_parameter_names_values_and_units_remain_independent(kind, field, unit,
                                                                      source, reverse):
    negative = param("13", kind=kind, name=field, unit=unit)
    negative[source] = "not " + negative[source]
    params = [negative, param("7–31", kind=kind)]
    if reverse:
        params.reverse()
    assert capacity_status(13, kind=kind, params=params) == "conflict"
    assert capacity_status(19, kind=kind, params=params) == "match"


@pytest.mark.parametrize("kind", ["users", "devices"])
@pytest.mark.parametrize("source", ["params", "title", "description"])
@pytest.mark.parametrize("value", ["from 7 to 17", "7 through 17", "от7до17"])
def test_a1_explicit_english_and_compact_ranges_exclude_only_named_points(kind, source, value):
    fields = {"params": [param("not " + value, kind=kind)]} if source == "params" else {
        source: (f"Unsupported {kind}: {value}" if source == "description"
                 else f"not {value} {kind}"),
    }
    assert capacity_status(13, kind=kind, **fields) == "conflict"
    assert capacity_status(19, kind=kind, **fields) == "unknown"


@pytest.mark.parametrize("value", [
    "without 13 users", "doesn't support 13 users", "cannot support 13 users", "без13users",
])
def test_a2_other_explicit_source_exclusions_cannot_become_positive_counts(value):
    assert capacity_status(13, kind="users", title=value, params=[param("13")]) == "conflict"


@pytest.mark.parametrize("value", ["unconfirmed 13 users", "unverified13users", "cannot13users"])
def test_a2_unrecognized_negative_forms_stay_unknown(value):
    assert capacity_status(13, kind="users", title=value, params=[param("13")]) == "unknown"


@pytest.mark.parametrize("separator", ["; ", "\n:\t", ", ", " — ", ": "])
def test_a2_punctuation_inside_negative_range_does_not_invent_unknown_evidence(separator):
    fields = {"description": f"Unsupported users{separator}от 7 до 17", "params": [param("19")]}
    assert capacity_status(13, kind="users", **fields) == "conflict"
    assert capacity_status(19, kind="users", **fields) == "match"


@pytest.mark.parametrize("kind,field,noun", [
    ("users", "Пользователь", "пользователей"),
    ("users", "К-во пользователей до", "пользователей"),
    ("devices", "К-во узлов", "устройств"),
    ("devices", "Devices", "devices"),
])
@pytest.mark.parametrize("count", [13, 23])
def test_a3_missing_metadata_preserves_title_proof_and_parameter_order(kind, field, noun, count):
    for value in ("не определено", " НЕ ОПРЕДЕЛЁНО ", "не указано", "not specified",
                  "not defined", "unknown", "N/A", "—", ""):
        params = [param(value, name=field), param("7–31", kind=kind)]
        fields = {"title": f"Synthetic Ledger на {count} {noun}", "params": params}
        original = deepcopy(fields)
        assert capacity_status(count, kind=kind, title=fields["title"],
                               params=[params[0]]) == "match"
        assert capacity_status(count + 4, kind=kind, title=fields["title"],
                               params=[params[0]]) == "conflict"
        for ordered in permutations(params):
            supplied = {**fields, "params": ordered}
            assert capacity_status(count, kind=kind, **supplied) == "match"
            assert capacity_status(count + 4, kind=kind, **supplied) == "conflict"
        assert fields == original
        # Neither the placeholder nor another dimension can manufacture a count.
        assert capacity_status(count, kind=kind, params=[params[0]]) == "unknown"
        assert capacity_status(count, kind=kind, params=[params[0]],
                               title=f"{count} {'devices' if kind == 'users' else 'users'}"
                               ) == "unknown"


@pytest.mark.parametrize("kind", ["users", "devices"])
@pytest.mark.parametrize("source", ["params", "title", "description"])
@pytest.mark.parametrize("value,expected", [
    ("not 23", "conflict"), ("not 7–31", "conflict"),
    ("maybe 23", "unknown"), ("unknown23", "unknown"),
    ("не определено 23", "unknown"), ("not .23", "unknown"),
    ("not 1/23", "unknown"),
])
def test_a3_placeholders_cannot_hide_real_numeric_polarity(kind, source, value, expected):
    params = [param("не определено", kind=kind)]
    fields = {"params": params, "title": f"23 {kind}"}
    if source == "params":
        params.append(param(value, kind=kind))
    else:
        fields[source] = f"{value} {kind}"
        if source == "title":
            fields["description"] = f"23 {kind}"
    for ordered in permutations(params):
        assert capacity_status(23, kind=kind, **{**fields, "params": ordered}) == expected


@pytest.mark.parametrize("kind", ["users", "devices"])
@pytest.mark.parametrize("value", ["не ограничено", "not supported", "не определено?",
                                  "unknown capacity", "не определено; not 23"])
def test_a3_non_placeholder_assertions_still_block_title_confirmation(kind, value):
    assert capacity_status(23, kind=kind, title=f"23 {kind}", params=[
        param(value, kind=kind), param("не определено", kind=kind),
    ]) == "unknown"


@pytest.mark.parametrize("kind", ["users", "devices"])
@pytest.mark.parametrize("value", ["не определено", "unknown", "not specified"])
def test_a3_missing_values_do_not_erase_negative_parameter_names(kind, value):
    assert capacity_status(23, kind=kind, title=f"23 {kind}", params=[
        param(value, name=f"Unsupported {kind}"),
    ]) == "unknown"


@pytest.mark.parametrize("kind,count,title", [
    ("devices", 10, "Доктор Веб Комплексная защита, без компонентов на 1 год на 10 ПК"),
    ("devices", 10, "Лицензия на 10 ПК без НДС"),
    ("users", 5, "Лицензия для 5 пользователей без ограничения срока"),
    ("users", 5, "Лицензия без привязки к оборудованию на 5 пользователей"),
    ("users", 25, "Office 2021 for 25 users without media"),
    ("users", 23, "License without installation media for 23 users"),
    ("devices", 17, "License not for resale for 17 devices"),
    ("users", 29, "Лицензия не для перепродажи на 29 пользователей"),
])
@pytest.mark.parametrize("source", ["title", "description"])
def test_a1_unrelated_exclusion_objects_preserve_positive_capacity(kind, count, title, source):
    fields = {source: title}
    assert capacity_status(count, kind=kind, **fields) == "match"
    assert capacity_status(count + 1, kind=kind, **fields) == "conflict"


@pytest.mark.parametrize("name", [
    "Пользователи без учета администраторов", "Users without administrators",
])
def test_a2_parameter_qualifiers_do_not_negate_the_field_value(name):
    fields = {"params": [param("25", name=name), param("не определено")],
              "title": "25 users"}
    original = deepcopy(fields)
    for ordered in permutations(fields["params"]):
        assert capacity_status(25, kind="users", **{**fields, "params": ordered}) == "match"
        assert capacity_status(29, kind="users", **{**fields, "params": ordered}) == "conflict"
    assert fields == original


@pytest.mark.parametrize("text", [
    "Unsupported package for 23 users", "23 users unsupported package",
    "License not suitable for 23 users", "23 users without",
])
def test_a2_unresolved_exclusion_scope_does_not_invent_a_conflict(text):
    assert capacity_status(23, kind="users", title=text) == "unknown"
    assert capacity_status(23, kind="users", title=text, params=[param("23")]) == "unknown"


@pytest.mark.parametrize("text", [
    "not for 23 users", "без 23 пользователей", "23 users not supported",
    "Лицензия без поддержки на 23 пользователя", "without support for 23 users",
])
def test_a1_exclusions_attached_to_capacity_still_override_positive_evidence(text):
    assert capacity_status(23, kind="users", title=text, params=[param("23")]) == "conflict"


@pytest.mark.parametrize("title", [
    "Нетология: курс для 10 пользователей",
    "Неограниченная по сроку лицензия на 10 пользователей",
])
def test_a1_russian_words_starting_with_ne_do_not_mark_capacity_uncertain(title):
    assert capacity_status(10, kind="users", title=title) == "match"
    assert capacity_status(11, kind="users", title=title) == "conflict"


@pytest.mark.parametrize("value", ["Некоммерческая организация", "Нерезидент"])
def test_a3_nonnumeric_customer_class_does_not_suppress_title_proof(value):
    assert capacity_status(10, kind="users", title="на 10 пользователей", params=[
        param(value, name="Пользователь"),
    ]) == "match"


@pytest.mark.parametrize("marketing", [
    "Более 1000 пользователей по всему миру используют продукт",
    "More than 1000 users worldwide use this product",
])
def test_a2_worldwide_adoption_is_not_an_additional_sku_capacity(marketing):
    description = f"Лицензия на 50 пользователей. {marketing}"
    assert capacity_status(50, kind="users", description=description) == "match"
    assert capacity_status(51, kind="users", description=description) == "conflict"
    assert capacity_status(1000, kind="users", description=marketing) == "unknown"
    assert capacity_status(50, kind="users", description=marketing, title="50 users") == "match"


def test_a1_genuine_sample_capacity_ranges_preserve_all_previous_verdicts():
    from search.feed import parse_feed
    from search.rank import _capacity

    products = parse_feed(Path(__file__).parent / "fixtures" / "feed_sample.xml")
    offers = [variant for product in products for variant in product.variants]
    assert len(offers) == 2263
    checked_drweb = False
    for variant in offers:
        for kind in ("users", "devices"):
            bounds = _capacity(variant, kind)
            for count in (1, 5, 10, 13, 25, 50, 100, 500):
                expected = ("unknown" if bounds is None else
                            "match" if bounds[0] <= count <= bounds[1] else "conflict")
                actual = capacity_status(count, kind=kind, params=variant.params,
                                         title=variant.name, description=variant.description)
                assert actual == expected, (variant.sku, variant.name, kind, count, bounds, actual)
            if variant.name == (
                "Доктор Веб Комплексная защита, без компонентов на 1 год на 10 ПК"
            ) and kind == "devices":
                assert bounds == (10, 10)
                checked_drweb = True
    assert checked_drweb
