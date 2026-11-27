"""Tiny synthetic API observations; never production traffic or shared log writes."""

import json
import logging
import runpy
import sys
from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

from search.api import create_app
from search.context import apply_context
from search.events import validate_event
from search.models import Product, Variant


@pytest.fixture
def products():
    catalog = []
    for key, name in (
        ("22268", "КриптоПро CSP 5.0"),
        ("306539", "AnyDesk"),
        ("121231", "Astra Linux Special Edition"),
        ("synthetic-a", "Synthetic editor"),
        ("synthetic-b", "Synthetic backup"),
    ):
        variants = [Variant(
            sku=f"synthetic-{key}-5", name=f"{name} версия 5.0",
            url=f"https://example.test/synthetic/{key}/5", price=100, available=True,
            params=[{"name": "Версия", "value": "5.0", "unit": None}],
        )]
        if key == "22268":
            variants.insert(0, Variant(
                sku="synthetic-crypto-4", name="КриптоПро CSP 4.0",
                url="https://example.test/synthetic/crypto/4", price=50, available=True,
                params=[{"name": "Версия", "value": "4.0", "unit": None}],
            ))
        catalog.append(Product(
            product_key=f"group:{key}", name=name, variants=variants,
            min_price=min(v.price for v in variants), available=True,
        ))
    return catalog


@pytest.fixture(autouse=True)
def isolated_environment(monkeypatch):
    monkeypatch.delenv("SEARCH_EVENT_LOG", raising=False)


