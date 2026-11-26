"""Conservative, source-only release evidence; see docs/release-evidence.md."""

import re
from collections.abc import Sequence

_NUMBER = r"(?<![\w.,+\-])\d+(?:\.\d+)*(?![\w.+\-]|,\d)"
_RELEASE = re.compile(_NUMBER)
_VERSION_LABEL = r"(?:versions?|releases?|верси[яиюй]|выпуск[аи]?)"
_LABEL = rf"(?:{_VERSION_LABEL}|years?|год[ауы]?)"
_NEGATIVE = re.compile(
    r"\b(?:not|no|unsupported|excluded|excluding|except|without|cannot|"
    r"(?:is|are|does|do)n['’]t|can['’]t|не|нет|кроме|без|"
    r"исключ[а-я]*|неподдерж[а-я]*|недоступ[а-я]*)\b"
)
_POSITIVE_WORDS = re.compile(
    rf"\b(?:{_LABEL}|supported|included|поддержива[а-я]*|включ[а-я]*|and|or|и|или)\b"
)
_UNCERTAIN = re.compile(r"[?<>≤≥]|\b(?:maybe|unknown|possibly|возможно|неизвест[а-я]*)\b")
_CLAUSES = re.compile(r"[;\n|]|\b(?:but|however|но|однако)\b")


def _text(value: str) -> str:
    # Keep punctuation and number boundaries. Only explicit attached negators
    # are separated; arbitrary letters attached to a number remain unrecognized.
    return re.sub(
        r"\b(not|не|unsupported|excluded|except|без|кроме)(?=\d)",
        r"\1 ", value.casefold().replace("ё", "е"),
    )


def _wanted(requested: object, kind: str) -> str | None:
    if kind == "year" and type(requested) is int:
        if not 2000 <= requested <= 2099:
            return None
        requested = str(requested)
    if not isinstance(requested, str):
        return None
    pattern = r"[0-9]+(?:\.[0-9]+)*" if kind == "version" else r"20[0-9]{2}"
    return requested if re.fullmatch(pattern, requested) else None


def _numbers(clause: str, kind: str, title: bool) -> set[str]:
    values = set()
    for match in _RELEASE.finditer(clause):
        number = match[0]
        if not re.fullmatch(r"[0-9]+(?:\.[0-9]+)*", number):
            continue
        if kind == "year":
            if re.fullmatch(r"20[0-9]{2}", number):
                values.add(number)
        elif not title or "." in number or re.search(
            rf"\b{_VERSION_LABEL}\s*[:=]?\s*(?:(?:not|не)\s*)?$",
            clause[:match.start()],
        ):
            # Bare integer title numbers may be seats or a term, not a version.
            values.add(number)
    return values


def _evidence(value: str, kind: str, *, title: bool) -> tuple[set[str], set[str], bool]:
    positive, negative = set(), set()
    uncertain = False
    for clause in _CLAUSES.split(_text(value)):
        numbers = _numbers(clause, kind, title)
        if not numbers:
            # Malformed numeric fields cannot be rescued by a title match.
            # Unrelated non-year version parameters remain irrelevant to year.
            uncertain |= not title and bool(re.search(
                r"\d" if kind == "version" else r"20\d{2}", clause
            ))
            continue
        if _NEGATIVE.search(clause):
            # Negation covers the whole clause, including comma/slash lists.
            # Mixed polarity in a single clause cannot establish a match.
            negative.update(numbers)
        elif _UNCERTAIN.search(clause):
            uncertain = True
        elif title:
            positive.update(numbers)
        else:
            residue = _POSITIVE_WORDS.sub("", _RELEASE.sub("#", clause))
            if re.fullmatch(r"[\s#,:=/()\[\]{}«»\"'&]*", residue):
                positive.update(numbers)
            else:
                uncertain = True
    return positive, negative, uncertain


def release_status(
    requested: object,
    *,
    kind: str,
    fields: Sequence[str],
    identity_title: str = "",
) -> str:
    """Return match/conflict/unknown for original selected-SKU release evidence.

    ``fields`` contains ordered original version/year parameter values, including
    repeats. ``identity_title`` must already exclude unrelated OS/compatibility
    clauses. This function neither selects a SKU nor interprets a user query.
    Unsupported input types and ambiguous numeric source prose cannot prove a
    match. Explicit contradictions take precedence over uncertainty.
    """
    if kind not in {"version", "year"}:
        raise ValueError("kind must be 'version' or 'year'")
    expected = _wanted(requested, kind)
    if expected is None or isinstance(fields, (str, bytes)) or not isinstance(fields, Sequence):
        return "unknown"
    positive, negative = set(), set()
    uncertain = False
    for value in fields:
        if not isinstance(value, str):
            uncertain = True
            continue
        yes, no, unclear = _evidence(value, kind, title=False)
        positive.update(yes)
        negative.update(no)
        uncertain |= unclear
    if isinstance(identity_title, str):
        yes, no, unclear = _evidence(identity_title, kind, title=True)
        positive.update(yes)
        negative.update(no)
        uncertain |= unclear
    else:
        uncertain = True

    def matches(number: str) -> bool:
        if kind == "version" and expected.isdecimal():
            # Numeric major equality without Python's integer-string size limit.
            major = number.split(".")[0].lstrip("0") or "0"
            return major == (expected.lstrip("0") or "0")
        return number == expected

    if any(matches(number) for number in negative) or positive & negative:
        return "conflict"
    if len(positive) > 1 or any(not matches(number) for number in positive):
        return "conflict"
    return "match" if positive and not uncertain else "unknown"
