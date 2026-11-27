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


@pytest.mark.parametrize(
    ("requested", "fields", "title", "description"),
    [
        (["Linux"], [], "Synthetic Nimbus на Linux", ""),
        (["Linux"], [], "MaxPatrol VM 2.0 Linux на 15 пользователей на 2 года продление", ""),
        (["Linux"], ["x86-64"], "Platform Tool Linux", ""),
        (["Astra Linux"], [], "MaxPatrol VM", "Платформа Astra Linux"),
        (["macOS"], ["x64"], "Orion Studio for macOS", ""),
        (["Android"], [], "Nebula Agent Android на 9 устройств", ""),
    ],
)
def test_t1499_a1_selected_title_and_explicit_description(requested, fields, title, description):
    assert platform_status(requested, fields, description, selected_title=title) == "match"
    for negative in (f"{requested[0]} not supported", f"Не поддерживает {requested[0]}"):
        assert platform_status(requested, [*fields, negative], description,
                               selected_title=title) == "conflict"
        assert platform_status(requested, fields, negative, selected_title=title) == "conflict"


def test_t1499_a1_exact_genuine_selected_sku_sources():
    from search import project_path
    from search.feed import parse_feed

    variants = {v.sku: v for p in parse_feed(project_path("tests/fixtures/feed_sample.xml"))
                for v in p.variants if v.sku in {"517991", "531861"}}
    for sku, expected in (("517991", "match"), ("531861", "unknown")):
        variant = variants[sku]
        fields = [p["value"] for p in variant.params
                  if p["name"] == "Совместимая архитектура/платформа"]
        assert fields == ["x86-64"]
        assert platform_status(["Astra Linux"], fields, variant.description,
                               selected_title=variant.name) == expected
        assert platform_status(["Astra Linux"], [*fields, "Astra Linux не поддерживается"],
                               variant.description, selected_title=variant.name) == "conflict"


@pytest.mark.parametrize("title", [
    "Synthetic Nimbus на Linux?", "Synthetic Nimbus Linux？",
    'Synthetic Nimbus "Linux"', "Synthetic Nimbus «Linux»",
    "Synthetic Nimbus if Linux", "Synthetic Nimbus Linux if supported",
    "Synthetic Nimbus Linux support planned", "Synthetic Nimbus Linux support unknown",
    "Synthetic Nimbus compatibility discussion Linux", "Guide to Linux",
    "Synthetic Nimbus mentions Linux", "Synthetic Nimbus Linux migration guide",
    "Linux utility", "Astra Linux competitor", "Synthetic NimbusLinux",
])
def test_t1499_a2_title_ambiguity_cannot_confirm(title):
    assert platform_status(["Linux"], [], selected_title=title) == "unknown"


@pytest.mark.parametrize("description", [
    "Платформа Linux?", "Платформа: Linux？", 'Платформа: "Linux"',
    "Если платформа Linux", "Платформа Linux при наличии поддержки",
    "Обсуждение совместимости Linux", "Документация о Linux",
    "Идентификатор другого товара: Linux", "Linux utility",
])
def test_t1499_a2_description_is_not_a_title(description):
    assert platform_status(["Linux"], [], description) == "unknown"
    assert platform_status(["Linux"], [], description, selected_title="Orion Studio") == "unknown"


@pytest.mark.parametrize("fields", [["Windows"], ["Linux?"], ["Unknown platform"],
                                   ["Linux support planned"], ["FreeBSD"]])
def test_t1499_a2_informative_fields_block_title_positive(fields):
    assert platform_status(["Linux"], fields, "Платформа: Linux",
                           selected_title="Orion Studio Linux") == "unknown"


