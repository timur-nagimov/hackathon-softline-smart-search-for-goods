# Record a bounded local demo session

Search events describe requests actually executed through the local smart API.
They do not establish store traffic, customer demand, human relevance judgments,
clicks, orders, conversion or revenue. Test/mock/evaluation requests must use their
own source classification. The catalogue label in the response still identifies
the snapshot, including the sample-feed fallback.

## Configuration

`create_app(event_log=path, event_source="observed_demo")` opts into local JSONL.
Without an injected path, `SEARCH_EVENT_LOG` supplies the path; with neither,
logging is disabled and the API never calls the writer. An explicit empty string
disables logging even when the environment variable is set. Relative paths use
`search.project_path()`, so they are independent of the process working directory.
Settings are captured when the application is constructed. An explicit path wins
over the environment. Tests supply temporary paths and `event_source="fixture"`;
`mock`, `offline_evaluation` and `observed_traffic` are also accepted by the event
schema. Observed demo requests must not be relabelled as production traffic.

The demo entry point accepts `--event-log [PATH]`. Omitting the flag leaves the
environment/default behavior above. Supplying the flag without a path opts into
the ignored `data/demo-events.jsonl`. `scripts/demo.sh` forwards the flag unchanged.

This one-shot command runs the existing landing/search/suggestion smoke scenario
and exits without a listening server:

```bash
bash scripts/demo.sh --smoke --event-log data/demo-events.jsonl
```

It appends one smart search (`сервер`); suggestions and the landing request do not
create search events. Repeating it creates another observation with its own UUID.

To execute a bounded selection of actual local API queries and build an independent
report, run from the checkout:

```bash
uv run --offline --no-sync python - 'AnyDesk' 'крипто про csp 5.0' 'Qzxv 9812?!' <<'PY'
import sys
from fastapi.testclient import TestClient
from search import project_path
from search.api import create_app

path = project_path("data/demo-events.jsonl")
with TestClient(create_app(event_log=path, event_source="observed_demo")) as client:
    for query in sys.argv[1:]:
        response = client.get("/search", params={"q": query})
        response.raise_for_status()
        data = response.json()
        print(repr(query), data["relevant_count"], data["catalog"]["label"])
print(path)
PY
uv run --offline --no-sync python -m search.event_analytics \
  --events data/demo-events.jsonl \
  --output data/demo-events.html --json-output data/demo-events-report.json
```

These are executed demo queries, not a demand sample or frozen evaluation. Existing
logs accumulate; use a fresh explicit path to isolate a session. The report
reconstructs its counts from validated records and distinguishes sources, malformed
records and conflicting UUIDs. See [the event contract](search-events.md) and
[conflict handling](event-conflict-handling.md) for schema and report semantics.

## What is recorded

One event is attempted after each successfully assembled smart `/search` response,
including an empty query and a zero-relevant response with four fallback cards.
The event uses the exact submitted query, actual interpreted intent/constraints,
engine `relevant_count`, displayed family keys and their relevance/constraint flags.
It never substitutes result count for relevance. `perf_counter()` measures elapsed
time from immediately before ranking through recommendation, badge and catalogue
assembly. This excludes event construction/writing, HTTP serialization and network
transport; it is not end-to-end browser latency or a full-feed benchmark.

The existing helper snapshots only event fields. It does not serialize the complete
response, SKU arrays, recommendations or catalogue. Search response fields, SKU
selection, sources, badges and the query-constraint cache retain their semantics.
`mode=site` is excluded, whether its cached evidence is available or unavailable.
Validation failures and exceptions before response assembly are excluded. `/suggest`,
`/variant-badges` and `/` are excluded.

If an assembled response contains the documented synthetic `context` metadata, it
is copied into `event.context.synthetic_profile` and validated by the existing event
helper. No profile is invented from query parameters or previous requests. The
default event context contains only its source. **The actual context HTTP wiring
belongs to T-1217 and is not yet present in this branch's base.** Its eventual
`apply_context` step must run before event construction so events reflect the
displayed response. The dedicated context test exercises the real context helper
through a response-protocol control; it does not prove profile HTTP integration.

## Write failures and verification limits

A construction or append exception leaves the search usable and emits one warning
on the local `search.api` logger. The message is JSON containing
`event="search_event_write_failed"`, `event_log`, `error_type` and
`recording_status="unconfirmed"`. It contains no raw query, full response, exception
message or traceback. A write/flush/close failure can leave partial or complete bytes;
there is no automatic retry, rollback, truncation or claim that no event exists.
The writer serializes threads within one process; multiprocess/crash durability is
not promised. No remote telemetry service is involved.

The dedicated `tests/test_api_events.py` uses five explicitly synthetic products
and real ranking, API requests, event helpers and the analytics module CLI. Controls
cover exact query/relevance reconstruction, empty and zero-relevant observations,
default/disabled/env/explicit-path configuration, selected-version preservation,
available/unavailable site replay exclusion, invalid/failed requests, unwritable
destinations, preserved damaged tails, context response isolation and demo arguments.
The real demo smoke path is also exercised without a listener. On 2026-11-27,
`.venv/bin/python -m pytest -q tests/test_api_events.py` passed all 11 controls in
1.06 seconds (one existing Starlette TestClient deprecation warning); focused Ruff
passed for `api.py`, `demo.py` and the new test module.
This bounded implementation phase permits focused tests only. Final acceptance
still requires reviewed T-1217 context integration, T-1395 writer-completion repair,
the scheduled canonical check and the original independent review/publication gates.
