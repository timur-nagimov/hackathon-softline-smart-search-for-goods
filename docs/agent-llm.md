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
using bearer authentication and system/user messages. When `SEARCH_LLM_PROJECT`
is set, every attempt also sends its value as the `OpenAI-Project` header;
otherwise no such header is sent. It first requests strict
`json_schema`; a 400/422 explicitly mentioning `response_format` or `json_schema`
allows one retry with `json_object`. Both requests include the schema in the
system prompt. One deadline covers both attempts, connection and body reads.
The smaller of the call timeout and configured timeout applies. No HTTP retries
occur for other failures. TLS verification stays enabled; HTTP proxy environment
variables are ignored. JSON validation uses the schema vocabulary of the shared
agent contracts (types, properties, required, additionalProperties, enum, string
minimum length, numeric bounds, array lengths/items) and task vendor consistency.
Use schemas in that vocabulary.

The process has a fixed budget of **16 daemon request workers and sockets**,
shared by all live provider instances and replay misses. This is a modest
thread/socket budget for the synchronous adapter (at most 128 MiB of virtual
stack reservation on platforms with 8 MiB thread stacks), independent of CPU
count or caller count. At most **four workers may be connecting**, including
uncancellable OS DNS resolution. The caller reserves that connection slot
before creating a worker; successful TCP connection immediately returns it,
so waiting for a healthy HTTP response does not block other connections.
The remaining request budget allows connected HTTP calls to overlap; it does
not limit normal concurrency to four or promise unlimited throughput.

Admission waits use the same absolute deadline as the HTTP operation. No
background work queue, executor or per-request timer thread is created. If
either budget stays full, the caller gets the same secret-safe timeout error
and can use rules. Four stuck resolvers can still prevent new connections;
they retain at most four daemon workers until the OS returns, then capacity
recovers, and they never delay process exit.

At the caller deadline, the adapter shuts down the connected socket exposed
by HTTPX's trace extension (updated after TLS upgrade). This interrupts body
and header reads even when a gateway keeps sending chunks within each read
timeout. The worker closes its HTTP client and returns its request slot as
soon as the interrupted operation unwinds. DNS cannot be interrupted, and
connection/TLS operations without an exposed socket retain their underlying
connect timeout; the caller never joins them. Calls made from an already
running event loop use the same synchronous protocol and deadline behavior.
Offline gateway tests exercise 8 responses delayed by 0.6 seconds within a
1-second deadline, 12 delayed by 0.15 seconds within 0.8 seconds, full-budget
overload/recovery, and slow streams with two chunk cadences. These are local
capacity checks, not a vendor latency or production throughput claim.

| Variable | Value/default |
| --- | --- |
| `SEARCH_LLM_PROVIDER` | `none` (default), `openai`, `replay` |
| `SEARCH_LLM_URL` | Required base URL for `openai`, including `/v1` if needed |
| `SEARCH_LLM_MODEL` | Required model name/URI for `openai` |
| `SEARCH_LLM_API_KEY` | Required bearer credential for `openai` |
| `SEARCH_LLM_PROJECT` | Optional `OpenAI-Project` header for `openai`; unset or empty sends none |
| `SEARCH_LLM_REASONING_EFFORT` | Optional request `reasoning_effort`; set `none` for Qwen3.6 35B with reasoning off; unset/empty omits the key |
| `SEARCH_LLM_TIMEOUT_S` | Positive seconds, default `3` |
| `SEARCH_AGENT_WALL_BUDGET_S` | Agent wall budget per search, positive finite seconds, default `4`; read at call time |
| `SEARCH_AGENT_PARSE_TIMEOUT_S` | Parse call timeout, positive finite seconds, default `3`; read at call time |
| `SEARCH_AGENT_JUDGE_TIMEOUT_S` | LLM judge call timeout, positive finite seconds, default `3`; read at call time |
| `SEARCH_LLM_PRICE_IN_RUB_PER_1K` | Nonnegative input price, default `0` |
| `SEARCH_LLM_PRICE_CACHED_RUB_PER_1K` | Nonnegative cached input price, defaults to the input price |
| `SEARCH_LLM_PRICE_OUT_RUB_PER_1K` | Nonnegative output price, default `0` |
| `SEARCH_LLM_REPLAY_DIR` | Default `knowledge/agent_replay` |
| `SEARCH_LLM_RECORD` | `1` enables recording; otherwise no writes |

