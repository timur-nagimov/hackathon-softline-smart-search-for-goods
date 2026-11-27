# Business-agent HTTP router

`search.agent.business_routes.build_business_router(*, events_path=None,
knowledge_dir="knowledge") -> fastapi.APIRouter` exposes two read-only routes:

- `GET /agent/business/report`: the JSON returned by
  `search.agent.business.build_report(events_path, request.app.state.products,
  knowledge_dir=knowledge_dir)`.
- `GET /agent/business`: the same report through the existing escaped
  `search.agent.business.render_html`. Queries and catalogue text remain inert.

The host application initializes `app.state.products` with its catalogue `Product`
objects, then includes the factory once. T-1458 owns production registration and
the navigation link; this module does not register itself or initialize a provider.

```python
from fastapi import FastAPI
from search.agent.business_routes import build_business_router
from search.build import load_products

app = FastAPI()
app.state.products = load_products("data/index")
app.include_router(build_business_router(
    events_path="data/events/demo.jsonl",
    knowledge_dir="knowledge",
))
```

Both paths accept `str` or `Path`; relative paths resolve through
`search.project_path`, independently of the working directory. They are bound at
factory construction. Only application configuration selects input files: query
parameters are ignored, POST is unsupported, and there is no file-path route.
Each GET recomputes the report from the current local log and the host catalogue;
separate application instances keep their own configuration. JSON and HTML fetched
at different times can therefore reflect intervening event appends.

Valid reports return **200**, preserving all four core sections (`analyst`,
`content_manager`, `product_manager`, `ecom`), source labels, evidence, assumptions
and diagnostics. No LLM key, provider, network access, or new event capture is
required. Source counts describe local observations, not customer traffic or
measured revenue. Alias and catalogue-gap proposals still require human review.

Unavailable and invalid inputs are explicit in both views:

| Condition | HTTP | Payload |
| --- | --- | --- |
| No configured log | 503 | `status: unavailable`, reason, recording guidance |
| Missing/directory/unreadable log, unavailable catalogue, or broken knowledge | 503 | Controlled unavailable response; no raw parser errors or local paths |
| Report not strict JSON, e.g. unquoted YAML date/timestamp or `.nan` in knowledge evidence | 503 | Controlled unavailable response naming the exception type, a hint to quote such values, and recording guidance |
| Empty valid log | 503 | Core `unavailable_no_events` report plus recording guidance |
| Malformed events, unknown source, duplicate or conflicting event IDs | 422 | Core report and diagnostics plus recording guidance; status remains `partial` or `unavailable_no_events` |

Knowledge evidence such as `effective_on` is copied into the report verbatim, so
both views first check that the whole report serializes as strict JSON (the same
rule as `JSONResponse` and the business CLI); a failure never becomes HTTP 500.

Partially valid reports retain their validated observations for inspection, with
a non-success HTTP status. Invalid records never become demand. Financial
assumptions in an empty core report remain a model; there are no source counts or
demand rows. The unconfigured response contains no fabricated fixture report.

To prepare deliberately labelled local input, use the existing event contract:

```python
from search.events import append_event, build_event
from search.rank import search

response = search("astra linux", app.state.products)
event = build_event("astra linux", response, 12, context={"source": "fixture"})
append_event("data/events/demo.jsonl", event)
```

This example is synthetic (`fixture`), including its illustrative elapsed time.
Use `mock` for other synthetic records, or `observed_demo` for actually observed
manual demo searches with measured elapsed time. Never relabel test data as
`observed_traffic`. The router reads existing logs only.

Offline HTTP verification: `uv run --offline --no-sync pytest -n 0
tests/test_business_agent_routes.py`. The tests compose a FastAPI application
directly with the router, parse the committed feed fixture, author schema-valid
events, and check report equivalence, escaping, source separation, configuration
isolation, input failures and the absence of provider/network calls.
