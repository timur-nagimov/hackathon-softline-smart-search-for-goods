"""Offline contract tests through the public structuring entry point."""

import json
import socket
import threading
import time
from copy import deepcopy

import httpx
import pytest

from search import llm_understand as llm

QUERY = "нужен антивирус для 10 компьютеров на Astra"
ANSWER = {
    "intent": "software_category", "category": "антивирус",
    "constraints": {"devices": 10, "os": ["Astra"]},
}


class FakeProvider:
    name = "fake"
    model = "test-model"

    def __init__(self, answer=None):
        self.answer = deepcopy(ANSWER if answer is None else answer)
        self.calls = []

    def structure(self, query, *, timeout_s):
        self.calls.append((query, timeout_s))
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer


@pytest.fixture(autouse=True)
def isolated_environment(monkeypatch):
    for key in tuple(llm.os.environ):
        if key.startswith("SEARCH_LLM_"):
            monkeypatch.delenv(key)

    def no_socket(*args, **kwargs):
        pytest.fail("Tests must not open a socket")

    monkeypatch.setattr(socket, "socket", no_socket)


def test_valid_structure_and_persistent_cache(tmp_path):
    provider = FakeProvider()
    result = llm.structure_query(QUERY, provider=provider, cache_dir=tmp_path)
    assert result == {**ANSWER, "source": "llm", "provider": "fake", "model": "test-model"}
    assert len(provider.calls) == 1
    # A different provider instance proves this is a disk cache, not object-local memory.
    cached_provider = FakeProvider(RuntimeError("must not call"))
    assert llm.structure_query(QUERY, provider=cached_provider, cache_dir=tmp_path) == result
    assert cached_provider.calls == []
    assert len(list(tmp_path.iterdir())) == 1


def test_normalization_and_cache_namespaces(tmp_path, monkeypatch):
    provider = FakeProvider()
    for query in ("  ОФИС   на 5 человек ", "офис на 5 человек"):
        assert llm.structure_query(query, provider=provider, cache_dir=tmp_path)
    assert provider.calls == [("офис на 5 человек", 3.0)]
    for query in ("CSP 5.0", "CSP 50"):
        assert llm.structure_query(query, provider=provider, cache_dir=tmp_path)
    provider.model = "another-model"
    assert llm.structure_query("CSP 50", provider=provider, cache_dir=tmp_path)
    provider.name = "another-provider"
    assert llm.structure_query("CSP 50", provider=provider, cache_dir=tmp_path)
    monkeypatch.setattr(llm, "SCHEMA_VERSION", "2")
    assert llm.structure_query("CSP 50", provider=provider, cache_dir=tmp_path)
    assert len(provider.calls) == 6


