# Agent page integration and demo

`search.agent.routes.build_agent_router(*, knowledge_dir="knowledge")` returns a
composable FastAPI router. Include it once in the host app. The host lifespan must
initialize `app.state.products` and `app.state.index` before yielding. Pass the
host's resolved knowledge directory explicitly; both search and business reports
use that directory. Production registration in `src/search/api.py` is T-1638's
owned change, so this task mounts the router explicitly in its acceptance fixture.

The router lifespan calls `parse.prepare_catalogue(actual_app_products)` and
`llm.get_provider()` once, then creates an application-local `AgentTelemetry`.
Invalid optional provider configuration falls back to rules with a trace note.
No key or provider is needed for the page or business reports.

| Endpoint | Behavior |
| --- | --- |
| `GET /agent` | Task/search page with synthetic profiles, cards, kit and trace |
| `GET /agent/assets/{name}` | Assets contained in `web/agent`, including symlink containment checks |
| `GET /agent/search?q=&profile=` | Immediate `AgentResult.to_dict()`, without clarification questions |
| `POST /agent/clarify` | `{q, profile?, answers?}`; at most two questions, then one answer batch |
| `GET /agent/profiles` | Synthetic profile dictionaries with labels/descriptions |
| `GET /agent/stats` | Application-local actual-request aggregates |
| `GET /agent/business` | T-1510's HTML report or explicit unavailable guidance |
| `GET /agent/business/report` | T-1510's JSON report or explicit unavailable guidance |

Each completed search/clarification request contributes one trace, including the
initial clarification response with a preliminary result. Reads, invalid requests,
business reports and synthetic evaluations do not contribute. A fresh app starts
at zero. Quantiles describe the bounded recent sample; total counters describe
the lifetime of this application. These are actual demo requests, not customer demand.

Set `SEARCH_BUSINESS_EVENTS` before building the router to read an existing local
event log. Without a configured log, the business views return 503 and recording
guidance. This router does not record searches or create demand data. Use the
existing event writer with explicit `fixture`, `mock` or `observed_demo` labels;
see [business HTTP](../business-http.md).

Clarification answers are reapplied by the loop before profile defaults. Both an
explicit answer batch and `{}` end clarification; stateless repeated POSTs do not
ask another round. Numeric buttons retain exact values: 100 users and upper budget
limits 50000/200000/500000. Positive custom numbers and custom OS names remain
available. Explicit answers take priority over synthetic profile assumptions.

The trace retains numeric API precision. UI metrics use Russian number formatting,
two decimal places for positive ordinary costs, bounded decimal precision for
latencies, scientific notation for tiny positive values, and cosmetic zero
normalization. Three 0.1 observations remain `0.30000000000000004` in JSON but
display as `0,30 ₽`. A tiny positive cost stays distinguishable from zero.

Cost shown is the loop's `trace.cost_rub`: incremental call cost under configured
tariffs, not a provider billing statement. Replay/cache responses can retain token
counts while contributing zero incremental cost. The trace labels provider/replay
mode and explains that zero does not establish free live inference. This page does
not calculate or substitute a modeled uncached estimate. Hosting costs are excluded.

## Reproduce acceptance

```sh
uv run --offline --no-sync pytest -n 0 tests/test_agent_routes.py
uv run --offline --no-sync pytest -n 0 tests/test_agent_architecture_doc.py tests/test_agent_architecture_contracts.py
bash scripts/check.sh
```

The fixture mounts this router into `create_app(...)`, loads the committed feed
sample, and calls the real loop. Tests do not use live keys or external requests.
The Node DOM check executes the actual `agent.js` and checks rounding, tiny costs,
cached token display, inert text/unsafe links, and exact numeric choices.

The optional browser command uses Playwright as a one-shot preparation tool, not
a project runtime dependency. Install Chromium once into an ignored local folder:

```sh
PLAYWRIGHT_BROWSERS_PATH=data/agent-browser-cache uv run --with playwright playwright install chromium
SEARCH_LLM_PROVIDER=none PLAYWRIGHT_BROWSERS_PATH=data/agent-browser-cache uv run --offline --no-sync --with playwright python tests/test_agent_routes.py --browser
```

It serves actual TestClient responses to headless Chromium without a listening
server. It follows the existing native `/` → `/agent` link, searches with vendor
exclusion, opens the trace, answers the two office-protection questions with Astra
Linux and 10 users, and checks 320/375/1280 px layouts for overflow and JavaScript
errors. Screenshots are generated here. They show the **committed feed fixture**,
not the full catalogue; timings are illustrative demo observations, not benchmarks.

Observed on 2026-11-27: Chromium 159 passed all three widths, including ordinary
navigation returning HTTP 200, four exclusion-query cards, an expanded trace, two
clarification questions, and explicit Astra Linux/10 answers. There were no page
errors or horizontal overflow. [Desktop](demo-desktop.png) and
[mobile](demo-mobile.png) capture that actual flow.

The no-key parser currently interprets “нужна защита для офиса” as an office-package
category and can return Office candidates with unknown OS metadata after the Astra
answer. This is visible in the evidence and was reported to the lead in #6427 for
the parser/loop owners; this page renders the returned result without altering it.
Unknown checks remain explicit in each card and the trace.

Validation refreshed on 2026-11-27 after recovering the prior merge and merging
`origin/main` at `2d09da8`: the 11 route/DOM tests and 13 architecture tests passed
in 14.93 s. The full `bash scripts/check.sh` passed Ruff and all 8,678 tests in
574.81 s. A fresh Chromium run using the installed headless-shell build 1248
passed the three viewport flows above and regenerated both screenshots. Additional
real HTTP queries (`сервер`, `офис на 23 пользователя`, `антивирус не Kaspersky`)
each returned four distinct families without questions; telemetry counted exactly
three observations. These checks used the fixture catalogue and no live provider.
