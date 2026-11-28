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

Data shapes (task record, tool arguments, trace) are fixed by T-1447. **Merged** rows describe
exports present in this checkout; **Planned** rows describe the formal feature-task objective,
not an implemented API. Planned integration remains with those feature owners. Module names are
fully qualified; most live under `src/search/agent/`, with vocabulary in `src/search/agent_vocabulary.py`.
Signatures omit annotations for readability. The flow above describes the target architecture.

| Module | Task | Status | Public functions / types | Role |
| --- | --- | --- | --- | --- |
| `search.agent.contracts` | T-1447 | Merged | `Constraints`, `TaskRecord`, `TASK_RECORD_JSON_SCHEMA`, `validate_llm_record`, `Provider.complete_json(*, system, user, schema, timeout_s)`, `LLMResult`, `LLMError`, `ToolCall`, `Rejection`, `AgentCard`, `AgentTrace`, `AgentResult` | Strict task-record JSON and provider protocol. TaskRecord/Constraints support to_dict/from_dict; cards, calls, rejections, trace and result support to_dict. Provider returns LLMResult or raises LLMError. |
| `search.agent.llm` | T-1450 | Merged | `OpenAICompatibleProvider`, `ReplayProvider`, `FakeProvider`, `get_provider(env=os.environ)`, `cost_rub(result, price_in, price_out, price_cached=None)` | Implements contracts.Provider. Env modes are openai/replay/none; gateway and env details: [agent-llm.md](agent-llm.md). No config returns None and opens no socket. Replay uses knowledge/agent_replay/; recording is explicit, never part of check.sh. Cached/replay cost is zero incremental provider cost, not evidence of free live inference. |
| `search.agent.parse` | T-1451 | Merged | `parse_task(query, products, knowledge_dir='knowledge', *, provider=None, profile=None, timeout_s=3.0)`, `prepare_catalogue(products)`, `system_prompt(products)` | Returns (TaskRecord, meta): fast_path, llm, error, latency_ms, notes. Confident rules skip LLM; no provider/error/timeout falls back to rules. Scoped vocabulary and cache; startup can prepare the actual snapshot. |
| `search.agent.tools` | T-1452 | Merged | `CatalogTools`, `CatalogTools.search_catalog`, `CatalogTools.get_product`, `CatalogTools.select_sku`, `CatalogTools.find_analogs`, `CatalogTools.cross_sell`, `vendor_matches(vendor, requested, *, knowledge_dir='knowledge', vendor_url=None)` | Deterministic core wrappers; methods return JSON-compatible dictionaries/lists and append contracts.ToolCall to calls. Shared source-grounded vendor matching; helper calls do not enter the trace. |
| `search.agent.verify` | T-1453 | Merged | `verify(record, candidates, *, provider=None, max_cards=4, max_exact=2)` | Returns (list of AgentCard, list of Rejection); judge plus SKU/vendor checks, at most 4 distinct families, at most 2 exact, no irrelevant padding. |
| `search.agent.clarify` | T-1454 | Merged | `clarifying_questions(record, profile=None)`, `apply_answers(record, answers)` | 'Describe the task': returns 0–2 question dictionaries shaped {id, text, options} for task/category; apply_answers returns a new TaskRecord with validated constraints. |
| `search.agent.bundle` | T-1455 | Merged | `build_bundle(record, anchor_keys, products, knowledge_dir='knowledge', *, limit=5)` | Returns a list of real catalogue kit dictionaries with why_together, source, selected SKU, checks and eligible badges. Unknown compatibility is labelled for checking; absent roles are skipped. |
| `search.agent.profiles` | T-1456 | Merged | `PROFILES`, `ProfiledTaskRecord`, `load_profiles()`, `apply_profile(record, profile_id)`, `profile_bias(candidates, profile_id)` | Synthetic gov/SMB/enterprise defaults never override explicit query values. Instance-local profile_defaults carries labelled assumptions; serialized TaskRecord schema is unchanged. Stable suitability-preserving ordering adds profile_reason. |
| `search.agent.loop` | T-1457 | Merged | `agent_search(query, products, *, index_dir=None, knowledge_dir='knowledge', provider=None, profile=None, answers=None, max_rounds=3, deterministic=False)` | Returns AgentResult. Composes parse, profiles, clarify, CatalogTools, verify and bundle; ≤3 rounds and 4 s wall budget (none with deterministic=True, used by scripts/record_agent_demo.py for record and replay). Trace preserves assumptions, parser notes, all LLM calls/tokens/cache/cost; rules fast path makes no judge call. The route decides first: simple queries make no LLM call, and a rules floor (T-1696) keeps the rules' relevant cards when the agent reads nonsense, finds nothing or loses the named product. |
| `search.agent.route` | T-1696 | Merged | `route(query, understanding, record)`, `Route`, `SIMPLE`, `COMPLEX`, `SIGNS`, `main(argv=None)` | Deterministic simple/complex router, no provider: simple when the rules recognised a product, family, category or vendor and no complexity sign is present; the reason reaches the trace. CLI counts routes on the frozen splits: [agent-router.md](agent-router.md). |
| `search.agent.routes` | T-1458 | Merged | `build_agent_router(*, knowledge_dir='knowledge')` | API/UI integration: /agent, /agent/search, /agent/clarify, /agent/profiles, /agent/stats, business reports and web/agent/ assets; wiring into search.api belongs to T-1638. One AgentTelemetry per app, observed once per completed request; synthetic profiles, trace, kits and economics visible. |
| `search.agent.evaluate` | T-1459 | Merged | `main(argv=None)` | CLI: python -m search.agent.evaluate --index INDEX --out reports/agent_metrics. Agent vs rules on frozen main/challenge/B2B sets; unsuitable-in-top-4, latency and economics, provider mode and provenance. Test split requires --final; partial judgments remain explicit. |
| `search.agent.business` | T-1449 | Merged | `build_report(events_path, products, *, knowledge_dir='knowledge')`, `render_html(report)`, `main(argv=None)` | Offline report sections: failed searches, human-review synonym proposals/catalogue gaps, demand and modeled money effect. CLI: python -m search.agent.business --events PATH --index DIR --out reports/business_agents. No LLM calls. |
| `search.agent.business_routes` | T-1510 | Merged | `build_business_router(*, events_path=None, knowledge_dir='knowledge')` | Composable offline report router: /agent/business and /agent/business/report. Host app supplies catalogue in app.state.products and mounts the router. |
| `search.agent.telemetry` | T-1466 | Merged | `AgentTelemetry`, `AgentTelemetry.observe(trace)`, `AgentTelemetry.snapshot()` | Bounded per-app actual-request aggregates: fast-path share, cache, tokens, incremental cost and recent p50/p95 with sample counts; evaluation is not customer demand. |
| `search.agent_vocabulary` | T-1460 | Merged | `build_vocabulary(products, *, source)`, `load_vocabulary(path=None)`, `prompt_text(max_chars=4000, *, vocabulary=None)` | Deterministic catalogue vocabulary, provenance and bounded prompt sample. Build from the caller's snapshot; counts describe the catalogue, never demand. |

### Clarification result contract

`AgentResult.clarifying_questions` is a `list[ClarifyingQuestion]`: each dictionary has
`id: str`, `text: str` and `options: list[str]`. These are the `{id, text, options}`
question dictionaries returned by `clarifying_questions`, with at most two questions;
answers are keyed by `id` for `apply_answers`. Serialization preserves the dictionaries.

## Latency and economics

Fast path < 1 s; agent path p95 < 4 s (AC-17). The UI shows cost per query (tokens × price), the
fast-path share, cache hits and p95. Tests are offline, using the fake or replay provider.
