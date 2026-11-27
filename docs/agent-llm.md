# Agent JSON providers

`search.agent.llm` implements `search.agent.contracts.Provider`. Import
`get_provider()` at the application composition point. Unset configuration or
`SEARCH_LLM_PROVIDER=none` returns `None` without creating a client or opening a
socket; the caller uses rules. Provider errors are `LLMError` and should trigger
the caller's rules fallback.

```python
from search.agent.contracts import TASK_RECORD_JSON_SCHEMA
from search.agent.llm import get_provider

provider = get_provider()
if provider is not None:
    result = provider.complete_json(
        system="Interpret the shopping request.",
        user="Нужен офис на 12 пользователей для школы",
        schema=TASK_RECORD_JSON_SCHEMA,
        timeout_s=3,
    )
```

The live provider POSTs to `SEARCH_LLM_URL` with `/chat/completions` appended,
using bearer authentication and system/user messages. It first requests strict
`json_schema`; a 400/422 explicitly mentioning `response_format` or `json_schema`
allows one retry with `json_object`. Both requests include the schema in the
system prompt. One deadline covers both attempts, connection and body reads.
The smaller of the call timeout and configured timeout applies. No HTTP retries
occur for other failures. TLS verification stays enabled; HTTP proxy environment
variables are ignored. JSON validation uses the schema vocabulary of the shared
agent contracts (types, properties, required, additionalProperties, enum, string
minimum length, numeric bounds, array lengths/items) and task vendor consistency.
Use schemas in that vocabulary.

| Variable | Value/default |
| --- | --- |
| `SEARCH_LLM_PROVIDER` | `none` (default), `openai`, `replay` |
| `SEARCH_LLM_URL` | Required base URL for `openai`, including `/v1` if needed |
| `SEARCH_LLM_MODEL` | Required model name/URI for `openai` |
| `SEARCH_LLM_API_KEY` | Required bearer credential for `openai` |
| `SEARCH_LLM_TIMEOUT_S` | Positive seconds, default `3` |
| `SEARCH_LLM_PRICE_IN_RUB_PER_1K` | Nonnegative input price, default `0` |
| `SEARCH_LLM_PRICE_OUT_RUB_PER_1K` | Nonnegative output price, default `0` |
| `SEARCH_LLM_REPLAY_DIR` | Default `knowledge/agent_replay` |
| `SEARCH_LLM_RECORD` | `1` enables recording; otherwise no writes |

An explicitly set replay directory with `openai` wraps the live provider in a
read-through replay provider. `SEARCH_LLM_RECORD=1` also creates this wrapper
using the default directory if none is set. Existing hits always win. A miss
calls the live provider; only recording mode writes it. Use `replay` to prohibit
network access completely, including on misses. Relative replay paths resolve
through `search.project_path`, independently of cwd.

## YandexGPT

For Yandex AI Studio's OpenAI-compatible endpoint, replace the two placeholders
with a folder ID and an API key authorized for that folder:

```bash
export SEARCH_LLM_PROVIDER=openai
export SEARCH_LLM_URL=https://ai.api.cloud.yandex.net/v1
export SEARCH_LLM_MODEL='gpt://<folder-id>/yandexgpt-5-lite'
export SEARCH_LLM_API_KEY='<yandex-api-key>'
export SEARCH_LLM_TIMEOUT_S=3
export SEARCH_LLM_REPLAY_DIR=knowledge/agent_replay
export SEARCH_LLM_RECORD=1
```

The folder is part of the model URI. Model access must be enabled for that
account. See [Yandex's API setup](https://aistudio.yandex.ru/en/docs/ai-studio/quickstart/)
and [model URI example](https://aistudio.yandex.ru/en/docs/ai-studio/operations/generation/create-prompt).

## GigaChat through an OpenAI-compatible gateway

Use a gateway translating the OpenAI schema envelope, such as `gpt2giga`.
For a separately installed gateway bound to `127.0.0.1:8090`, configure its
environment before starting it:

```bash
export GPT2GIGA_HOST=127.0.0.1
export GPT2GIGA_PORT=8090
export GPT2GIGA_ENABLE_API_KEY_AUTH=True
export GPT2GIGA_API_KEY='<local-gateway-key>'
export GPT2GIGA_PASS_MODEL=True
export GIGACHAT_CREDENTIALS='<gigachat-authorization-key>'
export GIGACHAT_SCOPE=GIGACHAT_API_PERS
export GIGACHAT_MODEL=GigaChat-2-Max
export GIGACHAT_VERIFY_SSL_CERTS=True
```

Then configure this application:

```bash
export SEARCH_LLM_PROVIDER=openai
export SEARCH_LLM_URL=http://127.0.0.1:8090/v1
export SEARCH_LLM_MODEL=GigaChat-2-Max
export SEARCH_LLM_API_KEY='<local-gateway-key>'
export SEARCH_LLM_TIMEOUT_S=3
export SEARCH_LLM_REPLAY_DIR=knowledge/agent_replay
export SEARCH_LLM_RECORD=1
```

The application key equals `GPT2GIGA_API_KEY`; upstream OAuth and credential
refresh belong to the gateway. For a corporate account use its granted scope
instead of `GIGACHAT_API_PERS`. Native GigaChat uses a different schema envelope;
do not substitute its native URL for this gateway URL. See the gateway's
[configuration](https://ai-forever.github.io/gpt2giga/ru/configuration/) and
[GigaChat structured output](https://developers.sber.ru/docs/ru/gigachat/guides/structured-output).
These configurations were checked against documentation; authenticated live
vendor calls are not part of offline tests.

## Replay and economics

For a fully offline demo after recording:

```bash
export SEARCH_LLM_PROVIDER=replay
export SEARCH_LLM_REPLAY_DIR=knowledge/agent_replay
```

The filename is SHA-256 of UTF-8 canonical JSON `{system,user,schema}`:
keys sorted recursively, Unicode unescaped, separators `,` and `:` without
whitespace. Each pretty JSON file contains `request` and `response`, the latter
being the complete `LLMResult` dataclass. Writes use an atomic replacement.
Replay validates the request and response before returning `cached=True`.
A missing or corrupt recording raises `LLMError`. Model/credentials do not
participate in the key; use different directories to isolate model experiments.
Review recorded shopping text before committing; neither headers nor API keys
are stored. A live result or recording containing the configured credential is
rejected rather than persisted.

`cost_rub(result, price_in, price_out)` computes input tokens × input price / 1000
plus output tokens × output price / 1000. Cached results cost zero incremental
rubles, while preserving original token counts and recorded latency. Prices
are configuration supplied by the operator, not current tariff claims. A zero
price means unconfigured accounting, not a claim that the service is free.
Missing gateway usage counts default to zero. Consumers should count cache hits
separately from live calls and avoid presenting recorded latency as live latency.

`FakeProvider` accepts a mapping from exact user text to JSON objects, or a
callable invoked with `system=`, `user=`, `schema=`. It validates responses,
copies their data, and reports zero tokens/cost. Tests run entirely offline:

```bash
uv run --offline --no-sync pytest -q tests/test_agent_llm.py
```

Structured format reference: [official OpenAI documentation](https://developers.openai.com/api/docs/guides/structured-outputs?api-mode=chat).
