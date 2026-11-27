"""Real search/CLI diagnosis with empty, corrupt and failing controls (A1/A2)."""

import json
import subprocess
import sys
from html import unescape
from html.parser import HTMLParser
from itertools import permutations

import pytest

from search import project_path
from search.event_analytics import build_report, main, render_html
from search.events import append_event, build_event
from search.feed import parse_feed
from search.rank import search


@pytest.fixture(scope="module")
def products():
    return parse_feed(project_path("tests/fixtures/feed_sample.xml"))


def record(path, query, products, source="fixture", elapsed=12):
    event = build_event(query, search(query, products), elapsed, context={"source": source})
    append_event(path, event)
    return event


def test_real_failure_clusters_and_catalog_gaps_exclude_padding(products, tmp_path):
    path = tmp_path / "events.jsonl"
    missing = "Microsoft Office 2021 для дома и бизнеса"
    record(path, missing, products)
    record(path, "AnyDesk на 999 устройств", products)
    record(path, "крипто про csp 5.0", products)
    # Novel impossible version: identity retrieval succeeds but the SKU conflicts.
    record(path, "КриптоПро CSP 99.0", products)
    report = build_report(path)
    group = report["sources"]["fixture"]
    assert group["event_count"] == 4
    assert group["zero_relevant_events"] == 1
    assert group["clusters"]["missing_target"]["queries"] == [{"value": missing, "count": 1}]
    assert group["clusters"]["constraint_unknown"]["event_count"] == 1
    assert group["clusters"]["constraint_conflict"]["event_count"] == 1
    assert {
        tuple((g["target"], g["requirement"], g["status"])) for g in group["source_catalog_gaps"]
    } == {
        (missing.lower(), "identity", "missing_target"),
        ("group:306539", "devices", "unknown"),
        ("group:22268", "version", "conflict"),
    }
    assert {row["value"] for row in group["explicit_requirements"]} >= {
        "year",
        "devices",
        "version",
        "unavailable_identity",
    }
    assert group["measured_latency_ms"] == {"count": 4, "p50": 12, "p95": 12, "max": 12}
    assert report["cost"]["status"] == "unavailable"


def test_sources_are_separate_and_no_traffic_is_invented(products, tmp_path):
    path = tmp_path / "events.jsonl"
    for source in ("fixture", "mock", "offline_evaluation", "observed_demo", "observed_traffic"):
        record(path, "Qzxv 9812?!", products, source=source)
    record(path, "сервер", products, source="observed_demo", elapsed=42)
    report = build_report(path)
    assert report["valid_event_count"] == 6
    assert report["sources"]["observed_demo"]["event_count"] == 2
    assert report["sources"]["observed_traffic"]["event_count"] == 1
    assert report["sources"]["observed_demo"]["zero_relevant_rate"] == 0.5
    for source in ("fixture", "mock", "offline_evaluation"):
        assert report["sources"][source]["event_count"] == 1
    assert "revenue" not in report and "orders" not in report


@pytest.mark.parametrize(
    "content,malformed", [(b"", 0), (b"\n{bad}\nnull\n", 2), (b'{"truncated":', 1), (b"\xff\n", 1)]
)
def test_empty_and_malformed_controls_never_inherit_success(tmp_path, products, content, malformed):
    path = tmp_path / "events.jsonl"
    record(path, "сервер", products)
    assert build_report(path)["valid_event_count"] == 1
    path.write_bytes(content)
    report = build_report(path)
    assert report["status"] == "unavailable_no_events"
    assert report["valid_event_count"] == 0
    assert report["diagnostics"]["malformed_lines"] == malformed
    for group in report["sources"].values():
        assert group["status"] == "unavailable_no_events"
        assert group["zero_relevant_rate"] is None
        assert group["top_queries"] == []
        assert group["measured_latency_ms"]["p95"] is None
    assert "Unavailable" in render_html(report)


def test_partial_duplicate_and_failing_only_controls(products, tmp_path):
    path = tmp_path / "events.jsonl"
    event = record(path, "Qzxv 9812?!", products)
    with path.open("ab") as stream:
        stream.write(b"{bad}\n")
    append_event(path, event)
    report = build_report(path)
    assert report["status"] == "partial"
    assert report["data_completeness"] == "incomplete"
    assert report["valid_event_count"] == 1
    assert report["diagnostics"]["malformed_lines"] == 1
    assert report["diagnostics"]["duplicate_events"] == 1
    assert report["sources"]["fixture"]["zero_relevant_rate"] == 1
    assert report["diagnostics"]["issues"] == [
        {"line": 2, "kind": "malformed"},
        {"line": 3, "kind": "duplicate_event_id"},
    ]


