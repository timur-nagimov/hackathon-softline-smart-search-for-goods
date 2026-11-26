"""Conservative transforms; vocabulary matching decides whether to use them."""

import re
import unicodedata
from functools import lru_cache

from pymorphy3 import MorphAnalyzer

_TOKENS = re.compile(r"\d+(?:[.,]\d+)+|[^\W_]+", re.UNICODE)
_VERSION_BOUNDARY = re.compile(r"(?<=[^\W\d_])(?=\d+[.,]\d)")
_EN = "qwertyuiop[]asdfghjkl;'zxcvbnm,.`"
_RU = "йцукенгшщзхъфывапролджэячсмитьбюё"
_RU_LATIN = {
    "а": "a",
    "б": "b",
    "в": "v",
    "г": "g",
    "д": "d",
    "е": "e",
    "ж": "zh",
    "з": "z",
    "и": "i",
    "й": "y",
    "к": "k",
    "л": "l",
    "м": "m",
    "н": "n",
    "о": "o",
    "п": "p",
    "р": "r",
    "с": "s",
    "т": "t",
    "у": "u",
    "ф": "f",
    "х": "kh",
    "ц": "ts",
    "ч": "ch",
    "ш": "sh",
    "щ": "shch",
    "ъ": "",
    "ы": "y",
    "ь": "",
    "э": "e",
    "ю": "yu",
    "я": "ya",
}


# Keep reusable source strings, never catalogue identities or mutable results.
# Both dimensions are bounded: unusually long inputs are computed without retention.
_MAX_CACHE_TEXT_LENGTH = 512
_NORMALIZE_CACHE_SIZE = 32768
_COMPACT_CACHE_SIZE = 16384


def _normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).casefold().replace("ё", "е")
    # Keep the word alternative from consuming the first component of CSP5.0.
    text = _VERSION_BOUNDARY.sub(" ", text)
    return " ".join(token.replace(",", ".") for token in _TOKENS.findall(text))


_normalize_cached = lru_cache(maxsize=_NORMALIZE_CACHE_SIZE)(_normalize)


def normalize(text: str) -> str:
    """Split separators while preserving dotted numeric versions and years."""
    if type(text) is str and len(text) <= _MAX_CACHE_TEXT_LENGTH:
        return _normalize_cached(text)
    return _normalize(text)


@lru_cache(maxsize=_COMPACT_CACHE_SIZE)
def _compact_cached(text: str) -> str:
    return normalize(text).replace(" ", "")


def compact(text: str) -> str:
    """Comparison key for joined/split names, never a replacement display name."""
    if type(text) is str and len(text) <= _MAX_CACHE_TEXT_LENGTH:
        return _compact_cached(text)
    return normalize(text).replace(" ", "")


def correct_layout(text: str, direction: str = "ru_to_en") -> str:
    """Convert keyboard positions; callers validate against real vocabulary."""
    if direction not in {"ru_to_en", "en_to_ru"}:
        raise ValueError("direction must be ru_to_en or en_to_ru")
    source, target = (_RU, _EN) if direction == "ru_to_en" else (_EN, _RU)
    return text.casefold().translate(str.maketrans(source, target))


def transliterate(text: str, direction: str = "ru_to_en") -> str:
    """Comparison transliteration; curated aliases cover pronunciations."""
    text = normalize(text)
    if direction == "ru_to_en":
        return "".join(_RU_LATIN.get(char, char) for char in text)
    if direction != "en_to_ru":
        raise ValueError("direction must be ru_to_en or en_to_ru")
    reverse = {value: key for key, value in _RU_LATIN.items() if value}
    pattern = "|".join(sorted(reverse, key=len, reverse=True))
    return re.sub(pattern, lambda match: reverse[match[0]], text)


@lru_cache(maxsize=1)
def _morph() -> MorphAnalyzer:
    return MorphAnalyzer()


@lru_cache(maxsize=32768)
def lemma(token: str) -> str:
    if re.fullmatch("[а-я]+", token):
        return _morph().parse(token)[0].normal_form
    return token


def lemmas(text: str) -> str:
    return " ".join(lemma(token) for token in normalize(text).split())