def test_t1499_a2_title_and_description_are_separate_and_inputs_survive():
    fields = ["x86-64", ""]
    original = fields.copy()
    assert platform_status(["Linux"], fields, "Linux",
                           selected_title="Orion Studio for") == "unknown"
    assert platform_status(["Linux"], fields, "Orion Studio Linux") == "unknown"
    assert platform_status(["Linux"], fields, selected_title="Orion Studio Linux") == "match"
    assert platform_status(["Linux"], ["Windows"],
                           selected_title="Orion Studio Windows") == "unknown"
    assert platform_status(["Linux"], fields, "Linux?",
                           selected_title="Orion Studio Linux") == "unknown"
    assert fields == original


@pytest.mark.parametrize(
    "platform", ["Windows", "Linux", "Astra Linux", "macOS", "Android", "РЕД ОС"]
)
def test_t1499_a1_title_platforms_and_negation(platform):
    title = f"Orion Studio for {platform}"
    assert platform_status([platform], [], selected_title=title) == "match"
    assert platform_status([platform], [], selected_title=f"{title} not supported") == "conflict"
    assert platform_status([platform], [],
                           selected_title=f"Orion Studio unsupported {platform}") == "conflict"
    assert platform_status([platform], [], selected_title=f"{title} not supported?") == "unknown"
    assert platform_status([platform], [],
                           selected_title=f'Orion Studio for "{platform}"') == "unknown"


@pytest.mark.parametrize("description", [
    "Платформа:Linux", "Платформа Linux", "Platform: Linux", "Operating system: Linux",
])
def test_t1499_a1_explicit_description_labels_work_without_title(description):
    assert platform_status(["Linux"], [], description) == "match"


def test_t1499_a2_requested_scopes_and_field_order():
    title = "Orion Studio Linux / macOS"
    fields = ["x86-64", "", "x64"]
    original = fields.copy()
    for order in permutations(fields):
        assert platform_status(["Linux", "macOS"], order, selected_title=title) == "match"
        assert platform_status(["macOS", "Linux"], order, selected_title=title) == "match"
        assert platform_status(["Astra Linux"], order, selected_title=title) == "unknown"
        assert platform_status(["Windows"], order, selected_title=title) == "unknown"
    assert fields == original


@pytest.mark.parametrize("description", ["not supported", "support unknown", "Supports FreeBSD"])
def test_t1499_a2_detached_description_assertions_stay_unresolved(description):
    assert platform_status(["Linux"], [], description,
                           selected_title="Orion Studio Linux") == "unknown"


def test_t1499_a2_title_platform_quotes_and_edition_quotes_have_distinct_scope():
    assert platform_status(["macOS"], [], selected_title='macOS 14, «Premium»') == "match"
    assert platform_status(["macOS"], [], selected_title='"macOS" 14, «Premium»') == "unknown"
    assert platform_status(["Linux"], [],
                           selected_title='Orion Studio Linux, «Windows»') == "unknown"
    assert platform_status(["Linux"], ["Linux not supported"],
                           selected_title='Orion Studio Linux, «Premium»') == "conflict"


@pytest.mark.parametrize("title", [
    "Orion Studio if Linux not supported", "Orion Studio если Linux не поддерживается",
    "Orion Studio not unsupported Linux", "Guide to unsupported Linux",
])
def test_t1499_a2_conditional_title_negatives_are_not_assertions(title):
    assert platform_status(["Linux"], [], selected_title=title) == "unknown"


@pytest.mark.parametrize("title", [
    "@999@, Linux not supported", "＠999＠, Linux not supported", "@0@ / Linux",
])
def test_t1499_a2_literal_parser_markers_stay_unknown(title):
    assert platform_status(["Linux"], [], selected_title=title) == "unknown"


