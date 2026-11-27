"""Reasoning and provider-cache billing through a socket-free fake transport."""

import json
from dataclasses import asdict

import httpx
import pytest

from search import project_path
from search.agent.contracts import LLMError, LLMResult
from search.agent.llm import ReplayProvider, cost_rub, get_provider

REQUEST = {"system": "Return an object", "user": "офис для 17 сотрудников", "schema": {
    "type": "object", "properties": {}, "additionalProperties": False,
}}
ENV = {
    "SEARCH_LLM_PROVIDER": "openai",
    "SEARCH_LLM_URL": "https://synthetic.invalid/v1",
    "SEARCH_LLM_MODEL": "synthetic-qwen",
    "SEARCH_LLM_API_KEY": "synthetic-key",
    "SEARCH_LLM_PRICE_IN_RUB_PER_1K": "0.2",
    "SEARCH_LLM_PRICE_CACHED_RUB_PER_1K": "0.05",
    "SEARCH_LLM_PRICE_OUT_RUB_PER_1K": "0.3",
}
USAGE = {"prompt_tokens": 1000, "completion_tokens": 100,
         "prompt_tokens_details": {"cached_tokens": 800}}


def transport(monkeypatch, usage=USAGE, *, retry=False):
    requests = []

    def respond(request):
        requests.append(json.loads(request.content))
        if retry and len(requests) == 1:
            return httpx.Response(400, json={"error": "json_schema unsupported"})
        return httpx.Response(200, json={
            "choices": [{"message": {"content": "{}"}, "finish_reason": "stop"}],
            "usage": usage,
        })

    client = httpx.Client
    monkeypatch.setattr(httpx, "Client", lambda **kw: client(
        **kw, transport=httpx.MockTransport(respond)
    ))
    return requests


@pytest.mark.parametrize("effort", [None, "none"])
@pytest.mark.parametrize("retry", [False, True])
def test_reasoning_and_cached_tokens_roundtrip(monkeypatch, tmp_path, effort, retry):
    requests = transport(monkeypatch, retry=retry)
    env = dict(ENV)
    if effort is not None:
        env["SEARCH_LLM_REASONING_EFFORT"] = effort
    provider = get_provider(env)
    result = ReplayProvider(tmp_path, provider, record=True).complete_json(**REQUEST)
    assert len(requests) == (2 if retry else 1)
    for request in requests:
        if effort is None:
            assert "reasoning_effort" not in request
        else:
            assert request["reasoning_effort"] == "none"
    assert result.cached_tokens == 800
    prices = (provider.price_in_rub_per_1k, provider.price_out_rub_per_1k,
              provider.price_cached_rub_per_1k)
    assert cost_rub(result, *prices) == pytest.approx(0.11)
    [recording] = tmp_path.glob("*.json")
    stored = json.loads(recording.read_text())
    assert stored["response"]["cached_tokens"] == 800
    assert "synthetic-key" not in recording.read_text()
    replay = ReplayProvider(tmp_path).complete_json(**REQUEST)
    assert replay.cached_tokens == 800 and replay.cached
    assert cost_rub(replay, *prices) == 0


def test_missing_cached_price_defaults_to_input_price(monkeypatch):
    transport(monkeypatch)
    provider = get_provider({k: v for k, v in ENV.items() if "PRICE_CACHED" not in k})
    result = provider.complete_json(**REQUEST)
    assert provider.price_cached_rub_per_1k == 0.2
    assert cost_rub(result, 0.2, 0.3) == pytest.approx(0.23)
    assert cost_rub(result, 0.2, 0.3, provider.price_cached_rub_per_1k) == pytest.approx(0.23)


def test_documented_qwen_configuration(monkeypatch):
    requests = transport(monkeypatch)
    doc = project_path("docs/agent-llm.md").read_text()
    section = doc.split("\n## Qwen3.6 35B (current)\n", 1)[1].split("\n## ", 1)[0]
    assert "Qwen3.6 35B in Yandex AI Studio" in section
    assert "SEARCH_LLM_PRICE_CACHED_RUB_PER_1K" in section
    block = section.split("```bash\n", 1)[1].split("```", 1)[0]
    env = dict(line.removeprefix("export ").split("=", 1) for line in block.splitlines())
    env = {name: value.strip("'") for name, value in env.items()}
    assert env["SEARCH_LLM_REASONING_EFFORT"] == "none"
    assert env["SEARCH_LLM_MODEL"] == "gpt://<folder-id>/qwen3.6-35b-a3b"
    env.update(SEARCH_LLM_API_KEY="synthetic-key", SEARCH_LLM_PROJECT="synthetic-folder")
    result = get_provider(env).complete_json(**REQUEST)
    assert result.cached_tokens == 800
    assert requests[0]["reasoning_effort"] == "none"
    assert requests[0]["model"] == env["SEARCH_LLM_MODEL"]


@pytest.mark.parametrize("details", [{}, None, {"other_tokens": 12}])
def test_missing_cached_usage_defaults_to_zero(monkeypatch, details):
    transport(monkeypatch, {**USAGE, "prompt_tokens_details": details})
    result = get_provider(ENV).complete_json(**REQUEST)
    assert result.cached_tokens == 0
    assert cost_rub(result, 0.2, 0.3, 0.05) == pytest.approx(0.23)


@pytest.mark.parametrize("details", [[], "bad", {"cached_tokens": -1},
                                    {"cached_tokens": True}, {"cached_tokens": 1.5},
                                    {"cached_tokens": None}, {"cached_tokens": 1001}])
def test_invalid_cached_usage_is_rejected(monkeypatch, details):
    transport(monkeypatch, {**USAGE, "prompt_tokens_details": details})
    with pytest.raises(LLMError, match="cached token usage"):
        get_provider(ENV).complete_json(**REQUEST)


@pytest.mark.parametrize("price", ["-0.1", "nan", "inf", "invalid"])
def test_invalid_cached_price_is_rejected(price):
    with pytest.raises(LLMError, match="cached input price"):
        get_provider({**ENV, "SEARCH_LLM_PRICE_CACHED_RUB_PER_1K": price})


def test_old_recordings_load_and_invalid_new_usage_is_rejected(tmp_path):
    class Synthetic:
        model = name = "synthetic"

        def complete_json(self, **kwargs):
            return LLMResult({}, self.model, 1000, 100, 1.0, False)

    ReplayProvider(tmp_path, Synthetic(), record=True).complete_json(**REQUEST)
    [path] = tmp_path.glob("*.json")
    stored = json.loads(path.read_text())
    del stored["response"]["cached_tokens"]
    path.write_text(json.dumps(stored))
    assert ReplayProvider(tmp_path).complete_json(**REQUEST).cached_tokens == 0
    for invalid in (True, -1, 1001):
        stored["response"]["cached_tokens"] = invalid
        path.write_text(json.dumps(stored))
        with pytest.raises(LLMError, match="token usage"):
            ReplayProvider(tmp_path).complete_json(**REQUEST)
    assert asdict(LLMResult({}, "synthetic", 0, 0, 0.0, False))["cached_tokens"] == 0
