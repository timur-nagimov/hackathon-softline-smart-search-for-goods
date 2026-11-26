"""Bounded licence purchase grammar, independent of catalogue and SKU evidence."""

import re
from typing import Literal, TypedDict

LicenseType = Literal["new", "renewal"]


class LicensePolarity(TypedDict):
    license_type: LicenseType | None
    excluded_license_types: list[LicenseType]
    ambiguous: bool
    spans: list[list[int]]


_NOUN = r"(?:лицензи[а-яё]*|licen[cs]es?)"
_NEW = r"(?:нов(?:ая|ую|ой|ые|ых|ым|ыми|ое)|первичн[а-яё]+|полн[а-яё]+|new|full)"
_RENEWAL = r"(?:продл[её]ни[а-яё]*|продл[её]нн[а-яё]+|renew(?:al|als|ed|ing)?)"
_TYPE = re.compile(
    rf"\b(?P<new>{_NEW}\s+{_NOUN}|{_NOUN}\s+{_NEW})\b|"
    rf"\b(?P<renewal>(?:{_NOUN}\s+)?{_RENEWAL}(?:\s+{_NOUN})?)\b",
    re.IGNORECASE,
)
_BOUNDARY = re.compile(r"[,;.!?\n\r—–]|\b(?:but|however|а|но|зато)\b", re.IGNORECASE)
_FILLER = (
    r"(?:a|an|the|any|is|are|need(?:ed)?|want(?:ed)?|requir(?:e|ed)|"
    r"нуж[а-яё]*|требу[а-яё]*|покупать|покупки|автоматическ[а-яё]*)"
)
_NEGATIVE_PREFIX = re.compile(
    rf"\b(?:не|без|нет|кроме|исключая|not|no|without|excluding|except|neither)"
    rf"(?:\s+{_FILLER}){{0,4}}\s*$", re.IGNORECASE,
)
_NEGATIVE_SUFFIX = re.compile(
    r"^\s*(?:(?:is|are)\s+)?(?:not\s+(?:needed|required|wanted|allowed)|"
    r"не\s+(?:нуж[а-яё]*|требу[а-яё]*|подход[а-яё]*))\b", re.IGNORECASE,
)
# Prefixes are stripped before scope inheritance; allow the last filler to end
# at the mention boundary. Share the bounded vocabulary with direct negation.
_COORDINATION = re.compile(
    rf"\s*(?:и|или|ни|and|or|nor|/)(?:\s+{_FILLER}){{0,4}}\s*", re.IGNORECASE,
)
_BARE_NEW = re.compile(rf"\b(?P<new>{_NEW})\b", re.IGNORECASE)
_QUOTES = re.compile(r'"[^"\n]*"|«[^»\n]*»|“[^”\n]*”|(?<!\w)\x27[^\x27\n]*\x27')
_CONTEXT_BEFORE = re.compile(
    r"\b(?:история|истории|справка|сведения|информация|информации)\s+о\s*$|"
    r"\b(?:history|information|notice)\s+(?:of|about)\s*$", re.IGNORECASE,
)
_CONTEXT_AFTER = re.compile(r"^\s*(?:history|policy|notice|documentation)\b", re.IGNORECASE)


def _unquote(text: str) -> str:
    return text.strip().strip('"«»“”\x27').strip()


def _identity_quotes(text: str) -> list[tuple[int, int]]:
    # A complete quoted type is still a purchase term. Other quoted phrases are
    # opaque identities/context: a catalogue-free helper cannot resolve them.
    return [
        match.span() for match in _QUOTES.finditer(text)
        if not _TYPE.fullmatch(match[0][1:-1].strip())
    ]


def parse_license_polarity(text: str) -> LicensePolarity:
    """Return query requirements, never evidence that a source licence meets them.

    Spans are sorted half-open Python character offsets covering recognized type
    phrases only (not their negators, punctuation or unrelated query text).
    ``ambiguous`` means a single consistent positive type cannot be represented:
    both positive types, a positive/excluded conflict, or both types excluded.
    Consequently both an explicit either/or and an impossible conjunction retain
    no positive type. Negative-only input never infers its opposite as positive.
    """
    quoted = _identity_quotes(text)
    context = list(text)
    for start, end in quoted:
        # Keep an opaque barrier: deleting the title would let a preceding
        # "without" incorrectly negate the next, unrelated purchase term.
        context[start:end] = "\ufffc" + " " * (end - start - 1)
    context = "".join(context)
    mentions = [
        match for match in _TYPE.finditer(text)
        if not any(start <= match.start() < end for start, end in quoted)
    ]
    # A shared noun can be omitted in "new or renewal licence" / "renewal or
    # new". Recognize the adjective only adjacent to a recognized renewal term;
    # a standalone "new" still supplies no licence requirement.
    elliptical = []
    for adjective in _BARE_NEW.finditer(context):
        if any(match.start() <= adjective.start() < match.end() for match in mentions):
            continue
        for mention in mentions:
            if mention.lastgroup != "renewal":
                continue
            if adjective.end() <= mention.start():
                gap = context[adjective.end():mention.start()]
            elif mention.end() <= adjective.start():
                gap = context[mention.end():adjective.start()]
            else:
                continue
            if _COORDINATION.fullmatch(gap):
                elliptical.append(adjective)
                break
    mentions = sorted([*mentions, *elliptical], key=lambda match: match.start())
    positives: set[LicenseType] = set()
    negatives: set[LicenseType] = set()
    spans = []
    previous_end = 0
    previous_negative = False
    for index, mention in enumerate(mentions):
        gap = context[previous_end:mention.start()]
        boundaries = list(_BOUNDARY.finditer(gap))
        prefix = _unquote(gap[boundaries[-1].end():] if boundaries else gap)
        next_start = mentions[index + 1].start() if index + 1 < len(mentions) else len(text)
        suffix = context[mention.end():next_start]
        if boundary := _BOUNDARY.search(suffix):
            suffix = suffix[:boundary.start()]
        suffix = _unquote(suffix)
        if _CONTEXT_BEFORE.search(prefix) or _CONTEXT_AFTER.search(suffix):
            previous_end, previous_negative = mention.end(), False
            continue
        negative = bool(
            _NEGATIVE_PREFIX.search(prefix) or _NEGATIVE_SUFFIX.search(suffix)
            or (previous_negative and not boundaries and _COORDINATION.fullmatch(prefix))
        )
        kind: LicenseType = "new" if mention.lastgroup == "new" else "renewal"
        (negatives if negative else positives).add(kind)
        spans.append([mention.start(), mention.end()])
        previous_end, previous_negative = mention.end(), negative
    ambiguous = len(positives) > 1 or bool(positives & negatives) or len(negatives) > 1
    return {
        "license_type": next(iter(positives)) if positives and not ambiguous else None,
        "excluded_license_types": [kind for kind in ("new", "renewal") if kind in negatives],
        "ambiguous": ambiguous,
        "spans": spans,
    }
