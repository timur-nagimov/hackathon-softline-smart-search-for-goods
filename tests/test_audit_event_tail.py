"""Independent T-1305 framing/source audit; all sessions are synthetic controls."""

import json
import subprocess
import sys
from copy import deepcopy
from datetime import UTC, datetime

import pytest

from search import project_path
from search.event_analytics import build_report, load_events
from search.events import append_event, build_event, read_event_bytes
from search.feed import parse_feed
from search.rank import search

NOW = datetime(2026, 11, 26, 12, tzinfo=UTC)
QUERY = "КриптоПро CSP 5.0"
UNKNOWN = "qzxv-tail-audit-731"


@pytest.fixture(scope="module")
def responses():
    products = parse_feed(project_path("tests/fixtures/feed_sample.xml"))
    before = [product.to_dict() for product in products]
    result = {query: search(query, products) for query in (QUERY, UNKNOWN)}
    assert [product.to_dict() for product in products] == before
    assert result[QUERY]["relevant_count"] == 1
    assert result[UNKNOWN]["relevant_count"] == 0
    return result


def observation(responses, query=QUERY, source="fixture", latency=7, profile=False):
    # Even observed_* sources below are injected classification controls, not real traffic.
    response = responses[query]
    before = deepcopy(response)
    context = {"source": source}
    if profile:
        context["synthetic_profile"] = {
            "synthetic": True, "label": "аудит 🧪\u2028\u2029\nnext\rline",
        }
    context_before = deepcopy(context)
    event = build_event(query, response, latency, context=context, now=NOW)
    assert context == context_before and response == before
    return event


def encoded(event, *, ascii=False, ending=b"\n"):
    return json.dumps(event, ensure_ascii=ascii, sort_keys=ascii).encode("utf-8") + ending


def diagnostics(lines, *, malformed=(), duplicates=()):
    # Independent framing oracle: physical line positions are supplied by each case.
    return {
        "input_status": "available", "lines": lines,
        "malformed_lines": len(malformed), "duplicate_events": len(duplicates),
        "conflicting_event_ids": 0, "conflicting_event_lines": 0, "conflicts": [],
        "issues": sorted(
            [{"line": n, "kind": "malformed"} for n in malformed]
            + [{"line": n, "kind": "duplicate_event_id"} for n in duplicates],
            key=lambda issue: issue["line"],
        ),
    }


def cli(path, tmp_path):
    html, output = tmp_path / "report.html", tmp_path / "report.json"
    snapshot = path.read_bytes() if path.exists() else None
    result = subprocess.run(
        [sys.executable, "-m", "search.event_analytics", "--events", str(path),
         "--output", str(html), "--json-output", str(output)],
        capture_output=True, text=True, timeout=30,
    )
    assert result.stderr == ""
    assert (path.read_bytes() if path.exists() else None) == snapshot
    report = json.loads(output.read_text(encoding="utf-8"))
    assert report == build_report(path)
    assert html.read_text(encoding="utf-8").startswith("<!doctype html>")
    return result, report


@pytest.mark.parametrize("tail", [b'{"query":', b'{"query":"\xd0'])
def test_valid_prefix_and_unicode_retry_survive_truncated_tail(responses, tmp_path, tail):
    path = tmp_path / "events.jsonl"
    first = observation(responses, profile=True)
    independent = observation(responses, UNKNOWN)
    append_event(path, first)
    append_event(path, independent)
    with path.open("ab") as stream:
        stream.write(encoded(first, ascii=True) + tail)
    snapshot = read_event_bytes(path)
    first_before = deepcopy(first)
    with pytest.raises(ValueError, match="Event log has an incomplete final line"):
        append_event(path, observation(responses))
    assert read_event_bytes(path) == snapshot and first == first_before
    events, actual = load_events(path)
    assert events == [first, independent]
    assert actual == diagnostics(4, malformed=[4], duplicates=[3])
    result, report = cli(path, tmp_path)
    assert result.returncode == 1
    assert result.stdout == "partial: 2 valid events; 1 malformed lines; 0 conflicting event IDs\n"
    assert report["status"] == "partial" and report["data_completeness"] == "incomplete"
    assert report["sources"]["fixture"]["zero_relevant_rate"] == 0.5


def test_unicode_retry_is_semantic_but_independent_uuid_is_another_observation(responses, tmp_path):
    path = tmp_path / "unicode.jsonl"
    first = observation(responses, profile=True)
    second = observation(responses, profile=True)
    assert first["event_id"] != second["event_id"]
    assert {**first, "event_id": second["event_id"]} == second
    literal, escaped = encoded(first), encoded(first, ascii=True)
    assert literal != escaped and b"\\ud83e\\uddea" in escaped
    path.write_bytes(literal + escaped + encoded(second) + escaped)
    events, actual = load_events(path)
    assert events == [first, second]
    assert actual == diagnostics(4, duplicates=[2, 4])
    result, report = cli(path, tmp_path)
    assert result.returncode == 1
    assert result.stdout == "partial: 2 valid events; 0 malformed lines; 0 conflicting event IDs\n"
    assert report["sources"]["fixture"]["top_queries"] == [{"value": QUERY, "count": 2}]
    assert report["synthetic_profile_events"] == 2