def rows(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_actual_api_events_and_module_cli_reconstruct_observations(products, tmp_path, monkeypatch):
    target = tmp_path / "events.jsonl"
    queries = ["крипто про csp 5.0", "Qzxv 9812?! + &\nsecond line", ""]
    responses = []
    with TestClient(create_app(
        products=products, event_log=target, event_source="fixture",
    )) as client:
        for query in queries:
            response = client.get("/search", params={"q": query})
            assert response.status_code == 200
            responses.append(response.json())
    observations = rows(target)
    assert len(observations) == len(queries)
    assert len({e["event_id"] for e in observations}) == len(queries)
    for event, response, query in zip(observations, responses, queries, strict=True):
        validate_event(event)
        assert event["query"] == response["query"] == query
        assert event["observed_intent"] == response["understanding"]["intent"]
        assert event["explicit_constraints"] == response["understanding"]["constraints"]
        assert event["query_mechanisms"] == response["understanding"]["mechanisms"]
        assert event["actual_relevant_count"] == response["relevant_count"]
        assert event["result_family_keys"] == [r["product_key"] for r in response["results"]]
        assert [r["relevant"] for r in event["result_observations"]] == [
            r["relevant"] for r in response["results"]
        ]
        assert event["latency_ms"] > 0
        assert event["context"] == {"source": "fixture"}
        assert "variants" not in json.dumps(event)
    assert observations[0]["actual_relevant_count"] == 1
    assert observations[1]["actual_relevant_count"] == 0
    assert len(observations[1]["result_family_keys"]) >= 4

    original = target.read_bytes()
    output, report_path = tmp_path / "report.html", tmp_path / "report.json"
    monkeypatch.setattr(sys, "argv", [
        "search.event_analytics", "--events", str(target), "--output", str(output),
        "--json-output", str(report_path),
    ])
    with pytest.raises(SystemExit) as exited:
        runpy.run_module("search.event_analytics", run_name="__main__")
    assert exited.value.code == 0
    report = json.loads(report_path.read_text())
    assert report["valid_event_count"] == len(queries)
    group = report["sources"]["fixture"]
    assert group["event_count"] == len(queries)
    assert group["zero_relevant_events"] == sum(r["relevant_count"] == 0 for r in responses)
    assert group["measured_latency_ms"]["max"] == max(e["latency_ms"] for e in observations)
    assert report["sources"]["observed_demo"]["event_count"] == 0
    assert "valid events: 3" in output.read_text()
    assert target.read_bytes() == original


def test_default_and_disabled_logging_preserve_response_and_selected_sku(
    products, tmp_path, monkeypatch,
):
    target = tmp_path / "events.jsonl"
    query = "крипто про csp 5.0"
    attempted = []
    with monkeypatch.context() as guard:
        guard.setattr("search.api.append_event", lambda *args: attempted.append(args))
        with TestClient(create_app(products=products)) as client:
            original = client.get("/search", params={"q": query}).json()
    assert attempted == []
    assert not target.exists()
    monkeypatch.setenv("SEARCH_EVENT_LOG", str(tmp_path / "forbidden.jsonl"))
    with TestClient(create_app(products=products, event_log="")) as client:
        assert client.get("/search", params={"q": query}).json() == original
    assert not (tmp_path / "forbidden.jsonl").exists()
    with TestClient(create_app(products=products, event_log=target)) as client:
        assert client.get("/search", params={"q": query}).json() == original
        selected = original["results"][0]
        assert selected["selected_sku"] == "synthetic-22268-5"
        evidence = client.get("/variant-badges", params={
            "product_key": selected["product_key"], "sku": "synthetic-crypto-4", "q": query,
        }).json()
        assert evidence["constraint_status"]["version"] == "conflict"
        client.get("/suggest", params={"q": "фыек"}).raise_for_status()
    assert len(rows(target)) == 1
    assert rows(target)[0]["context"] == {"source": "observed_demo"}
    assert not (tmp_path / "forbidden.jsonl").exists()


def test_environment_opt_in_and_explicit_path_precedence(products, tmp_path, monkeypatch):
    environment, explicit = tmp_path / "env.jsonl", tmp_path / "explicit.jsonl"
    monkeypatch.setenv("SEARCH_EVENT_LOG", str(environment))
    with TestClient(create_app(products=products, event_source="fixture")) as client:
        client.get("/search", params={"q": "AnyDesk"}).raise_for_status()
    before = environment.read_bytes()
    with TestClient(create_app(
        products=products, event_log=explicit, event_source="mock",
    )) as client:
        client.get("/search", params={"q": "Synthetic editor"}).raise_for_status()
    assert environment.read_bytes() == before
    assert rows(explicit)[0]["context"] == {"source": "mock"}


@pytest.mark.parametrize("damage", ["directory", "parent_file", "truncated"])
def test_real_append_failures_leave_search_usable_with_structured_diagnostic(
    products, tmp_path, caplog, damage,
):
    target = tmp_path / "events.jsonl"
    if damage == "directory":
        target.mkdir()
    elif damage == "parent_file":
        target.write_text("previous evidence")
        target = target / "child.jsonl"
    else:
        target.write_bytes(b'{"incomplete":')
    query = "AnyDesk"
    with TestClient(create_app(products=products)) as client:
        expected = client.get("/search", params={"q": query}).json()
    with caplog.at_level(logging.WARNING, logger="search.api"), TestClient(create_app(
        products=products, event_log=target,
    )) as client:
        response = client.get("/search", params={"q": query})
        assert response.status_code == 200
        assert response.json() == expected
    diagnostics = [json.loads(r.message) for r in caplog.records if r.name == "search.api"]
    assert len(diagnostics) == 1
    assert diagnostics[0] == {
        "event": "search_event_write_failed", "event_log": str(target),
        "error_type": "ValueError" if damage == "truncated" else (
            "IsADirectoryError" if damage == "directory" else "FileExistsError"
        ),
        "recording_status": "unconfirmed",
    }
    if damage == "truncated":
        assert target.read_bytes() == b'{"incomplete":'
    elif damage == "parent_file":
        assert target.parent.read_text() == "previous evidence"


def test_site_validation_and_failed_search_are_excluded(products, tmp_path):
    target = tmp_path / "events.jsonl"
    app = create_app(products=products, event_log=target, baseline_dir=tmp_path / "baseline")
    with TestClient(app, raise_server_exceptions=False) as client:
        replay = client.get("/search", params={"q": "AnyDesk", "mode": "site"})
        assert replay.status_code == 200
        assert replay.json()["baseline"]["status"] == "unavailable_missing"
        for params in ({"q": "\x00"}, {"mode": "invalid"}, {"q": "x" * 1001}):
            assert client.get("/search", params=params).status_code == 422

        def failed_search(*args, **kwargs):
            raise RuntimeError("synthetic search failure")

        app.state.search = failed_search
        assert client.get("/search", params={"q": "AnyDesk"}).status_code == 500
    assert not target.exists()


def test_available_site_capture_is_excluded(products, tmp_path):
    from scripts.capture_baseline import source_url
    from scripts.import_baseline import import_saved

    target, cache = tmp_path / "events.jsonl", tmp_path / "baseline"
    query = "synthetic local cache control"
    saved = tmp_path / "synthetic.json"
    saved.write_text(json.dumps([{
        "name": "Synthetic saved observation", "url": "https://store.softline.ru/synthetic/",
    }]))
    import_saved(
        saved, query=query, source_url=source_url(query), fetched_at="2026-11-26T12:00:00Z",
        saved_by="synthetic-test-only", root=cache,
    )
    with TestClient(create_app(
        products=products, event_log=target, baseline_dir=cache,
    )) as client:
        response = client.get("/search", params={"q": query, "mode": "site"})
        assert response.status_code == 200
        assert response.json()["baseline"]["status"] == "available"
        assert response.json()["results"][0]["name"] == "Synthetic saved observation"
    assert not target.exists()


def test_future_context_response_binding_uses_real_context_helper_without_mutation(
    products, tmp_path,
):
    # Protocol control only: T1217 still owns the actual profile HTTP integration.
    target = tmp_path / "events.jsonl"
    app = create_app(products=products, event_log=target, event_source="fixture")
    profile = {
        "schema_version": 1, "id": "synthetic-test", "label": "Synthetic protocol test",
        "synthetic": True, "users": 7,
    }
    before = deepcopy(profile)
    with TestClient(app) as client:
        actual_search = app.state.search

        def contextual_search(*args, **kwargs):
            return apply_context(actual_search(*args, **kwargs), app.state.products, profile)

        app.state.search = contextual_search
        contextual = client.get("/search", params={"q": "AnyDesk"}).json()
        app.state.search = actual_search
        ordinary = client.get("/search", params={"q": "AnyDesk"}).json()
    first, second = rows(target)
    assert first["context"]["synthetic_profile"] == contextual["context"]
    assert second["context"] == {"source": "fixture"}
    assert "context" not in ordinary
    assert profile == before


def test_demo_opt_in_passes_path_without_starting_listener(monkeypatch, tmp_path):
    from search import demo

    calls = []
    sentinel = object()

    def factory(**kwargs):
        calls.append(kwargs)
        return sentinel

    monkeypatch.setattr(demo, "create_app", factory)
    monkeypatch.setattr(demo.uvicorn, "run", lambda app, **kw: calls.append((app, kw)))
    for arguments, expected in (
        ([], None), (["--event-log"], "data/demo-events.jsonl"),
        (["--event-log", str(tmp_path / "demo.jsonl")], str(tmp_path / "demo.jsonl")),
    ):
        demo.main(arguments)
        assert calls[-2] == {"event_log": expected}
        assert calls[-1][0] is sentinel


def test_demo_smoke_records_one_actual_search_without_listener(products, tmp_path, monkeypatch):
    from search import demo

    target = tmp_path / "smoke.jsonl"

    def actual_app(**kwargs):
        return create_app(products=products, event_source="fixture", **kwargs)

    def forbidden_listener(*args, **kwargs):
        pytest.fail("Smoke must exit without a listening server")

    monkeypatch.setattr(demo, "create_app", actual_app)
    monkeypatch.setattr(demo.uvicorn, "run", forbidden_listener)
    demo.main(["--smoke", "--event-log", str(target)])
    event, = rows(target)
    validate_event(event)
    assert event["query"] == "сервер"
    assert event["context"] == {"source": "fixture"}
