"""Synthetic transform inputs; these are not observed customer vocabulary."""

import pytest

from search.normalize import compact, correct_layout, lemmas, normalize, transliterate


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("  УДАЛЁННЫЙ—ДОСТУП!  ", "удаленный доступ"),
        ("КриптоПро_CSP 5.0, Office 2024", "криптопро csp 5.0 office 2024"),
        ("CSP 5,0", "csp 5.0"),
        ("ＳＥＲＶＥＲ", "server"),
        ("Webinar.ru", "webinar ru"),
        ("", ""),
    ],
)
def test_normalize(query, expected):
    assert normalize(query) == expected
    assert normalize(expected) == expected


def test_join_layout_transliteration_and_morphology():
    assert compact("Крипто-Про") == compact("КриптоПро")
    assert correct_layout("фыекф дштгч") == "astra linux"
    assert correct_layout("cthdth", "en_to_ru") == "сервер"
    assert transliterate("каспер") == "kasper"
    assert transliterate("astra", "en_to_ru") == "астра"
    assert lemmas("купить серверов для пользователей") == "купить сервер для пользователь"


def test_invalid_transform_direction():
    with pytest.raises(ValueError):
        correct_layout("abc", "sideways")
    with pytest.raises(ValueError):
        transliterate("abc", "sideways")