def test_standalone_report_escapes_hostile_query_constraints_and_profile(products, tmp_path):
    query = '<script>alert("query")</script><img src=x onerror=alert(1)>'
    path = tmp_path / "events.jsonl"
    event = build_event(
        query,
        search(query, products),
        1,
        context={"source": "mock", "synthetic_profile": {"synthetic": True, "name": query}},
    )
    # Synthetic hostile JSON values exercise all report text surfaces, including gaps.
    event["explicit_constraints"] = {query: query, "unavailable_identity": query}
    event["missing_targets"] = [query]
    for row in event["result_observations"]:
        row["constraint_status"] = {query: "unknown"}
    append_event(path, event)
    html = render_html(build_report(path))
    assert query not in html
    assert "&lt;script&gt;" in html
    assert 'src="http' not in html

    class InertParser(HTMLParser):
        def handle_starttag(self, tag, attrs):
            assert tag not in {"script", "img", "iframe", "object", "a"}
            assert not any(name.startswith("on") for name, _ in attrs)

    InertParser().feed(html)
    assert build_report(path)["synthetic_profile_events"] == 1


def test_real_cli_recomputes_available_empty_malformed_and_missing_controls(products, tmp_path):
    path = tmp_path / "events.jsonl"
    output, json_output = tmp_path / "report.html", tmp_path / "report.json"
    record(path, "крипто про csp 5.0", products)
    record(path, "Qzxv 9812?!", products)
    command = [
        sys.executable,
        "-m",
        "search.event_analytics",
        "--events",
        str(path),
        "--output",
        str(output),
        "--json-output",
        str(json_output),
    ]
    for content, code, status, count in (
        (path.read_bytes(), 0, "available", 2),
        (b"", 1, "unavailable_no_events", 0),
        (b"{bad}\n", 1, "unavailable_no_events", 0),
    ):
        path.write_bytes(content)
        result = subprocess.run(command, capture_output=True, text=True, timeout=30)
        assert result.returncode == code, result.stderr
        assert status in result.stdout
        assert output.read_text().startswith("<!doctype html>")
        report = json.loads(json_output.read_text())
        assert report["status"] == status
        assert report["valid_event_count"] == count
    path.unlink()
    assert subprocess.run(command, capture_output=True, timeout=30).returncode == 1
    assert json.loads(json_output.read_text())["diagnostics"]["input_status"] == "unavailable"


def test_cli_refuses_to_overwrite_its_evidence(tmp_path):
    path = tmp_path / "events.jsonl"
    path.write_bytes(b"original evidence")
    with pytest.raises(SystemExit) as error:
        main(["--events", str(path), "--output", str(path)])
    assert error.value.code == 2
    assert path.read_bytes() == b"original evidence"


def test_semantic_corruption_is_diagnosed_and_valid_evidence_preserved(products, tmp_path):
    path = tmp_path / "events.jsonl"
    event = record(path, "Qzxv 9812?!", products)
    huge_latency = {**event, "latency_ms": 10**1000}
    non_utf8_query = {**event, "query": "\ud800"}
    duplicate_key = json.dumps(event)[:-1] + ', "actual_relevant_count": 999}'
    with path.open("ab") as stream:
        for line in (json.dumps(huge_latency), json.dumps(non_utf8_query), duplicate_key):
            stream.write((line + "\n").encode("utf-8"))
    report = build_report(path)
    assert report["status"] == "partial"
    assert report["valid_event_count"] == 1
    assert report["diagnostics"]["malformed_lines"] == 3
    assert report["sources"]["fixture"]["zero_relevant_rate"] == 1


def mock_event(query, *, relevant=True, latency=100):
    response = {
        "query": query,
        "understanding": {"intent": "product", "mechanisms": ["exact"], "constraints": {}},
        "results": [{"product_key": "mock:office", "relevant": relevant, "constraint_status": {}}],
        "relevant_count": int(relevant),
    }
    return build_event(query, response, latency, context={"source": "mock"})


def conflicting_report(tmp_path, lines):
    log, html, output = (tmp_path / name for name in ("events.jsonl", "report.html", "report.json"))
    snapshot = ("\n".join(lines) + "\n").encode()
    log.write_bytes(snapshot)
    cli = subprocess.run(
        [sys.executable, "-m", "search.event_analytics", "--events", str(log),
         "--output", str(html), "--json-output", str(output)],
        capture_output=True, text=True, timeout=30,
    )
    assert cli.returncode == 1, cli.stderr
    assert log.read_bytes() == snapshot
    return json.loads(output.read_text()), unescape(html.read_text())


