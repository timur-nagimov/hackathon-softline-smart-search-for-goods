"""Read-only name proposals from caller-supplied, sourced identities."""

import re
import unicodedata
from collections.abc import Iterable, Mapping
from functools import lru_cache

from rapidfuzz.distance import DamerauLevenshtein

from search.normalize import normalize, transliterate

_DIRECTIONS = ("ru_to_en", "en_to_ru")
# Forms depend only on an immutable token string, so reuse can never be stale.
# Both dimensions are bounded: unusually long tokens are computed without retention.
_MAX_CACHED_TOKEN_LENGTH = 64
_TOKEN_FORMS_CACHE_SIZE = 32768


def _token_forms(token: str) -> tuple[str, str, str]:
    """Return the token and its transliteration in both directions."""
    return (token, *(transliterate(token, direction) for direction in _DIRECTIONS))


_token_forms_cached = lru_cache(maxsize=_TOKEN_FORMS_CACHE_SIZE)(_token_forms)


def _query_tokens(query: str) -> list[tuple[str, int, int]]:
    """Map normalized tokens back to raw Python string offsets, including NFKC.

    Prefix normalization also handles characters that combine with earlier input.
    This intentionally favors exact offsets over throughput for short search text;
    it has quadratic worst-case cost and retains no query or catalogue state.
    """
    previous = ""
    offsets: list[tuple[int, int]] = []
    for end in range(1, len(query) + 1):
        current = normalize(query[:end])
        common = 0
        for left, right in zip(previous, current, strict=False):
            if left != right:
                break
            common += 1
        start = offsets[common][0] if common < len(offsets) else end - 1
        offsets[common:] = [(start, end)] * (len(current) - common)
        if (
            current == previous
            and offsets
            and offsets[-1][1] == end - 1
            and unicodedata.category(query[end - 1]).startswith("M")
        ):
            # A combining mark can disappear under normalization (decomposed ё)
            # while still belonging to the original matched token.
            offsets[-1] = (offsets[-1][0], end)
        previous = current
    return [
        (match[0], offsets[match.start()][0], offsets[match.end() - 1][1])
        for match in re.finditer(r"\S+", previous)
    ]


def _forms(
    words: list[str], known: dict[str, tuple[str, str, str]]
) -> tuple[list[str], list[str], list[str]]:
    """Columns of untransformed, ru_to_en and en_to_ru token forms.

    ``known`` lives for one request, so each unique query or identity token is
    transliterated at most once per call however many windows compare it.
    """
    columns: tuple[list[str], list[str], list[str]] = ([], [], [])
    for word in words:
        forms = known.get(word)
        if forms is None:
            forms = known[word] = (
                _token_forms_cached(word) if len(word) <= _MAX_CACHED_TOKEN_LENGTH
                else _token_forms(word)
            )
        for column, form in zip(columns, forms, strict=True):
            column.append(form)
    return columns


def _match(
    window: tuple[list[str], ...], source: tuple[list[str], ...]
) -> tuple[str, dict, str | None] | None:
    """Compare one query window with one source; index 0 holds untransformed tokens."""
    words, expected = window[0], source[0]
    if words == expected:
        return "exact", {}, None
    forms = [(None, words, expected)] + [
        (direction, window[index], source[index])
        for index, direction in enumerate(_DIRECTIONS, start=1)
    ]
    for direction, left, right in forms[1:]:
        if left == right:
            return "translit", {}, direction
    # Only the first token position may change, and only when it is alphabetic.
    # This is positional, not a brand detector: numbers, editions and plan tokens
    # after it must match mechanically; single-token names never receive edits.
    if len(words) < 2:
        return None
    for direction, left, right in forms:
        brand, source_brand = left[0], right[0]
        if not (
            left[1:] == right[1:]
            and brand.isalpha()
            and source_brand.isalpha()
            and len(brand) >= 4
            and len(source_brand) >= 5
            and max(len(brand), len(source_brand)) <= 64
            and DamerauLevenshtein.distance(brand, source_brand, score_cutoff=1) == 1
        ):
            continue
        return "typo", {
            "token_index": 0,
            "query_token": words[0],
            "identity_token": expected[0],
            "comparison_query": brand,
            "comparison_identity": source_brand,
            "distance": 1,
            "metric": "damerau_levenshtein",
            "max_distance": 1,
            "transliteration_used": left != words or right != expected,
        }, direction
    return None


