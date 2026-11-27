"""Reviewed live pitch recordings stay complete, public and usable without a network."""

import hashlib
import importlib
import json
import os
import socket
from decimal import Decimal

import pytest

from search import project_path
from search.agent.contracts import LLMError
from search.agent.llm import ReplayProvider, _canonical

PITCH = project_path("knowledge/agent_replay/pitch")


@pytest.fixture
def manifest():
    return json.loads((PITCH / "manifest.json").read_text())


def test_a1_all_pitch_inputs_and_responses_replay_without_network(manifest, monkeypatch):
    def refuse(*args, **kwargs):
        pytest.fail("pitch replay attempted network access")

    for name in os.environ:
        if name.startswith("SEARCH_LLM_"):
            monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket, "getaddrinfo", refuse)
    monkeypatch.syspath_prepend(str(project_path(".")))
    demo = importlib.import_module("scripts.record_agent_demo")
    assert manifest["complete"]
    assert manifest["inputs"] == [row[0] for row in demo.pitch_rows()]
    assert len(manifest["queries"]) == 15
    assert [row["query"] for row in manifest["queries"]] == manifest["inputs"]
    provider = ReplayProvider(PITCH / "responses", inner=None)
    for row in manifest["queries"]:
        assert row["usable"], row["issue"]
        for key in row["request_keys"]:
            path = PITCH / "responses" / (key + ".json")
            assert hashlib.sha256(path.read_bytes()).hexdigest() == row["response_sha256"][key]
    for path in (PITCH / "responses").glob("*.json"):
        stored = json.loads(path.read_text())
        request = stored["request"]
        assert hashlib.sha256(_canonical(request).encode()).hexdigest() == path.stem
        result = provider.complete_json(**request)
        assert result.data == stored["response"]["data"]
        assert result.model == manifest["model"]
        assert result.cached


def test_a2_public_recordings_and_full_catalogue_report(manifest):
    report = project_path("docs/agent-demo-recording-report.md").read_text()
    assert manifest["catalogue"]["scope"] == "pinned_full"
    assert manifest["absent_family"]["status"] == "absent"
    assert manifest["catalogue"]["products"] == 12538
    assert manifest["catalogue"]["variants"] == 136040
    for value in (manifest["model"], manifest["catalogue"]["source_sha256"]):
        assert value in report
    assert manifest["recorded_at"][:10] in report
    for row in manifest["queries"]:
        assert row["query"] in report
        for card in row["result"]["cards"][:4]:
            assert card["title"] in report
    for path in PITCH.rglob("*.json"):
        text = path.read_text()
        assert "Bearer " not in text
        assert "Api-Key " not in text
        assert "SEARCH_LLM_API_KEY" not in text


def test_a2_saved_responses_are_valid_and_an_unrecorded_query_cannot_call_live(
    manifest, monkeypatch
):
    def refuse(*args, **kwargs):
        pytest.fail("saved-response review attempted network access")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket, "getaddrinfo", refuse)
    provider = ReplayProvider(PITCH / "responses", inner=None)
    paths = list((PITCH / "responses").glob("*.json"))
    assert paths
    for path in paths:
        stored = json.loads(path.read_text())
        request = stored["request"]
        assert hashlib.sha256(_canonical(request).encode()).hexdigest() == path.stem
        result = provider.complete_json(**request)
        assert result.data == stored["response"]["data"]
        assert result.model == manifest["model"]
        assert result.cached
    novel = {**request, "user": "Контрольный незаписанный запрос: резервирование Linux на 37 мест"}
    with pytest.raises(LLMError, match="No recorded LLM response"):
        provider.complete_json(**novel)


def test_a3_report_accounts_for_every_recording_pass(manifest):
    report = project_path("docs/agent-demo-recording-report.md").read_text()
    totals = {
        key: sum(p[key] for row in manifest["queries"] for p in row["recording_passes"])
        for key in ("live_calls", "prompt_tokens", "completion_tokens", "cost_rub")
    }
    for key, value in totals.items():
        assert f"`{key}`: {value}" in report
    guide = project_path("docs/agent-demo-replay.md").read_text()
    assert "по всем `recording_passes` всех запросов" in guide


def test_a3_successful_spend_uses_recorded_cached_usage_and_keeps_history(manifest):
    accounting = json.loads((PITCH / "accounting.json").read_text())
    report = project_path("docs/agent-demo-recording-report.md").read_text()
    prices = {key: Decimal(value) for key, value in accounting["tariffs_rub_per_1k"].items()}
    total = Decimal(0)
    usage = {key: 0 for key in ("prompt_tokens", "cached_tokens", "completion_tokens")}
    for path in (PITCH / "responses").glob("*.json"):
        response = json.loads(path.read_text())["response"]
        assert not response["cached"]  # Original live responses, before offline replay.
        for key in usage:
            usage[key] += response[key]
        total += (
            (response["prompt_tokens"] - response["cached_tokens"]) * prices["input"]
            + response["cached_tokens"] * prices["cached_input"]
            + response["completion_tokens"] * prices["output"]
        ) / 1000
    assert accounting["model"] == manifest["model"]
    assert accounting["recorded_at"] == manifest["recorded_at"]
    assert accounting["successful_live_usage"] == usage
    assert total == Decimal(accounting["new_successful_cost_rub"])
    assert total <= 25
    historical = Decimal(accounting["historical_successful_cost_rub"])
    assert historical == Decimal("15.464")
    assert Decimal(accounting["total_successful_cost_rub"]) == historical + total
    for key in (
        "new_successful_cost_rub", "historical_successful_cost_rub", "total_successful_cost_rub"
    ):
        assert f"`{key}`: {accounting[key]}" in report


