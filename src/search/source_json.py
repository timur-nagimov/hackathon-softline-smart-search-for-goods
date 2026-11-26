"""Pure JSON object decoding support that rejects ambiguous source members."""

from collections.abc import Iterable
from typing import Any


def unique_object_pairs(pairs: Iterable[tuple[str, Any]]) -> dict[str, Any]:
    """Build an ordered object from decoded pairs, rejecting repeated keys.

    Intended for ``json.loads(..., object_pairs_hook=unique_object_pairs)``.
    The decoder supplies string keys with JSON escapes already resolved and
    invokes the callback for each object, including nested objects. Equal keys
    are ambiguous even when their values agree. No key normalization, value
    conversion, schema validation or mutation of caller containers occurs;
    values are retained by reference in a fresh dictionary.
    """
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON field: {key!r}")
        result[key] = value
    return result
