"""Reviewed live pitch recordings stay complete, public and usable without a network."""

import hashlib
import importlib
import json
import socket

import pytest

from search import project_path
from search.agent.llm import ReplayProvider, _canonical

PITCH = project_path("knowledge/agent_replay/pitch")


@pytest.fixture
def manifest():
    return json.loads((PITCH / "manifest.json").read_text())


def test_a1_all_pitch_inputs_and_responses_replay_without_network(manifest, monkeypatch):
    def refuse(*args, **kwargs):
        pytest.fail("pitch replay attempted network access")

    monkeypatch.delenv("SEARCH_LLM_API_KEY", raising=False)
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