@pytest.mark.parametrize(("platform", "title"), [
    ("Linux", "Orion Studio non-Linux"),
    ("Linux", "Orion Studio no Linux"),
    ("Linux", "Orion Studio нет Linux"),
    ("Linux", "Orion Studio excluding Linux"),
    ("Windows", "Orion Studio вместо Windows"),
    ("Windows", "Orion Studio instead of Windows"),
    ("Astra Linux", "Конкурент Astra Linux"),
    ("Astra Linux", "Rival of Astra Linux"),
    ("Linux", "Гайд Linux"),
    ("Linux", "Учебник Linux"),
    ("Windows", "Альтернатива для Windows"),
    ("Windows", "Replacement for Windows"),
    ("Android", "Эмулятор Android"),
])
def test_t1523_blocking_title_examples_are_not_platform_assertions(platform, title):
    assert platform_status([platform], [], selected_title=title) == "unknown"
    assert platform_status([platform], [title]) == "unknown"
    assert platform_status([platform], [], title) == "unknown"
    assert platform_status([platform], [f"{platform} not supported"],
                           selected_title=title) == "conflict"


@pytest.mark.parametrize("title", [
    "Vega Client NON-macOS", "Vega Client non macOS", "Vega Client без-macOS",
    "Vega Client исключая macOS", "Vega Client отсутствие macOS",
    "Vega Client never macOS", "Vega Client without macOS",
    "Vega Client замена macOS", "Vega Client аналог macOS",
    "Vega Client alternative for macOS", "Vega Client substitute for macOS",
    "Vega Client конкурентный аналог macOS", "Vega Client emulating macOS",
    "Vega Client эмуляция macOS", "Vega Client учебное пособие macOS",
    "Vega Client справочник macOS", "Vega Client документация macOS",
    "Vega Client documentation macOS", "Vega Client handbook macOS",
    "Vega Client discussion of macOS", "Vega Client обзор macOS",
    "Vega Client отказ от macOS", "Vega Client against macOS",
    "Vega Client сравнение с macOS", "Vega Client comparison macOS",
    "Vega Client Книга macOS", "Vega Client book about macOS",
    "Vega Client имитация macOS", "Vega Client simulation macOS",
])
def test_t1523_novel_ru_en_negation_substitution_and_topic_context(title):
    assert platform_status(["macOS"], [], selected_title=title) == "unknown"


@pytest.mark.parametrize("detached", [
    "Не совместим", "Работа не гарантируется", "Без поддержки",
    "Not compatible", "No guarantees", "Without support", "Unsupported",
])
def test_t1523_detached_description_uncertainty_cannot_be_discarded(detached):
    description = f"Платформа: Linux • {detached}"
    assert platform_status(["Linux"], [], description,
                           selected_title="Orion Studio Linux") == "unknown"
    assert platform_status(["Linux"], [], description) == "unknown"


@pytest.mark.parametrize("attribute", [
    "«не поддерживается»", '"not supported"', "тип неподдерживаемый",
    "«Без поддержки»", "«Non-compatible»", "тип несовместимый",
    "«Замена»", "«Replacement»", "«Учебник»", "«Emulator»",
])
def test_t1523_metadata_uncertainty_does_not_confirm_title(attribute):
    assert platform_status(["Linux"], [],
                           selected_title=f"Orion Studio Linux, {attribute}") == "unknown"


@pytest.mark.parametrize(
    "platform", ["Windows", "Linux", "Astra Linux", "macOS", "Android", "РЕД ОС"]
)
def test_t1523_semantic_markers_preserve_novel_positive_and_negative_controls(platform):
    assert platform_status([platform], [],
                           selected_title=f"Vega-Client 3.7 for {platform}") == "match"
    for context in ("no", "нет", "excluding", "вместо", "Учебник", "Emulator"):
        title = f"Vega-Client 3.7 {context} {platform}"
        assert platform_status([platform], [], selected_title=title) == "unknown"
        assert platform_status([platform], [f"{platform} not supported"],
                               selected_title=title) == "conflict"
    assert platform_status([platform], [],
                           selected_title=f"Vega-Client 3.7 {platform} unsupported") == "conflict"


@pytest.mark.parametrize("detached", ["Works on", "Работает на"])
def test_t1523_detached_positive_predicates_are_still_unresolved(detached):
    assert platform_status(["Linux"], [], detached,
                           selected_title="Vega-Client Linux") == "unknown"