`SEARCH_LLM_PROJECT` is a folder or project identifier: 1–128 ASCII letters,
digits, `_`, `.` or `-`, starting with a letter or digit. Whitespace, line
breaks, other characters or a value containing the API key fail with `LLMError`
before any client is created; the message names neither the value nor the key.
The `none` and `replay` providers ignore it, as they send no requests.

An explicitly set replay directory with `openai` wraps the live provider in a
read-through replay provider. `SEARCH_LLM_RECORD=1` also creates this wrapper
using the default directory if none is set. Existing hits always win. A miss
calls the live provider; only recording mode writes it. Use `replay` to prohibit
network access completely, including on misses. Relative replay paths resolve
through `search.project_path`, independently of cwd.

## Qwen3.6 35B (current)

The project owner's selected model is **Qwen3.6 35B in Yandex AI Studio**, with
reasoning disabled via `SEARCH_LLM_REASONING_EFFORT=none`. This optional setting
is sent unchanged in both the initial request and any structured-format fallback.
Without it, the provider leaves the model's reasoning behavior at its default.
The model and prices are operator configuration; tests make no live calls.

```bash
export SEARCH_LLM_PROVIDER=openai
export SEARCH_LLM_URL=https://ai.api.cloud.yandex.net/v1
export SEARCH_LLM_MODEL='gpt://<folder-id>/qwen3.6-35b-a3b'
export SEARCH_LLM_PROJECT='<folder-id>'
export SEARCH_LLM_API_KEY='<yandex-api-key>'
export SEARCH_LLM_REASONING_EFFORT=none
```

Set `SEARCH_LLM_PRICE_IN_RUB_PER_1K`, `SEARCH_LLM_PRICE_CACHED_RUB_PER_1K`
and `SEARCH_LLM_PRICE_OUT_RUB_PER_1K` to the configured model prices. The cached
price defaults to the input price. The tests use synthetic prices, not tariffs.

## YandexGPT

This was the previous model; the example and verification notes below are historical.

For Yandex AI Studio's OpenAI-compatible endpoint, replace the placeholders
with a folder ID and an API key for that folder. An API key created in AI Studio
comes with a service account holding the `ai.languageModels.user` role and the
`yc.ai.foundationModels.execute` scope that chat completions need:

```bash
export SEARCH_LLM_PROVIDER=openai
export SEARCH_LLM_URL=https://ai.api.cloud.yandex.net/v1
export SEARCH_LLM_MODEL='gpt://<folder-id>/yandexgpt-5.1'
export SEARCH_LLM_PROJECT='<folder-id>'
export SEARCH_LLM_API_KEY='<yandex-api-key>'
export SEARCH_LLM_TIMEOUT_S=3
export SEARCH_LLM_REPLAY_DIR=knowledge/agent_replay
export SEARCH_LLM_RECORD=1
```

Use the same folder ID in the model URI and in `SEARCH_LLM_PROJECT`. The
official chat-completions example sends it as `OpenAI-Project: <folder_ID>`,
and the authentication page asks for the folder ID wherever an example uses
that header or the SDK's `project` parameter.
`yandexgpt-5.1` is YandexGPT Pro 5.1, listed without a deprecation notice in the
model table and used by the official structured-output chat-completions
example. Do not use the earlier example model, YandexGPT Lite 5
(`gpt://<folder-id>/yandexgpt-5-lite`): it was deprecated and decommissioned
on 2026-11-15. Yandex suggests DeepSeek V4.1 Flash (`deepseek-v4.1-flash`) or,
for speed, Qwen3.6 35B (`qwen3.6-35b-a3b`) as replacements. SPEC F9 asks for
a Russian model at the pitch, so this example stays on YandexGPT. The 3-second
timeout is this project's budget, not a measured Yandex latency.

