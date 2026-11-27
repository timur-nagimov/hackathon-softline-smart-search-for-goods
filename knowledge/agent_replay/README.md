# Agent replay cache

This directory holds reviewed JSON recordings for an offline agent demo.
It initially contains no fabricated model responses. Set
`SEARCH_LLM_PROVIDER=openai SEARCH_LLM_RECORD=1` with valid gateway configuration
to record actual calls; set `SEARCH_LLM_PROVIDER=replay` to replay without sockets.

Files are `<sha256>.json`, keyed by canonical `{system,user,schema}` and containing
`request` plus an `LLMResult` under `response`. Recordings retain model, usage and
latency, and hits return `cached=True` with zero incremental API cost.
Never add API keys, headers or private customer data. Review before committing.
Changing a prompt or schema requires a new recording; a miss fails explicitly.
See [configuration and format](../../docs/agent-llm.md).