def _order(candidate: dict) -> tuple:
    evidence = candidate["evidence"]
    return (
        bool(evidence["correction"]),
        -evidence["identity_tokens"],
        -evidence["identity_characters"],
        candidate["start"],
        candidate["end"],
        {"exact": 0, "normalization": 1, "translit": 2, "typo": 3}[candidate["mechanism"]],
        candidate["product_key"],
        candidate["name"],
        candidate["source_kind"] != "name",
        candidate["source_name"],
    )


def candidate_identities(query: str, identities: Iterable[Mapping]) -> list[dict]:
    """Propose complete supplied names/aliases occurring in query token spans.

    Records require nonempty string ``product_key`` and ``name``; optional
    ``aliases`` is a list/tuple of explicitly sourced, nonempty strings. Supplying
    an alias asserts its provenance; this function neither verifies nor invents it.
    Invalid records raise TypeError/ValueError. Caller objects are never modified.
    Output contains mentions, never relevance, entitlement or constraint verdicts.
    """
    if not isinstance(query, str):
        raise TypeError("query must be a string")
    tokens = _query_tokens(query)
    known: dict[str, tuple[str, str, str]] = {}
    query_forms = _forms([token[0] for token in tokens], known)
    # Every match needs equal anchor tokens in one form: the sole token of a
    # single-token source, otherwise the second token (only the first is edited).
    positions: tuple[dict[str, list[int]], ...] = ({}, {}, {})
    for index_by_form, column in zip(positions, query_forms, strict=True):
        for position, form in enumerate(column):
            index_by_form.setdefault(form, []).append(position)
    proposals = []
    for record in identities:
        if not isinstance(record, Mapping):
            raise TypeError("identity must be a mapping")
        for field in ("product_key", "name"):
            if not isinstance(record.get(field), str):
                raise TypeError(f"identity {field} must be a string")
            if not record[field].strip():
                raise ValueError(f"identity {field} must be nonempty")
        aliases = record.get("aliases", ())
        if not isinstance(aliases, (list, tuple)):
            raise TypeError("aliases must be a list or tuple of sourced strings")
        if any(not isinstance(alias, str) for alias in aliases):
            raise TypeError("aliases must contain strings")
        if any(not normalize(alias) for alias in aliases) or not normalize(record["name"]):
            raise ValueError("identity names and aliases must contain tokens")
        for source_kind, source in [("name", record["name"]), *[
            ("alias", alias) for alias in aliases
        ]]:
            expected = normalize(source).split()
            size = len(expected)
            if size > len(tokens):
                continue
            source_forms = _forms(expected, known)
            anchor = 0 if size == 1 else 1
            starts = sorted({
                position - anchor
                for index_by_form, column in zip(positions, source_forms, strict=True)
                for position in index_by_form.get(column[anchor], ())
                if anchor <= position <= len(tokens) - size + anchor
            })
            for index in starts:
                span = tokens[index:index + size]
                window = tuple(column[index:index + size] for column in query_forms)
                match = _match(window, source_forms)
                if match is None:
                    continue
                words = window[0]
                mechanism, correction, direction = match
                start, end = span[0][1], span[-1][2]
                matched = query[start:end]
                if mechanism == "exact" and matched != source:
                    mechanism = "normalization"
                proposals.append({
                    "product_key": record["product_key"],
                    "name": record["name"],
                    "start": start,
                    "end": end,
                    "matched": matched,
                    "source_name": source,
                    "source_kind": source_kind,
                    "mechanism": mechanism,
                    "evidence": {
                        "normalized_query": " ".join(words),
                        "normalized_identity": " ".join(expected),
                        "identity_tokens": size,
                        "identity_characters": sum(map(len, expected)),
                        "transliteration_direction": direction,
                        "correction": correction,
                    },
                })
    # Keep the strongest explanation for each identity occurrence. Multiple
    # occurrences remain separate so callers can preserve clause polarity.
    unique = {}
    for candidate in sorted(proposals, key=_order):
        key = (candidate["product_key"], candidate["start"], candidate["end"])
        unique.setdefault(key, candidate)
    return list(unique.values())
