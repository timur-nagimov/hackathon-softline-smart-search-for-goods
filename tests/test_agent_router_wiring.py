"""The production app mounts the agent router with its own knowledge source."""

import os
import subprocess
import sys

from fastapi.testclient import TestClient

from search import api
from search.agent import parse
from search.api import create_app


def test_agent_page_search_and_business_through_real_app(monkeypatch):
    monkeypatch.delenv("SEARCH_BUSINESS_EVENTS", raising=False)
    with TestClient(create_app()) as client:
        assert client.get("/agent").status_code == 200
        assert "/agent" in client.get("/").text
        response = client.get("/agent/search", params={"q": "антивирус кроме Kaspersky"})
        assert response.status_code == 200
        body = response.json()
        assert body["trace"]
        assert body["cards"]
        assert "kaspersky" not in str(body["cards"]).lower()
        assert client.get("/agent/business/report").status_code == 503


def test_heap_settles_after_agent_catalogue_prepare(monkeypatch):
    calls = []
    real = parse.prepare_catalogue

    def spy(*args, **kwargs):
        calls.append("prepare")
        return real(*args, **kwargs)

    monkeypatch.setattr(parse, "prepare_catalogue", spy)
    monkeypatch.setattr(api, "settle_long_lived", lambda: calls.append("settle") or 0)
    monkeypatch.setattr(api, "release_long_lived", lambda: calls.append("release"))
    with TestClient(create_app()):
        assert calls == ["prepare", "settle"]
    assert calls == ["prepare", "settle", "release"]


def test_custom_knowledge_dir_reaches_agent_router(monkeypatch, tmp_path):
    seen = []
    real = api.build_agent_router

    def spy(**kwargs):
        seen.append(kwargs["knowledge_dir"])
        return real(**kwargs)

    monkeypatch.setattr(api, "build_agent_router", spy)
    create_app(knowledge_dir=tmp_path)
    assert [path.resolve() for path in seen] == [tmp_path.resolve()]


def test_importing_api_reads_no_knowledge_file_under_wrong_root(tmp_path):
    result = subprocess.run(
        [sys.executable, "-c", "import search.api, search.agent.profiles"],
        env={**os.environ, "SEARCH_PROJECT_ROOT": str(tmp_path)},
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert result.returncode == 0, result.stderr