@pytest.mark.parametrize("order", list(permutations(range(3))))
def test_conflicting_outcomes_have_no_influence_in_any_input_order(tmp_path, order):
    success = mock_event("ambiguous retry", latency=10)
    failure = mock_event(success["query"], relevant=False, latency=1000)
    failure.update(event_id=success["event_id"], observed_at=success["observed_at"])
    measured = mock_event("retained search")
    events = [success, failure, measured]
    lines = [json.dumps(events[i]) for i in order]
    report, html = conflicting_report(tmp_path, lines)
    assert report["status"] == "partial"
    assert report["data_completeness"] == "incomplete"
    assert report["valid_event_count"] == 1
    group = report["sources"]["mock"]
    assert group["event_count"] == 1
    assert group["zero_relevant_rate"] == 0
    assert group["measured_latency_ms"] == {"count": 1, "p50": 100, "p95": 100, "max": 100}
    assert group["top_queries"] == [{"value": measured["query"], "count": 1}]
    involved = [line for line, i in enumerate(order, 1) if i != 2]
    diagnostics = report["diagnostics"]
    assert diagnostics["conflicting_event_ids"] == 1
    assert diagnostics["conflicting_event_lines"] == 2
    assert diagnostics["duplicate_events"] == 0
    assert diagnostics["conflicts"] == [{"event_id": success["event_id"], "lines": involved}]
    assert diagnostics["issues"] == [{"line": n, "kind": "conflicting_event_id"} for n in involved]
    assert success["event_id"] in html and "conflicting_event_id" in html
    assert measured["query"] in html and success["query"] not in html


def test_mixed_retries_and_conflicts_preserve_independent_searches(tmp_path):
    good = mock_event("same text submitted twice")
    good["context"]["synthetic_profile"] = {"synthetic": True, "segment": {"b": 2, "a": 1}}
    independent = {**good, "event_id": mock_event(good["query"])["event_id"]}
    first = mock_event("unproven source")
    other_source = {**first, "context": {"source": "offline_evaluation"}}
    second = mock_event("unproven profile")
    second["context"]["synthetic_profile"] = {"synthetic": True, "filters": {"enabled": True}}
    other_profile = {**second, "context": {
        "source": "mock", "synthetic_profile": {"synthetic": True, "filters": {"enabled": 1}},
    }}
    # An invalid record sharing an otherwise sound ID stays a malformed line, not a conflict.
    malformed = {**good, "latency_ms": -1}
    events = [first, good, second, good, first, other_source, independent,
              other_profile, other_source, malformed, good]
    lines = [json.dumps(event, sort_keys=(i % 2 == 1)) for i, event in enumerate(events)]
    # Different member order and whitespace still represent the same event, including profile.
    lines[3] = json.dumps(good, sort_keys=True, separators=(",", ":"))
    lines[10] = json.dumps(good)
    report, html = conflicting_report(tmp_path, lines)
    assert report["valid_event_count"] == report["synthetic_profile_events"] == 2
    assert report["sources"]["mock"]["top_queries"] == [{"value": good["query"], "count": 2}]
    assert report["sources"]["offline_evaluation"]["event_count"] == 0
    assert first["query"] not in html and second["query"] not in html
    diagnostics = report["diagnostics"]
    assert diagnostics["conflicting_event_lines"] == 6
    assert diagnostics["conflicting_event_ids"] == 2
    assert diagnostics["malformed_lines"] == 1
    assert diagnostics["duplicate_events"] == 2
    assert diagnostics["conflicts"] == sorted([
        {"event_id": first["event_id"], "lines": [1, 5, 6, 9]},
        {"event_id": second["event_id"], "lines": [3, 8]},
    ], key=lambda item: item["event_id"])
    assert [(issue["line"], issue["kind"]) for issue in diagnostics["issues"]] == [
        (1, "conflicting_event_id"), (3, "conflicting_event_id"), (4, "duplicate_event_id"),
        (5, "conflicting_event_id"), (6, "conflicting_event_id"), (8, "conflicting_event_id"),
        (9, "conflicting_event_id"), (10, "malformed"), (11, "duplicate_event_id"),
    ]


def test_only_conflicting_identity_leaves_all_source_metrics_unavailable(tmp_path):
    original = mock_event("only observation", relevant=False)
    competing = {**original, "latency_ms": 42}
    report, html = conflicting_report(tmp_path, [json.dumps(e) for e in (original, competing)])
    assert report["status"] == "unavailable_no_events"
    assert report["data_completeness"] == "incomplete"
    assert report["valid_event_count"] == 0
    assert report["diagnostics"]["conflicting_event_lines"] == 2
    assert report["diagnostics"]["duplicate_events"] == 0
    for group in report["sources"].values():
        assert group["status"] == "unavailable_no_events"
        assert group["zero_relevant_rate"] is None
        assert group["measured_latency_ms"] == {"count": 0, "p50": None, "p95": None, "max": None}
    assert original["event_id"] in html and original["query"] not in html


def test_retry_compares_json_numbers_before_binary_rounding(tmp_path):
    event = mock_event("numeric retry", latency=10)
    line = json.dumps(event)
    token = '"latency_ms": 10'
    assert token in line
    report, _ = conflicting_report(tmp_path, [line, line.replace(token, '"latency_ms": 1.00e1')])
    assert report["valid_event_count"] == report["diagnostics"]["duplicate_events"] == 1
    # The second original measurement rounds to 10 when decoded as a Python float.
    changed = line.replace(token, '"latency_ms": 10.00000000000000001')
    report, _ = conflicting_report(tmp_path, [line, changed])
    assert report["valid_event_count"] == 0
    assert report["diagnostics"]["conflicting_event_lines"] == 2
