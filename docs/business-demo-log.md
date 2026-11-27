# Reproduce the business analytics demo

`tests/fixtures/business_demo/events.jsonl` is a deliberately authored synthetic log,
created on 2026-11-27 with `search.events.build_event` and `append_event`. All six
records have `context.source=fixture` or `mock`. The responses, timestamps and 7 ms
latencies are simulated; they are not customer searches, measured search outcomes,
traffic, clicks, orders or performance evidence. Product keys refer to the committed
feed fixture. No customer data, credentials, provider responses or network calls were used.

The examples cover a failed identity (two spellings), an invented absent identity,
successful cards and unknown Linux constraint evidence. A proposed alias still needs
human review; an unknown constraint does not establish incompatibility. Event UUIDs
were made deterministic with `uuid5(NAMESPACE_URL,
f"softline-business-demo-synthetic-{number}")` for record numbers 1–6, after calling
`build_event`. The existing event validator checks the resulting records.

From the checkout, with locked dependencies already installed, reproduce a standalone
preview offline (no LLM key required):

```bash
uv run --offline --no-sync python -m search.build tests/fixtures/feed_sample.xml --output data/business-demo/index
uv run --offline --no-sync python -c 'import json; from pathlib import Path; Path("data/business-demo/metrics.json").write_text(json.dumps({"schema_version": 1, "quality": {"datasets": {}}}), encoding="utf-8")'
uv run --offline --no-sync python -m search.analytics --index data/business-demo/index --metrics data/business-demo/metrics.json --events tests/fixtures/business_demo/events.jsonl --knowledge knowledge --source-population stratified_fixture --output data/business-demo/analytics.html
```

Open `data/business-demo/analytics.html`. Its original evaluation sections honestly show
unavailable metrics because the preview supplies none. Follow “Агенты для бизнеса” and
its four subsection links. Tables summarize failures, review proposals, source-separated
local counts and financial assumptions. Closed “Полный JSON” details retain every record
and all model inputs. The fixture and mock sources are independent scenarios and must
never be added together. Catalogue prices are a basket proxy; money is modeled revenue,
not measured sales or profit.

The published report owner can reproduce the same business section by adding
`--events tests/fixtures/business_demo/events.jsonl --knowledge knowledge` to the
existing analytics command with its measured `--index` and `--metrics`. Retain the
published provenance and population arguments; its catalogue determines proposals,
categories, vendors and price scenarios, so numbers can differ from this fixture preview.
Regeneration of `reports/analytics.html` belongs to T-1156.

To author another synthetic observation using the supported schema:

```python
from datetime import UTC, datetime
from search.events import append_event, build_event

query = "Adobe InCopy"
simulated_response = {
    "query": query,
    "understanding": {"intent": "product", "mechanisms": [], "constraints": {}},
    "results": [],
    "relevant_count": 0,
}
event = build_event(query, simulated_response, 7, context={"source": "fixture"},
                    now=datetime(2026, 11, 27, tzinfo=UTC))
append_event("data/business-demo/extra-synthetic.jsonl", event)
```

Validate the committed log and CLI integration with
`uv run --offline --no-sync pytest -n 0 tests/test_analytics_business_agents.py`.
An explicitly missing/directory `--events` or invalid `--knowledge` directory fails
with a path-specific diagnostic. A valid empty log shows recording instructions;
a partial log retains only valid unique events and discloses rejected records in
diagnostics. Preserve damaged originals when investigating partial logs.
