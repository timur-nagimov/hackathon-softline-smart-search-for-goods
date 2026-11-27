"""HTTP acceptance using real feed products and explicitly synthetic local observations."""

import json
import pickle
from datetime import UTC, datetime
from html import escape

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from lxml import html

from search import project_path
from search.agent.business import build_report, render_html
from search.agent.business_routes import build_business_router
from search.events import append_event, build_event
from search.feed import parse_feed
from search.rank import search


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.delenv("SEARCH_LLM_API_KEY", raising=False)

    def forbidden(*args, **kwargs):
        pytest.fail("Business HTTP reports must not call a provider or the network")

    monkeypatch.setattr("search.agent.llm.get_provider", forbidden)
    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", forbidden)


@pytest.fixture(scope="module")
def parsed_feed():
    # Only the bytes are shared; parsing is the slow part (157 ms vs 26 ms CPU).
    return pickle.dumps(parse_feed(project_path("tests/fixtures/feed_sample.xml")))


@pytest.fixture
def products(parsed_feed):
    # Every test gets its own objects, exactly as a fresh parse returns them.
    return pickle.loads(parsed_feed)


def client_for(products, **configuration):
    app = FastAPI()
    app.state.products = products
    app.include_router(build_business_router(**configuration))
    return TestClient(app)


def record(path, products, query, *, source="fixture", failure=False):
    response = search(query, products)
    if failure:
        # Deliberately authored failed-search observation, not measured traffic.
        response = {**response, "results": [], "relevant_count": 0}
    event = build_event(query, response, 12, context={"source": source},
                        now=datetime(2026, 11, 27, tzinfo=UTC))
    append_event(path, event)
    return event


def test_a1_real_report_and_same_escaped_html_offline(tmp_path, products):
    path = tmp_path / "demo.jsonl"
    xss = '<script>alert("business")</script><img src=x onerror=alert(1)>'
    for query in ("астра линукс", "astra linux", "Adobe InCopi",
                  "несуществующий квантовый офис", xss):
        record(path, products, query, failure=True)
    record(path, products, "anydesk", source="mock")
    expected = build_report(path, products)
    with client_for(products, events_path=path) as client:
        response = client.get("/agent/business/report")
        page = client.get("/agent/business")
    assert response.status_code == page.status_code == 200
    assert response.json() == expected
    assert response.headers["content-type"].startswith("application/json")
    assert page.headers["content-type"].startswith("text/html")
    assert expected["source_counts"] == [
        {"value": "fixture", "count": 5}, {"value": "mock", "count": 1}]
    assert expected["analyst"]["clusters"]
    [proposal] = expected["content_manager"]["alias_proposals"]
    assert proposal["query_term"] == "adobe incopi"
    assert proposal["target_product_keys"] == [products[0].product_key]
    assert expected["content_manager"]["catalogue_gaps"]
    assert expected["product_manager"]["mock"]["vendors"]
    assert expected["ecom"]["baseline_model"]["assumptions"]
    assert page.text == render_html(expected)
    document = html.fromstring(page.text)
    for key in ("analyst", "content_manager", "product_manager", "ecom", "source_counts"):
        payload = document.get_element_by_id(key).find("pre").text
        assert json.loads(payload) == expected[key]
    examples = [example["value"] for cluster in response.json()["analyst"]["clusters"]
                for example in cluster["examples"]]
    assert xss in examples
    assert "&lt;script&gt;" in page.text and xss not in page.text
    assert document.xpath("//script | //img | //*[@onerror]") == []


@pytest.mark.parametrize("endpoint", ["/agent/business", "/agent/business/report"])
def test_a2_unconfigured_has_recording_guidance_and_no_fixture_demand(products, endpoint):
    with client_for(products) as client:
        response = client.get(endpoint)
    assert response.status_code == 503
    marker = "No events log configured" if endpoint.endswith("report") else "SEARCH_BUSINESS_EVENTS"
    for text in (marker, "build_event", "append_event", "fixture", "mock"):
        assert text in response.text
    assert "baseline_model" not in response.text
    assert "event_count" not in response.text


