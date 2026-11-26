"""Schema, actual fixture searches and local writer isolation (A1/A2)."""

import json
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import UTC, datetime, timedelta, timezone
from time import perf_counter

import pytest

from search import project_path
from search.event_analytics import build_report
from search.events import append_event, build_event, validate_event
from search.feed import parse_feed
from search.rank import search


@pytest.fixture(scope="module")
def products():
    return parse_feed(project_path("tests/fixtures/feed_sample.xml"))


def fixture_event(query, products):
    start = perf_counter()
    response = search(query, products)
    return build_event(
        query, response, (perf_counter() - start) * 1000, context={"source": "fixture"}
    )


def test_actual_fixture_searches_capture_relevance_not_padding(products, tmp_path):
    path = tmp_path / "events.jsonl"
    for query in ("крипто про csp 5.0", "Qzxv 9812?!"):
        append_event(path, fixture_event(query, products))
    good, failure = [json.loads(line) for line in path.read_text().splitlines()]
    for event in (good, failure):
        validate_event(event)
        assert event["observed_at"].endswith("Z")
        assert event["latency_ms"] > 0
        assert len(event["result_family_keys"]) >= 4
    assert good["observed_intent"] == "product"
    assert "alias" in good["query_mechanisms"]
    assert good["explicit_constraints"] == {"version": "5.0"}
    assert good["actual_relevant_count"] == 1
    assert failure["observed_intent"] == "unknown"
    assert failure["actual_relevant_count"] == 0
    assert all(not r["relevant"] for r in failure["result_observations"])
    group = build_report(path)["sources"]["fixture"]
    assert group["event_count"] == 2
    assert group["zero_relevant_events"] == 1
    assert group["clusters"]["unknown_intent"]["event_count"] == 1


def test_snapshots_do_not_mutate_or_alias_response_catalog_and_context(products):
    query = "крипто про csp 5.0"
    response = search(query, products)
    original = deepcopy(response)
    catalog = [p.to_dict() for p in products]
    context = {"source": "fixture", "synthetic_profile": {"synthetic": True, "os": ["Linux"]}}
    event = build_event(
        query,
        response,
        2,
        context=context,
        now=datetime(2026, 11, 26, 15, tzinfo=timezone(timedelta(hours=3))),
    )
    assert event["observed_at"] == "2026-11-26T12:00:00Z"
    event["explicit_constraints"]["version"] = "changed"
    event["result_observations"][0]["constraint_status"]["version"] = "changed"
    event["context"]["synthetic_profile"]["os"].append("changed")
    assert context["synthetic_profile"]["os"] == ["Linux"]
    assert response == original
    assert [p.to_dict() for p in products] == catalog
    assert search(query, products) == original


def test_concurrent_writers_and_interleaved_snapshots(products, tmp_path):
    base = fixture_event("Qzxv 9812?!", products)
    path = tmp_path / "concurrent.jsonl"
    other = tmp_path / "other.jsonl"
    from uuid import uuid4

    def write(number):
        event = deepcopy(base)
        event.update(event_id=str(uuid4()), query=f"local {number}\nsecond line")
        append_event(path, event)
        report = build_report(path)
        assert report["status"] == "available"
        assert report["diagnostics"]["malformed_lines"] == 0
        assert report["valid_event_count"] >= 1
        return event["event_id"]

    with ThreadPoolExecutor(max_workers=8) as pool:
        ids = list(pool.map(write, range(64)))
    rows = [json.loads(line) for line in path.read_bytes().splitlines()]
    assert len(rows) == len(ids) == 64
    assert {r["event_id"] for r in rows} == set(ids)
    append_event(other, base)
    assert len(other.read_bytes().splitlines()) == 1
    assert len(path.read_bytes().splitlines()) == 64


@pytest.mark.parametrize(
    "changes",
    [
        {"schema_version": True},
        {"event_id": "bad"},
        {"query": None},
        {"observed_at": "2026-11-26"},
        {"observed_intent": []},
        {"query_mechanisms": "alias"},
        {"explicit_constraints": []},
        {"actual_relevant_count": True},
        {"actual_relevant_count": -1},
        {"latency_ms": float("nan")},
        {"latency_ms": 10**1000},
        {"latency_ms": -1},
        {"latency_ms": True},
        {"context": {"source": "invented"}},
        {"context": {"source": "fixture", "synthetic_profile": {"synthetic": False}}},
        {"result_family_keys": []},
        {"missing_targets": ["invented"]},
        {"unexpected": "field"},
    ],
)
def test_invalid_event_rejected_before_any_write(products, tmp_path, changes):
    event = fixture_event("Qzxv 9812?!", products)
    event.update(changes)
    path = tmp_path / "new" / "events.jsonl"
    with pytest.raises(ValueError):
        append_event(path, event)
    assert not path.parent.exists()


def test_rejected_append_leaves_existing_log_and_truncated_evidence_unchanged(products, tmp_path):
    event = fixture_event("Qzxv 9812?!", products)
    path = tmp_path / "events.jsonl"
    append_event(path, event)
    original = path.read_bytes()
    with pytest.raises(ValueError):
        append_event(path, {})
    assert path.read_bytes() == original
    path.write_bytes(b'{"truncated":')
    with pytest.raises(ValueError, match="incomplete"):
        append_event(path, event)
    assert path.read_bytes() == b'{"truncated":'


def test_builder_requires_real_complete_matching_response(products):
    response = search("сервер", products)
    for broken in (
        {},
        {**response, "query": "other"},
        {**response, "relevant_count": None},
        {**response, "results": [{}]},
    ):
        with pytest.raises(ValueError):
            build_event("сервер", broken, 1)
    for elapsed in (None, -1, float("inf")):
        with pytest.raises(ValueError):
            build_event("сервер", response, elapsed)
    with pytest.raises(ValueError):
        build_event("сервер", response, 1, now=datetime(2026, 11, 26))
    assert build_event("сервер", response, 0, now=datetime.now(UTC))["context"] == {
        "source": "observed_demo"
    }


def test_missing_constraint_status_is_explicitly_unknown(products):
    response = search("крипто про csp 5.0", products)
    response["results"][0]["constraint_status"] = {}
    event = build_event(response["query"], response, 1, context={"source": "fixture"})
    assert event["result_observations"][0]["constraint_status"] == {"version": "unknown"}


def test_non_utf8_and_recursive_values_rejected_before_write(products, tmp_path):
    event = fixture_event("Qzxv 9812?!", products)
    event["query"] = "\ud800"
    path = tmp_path / "events.jsonl"
    with pytest.raises(ValueError, match="UTF-8"):
        append_event(path, event)
    assert not path.exists()
    event["explicit_constraints"]["recursive"] = event
    with pytest.raises(ValueError):
        append_event(path, event)
    assert not path.exists()
