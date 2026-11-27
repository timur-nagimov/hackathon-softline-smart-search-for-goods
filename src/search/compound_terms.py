"""Bounded year/month purchase terms with offsets into the unmodified input."""

import re
from dataclasses import dataclass
from fractions import Fraction

# Unit boundaries admit compact forms such as 1год6месяцев, but never word
# suffixes such as yearbook. No normalization/casefolded copy changes offsets.
_NUMERALS = r"\d¼½¾⅐-⅟"
_UNIT = re.compile(
    rf"(?<![^\W{_NUMERALS}])(?P<unit>год(?:а|у|ов|ом|ами|ах)?|лет|"
    rf"месяц(?:а|ы|ев|у|ем|ами|ах)?|мес\.?|years?|months?)(?![^\W{_NUMERALS}])",
    re.IGNORECASE,
)
_DASH = r"\-−‐‑‒–—―"
_SIGNS = rf"+{_DASH}/⁄~∼〜"
_RANGE_WORD = r"от|from|до|to|between|между|through|until|по"
_INTRO = rf"на|for|on|{_RANGE_WORD}|и|and|или|or|либо"
# As in T1183, consume complete malformed number-like regions BEFORE validating
# ordinary decimals. Only exponent-bearing regions may contain bare digit chunks
# separated by whitespace, preserving a preceding native version like CSP5.0.
_NUMBER = re.compile(
    rf"(?<![\w.,{_SIGNS}])(?:(?:{_INTRO})\s*)?"
    rf"(?P<number>(?:[{_SIGNS}]+\s*)?(?:[.,e]+\s*)?[{_NUMERALS}]+"
    rf"(?:\s*[.,{_SIGNS}](?:\s*[{_NUMERALS}]+)?)*"
    rf"(?:\s*e[{_NUMERALS}.,{_SIGNS}e]*(?:\s+[{_NUMERALS}.,{_SIGNS}e]+)*)?)\s*",
    re.IGNORECASE,
)
_BARE_INTRO = re.compile(rf"\b(?:{_INTRO})\s*$", re.IGNORECASE)
_CONTINUATIONS = {"до", "to", "through", "until", "по", "и", "and", "или", "or", "либо"}
_DECIMAL = re.compile(r"[0-9]+(?:[.,][0-9]+)?")
_LINK = re.compile(
    rf"\s*(?:(?:и|and|или|or|либо|{_RANGE_WORD}|на|for|on)\s*|[&{_SIGNS}]\s*)*",
    re.IGNORECASE,
)
_ADDITIVE = re.compile(r"\s*(?:(?:и|and)\s*|[&+]\s*)?", re.IGNORECASE)


@dataclass
class _Part:
    start: int
    end: int
    number_start: int
    number: str | None
    multiplier: int


def _parts(text: str) -> list[_Part]:
    parts = []
    lower = 0
    for unit in _UNIT.finditer(text):
        # Retain a whole locally introduced numeric chain, including malformed
        # whitespace-separated quantities and both bounds of a word range.
        # A new purchase/range introducer resets the chain so an outside
        # version/year before 'на/for/from/от' never joins the duration.
        region = text[lower:unit.start()]
        number = None
        start = number_start = 0
        introduced = False
        for candidate in _NUMBER.finditer(region):
            prefix = region[candidate.start():candidate.start("number")].strip().lower()
            connected = (number is not None and number.end() == candidate.start()
                         and (prefix in _CONTINUATIONS or (not prefix and introduced)))
            if not connected:
                start, number_start = candidate.start(), candidate.start("number")
                introduced = bool(prefix)
            else:
                introduced = True
            number = candidate
        if number is not None and number.end() == len(region):
            value = region[number_start:number.end("number")]
            start += lower
            number_start += lower
        else:
            intro = _BARE_INTRO.search(region)
            start = lower + intro.start() if intro else unit.start()
            number_start, value = unit.start(), None
        multiplier = 1 if unit["unit"].lower().startswith(("ме", "month")) else 12
        parts.append(_Part(start, unit.end(), number_start, value, multiplier))
        lower = unit.end()
    return parts


def _value(part: _Part, *, additive_plus: bool) -> Fraction | None:
    number = part.number
    if number is None:
        return None
    if additive_plus:
        number = number[1:].lstrip()
    if not _DECIMAL.fullmatch(number):
        return None
    try:
        months = Fraction(number.replace(",", ".")) * part.multiplier
    except ValueError:
        # Respect Python's integer-string conversion bound without throwing or
        # retrying a suffix of an otherwise recognized oversized term region.
        return None
    # Each component must itself express whole months; cancellation of two
    # unsupported fractional-month components cannot make a supported term.
    return months if months >= 0 and months.denominator == 1 else None


def parse_compound_duration(text: str) -> dict | None:
    """Return a whole-month compound, rejected compound, or no compound (None).

    ``spans`` are half-open [start, end] lists into ``text``, including local
    purchase syntax/connectors and excluding unrelated identity/count numbers.
    Only two adjacent/conjoined components, one per unit, can yield a positive
    value. Other connected mixed-unit regions are ambiguous. Single-unit regions
    are left to the caller's existing parser. Multiple compounds are ambiguous.
    """
    parts = _parts(text)
    groups: list[list[_Part]] = []
    for part in parts:
        if groups:
            previous = groups[-1][-1]
            connector = text[previous.end:part.number_start]
            # A plus directly before the second number is a conjunction if it
            # follows only whitespace; after 'and/и' it is an unsupported sign.
            if _LINK.fullmatch(connector):
                groups[-1].append(part)
                continue
        groups.append([part])

    compounds = [group for group in groups if {p.multiplier for p in group} == {1, 12}
                 and any(p.number is not None for p in group)]
    if not compounds:
        return None
    spans = [[group[0].start, group[-1].end] for group in compounds]
    total = None
    if len(compounds) == 1 and len(compounds[0]) == 2:
        first, second = compounds[0]
        connector = text[first.end:second.number_start]
        plus = bool(second.number and second.number.startswith("+") and not connector.strip())
        values = [_value(first, additive_plus=False), _value(second, additive_plus=plus)]
        # 'from/от' denotes a range even when the separator resembles addition.
        prefix = text[first.start:first.number_start].strip().lower()
        if (prefix in {"", "на", "for", "on"} and _ADDITIVE.fullmatch(connector)
                and all(value is not None for value in values)):
            summed = sum(values)
            if summed > 0:
                total = int(summed)
    return {"duration_months": total, "spans": spans, "ambiguous": total is None}
