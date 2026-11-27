"""Validated, local schema-v1 search observations; no commercial inference."""

import json
from datetime import UTC, datetime
from math import isfinite
from pathlib import Path
from threading import Lock
from uuid import UUID, uuid4

# Synchronization only: paths and event data always belong to the caller.
_APPEND_LOCK = Lock()
SOURCES = {"observed_demo", "observed_traffic", "fixture", "mock", "offline_evaluation"}
_INTENTS = {"product", "vendor", "hardware_category", "software_category", "task", "unknown"}
_FIELDS = {
    "schema_version",
    "event_id",
    "observed_at",
    "query",
    "observed_intent",
    "query_mechanisms",
    "explicit_constraints",
    "actual_relevant_count",
    "result_family_keys",
    "result_observations",
    "missing_targets",
    "latency_ms",
    "context",
}


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _strings(value):
    return isinstance(value, list) and all(isinstance(v, str) and v for v in value)


def _json_copy(value):
    """Reject non-JSON/nonfinite data and return caller-independent containers."""

    def check(item):
        if isinstance(item, dict):
            _require(all(isinstance(k, str) for k in item), "JSON keys must be strings")
            for child in item.values():
                check(child)
        elif isinstance(item, list):
            for child in item:
                check(child)
        else:
            _require(item is None or type(item) in (str, int, float, bool), "Non-JSON value")

    try:
        check(value)
        encoded = json.dumps(value, ensure_ascii=False, allow_nan=False).encode("utf-8")
        return json.loads(encoded)
    except (TypeError, ValueError, RecursionError) as exc:
        raise ValueError("Expected finite UTF-8 JSON data") from exc


def _context(value):
    _require(isinstance(value, dict), "context must be an object")
    _require(set(value) <= {"source", "synthetic_profile"}, "Unsupported context field")
    _require(
        isinstance(value.get("source"), str) and value["source"] in SOURCES,
        "Unknown observation source",
    )
    if "synthetic_profile" in value:
        profile = value["synthetic_profile"]
        _require(
            isinstance(profile, dict) and profile.get("synthetic") is True,
            "Profile metadata must be explicitly synthetic",
        )


def _observations(results, constraints):
    _require(isinstance(results, list), "results must be a list")
    rows = []
    for card in results:
        _require(isinstance(card, dict), "Invalid result card")
        key, relevant = card.get("product_key"), card.get("relevant")
        _require(isinstance(key, str) and bool(key), "Missing product key")
        _require(type(relevant) is bool, "Missing relevant flag")
        statuses = card.get("constraint_status")
        _require(isinstance(statuses, dict), "Missing constraint statuses")
        _require(
            all(k in constraints and k != "unavailable_identity" for k in statuses),
            "Status without an explicit constraint",
        )
        _require(
            all(
                isinstance(s, str) and s in {"match", "unknown", "conflict"}
                for s in statuses.values()
            ),
            "Invalid constraint status",
        )
        # Missing status is unknown evidence, never an implicit match.
        statuses = {
            k: statuses.get(k, "unknown") for k in constraints if k != "unavailable_identity"
        }
        rows.append({"product_key": key, "relevant": relevant, "constraint_status": statuses})
    _require(len({r["product_key"] for r in rows}) == len(rows), "Duplicate result family")
    return rows


