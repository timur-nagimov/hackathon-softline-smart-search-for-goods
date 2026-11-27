"""T1395 A1/A2: truthful append completion using actual temporary files."""

import json
from pathlib import Path

import pytest

from search.events import SOURCES, append_event, build_event, read_event_bytes, validate_event


def event(query="синтетика\nвторая строка 🧪\r\n\"цитата\"", source="fixture"):
    return build_event(
        query,
        {
            "query": query,
            "understanding": {"intent": "unknown", "mechanisms": [], "constraints": {}},
            "results": [],
            "relevant_count": 0,
        },
        0,
        context={"source": source},
    )


def payload(observation):
    return (json.dumps(observation, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")


class FaultWriter:
    """Delegate storage to a real file; inject only the selected writer fault."""

    def __init__(self, stream, *, accepted=0, reported=None, failure=None):
        self.stream = stream
        self.accepted = accepted
        self.reported = reported
        self.failure = failure
        self.calls = 0

    def __getattr__(self, name):
        return getattr(self.stream, name)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.stream.close()
        if self.failure == "close":
            raise OSError("injected close error")

    def write(self, data):
        self.calls += 1
        assert self.calls == 1, "fail-fast handling must not retry writes"
        self.stream.write(data[: self.accepted])
        if self.failure == "write":
            raise OSError("injected write error")
        return self.reported

    def flush(self):
        if self.failure == "flush":
            raise OSError("injected flush error")
        self.stream.flush()


def inject(monkeypatch, path, **fault):
    original_open = Path.open
    wrappers = []

    def fault_open(target, mode="r", *args, **kwargs):
        stream = original_open(target, mode, *args, **kwargs)
        if target == path and mode == "a+b":
            wrapper = FaultWriter(stream, **fault)
            wrappers.append(wrapper)
            return wrapper
        return stream

    monkeypatch.setattr(Path, "open", fault_open)
    return wrappers


@pytest.mark.parametrize("prior_record", [False, True])
@pytest.mark.parametrize("accepted", [0, 7])
def test_short_write_raises_and_preserves_exact_bytes(
    tmp_path, monkeypatch, accepted, prior_record
):
    path = tmp_path / "events.jsonl"
    previous, attempted = event("до сбоя"), event()
    if prior_record:
        append_event(path, previous)
    before = path.read_bytes() if path.exists() else b""
    with monkeypatch.context() as patch:
        wrappers = inject(patch, path, accepted=accepted, reported=accepted)
        with pytest.raises(OSError, match="Incomplete event append"):
            append_event(path, attempted)
        assert wrappers[0].calls == 1
        assert wrappers[0].stream.closed
    assert path.read_bytes() == before + payload(attempted)[:accepted]
    if accepted:
        with pytest.raises(ValueError, match="incomplete final line"):
            append_event(path, event("после сбоя"))
        assert path.read_bytes() == before + payload(attempted)[:accepted]
    else:
        healthy = event("после нулевой записи")
        append_event(path, healthy)
        assert path.read_bytes() == before + payload(healthy)


@pytest.mark.parametrize("reported", [None, -1, True, False, 7.0, "7", 10**9, "full_float"])
def test_invalid_progress_is_explicit_failure_without_retry(tmp_path, monkeypatch, reported):
    path = tmp_path / "events.jsonl"
    previous, attempted = event("ранее"), event()
    if reported == "full_float":
        reported = float(len(payload(attempted)))
    append_event(path, previous)
    before = path.read_bytes()
    with monkeypatch.context() as patch:
        wrappers = inject(patch, path, accepted=7, reported=reported)
        with pytest.raises(OSError, match="full byte count"):
            append_event(path, attempted)
        assert wrappers[0].calls == 1
    assert path.read_bytes() == before + payload(attempted)[:7]
    with pytest.raises(ValueError, match="incomplete final line"):
        append_event(path, event("повтор"))
    assert path.read_bytes() == before + payload(attempted)[:7]


@pytest.mark.parametrize("failure", ["write", "flush", "close"])
def test_io_errors_propagate_and_preserve_previous_records(tmp_path, monkeypatch, failure):
    path = tmp_path / "events.jsonl"
    previous, attempted = event("первая запись"), event()
    append_event(path, previous)
    before = path.read_bytes()
    accepted = 7 if failure == "write" else len(payload(attempted))
    with monkeypatch.context() as patch:
        wrappers = inject(
            patch, path, accepted=accepted, reported=accepted, failure=failure
        )
        with pytest.raises(OSError, match=f"injected {failure} error"):
            append_event(path, attempted)
        assert wrappers[0].calls == 1
        assert wrappers[0].stream.closed
    after = before + payload(attempted)[:accepted]
    assert path.read_bytes() == after
    healthy = event("здоровая запись")
    if failure == "write":
        with pytest.raises(ValueError, match="incomplete final line"):
            append_event(path, healthy)
        assert path.read_bytes() == after
    else:
        # A failed flush/close may still leave a complete record. No rollback claim.
        append_event(path, healthy)
        assert path.read_bytes() == after + payload(healthy)


@pytest.mark.parametrize("source", sorted(SOURCES))
def test_healthy_unicode_newlines_sources_and_subsequent_appends(tmp_path, source):
    path = tmp_path / "nested" / "events.jsonl"
    observations = [event(source=source), event("ещё\tданные\\\u2028конец", source)]
    for observation in observations:
        assert append_event(path, observation) is None
    data = read_event_bytes(path)
    assert data == b"".join(payload(observation) for observation in observations)
    assert data.count(b"\n") == 2
    reconstructed = [json.loads(line) for line in data.split(b"\n")[:-1]]
    assert reconstructed == observations
    for observation in reconstructed:
        validate_event(observation)
