"""Conservative, local evidence for an already interpreted edition requirement."""

import re
from collections.abc import Sequence

from search.normalize import normalize

# Split the original text first: normalization deliberately removes punctuation.
_CLAUSES = re.compile(
    r"[\n\r;!?|]+|(?<!\d)\.|\.(?!\d)|\b(?:but|however|но|однако)\b", re.I
)
_NEGATIVE = re.compile(
    r"\b(?:not|no|without|except|excluding|excluded|unsupported|other than|excl|"
    r"не|нет|без|кроме|вместо|исключ\w*|неподдерж\w*|недоступ\w*|отсутств\w*)\b"
)
_UNCERTAIN = re.compile(
    r"\b(?:not only|не только|unknown|unspecified|неизвест\w*|не указан\w*|"
    r"upgrade|downgrade|migration|transition|переход\w*|миграци\w*|n a)\b"
)
_EDITION = re.compile(r"\b\w+ edition\b")
_QUOTES = re.compile('[\'"«»“”‘’]')


def _observations(text: str, requested: str) -> list[tuple[str, str]]:
    """Return label/polarity pairs, without joining independent source clauses."""
    observations = []
    requested_pattern = re.compile(rf"(?<!\w){re.escape(requested)}(?!\w)")
    # The abbreviation's period does not end the exclusion it introduces.
    clause_text = re.sub(r"\bexcl\.", "excl ", text, flags=re.I)
    for clause in _CLAUSES.split(clause_text):
        normalized = normalize(clause)
        # NFKC expands the number sign to 'No', which is not source negation.
        polarity_text = normalize(clause.replace("№", " "))
        negative = _NEGATIVE.search(polarity_text)
        uncertain = _UNCERTAIN.search(polarity_text) or _QUOTES.search(clause)
        requested_spans = [match.span() for match in requested_pattern.finditer(normalized)]
        labels = [requested] * len(requested_spans)
        # Retain the existing generic '<word> Edition' vocabulary. A requested
        # multiword label owns its whole span, rather than also becoming its suffix.
        labels.extend(
            match[0]
            for match in _EDITION.finditer(normalized)
            if not any(start <= match.start() and match.end() <= end
                       for start, end in requested_spans)
        )
        if not labels:
            # A trailing sentence can qualify earlier evidence without repeating
            # its label. Keep it uncertain rather than silently certifying it.
            if observations and (negative or uncertain):
                observations.append((requested, "uncertain"))
            continue
        if uncertain:
            polarity = "uncertain"
        elif negative:
            # A clause-wide negative may concern another edition or a purchase
            # condition (e.g. 'not for resale', 'без носителя'). Do not confidently
            # negate every label when the local scope is ambiguous.
            label_position = min(normalized.find(label) for label in labels)
            ambiguous = len(set(labels)) > 1 or (
                negative[0] in {"not", "без"} and negative.start() > label_position
            )
            polarity = "uncertain" if ambiguous else "negative"
        else:
            polarity = "positive"
        observations.extend((label, polarity) for label in labels)
    return observations


def _status(observations: list[tuple[str, str]], requested: str) -> str:
    if not observations or any(polarity == "uncertain" for _, polarity in observations):
        return "unknown"
    positive = {label for label, polarity in observations if polarity == "positive"}
    negative = {label for label, polarity in observations if polarity == "negative"}
    if len(positive) > 1 or positive & negative:
        return "unknown"
    if requested in negative:
        return "conflict"
    if positive == {requested}:
        return "match"
    if positive:
        return "conflict"
    return "unknown"


def edition_status(requested: str, fields: Sequence[str], identity_title: str = "") -> str:
    """Return ``match``, ``conflict`` or ``unknown`` for selected-SKU evidence.

    ``fields`` contains original edition parameter values, including repetitions.
    Only absent/blank fields permit title fallback. An informative title can veto
    field confirmation, but cannot repair an unknown or excluded explicit field.
    This bounded RU/EN clause parser does not interpret queries or infer editions.
    """
    requested = normalize(requested)
    if not requested:
        return "unknown"
    values = [value for value in fields if value.strip()]
    title_observations = _observations(identity_title, requested)
    if not values:
        return _status(title_observations, requested)
    observations = [_observations(value, requested) for value in values]
    statuses = [_status(value, requested) for value in observations]
    # Missing/opaque repeated metadata never becomes positive merely because a
    # different repeated field (or a SKU title) happens to contain the label.
    if "unknown" in statuses:
        return "unknown"
    combined = [item for value in observations for item in value]
    status = _status(combined, requested)
    if status != "match":
        return status
    if title_observations and _status(title_observations, requested) != "match":
        return "unknown"
    return _status(combined + title_observations, requested)