def test_malformed_neighbors_keep_exact_physical_line_numbers(responses, tmp_path):
    path = tmp_path / "adjacent.jsonl"
    good = observation(responses)
    other = observation(responses, UNKNOWN)
    bad_source = deepcopy(good)
    bad_source["context"]["source"] = "synthetic-but-unrecognized"
    path.write_bytes(
        b"[]\n" + encoded(good, ending=b"\r\n") + b"\xff\n{bad}\n\n"
        + encoded(bad_source) + encoded(other) + encoded(good, ascii=True) + b"null\n"
    )
    events, actual = load_events(path)
    assert events == [good, other]
    assert actual == diagnostics(9, malformed=[1, 3, 4, 5, 6, 9], duplicates=[8])
    result, report = cli(path, tmp_path)
    assert result.returncode == 1
    assert result.stdout == "partial: 2 valid events; 6 malformed lines; 0 conflicting event IDs\n"
    assert report["sources"]["fixture"]["event_count"] == 2


@pytest.mark.parametrize("ending,accepted", [(b"", False), (b"\r\n", True)])
def test_complete_json_requires_terminator_before_read_or_append(
    responses, tmp_path, ending, accepted,
):
    path = tmp_path / "framing.jsonl"
    first, second = observation(responses), observation(responses, UNKNOWN)
    snapshot = encoded(first, ending=ending)
    path.write_bytes(snapshot)
    events, actual = load_events(path)
    assert events == ([first] if accepted else [])
    assert actual == diagnostics(1, malformed=[] if accepted else [1])
    if accepted:
        append_event(path, second)
        assert read_event_bytes(path).startswith(snapshot)
        assert load_events(path) == ([first, second], diagnostics(2))
    else:
        with pytest.raises(ValueError, match="incomplete final line"):
            append_event(path, second)
        assert read_event_bytes(path) == snapshot
    result, report = cli(path, tmp_path)
    assert result.returncode == (0 if accepted else 1)
    expected = (
        "available: 2 valid events; 0 malformed lines; 0 conflicting event IDs\n"
        if accepted else
        "unavailable_no_events: 0 valid events; 1 malformed lines; 0 conflicting event IDs\n"
    )
    assert result.stdout == expected
    assert report["status"] == ("available" if accepted else "unavailable_no_events")


def test_unequal_synthetic_populations_never_change_observed_source_metrics(responses, tmp_path):
    path = tmp_path / "mixed.jsonl"
    append_event(path, observation(responses, source="observed_demo", latency=11, profile=True))
    append_event(path, observation(responses, UNKNOWN, "observed_traffic", latency=23))
    baseline = build_report(path)
    for source, query, count, latency in (
        ("mock", UNKNOWN, 3, 900), ("offline_evaluation", QUERY, 2, 800),
        ("fixture", UNKNOWN, 1, 700),
    ):
        for _ in range(count):
            append_event(path, observation(responses, query, source, latency, profile=True))
    result, report = cli(path, tmp_path)
    assert result.returncode == 0
    assert result.stdout == (
        "available: 8 valid events; 0 malformed lines; 0 conflicting event IDs\n"
    )
    assert report["diagnostics"] == diagnostics(8)
    assert report["data_completeness"] == "valid_snapshot"
    assert report["synthetic_profile_events"] == 7
    for source, count, rate, latency in (
        ("observed_demo", 1, 0, 11), ("observed_traffic", 1, 1, 23),
        ("mock", 3, 1, 900), ("offline_evaluation", 2, 0, 800), ("fixture", 1, 1, 700),
    ):
        group = report["sources"][source]
        assert group["event_count"] == count and group["zero_relevant_rate"] == rate
        assert group["measured_latency_ms"] == {
            "count": count, "p50": latency, "p95": latency, "max": latency,
        }
        if source.startswith("observed_"):
            assert group == baseline["sources"][source]
    assert report["cost"] == {"status": "unavailable", "reason": "No measured cost data supplied"}


def test_cli_replaces_partial_report_with_unavailable_tail_then_fresh_snapshot(responses, tmp_path):
    path = tmp_path / "transitions.jsonl"
    event = observation(responses, UNKNOWN)
    valid, tail = encoded(event), b'{"query":"\xd0'
    expected = [
        (valid + tail, 1, "partial", 1, diagnostics(2, malformed=[2])),
        (tail, 1, "unavailable_no_events", 0, diagnostics(1, malformed=[1])),
        (valid, 0, "available", 1, diagnostics(1)),
    ]
    for content, code, status, count, diag in expected:
        path.write_bytes(content)
        result, report = cli(path, tmp_path)
        assert result.returncode == code
        assert result.stdout == (
            f"{status}: {count} valid events; {diag['malformed_lines']} malformed lines; "
            "0 conflicting event IDs\n"
        )
        assert report["status"] == status and report["valid_event_count"] == count
        assert report["diagnostics"] == diag
        group = report["sources"]["fixture"]
        assert group["zero_relevant_rate"] == (1 if count else None)
        assert group["top_queries"] == ([{"value": UNKNOWN, "count": 1}] if count else [])


def test_real_cli_rejects_output_symlink_to_source_without_touching_evidence(responses, tmp_path):
    path = tmp_path / "evidence.jsonl"
    append_event(path, observation(responses))
    snapshot = read_event_bytes(path)
    alias = tmp_path / "alias.html"
    alias.symlink_to(path)
    result = subprocess.run(
        [sys.executable, "-m", "search.event_analytics", "--events", str(path),
         "--output", str(alias)], capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 2 and result.stdout == ""
    assert result.stderr.endswith("error: Input and output paths must be different\n")
    assert read_event_bytes(path) == snapshot and alias.is_symlink()
