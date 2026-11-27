"""Read-only, three-valued evidence for a selected SKU's users or devices."""

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

_UNITS = {
    "users": r"пользовател(?:ь|я|ей|и)|users?|человек(?:а)?",
    "devices": r"устройств(?:о|а)?|уз(?:ел|ла|лов|лы)|devices?|пк|компьютер(?:а|ов|ы)?|pcs?",
}
_TITLE_UNITS = {
    "users": r"пользовател\w*|users?|человек\w*",
    "devices": r"компьютер\w*|устройств\w*|узл\w*|узел|devices?|пк|pcs?",
}
_FIELDS = {
    "users": r"пользовател|users?|человек",
    "devices": r"устройств|узл|devices?|пк|компьютер|\bpcs?\b",
}
_COUNT = (
    r"(?:(?P<bound>от|до|from|up\s+to)\s*)?(?P<low>\d+)"
    r"(?:\s*(?:[-–—]|до|to|through)\s*(?P<high>\d+))?"
)
_START = r"(?<![\w.,+/\-–—])"
_END = r"(?![\d.,+/\-–—])"
_NOT_ONLY = re.compile(r"(?<!\w)(?:не\s*только|not\s*only)(?=\W|\d|$)")
_EXCLUSION = re.compile(
    r"(?<!\w)(?:не\s*(?:поддерж\w*|предназнач\w*|допуска\w*|для\b)|"
    r"not\s+(?:supported|available|allowed|for)\b|unsupported\b|excluded\b|"
    r"excludes?\b|исключ\w*|кроме\b|except\b|without\b|без(?=\W|\d|$)|"
    r"(?:doesn['’]t|cannot|can['’]t)\s+(?:support|allow|cover)\w*|"
    r"не(?=\s|\d|$)|not(?=\s|\d|$)|no(?=\s|\d|$))"
)
_UNCERTAIN = re.compile(
    r"(?<!\w)(?:не(?=\W|\d|$)|не(?:извест|подтвержден|ясн|поддерж|определен|указан)\w*|"
    r"not\w*|unknown\w*|uncertain\w*|"
    r"возможно|maybe|perhaps|unsupported\w*|except\w*|исключ\w*|без\w*|"
    r"cannot\w*|can['’]t|doesn['’]t|unconfirmed\w*|unverified\w*|unclear\w*|unavailable\w*)"
)
# Complete missing-value labels carry no capacity assertion. Keep this bounded:
# numeric, unbounded and unsupported forms still require the polarity checks.
_MISSING_VALUE = re.compile(
    r"(?:не\s+(?:определен[оаы]?|указан[оаы]?)|not\s+(?:specified|defined)|unknown|n/?a|[-–—])"
)
# Punctuation inside an assertion (e.g. 'users; от 7 до 17') is retained.
_BREAK = re.compile(r"[;\n!?•|()]|[.,](?!\d)|(?<!\w)(?:но|однако|but|however)\b")
# Only grammatical links may connect an exclusion to its capacity assertion.
# An intervening object ('without media for ...') has its own scope.
_LINK = re.compile(
    r"[\W_]*(?:(?:на|для|for|of|to|on|количество|к-во|число|number|count|"
    r"support|поддержки)\b[\W_]*)*"
)
_EXCLUSION_PREPOSITION = re.compile(r"без|without|except|кроме|not\s+for|не\s*для")
_EXCLUSION_PREDICATE = re.compile(
    r"unsupported|excluded|исключ\w*|not\s+(?:supported|available|allowed)|"
    r"не\s*(?:поддерж\w*|предназнач\w*|допуска\w*)"
)


@dataclass(frozen=True)
class _Assertion:
    start: int
    end: int
    low: int
    high: int


def _assertion(match: re.Match, *, upper: bool = False) -> _Assertion | None:
    low = int(match["low"])
    high = int(match["high"]) if match["high"] else low
    if low <= 0:
        return None
    if not match["high"] and (re.fullmatch(r"до|up\s+to", match["bound"] or "") or upper):
        low = 1
    return _Assertion(match.start(), match.end(), low, high)