def test_disabled_does_not_construct_provider_or_read_cache(tmp_path, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("disabled LLM must not construct an HTTP provider")

    monkeypatch.setattr(llm, "_HTTPProvider", forbidden)
    monkeypatch.setattr(llm.Path, "read_text", forbidden)
    assert llm.structure_query(QUERY, cache_dir=tmp_path) is None
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("missing", ["PROVIDER", "URL", "MODEL", "API_KEY"])
def test_incomplete_configuration_is_disabled(tmp_path, monkeypatch, missing):
    configure(monkeypatch)
    monkeypatch.delenv("SEARCH_LLM_" + missing)
    assert llm.structure_query(QUERY, cache_dir=tmp_path) is None


@pytest.mark.parametrize("answer", [
    "not JSON", "```json\n{}\n```", "[]", "null", '{"intent": NaN}',
    {}, {"intent": "unknown", "constraints": {}},
    {"intent": "task", "constraints": {"users": "ten"}},
    {"intent": "task", "constraints": {"users": True}},
    {"intent": "task", "constraints": {"devices": 0}},
    {"intent": "task", "constraints": {"year": 2024.0}},
    {"intent": "task", "constraints": {"duration_months": -1}},
    {"intent": "task", "constraints": {"os": "Astra"}},
    {"intent": "task", "constraints": {"os": []}},
    {"intent": "task", "constraints": {"os": [1]}},
    {"intent": "task", "constraints": {"license_type": "subscription"}},
    {"intent": "task", "constraints": {"made_up": "x"}},
    {"intent": "task", "constraints": {}, "category": " "},
    {"intent": "task", "constraints": {}, "source": "llm"},
    {"intent": "task", "constraints": {}, "extra": "x"},
    ValueError("parse error"), TimeoutError("provider timeout"),
])
def test_invalid_response_falls_back_quickly(tmp_path, answer):
    started = time.monotonic()
    assert llm.structure_query(
        QUERY, provider=FakeProvider(answer), cache_dir=tmp_path, timeout_s=0.05,
    ) is None
    assert time.monotonic() - started < 0.55
    assert list(tmp_path.iterdir()) == []


def test_all_optional_fields_and_json_response(tmp_path):
    answer = {
        "intent": "product", "product": "CSP", "vendor": "КриптоПро",
        "constraints": {
            "version": "5.0", "year": 2024, "duration_months": 24,
            "users": 10, "devices": 5, "os": ["Windows", "Astra"], "license_type": "renewal",
        },
    }
    result = llm.structure_query(
        "продление CSP 5.0", provider=FakeProvider(json.dumps(answer)), cache_dir=tmp_path,
    )
    assert result == {**answer, "source": "llm", "provider": "fake", "model": "test-model"}


def test_timeout_does_not_publish_late_result(tmp_path):
    release, finished = threading.Event(), threading.Event()

    class SlowProvider(FakeProvider):
        def structure(self, query, *, timeout_s):
            release.wait(2)
            finished.set()
            return ANSWER

    try:
        started = time.monotonic()
        assert llm.structure_query(
            QUERY, provider=SlowProvider(), cache_dir=tmp_path, timeout_s=0.03,
        ) is None
        assert time.monotonic() - started < 0.53
    finally:
        release.set()
    assert finished.wait(1)
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("corrupt", ["not json", '{"intent":"unknown"}'])
def test_invalid_cache_is_replaced(tmp_path, corrupt):
    provider = FakeProvider()
    first = llm.structure_query(QUERY, provider=provider, cache_dir=tmp_path)
    path, = tmp_path.iterdir()
    path.write_text(corrupt)
    assert llm.structure_query(QUERY, provider=provider, cache_dir=tmp_path) == first
    assert len(provider.calls) == 2
    assert json.loads(path.read_text()) == first


def test_cache_failure_still_returns_valid_result(tmp_path):
    path = tmp_path / "file"
    path.write_text("not a directory")
    assert llm.structure_query(QUERY, provider=FakeProvider(), cache_dir=path)


def configure(monkeypatch):
    for key, value in {
        "PROVIDER": "openai-compatible", "URL": "https://llm.example/chat/completions",
        "MODEL": "test-model", "API_KEY": "secret-test-credential",
    }.items():
        monkeypatch.setenv("SEARCH_LLM_" + key, value)


@pytest.mark.parametrize("status", [200, 500, 302])
def test_http_provider_and_key_privacy(tmp_path, monkeypatch, caplog, capsys, status):
    configure(monkeypatch)
    real_client = httpx.Client
    requests = []

    def handle(request):
        requests.append(request)
        assert request.headers["authorization"] == "Bearer secret-test-credential"
        body = json.loads(request.content)
        assert body["model"] == "test-model"
        assert body["messages"][1]["content"] == QUERY.casefold()
        assert body["response_format"] == {"type": "json_object"}
        return httpx.Response(status, json={
            "choices": [{"message": {"content": json.dumps(ANSWER)}}],
        })

    monkeypatch.setattr(llm.httpx, "Client", lambda **kwargs: real_client(
        **kwargs, transport=httpx.MockTransport(handle),
    ))
    started = time.monotonic()
    result = llm.structure_query(QUERY, cache_dir=tmp_path, timeout_s=0.1)
    assert time.monotonic() - started < 0.6
    assert bool(result) == (status == 200)
    assert len(requests) == 1
    assert "secret-test-credential" not in caplog.text + str(capsys.readouterr())
    assert all("secret-test-credential" not in p.read_text() for p in tmp_path.iterdir())


@pytest.mark.parametrize("answer", [
    RuntimeError("secret-test-credential"),
    {"intent": "task", "product": "secret-test-credential", "constraints": {}},
])
def test_echoed_secret_is_never_returned_or_cached(tmp_path, monkeypatch, caplog, capsys, answer):
    configure(monkeypatch)
    assert llm.structure_query(QUERY, provider=FakeProvider(answer), cache_dir=tmp_path) is None
    assert list(tmp_path.iterdir()) == []
    assert "secret-test-credential" not in caplog.text + str(capsys.readouterr())


@pytest.mark.parametrize("timeout", [0, -1, float("inf"), float("nan"), True])
def test_invalid_timeout_is_disabled(tmp_path, timeout):
    provider = FakeProvider()
    assert llm.structure_query(
        QUERY, provider=provider, cache_dir=tmp_path, timeout_s=timeout,
    ) is None
    assert provider.calls == []


@pytest.mark.parametrize("intent", [
    "product", "vendor", "hardware_category", "software_category", "task",
])
def test_canonical_intents(tmp_path, intent):
    provider = FakeProvider({"intent": intent, "constraints": {}})
    result = llm.structure_query("нужен офис", provider=provider, cache_dir=tmp_path)
    assert result["intent"] == intent


@pytest.mark.parametrize("url", [
    "not a URL", "file:///tmp/llm", "https://user:password@llm.example/",
    "https://llm.example/?key=secret", "https://llm.example/#secret", "https://[invalid",
])
def test_invalid_url_falls_back_without_transport(tmp_path, monkeypatch, url):
    configure(monkeypatch)
    monkeypatch.setenv("SEARCH_LLM_URL", url)
    assert llm.structure_query(QUERY, cache_dir=tmp_path) is None


@pytest.mark.parametrize("failure", ["timeout", "non-json", "bad-schema", "bad-envelope"])
def test_http_failures_return_none(tmp_path, monkeypatch, failure):
    configure(monkeypatch)
    real_client = httpx.Client

    def handle(request):
        if failure == "timeout":
            raise httpx.ReadTimeout("secret-test-credential", request=request)
        content = "not json" if failure == "non-json" else json.dumps({
            "intent": "task", "constraints": {"users": "ten"},
        })
        envelope = {} if failure == "bad-envelope" else {
            "choices": [{"message": {"content": content}}],
        }
        return httpx.Response(200, json=envelope)

    monkeypatch.setattr(llm.httpx, "Client", lambda **kwargs: real_client(
        **kwargs, transport=httpx.MockTransport(handle),
    ))
    started = time.monotonic()
    assert llm.structure_query(QUERY, cache_dir=tmp_path, timeout_s=0.05) is None
    assert time.monotonic() - started < 0.55
    assert list(tmp_path.iterdir()) == []


def test_saturated_workers_fall_back_and_still_serve_cache(tmp_path, monkeypatch):
    provider = FakeProvider()
    cached = llm.structure_query(QUERY, provider=provider, cache_dir=tmp_path)
    slot = threading.BoundedSemaphore(1)
    monkeypatch.setattr(llm, "_PROVIDER_SLOTS", slot)
    slot.acquire()
    try:
        assert llm.structure_query("другой запрос", provider=provider, cache_dir=tmp_path) is None
        assert llm.structure_query(QUERY, provider=provider, cache_dir=tmp_path) == cached
        assert len(provider.calls) == 1
    finally:
        slot.release()


def test_default_cache_uses_project_root(tmp_path, monkeypatch):
    monkeypatch.setattr(llm, "project_path", lambda path: tmp_path / path)
    assert llm.structure_query(QUERY, provider=FakeProvider())
    assert len(list((tmp_path / "data/cache/llm").glob("*.json"))) == 1


def test_whitespace_in_environment_key_cannot_bypass_privacy_guard(tmp_path, monkeypatch):
    configure(monkeypatch)
    monkeypatch.setenv("SEARCH_LLM_API_KEY", " secret-test-credential ")
    provider = FakeProvider({
        "intent": "task", "product": "secret-test-credential", "constraints": {},
    })
    assert llm.structure_query(QUERY, provider=provider, cache_dir=tmp_path) is None
    assert list(tmp_path.iterdir()) == []


def test_cached_provenance_must_match_provider(tmp_path):
    provider = FakeProvider()
    result = llm.structure_query(QUERY, provider=provider, cache_dir=tmp_path)
    path, = tmp_path.iterdir()
    path.write_text(json.dumps({**result, "model": "untrusted-model"}))
    assert llm.structure_query(QUERY, provider=provider, cache_dir=tmp_path) == result
    assert len(provider.calls) == 2