def validate_event(event):
    """Raise ValueError for incomplete, inconsistent or non-JSON schema-v1 events."""
    _require(isinstance(event, dict) and set(event) == _FIELDS, "Invalid event fields")
    _json_copy(event)
    _require(
        type(event["schema_version"]) is int and event["schema_version"] == 1,
        "Unsupported schema version",
    )
    try:
        _require(str(UUID(event["event_id"])) == event["event_id"], "Expected canonical UUID")
        stamp = datetime.fromisoformat(event["observed_at"].replace("Z", "+00:00"))
        _require(
            event["observed_at"].endswith("Z") and stamp.utcoffset().total_seconds() == 0,
            "observed_at must be UTC with Z suffix",
        )
    except (ValueError, TypeError, AttributeError) as exc:
        raise ValueError("Invalid event identity or UTC timestamp") from exc
    _require(isinstance(event["query"], str), "query must be a string")
    _require(
        isinstance(event["observed_intent"], str) and event["observed_intent"] in _INTENTS,
        "Invalid intent",
    )
    _require(_strings(event["query_mechanisms"]), "Invalid mechanisms")
    constraints = event["explicit_constraints"]
    _require(isinstance(constraints, dict), "Invalid constraints")
    if "unavailable_identity" in constraints:
        _require(
            isinstance(constraints["unavailable_identity"], str)
            and bool(constraints["unavailable_identity"].strip()),
            "Invalid missing identity",
        )
    rows = _observations(event["result_observations"], constraints)
    _require(rows == event["result_observations"], "Incomplete result observations")
    _require(
        event["result_family_keys"] == [r["product_key"] for r in rows],
        "Inconsistent result family keys",
    )
    count = event["actual_relevant_count"]
    _require(
        type(count) is int and count >= sum(r["relevant"] for r in rows),
        "Invalid actual relevant count",
    )
    missing = [constraints["unavailable_identity"]] if "unavailable_identity" in constraints else []
    _require(event["missing_targets"] == missing, "Inconsistent missing targets")
    _require(not missing or count == 0, "Missing target cannot claim relevant results")
    elapsed = event["latency_ms"]
    try:
        valid_elapsed = type(elapsed) in (int, float) and isfinite(elapsed) and elapsed >= 0
    except OverflowError:
        valid_elapsed = False
    _require(valid_elapsed, "latency_ms must be finite and nonnegative")
    _context(event["context"])


def build_event(query, response, elapsed_ms, *, context=None, now=None) -> dict:
    """Snapshot an actual rank/API smart response without mutation.

    ``now`` is an aware datetime; default is the observation clock in UTC.
    ``context`` defaults to observed_demo. Fixture/evaluation callers must label source.
    Latency is caller-measured wall time in milliseconds, never an estimated cost.
    """
    _require(isinstance(query, str), "query must be a string")
    _require(
        isinstance(response, dict) and response.get("query") == query,
        "Response must belong to the same query",
    )
    understanding = response.get("understanding")
    _require(isinstance(understanding, dict), "Missing query understanding")
    _require(isinstance(understanding.get("constraints"), dict), "Missing explicit constraints")
    constraints = _json_copy(understanding["constraints"])
    rows = _observations(response.get("results"), constraints)
    clock = now if now is not None else datetime.now(UTC)
    _require(
        isinstance(clock, datetime) and clock.utcoffset() is not None,
        "now must be a timezone-aware datetime",
    )
    event = {
        "schema_version": 1,
        "event_id": str(uuid4()),
        "observed_at": clock.astimezone(UTC).isoformat().replace("+00:00", "Z"),
        "query": query,
        "observed_intent": understanding.get("intent"),
        "query_mechanisms": _json_copy(understanding.get("mechanisms")),
        "explicit_constraints": constraints,
        "actual_relevant_count": response.get("relevant_count"),
        "result_family_keys": [row["product_key"] for row in rows],
        "result_observations": rows,
        "missing_targets": (
            [constraints["unavailable_identity"]] if "unavailable_identity" in constraints else []
        ),
        "latency_ms": elapsed_ms,
        "context": _json_copy(context if context is not None else {"source": "observed_demo"}),
    }
    validate_event(event)
    return event


def append_event(path, event):
    """Append one validated JSONL record under an in-process writer lock.

    Does not promise multiprocess locking or crash durability. Refuses to append to
    a truncated last line, preserving the damaged evidence for diagnosis.
    Short or invalid write counts raise OSError without retry or rollback; failed
    writes may leave a partial record that must be retained for diagnosis.
    """
    snapshot = _json_copy(event)
    validate_event(snapshot)
    payload = (json.dumps(snapshot, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")
    target = Path(path)
    with _APPEND_LOCK:
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("a+b") as stream:
            stream.seek(0, 2)
            if stream.tell():
                stream.seek(-1, 2)
                _require(stream.read(1) == b"\n", "Event log has an incomplete final line")
            written = stream.write(payload)
            if type(written) is not int or written != len(payload):
                raise OSError(
                    "Incomplete event append: write did not report the full byte count; "
                    "event log may contain a partial record"
                )
            stream.flush()


def read_event_bytes(path):
    """Consistent snapshot with respect to this module's in-process writers."""
    with _APPEND_LOCK:
        return Path(path).read_bytes()
