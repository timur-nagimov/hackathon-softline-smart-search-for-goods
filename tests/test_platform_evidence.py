"""Synthetic supplied-record regressions; no catalogue or compatibility claims."""

from itertools import permutations

import pytest

from search.platform_evidence import platform_status


@pytest.mark.parametrize("negative", ["Linux не поддерживается", "Linux not supported"])
def test_a1_source_negation(negative):
    fields = [f"Windows; {negative}"]
    assert platform_status(["Linux"], fields) == "conflict"
    assert platform_status(["Windows"], fields) == "match"
    assert platform_status(["Linux"], fields, "Supported: Linux") == "conflict"


@pytest.mark.parametrize(
    ("requested", "field", "expected"),
    [
        (["Windows"], "Windows supported", "match"),
        (["macOS"], "mac OS поддерживается", "match"),
        (["Android"], "Supported platforms: Android", "match"),
        (["РЕД ОС"], "Поддерживает РЕД ОС", "match"),
        (["Astra Linux"], "Совместимо с Астра Линукс", "match"),
        (["Android"], "Android не поддерживается", "conflict"),
        (["macOS"], "Does not support macOS", "conflict"),
        (["РЕД ОС"], "Несовместимо с РЕД ОС", "conflict"),
        (["Astra Linux"], "Astra Linux is unsupported", "conflict"),
        (["Windows", "Android"], "Supported: Windows / Android", "match"),
        (["Linux", "macOS"], "Linux, macOS не поддерживаются", "conflict"),
        (["Linux"], "Windows; Linux not supported; Android", "conflict"),
        (["Windows"], "Windows; Linux not supported; Android", "match"),
        (["Linux"], "Linux, Windows", "match"),
        (["Linux"], "Linux is not supported", "conflict"),
        (["Linux"], "Windows; except Linux", "conflict"),
        (["Android"], "Android excluded", "conflict"),
        (["РЕД ОС"], "исключена РЕД ОС", "unknown"),
        (["Windows"], "Supports Windows but Linux not supported", "match"),
        (["Windows"], "Windows 11 x64", "match"),
        (["Linux"], "Windows", "unknown"),
        (["Linux"], "Astra Linux", "unknown"),
        (["Astra Linux"], "Linux", "unknown"),
    ],
)
def test_a2_platforms_and_list_scopes(requested, field, expected):
    assert platform_status(requested, [field]) == expected


@pytest.mark.parametrize(
    ("field", "expected"),
    [
        ("Supports not only Linux but also Windows", "match"),
        ("Не только Linux, но и Windows", "match"),
        ("Поддерживает не только Linux, но и Android", "match"),
        ("not only Linux", "unknown"),
        ("Linux is not only supported", "unknown"),
        ('"Linux supported"', "unknown"),
        ('"Windows; Linux; Android"', "unknown"),
        ("Цитата: «Linux не поддерживается»", "unknown"),
        ("Linux not unsupported", "unknown"),
        ("Linux support planned", "unknown"),
        ("Linux support unknown", "unknown"),
        ("Linux is not recommended", "unknown"),
        ("LinuxPro", "unknown"),
        ("SupportLinux", "unknown"),
    ],
)
def test_a2_bounded_grammar_and_quote_controls(field, expected):
    assert platform_status(["Linux"], [field]) == expected


@pytest.mark.parametrize(
    ("fields", "fallback", "expected"),
    [
        ([], "", "unknown"),
        ([""], "", "unknown"),
        (["x86-64"], "", "unknown"),
        ([], "Linux utility", "unknown"),
        ([], "for Linux", "match"),
        (["x86-64"], "Supported: Linux", "match"),
        (["Windows"], "for Linux", "unknown"),
        (["Linux support planned"], "for Linux", "unknown"),
        (["Linux not supported"], "for Linux", "conflict"),
        (["Linux", "Linux support unknown"], "for Linux", "unknown"),
        (["Linux", "Linux not supported"], "for Linux", "conflict"),
        (["Linux"], "Linux not supported", "conflict"),
        (["Linux"], "Linux utility", "match"),
        (["Linux", "not supported"], "for Linux", "unknown"),
        (["Linux; support unknown"], "for Linux", "unknown"),
        (["Linux. Not supported"], "for Linux", "unknown"),
        (["FreeBSD"], "for Linux", "unknown"),
        (["Unknown platform"], "for Linux", "unknown"),
        ([], "for Linux; Linux not supported", "conflict"),
    ],
)
def test_a2_fallback_never_overrides_source(fields, fallback, expected):
    assert platform_status(["Linux"], fields, fallback) == expected


