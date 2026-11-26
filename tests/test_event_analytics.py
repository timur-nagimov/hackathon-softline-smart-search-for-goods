"""Real search/CLI diagnosis with empty, corrupt and failing controls (A1/A2)."""

import json
import subprocess
import sys
from html.parser import HTMLParser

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
    "content,malformed", [(b"", 0), (b"\n{bad}\nnull\n", 3), (b'{"truncated":', 1), (b"\xff\n", 1)]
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
