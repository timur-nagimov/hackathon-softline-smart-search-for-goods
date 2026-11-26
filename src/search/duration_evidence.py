"""Conservative evidence for a selected SKU's purchased period, never a query parser."""

import re
from collections.abc import Sequence
from dataclasses import dataclass, field

_UNIT = r"мес(?:яц(?:а|ев|ы)?)?|months?|год(?:а|ов)?|лет|years?"
_TERM = re.compile(
    rf"(?<![\w.,+/\-–—])(?P<neg>(?:не|not)\s*)?"
    rf"(?P<number>\d+(?:[.,]\d+)*|[.,]\d+)\s*(?P<unit>{_UNIT})\b"
)
_PERPETUAL = re.compile(r"\b(?P<neg>(?:не|not)\s*)?(?:бессроч\w*|perpetual)\b")
_COMPOUND = re.compile(
    rf"(?:{_UNIT})\b\.?\s*(?:[+/\-–—]|и\b|and\b|plus\b|или\b|or\b)\s*\d"
    rf"|\d\s*(?:[+/\-–—]|or\b|или\b|and\b|и\b|plus\b|до\b)\s*"
    rf"\d+\s*(?:{_UNIT})\b"
)
_EXCLUDE_BEFORE = re.compile(
    r"\b(?:не|not|без|without|except|excluding|excludes?|excluded|unsupported|"
    r"кроме|исключая|исключено|исключены|не\s+поддерживается|не\s+включает)"
    r"\s*(?:(?:на|for|term|срок|of)\s+)?$"
)
_EXCLUDE_AFTER = re.compile(
    r"^\s*(?:[-–—:]\s*)?(?:не\s+(?:поддерж\w*|включ\w*|доступ\w*)|"
    r"исключ\w*|not\s+(?:supported|included|available)|excluded|unsupported)\b"
)
_QUALIFIER = re.compile(
    r"\b(?:не\s+(?:менее|более|меньше|больше)|not\s+(?:less|more)|"
    r"at\s+(?:least|most)|up\s+to|от|до|минимум|максимум|minimum|maximum|"
    r"неизвест\w*|unknown|undefined|не\s+определ\w*)\b"
)
_POLARITY = re.compile(
    r"\b(?:не|not|без|without|except|exclud\w*|unsupported|кроме|исключ\w*|"
    r"неподдерж\w*|недоступ\w*)\b"
)


@dataclass
class _Evidence:
    positive: set[int] = field(default_factory=set)
    excluded: set[int] = field(default_factory=set)
    perpetual: bool = False
    uncertain: bool = False


def _inspect(raw: str) -> _Evidence:
    evidence = _Evidence()
    text = raw.casefold().replace("ё", "е")
    terms = list(_TERM.finditer(text))
    # Multiple source terms can describe components, alternatives or entitlements.
    # They do not describe an integer total without a separate source grammar.
    compound = len(terms) > 1 or bool(_COMPOUND.search(text))
    for match in terms:
        before, after = text[:match.start()], text[match.end():]
        clause = re.split(r"[;\n•]", before)[-1] + match[0] + re.split(r"[;\n•]", after)[0]
        if _QUALIFIER.search(clause):
            evidence.uncertain = True
            continue
        excluded = bool(
            match["neg"] or _EXCLUDE_BEFORE.search(before) or _EXCLUDE_AFTER.search(after)
        )
        number = match["number"]
        if "." in number or "," in number or int(number) <= 0:
            evidence.uncertain = True
            continue
        months = int(number) * (1 if match["unit"].startswith(("мес", "month")) else 12)
        if excluded:
            evidence.excluded.add(months)
        elif compound or _POLARITY.search(clause):
            evidence.uncertain = True
        else:
            evidence.positive.add(months)

    for match in _PERPETUAL.finditer(text):
        before, after = text[:match.start()], text[match.end():]
        if match["neg"] or _EXCLUDE_BEFORE.search(before) or _EXCLUDE_AFTER.search(after):
            # Denying perpetual does not establish any finite purchased period.
            evidence.uncertain = True
        else:
            evidence.perpetual = True
    return evidence


def duration_status(
    requested_months: int, fields: Sequence[str], identity_title: str = ""
) -> str:
    """Return match/conflict/unknown from ordered raw term values (including units).

    Nonempty fields supply positive evidence; the title is a fallback only when
    those are absent. Explicit title contradictions always remain a veto.
    Inputs are never normalized in place, reordered, combined or mutated.
    """
    if isinstance(requested_months, bool) or not isinstance(requested_months, int):
        return "unknown"
    if requested_months <= 0:
        return "unknown"
    values = [value for value in fields if value.strip()]
    evidence = [_inspect(value) for value in values]
    title = _inspect(identity_title)
    guards = [*evidence, title]
    if any(
        item.perpetual
        or requested_months in item.excluded
        or item.positive - {requested_months}
        for item in guards
    ):
        return "conflict"
    active = evidence if values else [title]
    if any(item.uncertain for item in guards):
        return "unknown"
    if any(requested_months in item.positive for item in active):
        return "match"
    return "unknown"