def test_a2_order_duplicates_and_input_bytes():
    fields = ["Windows; Linux", "Linux не поддерживается", "  Android\n"]
    requested = ["Windows", "Linux"]
    original = fields.copy(), requested.copy()
    for order in permutations(fields):
        assert platform_status(requested, order, "for Linux") == "conflict"
        assert platform_status(list(reversed(requested)), order) == "conflict"
        assert platform_status(["Android"], order) == "match"
    assert platform_status(["Linux"], ["Linux", "Linux"]) == "match"
    assert (fields, requested) == original


@pytest.mark.parametrize("requested", [[], ["FreeBSD"], ["linux"], ["Linux", "Plan9"]])
def test_a2_invalid_or_unknown_requested_platforms(requested):
    assert platform_status(requested, ["Linux; FreeBSD; Plan9"]) == "unknown"


@pytest.mark.parametrize("mark", ["?", "？"])
@pytest.mark.parametrize(
    "clause",
    [
        "Linux",
        "Linux is supported",
        "Linux поддерживается",
        "Linux not supported",
        "Linux не поддерживается",
        "Supports not only Linux but also Windows",
        "Windows supported; Linux is supported",
        "Linux supported; Linux",
    ],
)
def test_a3_question_fields_stay_unresolved(clause, mark):
    assert platform_status(["Linux"], [clause + mark]) == "unknown"


@pytest.mark.parametrize(
    "platform", ["Windows", "Linux", "Astra Linux", "macOS", "Android", "РЕД ОС"]
)
def test_a3_question_platform_controls(platform):
    assert platform_status([platform], [f"{platform}?"]) == "unknown"
    assert platform_status([platform], [f"{platform} supported"]) == "match"
    assert platform_status([platform], [f"{platform} not supported"]) == "conflict"


@pytest.mark.parametrize("fields", [[], ["x86-64"]])
@pytest.mark.parametrize(
    "fallback",
    [
        "Supported platforms: Linux?",
        "Supported platforms: Linux？",
        "Linux is supported?",
        "Linux поддерживается?",
        "Linux not supported?",
        "for Linux?",
    ],
)
def test_a3_question_fallback_stays_unresolved(fields, fallback):
    assert platform_status(["Linux"], fields, fallback) == "unknown"
    assert platform_status(["Linux"], ["Linux not supported"], fallback) == "conflict"


def test_a3_question_repetitions_scopes_order_and_input_bytes():
    fields = ["Linux", "Linux поддерживается？", "Windows supported; Android?"]
    requested = ["Linux", "Windows"]
    original = [field.encode() for field in fields], [name.encode() for name in requested]
    for order in permutations(fields):
        assert platform_status(requested, order, "Supported: Linux") == "unknown"
        assert platform_status(list(reversed(requested)), order) == "unknown"
        assert platform_status(["Windows"], order) == "match"
        assert platform_status(["Android"], order) == "unknown"
    for order in permutations(["Linux not supported", "Linux?"]):
        assert platform_status(["Linux"], order) == "conflict"
    for order in permutations(["Linux", "Linux?"]):
        assert platform_status(["Linux"], order) == "unknown"
    assert platform_status(["Linux"], ["Linux?; Windows not supported"]) == "unknown"
    assert platform_status(["Windows"], ["Linux?; Windows not supported"]) == "conflict"
    assert ([field.encode() for field in fields], [name.encode() for name in requested]) == original