def test_a2_continuation_preserves_completed_rows_and_original_response_bytes(manifest):
    continuation = json.loads((PITCH / "continuation.json").read_text())
    assert continuation["git_revision"] == manifest["git_revision"]
    expected_rows = continuation["preserved_completed_rows_sha256"]
    assert len(expected_rows) == 10
    for row, expected in zip(
        manifest["queries"][:10], expected_rows, strict=True
    ):
        actual = hashlib.sha256(
            json.dumps(row, ensure_ascii=False, sort_keys=True).encode()
        ).hexdigest()
        assert actual == expected
    assert len(continuation["preserved_response_sha256"]) == 6
    for key, expected in continuation["preserved_response_sha256"].items():
        path = PITCH / "responses" / f"{key}.json"
        assert hashlib.sha256(path.read_bytes()).hexdigest() == expected


def test_a3_continuation_retains_raw_usage_and_stops_on_owner_latency_limit():
    continuation = json.loads((PITCH / "continuation.json").read_text())
    accounting = json.loads((PITCH / "accounting.json").read_text())
    events = [event for event in continuation["events"] if "usage" in event]
    assert len(events) == 4
    cost = Decimal(0)
    prices = {key: Decimal(value) for key, value in accounting["tariffs_rub_per_1k"].items()}
    for event in events:
        path = PITCH / "responses" / f"{event['key']}.json"
        response = json.loads(path.read_text())["response"]
        usage = event["usage"]
        assert usage["prompt_tokens"] == response["prompt_tokens"]
        assert usage["completion_tokens"] == response["completion_tokens"]
        cached = (usage.get("prompt_tokens_details") or {}).get("cached_tokens", 0)
        assert cached == response["cached_tokens"]
        cost += (
            (usage["prompt_tokens"] - cached) * prices["input"]
            + cached * prices["cached_input"]
            + usage["completion_tokens"] * prices["output"]
        ) / 1000
    assert cost == Decimal(accounting["continuation_successful_cost_rub"])
    assert (
        Decimal(accounting["initial_qwen_successful_cost_rub"])
        + cost
        + Decimal(accounting["final_continuation_successful_cost_rub"])
    ) == Decimal(accounting["new_successful_cost_rub"])
    stop = continuation["stop"]
    assert stop["limit_ms"] == 3000
    assert stop["latency_ms"] > stop["limit_ms"]
    assert stop["exit_code"] == 86
    assert events[-1]["key"] == stop["key"]


def test_a1_final_continuation_preserves_thirteen_rows_and_ten_responses(manifest):
    final = json.loads((PITCH / "final-continuation.json").read_text())
    assert final["status"] == "complete"
    assert final["git_revision"] == manifest["git_revision"]
    assert len(final["preserved_completed_rows_sha256"]) == 13
    for row, expected in zip(
        manifest["queries"][:13], final["preserved_completed_rows_sha256"], strict=True
    ):
        assert hashlib.sha256(
            json.dumps(row, ensure_ascii=False, sort_keys=True).encode()
        ).hexdigest() == expected
    assert len(final["preserved_response_sha256"]) == 10
    for key, expected in final["preserved_response_sha256"].items():
        path = PITCH / "responses" / f"{key}.json"
        assert hashlib.sha256(path.read_bytes()).hexdigest() == expected
    assert manifest["queries"][12]["result"]["cards"] == []


def test_a3_final_calls_obey_replacement_limits_and_account_for_cached_input(manifest):
    final = json.loads((PITCH / "final-continuation.json").read_text())
    accounting = json.loads((PITCH / "accounting.json").read_text())
    assert final["limits"] == {
        "parse_ms": 3000, "judge_ms": 6000, "parse_output_tokens": 300,
        "judge_output_tokens": 1500, "reasoning_tokens": 0,
    }
    assert len(final["events"]) == 4
    allowed = set(manifest["inputs"][13:])
    prices = {k: Decimal(v) for k, v in accounting["tariffs_rub_per_1k"].items()}
    cost = Decimal(0)
    for event in final["events"]:
        assert event["query"] in allowed
        kind = event["kind"]
        assert event["latency_ms"] <= final["limits"][f"{kind}_ms"]
        assert event["http_latency_ms"] <= final["limits"][f"{kind}_ms"]
        usage = event["usage"]
        assert usage.get("reasoning_tokens", 0) == 0
        assert (usage.get("completion_tokens_details") or {}).get("reasoning_tokens", 0) == 0
        assert usage["completion_tokens"] <= final["limits"][f"{kind}_output_tokens"]
        stored = json.loads((PITCH / "responses" / f"{event['key']}.json").read_text())
        cached = usage["prompt_tokens_details"]["cached_tokens"]
        assert stored["response"]["cached_tokens"] == cached
        for key in ("prompt_tokens", "completion_tokens"):
            assert stored["response"][key] == usage[key]
        cost += (
            (usage["prompt_tokens"] - cached) * prices["input"]
            + cached * prices["cached_input"]
            + usage["completion_tokens"] * prices["output"]
        ) / 1000
    assert cost == Decimal(accounting["final_continuation_successful_cost_rub"])
