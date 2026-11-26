# Local search-event observations

`search.events` and `search.event_analytics` implement local session diagnosis for
SPEC F6/F7. This report is separate from `search.analytics` and frozen evaluation
metrics. It records search observations, not clicks, orders, customer histories,
sales popularity, margins, conversion or causal revenue uplift.

## Integration contract for T-1221

```python
from time import perf_counter
from search.events import append_event, build_event

started = perf_counter()
response = search(query, products)  # or the fully assembled smart API response
event = build_event(
    query, response, (perf_counter() - started) * 1000,
    context={"source": "observed_demo"},
)
append_event(injected_event_path, event)
```

Public interfaces:

- `build_event(query, response, elapsed_ms, *, context=None, now=None) -> dict`:
  returns an independent JSON snapshot and never edits response/catalog containers.
  `response` must be a genuine smart-search response with the same query,
  `understanding.intent`, `understanding.mechanisms`, `understanding.constraints`,
  `relevant_count`, and `results` containing unique `product_key`, boolean `relevant`
  and `constraint_status` objects. Raw site replay lacks these observations and is
  rejected. Unknown constraint statuses are rejected; a missing requested status
  becomes `unknown`, never `match`. `now` accepts an aware `datetime`, normalized
  to UTC; omission uses the observation clock. This timestamp describes the event,
  not the feed, knowledge or price observation date.
- `append_event(path, event) -> None`: validates before creating directories or
  writing. Invalid schema/data raises `ValueError`; filesystem failures propagate
  as `OSError`. Each record ends in a newline. A module lock serializes writes and
  report snapshots within one process, including different threads and injected
  paths. There is no default log path or retained event data. Multiprocess writers,
  crash durability and external edits are outside this contract. A file without
  a final newline is preserved and append raises `ValueError`; repair or rotate
  that evidence explicitly rather than silently attaching the next event to it.
- `validate_event(event) -> None`: raises `ValueError` for invalid schema-v1 data.
- `search.event_analytics.build_report(path) -> dict` and
  `render_html(report) -> str` support programmatic diagnosis without a server.

API integration should inject an optional event path at app construction. Disabled
logging should perform no write. Tests must inject paths under `tmp_path` and label
fixture/mock sources; never default injected API tests to a shared repository log.
Record once per completed smart `/search`, after assembling the actual response;
do not record suggestions or site-replay results as smart searches. API logging-error
handling belongs to T-1221: surface an explicit diagnostic without replacing a
valid shopper search response. No API/UI wiring is included in T-1220.

`context.source` accepts `observed_demo` (default), `observed_traffic`, `fixture`,
`mock`, or `offline_evaluation`. Choose explicitly when using fixtures, frozen
queries or mocks. An observed demo session is not production traffic. Optional
`context.synthetic_profile` must be an object with `synthetic: true`; B2B task
attributes may be supplied there, without fabricated history or purchase evidence.
For example:

```python
context = {
    "source": "observed_demo",
    "synthetic_profile": {"synthetic": True, "industry": "education", "devices": 25},
}
```

Other context keys are rejected. The report counts synthetic-profile events and
does not infer real customers from this metadata.

## Schema 1 (one UTF-8 JSON object per complete line)

| Field | Meaning |
| --- | --- |
| `schema_version` | Integer `1` |
| `event_id` | UUID generated for this observation |
| `observed_at` | ISO timestamp in UTC ending with `Z` |
| `query` | Actual query text, including empty input if observed |
| `observed_intent` | Engine intent, including `unknown` |
| `query_mechanisms` | Observed understanding labels, e.g. `alias`, `layout` |
| `explicit_constraints` | Independent snapshot of parsed requirements |
| `actual_relevant_count` | Engine `relevant_count`, before display limiting; never card count |
| `result_family_keys` | Ordered unique product keys of displayed results |
| `result_observations` | Per displayed family: `product_key`, `relevant`, `constraint_status` |
| `missing_targets` | Explicit `unavailable_identity`, if present; otherwise an empty list |
| `latency_ms` | Finite nonnegative caller-measured elapsed milliseconds |
| `context` | Source classification and optional explicitly synthetic profile |

`constraint_status` maps each requested SKU requirement to `match`, `unknown` or
`conflict`. `unavailable_identity` is identity metadata, excluded from SKU statuses.
Fallback statuses remain in the event for inspection. The report excludes unrelated
fallback cards from constraint/catalog-gap counts. Actual zero relevance still
counts as failure even when four or more cards were shown. A zero-relevant query
does not alone prove a missing catalog product; only the explicit missing-identity
observation enters `missing_target`.

## Standalone report

```bash
uv run --offline --no-sync python -m search.event_analytics \
  --events data/local-search-events.jsonl \
  --output reports/search-events.html \
  --json-output reports/search-events.json
```

Paths are caller-relative; `--json-output` is optional. No network or running server
is required. HTML contains escaped text, local styles and no executable scripts or
remote assets. Input/output paths must differ to protect the source log.

Every run recomputes counts from the current file snapshot. The report contains
separate source groups with event counts, exact top queries, intent/mechanism and
explicit-requirement frequencies, unknown-intent/zero-relevant/missing-target and
unknown/conflicting-constraint clusters. Catalog gaps identify the affected family
and requirement for review. These are observations about displayed relevant families,
not a complete catalog audit; an available alternative may satisfy the request.
Relevance is the engine's retrieval judgment, not a human quality label.

Latency p50/p95 uses nearest-rank quantiles of supplied measured milliseconds,
per source. Cost stays explicitly unavailable. No financial effect is estimated.

Malformed JSON, invalid UTF-8/schema, blank or incomplete lines get explicit line
diagnostics. Repeated event IDs are diagnosed and excluded from counts. Missing or
unreadable files are unavailable. An empty or all-invalid file has
`unavailable_no_events`, empty counts and null rates/latency quantiles; it cannot
inherit a previous successful report. Mixed valid/corrupt or duplicate input is
`partial` with incomplete data, even while valid observations remain usable.

Exit code `0` means a nonempty valid data snapshot was reported, including an
all-failing search session; it does not mean search success. Code `1` means partial
or unavailable evidence (HTML/optional JSON are still written). Invalid CLI arguments
use code `2`. The report says `valid_snapshot` only about the captured local file,
never about completeness of store traffic.

## Verification

`uv run --offline --no-sync pytest tests/test_events.py tests/test_event_analytics.py`
uses real fixture searches, including zero-relevant four-card fallback, absent
identity, unknown device capacity, and conflicting version. It also verifies
interleaved threaded writers/report snapshots, independent input containers,
standalone CLI reruns, empty/malformed/failing controls and inert hostile content.
