"""T-1386: synthetic public writer failures, distinct from reader ingestion QA."""

import errno
import json
from copy import deepcopy
from datetime import UTC, datetime
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

import pytest

from search.event_analytics import load_events
from search.events import append_event, build_event

QUERY = 'аудит 🧪 e\u0301 é\u0085\u2028\u2029\nвторая\r\nстрока\t"\\\x00'


def observation(query="synthetic writer control"):
    # A deliberately synthetic response, not a catalogue row or shopper action.
    response = {
        "query": query,
        "understanding": {"intent": "unknown", "mechanisms": [], "constraints": {}},
        "results": [],
        "relevant_count": 0,
    }
    event = build_event(
        query, response, 0, context={"source": "mock"},
        now=datetime(2026, 11, 27, tzinfo=UTC),
    )
    # Stable canonical identity makes exact synthetic input bytes reproducible.
    event["event_id"] = str(uuid5(NAMESPACE_URL, "T-1386:" + query))
    return event


def payload(event):
    return (json.dumps(event, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")


def test_builder_and_writer_preserve_exact_unicode_query_in_one_lf_record(tmp_path):
    event = observation(QUERY)
    original = deepcopy(event)
    path = tmp_path / "unicode.jsonl"
    assert append_event(str(path), event) is None
    raw = path.read_bytes()
    assert raw == payload(original)
    assert raw.count(b"\n") == 1
    assert json.loads(raw)["query"] == QUERY
    assert event == original
    events, diagnostics = load_events(path)
    assert events == [original]
    assert diagnostics["lines"] == 1
    assert diagnostics["issues"] == []


@pytest.mark.parametrize("bad_value", [("tuple",), {1: "nonstring-key"}, {"set"}, float("inf")])
def test_nested_invalid_data_preserves_existing_bytes_and_caller(bad_value, tmp_path):
    path = tmp_path / "existing.jsonl"
    append_event(path, observation("existing"))
    before = path.read_bytes()
    event = observation("rejected")
    event["context"]["synthetic_profile"] = {"synthetic": True, "probe": bad_value}
    original = deepcopy(event)
    with pytest.raises(ValueError, match="JSON"):
        append_event(path, event)
    assert path.read_bytes() == before
    assert event == original


@pytest.mark.parametrize("bad_constraints", [{"probe": (1,)}, {"probe": {1: "bad"}}])
def test_builder_rejects_non_json_response_before_append(bad_constraints, tmp_path):
    path = tmp_path / "existing.jsonl"
    append_event(path, observation("existing"))
    before = path.read_bytes()
    response = {
        "query": "rejected builder",
        "understanding": {
            "intent": "unknown", "mechanisms": [], "constraints": bad_constraints,
        },
        "results": [], "relevant_count": 0,
    }
    original = deepcopy(response)
    with pytest.raises(ValueError, match="JSON"):
        event = build_event("rejected builder", response, 0, context={"source": "mock"})
        append_event(path, event)
    assert path.read_bytes() == before
    assert response == original


@pytest.mark.parametrize("path", [None, 7, False, b"bytes-are-not-path-inputs"])
def test_invalid_path_types_raise_without_touching_other_log(path, tmp_path):
    existing = tmp_path / "existing.jsonl"
    append_event(existing, observation("existing"))
    before = existing.read_bytes()
    event = observation()
    original = deepcopy(event)
    with pytest.raises(TypeError):
        append_event(path, event)
    assert existing.read_bytes() == before
    assert event == original


@pytest.mark.parametrize("target_is_directory", [True, False])
def test_invalid_filesystem_target_reports_oserror_and_preserves_evidence(
    target_is_directory, tmp_path,
):
    evidence = tmp_path / "evidence"
    evidence.write_bytes(b"synthetic existing evidence\n")
    if target_is_directory:
        path = tmp_path
    else:
        path = evidence / "events.jsonl"
    with pytest.raises(OSError):
        append_event(path, observation())
    assert evidence.read_bytes() == b"synthetic existing evidence\n"
    assert set(tmp_path.iterdir()) == {evidence}


class FaultStream:
    """Delegate real file I/O, injecting one precisely bounded stream fault."""

    def __init__(self, stream, fault):
        self.stream = stream
        self.fault = fault
        self.writes = 0

    def __enter__(self):
        self.stream.__enter__()
        return self

    def __exit__(self, *args):
        result = self.stream.__exit__(*args)
        if self.fault == "close":
            raise OSError(errno.EIO, "synthetic close failure")
        return result

    def __getattr__(self, name):
        return getattr(self.stream, name)

    def write(self, data):
        self.writes += 1
        if self.fault == "write":
            raise OSError(errno.ENOSPC, "synthetic write failure")
        if self.fault == "partial":
            self.stream.write(data[:7])
            raise OSError(errno.ENOSPC, "synthetic partial write failure")
        if self.fault == "short":
            return self.stream.write(data[:7])
        if self.fault == "zero":
            return 0
        return self.stream.write(data)

    def flush(self):
        self.stream.flush()
        if self.fault == "flush":
            raise OSError(errno.EIO, "synthetic flush failure")


def inject_fault(monkeypatch, path, fault):
    real_open = Path.open
    streams = []

    def intercepted(target, *args, **kwargs):
        stream = real_open(target, *args, **kwargs)
        if target == path and args == ("a+b",):
            stream = FaultStream(stream, fault)
            streams.append(stream)
        return stream

    monkeypatch.setattr(Path, "open", intercepted)
    return streams


@pytest.mark.parametrize("fault", ["write", "partial", "flush", "close"])
def test_append_propagates_stream_failure_and_records_actual_remaining_bytes(
    fault, tmp_path, monkeypatch,
):
    path = tmp_path / "fault.jsonl"
    existing, attempted = observation("existing"), observation("attempted")
    append_event(path, existing)
    before = path.read_bytes()
    with monkeypatch.context() as patch:
        streams = inject_fault(patch, path, fault)
        with pytest.raises(OSError, match=f"synthetic {fault}") as caught:
            append_event(path, attempted)
    assert caught.value.errno == (errno.ENOSPC if fault in {"write", "partial"} else errno.EIO)
    assert len(streams) == streams[0].writes == 1
    assert streams[0].stream.closed
    suffix = b"" if fault == "write" else payload(attempted)[:7] if fault == "partial" else (
        payload(attempted)
    )
    remaining = path.read_bytes()
    assert remaining == before + suffix
    if fault == "partial":
        # Failure is not rollback: preserve the damaged tail, refuse a blind retry.
        with pytest.raises(ValueError, match="incomplete final line"):
            append_event(path, attempted)
        assert path.read_bytes() == remaining
        assert load_events(path)[1]["issues"] == [{"line": 2, "kind": "malformed"}]
    elif fault in {"flush", "close"}:
        # An exception is not proof of absence either: these injected faults leave a record.
        assert load_events(path)[0] == [existing, attempted]
    # One-shot postfailure call also proves the module lock was released.
    recovery = tmp_path / "recovery.jsonl"
    append_event(recovery, observation("recovery"))
    assert load_events(recovery)[0] == [observation("recovery")]


def test_partial_tail_is_checked_before_the_stream_write(tmp_path, monkeypatch):
    path = tmp_path / "tail.jsonl"
    before = payload(observation("existing")) + b'\xf0\x9f'
    path.write_bytes(before)
    with monkeypatch.context() as patch:
        streams = inject_fault(patch, path, "write")
        with pytest.raises(ValueError, match="incomplete final line"):
            append_event(path, observation())
    assert len(streams) == 1
    assert streams[0].writes == 0
    assert streams[0].stream.closed
    assert path.read_bytes() == before


@pytest.mark.parametrize("fault", ["short", "zero"])
def test_short_write_must_not_return_success_with_incomplete_record(fault, tmp_path, monkeypatch):
    path = tmp_path / "short.jsonl"
    existing, attempted = observation("existing"), observation("attempted")
    append_event(path, existing)
    before = path.read_bytes()
    with monkeypatch.context() as patch:
        inject_fault(patch, path, fault)
        try:
            append_event(path, attempted)
        except OSError:
            pass  # Explicit failure is truthful even if some bytes remain.
        else:
            # Alternatively a writer may retry to completion; success needs the whole record.
            assert path.read_bytes() == before + payload(attempted), (
                "append_event returned success without writing a complete observation"
            )
