"""Novel synthetic controls and explicitly identified genuine feed witnesses.

These check transform results, not ranking quality or observed customer queries.
"""

from pathlib import Path

import pytest

from search.feed import parse_feed
from search.normalize import compact, correct_layout, lemma, lemmas, normalize, transliterate


@pytest.mark.parametrize(
    ("query", "tokens"),
    [
        ("Модуль 12.03.004 — Linux 2027", ["модуль", "12.03.004", "linux", "2027"]),
        ("Р7_Office [7,4,2] / сборка 009", ["р7", "office", "7.4.2", "сборка", "009"]),
        ("СЪЁМНЫЙ SSD 02.007.1", ["съемный", "ssd", "02.007.1"]),
        ("Пакет Ｌｉｎｕｘ １２．０３．００４", ["пакет", "linux", "12.03.004"]),
        ("Е\u0308лка\u00a0NAS\t6.08.010\n2028", ["елка", "nas", "6.08.010", "2028"]),
    ],
)
@pytest.mark.parametrize("wrapper", ["{}", "«{}»?!", "\t[{}]\n"])
def test_a1_synthetic_canonical_tokens_and_idempotence(query, tokens, wrapper):
    canonical = normalize(wrapper.format(query))
    assert canonical.split() == tokens
    assert normalize(canonical) == canonical


@pytest.mark.parametrize("separator", [" ", "—", "_", "/", "\t\n", "\u00a0", "…"])
def test_a1_synthetic_separator_changes_preserve_version_and_script(separator):
    query = separator.join(["Ёлка", "NAS", "12.03.004", "2027"])
    assert normalize(query).split() == ["елка", "nas", "12.03.004", "2027"]
    assert compact(query) == "елкаnas12.03.0042027"


def test_a1_synthetic_mixed_script_lookalikes_remain_distinct():
    # The first A is Latin, the second Cyrillic; normalization is not alias inference.
    assert normalize("Astra Аstra") == "astra аstra"
    assert compact("Astra") != compact("Аstra")
    assert normalize("ПАКЕТ Linux 2027") == "пакет linux 2027"


@pytest.mark.parametrize("query", ["NAS 12.03.004", "Ёлка Linux 7,04,2", "SSD 2027"])
def test_a1_synthetic_transliteration_preserves_numeric_tokens(query):
    expected = [token for token in normalize(query).split() if token[0].isdigit()]
    for direction in ["ru_to_en", "en_to_ru"]:
        result = transliterate(query, direction)
        assert [token for token in result.split() if token[0].isdigit()] == expected


@pytest.mark.parametrize(
    ("query", "noun"),
    [("СЕРВЕРОВ NAS 12.03.004", "сервер"), ("ЛИЦЕНЗИЯМИ SSD 2027", "лицензия")],
)
def test_a1_synthetic_morphology_preserves_non_russian_tokens(query, noun):
    result = lemmas(query).split()
    assert result[0] == noun
    assert result[1:] == normalize(query).split()[1:]
    assert lemma("NAS12") == "NAS12"
    assert lemma("12.03.004") == "12.03.004"


@pytest.mark.parametrize("query", ["ЁЖЪ 2027", "ЩУКА 009", "ёж 2028"])
def test_a2_synthetic_single_script_layout_is_reversible_after_casefold(query):
    assert correct_layout(correct_layout(query), "en_to_ru") == query.casefold()


def test_a2_synthetic_mixed_layout_requires_vocabulary_validation():
    # A global layout candidate changes the already-correct Latin segment too.
    candidate = correct_layout("тфы Linux")
    assert candidate == "nas linux"
    assert correct_layout(candidate, "en_to_ru") == "тфы дштгч"


def test_a2_synthetic_layout_punctuation_is_not_a_lossless_roundtrip():
    # Literal punctuation may occupy a mapped key in the opposite alphabet.
    assert correct_layout("ёж; 2028") == correct_layout("ёжж 2028")
    assert correct_layout("12.03", "en_to_ru") == "12ю03"


def test_a2_synthetic_lossy_transliteration_is_a_comparison_only():
    # Hard/soft signs disappear and й/ы collide, so inverse equality is not promised.
    assert transliterate("объект") == transliterate("обект") == "obekt"
    assert transliterate("мель") == transliterate("мел") == "mel"
    assert transliterate("й") == transliterate("ы") == "y"
    assert transliterate("shch", "en_to_ru") == "щ"


def test_a1_a2_genuine_fixture_mixed_names_keep_version_tokens():
    products = parse_feed(Path(__file__).parent / "fixtures/feed_sample.xml")
    variants = {variant.sku: variant for product in products for variant in product.variants}
    # These IDs and text fragments are genuine fixture evidence, not generated queries.
    witnesses = {
        "532183": ("ALSE 1.8", "alse", "1.8"),
        "28328": ("АПЕКСОФТ 4.1", "апексофт", "4.1"),
        "173820": ("TektonIT RMS Удалённый доступ 7.1", "tektonit", "7.1"),
    }
    for sku, (raw_fragment, name_token, version_token) in witnesses.items():
        name = variants[sku].name
        assert raw_fragment in name
        canonical = normalize(name)
        assert name_token in canonical.split()
        assert version_token in canonical.split()
        assert normalize(canonical) == canonical
