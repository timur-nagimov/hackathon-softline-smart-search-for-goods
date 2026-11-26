"""Synthetic version-boundary cases, independent of frozen evaluation queries."""

import pytest

from search.models import Product
from search.normalize import compact, correct_layout, normalize, transliterate
from search.understand import understand


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("CSP5.0", "csp 5.0"),
        ("Модуль v12.3.04 — Linux 2027", "модуль v 12.3.04 linux 2027"),
        ("Agentv03.009.07", "agentv 03.009.07"),
        ("Движок42.003.0007", "движок 42.003.0007"),
        ("Engine4.12.007rc2", "engine 4.12.007 rc2"),
        ("X86v03.009.07", "x86v 03.009.07"),
        ("  ＣＳＰ５．０!\t", "csp 5.0"),
        ("Модульv12,3,04", "модульv 12.3.04"),
    ],
)
def test_letter_adjacent_versions_remain_complete(query, expected):
    assert normalize(query) == expected
    assert normalize(expected) == expected


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("Р7-Офис_2024; Windows11", "р7 офис 2024 windows11"),
        ("Dr.Web, Webinar.ru...", "dr web webinar ru"),
        ("  Ёж—Модуль:\t12.3.04.\n", "еж модуль 12.3.04"),
        ("ЦЕНА 12,50; CSP 5,0!", "цена 12.50 csp 5.0"),
        ("Agentv03..009/07", "agentv03 009 07"),
    ],
)
def test_existing_separators_decimals_and_plain_identifiers(query, expected):
    assert normalize(query) == expected
    assert normalize(expected) == expected


def test_transforms_preserve_version_components():
    assert compact("Agentv03.009.07") == compact("Agent v 03.009.07")
    assert normalize(correct_layout("м12.3.04")) == "v 12.3.04"
    # EN punctuation occupies Cyrillic letter keys; layout conversion is unchanged.
    assert correct_layout("v12.3.04", "en_to_ru") == "м12ю3ю04"
    assert transliterate("Модульv12.3.04") == "modulv 12.3.04"
    assert transliterate("Astrav03.009.07", "en_to_ru") == "астрав 03.009.07"


@pytest.mark.parametrize(
    ("query", "name", "expected"),
    [
        ("CSP5.0", "CSP 5.0", {"version": "5.0"}),
        (
            "Модуль v12.3.04 — Linux 2027",
            "Модуль v12.3.04",
            {"version": "12.3.04", "os": ["Linux"], "year": 2027},
        ),
        (
            "Agentv03.009.07 на 2 года для 7 пользователей продление",
            "Agentv03.009.07",
            {
                "version": "03.009.07",
                "duration_months": 24,
                "users": 7,
                "license_type": "renewal",
            },
        ),
        ("Движок42,003,0007", "Движок 42.003.0007", {"version": "42.003.0007"}),
    ],
)
def test_public_understanding_retains_version_before_entity_selection(query, name, expected):
    assert understand(query, []).constraints == expected
    product = Product("synthetic:version-boundary", name)
    result = understand(query, [product])
    assert result.constraints == expected
    assert result.intent == "product"
    assert result.entities[0]["product_key"] == product.product_key
    assert result.normalized == normalize(query)