@pytest.mark.parametrize("kind", ["missing", "directory", "empty", "malformed", "bad_source"])
def test_a2_bad_configured_logs_are_controlled(tmp_path, products, kind):
    path = tmp_path / "events.jsonl"
    if kind == "directory":
        path.mkdir()
    elif kind == "empty":
        path.touch()
    elif kind == "malformed":
        path.write_bytes(b"not-json\n\xff\n")
    elif kind == "bad_source":
        event = record(path, products, "anydesk")
        event["context"]["source"] = '<script src="file:///private/input">'
        path.write_text(json.dumps(event) + "\n", encoding="utf-8")
    expected_status = 422 if kind in {"malformed", "bad_source"} else 503
    with client_for(products, events_path=path) as client:
        response = client.get("/agent/business/report")
        page = client.get("/agent/business")
    assert response.status_code == page.status_code == expected_status
    report = response.json()
    assert report["status"] != "available"
    assert report.get("product_manager", {}) == {}
    assert report.get("source_counts", []) == []
    assert "build_event" in report["guidance"] and "append_event" in page.text
    if kind in {"malformed", "bad_source"}:
        assert report["diagnostics"]["malformed_lines"] > 0
    assert "<script" not in page.text


@pytest.mark.parametrize("invalidity", ["malformed", "bad_source", "duplicate", "conflict"])
def test_a2_partial_logs_keep_diagnostics_with_non_success_status(tmp_path, products, invalidity):
    path = tmp_path / "partial.jsonl"
    record(path, products, "anydesk")
    event = record(path, products, "astra linux", source="mock", failure=True)
    if invalidity == "bad_source":
        event["context"]["source"] = "unlabelled"
    elif invalidity == "conflict":
        event["query"] = "different request"
    with path.open("a", encoding="utf-8") as stream:
        stream.write("broken\n" if invalidity == "malformed" else json.dumps(event) + "\n")
    with client_for(products, events_path=path) as client:
        response = client.get("/agent/business/report")
        page = client.get("/agent/business")
    assert response.status_code == page.status_code == 422
    assert response.json()["status"] == "partial"
    assert response.json()["product_manager"]["fixture"]["event_count"] == 1
    assert "build_event" in page.text


def test_a2_request_cannot_select_inputs_and_each_app_keeps_configuration(tmp_path, products):
    configured, other = tmp_path / "configured.jsonl", tmp_path / "other.jsonl"
    record(configured, products, "anydesk")
    record(other, products, "secret-other-query", source="mock", failure=True)
    with client_for(products, events_path=configured) as client:
        response = client.get("/agent/business/report", params={
            "events_path": str(other), "path": str(other), "knowledge_dir": str(tmp_path)})
        assert response.status_code == 200
        assert response.json() == build_report(configured, products)
        assert "secret-other-query" not in client.get(
            "/agent/business", params={"events": str(other)}).text
        posted = client.post("/agent/business/report", json={"events_path": str(other)})
        assert posted.status_code == 405
        assert client.get("/agent/business/report/other.jsonl").status_code == 404
    with client_for(products) as client:
        response = client.get("/agent/business/report", params={"events_path": str(other)})
        assert response.status_code == 503


def test_a2_reads_current_events_and_application_catalogue(tmp_path, products):
    path = tmp_path / "current.jsonl"
    record(path, products, "anydesk")
    with client_for(products, events_path=path) as client:
        first = client.get("/agent/business/report").json()
        assert first["product_manager"]["fixture"]["vendors"]
        client.app.state.products = []
        record(path, products, "astra linux", failure=True)
        second = client.get("/agent/business/report").json()
        assert second == build_report(path, [])
        assert second["product_manager"]["fixture"]["event_count"] == 2
        assert second["product_manager"]["fixture"]["vendors"] == []
        path.unlink()
        assert client.get("/agent/business/report").status_code == 503


@pytest.mark.parametrize("kind", ["missing", "yaml", "schema"])
def test_a2_broken_knowledge_input_has_controlled_failure(tmp_path, products, kind):
    path = tmp_path / "events.jsonl"
    record(path, products, "anydesk")
    knowledge = tmp_path / "knowledge"
    if kind != "missing":
        knowledge.mkdir()
        (knowledge / "aliases.yaml").write_text("[broken" if kind == "yaml" else "[]")
    with client_for(products, events_path=path, knowledge_dir=knowledge) as client:
        report = client.get("/agent/business/report")
        page = client.get("/agent/business")
    assert report.status_code == page.status_code == 503
    assert "Cannot build report" in report.json()["reason"]
    assert str(tmp_path) not in report.text
    assert "product_manager" not in report.json()


def sourced_alias(knowledge, effective_on):
    knowledge.mkdir()
    (knowledge / "aliases.yaml").write_text(f"""schema_version: 1
entries:
  - type: alias
    source: review-alias
    target: 'group:121231'
    direction: source_to_target
    source_url: 'https://example.org/vendor'
    verified_on: '2026-11-27'
    verified_by: review
    evidence_status: sourced
    scope: identity
    note: 'Deliberately authored review input'
    effective_on: {effective_on}
""", encoding="utf-8")