These points were verified on 2026-11-27 against the official documentation
only. No authenticated call was made, and these questions remain open:

- Authorization scheme. This provider sends `Authorization: Bearer <key>`,
  which is what the OpenAI SDK sends for its `api_key`. The authentication page
  tells OpenAI SDK users to pass the API key as `api_key` and let the SDK form
  the header, and the official Python examples do that. The same page and the
  official curl examples checked use `Authorization: Api-Key <key>` for API
  keys and show `Bearer` only with IAM tokens. Check this first if the first
  authenticated call returns 401 or 403.
- Whether a request without `OpenAI-Project` is rejected is unverified.
  The official examples always send it, so set it.
- The English model page still lists YandexGPT Lite 5 with its deprecation
  date, while the Russian page has already removed it. The deprecations page
  is the source for dates.

Official sources checked on 2026-11-27:
[model table and lifecycle](https://aistudio.yandex.ru/docs/ru/ai-studio/concepts/generation/models.html)
([English](https://aistudio.yandex.ru/docs/en/ai-studio/concepts/generation/models.html)),
[deprecations](https://aistudio.yandex.ru/ru/docs/ai-studio/release-notes/deprecations),
[structured chat-completions request](https://aistudio.yandex.ru/docs/ru/ai-studio/operations/generation/completions-structured.html)
([English](https://aistudio.yandex.ru/docs/en/ai-studio/operations/generation/completions-structured.html)),
[API authentication](https://aistudio.yandex.ru/ru/docs/ai-studio/api-ref/authentication)
and [quick start](https://aistudio.yandex.ru/docs/en/ai-studio/quickstart/).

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
being the complete `LLMResult` dataclass, including `cached_tokens`. Older files
without that field load with `cached_tokens=0`. Writes use an atomic replacement.
Replay validates the request and response before returning `cached=True`.
A missing or corrupt recording raises `LLMError`. Model, project and credentials
do not participate in the key; use different directories to isolate model experiments.
Review recorded shopping text before committing; neither headers nor API keys
are stored. The `model` field keeps the configured model name, so a Yandex
recording contains the folder ID from its model URI; review that too. A live result or recording containing the configured credential is
rejected rather than persisted.

`cost_rub(result, price_in, price_out, price_cached=None)` computes
`((prompt_tokens - cached_tokens) * price_in + cached_tokens * price_cached
+ completion_tokens * price_out) / 1000`. The cached price defaults to the input
price. `cached_tokens` comes from `usage.prompt_tokens_details.cached_tokens`,
defaults to zero if absent, and must be an integer from zero to `prompt_tokens`.
This provider-side prompt cache discount differs from replay: results marked
`cached=True` cost zero incremental rubles, while preserving original token
counts and recorded latency. Prices
are configuration supplied by the operator, not current tariff claims. A zero
price means unconfigured accounting, not a claim that the service is free.
Missing gateway usage counts default to zero. Consumers should count cache hits
separately from live calls and avoid presenting recorded latency as live latency.

`tests/test_agent_parse_prompt.py record <directory>` uses the configured input,
output and cached prices for its cost report, including when reporting the saved
responses at the end of recording. That report estimates the original calls'
cost, rather than charging a replay again. Historical revision measurements keep
their original `0.8` input/output price for reproducible published tables.
The loop's trace aggregation and parse response cache copy usage fields
explicitly; their owners must propagate `cached_tokens` and pass the cached price
to `cost_rub` before the trace reports provider-cache discounts.

`FakeProvider` accepts a mapping from exact user text to JSON objects, or a
callable invoked with `system=`, `user=`, `schema=`. It validates responses,
copies their data, and reports zero tokens/cost. Tests run entirely offline:

```bash
uv run --offline --no-sync pytest -q tests/test_agent_llm.py
```

Structured format reference: [official OpenAI documentation](https://developers.openai.com/api/docs/guides/structured-outputs?api-mode=chat).