def _polarity(text: str) -> str:
    text = _NOT_ONLY.sub(" ", text)
    # Questions, double negation and uncertain statements cannot prove either
    # an entitlement or its exclusion. Keep them out of positive intersection.
    if "?" in text or re.search(r"\b(?:не\s+не|not\s+not)\b", text):
        return "unknown"
    if re.search(
        r"\b(?:maybe|perhaps|unknown|возможно|неизвест\w*|"
        r"not\s+(?:necessarily|sure|known|more|less)|"
        r"не\s+(?:обязательно|известно|определен\w*|указан\w*|менее|более|исключ\w*)|"
        r"no\s+(?:more|less))\b", text
    ):
        return "unknown"
    if _EXCLUSION.search(text):
        return "excluded"
    if _UNCERTAIN.search(text):
        return "unknown"
    return "positive"


def _context(text: str, assertion: _Assertion) -> tuple[str, int, int]:
    before = list(_BREAK.finditer(text, 0, assertion.start))
    after = _BREAK.search(text, assertion.end)
    start = before[-1].end() if before else 0
    end = after.end() if after else len(text)
    return text[start:end], assertion.start - start, assertion.end - start


def _scoped_polarity(text: str, start: int, end: int, kind: str) -> str:
    """Attach a negative marker to this assertion, not every count in a clause."""
    text = _NOT_ONLY.sub(lambda match: " " * len(match[0]), text)
    polarity = _polarity(text)
    if polarity != "excluded":
        return polarity
    unresolved = False
    for marker in _EXCLUSION.finditer(text):
        if marker.start() < end and start < marker.end():
            return "excluded"
        if marker.end() <= start:
            gap = text[marker.end():start]
            if _LINK.fullmatch(gap):
                return "excluded"
            if (_EXCLUSION_PREPOSITION.fullmatch(marker[0])
                    and re.search(r"\b(?:на|для|for|on)\s*$", gap)):
                continue
        else:
            gap = text[end:marker.start()]
            tail = text[marker.end():].strip()
            if _LINK.fullmatch(gap) and _EXCLUSION_PREDICATE.fullmatch(marker[0]):
                # A trailing noun ('unsupported package') has unresolved scope;
                # a complete predicate ('users not supported') names this count.
                if not re.search(r"\w", tail) or re.match(r"(?:на|для|on|for)\b", tail):
                    return "excluded"
            if (_LINK.fullmatch(gap) and _EXCLUSION_PREPOSITION.fullmatch(marker[0])
                    and re.match(r"[^\W\d_]", tail)
                    and not re.search(_TITLE_UNITS[kind], tail)):
                continue
        unresolved = True
    return "unknown" if unresolved else "positive"


def _field_polarity(name: str, kind: str) -> str:
    field = re.search(rf"(?:{_FIELDS[kind]})\w*", name)
    assert field is not None  # Caller has already checked this dimension.
    return _scoped_polarity(name, field.start(), field.end(), kind)


def _text_assertions(text: str, kind: str) -> list[_Assertion]:
    # Preserve offsets and raw numeric boundaries when removing this idiom.
    text = _NOT_ONLY.sub(lambda match: " " * len(match[0]), text)
    units = _TITLE_UNITS[kind]
    patterns = [
        rf"{_START}(?:(?:не|not|без)\s*)?{_COUNT}{_END}[\W_]*(?:{units})\b",
        rf"\b(?:{units})[\W_]+{_COUNT}{_END}",
    ]
    assertions = []
    for pattern in patterns:
        for match in re.finditer(pattern, text):
            # Noun-first evidence historically requires an explicit range;
            # 'users 2026' may describe a release, rather than capacity.
            if pattern == patterns[1] and not match["high"]:
                continue
            item = _assertion(match)
            if item and not any(item.start < a.end and a.start < item.end for a in assertions):
                assertions.append(item)
    if kind == "users":
        # The catalogue also explicitly names a shared users/PC/device licence.
        for match in re.finditer(
            rf"{_START}(?:(?:не|not|без)\s*)?{_COUNT}{_END}\s+"
            r"пк[\W_]+мобильных\s+устройств[\W_]+пользователей\b", text
        ):
            item = _assertion(match)
            if item:
                assertions.append(item)
    return assertions


