"""Independent LF record framing controls using an actual fixture search."""

import copy
import json
import subprocess
import sys
from time import perf_counter

import pytest

from search import project_path
from search.event_analytics import build_report, load_events
from search.events import build_event
from search.feed import parse_feed
from search.rank import search


@pytest.fixture(scope="module")
def event():
    products = parse_feed(project_path("tests/fixtures/feed_sample.xml"))
    query = "КриптоПро CSP 5.0"
    start = perf_counter()
    response = search(query, products)
    return build_event(
        query, response, (perf_counter() - start) * 1000, context={"source": "fixture"}
    )


def encoded(event):
    return json.dumps(event, ensure_ascii=False, allow_nan=False).encode("utf-8")


def cli_report(tmp_path, raw, code):
    log = tmp_path / "events.jsonl"
    html = tmp_path / "report.html"
    output = tmp_path / "report.json"
    log.write_bytes(raw)
    result = subprocess.run(
        [sys.executable, "-m", "search.event_analytics", "--events", str(log),
         "--output", str(html), "--json-output", str(output)],
        capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == code, result.stderr
    assert log.read_bytes() == raw
    assert html.read_text().startswith("<!doctype html>")
    return log, json.loads(output.read_text())


def test_bare_cr_whitespace_is_one_valid_record_and_real_cli_succeeds(event, tmp_path):
    raw = encoded(event).replace(b", ", b",\r ", 1) + b"\n"
    assert raw.count(b"\r") == raw.count(b"\n") == 1
    assert json.loads(raw) == event
    log, report = cli_report(tmp_path, raw, 0)
    events, diagnostics = load_events(log)
    assert events == [event]
    assert diagnostics["lines"] == 1
    assert diagnostics["malformed_lines"] == 0
    assert diagnostics["issues"] == []
    assert report["status"] == "available"
    assert report["valid_event_count"] == 1
    assert report["sources"]["fixture"]["event_count"] == 1
    assert report["sources"]["observed_traffic"]["event_count"] == 0


def test_malformed_cr_record_retains_next_lf_record(event, tmp_path):
    raw = b'{"broken":\r\r nope}\n' + encoded(event) + b"\n"
    log, report = cli_report(tmp_path, raw, 1)
    events, diagnostics = load_events(log)
    assert events == [event]
    assert diagnostics["lines"] == 2
    assert diagnostics["malformed_lines"] == 1
    assert diagnostics["issues"] == [{"line": 1, "kind": "malformed"}]
    assert report["status"] == "partial"
    assert report["data_completeness"] == "incomplete"
    assert report["valid_event_count"] == 1


@pytest.mark.parametrize("whitespace,terminator", [
    (b"\r\r \t\r", b"\n"), (b"\r", b"\r\n"), (b" ", b"\r\n"),
])
def test_multiple_cr_and_crlf_are_json_whitespace(event, tmp_path, whitespace, terminator):
    raw = encoded(event).replace(b", ", b"," + whitespace) + terminator
    assert json.loads(raw) == event
    path = tmp_path / "events.jsonl"
    path.write_bytes(raw)
    events, diagnostics = load_events(path)
    assert events == [event]
    assert diagnostics["lines"] == 1
    assert diagnostics["malformed_lines"] == 0
    assert path.read_bytes() == raw


def test_escaped_cr_in_query_is_content(event, tmp_path):
    changed = {**event, "query": "fixture\rquery\\r literal"}
    raw = encoded(changed) + b"\n"
    assert b"\r" not in raw
    path, report = cli_report(tmp_path, raw, 0)
    assert load_events(path)[0] == [changed]
    assert report["diagnostics"]["lines"] == 1


@pytest.mark.parametrize("prefix,tail,lines,malformed,issues", [
    (b"", b"", 1, 0, []),
    (b"\n\r\n", b"\n", 4, 3, [1, 2, 4]),
    (b"", b"{\r\r", 2, 1, [2]),
    (b"", b"\r", 2, 1, [2]),
    (b"\xef\xbb\xbf", b"", 1, 1, [1]),
])
def test_physical_lf_numbers_empty_records_tails_and_bom(
    event, tmp_path, prefix, tail, lines, malformed, issues
):
    raw = prefix + encoded(event) + b"\n" + tail
    path = tmp_path / "events.jsonl"
    path.write_bytes(raw)
    events, diagnostics = load_events(path)
    assert len(events) == (0 if prefix == b"\xef\xbb\xbf" else 1)
    assert diagnostics["lines"] == lines
    assert diagnostics["malformed_lines"] == malformed
    assert diagnostics["issues"] == [{"line": n, "kind": "malformed"} for n in issues]
    assert path.read_bytes() == raw


@pytest.mark.parametrize("tail", [b"", b"\r", b"\r\r"])
def test_valid_json_without_final_lf_is_incomplete(event, tmp_path, tail):
    path, report = cli_report(tmp_path, encoded(event) + tail, 1)
    assert load_events(path)[0] == []
    assert report["status"] == "unavailable_no_events"
    assert report["diagnostics"]["lines"] == 1
    assert report["diagnostics"]["malformed_lines"] == 1


def test_empty_file_has_no_physical_records(tmp_path):
    path = tmp_path / "empty.jsonl"
    path.write_bytes(b"")
    events, diagnostics = load_events(path)
    assert events == []
    assert diagnostics["lines"] == diagnostics["malformed_lines"] == 0


@pytest.mark.parametrize("original,retry,conflict", [
    (b"10", b"1.00e1", False),
    (b"10", b"10.00000000000000001", True),
    (b"true", b"1", True),
])
def test_cr_retry_comparison_keeps_numeric_and_boolean_semantics(
    event, tmp_path, original, retry, conflict
):
    first = copy.deepcopy(event)
    # Profile values are explicitly synthetic; the event still comes from a fixture search.
    first["context"]["synthetic_profile"] = {"synthetic": True, "probe": "TOKEN"}
    template = encoded(first)
    one = template.replace(b'"TOKEN"', original).replace(b", ", b",\r ")
    two = template.replace(b'"TOKEN"', retry).replace(b", ", b",\r\r ")
    neighbor = {**event, "event_id": "596def13-6590-461a-864c-9c58ae7274c9"}
    raw = b"\n" + one + b"\r\n" + two + b"\n" + encoded(neighbor) + b"\n"
    path, report = cli_report(tmp_path, raw, 1)
    events, diagnostics = load_events(path)
    assert diagnostics["lines"] == 4
    assert diagnostics["malformed_lines"] == 1
    assert diagnostics["duplicate_events"] == (0 if conflict else 1)
    assert diagnostics["conflicting_event_ids"] == int(conflict)
    assert diagnostics["conflicting_event_lines"] == (2 if conflict else 0)
    assert diagnostics["conflicts"] == (
        [{"event_id": event["event_id"], "lines": [2, 3]}] if conflict else []
    )
    expected = [{"line": 1, "kind": "malformed"}]
    expected += ([{"line": n, "kind": "conflicting_event_id"} for n in [2, 3]]
                 if conflict else [{"line": 3, "kind": "duplicate_event_id"}])
    assert diagnostics["issues"] == expected
    assert events[-1] == neighbor
    assert len(events) == (1 if conflict else 2)
    assert report["sources"]["fixture"]["event_count"] == len(events)
    assert build_report(path) == report
