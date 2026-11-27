"""Bounded source-platform evidence; see docs/platform-evidence.md for syntax."""

import re
import unicodedata
from collections.abc import Sequence

# Longest names first: the Linux part of Astra Linux is not a second assertion.
_NAMES = re.compile(
    r"\b(?:astra\s+linux|астра\s+линукс\w*|astra|астра|астре|астру|"
    r"windows|винд\w*|linux|линукс\w*|macos|mac\s+os|android|андроид\w*|ред\s+ос)\b"
)
_CANONICAL = {"Windows", "Linux", "Astra Linux", "macOS", "Android", "РЕД ОС"}
_ITEM = r"@\d+@(?:\s+(?:\d+(?:\.\d+)*|x86(?:-64)?|x64|32-bit|64-bit))*"
_LIST = rf"{_ITEM}(?:\s*(?:,|/|\+|&|\band\b|\bor\b|\bи\b|\bили\b)\s*{_ITEM})*"
_POSITIVE = (
    r"supports?|supported(?:\s+(?:platforms?|operating systems?))?|"
    r"compatible\s+with|works?\s+(?:on|with)|"
    r"поддерживает|поддерживаются|поддерживается|"
    r"поддерживаемые\s+(?:ос|платформы)|совместим[аоы]?\s+с|работает\s+на"
)
_NEGATIVE = (
    r"(?:does|do)\s+not\s+support|not\s+supported|unsupported|"
    r"(?:is\s+)?not\s+compatible\s+with|excluded|"
    r"не\s+поддерживает|не\s+поддерживаются|не\s+поддерживается|"
    r"несовместим[аоы]?\s+с|не\s+совместим[аоы]?\s+с|исключены?|кроме|except"
)
_POSITIVE_AFTER = r"(?:is\s+|are\s+)?supported|поддерживается|поддерживаются"
_NEGATIVE_AFTER = (
    r"(?:is\s+|are\s+)?(?:not\s+supported|unsupported|excluded)|"
    r"не\s+поддерживается|не\s+поддерживаются|исключены?"
)
_CLAUSES = re.compile(
    r"[;\n!]+|(?<!\d)\.|\.(?!\d)|\b(?:but|но|однако)\b(?!\s+(?:also|и)\b)"
)
_QUOTES = re.compile(r"[\"'«»“”‘’`]")
_ARCHITECTURE = re.compile(r"(?:x86(?:-64)?|x64|32-bit|64-bit|\s|/|,)+")
_UNRESOLVED = "unresolved source clause"


def _canonical(name: str) -> str:
    if name.startswith(("astra", "астр")):
        return "Astra Linux"
    if name.startswith(("windows", "винд")):
        return "Windows"
    if name.startswith(("linux", "линукс")):
        return "Linux"
    if name.startswith("mac"):
        return "macOS"
    if name.startswith(("android", "андроид")):
        return "Android"
    return "РЕД ОС"


def _polarity(clause: str, *, bare: bool) -> str:
    """Only whole supported templates assert evidence; leftovers stay unknown."""
    # Retain question punctuation: asking about support is not asserting it.
    if "?" in clause or _QUOTES.search(clause):
        return "unknown"
    # A complete not-only pair is additive. An incomplete pair stays unresolved.
    if re.search(r"\b(?:not\s+only|не\s+только)\b", clause):
        pair = re.fullmatch(
            rf"(?:(?P<predicate>{_POSITIVE})\s*:?\s*)?"
            rf"(?:not\s+only|не\s+только)\s+(?P<first>{_LIST})\s*,?\s*"
            rf"(?:but\s+also|но\s+и)\s+(?P<second>{_LIST})",
            clause,
        )
        return "match" if pair and (bare or pair["predicate"]) else "unknown"
    if re.fullmatch(rf"(?:{_NEGATIVE})\s*:?\s*(?:for\s+)?{_LIST}", clause):
        return "conflict"
    if re.fullmatch(rf"{_LIST}\s*:?\s*(?:{_NEGATIVE_AFTER})", clause):
        return "conflict"
    if re.fullmatch(rf"(?:{_POSITIVE})\s*:?\s*{_LIST}", clause):
        return "match"
    if re.fullmatch(rf"{_LIST}\s*:?\s*(?:{_POSITIVE_AFTER})", clause):
        return "match"
    if re.fullmatch(rf"(?:for|on|для|под|на)\s+{_LIST}", clause):
        return "match"
    if bare and re.fullmatch(
        rf"(?:(?:ос|платформы?|operating systems?|platforms?)\s*:\s*)?{_LIST}", clause
    ):
        return "match"
    return "unknown"


def _evidence(text: str, *, bare: bool) -> dict[str, set[str]]:
    text = unicodedata.normalize("NFKC", text).casefold().replace("ё", "е")
    evidence: dict[str, set[str]] = {}
    quoted = bool(_QUOTES.search(text))
    for clause in _CLAUSES.split(text):
        names: list[str] = []

        def replace(match: re.Match, names: list[str] = names) -> str:
            names.append(_canonical(match[0]))
            return f"@{len(names) - 1}@"

        template = " ".join(_NAMES.sub(replace, clause).split()).strip()
        if not names:
            if template and not _ARCHITECTURE.fullmatch(template):
                evidence.setdefault(_UNRESOLVED, set()).add("unknown")
            continue
        polarity = "unknown" if quoted else _polarity(template, bare=bare)
        for name in names:
            evidence.setdefault(name, set()).add(polarity)
    return evidence


def platform_status(
    requested: Sequence[str], fields: Sequence[str], fallback_text: str = ""
) -> str:
    """Assess supplied selected-SKU OS fields without mutating or joining them.

    All requested canonical platforms need unambiguous positive evidence. Explicit
    negatives win over positives; unresolved mentions cannot confirm support.
    Fallback positives apply only without informative fields and require a whole
    explicit support/platform clause. Explicit fallback negatives always veto.
    This checks source assertions, not compatibility certificates or entitlements.
    """
    if not requested or any(name not in _CANONICAL for name in requested):
        return "unknown"
    evidence: dict[str, set[str]] = {}
    for field in fields:
        for name, statuses in _evidence(field, bare=True).items():
            evidence.setdefault(name, set()).update(statuses)
    fallback = _evidence(fallback_text, bare=False)
    if not evidence:
        evidence = fallback
    else:
        for name, statuses in fallback.items():
            if "conflict" in statuses:
                evidence.setdefault(name, set()).add("conflict")
    if any("conflict" in evidence.get(name, set()) for name in requested):
        return "conflict"
    if _UNRESOLVED in evidence:
        return "unknown"
    if all(evidence.get(name) == {"match"} for name in requested):
        return "match"
    return "unknown"
