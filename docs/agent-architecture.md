# Agentic search architecture

Source: SPEC.md §F9 and AC-14..AC-19 (owner course change #5587). The agent sits on top of the
existing core (`normalize`, `understand`, `rank`, `recommend`, `badges`, `suggest`), which becomes
its tool set and stays the fast path and the fallback. Without an LLM key everything runs on rules.

## Flow

```mermaid
flowchart TD
    Q[Query + context profile] --> R[Rules fast path<br/>normalize / understand / rank]
    R -->|confident product match| V
    R -->|not confident| P[Parse agent<br/>LLM, strict JSON, ~3 s, cache]
    P -->|timeout / no key / error| R2[Rules fallback]
    P --> T[Tool loop, max 3 rounds<br/>search_catalog, get_product,<br/>select_sku, find_analogs, cross_sell]
    R2 --> V
    T --> V[Verifier<br/>LLM judge + programmatic SKU checks<br/>drop unsuitable, 4 distinct families]
    V --> B[Upsell agent<br/>bundles, why together, promo badges]
    V -->|clarification needed| C[Clarify: 'Describe the task', at most 2 questions]
    C --> P
    B --> U[API + UI<br/>results, agent trace, economics]
    U --> L[(Query log)]
    L --> BA[Business agents<br/>failed searches, synonyms, demand, money]
    LLM[(LLM provider: OpenAI-compatible env,<br/>record/replay, fake)] -.-> P
    LLM -.-> V
    LLM -.-> B
    LLM -.-> C
    LLM -.-> BA
```

Strategy by intent: exact product → `select_sku`; category or task → 4 distinct families; product
missing → analog at once with honest differences. Verifier output: zero unsuitable products in the
top 4, at most 2 exact, the rest analogs/upsell, no padding with irrelevant cards for meaningful
queries.

## Modules and contracts

Package `src/search/agent/`. Data shapes (task record, tool arguments, trace) are fixed by T-1447;
the function names below are the intended public surface and the owner of each task must match
T-1447's contracts if they differ.

| Module | Task | Public functions / types | Role |
| --- | --- | --- | --- |
| `contracts` | T-1447 | `TaskRecord`, `ToolCall`, `ToolResult`, `AgentTrace`, `AgentResult` (JSON via `to_dict`/`from_dict`) | Shared schemas: strict task-record JSON schema, tool API, trace |
| `llm` | T-1450 | `LLMProvider.complete_json(prompt, schema)`, `get_provider()`, record/replay and fake providers | Provider from `SEARCH_LLM_*` env (endpoint, model, key); replay in `knowledge/agent_replay/`; token and cost accounting |
| `parse` | T-1451 | `parse_query(query, context) -> TaskRecord` | Fast-path check, LLM parse with ~3 s timeout and cache, rules fallback |
| `tools` | T-1452 | `search_catalog`, `get_product`, `select_sku`, `find_analogs`, `cross_sell` | Deterministic wrappers over the core |
| `verify` | T-1453 | `verify(task, candidates) -> VerifiedSelection` | Judge plus SKU checks; drops unsuitable; 4 distinct families |
| `clarify` | T-1454 | `next_question(task, answers)`, `needs_clarification(task)` | 'Describe the task' mode, at most 2 questions |
| `bundle` | T-1455 | `build_bundle(task, selection) -> Bundle` | Ready-made bundles, 'why together', promo badges |
| `profiles` | T-1456 | `PROFILES`, `apply_profile(task, profile)` | Synthetic gov/import substitution, SMB, enterprise profiles, always labelled synthetic |
| `loop` | T-1457 | `run_agent(query, profile=None, answers=None) -> AgentResult` | Orchestrates parse, tools (≤ 3 rounds), verify, bundle; records the trace |
| routes/UI | T-1458 | API routes under `search/api.py`, `web/` | Agent trace, economics, profile switch, 'Describe the task' panel |
| `evaluate` | T-1459 | `python -m search.eval` agent mode; free B2B set dev/frozen test | AC-14..AC-17 metrics, agent vs rules, zero unsuitable in top 4 |
| `business` | T-1449 | `failed_search_report`, `synonym_proposals`, `demand_report`, `money_estimate` | Business agents shown on the analytics page |

## Latency and economics

Fast path < 1 s; agent path p95 < 4 s (AC-17). The UI shows cost per query (tokens × price), the
fast-path share, cache hits and p95. Tests are offline, using the fake or replay provider.