@pytest.mark.parametrize("effective_on", ["2026-11-27", "2026-11-27T10:00:00Z", ".nan"])
def test_a2_non_json_knowledge_values_fail_controlled_in_both_views(
    tmp_path, products, effective_on
):
    path = tmp_path / "events.jsonl"
    record(path, products, "review-aliaz", failure=True)
    sourced_alias(tmp_path / "knowledge", effective_on)
    # The default client re-raises server errors, so an escape would fail here.
    with client_for(products, events_path=path, knowledge_dir=tmp_path / "knowledge") as client:
        report = client.get("/agent/business/report")
        page = client.get("/agent/business")
    assert report.status_code == page.status_code == 503
    assert report.json()["status"] == "unavailable"
    assert "not valid JSON" in report.json()["reason"]
    assert "build_event" in report.json()["guidance"] and "append_event" in page.text
    assert "quote dates" in page.text
    assert "product_manager" not in report.json() and "review-alias" not in page.text
    assert str(tmp_path) not in report.text + page.text


def test_a2_quoted_knowledge_date_control_reports_alias_evidence(tmp_path, products):
    path = tmp_path / "events.jsonl"
    record(path, products, "review-aliaz", failure=True)
    sourced_alias(tmp_path / "knowledge", "'2026-11-27'")
    expected = build_report(path, products, knowledge_dir=tmp_path / "knowledge")
    with client_for(products, events_path=path, knowledge_dir=tmp_path / "knowledge") as client:
        report = client.get("/agent/business/report")
        page = client.get("/agent/business")
    assert report.status_code == page.status_code == 200
    assert report.json() == expected and page.text == render_html(expected)
    [proposal] = expected["content_manager"]["alias_proposals"]
    assert proposal["target_product_keys"] == ["group:121231"]
    assert {"from": "review-alias", "effective_on": "2026-11-27"}.items() <= (
        proposal["evidence"][0].items())


def test_a2_missing_app_catalogue_is_controlled(tmp_path, products):
    path = tmp_path / "events.jsonl"
    record(path, products, "anydesk")
    app = FastAPI()
    app.include_router(build_business_router(events_path=path))
    with TestClient(app) as client:
        response = client.get("/agent/business/report")
    assert response.status_code == 503
    assert "app.state.products" in response.json()["reason"]


def test_a2_error_html_never_exposes_raw_exception(tmp_path, products, monkeypatch):
    path = tmp_path / "events.jsonl"
    path.touch()
    raw_error = '<script>alert("secret path")</script>'

    def failed(*args, **kwargs):
        raise ValueError(raw_error)

    monkeypatch.setattr("search.agent.business_routes.build_report", failed)
    with client_for(products, events_path=path) as client:
        response = client.get("/agent/business/report")
        page = client.get("/agent/business")
    assert response.status_code == page.status_code == 503
    assert raw_error not in response.text and escape(raw_error) not in page.text
    assert "ValueError" in page.text


def test_a2_unreadable_log_returns_input_diagnostics(tmp_path, products, monkeypatch):
    path = tmp_path / "events.jsonl"
    path.touch()

    def denied(*args):
        raise PermissionError("private path")

    monkeypatch.setattr("search.event_analytics.read_event_bytes", denied)
    with client_for(products, events_path=path) as client:
        response = client.get("/agent/business/report")
        page = client.get("/agent/business")
    assert response.status_code == page.status_code == 503
    report = response.json()
    assert report["diagnostics"]["input_status"] == "unavailable"
    assert report["diagnostics"]["error"] == "PermissionError"
    assert report["product_manager"] == {} and report["source_counts"] == []
    assert "private path" not in page.text


def test_a2_relative_configuration_is_independent_of_cwd(tmp_path, products, monkeypatch):
    record(tmp_path / "events.jsonl", products, "anydesk")
    knowledge = project_path("knowledge")
    # Set the existing path resolver's root as a deployed application would.
    monkeypatch.setattr("search.PROJECT_ROOT", tmp_path)
    working = tmp_path / "different-cwd"
    working.mkdir()
    monkeypatch.chdir(working)
    with client_for(products, events_path="events.jsonl",
                    knowledge_dir=knowledge) as client:
        response = client.get("/agent/business/report")
    assert response.status_code == 200
    assert response.json() == build_report(tmp_path / "events.jsonl", products,
                                           knowledge_dir=knowledge)