def capacity_status(
    requested: int,
    *,
    kind: str,
    params: Sequence[Mapping[str, str | None]] = (),
    title: str = "",
    description: str = "",
) -> str:
    """Return ``match``, ``conflict`` or ``unknown`` from original SKU fields.

    Positive assertions intersect. Explicit exclusions only reject points they
    name; their complement never establishes another positive capacity. Unknown
    negative syntax blocks confirmation, even alongside a matching assertion.
    No source field is modified and the helper does not parse a search query.
    """
    if kind not in _UNITS:
        raise ValueError("kind must be 'users' or 'devices'")
    if isinstance(requested, bool) or not isinstance(requested, int) or requested <= 0:
        return "unknown"
    positive: list[tuple[int, int]] = []
    excluded: list[tuple[int, int]] = []
    uncertain = False

    def remember(item: _Assertion, polarity: str) -> None:
        nonlocal uncertain
        if polarity == "positive":
            positive.append((item.low, item.high))
        elif polarity == "excluded" and item.low <= item.high:
            excluded.append((item.low, item.high))
        else:
            uncertain = True

    units = _UNITS[kind]
    value_pattern = rf"{_COUNT}(?:\s*(?:{units}|шт)\.?)?"
    for param in params:
        name = (param["name"] or "").casefold().replace("ё", "е")
        if not re.search(_FIELDS[kind], name):
            continue
        value = (param["value"] or "").casefold().strip()
        unit = (param.get("unit") or "").casefold().strip()
        if unit and not re.fullmatch(rf"(?:{units}|шт)\.?", unit):
            continue
        if (_MISSING_VALUE.fullmatch(value.replace("ё", "е"))
                and _field_polarity(name, kind) == "positive"):
            continue
        parse_value = _NOT_ONLY.sub(" ", value).strip()
        match = re.fullmatch(value_pattern, parse_value)
        polarities = (_field_polarity(name, kind), _polarity(value))
        polarity = ("excluded" if "excluded" in polarities else
                    "unknown" if "unknown" in polarities else "positive")
        if match:
            item = _assertion(match, upper="до" in name.split())
            if item:
                remember(item, polarity)
        elif polarity != "positive":
            # Parse only a complete negative count, never pick a numeric suffix
            # out of unknown values such as '19 plus 7' or 'not 0.19'.
            stripped = _EXCLUSION.sub(" ", value).strip(" :")
            match = re.fullmatch(value_pattern, stripped)
            item = _assertion(match, upper="до" in name.split()) if match else None
            if item:
                remember(item, polarity)
            else:
                uncertain = True

    for source, raw in (("title", title), ("description", description)):
        text = raw.casefold().replace("ё", "е")
        assertions = _text_assertions(text, kind)
        for item in assertions:
            context, start, end = _context(text, item)
            polarity = _scoped_polarity(context, start, end, kind)
            # A worldwide adoption count is not the selected licence's capacity.
            # Negative/uncertain assertions still retain their original verdict.
            if (source == "description" and polarity == "positive"
                    and re.search(r"\b(?:по всему миру|worldwide)\b", context)
                    and re.search(r"\b(?:более|свыше|over|more\s+than)\s*$", context[:start])):
                continue
            remember(item, polarity)
        # Unrecognized compact/negative syntax must not silently fall through
        # to another positive source. Dimension guards still apply.
        boundaries = [0, *(match.end() for match in _BREAK.finditer(text)), len(text)]
        for start, end in zip(boundaries, boundaries[1:], strict=False):
            clause = text[start:end]
            if (re.search(_TITLE_UNITS[kind], clause)
                    and _polarity(clause) != "positive"
                    and not any(item.start < end and start < item.end for item in assertions)):
                uncertain = True

    if any(low <= requested <= high for low, high in excluded):
        return "conflict"
    if positive and not all(low <= requested <= high for low, high in positive):
        return "conflict"
    if positive and not uncertain:
        return "match"
    return "unknown"
