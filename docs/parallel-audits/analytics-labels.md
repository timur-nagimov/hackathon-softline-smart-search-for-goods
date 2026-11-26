# Analytics display-label grouping audit — 2026-11-27

Task T-1365. Source under audit: `b90c404f9b9f756b3f0a9c90e27d14eb5cc9887f`.
Regression implementation: `9bdbed1`. All inputs are tiny synthetic records,
not customer searches or catalogue observations. Actual runner:
`10.211.59.139-vpn.dhcp.yndx.net` (R1002), existing venv Python 3.14.
No acquisition, installation, full feed or production/shared-file edits.

## Result and independent expectations

One defect: failure examples silently merge distinct dataset cases sharing a
local query ID. `_failures` in `src/search/analytics.py` keys its `seen` set only
by query ID. The distribution retains both datasets and their measured misses,
but the examples section claims one failure and omits the second query.
The public evaluator requires IDs unique within each evaluated set of rows;
these independently evaluated datasets have different queries. Dataset/split/ID
qualification is needed to retain distinct cases. Event UUID retries are a
separate contract and are not implicated.

| Boundary | Explicit input | Independent expected result | Actual at pinned source |
| --- | --- | --- | --- |
| B1 positive label grouping | mock queries `<b>Я & "X"</b>` twice, literal entity spelling `&lt;b&gt;Я & "X"&lt;/b&gt;` once, NFC `é` once, NFD `e\u0301` once; first query once in offline_evaluation | 6 observations; mock counts 2/1/1/1, offline count 1; four gap identities; repeated mechanism counted once per event; padding conflicts excluded | Matches; parsed cells recover exact labels with no active markup |
| B2 negative incomplete status | valid event plus entity-spelling event with relevant row missing its explicit version verdict | partial/1 valid; line2 malformed; second label excluded | Matches |
| B3 negative contradictory evidence | valid event plus entity-spelling event asserting unavailable_identity while retaining relevant_count=1 | partial/1 valid; line2 malformed; no invented target success | Matches |
| B4 negative absent evidence | valid event plus entity-spelling event without actual_relevant_count | partial/1 valid; line2 malformed; absence never becomes zero or success | Matches |
| B5 positive dataset identity | two HTML/entity-labelled datasets, one empty observed engine response each, different local IDs, unavailable naive/site | two failure articles with distinct decoded labels; repeated phenomenon counted once; five unique section IDs and matching navigation | Matches |
| B6 negative identity collision | B5 with both local IDs `reused-local-id`, different queries and dataset names | two dataset-qualified failures; unavailable naive/site stays unavailable | DEFECT: only first failure heading survives |

Expected counts and article identities are literal assertions, not results of
renderer-private helpers. `lxml.html` independently parses the whole standalone
document and extracts tables, headings and navigation. Public `evaluate`
constructs metric records; the failure oracle follows independently from each
observed empty response and one explicit target. No metrics are falsified.
Inputs are deep-compared after rendering; source JSONL bytes are compared after
parsing and a real event CLI invocation. Mock/offline events remain separate
from empty observed_traffic. Event cost stays unavailable. The financial model
has no measured orders and no price mean for zero-variant synthetic products.

Existing coverage reviewed: `test_analytics.py`, `test_analytics_intent_failures.py`,
`test_event_analytics.py`, `test_independent_analytics_render.py`, and prior
analytics-render/event-tail reports. Earlier escaping checks inject individual
hostile values; these combinations detect premature HTML decoding, Unicode
normalization, or dataset-unqualified grouping. Active board and lead
deduplication map reviewed. No neighboring search/licence/certificate/model/LF
repair is claimed here.

## Execution and handoff

Minimal failing public-entry-point regression:

```sh
.venv/bin/python -m pytest -q tests/test_independent_analytics_labels.py::test_a1_reused_local_query_id_does_not_merge_distinct_dataset_cases
```

Complete bounded audit run, once before report capture:

```text
.venv/bin/python -m pytest -q tests/test_independent_analytics_labels.py
1 failed, 6 passed in 1.31s
FAILED test_a1_reused_local_query_id_does_not_merge_distinct_dataset_cases
actual headings: ['<b>Я & "X"</b>']
expected headings: ['<b>Я & "X"</b>', '&lt;b&gt;Я & "X"&lt;/b&gt;']
```

`.venv/bin/ruff check tests/test_independent_analytics_labels.py`: exit0.
Existing-venv focused evidence does not replace the uv-managed canonical check.
Full `bash scripts/check.sh`: **not run / unverified**, awaiting T1355 and
explicit lead serial admission. No tests weakened, skipped or xfailed. Strict
failing regression preserved. The reproducer was sent to lead in #3752.
Lead #3767 assigns production repair to **T1368**, now a formal dependency,
and directs report/handoff/block without repeated focused runs or full suite.
Before submission, integrate that repair, merge origin/main and record unfiltered
canonical exit0 on the integrated branch. A2 remains incomplete until then.

The complete public input/output transcript below is generated with:

```sh
.venv/bin/python tests/test_independent_analytics_labels.py
```

It includes all public JSON reports and every standalone HTML string, not just
selected DOM excerpts. Decode the JSON strings to inspect the HTML documents.
The five-section navigation belongs to F6 analytics; the separate observed-event
report intentionally has source sections and no F6 navigation.

## Complete public output transcript

```json
{
  "events_input": [
    {
      "schema_version": 1,
      "event_id": "00000000-0000-0000-0000-000000000001",
      "observed_at": "2026-11-27T00:00:00Z",
      "query": "<b>Я & \"X\"</b>",
      "observed_intent": "product",
      "query_mechanisms": [
        "<b>Я & \"X\"</b>",
        "<b>Я & \"X\"</b>"
      ],
      "explicit_constraints": {
        "version": "5"
      },
      "actual_relevant_count": 1,
      "result_family_keys": [
        "group:<b>Я & \"X\"</b>",
        "padding:<b>Я & \"X\"</b>"
      ],
      "result_observations": [
        {
          "product_key": "group:<b>Я & \"X\"</b>",
          "relevant": true,
          "constraint_status": {
            "version": "unknown"
          }
        },
        {
          "product_key": "padding:<b>Я & \"X\"</b>",
          "relevant": false,
          "constraint_status": {
            "version": "conflict"
          }
        }
      ],
      "missing_targets": [],
      "latency_ms": 1,
      "context": {
        "source": "mock"
      }
    },
    {
      "schema_version": 1,
      "event_id": "00000000-0000-0000-0000-000000000002",
      "observed_at": "2026-11-27T00:00:00Z",
      "query": "&lt;b&gt;Я & \"X\"&lt;/b&gt;",
      "observed_intent": "product",
      "query_mechanisms": [
        "&lt;b&gt;Я & \"X\"&lt;/b&gt;",
        "&lt;b&gt;Я & \"X\"&lt;/b&gt;"
      ],
      "explicit_constraints": {
        "version": "5"
      },
      "actual_relevant_count": 1,
      "result_family_keys": [
        "group:&lt;b&gt;Я & \"X\"&lt;/b&gt;",
        "padding:&lt;b&gt;Я & \"X\"&lt;/b&gt;"
      ],
      "result_observations": [
        {
          "product_key": "group:&lt;b&gt;Я & \"X\"&lt;/b&gt;",
          "relevant": true,
          "constraint_status": {
            "version": "unknown"
          }
        },
        {
          "product_key": "padding:&lt;b&gt;Я & \"X\"&lt;/b&gt;",
          "relevant": false,
          "constraint_status": {
            "version": "conflict"
          }
        }
      ],
      "missing_targets": [],
      "latency_ms": 2,
      "context": {
        "source": "mock"
      }
    },
    {
      "schema_version": 1,
      "event_id": "00000000-0000-0000-0000-000000000003",
      "observed_at": "2026-11-27T00:00:00Z",
      "query": "é",
      "observed_intent": "product",
      "query_mechanisms": [
        "é",
        "é"
      ],
      "explicit_constraints": {
        "version": "5"
      },
      "actual_relevant_count": 1,
      "result_family_keys": [
        "group:é",
        "padding:é"
      ],
      "result_observations": [
        {
          "product_key": "group:é",
          "relevant": true,
          "constraint_status": {
            "version": "unknown"
          }
        },
        {
          "product_key": "padding:é",
          "relevant": false,
          "constraint_status": {
            "version": "conflict"
          }
        }
      ],
      "missing_targets": [],
      "latency_ms": 3,
      "context": {
        "source": "mock"
      }
    },
    {
      "schema_version": 1,
      "event_id": "00000000-0000-0000-0000-000000000004",
      "observed_at": "2026-11-27T00:00:00Z",
      "query": "é",
      "observed_intent": "product",
      "query_mechanisms": [
        "é",
        "é"
      ],
      "explicit_constraints": {
        "version": "5"
      },
      "actual_relevant_count": 1,
      "result_family_keys": [
        "group:é",
        "padding:é"
      ],
      "result_observations": [
        {
          "product_key": "group:é",
          "relevant": true,
          "constraint_status": {
            "version": "unknown"
          }
        },
        {
          "product_key": "padding:é",
          "relevant": false,
          "constraint_status": {
            "version": "conflict"
          }
        }
      ],
      "missing_targets": [],
      "latency_ms": 4,
      "context": {
        "source": "mock"
      }
    },
    {
      "schema_version": 1,
      "event_id": "00000000-0000-0000-0000-000000000005",
      "observed_at": "2026-11-27T00:00:00Z",
      "query": "<b>Я & \"X\"</b>",
      "observed_intent": "product",
      "query_mechanisms": [
        "<b>Я & \"X\"</b>",
        "<b>Я & \"X\"</b>"
      ],
      "explicit_constraints": {
        "version": "5"
      },
      "actual_relevant_count": 1,
      "result_family_keys": [
        "group:<b>Я & \"X\"</b>",
        "padding:<b>Я & \"X\"</b>"
      ],
      "result_observations": [
        {
          "product_key": "group:<b>Я & \"X\"</b>",
          "relevant": true,
          "constraint_status": {
            "version": "unknown"
          }
        },
        {
          "product_key": "padding:<b>Я & \"X\"</b>",
          "relevant": false,
          "constraint_status": {
            "version": "conflict"
          }
        }
      ],
      "missing_targets": [],
      "latency_ms": 5,
      "context": {
        "source": "mock"
      }
    },
    {
      "schema_version": 1,
      "event_id": "00000000-0000-0000-0000-000000000006",
      "observed_at": "2026-11-27T00:00:00Z",
      "query": "<b>Я & \"X\"</b>",
      "observed_intent": "product",
      "query_mechanisms": [
        "<b>Я & \"X\"</b>",
        "<b>Я & \"X\"</b>"
      ],
      "explicit_constraints": {
        "version": "5"
      },
      "actual_relevant_count": 1,
      "result_family_keys": [
        "group:<b>Я & \"X\"</b>",
        "padding:<b>Я & \"X\"</b>"
      ],
      "result_observations": [
        {
          "product_key": "group:<b>Я & \"X\"</b>",
          "relevant": true,
          "constraint_status": {
            "version": "unknown"
          }
        },
        {
          "product_key": "padding:<b>Я & \"X\"</b>",
          "relevant": false,
          "constraint_status": {
            "version": "conflict"
          }
        }
      ],
      "missing_targets": [],
      "latency_ms": 6,
      "context": {
        "source": "offline_evaluation"
      }
    }
  ],
  "events_report": {
    "schema_version": 1,
    "status": "available",
    "data_completeness": "valid_snapshot",
    "valid_event_count": 6,
    "diagnostics": {
      "input_status": "available",
      "lines": 6,
      "malformed_lines": 0,
      "duplicate_events": 0,
      "conflicting_event_ids": 0,
      "conflicting_event_lines": 0,
      "conflicts": [],
      "issues": []
    },
    "sources": {
      "fixture": {
        "event_count": 0,
        "status": "unavailable_no_events",
        "zero_relevant_events": 0,
        "zero_relevant_rate": null,
        "top_queries": [],
        "intents": [],
        "mechanisms": [],
        "explicit_requirements": [],
        "clusters": {
          "unknown_intent": {
            "event_count": 0,
            "queries": []
          },
          "zero_relevant": {
            "event_count": 0,
            "queries": []
          },
          "missing_target": {
            "event_count": 0,
            "queries": []
          },
          "constraint_unknown": {
            "event_count": 0,
            "queries": []
          },
          "constraint_conflict": {
            "event_count": 0,
            "queries": []
          }
        },
        "source_catalog_gaps": [],
        "measured_latency_ms": {
          "count": 0,
          "p50": null,
          "p95": null,
          "max": null
        }
      },
      "mock": {
        "event_count": 5,
        "status": "available",
        "zero_relevant_events": 0,
        "zero_relevant_rate": 0.0,
        "top_queries": [
          {
            "value": "<b>Я & \"X\"</b>",
            "count": 2
          },
          {
            "value": "&lt;b&gt;Я & \"X\"&lt;/b&gt;",
            "count": 1
          },
          {
            "value": "é",
            "count": 1
          },
          {
            "value": "é",
            "count": 1
          }
        ],
        "intents": [
          {
            "value": "product",
            "count": 5
          }
        ],
        "mechanisms": [
          {
            "value": "<b>Я & \"X\"</b>",
            "count": 2
          },
          {
            "value": "&lt;b&gt;Я & \"X\"&lt;/b&gt;",
            "count": 1
          },
          {
            "value": "é",
            "count": 1
          },
          {
            "value": "é",
            "count": 1
          }
        ],
        "explicit_requirements": [
          {
            "value": "version",
            "count": 5
          }
        ],
        "clusters": {
          "unknown_intent": {
            "event_count": 0,
            "queries": []
          },
          "zero_relevant": {
            "event_count": 0,
            "queries": []
          },
          "missing_target": {
            "event_count": 0,
            "queries": []
          },
          "constraint_unknown": {
            "event_count": 5,
            "queries": [
              {
                "value": "<b>Я & \"X\"</b>",
                "count": 2
              },
              {
                "value": "&lt;b&gt;Я & \"X\"&lt;/b&gt;",
                "count": 1
              },
              {
                "value": "é",
                "count": 1
              },
              {
                "value": "é",
                "count": 1
              }
            ]
          },
          "constraint_conflict": {
            "event_count": 0,
            "queries": []
          }
        },
        "source_catalog_gaps": [
          {
            "target": "group:&lt;b&gt;Я & \"X\"&lt;/b&gt;",
            "requirement": "version",
            "status": "unknown",
            "observations": 1
          },
          {
            "target": "group:<b>Я & \"X\"</b>",
            "requirement": "version",
            "status": "unknown",
            "observations": 2
          },
          {
            "target": "group:é",
            "requirement": "version",
            "status": "unknown",
            "observations": 1
          },
          {
            "target": "group:é",
            "requirement": "version",
            "status": "unknown",
            "observations": 1
          }
        ],
        "measured_latency_ms": {
          "count": 5,
          "p50": 3,
          "p95": 5,
          "max": 5
        }
      },
      "observed_demo": {
        "event_count": 0,
        "status": "unavailable_no_events",
        "zero_relevant_events": 0,
        "zero_relevant_rate": null,
        "top_queries": [],
        "intents": [],
        "mechanisms": [],
        "explicit_requirements": [],
        "clusters": {
          "unknown_intent": {
            "event_count": 0,
            "queries": []
          },
          "zero_relevant": {
            "event_count": 0,
            "queries": []
          },
          "missing_target": {
            "event_count": 0,
            "queries": []
          },
          "constraint_unknown": {
            "event_count": 0,
            "queries": []
          },
          "constraint_conflict": {
            "event_count": 0,
            "queries": []
          }
        },
        "source_catalog_gaps": [],
        "measured_latency_ms": {
          "count": 0,
          "p50": null,
          "p95": null,
          "max": null
        }
      },
      "observed_traffic": {
        "event_count": 0,
        "status": "unavailable_no_events",
        "zero_relevant_events": 0,
        "zero_relevant_rate": null,
        "top_queries": [],
        "intents": [],
        "mechanisms": [],
        "explicit_requirements": [],
        "clusters": {
          "unknown_intent": {
            "event_count": 0,
            "queries": []
          },
          "zero_relevant": {
            "event_count": 0,
            "queries": []
          },
          "missing_target": {
            "event_count": 0,
            "queries": []
          },
          "constraint_unknown": {
            "event_count": 0,
            "queries": []
          },
          "constraint_conflict": {
            "event_count": 0,
            "queries": []
          }
        },
        "source_catalog_gaps": [],
        "measured_latency_ms": {
          "count": 0,
          "p50": null,
          "p95": null,
          "max": null
        }
      },
      "offline_evaluation": {
        "event_count": 1,
        "status": "available",
        "zero_relevant_events": 0,
        "zero_relevant_rate": 0.0,
        "top_queries": [
          {
            "value": "<b>Я & \"X\"</b>",
            "count": 1
          }
        ],
        "intents": [
          {
            "value": "product",
            "count": 1
          }
        ],
        "mechanisms": [
          {
            "value": "<b>Я & \"X\"</b>",
            "count": 1
          }
        ],
        "explicit_requirements": [
          {
            "value": "version",
            "count": 1
          }
        ],
        "clusters": {
          "unknown_intent": {
            "event_count": 0,
            "queries": []
          },
          "zero_relevant": {
            "event_count": 0,
            "queries": []
          },
          "missing_target": {
            "event_count": 0,
            "queries": []
          },
          "constraint_unknown": {
            "event_count": 1,
            "queries": [
              {
                "value": "<b>Я & \"X\"</b>",
                "count": 1
              }
            ]
          },
          "constraint_conflict": {
            "event_count": 0,
            "queries": []
          }
        },
        "source_catalog_gaps": [
          {
            "target": "group:<b>Я & \"X\"</b>",
            "requirement": "version",
            "status": "unknown",
            "observations": 1
          }
        ],
        "measured_latency_ms": {
          "count": 1,
          "p50": 6,
          "p95": 6,
          "max": 6
        }
      }
    },
    "synthetic_profile_events": 0,
    "scope": "Local search observations; fixture/mock/offline records are separate sources. No customer traffic volume, clicks, orders, popularity or revenue is inferred.",
    "interpretation": "Relevance is the engine's observed retrieval flag, not human quality judgment. Constraint clusters describe displayed relevant families only; a conflict is a review signal, not proof the entire catalog lacks an SKU. Zero relevant results remains a failure even with four fallback cards.",
    "cost": {
      "status": "unavailable",
      "reason": "No measured cost data supplied"
    }
  },
  "events_html": "<!doctype html><html lang=\"en\"><meta charset=\"utf-8\">\n<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">\n<title>Local search-event diagnosis</title>\n<style>body{font:16px system-ui;max-width:1100px;margin:2rem auto;padding:1rem}table{border-collapse:collapse;width:100%}th,td{border:1px solid #bbb;padding:.4rem;text-align:left;overflow-wrap:anywhere}pre{white-space:pre-wrap}</style><body>\n<h1>Local search-event diagnosis</h1>\n<p>Status: <strong>available</strong>; valid events: 6; completeness: valid_snapshot</p>\n<p>Local search observations; fixture/mock/offline records are separate sources. No customer traffic volume, clicks, orders, popularity or revenue is inferred.</p><p>Relevance is the engine&#x27;s observed retrieval flag, not human quality judgment. Constraint clusters describe displayed relevant families only; a conflict is a review signal, not proof the entire catalog lacks an SKU. Zero relevant results remains a failure even with four fallback cards.</p>\n<h2>Input diagnostics</h2>\n<pre>{\n  &quot;input_status&quot;: &quot;available&quot;,\n  &quot;lines&quot;: 6,\n  &quot;malformed_lines&quot;: 0,\n  &quot;duplicate_events&quot;: 0,\n  &quot;conflicting_event_ids&quot;: 0,\n  &quot;conflicting_event_lines&quot;: 0,\n  &quot;conflicts&quot;: [],\n  &quot;issues&quot;: []\n}</pre>\n<section><h2>Source: fixture</h2>\n<p>unavailable_no_events; events: 0; zero relevant: 0</p>\n<h3>Top queries</h3><p>Unavailable: no observations.</p>\n<h3>Observed intents</h3><p>Unavailable: no observations.</p>\n<h3>Query mechanisms</h3><p>Unavailable: no observations.</p>\n<h3>Explicit requirements</h3><p>Unavailable: no observations.</p>\n<h3>unknown_intent: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>zero_relevant: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>missing_target: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>constraint_unknown: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>constraint_conflict: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>Observed source/catalog gaps requiring review</h3><p>Unavailable: no observations.</p>\n<h3>Measured latency (milliseconds, nearest-rank quantiles)</h3><pre>{\n  &quot;count&quot;: 0,\n  &quot;p50&quot;: null,\n  &quot;p95&quot;: null,\n  &quot;max&quot;: null\n}</pre></section>\n<section><h2>Source: mock</h2>\n<p>available; events: 5; zero relevant: 0</p>\n<h3>Top queries</h3><table><thead><tr><th>value</th><th>count</th></tr></thead><tbody><tr><td>&lt;b&gt;Я &amp; &quot;X&quot;&lt;/b&gt;</td><td>2</td></tr><tr><td>&amp;lt;b&amp;gt;Я &amp; &quot;X&quot;&amp;lt;/b&amp;gt;</td><td>1</td></tr><tr><td>é</td><td>1</td></tr><tr><td>é</td><td>1</td></tr></tbody></table>\n<h3>Observed intents</h3><table><thead><tr><th>value</th><th>count</th></tr></thead><tbody><tr><td>product</td><td>5</td></tr></tbody></table>\n<h3>Query mechanisms</h3><table><thead><tr><th>value</th><th>count</th></tr></thead><tbody><tr><td>&lt;b&gt;Я &amp; &quot;X&quot;&lt;/b&gt;</td><td>2</td></tr><tr><td>&amp;lt;b&amp;gt;Я &amp; &quot;X&quot;&amp;lt;/b&amp;gt;</td><td>1</td></tr><tr><td>é</td><td>1</td></tr><tr><td>é</td><td>1</td></tr></tbody></table>\n<h3>Explicit requirements</h3><table><thead><tr><th>value</th><th>count</th></tr></thead><tbody><tr><td>version</td><td>5</td></tr></tbody></table>\n<h3>unknown_intent: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>zero_relevant: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>missing_target: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>constraint_unknown: 5 events</h3><table><thead><tr><th>value</th><th>count</th></tr></thead><tbody><tr><td>&lt;b&gt;Я &amp; &quot;X&quot;&lt;/b&gt;</td><td>2</td></tr><tr><td>&amp;lt;b&amp;gt;Я &amp; &quot;X&quot;&amp;lt;/b&amp;gt;</td><td>1</td></tr><tr><td>é</td><td>1</td></tr><tr><td>é</td><td>1</td></tr></tbody></table>\n<h3>constraint_conflict: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>Observed source/catalog gaps requiring review</h3><table><thead><tr><th>target</th><th>requirement</th><th>status</th><th>observations</th></tr></thead><tbody><tr><td>group:&amp;lt;b&amp;gt;Я &amp; &quot;X&quot;&amp;lt;/b&amp;gt;</td><td>version</td><td>unknown</td><td>1</td></tr><tr><td>group:&lt;b&gt;Я &amp; &quot;X&quot;&lt;/b&gt;</td><td>version</td><td>unknown</td><td>2</td></tr><tr><td>group:é</td><td>version</td><td>unknown</td><td>1</td></tr><tr><td>group:é</td><td>version</td><td>unknown</td><td>1</td></tr></tbody></table>\n<h3>Measured latency (milliseconds, nearest-rank quantiles)</h3><pre>{\n  &quot;count&quot;: 5,\n  &quot;p50&quot;: 3,\n  &quot;p95&quot;: 5,\n  &quot;max&quot;: 5\n}</pre></section>\n<section><h2>Source: observed_demo</h2>\n<p>unavailable_no_events; events: 0; zero relevant: 0</p>\n<h3>Top queries</h3><p>Unavailable: no observations.</p>\n<h3>Observed intents</h3><p>Unavailable: no observations.</p>\n<h3>Query mechanisms</h3><p>Unavailable: no observations.</p>\n<h3>Explicit requirements</h3><p>Unavailable: no observations.</p>\n<h3>unknown_intent: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>zero_relevant: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>missing_target: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>constraint_unknown: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>constraint_conflict: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>Observed source/catalog gaps requiring review</h3><p>Unavailable: no observations.</p>\n<h3>Measured latency (milliseconds, nearest-rank quantiles)</h3><pre>{\n  &quot;count&quot;: 0,\n  &quot;p50&quot;: null,\n  &quot;p95&quot;: null,\n  &quot;max&quot;: null\n}</pre></section>\n<section><h2>Source: observed_traffic</h2>\n<p>unavailable_no_events; events: 0; zero relevant: 0</p>\n<h3>Top queries</h3><p>Unavailable: no observations.</p>\n<h3>Observed intents</h3><p>Unavailable: no observations.</p>\n<h3>Query mechanisms</h3><p>Unavailable: no observations.</p>\n<h3>Explicit requirements</h3><p>Unavailable: no observations.</p>\n<h3>unknown_intent: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>zero_relevant: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>missing_target: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>constraint_unknown: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>constraint_conflict: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>Observed source/catalog gaps requiring review</h3><p>Unavailable: no observations.</p>\n<h3>Measured latency (milliseconds, nearest-rank quantiles)</h3><pre>{\n  &quot;count&quot;: 0,\n  &quot;p50&quot;: null,\n  &quot;p95&quot;: null,\n  &quot;max&quot;: null\n}</pre></section>\n<section><h2>Source: offline_evaluation</h2>\n<p>available; events: 1; zero relevant: 0</p>\n<h3>Top queries</h3><table><thead><tr><th>value</th><th>count</th></tr></thead><tbody><tr><td>&lt;b&gt;Я &amp; &quot;X&quot;&lt;/b&gt;</td><td>1</td></tr></tbody></table>\n<h3>Observed intents</h3><table><thead><tr><th>value</th><th>count</th></tr></thead><tbody><tr><td>product</td><td>1</td></tr></tbody></table>\n<h3>Query mechanisms</h3><table><thead><tr><th>value</th><th>count</th></tr></thead><tbody><tr><td>&lt;b&gt;Я &amp; &quot;X&quot;&lt;/b&gt;</td><td>1</td></tr></tbody></table>\n<h3>Explicit requirements</h3><table><thead><tr><th>value</th><th>count</th></tr></thead><tbody><tr><td>version</td><td>1</td></tr></tbody></table>\n<h3>unknown_intent: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>zero_relevant: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>missing_target: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>constraint_unknown: 1 events</h3><table><thead><tr><th>value</th><th>count</th></tr></thead><tbody><tr><td>&lt;b&gt;Я &amp; &quot;X&quot;&lt;/b&gt;</td><td>1</td></tr></tbody></table>\n<h3>constraint_conflict: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>Observed source/catalog gaps requiring review</h3><table><thead><tr><th>target</th><th>requirement</th><th>status</th><th>observations</th></tr></thead><tbody><tr><td>group:&lt;b&gt;Я &amp; &quot;X&quot;&lt;/b&gt;</td><td>version</td><td>unknown</td><td>1</td></tr></tbody></table>\n<h3>Measured latency (milliseconds, nearest-rank quantiles)</h3><pre>{\n  &quot;count&quot;: 1,\n  &quot;p50&quot;: 6,\n  &quot;p95&quot;: 6,\n  &quot;max&quot;: 6\n}</pre></section>\n<h2>Cost</h2><p>Unavailable: no measured cost data supplied.</p>\n<p>Synthetic profile events: 0</p>\n</body></html>",
  "missing_status": {
    "input": [
      {
        "schema_version": 1,
        "event_id": "00000000-0000-0000-0000-000000000001",
        "observed_at": "2026-11-27T00:00:00Z",
        "query": "<b>Я & \"X\"</b>",
        "observed_intent": "product",
        "query_mechanisms": [
          "<b>Я & \"X\"</b>",
          "<b>Я & \"X\"</b>"
        ],
        "explicit_constraints": {
          "version": "5"
        },
        "actual_relevant_count": 1,
        "result_family_keys": [
          "group:<b>Я & \"X\"</b>",
          "padding:<b>Я & \"X\"</b>"
        ],
        "result_observations": [
          {
            "product_key": "group:<b>Я & \"X\"</b>",
            "relevant": true,
            "constraint_status": {
              "version": "unknown"
            }
          },
          {
            "product_key": "padding:<b>Я & \"X\"</b>",
            "relevant": false,
            "constraint_status": {
              "version": "conflict"
            }
          }
        ],
        "missing_targets": [],
        "latency_ms": 1,
        "context": {
          "source": "mock"
        }
      },
      {
        "schema_version": 1,
        "event_id": "00000000-0000-0000-0000-000000000002",
        "observed_at": "2026-11-27T00:00:00Z",
        "query": "&lt;b&gt;Я & \"X\"&lt;/b&gt;",
        "observed_intent": "product",
        "query_mechanisms": [
          "&lt;b&gt;Я & \"X\"&lt;/b&gt;",
          "&lt;b&gt;Я & \"X\"&lt;/b&gt;"
        ],
        "explicit_constraints": {
          "version": "5"
        },
        "actual_relevant_count": 1,
        "result_family_keys": [
          "group:&lt;b&gt;Я & \"X\"&lt;/b&gt;",
          "padding:&lt;b&gt;Я & \"X\"&lt;/b&gt;"
        ],
        "result_observations": [
          {
            "product_key": "group:&lt;b&gt;Я & \"X\"&lt;/b&gt;",
            "relevant": true,
            "constraint_status": {}
          },
          {
            "product_key": "padding:&lt;b&gt;Я & \"X\"&lt;/b&gt;",
            "relevant": false,
            "constraint_status": {
              "version": "conflict"
            }
          }
        ],
        "missing_targets": [],
        "latency_ms": 2,
        "context": {
          "source": "mock"
        }
      }
    ],
    "report": {
      "schema_version": 1,
      "status": "partial",
      "data_completeness": "incomplete",
      "valid_event_count": 1,
      "diagnostics": {
        "input_status": "available",
        "lines": 2,
        "malformed_lines": 1,
        "duplicate_events": 0,
        "conflicting_event_ids": 0,
        "conflicting_event_lines": 0,
        "conflicts": [],
        "issues": [
          {
            "line": 2,
            "kind": "malformed"
          }
        ]
      },
      "sources": {
        "fixture": {
          "event_count": 0,
          "status": "unavailable_no_events",
          "zero_relevant_events": 0,
          "zero_relevant_rate": null,
          "top_queries": [],
          "intents": [],
          "mechanisms": [],
          "explicit_requirements": [],
          "clusters": {
            "unknown_intent": {
              "event_count": 0,
              "queries": []
            },
            "zero_relevant": {
              "event_count": 0,
              "queries": []
            },
            "missing_target": {
              "event_count": 0,
              "queries": []
            },
            "constraint_unknown": {
              "event_count": 0,
              "queries": []
            },
            "constraint_conflict": {
              "event_count": 0,
              "queries": []
            }
          },
          "source_catalog_gaps": [],
          "measured_latency_ms": {
            "count": 0,
            "p50": null,
            "p95": null,
            "max": null
          }
        },
        "mock": {
          "event_count": 1,
          "status": "available",
          "zero_relevant_events": 0,
          "zero_relevant_rate": 0.0,
          "top_queries": [
            {
              "value": "<b>Я & \"X\"</b>",
              "count": 1
            }
          ],
          "intents": [
            {
              "value": "product",
              "count": 1
            }
          ],
          "mechanisms": [
            {
              "value": "<b>Я & \"X\"</b>",
              "count": 1
            }
          ],
          "explicit_requirements": [
            {
              "value": "version",
              "count": 1
            }
          ],
          "clusters": {
            "unknown_intent": {
              "event_count": 0,
              "queries": []
            },
            "zero_relevant": {
              "event_count": 0,
              "queries": []
            },
            "missing_target": {
              "event_count": 0,
              "queries": []
            },
            "constraint_unknown": {
              "event_count": 1,
              "queries": [
                {
                  "value": "<b>Я & \"X\"</b>",
                  "count": 1
                }
              ]
            },
            "constraint_conflict": {
              "event_count": 0,
              "queries": []
            }
          },
          "source_catalog_gaps": [
            {
              "target": "group:<b>Я & \"X\"</b>",
              "requirement": "version",
              "status": "unknown",
              "observations": 1
            }
          ],
          "measured_latency_ms": {
            "count": 1,
            "p50": 1,
            "p95": 1,
            "max": 1
          }
        },
        "observed_demo": {
          "event_count": 0,
          "status": "unavailable_no_events",
          "zero_relevant_events": 0,
          "zero_relevant_rate": null,
          "top_queries": [],
          "intents": [],
          "mechanisms": [],
          "explicit_requirements": [],
          "clusters": {
            "unknown_intent": {
              "event_count": 0,
              "queries": []
            },
            "zero_relevant": {
              "event_count": 0,
              "queries": []
            },
            "missing_target": {
              "event_count": 0,
              "queries": []
            },
            "constraint_unknown": {
              "event_count": 0,
              "queries": []
            },
            "constraint_conflict": {
              "event_count": 0,
              "queries": []
            }
          },
          "source_catalog_gaps": [],
          "measured_latency_ms": {
            "count": 0,
            "p50": null,
            "p95": null,
            "max": null
          }
        },
        "observed_traffic": {
          "event_count": 0,
          "status": "unavailable_no_events",
          "zero_relevant_events": 0,
          "zero_relevant_rate": null,
          "top_queries": [],
          "intents": [],
          "mechanisms": [],
          "explicit_requirements": [],
          "clusters": {
            "unknown_intent": {
              "event_count": 0,
              "queries": []
            },
            "zero_relevant": {
              "event_count": 0,
              "queries": []
            },
            "missing_target": {
              "event_count": 0,
              "queries": []
            },
            "constraint_unknown": {
              "event_count": 0,
              "queries": []
            },
            "constraint_conflict": {
              "event_count": 0,
              "queries": []
            }
          },
          "source_catalog_gaps": [],
          "measured_latency_ms": {
            "count": 0,
            "p50": null,
            "p95": null,
            "max": null
          }
        },
        "offline_evaluation": {
          "event_count": 0,
          "status": "unavailable_no_events",
          "zero_relevant_events": 0,
          "zero_relevant_rate": null,
          "top_queries": [],
          "intents": [],
          "mechanisms": [],
          "explicit_requirements": [],
          "clusters": {
            "unknown_intent": {
              "event_count": 0,
              "queries": []
            },
            "zero_relevant": {
              "event_count": 0,
              "queries": []
            },
            "missing_target": {
              "event_count": 0,
              "queries": []
            },
            "constraint_unknown": {
              "event_count": 0,
              "queries": []
            },
            "constraint_conflict": {
              "event_count": 0,
              "queries": []
            }
          },
          "source_catalog_gaps": [],
          "measured_latency_ms": {
            "count": 0,
            "p50": null,
            "p95": null,
            "max": null
          }
        }
      },
      "synthetic_profile_events": 0,
      "scope": "Local search observations; fixture/mock/offline records are separate sources. No customer traffic volume, clicks, orders, popularity or revenue is inferred.",
      "interpretation": "Relevance is the engine's observed retrieval flag, not human quality judgment. Constraint clusters describe displayed relevant families only; a conflict is a review signal, not proof the entire catalog lacks an SKU. Zero relevant results remains a failure even with four fallback cards.",
      "cost": {
        "status": "unavailable",
        "reason": "No measured cost data supplied"
      }
    },
    "html": "<!doctype html><html lang=\"en\"><meta charset=\"utf-8\">\n<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">\n<title>Local search-event diagnosis</title>\n<style>body{font:16px system-ui;max-width:1100px;margin:2rem auto;padding:1rem}table{border-collapse:collapse;width:100%}th,td{border:1px solid #bbb;padding:.4rem;text-align:left;overflow-wrap:anywhere}pre{white-space:pre-wrap}</style><body>\n<h1>Local search-event diagnosis</h1>\n<p>Status: <strong>partial</strong>; valid events: 1; completeness: incomplete</p>\n<p>Local search observations; fixture/mock/offline records are separate sources. No customer traffic volume, clicks, orders, popularity or revenue is inferred.</p><p>Relevance is the engine&#x27;s observed retrieval flag, not human quality judgment. Constraint clusters describe displayed relevant families only; a conflict is a review signal, not proof the entire catalog lacks an SKU. Zero relevant results remains a failure even with four fallback cards.</p>\n<h2>Input diagnostics</h2>\n<pre>{\n  &quot;input_status&quot;: &quot;available&quot;,\n  &quot;lines&quot;: 2,\n  &quot;malformed_lines&quot;: 1,\n  &quot;duplicate_events&quot;: 0,\n  &quot;conflicting_event_ids&quot;: 0,\n  &quot;conflicting_event_lines&quot;: 0,\n  &quot;conflicts&quot;: [],\n  &quot;issues&quot;: [\n    {\n      &quot;line&quot;: 2,\n      &quot;kind&quot;: &quot;malformed&quot;\n    }\n  ]\n}</pre>\n<section><h2>Source: fixture</h2>\n<p>unavailable_no_events; events: 0; zero relevant: 0</p>\n<h3>Top queries</h3><p>Unavailable: no observations.</p>\n<h3>Observed intents</h3><p>Unavailable: no observations.</p>\n<h3>Query mechanisms</h3><p>Unavailable: no observations.</p>\n<h3>Explicit requirements</h3><p>Unavailable: no observations.</p>\n<h3>unknown_intent: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>zero_relevant: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>missing_target: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>constraint_unknown: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>constraint_conflict: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>Observed source/catalog gaps requiring review</h3><p>Unavailable: no observations.</p>\n<h3>Measured latency (milliseconds, nearest-rank quantiles)</h3><pre>{\n  &quot;count&quot;: 0,\n  &quot;p50&quot;: null,\n  &quot;p95&quot;: null,\n  &quot;max&quot;: null\n}</pre></section>\n<section><h2>Source: mock</h2>\n<p>available; events: 1; zero relevant: 0</p>\n<h3>Top queries</h3><table><thead><tr><th>value</th><th>count</th></tr></thead><tbody><tr><td>&lt;b&gt;Я &amp; &quot;X&quot;&lt;/b&gt;</td><td>1</td></tr></tbody></table>\n<h3>Observed intents</h3><table><thead><tr><th>value</th><th>count</th></tr></thead><tbody><tr><td>product</td><td>1</td></tr></tbody></table>\n<h3>Query mechanisms</h3><table><thead><tr><th>value</th><th>count</th></tr></thead><tbody><tr><td>&lt;b&gt;Я &amp; &quot;X&quot;&lt;/b&gt;</td><td>1</td></tr></tbody></table>\n<h3>Explicit requirements</h3><table><thead><tr><th>value</th><th>count</th></tr></thead><tbody><tr><td>version</td><td>1</td></tr></tbody></table>\n<h3>unknown_intent: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>zero_relevant: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>missing_target: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>constraint_unknown: 1 events</h3><table><thead><tr><th>value</th><th>count</th></tr></thead><tbody><tr><td>&lt;b&gt;Я &amp; &quot;X&quot;&lt;/b&gt;</td><td>1</td></tr></tbody></table>\n<h3>constraint_conflict: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>Observed source/catalog gaps requiring review</h3><table><thead><tr><th>target</th><th>requirement</th><th>status</th><th>observations</th></tr></thead><tbody><tr><td>group:&lt;b&gt;Я &amp; &quot;X&quot;&lt;/b&gt;</td><td>version</td><td>unknown</td><td>1</td></tr></tbody></table>\n<h3>Measured latency (milliseconds, nearest-rank quantiles)</h3><pre>{\n  &quot;count&quot;: 1,\n  &quot;p50&quot;: 1,\n  &quot;p95&quot;: 1,\n  &quot;max&quot;: 1\n}</pre></section>\n<section><h2>Source: observed_demo</h2>\n<p>unavailable_no_events; events: 0; zero relevant: 0</p>\n<h3>Top queries</h3><p>Unavailable: no observations.</p>\n<h3>Observed intents</h3><p>Unavailable: no observations.</p>\n<h3>Query mechanisms</h3><p>Unavailable: no observations.</p>\n<h3>Explicit requirements</h3><p>Unavailable: no observations.</p>\n<h3>unknown_intent: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>zero_relevant: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>missing_target: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>constraint_unknown: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>constraint_conflict: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>Observed source/catalog gaps requiring review</h3><p>Unavailable: no observations.</p>\n<h3>Measured latency (milliseconds, nearest-rank quantiles)</h3><pre>{\n  &quot;count&quot;: 0,\n  &quot;p50&quot;: null,\n  &quot;p95&quot;: null,\n  &quot;max&quot;: null\n}</pre></section>\n<section><h2>Source: observed_traffic</h2>\n<p>unavailable_no_events; events: 0; zero relevant: 0</p>\n<h3>Top queries</h3><p>Unavailable: no observations.</p>\n<h3>Observed intents</h3><p>Unavailable: no observations.</p>\n<h3>Query mechanisms</h3><p>Unavailable: no observations.</p>\n<h3>Explicit requirements</h3><p>Unavailable: no observations.</p>\n<h3>unknown_intent: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>zero_relevant: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>missing_target: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>constraint_unknown: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>constraint_conflict: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>Observed source/catalog gaps requiring review</h3><p>Unavailable: no observations.</p>\n<h3>Measured latency (milliseconds, nearest-rank quantiles)</h3><pre>{\n  &quot;count&quot;: 0,\n  &quot;p50&quot;: null,\n  &quot;p95&quot;: null,\n  &quot;max&quot;: null\n}</pre></section>\n<section><h2>Source: offline_evaluation</h2>\n<p>unavailable_no_events; events: 0; zero relevant: 0</p>\n<h3>Top queries</h3><p>Unavailable: no observations.</p>\n<h3>Observed intents</h3><p>Unavailable: no observations.</p>\n<h3>Query mechanisms</h3><p>Unavailable: no observations.</p>\n<h3>Explicit requirements</h3><p>Unavailable: no observations.</p>\n<h3>unknown_intent: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>zero_relevant: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>missing_target: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>constraint_unknown: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>constraint_conflict: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>Observed source/catalog gaps requiring review</h3><p>Unavailable: no observations.</p>\n<h3>Measured latency (milliseconds, nearest-rank quantiles)</h3><pre>{\n  &quot;count&quot;: 0,\n  &quot;p50&quot;: null,\n  &quot;p95&quot;: null,\n  &quot;max&quot;: null\n}</pre></section>\n<h2>Cost</h2><p>Unavailable: no measured cost data supplied.</p>\n<p>Synthetic profile events: 0</p>\n</body></html>"
  },
  "contradictory_target": {
    "input": [
      {
        "schema_version": 1,
        "event_id": "00000000-0000-0000-0000-000000000001",
        "observed_at": "2026-11-27T00:00:00Z",
        "query": "<b>Я & \"X\"</b>",
        "observed_intent": "product",
        "query_mechanisms": [
          "<b>Я & \"X\"</b>",
          "<b>Я & \"X\"</b>"
        ],
        "explicit_constraints": {
          "version": "5"
        },
        "actual_relevant_count": 1,
        "result_family_keys": [
          "group:<b>Я & \"X\"</b>",
          "padding:<b>Я & \"X\"</b>"
        ],
        "result_observations": [
          {
            "product_key": "group:<b>Я & \"X\"</b>",
            "relevant": true,
            "constraint_status": {
              "version": "unknown"
            }
          },
          {
            "product_key": "padding:<b>Я & \"X\"</b>",
            "relevant": false,
            "constraint_status": {
              "version": "conflict"
            }
          }
        ],
        "missing_targets": [],
        "latency_ms": 1,
        "context": {
          "source": "mock"
        }
      },
      {
        "schema_version": 1,
        "event_id": "00000000-0000-0000-0000-000000000002",
        "observed_at": "2026-11-27T00:00:00Z",
        "query": "&lt;b&gt;Я & \"X\"&lt;/b&gt;",
        "observed_intent": "product",
        "query_mechanisms": [
          "&lt;b&gt;Я & \"X\"&lt;/b&gt;",
          "&lt;b&gt;Я & \"X\"&lt;/b&gt;"
        ],
        "explicit_constraints": {
          "version": "5",
          "unavailable_identity": "&lt;b&gt;Я & \"X\"&lt;/b&gt;"
        },
        "actual_relevant_count": 1,
        "result_family_keys": [
          "group:&lt;b&gt;Я & \"X\"&lt;/b&gt;",
          "padding:&lt;b&gt;Я & \"X\"&lt;/b&gt;"
        ],
        "result_observations": [
          {
            "product_key": "group:&lt;b&gt;Я & \"X\"&lt;/b&gt;",
            "relevant": true,
            "constraint_status": {
              "version": "unknown"
            }
          },
          {
            "product_key": "padding:&lt;b&gt;Я & \"X\"&lt;/b&gt;",
            "relevant": false,
            "constraint_status": {
              "version": "conflict"
            }
          }
        ],
        "missing_targets": [
          "&lt;b&gt;Я & \"X\"&lt;/b&gt;"
        ],
        "latency_ms": 2,
        "context": {
          "source": "mock"
        }
      }
    ],
    "report": {
      "schema_version": 1,
      "status": "partial",
      "data_completeness": "incomplete",
      "valid_event_count": 1,
      "diagnostics": {
        "input_status": "available",
        "lines": 2,
        "malformed_lines": 1,
        "duplicate_events": 0,
        "conflicting_event_ids": 0,
        "conflicting_event_lines": 0,
        "conflicts": [],
        "issues": [
          {
            "line": 2,
            "kind": "malformed"
          }
        ]
      },
      "sources": {
        "fixture": {
          "event_count": 0,
          "status": "unavailable_no_events",
          "zero_relevant_events": 0,
          "zero_relevant_rate": null,
          "top_queries": [],
          "intents": [],
          "mechanisms": [],
          "explicit_requirements": [],
          "clusters": {
            "unknown_intent": {
              "event_count": 0,
              "queries": []
            },
            "zero_relevant": {
              "event_count": 0,
              "queries": []
            },
            "missing_target": {
              "event_count": 0,
              "queries": []
            },
            "constraint_unknown": {
              "event_count": 0,
              "queries": []
            },
            "constraint_conflict": {
              "event_count": 0,
              "queries": []
            }
          },
          "source_catalog_gaps": [],
          "measured_latency_ms": {
            "count": 0,
            "p50": null,
            "p95": null,
            "max": null
          }
        },
        "mock": {
          "event_count": 1,
          "status": "available",
          "zero_relevant_events": 0,
          "zero_relevant_rate": 0.0,
          "top_queries": [
            {
              "value": "<b>Я & \"X\"</b>",
              "count": 1
            }
          ],
          "intents": [
            {
              "value": "product",
              "count": 1
            }
          ],
          "mechanisms": [
            {
              "value": "<b>Я & \"X\"</b>",
              "count": 1
            }
          ],
          "explicit_requirements": [
            {
              "value": "version",
              "count": 1
            }
          ],
          "clusters": {
            "unknown_intent": {
              "event_count": 0,
              "queries": []
            },
            "zero_relevant": {
              "event_count": 0,
              "queries": []
            },
            "missing_target": {
              "event_count": 0,
              "queries": []
            },
            "constraint_unknown": {
              "event_count": 1,
              "queries": [
                {
                  "value": "<b>Я & \"X\"</b>",
                  "count": 1
                }
              ]
            },
            "constraint_conflict": {
              "event_count": 0,
              "queries": []
            }
          },
          "source_catalog_gaps": [
            {
              "target": "group:<b>Я & \"X\"</b>",
              "requirement": "version",
              "status": "unknown",
              "observations": 1
            }
          ],
          "measured_latency_ms": {
            "count": 1,
            "p50": 1,
            "p95": 1,
            "max": 1
          }
        },
        "observed_demo": {
          "event_count": 0,
          "status": "unavailable_no_events",
          "zero_relevant_events": 0,
          "zero_relevant_rate": null,
          "top_queries": [],
          "intents": [],
          "mechanisms": [],
          "explicit_requirements": [],
          "clusters": {
            "unknown_intent": {
              "event_count": 0,
              "queries": []
            },
            "zero_relevant": {
              "event_count": 0,
              "queries": []
            },
            "missing_target": {
              "event_count": 0,
              "queries": []
            },
            "constraint_unknown": {
              "event_count": 0,
              "queries": []
            },
            "constraint_conflict": {
              "event_count": 0,
              "queries": []
            }
          },
          "source_catalog_gaps": [],
          "measured_latency_ms": {
            "count": 0,
            "p50": null,
            "p95": null,
            "max": null
          }
        },
        "observed_traffic": {
          "event_count": 0,
          "status": "unavailable_no_events",
          "zero_relevant_events": 0,
          "zero_relevant_rate": null,
          "top_queries": [],
          "intents": [],
          "mechanisms": [],
          "explicit_requirements": [],
          "clusters": {
            "unknown_intent": {
              "event_count": 0,
              "queries": []
            },
            "zero_relevant": {
              "event_count": 0,
              "queries": []
            },
            "missing_target": {
              "event_count": 0,
              "queries": []
            },
            "constraint_unknown": {
              "event_count": 0,
              "queries": []
            },
            "constraint_conflict": {
              "event_count": 0,
              "queries": []
            }
          },
          "source_catalog_gaps": [],
          "measured_latency_ms": {
            "count": 0,
            "p50": null,
            "p95": null,
            "max": null
          }
        },
        "offline_evaluation": {
          "event_count": 0,
          "status": "unavailable_no_events",
          "zero_relevant_events": 0,
          "zero_relevant_rate": null,
          "top_queries": [],
          "intents": [],
          "mechanisms": [],
          "explicit_requirements": [],
          "clusters": {
            "unknown_intent": {
              "event_count": 0,
              "queries": []
            },
            "zero_relevant": {
              "event_count": 0,
              "queries": []
            },
            "missing_target": {
              "event_count": 0,
              "queries": []
            },
            "constraint_unknown": {
              "event_count": 0,
              "queries": []
            },
            "constraint_conflict": {
              "event_count": 0,
              "queries": []
            }
          },
          "source_catalog_gaps": [],
          "measured_latency_ms": {
            "count": 0,
            "p50": null,
            "p95": null,
            "max": null
          }
        }
      },
      "synthetic_profile_events": 0,
      "scope": "Local search observations; fixture/mock/offline records are separate sources. No customer traffic volume, clicks, orders, popularity or revenue is inferred.",
      "interpretation": "Relevance is the engine's observed retrieval flag, not human quality judgment. Constraint clusters describe displayed relevant families only; a conflict is a review signal, not proof the entire catalog lacks an SKU. Zero relevant results remains a failure even with four fallback cards.",
      "cost": {
        "status": "unavailable",
        "reason": "No measured cost data supplied"
      }
    },
    "html": "<!doctype html><html lang=\"en\"><meta charset=\"utf-8\">\n<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">\n<title>Local search-event diagnosis</title>\n<style>body{font:16px system-ui;max-width:1100px;margin:2rem auto;padding:1rem}table{border-collapse:collapse;width:100%}th,td{border:1px solid #bbb;padding:.4rem;text-align:left;overflow-wrap:anywhere}pre{white-space:pre-wrap}</style><body>\n<h1>Local search-event diagnosis</h1>\n<p>Status: <strong>partial</strong>; valid events: 1; completeness: incomplete</p>\n<p>Local search observations; fixture/mock/offline records are separate sources. No customer traffic volume, clicks, orders, popularity or revenue is inferred.</p><p>Relevance is the engine&#x27;s observed retrieval flag, not human quality judgment. Constraint clusters describe displayed relevant families only; a conflict is a review signal, not proof the entire catalog lacks an SKU. Zero relevant results remains a failure even with four fallback cards.</p>\n<h2>Input diagnostics</h2>\n<pre>{\n  &quot;input_status&quot;: &quot;available&quot;,\n  &quot;lines&quot;: 2,\n  &quot;malformed_lines&quot;: 1,\n  &quot;duplicate_events&quot;: 0,\n  &quot;conflicting_event_ids&quot;: 0,\n  &quot;conflicting_event_lines&quot;: 0,\n  &quot;conflicts&quot;: [],\n  &quot;issues&quot;: [\n    {\n      &quot;line&quot;: 2,\n      &quot;kind&quot;: &quot;malformed&quot;\n    }\n  ]\n}</pre>\n<section><h2>Source: fixture</h2>\n<p>unavailable_no_events; events: 0; zero relevant: 0</p>\n<h3>Top queries</h3><p>Unavailable: no observations.</p>\n<h3>Observed intents</h3><p>Unavailable: no observations.</p>\n<h3>Query mechanisms</h3><p>Unavailable: no observations.</p>\n<h3>Explicit requirements</h3><p>Unavailable: no observations.</p>\n<h3>unknown_intent: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>zero_relevant: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>missing_target: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>constraint_unknown: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>constraint_conflict: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>Observed source/catalog gaps requiring review</h3><p>Unavailable: no observations.</p>\n<h3>Measured latency (milliseconds, nearest-rank quantiles)</h3><pre>{\n  &quot;count&quot;: 0,\n  &quot;p50&quot;: null,\n  &quot;p95&quot;: null,\n  &quot;max&quot;: null\n}</pre></section>\n<section><h2>Source: mock</h2>\n<p>available; events: 1; zero relevant: 0</p>\n<h3>Top queries</h3><table><thead><tr><th>value</th><th>count</th></tr></thead><tbody><tr><td>&lt;b&gt;Я &amp; &quot;X&quot;&lt;/b&gt;</td><td>1</td></tr></tbody></table>\n<h3>Observed intents</h3><table><thead><tr><th>value</th><th>count</th></tr></thead><tbody><tr><td>product</td><td>1</td></tr></tbody></table>\n<h3>Query mechanisms</h3><table><thead><tr><th>value</th><th>count</th></tr></thead><tbody><tr><td>&lt;b&gt;Я &amp; &quot;X&quot;&lt;/b&gt;</td><td>1</td></tr></tbody></table>\n<h3>Explicit requirements</h3><table><thead><tr><th>value</th><th>count</th></tr></thead><tbody><tr><td>version</td><td>1</td></tr></tbody></table>\n<h3>unknown_intent: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>zero_relevant: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>missing_target: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>constraint_unknown: 1 events</h3><table><thead><tr><th>value</th><th>count</th></tr></thead><tbody><tr><td>&lt;b&gt;Я &amp; &quot;X&quot;&lt;/b&gt;</td><td>1</td></tr></tbody></table>\n<h3>constraint_conflict: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>Observed source/catalog gaps requiring review</h3><table><thead><tr><th>target</th><th>requirement</th><th>status</th><th>observations</th></tr></thead><tbody><tr><td>group:&lt;b&gt;Я &amp; &quot;X&quot;&lt;/b&gt;</td><td>version</td><td>unknown</td><td>1</td></tr></tbody></table>\n<h3>Measured latency (milliseconds, nearest-rank quantiles)</h3><pre>{\n  &quot;count&quot;: 1,\n  &quot;p50&quot;: 1,\n  &quot;p95&quot;: 1,\n  &quot;max&quot;: 1\n}</pre></section>\n<section><h2>Source: observed_demo</h2>\n<p>unavailable_no_events; events: 0; zero relevant: 0</p>\n<h3>Top queries</h3><p>Unavailable: no observations.</p>\n<h3>Observed intents</h3><p>Unavailable: no observations.</p>\n<h3>Query mechanisms</h3><p>Unavailable: no observations.</p>\n<h3>Explicit requirements</h3><p>Unavailable: no observations.</p>\n<h3>unknown_intent: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>zero_relevant: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>missing_target: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>constraint_unknown: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>constraint_conflict: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>Observed source/catalog gaps requiring review</h3><p>Unavailable: no observations.</p>\n<h3>Measured latency (milliseconds, nearest-rank quantiles)</h3><pre>{\n  &quot;count&quot;: 0,\n  &quot;p50&quot;: null,\n  &quot;p95&quot;: null,\n  &quot;max&quot;: null\n}</pre></section>\n<section><h2>Source: observed_traffic</h2>\n<p>unavailable_no_events; events: 0; zero relevant: 0</p>\n<h3>Top queries</h3><p>Unavailable: no observations.</p>\n<h3>Observed intents</h3><p>Unavailable: no observations.</p>\n<h3>Query mechanisms</h3><p>Unavailable: no observations.</p>\n<h3>Explicit requirements</h3><p>Unavailable: no observations.</p>\n<h3>unknown_intent: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>zero_relevant: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>missing_target: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>constraint_unknown: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>constraint_conflict: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>Observed source/catalog gaps requiring review</h3><p>Unavailable: no observations.</p>\n<h3>Measured latency (milliseconds, nearest-rank quantiles)</h3><pre>{\n  &quot;count&quot;: 0,\n  &quot;p50&quot;: null,\n  &quot;p95&quot;: null,\n  &quot;max&quot;: null\n}</pre></section>\n<section><h2>Source: offline_evaluation</h2>\n<p>unavailable_no_events; events: 0; zero relevant: 0</p>\n<h3>Top queries</h3><p>Unavailable: no observations.</p>\n<h3>Observed intents</h3><p>Unavailable: no observations.</p>\n<h3>Query mechanisms</h3><p>Unavailable: no observations.</p>\n<h3>Explicit requirements</h3><p>Unavailable: no observations.</p>\n<h3>unknown_intent: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>zero_relevant: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>missing_target: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>constraint_unknown: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>constraint_conflict: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>Observed source/catalog gaps requiring review</h3><p>Unavailable: no observations.</p>\n<h3>Measured latency (milliseconds, nearest-rank quantiles)</h3><pre>{\n  &quot;count&quot;: 0,\n  &quot;p50&quot;: null,\n  &quot;p95&quot;: null,\n  &quot;max&quot;: null\n}</pre></section>\n<h2>Cost</h2><p>Unavailable: no measured cost data supplied.</p>\n<p>Synthetic profile events: 0</p>\n</body></html>"
  },
  "absent_count": {
    "input": [
      {
        "schema_version": 1,
        "event_id": "00000000-0000-0000-0000-000000000001",
        "observed_at": "2026-11-27T00:00:00Z",
        "query": "<b>Я & \"X\"</b>",
        "observed_intent": "product",
        "query_mechanisms": [
          "<b>Я & \"X\"</b>",
          "<b>Я & \"X\"</b>"
        ],
        "explicit_constraints": {
          "version": "5"
        },
        "actual_relevant_count": 1,
        "result_family_keys": [
          "group:<b>Я & \"X\"</b>",
          "padding:<b>Я & \"X\"</b>"
        ],
        "result_observations": [
          {
            "product_key": "group:<b>Я & \"X\"</b>",
            "relevant": true,
            "constraint_status": {
              "version": "unknown"
            }
          },
          {
            "product_key": "padding:<b>Я & \"X\"</b>",
            "relevant": false,
            "constraint_status": {
              "version": "conflict"
            }
          }
        ],
        "missing_targets": [],
        "latency_ms": 1,
        "context": {
          "source": "mock"
        }
      },
      {
        "schema_version": 1,
        "event_id": "00000000-0000-0000-0000-000000000002",
        "observed_at": "2026-11-27T00:00:00Z",
        "query": "&lt;b&gt;Я & \"X\"&lt;/b&gt;",
        "observed_intent": "product",
        "query_mechanisms": [
          "&lt;b&gt;Я & \"X\"&lt;/b&gt;",
          "&lt;b&gt;Я & \"X\"&lt;/b&gt;"
        ],
        "explicit_constraints": {
          "version": "5"
        },
        "result_family_keys": [
          "group:&lt;b&gt;Я & \"X\"&lt;/b&gt;",
          "padding:&lt;b&gt;Я & \"X\"&lt;/b&gt;"
        ],
        "result_observations": [
          {
            "product_key": "group:&lt;b&gt;Я & \"X\"&lt;/b&gt;",
            "relevant": true,
            "constraint_status": {
              "version": "unknown"
            }
          },
          {
            "product_key": "padding:&lt;b&gt;Я & \"X\"&lt;/b&gt;",
            "relevant": false,
            "constraint_status": {
              "version": "conflict"
            }
          }
        ],
        "missing_targets": [],
        "latency_ms": 2,
        "context": {
          "source": "mock"
        }
      }
    ],
    "report": {
      "schema_version": 1,
      "status": "partial",
      "data_completeness": "incomplete",
      "valid_event_count": 1,
      "diagnostics": {
        "input_status": "available",
        "lines": 2,
        "malformed_lines": 1,
        "duplicate_events": 0,
        "conflicting_event_ids": 0,
        "conflicting_event_lines": 0,
        "conflicts": [],
        "issues": [
          {
            "line": 2,
            "kind": "malformed"
          }
        ]
      },
      "sources": {
        "fixture": {
          "event_count": 0,
          "status": "unavailable_no_events",
          "zero_relevant_events": 0,
          "zero_relevant_rate": null,
          "top_queries": [],
          "intents": [],
          "mechanisms": [],
          "explicit_requirements": [],
          "clusters": {
            "unknown_intent": {
              "event_count": 0,
              "queries": []
            },
            "zero_relevant": {
              "event_count": 0,
              "queries": []
            },
            "missing_target": {
              "event_count": 0,
              "queries": []
            },
            "constraint_unknown": {
              "event_count": 0,
              "queries": []
            },
            "constraint_conflict": {
              "event_count": 0,
              "queries": []
            }
          },
          "source_catalog_gaps": [],
          "measured_latency_ms": {
            "count": 0,
            "p50": null,
            "p95": null,
            "max": null
          }
        },
        "mock": {
          "event_count": 1,
          "status": "available",
          "zero_relevant_events": 0,
          "zero_relevant_rate": 0.0,
          "top_queries": [
            {
              "value": "<b>Я & \"X\"</b>",
              "count": 1
            }
          ],
          "intents": [
            {
              "value": "product",
              "count": 1
            }
          ],
          "mechanisms": [
            {
              "value": "<b>Я & \"X\"</b>",
              "count": 1
            }
          ],
          "explicit_requirements": [
            {
              "value": "version",
              "count": 1
            }
          ],
          "clusters": {
            "unknown_intent": {
              "event_count": 0,
              "queries": []
            },
            "zero_relevant": {
              "event_count": 0,
              "queries": []
            },
            "missing_target": {
              "event_count": 0,
              "queries": []
            },
            "constraint_unknown": {
              "event_count": 1,
              "queries": [
                {
                  "value": "<b>Я & \"X\"</b>",
                  "count": 1
                }
              ]
            },
            "constraint_conflict": {
              "event_count": 0,
              "queries": []
            }
          },
          "source_catalog_gaps": [
            {
              "target": "group:<b>Я & \"X\"</b>",
              "requirement": "version",
              "status": "unknown",
              "observations": 1
            }
          ],
          "measured_latency_ms": {
            "count": 1,
            "p50": 1,
            "p95": 1,
            "max": 1
          }
        },
        "observed_demo": {
          "event_count": 0,
          "status": "unavailable_no_events",
          "zero_relevant_events": 0,
          "zero_relevant_rate": null,
          "top_queries": [],
          "intents": [],
          "mechanisms": [],
          "explicit_requirements": [],
          "clusters": {
            "unknown_intent": {
              "event_count": 0,
              "queries": []
            },
            "zero_relevant": {
              "event_count": 0,
              "queries": []
            },
            "missing_target": {
              "event_count": 0,
              "queries": []
            },
            "constraint_unknown": {
              "event_count": 0,
              "queries": []
            },
            "constraint_conflict": {
              "event_count": 0,
              "queries": []
            }
          },
          "source_catalog_gaps": [],
          "measured_latency_ms": {
            "count": 0,
            "p50": null,
            "p95": null,
            "max": null
          }
        },
        "observed_traffic": {
          "event_count": 0,
          "status": "unavailable_no_events",
          "zero_relevant_events": 0,
          "zero_relevant_rate": null,
          "top_queries": [],
          "intents": [],
          "mechanisms": [],
          "explicit_requirements": [],
          "clusters": {
            "unknown_intent": {
              "event_count": 0,
              "queries": []
            },
            "zero_relevant": {
              "event_count": 0,
              "queries": []
            },
            "missing_target": {
              "event_count": 0,
              "queries": []
            },
            "constraint_unknown": {
              "event_count": 0,
              "queries": []
            },
            "constraint_conflict": {
              "event_count": 0,
              "queries": []
            }
          },
          "source_catalog_gaps": [],
          "measured_latency_ms": {
            "count": 0,
            "p50": null,
            "p95": null,
            "max": null
          }
        },
        "offline_evaluation": {
          "event_count": 0,
          "status": "unavailable_no_events",
          "zero_relevant_events": 0,
          "zero_relevant_rate": null,
          "top_queries": [],
          "intents": [],
          "mechanisms": [],
          "explicit_requirements": [],
          "clusters": {
            "unknown_intent": {
              "event_count": 0,
              "queries": []
            },
            "zero_relevant": {
              "event_count": 0,
              "queries": []
            },
            "missing_target": {
              "event_count": 0,
              "queries": []
            },
            "constraint_unknown": {
              "event_count": 0,
              "queries": []
            },
            "constraint_conflict": {
              "event_count": 0,
              "queries": []
            }
          },
          "source_catalog_gaps": [],
          "measured_latency_ms": {
            "count": 0,
            "p50": null,
            "p95": null,
            "max": null
          }
        }
      },
      "synthetic_profile_events": 0,
      "scope": "Local search observations; fixture/mock/offline records are separate sources. No customer traffic volume, clicks, orders, popularity or revenue is inferred.",
      "interpretation": "Relevance is the engine's observed retrieval flag, not human quality judgment. Constraint clusters describe displayed relevant families only; a conflict is a review signal, not proof the entire catalog lacks an SKU. Zero relevant results remains a failure even with four fallback cards.",
      "cost": {
        "status": "unavailable",
        "reason": "No measured cost data supplied"
      }
    },
    "html": "<!doctype html><html lang=\"en\"><meta charset=\"utf-8\">\n<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">\n<title>Local search-event diagnosis</title>\n<style>body{font:16px system-ui;max-width:1100px;margin:2rem auto;padding:1rem}table{border-collapse:collapse;width:100%}th,td{border:1px solid #bbb;padding:.4rem;text-align:left;overflow-wrap:anywhere}pre{white-space:pre-wrap}</style><body>\n<h1>Local search-event diagnosis</h1>\n<p>Status: <strong>partial</strong>; valid events: 1; completeness: incomplete</p>\n<p>Local search observations; fixture/mock/offline records are separate sources. No customer traffic volume, clicks, orders, popularity or revenue is inferred.</p><p>Relevance is the engine&#x27;s observed retrieval flag, not human quality judgment. Constraint clusters describe displayed relevant families only; a conflict is a review signal, not proof the entire catalog lacks an SKU. Zero relevant results remains a failure even with four fallback cards.</p>\n<h2>Input diagnostics</h2>\n<pre>{\n  &quot;input_status&quot;: &quot;available&quot;,\n  &quot;lines&quot;: 2,\n  &quot;malformed_lines&quot;: 1,\n  &quot;duplicate_events&quot;: 0,\n  &quot;conflicting_event_ids&quot;: 0,\n  &quot;conflicting_event_lines&quot;: 0,\n  &quot;conflicts&quot;: [],\n  &quot;issues&quot;: [\n    {\n      &quot;line&quot;: 2,\n      &quot;kind&quot;: &quot;malformed&quot;\n    }\n  ]\n}</pre>\n<section><h2>Source: fixture</h2>\n<p>unavailable_no_events; events: 0; zero relevant: 0</p>\n<h3>Top queries</h3><p>Unavailable: no observations.</p>\n<h3>Observed intents</h3><p>Unavailable: no observations.</p>\n<h3>Query mechanisms</h3><p>Unavailable: no observations.</p>\n<h3>Explicit requirements</h3><p>Unavailable: no observations.</p>\n<h3>unknown_intent: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>zero_relevant: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>missing_target: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>constraint_unknown: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>constraint_conflict: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>Observed source/catalog gaps requiring review</h3><p>Unavailable: no observations.</p>\n<h3>Measured latency (milliseconds, nearest-rank quantiles)</h3><pre>{\n  &quot;count&quot;: 0,\n  &quot;p50&quot;: null,\n  &quot;p95&quot;: null,\n  &quot;max&quot;: null\n}</pre></section>\n<section><h2>Source: mock</h2>\n<p>available; events: 1; zero relevant: 0</p>\n<h3>Top queries</h3><table><thead><tr><th>value</th><th>count</th></tr></thead><tbody><tr><td>&lt;b&gt;Я &amp; &quot;X&quot;&lt;/b&gt;</td><td>1</td></tr></tbody></table>\n<h3>Observed intents</h3><table><thead><tr><th>value</th><th>count</th></tr></thead><tbody><tr><td>product</td><td>1</td></tr></tbody></table>\n<h3>Query mechanisms</h3><table><thead><tr><th>value</th><th>count</th></tr></thead><tbody><tr><td>&lt;b&gt;Я &amp; &quot;X&quot;&lt;/b&gt;</td><td>1</td></tr></tbody></table>\n<h3>Explicit requirements</h3><table><thead><tr><th>value</th><th>count</th></tr></thead><tbody><tr><td>version</td><td>1</td></tr></tbody></table>\n<h3>unknown_intent: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>zero_relevant: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>missing_target: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>constraint_unknown: 1 events</h3><table><thead><tr><th>value</th><th>count</th></tr></thead><tbody><tr><td>&lt;b&gt;Я &amp; &quot;X&quot;&lt;/b&gt;</td><td>1</td></tr></tbody></table>\n<h3>constraint_conflict: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>Observed source/catalog gaps requiring review</h3><table><thead><tr><th>target</th><th>requirement</th><th>status</th><th>observations</th></tr></thead><tbody><tr><td>group:&lt;b&gt;Я &amp; &quot;X&quot;&lt;/b&gt;</td><td>version</td><td>unknown</td><td>1</td></tr></tbody></table>\n<h3>Measured latency (milliseconds, nearest-rank quantiles)</h3><pre>{\n  &quot;count&quot;: 1,\n  &quot;p50&quot;: 1,\n  &quot;p95&quot;: 1,\n  &quot;max&quot;: 1\n}</pre></section>\n<section><h2>Source: observed_demo</h2>\n<p>unavailable_no_events; events: 0; zero relevant: 0</p>\n<h3>Top queries</h3><p>Unavailable: no observations.</p>\n<h3>Observed intents</h3><p>Unavailable: no observations.</p>\n<h3>Query mechanisms</h3><p>Unavailable: no observations.</p>\n<h3>Explicit requirements</h3><p>Unavailable: no observations.</p>\n<h3>unknown_intent: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>zero_relevant: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>missing_target: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>constraint_unknown: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>constraint_conflict: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>Observed source/catalog gaps requiring review</h3><p>Unavailable: no observations.</p>\n<h3>Measured latency (milliseconds, nearest-rank quantiles)</h3><pre>{\n  &quot;count&quot;: 0,\n  &quot;p50&quot;: null,\n  &quot;p95&quot;: null,\n  &quot;max&quot;: null\n}</pre></section>\n<section><h2>Source: observed_traffic</h2>\n<p>unavailable_no_events; events: 0; zero relevant: 0</p>\n<h3>Top queries</h3><p>Unavailable: no observations.</p>\n<h3>Observed intents</h3><p>Unavailable: no observations.</p>\n<h3>Query mechanisms</h3><p>Unavailable: no observations.</p>\n<h3>Explicit requirements</h3><p>Unavailable: no observations.</p>\n<h3>unknown_intent: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>zero_relevant: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>missing_target: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>constraint_unknown: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>constraint_conflict: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>Observed source/catalog gaps requiring review</h3><p>Unavailable: no observations.</p>\n<h3>Measured latency (milliseconds, nearest-rank quantiles)</h3><pre>{\n  &quot;count&quot;: 0,\n  &quot;p50&quot;: null,\n  &quot;p95&quot;: null,\n  &quot;max&quot;: null\n}</pre></section>\n<section><h2>Source: offline_evaluation</h2>\n<p>unavailable_no_events; events: 0; zero relevant: 0</p>\n<h3>Top queries</h3><p>Unavailable: no observations.</p>\n<h3>Observed intents</h3><p>Unavailable: no observations.</p>\n<h3>Query mechanisms</h3><p>Unavailable: no observations.</p>\n<h3>Explicit requirements</h3><p>Unavailable: no observations.</p>\n<h3>unknown_intent: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>zero_relevant: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>missing_target: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>constraint_unknown: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>constraint_conflict: 0 events</h3><p>Unavailable: no observations.</p>\n<h3>Observed source/catalog gaps requiring review</h3><p>Unavailable: no observations.</p>\n<h3>Measured latency (milliseconds, nearest-rank quantiles)</h3><pre>{\n  &quot;count&quot;: 0,\n  &quot;p50&quot;: null,\n  &quot;p95&quot;: null,\n  &quot;max&quot;: null\n}</pre></section>\n<h2>Cost</h2><p>Unavailable: no measured cost data supplied.</p>\n<p>Synthetic profile events: 0</p>\n</body></html>"
  },
  "query_same_id_False": {
    "input": {
      "schema_version": 1,
      "quality": {
        "datasets": {
          "<b>Я & \"X\"</b>": {
            "splits": {
              "test": {
                "systems": {
                  "engine": {
                    "per_query": {
                      "id-0": {
                        "query_id": "id-0",
                        "answerable": true,
                        "observed": true,
                        "expected_intent": "product",
                        "phenomena": [
                          "natural",
                          "<b>Я & \"X\"</b>"
                        ],
                        "relevance_status": "available",
                        "target": "product_keys",
                        "relevant_set_size": 1,
                        "result_count": 0,
                        "raw_result_count": 0,
                        "duplicate_count": 0,
                        "hit_at_1": 0.0,
                        "recall_at_4": 0.0,
                        "ndcg_at_10": 0.0,
                        "mrr": 0.0,
                        "empty_rate": 1.0,
                        "four_card_rate": 0.0,
                        "intent_accuracy": 1.0
                      }
                    },
                    "aggregate": {
                      "hit_at_1": 0.0,
                      "recall_at_4": 0.0,
                      "ndcg_at_10": 0.0,
                      "mrr": 0.0,
                      "empty_rate": 1.0,
                      "four_card_rate": 0.0,
                      "intent_accuracy": 1.0,
                      "counts": {
                        "queries": 1,
                        "observed": 1,
                        "unavailable": 0,
                        "answerable": 1,
                        "no_answer": 0,
                        "answerable_observed": 1
                      },
                      "denominators": {
                        "hit_at_1": 1,
                        "recall_at_4": 1,
                        "ndcg_at_10": 1,
                        "mrr": 1,
                        "empty_rate": 1,
                        "four_card_rate": 1,
                        "intent_accuracy": 1
                      },
                      "coverage": 1.0,
                      "metric_coverage": {
                        "hit_at_1": 1.0,
                        "recall_at_4": 1.0,
                        "ndcg_at_10": 1.0,
                        "mrr": 1.0,
                        "empty_rate": 1.0,
                        "four_card_rate": 1.0,
                        "intent_accuracy": 1.0
                      }
                    },
                    "per_phenomenon": {
                      "<b>Я & \"X\"</b>": {
                        "hit_at_1": 0.0,
                        "recall_at_4": 0.0,
                        "ndcg_at_10": 0.0,
                        "mrr": 0.0,
                        "empty_rate": 1.0,
                        "four_card_rate": 0.0,
                        "intent_accuracy": 1.0,
                        "counts": {
                          "queries": 1,
                          "observed": 1,
                          "unavailable": 0,
                          "answerable": 1,
                          "no_answer": 0,
                          "answerable_observed": 1
                        },
                        "denominators": {
                          "hit_at_1": 1,
                          "recall_at_4": 1,
                          "ndcg_at_10": 1,
                          "mrr": 1,
                          "empty_rate": 1,
                          "four_card_rate": 1,
                          "intent_accuracy": 1
                        },
                        "coverage": 1.0,
                        "metric_coverage": {
                          "hit_at_1": 1.0,
                          "recall_at_4": 1.0,
                          "ndcg_at_10": 1.0,
                          "mrr": 1.0,
                          "empty_rate": 1.0,
                          "four_card_rate": 1.0,
                          "intent_accuracy": 1.0
                        }
                      },
                      "natural": {
                        "hit_at_1": 0.0,
                        "recall_at_4": 0.0,
                        "ndcg_at_10": 0.0,
                        "mrr": 0.0,
                        "empty_rate": 1.0,
                        "four_card_rate": 0.0,
                        "intent_accuracy": 1.0,
                        "counts": {
                          "queries": 1,
                          "observed": 1,
                          "unavailable": 0,
                          "answerable": 1,
                          "no_answer": 0,
                          "answerable_observed": 1
                        },
                        "denominators": {
                          "hit_at_1": 1,
                          "recall_at_4": 1,
                          "ndcg_at_10": 1,
                          "mrr": 1,
                          "empty_rate": 1,
                          "four_card_rate": 1,
                          "intent_accuracy": 1
                        },
                        "coverage": 1.0,
                        "metric_coverage": {
                          "hit_at_1": 1.0,
                          "recall_at_4": 1.0,
                          "ndcg_at_10": 1.0,
                          "mrr": 1.0,
                          "empty_rate": 1.0,
                          "four_card_rate": 1.0,
                          "intent_accuracy": 1.0
                        }
                      }
                    },
                    "definitions": {
                      "recall_at_4": "Binary success@4: any acceptable relevant product in top 4; not set recall.",
                      "relevance": "Explicit acceptable keys take precedence; otherwise exact category membership.",
                      "ndcg_at_10": "Binary gain / log2(rank+1); IDCG from labels or complete category catalogue.",
                      "mrr": "Reciprocal first judged-relevant rank over all strict retrieved candidates.",
                      "deduplication": "First product_key occurrence wins before all rank cutoffs; preserve order.",
                      "retrieval": "After deduplication remove explicit relevant:false cards; compress remaining ranks from 1. Hit@1 uses rank 1; Recall@4 ranks 1-4; nDCG@10 ranks 1-10; MRR all strict ranks. Unflagged cards remain eligible for label judgment; sections are ignored.",
                      "cardinality": "Empty/four-card rates and result counts use all deduplicated displayed cards.",
                      "aggregation": "Macro means; exclude None; overlapping tags do not duplicate aggregate rows.",
                      "no_answer": "Excluded from relevance; included in observed cardinality and intent.",
                      "unavailable": "Missing/None observation is excluded from every metric denominator.",
                      "intent_accuracy": "Exact expected intent match; missing prediction is unavailable.",
                      "percentile95": "Nearest rank: sorted values[ceil(0.95*n)-1]; empty -> None."
                    }
                  },
                  "naive": {
                    "per_query": {
                      "id-0": {
                        "query_id": "id-0",
                        "answerable": true,
                        "observed": false,
                        "expected_intent": "product",
                        "phenomena": [
                          "natural",
                          "<b>Я & \"X\"</b>"
                        ],
                        "relevance_status": "unavailable",
                        "target": null,
                        "relevant_set_size": null,
                        "result_count": null,
                        "raw_result_count": null,
                        "duplicate_count": null,
                        "hit_at_1": null,
                        "recall_at_4": null,
                        "ndcg_at_10": null,
                        "mrr": null,
                        "empty_rate": null,
                        "four_card_rate": null,
                        "intent_accuracy": null
                      }
                    },
                    "aggregate": {
                      "hit_at_1": null,
                      "recall_at_4": null,
                      "ndcg_at_10": null,
                      "mrr": null,
                      "empty_rate": null,
                      "four_card_rate": null,
                      "intent_accuracy": null,
                      "counts": {
                        "queries": 1,
                        "observed": 0,
                        "unavailable": 1,
                        "answerable": 1,
                        "no_answer": 0,
                        "answerable_observed": 0
                      },
                      "denominators": {
                        "hit_at_1": 0,
                        "recall_at_4": 0,
                        "ndcg_at_10": 0,
                        "mrr": 0,
                        "empty_rate": 0,
                        "four_card_rate": 0,
                        "intent_accuracy": 0
                      },
                      "coverage": 0.0,
                      "metric_coverage": {
                        "hit_at_1": 0.0,
                        "recall_at_4": 0.0,
                        "ndcg_at_10": 0.0,
                        "mrr": 0.0,
                        "empty_rate": 0.0,
                        "four_card_rate": 0.0,
                        "intent_accuracy": 0.0
                      }
                    },
                    "per_phenomenon": {
                      "<b>Я & \"X\"</b>": {
                        "hit_at_1": null,
                        "recall_at_4": null,
                        "ndcg_at_10": null,
                        "mrr": null,
                        "empty_rate": null,
                        "four_card_rate": null,
                        "intent_accuracy": null,
                        "counts": {
                          "queries": 1,
                          "observed": 0,
                          "unavailable": 1,
                          "answerable": 1,
                          "no_answer": 0,
                          "answerable_observed": 0
                        },
                        "denominators": {
                          "hit_at_1": 0,
                          "recall_at_4": 0,
                          "ndcg_at_10": 0,
                          "mrr": 0,
                          "empty_rate": 0,
                          "four_card_rate": 0,
                          "intent_accuracy": 0
                        },
                        "coverage": 0.0,
                        "metric_coverage": {
                          "hit_at_1": 0.0,
                          "recall_at_4": 0.0,
                          "ndcg_at_10": 0.0,
                          "mrr": 0.0,
                          "empty_rate": 0.0,
                          "four_card_rate": 0.0,
                          "intent_accuracy": 0.0
                        }
                      },
                      "natural": {
                        "hit_at_1": null,
                        "recall_at_4": null,
                        "ndcg_at_10": null,
                        "mrr": null,
                        "empty_rate": null,
                        "four_card_rate": null,
                        "intent_accuracy": null,
                        "counts": {
                          "queries": 1,
                          "observed": 0,
                          "unavailable": 1,
                          "answerable": 1,
                          "no_answer": 0,
                          "answerable_observed": 0
                        },
                        "denominators": {
                          "hit_at_1": 0,
                          "recall_at_4": 0,
                          "ndcg_at_10": 0,
                          "mrr": 0,
                          "empty_rate": 0,
                          "four_card_rate": 0,
                          "intent_accuracy": 0
                        },
                        "coverage": 0.0,
                        "metric_coverage": {
                          "hit_at_1": 0.0,
                          "recall_at_4": 0.0,
                          "ndcg_at_10": 0.0,
                          "mrr": 0.0,
                          "empty_rate": 0.0,
                          "four_card_rate": 0.0,
                          "intent_accuracy": 0.0
                        }
                      }
                    },
                    "definitions": {
                      "recall_at_4": "Binary success@4: any acceptable relevant product in top 4; not set recall.",
                      "relevance": "Explicit acceptable keys take precedence; otherwise exact category membership.",
                      "ndcg_at_10": "Binary gain / log2(rank+1); IDCG from labels or complete category catalogue.",
                      "mrr": "Reciprocal first judged-relevant rank over all strict retrieved candidates.",
                      "deduplication": "First product_key occurrence wins before all rank cutoffs; preserve order.",
                      "retrieval": "After deduplication remove explicit relevant:false cards; compress remaining ranks from 1. Hit@1 uses rank 1; Recall@4 ranks 1-4; nDCG@10 ranks 1-10; MRR all strict ranks. Unflagged cards remain eligible for label judgment; sections are ignored.",
                      "cardinality": "Empty/four-card rates and result counts use all deduplicated displayed cards.",
                      "aggregation": "Macro means; exclude None; overlapping tags do not duplicate aggregate rows.",
                      "no_answer": "Excluded from relevance; included in observed cardinality and intent.",
                      "unavailable": "Missing/None observation is excluded from every metric denominator.",
                      "intent_accuracy": "Exact expected intent match; missing prediction is unavailable.",
                      "percentile95": "Nearest rank: sorted values[ceil(0.95*n)-1]; empty -> None."
                    }
                  },
                  "website": {
                    "per_query": {
                      "id-0": {
                        "query_id": "id-0",
                        "answerable": true,
                        "observed": false,
                        "expected_intent": "product",
                        "phenomena": [
                          "natural",
                          "<b>Я & \"X\"</b>"
                        ],
                        "relevance_status": "unavailable",
                        "target": null,
                        "relevant_set_size": null,
                        "result_count": null,
                        "raw_result_count": null,
                        "duplicate_count": null,
                        "hit_at_1": null,
                        "recall_at_4": null,
                        "ndcg_at_10": null,
                        "mrr": null,
                        "empty_rate": null,
                        "four_card_rate": null,
                        "intent_accuracy": null
                      }
                    },
                    "aggregate": {
                      "hit_at_1": null,
                      "recall_at_4": null,
                      "ndcg_at_10": null,
                      "mrr": null,
                      "empty_rate": null,
                      "four_card_rate": null,
                      "intent_accuracy": null,
                      "counts": {
                        "queries": 1,
                        "observed": 0,
                        "unavailable": 1,
                        "answerable": 1,
                        "no_answer": 0,
                        "answerable_observed": 0
                      },
                      "denominators": {
                        "hit_at_1": 0,
                        "recall_at_4": 0,
                        "ndcg_at_10": 0,
                        "mrr": 0,
                        "empty_rate": 0,
                        "four_card_rate": 0,
                        "intent_accuracy": 0
                      },
                      "coverage": 0.0,
                      "metric_coverage": {
                        "hit_at_1": 0.0,
                        "recall_at_4": 0.0,
                        "ndcg_at_10": 0.0,
                        "mrr": 0.0,
                        "empty_rate": 0.0,
                        "four_card_rate": 0.0,
                        "intent_accuracy": 0.0
                      }
                    },
                    "per_phenomenon": {
                      "<b>Я & \"X\"</b>": {
                        "hit_at_1": null,
                        "recall_at_4": null,
                        "ndcg_at_10": null,
                        "mrr": null,
                        "empty_rate": null,
                        "four_card_rate": null,
                        "intent_accuracy": null,
                        "counts": {
                          "queries": 1,
                          "observed": 0,
                          "unavailable": 1,
                          "answerable": 1,
                          "no_answer": 0,
                          "answerable_observed": 0
                        },
                        "denominators": {
                          "hit_at_1": 0,
                          "recall_at_4": 0,
                          "ndcg_at_10": 0,
                          "mrr": 0,
                          "empty_rate": 0,
                          "four_card_rate": 0,
                          "intent_accuracy": 0
                        },
                        "coverage": 0.0,
                        "metric_coverage": {
                          "hit_at_1": 0.0,
                          "recall_at_4": 0.0,
                          "ndcg_at_10": 0.0,
                          "mrr": 0.0,
                          "empty_rate": 0.0,
                          "four_card_rate": 0.0,
                          "intent_accuracy": 0.0
                        }
                      },
                      "natural": {
                        "hit_at_1": null,
                        "recall_at_4": null,
                        "ndcg_at_10": null,
                        "mrr": null,
                        "empty_rate": null,
                        "four_card_rate": null,
                        "intent_accuracy": null,
                        "counts": {
                          "queries": 1,
                          "observed": 0,
                          "unavailable": 1,
                          "answerable": 1,
                          "no_answer": 0,
                          "answerable_observed": 0
                        },
                        "denominators": {
                          "hit_at_1": 0,
                          "recall_at_4": 0,
                          "ndcg_at_10": 0,
                          "mrr": 0,
                          "empty_rate": 0,
                          "four_card_rate": 0,
                          "intent_accuracy": 0
                        },
                        "coverage": 0.0,
                        "metric_coverage": {
                          "hit_at_1": 0.0,
                          "recall_at_4": 0.0,
                          "ndcg_at_10": 0.0,
                          "mrr": 0.0,
                          "empty_rate": 0.0,
                          "four_card_rate": 0.0,
                          "intent_accuracy": 0.0
                        }
                      }
                    },
                    "definitions": {
                      "recall_at_4": "Binary success@4: any acceptable relevant product in top 4; not set recall.",
                      "relevance": "Explicit acceptable keys take precedence; otherwise exact category membership.",
                      "ndcg_at_10": "Binary gain / log2(rank+1); IDCG from labels or complete category catalogue.",
                      "mrr": "Reciprocal first judged-relevant rank over all strict retrieved candidates.",
                      "deduplication": "First product_key occurrence wins before all rank cutoffs; preserve order.",
                      "retrieval": "After deduplication remove explicit relevant:false cards; compress remaining ranks from 1. Hit@1 uses rank 1; Recall@4 ranks 1-4; nDCG@10 ranks 1-10; MRR all strict ranks. Unflagged cards remain eligible for label judgment; sections are ignored.",
                      "cardinality": "Empty/four-card rates and result counts use all deduplicated displayed cards.",
                      "aggregation": "Macro means; exclude None; overlapping tags do not duplicate aggregate rows.",
                      "no_answer": "Excluded from relevance; included in observed cardinality and intent.",
                      "unavailable": "Missing/None observation is excluded from every metric denominator.",
                      "intent_accuracy": "Exact expected intent match; missing prediction is unavailable.",
                      "percentile95": "Nearest rank: sorted values[ceil(0.95*n)-1]; empty -> None."
                    }
                  }
                },
                "cases": [
                  {
                    "query_id": "id-0",
                    "query": "<b>Я & \"X\"</b>",
                    "expected_product_keys": "group:synthetic",
                    "intent": "product",
                    "phenomenon": "natural|<b>Я & \"X\"</b>|<b>Я & \"X\"</b>",
                    "answerable": true,
                    "systems": {
                      "engine": {
                        "results": [],
                        "understanding": {
                          "intent": "product"
                        }
                      }
                    }
                  }
                ],
                "population": "Synthetic T-1365 only"
              }
            }
          },
          "&lt;b&gt;Я & \"X\"&lt;/b&gt;": {
            "splits": {
              "test": {
                "systems": {
                  "engine": {
                    "per_query": {
                      "id-1": {
                        "query_id": "id-1",
                        "answerable": true,
                        "observed": true,
                        "expected_intent": "product",
                        "phenomena": [
                          "natural",
                          "&lt;b&gt;Я & \"X\"&lt;/b&gt;"
                        ],
                        "relevance_status": "available",
                        "target": "product_keys",
                        "relevant_set_size": 1,
                        "result_count": 0,
                        "raw_result_count": 0,
                        "duplicate_count": 0,
                        "hit_at_1": 0.0,
                        "recall_at_4": 0.0,
                        "ndcg_at_10": 0.0,
                        "mrr": 0.0,
                        "empty_rate": 1.0,
                        "four_card_rate": 0.0,
                        "intent_accuracy": 1.0
                      }
                    },
                    "aggregate": {
                      "hit_at_1": 0.0,
                      "recall_at_4": 0.0,
                      "ndcg_at_10": 0.0,
                      "mrr": 0.0,
                      "empty_rate": 1.0,
                      "four_card_rate": 0.0,
                      "intent_accuracy": 1.0,
                      "counts": {
                        "queries": 1,
                        "observed": 1,
                        "unavailable": 0,
                        "answerable": 1,
                        "no_answer": 0,
                        "answerable_observed": 1
                      },
                      "denominators": {
                        "hit_at_1": 1,
                        "recall_at_4": 1,
                        "ndcg_at_10": 1,
                        "mrr": 1,
                        "empty_rate": 1,
                        "four_card_rate": 1,
                        "intent_accuracy": 1
                      },
                      "coverage": 1.0,
                      "metric_coverage": {
                        "hit_at_1": 1.0,
                        "recall_at_4": 1.0,
                        "ndcg_at_10": 1.0,
                        "mrr": 1.0,
                        "empty_rate": 1.0,
                        "four_card_rate": 1.0,
                        "intent_accuracy": 1.0
                      }
                    },
                    "per_phenomenon": {
                      "&lt;b&gt;Я & \"X\"&lt;/b&gt;": {
                        "hit_at_1": 0.0,
                        "recall_at_4": 0.0,
                        "ndcg_at_10": 0.0,
                        "mrr": 0.0,
                        "empty_rate": 1.0,
                        "four_card_rate": 0.0,
                        "intent_accuracy": 1.0,
                        "counts": {
                          "queries": 1,
                          "observed": 1,
                          "unavailable": 0,
                          "answerable": 1,
                          "no_answer": 0,
                          "answerable_observed": 1
                        },
                        "denominators": {
                          "hit_at_1": 1,
                          "recall_at_4": 1,
                          "ndcg_at_10": 1,
                          "mrr": 1,
                          "empty_rate": 1,
                          "four_card_rate": 1,
                          "intent_accuracy": 1
                        },
                        "coverage": 1.0,
                        "metric_coverage": {
                          "hit_at_1": 1.0,
                          "recall_at_4": 1.0,
                          "ndcg_at_10": 1.0,
                          "mrr": 1.0,
                          "empty_rate": 1.0,
                          "four_card_rate": 1.0,
                          "intent_accuracy": 1.0
                        }
                      },
                      "natural": {
                        "hit_at_1": 0.0,
                        "recall_at_4": 0.0,
                        "ndcg_at_10": 0.0,
                        "mrr": 0.0,
                        "empty_rate": 1.0,
                        "four_card_rate": 0.0,
                        "intent_accuracy": 1.0,
                        "counts": {
                          "queries": 1,
                          "observed": 1,
                          "unavailable": 0,
                          "answerable": 1,
                          "no_answer": 0,
                          "answerable_observed": 1
                        },
                        "denominators": {
                          "hit_at_1": 1,
                          "recall_at_4": 1,
                          "ndcg_at_10": 1,
                          "mrr": 1,
                          "empty_rate": 1,
                          "four_card_rate": 1,
                          "intent_accuracy": 1
                        },
                        "coverage": 1.0,
                        "metric_coverage": {
                          "hit_at_1": 1.0,
                          "recall_at_4": 1.0,
                          "ndcg_at_10": 1.0,
                          "mrr": 1.0,
                          "empty_rate": 1.0,
                          "four_card_rate": 1.0,
                          "intent_accuracy": 1.0
                        }
                      }
                    },
                    "definitions": {
                      "recall_at_4": "Binary success@4: any acceptable relevant product in top 4; not set recall.",
                      "relevance": "Explicit acceptable keys take precedence; otherwise exact category membership.",
                      "ndcg_at_10": "Binary gain / log2(rank+1); IDCG from labels or complete category catalogue.",
                      "mrr": "Reciprocal first judged-relevant rank over all strict retrieved candidates.",
                      "deduplication": "First product_key occurrence wins before all rank cutoffs; preserve order.",
                      "retrieval": "After deduplication remove explicit relevant:false cards; compress remaining ranks from 1. Hit@1 uses rank 1; Recall@4 ranks 1-4; nDCG@10 ranks 1-10; MRR all strict ranks. Unflagged cards remain eligible for label judgment; sections are ignored.",
                      "cardinality": "Empty/four-card rates and result counts use all deduplicated displayed cards.",
                      "aggregation": "Macro means; exclude None; overlapping tags do not duplicate aggregate rows.",
                      "no_answer": "Excluded from relevance; included in observed cardinality and intent.",
                      "unavailable": "Missing/None observation is excluded from every metric denominator.",
                      "intent_accuracy": "Exact expected intent match; missing prediction is unavailable.",
                      "percentile95": "Nearest rank: sorted values[ceil(0.95*n)-1]; empty -> None."
                    }
                  },
                  "naive": {
                    "per_query": {
                      "id-1": {
                        "query_id": "id-1",
                        "answerable": true,
                        "observed": false,
                        "expected_intent": "product",
                        "phenomena": [
                          "natural",
                          "&lt;b&gt;Я & \"X\"&lt;/b&gt;"
                        ],
                        "relevance_status": "unavailable",
                        "target": null,
                        "relevant_set_size": null,
                        "result_count": null,
                        "raw_result_count": null,
                        "duplicate_count": null,
                        "hit_at_1": null,
                        "recall_at_4": null,
                        "ndcg_at_10": null,
                        "mrr": null,
                        "empty_rate": null,
                        "four_card_rate": null,
                        "intent_accuracy": null
                      }
                    },
                    "aggregate": {
                      "hit_at_1": null,
                      "recall_at_4": null,
                      "ndcg_at_10": null,
                      "mrr": null,
                      "empty_rate": null,
                      "four_card_rate": null,
                      "intent_accuracy": null,
                      "counts": {
                        "queries": 1,
                        "observed": 0,
                        "unavailable": 1,
                        "answerable": 1,
                        "no_answer": 0,
                        "answerable_observed": 0
                      },
                      "denominators": {
                        "hit_at_1": 0,
                        "recall_at_4": 0,
                        "ndcg_at_10": 0,
                        "mrr": 0,
                        "empty_rate": 0,
                        "four_card_rate": 0,
                        "intent_accuracy": 0
                      },
                      "coverage": 0.0,
                      "metric_coverage": {
                        "hit_at_1": 0.0,
                        "recall_at_4": 0.0,
                        "ndcg_at_10": 0.0,
                        "mrr": 0.0,
                        "empty_rate": 0.0,
                        "four_card_rate": 0.0,
                        "intent_accuracy": 0.0
                      }
                    },
                    "per_phenomenon": {
                      "&lt;b&gt;Я & \"X\"&lt;/b&gt;": {
                        "hit_at_1": null,
                        "recall_at_4": null,
                        "ndcg_at_10": null,
                        "mrr": null,
                        "empty_rate": null,
                        "four_card_rate": null,
                        "intent_accuracy": null,
                        "counts": {
                          "queries": 1,
                          "observed": 0,
                          "unavailable": 1,
                          "answerable": 1,
                          "no_answer": 0,
                          "answerable_observed": 0
                        },
                        "denominators": {
                          "hit_at_1": 0,
                          "recall_at_4": 0,
                          "ndcg_at_10": 0,
                          "mrr": 0,
                          "empty_rate": 0,
                          "four_card_rate": 0,
                          "intent_accuracy": 0
                        },
                        "coverage": 0.0,
                        "metric_coverage": {
                          "hit_at_1": 0.0,
                          "recall_at_4": 0.0,
                          "ndcg_at_10": 0.0,
                          "mrr": 0.0,
                          "empty_rate": 0.0,
                          "four_card_rate": 0.0,
                          "intent_accuracy": 0.0
                        }
                      },
                      "natural": {
                        "hit_at_1": null,
                        "recall_at_4": null,
                        "ndcg_at_10": null,
                        "mrr": null,
                        "empty_rate": null,
                        "four_card_rate": null,
                        "intent_accuracy": null,
                        "counts": {
                          "queries": 1,
                          "observed": 0,
                          "unavailable": 1,
                          "answerable": 1,
                          "no_answer": 0,
                          "answerable_observed": 0
                        },
                        "denominators": {
                          "hit_at_1": 0,
                          "recall_at_4": 0,
                          "ndcg_at_10": 0,
                          "mrr": 0,
                          "empty_rate": 0,
                          "four_card_rate": 0,
                          "intent_accuracy": 0
                        },
                        "coverage": 0.0,
                        "metric_coverage": {
                          "hit_at_1": 0.0,
                          "recall_at_4": 0.0,
                          "ndcg_at_10": 0.0,
                          "mrr": 0.0,
                          "empty_rate": 0.0,
                          "four_card_rate": 0.0,
                          "intent_accuracy": 0.0
                        }
                      }
                    },
                    "definitions": {
                      "recall_at_4": "Binary success@4: any acceptable relevant product in top 4; not set recall.",
                      "relevance": "Explicit acceptable keys take precedence; otherwise exact category membership.",
                      "ndcg_at_10": "Binary gain / log2(rank+1); IDCG from labels or complete category catalogue.",
                      "mrr": "Reciprocal first judged-relevant rank over all strict retrieved candidates.",
                      "deduplication": "First product_key occurrence wins before all rank cutoffs; preserve order.",
                      "retrieval": "After deduplication remove explicit relevant:false cards; compress remaining ranks from 1. Hit@1 uses rank 1; Recall@4 ranks 1-4; nDCG@10 ranks 1-10; MRR all strict ranks. Unflagged cards remain eligible for label judgment; sections are ignored.",
                      "cardinality": "Empty/four-card rates and result counts use all deduplicated displayed cards.",
                      "aggregation": "Macro means; exclude None; overlapping tags do not duplicate aggregate rows.",
                      "no_answer": "Excluded from relevance; included in observed cardinality and intent.",
                      "unavailable": "Missing/None observation is excluded from every metric denominator.",
                      "intent_accuracy": "Exact expected intent match; missing prediction is unavailable.",
                      "percentile95": "Nearest rank: sorted values[ceil(0.95*n)-1]; empty -> None."
                    }
                  },
                  "website": {
                    "per_query": {
                      "id-1": {
                        "query_id": "id-1",
                        "answerable": true,
                        "observed": false,
                        "expected_intent": "product",
                        "phenomena": [
                          "natural",
                          "&lt;b&gt;Я & \"X\"&lt;/b&gt;"
                        ],
                        "relevance_status": "unavailable",
                        "target": null,
                        "relevant_set_size": null,
                        "result_count": null,
                        "raw_result_count": null,
                        "duplicate_count": null,
                        "hit_at_1": null,
                        "recall_at_4": null,
                        "ndcg_at_10": null,
                        "mrr": null,
                        "empty_rate": null,
                        "four_card_rate": null,
                        "intent_accuracy": null
                      }
                    },
                    "aggregate": {
                      "hit_at_1": null,
                      "recall_at_4": null,
                      "ndcg_at_10": null,
                      "mrr": null,
                      "empty_rate": null,
                      "four_card_rate": null,
                      "intent_accuracy": null,
                      "counts": {
                        "queries": 1,
                        "observed": 0,
                        "unavailable": 1,
                        "answerable": 1,
                        "no_answer": 0,
                        "answerable_observed": 0
                      },
                      "denominators": {
                        "hit_at_1": 0,
                        "recall_at_4": 0,
                        "ndcg_at_10": 0,
                        "mrr": 0,
                        "empty_rate": 0,
                        "four_card_rate": 0,
                        "intent_accuracy": 0
                      },
                      "coverage": 0.0,
                      "metric_coverage": {
                        "hit_at_1": 0.0,
                        "recall_at_4": 0.0,
                        "ndcg_at_10": 0.0,
                        "mrr": 0.0,
                        "empty_rate": 0.0,
                        "four_card_rate": 0.0,
                        "intent_accuracy": 0.0
                      }
                    },
                    "per_phenomenon": {
                      "&lt;b&gt;Я & \"X\"&lt;/b&gt;": {
                        "hit_at_1": null,
                        "recall_at_4": null,
                        "ndcg_at_10": null,
                        "mrr": null,
                        "empty_rate": null,
                        "four_card_rate": null,
                        "intent_accuracy": null,
                        "counts": {
                          "queries": 1,
                          "observed": 0,
                          "unavailable": 1,
                          "answerable": 1,
                          "no_answer": 0,
                          "answerable_observed": 0
                        },
                        "denominators": {
                          "hit_at_1": 0,
                          "recall_at_4": 0,
                          "ndcg_at_10": 0,
                          "mrr": 0,
                          "empty_rate": 0,
                          "four_card_rate": 0,
                          "intent_accuracy": 0
                        },
                        "coverage": 0.0,
                        "metric_coverage": {
                          "hit_at_1": 0.0,
                          "recall_at_4": 0.0,
                          "ndcg_at_10": 0.0,
                          "mrr": 0.0,
                          "empty_rate": 0.0,
                          "four_card_rate": 0.0,
                          "intent_accuracy": 0.0
                        }
                      },
                      "natural": {
                        "hit_at_1": null,
                        "recall_at_4": null,
                        "ndcg_at_10": null,
                        "mrr": null,
                        "empty_rate": null,
                        "four_card_rate": null,
                        "intent_accuracy": null,
                        "counts": {
                          "queries": 1,
                          "observed": 0,
                          "unavailable": 1,
                          "answerable": 1,
                          "no_answer": 0,
                          "answerable_observed": 0
                        },
                        "denominators": {
                          "hit_at_1": 0,
                          "recall_at_4": 0,
                          "ndcg_at_10": 0,
                          "mrr": 0,
                          "empty_rate": 0,
                          "four_card_rate": 0,
                          "intent_accuracy": 0
                        },
                        "coverage": 0.0,
                        "metric_coverage": {
                          "hit_at_1": 0.0,
                          "recall_at_4": 0.0,
                          "ndcg_at_10": 0.0,
                          "mrr": 0.0,
                          "empty_rate": 0.0,
                          "four_card_rate": 0.0,
                          "intent_accuracy": 0.0
                        }
                      }
                    },
                    "definitions": {
                      "recall_at_4": "Binary success@4: any acceptable relevant product in top 4; not set recall.",
                      "relevance": "Explicit acceptable keys take precedence; otherwise exact category membership.",
                      "ndcg_at_10": "Binary gain / log2(rank+1); IDCG from labels or complete category catalogue.",
                      "mrr": "Reciprocal first judged-relevant rank over all strict retrieved candidates.",
                      "deduplication": "First product_key occurrence wins before all rank cutoffs; preserve order.",
                      "retrieval": "After deduplication remove explicit relevant:false cards; compress remaining ranks from 1. Hit@1 uses rank 1; Recall@4 ranks 1-4; nDCG@10 ranks 1-10; MRR all strict ranks. Unflagged cards remain eligible for label judgment; sections are ignored.",
                      "cardinality": "Empty/four-card rates and result counts use all deduplicated displayed cards.",
                      "aggregation": "Macro means; exclude None; overlapping tags do not duplicate aggregate rows.",
                      "no_answer": "Excluded from relevance; included in observed cardinality and intent.",
                      "unavailable": "Missing/None observation is excluded from every metric denominator.",
                      "intent_accuracy": "Exact expected intent match; missing prediction is unavailable.",
                      "percentile95": "Nearest rank: sorted values[ceil(0.95*n)-1]; empty -> None."
                    }
                  }
                },
                "cases": [
                  {
                    "query_id": "id-1",
                    "query": "&lt;b&gt;Я & \"X\"&lt;/b&gt;",
                    "expected_product_keys": "group:synthetic",
                    "intent": "product",
                    "phenomenon": "natural|&lt;b&gt;Я & \"X\"&lt;/b&gt;|&lt;b&gt;Я & \"X\"&lt;/b&gt;",
                    "answerable": true,
                    "systems": {
                      "engine": {
                        "results": [],
                        "understanding": {
                          "intent": "product"
                        }
                      }
                    }
                  }
                ],
                "population": "Synthetic T-1365 only"
              }
            }
          }
        }
      }
    },
    "html": "<!doctype html><html lang='ru'><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Аналитика умного поиска Softline</title><style>body{font:16px/1.55 system-ui,sans-serif;max-width:1150px;margin:auto;padding:24px;color:#172b3a;background:#f7f9fc}h1,h2{color:#123b63}section,article{background:white;padding:20px;margin:24px 0;border:1px solid #d4dfe9;border-radius:8px}table{border-collapse:collapse;width:100%;font-size:14px}td,th{padding:8px;text-align:left;border:1px solid #cdd7e1;vertical-align:top}th{background:#e7eff7}pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:12px}.scroll{overflow:auto}summary{cursor:pointer;font-weight:600}details{margin:12px 0}a{color:#164d81}</style><header><h1>Аналитика умного поиска Softline</h1><p>Популяция: Synthetic test population; not catalogue observations. Продуктов: 1; вариантов: 0.</p><p>Наблюдения каталога, результаты размеченного корпуса и сценарные деньги имеют разные источники и знаменатели.</p></header><nav><a href='#catalog'>1. Каталог</a> · <a href='#queries'>2. Запросы</a> · <a href='#failures'>3. Поломки: до и после</a> · <a href='#recommendations'>4. Рекомендации каталогу</a> · <a href='#financial'>5. Модель эффекта в деньгах</a></nav><main><section id='catalog'><h2>1. Каталог</h2><p>Знаменатели относятся только к проверенному индексу; экстраполяции нет.</p><div class='scroll'><table><thead><tr><th>Тип</th><th>Продукты</th><th>Варианты</th></tr></thead><tbody><tr><td>софт</td><td>1</td><td>0</td></tr></tbody></table></div><div class='scroll'><table><thead><tr><th>Диагностика</th><th>Число</th><th>Знаменатель</th><th>Единица</th><th>Определение</th></tr></thead><tbody><tr><td>large_families</td><td>0</td><td>1</td><td>products</td><td>Products with at least 1000 variant rows</td></tr><tr><td>unknown_price_variants</td><td>0</td><td>0</td><td>variant_rows</td><td>Normalized price is null; includes raw zero and absent prices</td></tr><tr><td>raw_zero_price_variants</td><td>0</td><td>0</td><td>variant_rows</td><td>Explicit raw price equals zero; absent raw price is not zero</td></tr><tr><td>all_unknown_price_products</td><td>0</td><td>1</td><td>products</td><td>Nonempty families with no known positive variant price</td></tr><tr><td>truncated_name_proxy</td><td>0</td><td>0</td><td>variant_rows</td><td>Raw name length exactly 119; proxy, not proven truncation</td></tr><tr><td>duplicate_raw_names</td><td>0</td><td>0</td><td>variant_rows</td><td>Rows participating in exact nonempty raw_name groups of size &gt;= 2; review candidates, not necessarily redundant products</td></tr><tr><td>duplicate_display_names</td><td>0</td><td>1</td><td>products</td><td>Rows participating in exact nonempty name groups of size &gt;= 2; review candidates, not necessarily redundant products</td></tr><tr><td>repeated_skus</td><td>0</td><td>0</td><td>variant_rows</td><td>Rows participating in exact nonempty sku groups of size &gt;= 2; review candidates, not necessarily redundant products</td></tr><tr><td>category_anomalies</td><td>0</td><td>1</td><td>products</td><td>Explicit identity/category or typed-parameter contradictions; rule-based candidates, not exhaustive category validation</td></tr><tr><td>missing_descriptions</td><td>1</td><td>1</td><td>products</td><td>Empty description; no claim about search discoverability</td></tr></tbody></table></div><p>DEPO Race ST918: рабочая станция в исходной ветке «Серверы и опции → Rack-серверы». Членство в этой ветке само по себе не доказывает, что товар — полноценный сервер. Исходное дерево сохранено. Ветка «Портативные компьютеры» также требует проверки по идентичности товара: повербанк не является ноутбуком. Это известные риски классификации; наличие в текущей популяции подтверждают только примеры диагностики ниже.</p><details><summary>Примеры: large_families (не более 10)</summary><pre>[]</pre></details><details><summary>Примеры: unknown_price_variants (не более 10)</summary><pre>[]</pre></details><details><summary>Примеры: raw_zero_price_variants (не более 10)</summary><pre>[]</pre></details><details><summary>Примеры: all_unknown_price_products (не более 10)</summary><pre>[]</pre></details><details><summary>Примеры: truncated_name_proxy (не более 10)</summary><pre>[]</pre></details><details><summary>Примеры: duplicate_raw_names (не более 10)</summary><pre>[]</pre></details><details><summary>Примеры: duplicate_display_names (не более 10)</summary><pre>[]</pre></details><details><summary>Примеры: repeated_skus (не более 10)</summary><pre>[]</pre></details><details><summary>Примеры: category_anomalies (не более 10)</summary><pre>[]</pre></details><details><summary>Примеры: missing_descriptions (не более 10)</summary><pre>[\n  {\n    &quot;product_key&quot;: &quot;group:synthetic&quot;,\n    &quot;name&quot;: &quot;&lt;b&gt;Я &amp; \\&quot;X\\&quot;&lt;/b&gt;&quot;,\n    &quot;category_ids&quot;: [],\n    &quot;category_path&quot;: []\n  }\n]</pre></details><details><summary>Корни и происхождение каталога</summary><pre>{\n  &quot;population&quot;: {\n    &quot;kind&quot;: &quot;synthetic&quot;,\n    &quot;label&quot;: &quot;Synthetic test population; not catalogue observations&quot;,\n    &quot;products&quot;: 1,\n    &quot;variant_rows&quot;: 0,\n    &quot;unique_skus&quot;: 0,\n    &quot;source_metadata&quot;: {},\n    &quot;limitations&quot;: [\n      &quot;Denominators refer only to supplied products; no population extrapolation.&quot;,\n      &quot;No customer frequency, traffic, orders, revenue or search-quality measurements.&quot;,\n      &quot;Examples capped at 10 per diagnostic; raw paths are not semantic classifications.&quot;,\n      &quot;Root counts use retained paths; alternate variant ancestry is not reconstructed.&quot;\n    ]\n  },\n  &quot;counts&quot;: {\n    &quot;products&quot;: 1,\n    &quot;variant_rows&quot;: 0,\n    &quot;unique_skus&quot;: 0,\n    &quot;by_type&quot;: [\n      {\n        &quot;name&quot;: &quot;софт&quot;,\n        &quot;products&quot;: 1,\n        &quot;variant_rows&quot;: 0\n      }\n    ],\n    &quot;by_root&quot;: [\n      {\n        &quot;name&quot;: &quot;(missing)&quot;,\n        &quot;products&quot;: 1,\n        &quot;variant_rows&quot;: 0\n      }\n    ]\n  }\n}</pre></details></section><section id='queries'><h2>2. Запросы</h2><p>Это распределение размеченного корпуса, включая сгенерированные опечатки, а не реальный клиентский трафик. Логов поисков и заказов нет. Теги пересекаются; сумма по явлениям может превышать число запросов. Dev/test и дополнительный challenge показаны отдельно.</p><h3>&lt;b&gt;Я &amp; &quot;X&quot;&lt;/b&gt; / test</h3><div class='scroll'><table><thead><tr><th>Явление в корпусе</th><th>Запросов</th></tr></thead><tbody><tr><td>&lt;b&gt;Я &amp; &quot;X&quot;&lt;/b&gt;</td><td>1</td></tr><tr><td>natural</td><td>1</td></tr></tbody></table></div><div class='scroll'><table><thead><tr><th>Размеченное намерение</th><th>Запросов</th></tr></thead><tbody><tr><td>product</td><td>1</td></tr></tbody></table></div><details><summary>Популяция и полнота перечня случаев</summary><pre>{\n  &quot;population&quot;: &quot;Synthetic T-1365 only&quot;,\n  &quot;case_count&quot;: 1,\n  &quot;metric_query_counts&quot;: {\n    &quot;engine&quot;: {\n      &quot;queries&quot;: 1,\n      &quot;observed&quot;: 1,\n      &quot;unavailable&quot;: 0,\n      &quot;answerable&quot;: 1,\n      &quot;no_answer&quot;: 0,\n      &quot;answerable_observed&quot;: 1\n    },\n    &quot;naive&quot;: {\n      &quot;queries&quot;: 1,\n      &quot;observed&quot;: 0,\n      &quot;unavailable&quot;: 1,\n      &quot;answerable&quot;: 1,\n      &quot;no_answer&quot;: 0,\n      &quot;answerable_observed&quot;: 0\n    },\n    &quot;website&quot;: {\n      &quot;queries&quot;: 1,\n      &quot;observed&quot;: 0,\n      &quot;unavailable&quot;: 1,\n      &quot;answerable&quot;: 1,\n      &quot;no_answer&quot;: 0,\n      &quot;answerable_observed&quot;: 0\n    }\n  }\n}</pre></details><h3>&amp;lt;b&amp;gt;Я &amp; &quot;X&quot;&amp;lt;/b&amp;gt; / test</h3><div class='scroll'><table><thead><tr><th>Явление в корпусе</th><th>Запросов</th></tr></thead><tbody><tr><td>&amp;lt;b&amp;gt;Я &amp; &quot;X&quot;&amp;lt;/b&amp;gt;</td><td>1</td></tr><tr><td>natural</td><td>1</td></tr></tbody></table></div><div class='scroll'><table><thead><tr><th>Размеченное намерение</th><th>Запросов</th></tr></thead><tbody><tr><td>product</td><td>1</td></tr></tbody></table></div><details><summary>Популяция и полнота перечня случаев</summary><pre>{\n  &quot;population&quot;: &quot;Synthetic T-1365 only&quot;,\n  &quot;case_count&quot;: 1,\n  &quot;metric_query_counts&quot;: {\n    &quot;engine&quot;: {\n      &quot;queries&quot;: 1,\n      &quot;observed&quot;: 1,\n      &quot;unavailable&quot;: 0,\n      &quot;answerable&quot;: 1,\n      &quot;no_answer&quot;: 0,\n      &quot;answerable_observed&quot;: 1\n    },\n    &quot;naive&quot;: {\n      &quot;queries&quot;: 1,\n      &quot;observed&quot;: 0,\n      &quot;unavailable&quot;: 1,\n      &quot;answerable&quot;: 1,\n      &quot;no_answer&quot;: 0,\n      &quot;answerable_observed&quot;: 0\n    },\n    &quot;website&quot;: {\n      &quot;queries&quot;: 1,\n      &quot;observed&quot;: 0,\n      &quot;unavailable&quot;: 1,\n      &quot;answerable&quot;: 1,\n      &quot;no_answer&quot;: 0,\n      &quot;answerable_observed&quot;: 0\n    }\n  }\n}</pre></details></section><section id='failures'><h2>3. Поломки: до и после</h2><p>Hit@1 и Recall@4 — попадание любого допустимого продукта. Явные relevant:false карточки дополнения исключены из качества поиска. Пустота и правило четырёх карточек используют все показанные различные продукты. Недоступный сайт исключён из знаменателей; это не нулевая точность сайта.</p><p>Намерение оценивается отдельно от релевантности: правильный первый товар не исключает ошибку намерения. Измеренная ошибка намерения требует наблюдения, размеченного намерения, предсказания и метрики. Отсутствие предсказания остаётся недоступным, а не ошибкой. Покрытие намерения — доля измеренных среди запросов с размеченным намерением; теги могут пересекаться.</p><h3>&lt;b&gt;Я &amp; &quot;X&quot;&lt;/b&gt; / test: до и после</h3><p>Покрытие сайта: наблюдалось 0 из 1 запросов; недоступно 1. Вывод о превосходстве над сайтом требует не менее 100 реальных test-снимков и сравнения на общем покрытии.</p><div class='scroll'><table><thead><tr><th>Система</th><th>Метрика</th><th>Значение</th><th>Знаменатель</th></tr></thead><tbody><tr><td>Наивная подстрока</td><td>hit_at_1</td><td>Недоступно</td><td>0</td></tr><tr><td>Наивная подстрока</td><td>recall_at_4</td><td>Недоступно</td><td>0</td></tr><tr><td>Наивная подстрока</td><td>ndcg_at_10</td><td>Недоступно</td><td>0</td></tr><tr><td>Наивная подстрока</td><td>mrr</td><td>Недоступно</td><td>0</td></tr><tr><td>Наивная подстрока</td><td>empty_rate</td><td>Недоступно</td><td>0</td></tr><tr><td>Наивная подстрока</td><td>four_card_rate</td><td>Недоступно</td><td>0</td></tr><tr><td>Наивная подстрока</td><td>intent_accuracy</td><td>Недоступно</td><td>0</td></tr><tr><td>Сайт: кэш</td><td>hit_at_1</td><td>Недоступно</td><td>0</td></tr><tr><td>Сайт: кэш</td><td>recall_at_4</td><td>Недоступно</td><td>0</td></tr><tr><td>Сайт: кэш</td><td>ndcg_at_10</td><td>Недоступно</td><td>0</td></tr><tr><td>Сайт: кэш</td><td>mrr</td><td>Недоступно</td><td>0</td></tr><tr><td>Сайт: кэш</td><td>empty_rate</td><td>Недоступно</td><td>0</td></tr><tr><td>Сайт: кэш</td><td>four_card_rate</td><td>Недоступно</td><td>0</td></tr><tr><td>Сайт: кэш</td><td>intent_accuracy</td><td>Недоступно</td><td>0</td></tr><tr><td>Наш поиск</td><td>hit_at_1</td><td>0.0000</td><td>1</td></tr><tr><td>Наш поиск</td><td>recall_at_4</td><td>0.0000</td><td>1</td></tr><tr><td>Наш поиск</td><td>ndcg_at_10</td><td>0.0000</td><td>1</td></tr><tr><td>Наш поиск</td><td>mrr</td><td>0.0000</td><td>1</td></tr><tr><td>Наш поиск</td><td>empty_rate</td><td>1.0000</td><td>1</td></tr><tr><td>Наш поиск</td><td>four_card_rate</td><td>0.0000</td><td>1</td></tr><tr><td>Наш поиск</td><td>intent_accuracy</td><td>1.0000</td><td>1</td></tr></tbody></table></div><div class='scroll'><table><thead><tr><th>Явление</th><th>Система</th><th>Hit@1</th><th>Recall@4</th><th>N Hit</th><th>N Recall</th><th>Точность намерения</th><th>Верно / измерено намерений</th><th>Размечено намерений</th><th>Намерение недоступно</th><th>Покрытие намерения</th></tr></thead><tbody><tr><td>&lt;b&gt;Я &amp; &quot;X&quot;&lt;/b&gt;</td><td>Наивная подстрока</td><td>Недоступно</td><td>Недоступно</td><td>0</td><td>0</td><td>Недоступно</td><td>0 / 0</td><td>1</td><td>1</td><td>0.0000</td></tr><tr><td>natural</td><td>Наивная подстрока</td><td>Недоступно</td><td>Недоступно</td><td>0</td><td>0</td><td>Недоступно</td><td>0 / 0</td><td>1</td><td>1</td><td>0.0000</td></tr><tr><td>&lt;b&gt;Я &amp; &quot;X&quot;&lt;/b&gt;</td><td>Сайт: кэш</td><td>Недоступно</td><td>Недоступно</td><td>0</td><td>0</td><td>Недоступно</td><td>0 / 0</td><td>1</td><td>1</td><td>0.0000</td></tr><tr><td>natural</td><td>Сайт: кэш</td><td>Недоступно</td><td>Недоступно</td><td>0</td><td>0</td><td>Недоступно</td><td>0 / 0</td><td>1</td><td>1</td><td>0.0000</td></tr><tr><td>&lt;b&gt;Я &amp; &quot;X&quot;&lt;/b&gt;</td><td>Наш поиск</td><td>0.0000</td><td>0.0000</td><td>1</td><td>1</td><td>1.0000</td><td>1 / 1</td><td>1</td><td>0</td><td>1.0000</td></tr><tr><td>natural</td><td>Наш поиск</td><td>0.0000</td><td>0.0000</td><td>1</td><td>1</td><td>1.0000</td><td>1 / 1</td><td>1</td><td>0</td><td>1.0000</td></tr></tbody></table></div><div class='scroll'><table><thead><tr><th>Порог движка</th><th>Измерено</th><th>Цель</th><th>Итог</th></tr></thead><tbody></tbody></table></div><details><summary>Покрытие сайта, сравнения и пороги</summary><pre>{\n  &quot;website_evidence&quot;: null,\n  &quot;comparisons&quot;: null,\n  &quot;thresholds&quot;: null\n}</pre></details><h3>&amp;lt;b&amp;gt;Я &amp; &quot;X&quot;&amp;lt;/b&amp;gt; / test: до и после</h3><p>Покрытие сайта: наблюдалось 0 из 1 запросов; недоступно 1. Вывод о превосходстве над сайтом требует не менее 100 реальных test-снимков и сравнения на общем покрытии.</p><div class='scroll'><table><thead><tr><th>Система</th><th>Метрика</th><th>Значение</th><th>Знаменатель</th></tr></thead><tbody><tr><td>Наивная подстрока</td><td>hit_at_1</td><td>Недоступно</td><td>0</td></tr><tr><td>Наивная подстрока</td><td>recall_at_4</td><td>Недоступно</td><td>0</td></tr><tr><td>Наивная подстрока</td><td>ndcg_at_10</td><td>Недоступно</td><td>0</td></tr><tr><td>Наивная подстрока</td><td>mrr</td><td>Недоступно</td><td>0</td></tr><tr><td>Наивная подстрока</td><td>empty_rate</td><td>Недоступно</td><td>0</td></tr><tr><td>Наивная подстрока</td><td>four_card_rate</td><td>Недоступно</td><td>0</td></tr><tr><td>Наивная подстрока</td><td>intent_accuracy</td><td>Недоступно</td><td>0</td></tr><tr><td>Сайт: кэш</td><td>hit_at_1</td><td>Недоступно</td><td>0</td></tr><tr><td>Сайт: кэш</td><td>recall_at_4</td><td>Недоступно</td><td>0</td></tr><tr><td>Сайт: кэш</td><td>ndcg_at_10</td><td>Недоступно</td><td>0</td></tr><tr><td>Сайт: кэш</td><td>mrr</td><td>Недоступно</td><td>0</td></tr><tr><td>Сайт: кэш</td><td>empty_rate</td><td>Недоступно</td><td>0</td></tr><tr><td>Сайт: кэш</td><td>four_card_rate</td><td>Недоступно</td><td>0</td></tr><tr><td>Сайт: кэш</td><td>intent_accuracy</td><td>Недоступно</td><td>0</td></tr><tr><td>Наш поиск</td><td>hit_at_1</td><td>0.0000</td><td>1</td></tr><tr><td>Наш поиск</td><td>recall_at_4</td><td>0.0000</td><td>1</td></tr><tr><td>Наш поиск</td><td>ndcg_at_10</td><td>0.0000</td><td>1</td></tr><tr><td>Наш поиск</td><td>mrr</td><td>0.0000</td><td>1</td></tr><tr><td>Наш поиск</td><td>empty_rate</td><td>1.0000</td><td>1</td></tr><tr><td>Наш поиск</td><td>four_card_rate</td><td>0.0000</td><td>1</td></tr><tr><td>Наш поиск</td><td>intent_accuracy</td><td>1.0000</td><td>1</td></tr></tbody></table></div><div class='scroll'><table><thead><tr><th>Явление</th><th>Система</th><th>Hit@1</th><th>Recall@4</th><th>N Hit</th><th>N Recall</th><th>Точность намерения</th><th>Верно / измерено намерений</th><th>Размечено намерений</th><th>Намерение недоступно</th><th>Покрытие намерения</th></tr></thead><tbody><tr><td>&amp;lt;b&amp;gt;Я &amp; &quot;X&quot;&amp;lt;/b&amp;gt;</td><td>Наивная подстрока</td><td>Недоступно</td><td>Недоступно</td><td>0</td><td>0</td><td>Недоступно</td><td>0 / 0</td><td>1</td><td>1</td><td>0.0000</td></tr><tr><td>natural</td><td>Наивная подстрока</td><td>Недоступно</td><td>Недоступно</td><td>0</td><td>0</td><td>Недоступно</td><td>0 / 0</td><td>1</td><td>1</td><td>0.0000</td></tr><tr><td>&amp;lt;b&amp;gt;Я &amp; &quot;X&quot;&amp;lt;/b&amp;gt;</td><td>Сайт: кэш</td><td>Недоступно</td><td>Недоступно</td><td>0</td><td>0</td><td>Недоступно</td><td>0 / 0</td><td>1</td><td>1</td><td>0.0000</td></tr><tr><td>natural</td><td>Сайт: кэш</td><td>Недоступно</td><td>Недоступно</td><td>0</td><td>0</td><td>Недоступно</td><td>0 / 0</td><td>1</td><td>1</td><td>0.0000</td></tr><tr><td>&amp;lt;b&amp;gt;Я &amp; &quot;X&quot;&amp;lt;/b&amp;gt;</td><td>Наш поиск</td><td>0.0000</td><td>0.0000</td><td>1</td><td>1</td><td>1.0000</td><td>1 / 1</td><td>1</td><td>0</td><td>1.0000</td></tr><tr><td>natural</td><td>Наш поиск</td><td>0.0000</td><td>0.0000</td><td>1</td><td>1</td><td>1.0000</td><td>1 / 1</td><td>1</td><td>0</td><td>1.0000</td></tr></tbody></table></div><div class='scroll'><table><thead><tr><th>Порог движка</th><th>Измерено</th><th>Цель</th><th>Итог</th></tr></thead><tbody></tbody></table></div><details><summary>Покрытие сайта, сравнения и пороги</summary><pre>{\n  &quot;website_evidence&quot;: null,\n  &quot;comparisons&quot;: null,\n  &quot;thresholds&quot;: null\n}</pre></details><h3>Измеренные разборы провалов: 2</h3><p>Недостаточно данных: требуется минимум 10 фактически измеренных провалов.</p><article class='failure'><h4>&lt;b&gt;Я &amp; &quot;X&quot;&lt;/b&gt;</h4><p>&lt;b&gt;Я &amp; &quot;X&quot;&lt;/b&gt; / test; id-0. Размеченное явление: natural|&lt;b&gt;Я &amp; &quot;X&quot;&lt;/b&gt;|&lt;b&gt;Я &amp; &quot;X&quot;&lt;/b&gt;. Ниже наблюдаемые ранги и метрики; тег описывает запрос, но сам по себе не доказывает причинность провала.</p><p>Размеченная цель: group:synthetic.</p><div class='scroll'><table><thead><tr><th>Система</th><th>Ожидаемое намерение</th><th>Предсказанное намерение</th><th>Итог намерения</th></tr></thead><tbody><tr><td>Наивная подстрока</td><td>product</td><td>Недоступно</td><td>Недоступно</td></tr><tr><td>Сайт: кэш</td><td>product</td><td>Недоступно</td><td>Недоступно</td></tr><tr><td>Наш поиск</td><td>product</td><td>product</td><td>Намерение верно</td></tr></tbody></table></div><div class='scroll'><table><thead><tr><th>Система</th><th>Hit@1</th><th>Recall@4</th><th>Карточек</th><th>Наблюдение</th></tr></thead><tbody><tr><td>Наивная подстрока</td><td>Недоступно</td><td>Недоступно</td><td>None</td><td>недоступно</td></tr><tr><td>Сайт: кэш</td><td>Недоступно</td><td>Недоступно</td><td>None</td><td>недоступно</td></tr><tr><td>Наш поиск</td><td>0.0000</td><td>0.0000</td><td>0</td><td>измерено</td></tr></tbody></table></div><p>Наивная подстрока: Сравнение недоступно: фактической выдачи нет.</p><p>Сайт: кэш: Сравнение недоступно: фактической выдачи нет.</p><p>Наш поиск: Цель отсутствует в первых четырёх кандидатах без явных дополнений.</p><div class='scroll'><table><thead><tr><th>Система</th><th>Позиция показа</th><th>Товар</th><th>Ключ</th><th>Дополнение</th></tr></thead><tbody></tbody></table></div><details><summary>Ожидание, фактические товары и объяснения</summary><pre>{\n  &quot;query_id&quot;: &quot;id-0&quot;,\n  &quot;query&quot;: &quot;&lt;b&gt;Я &amp; \\&quot;X\\&quot;&lt;/b&gt;&quot;,\n  &quot;expected_product_keys&quot;: &quot;group:synthetic&quot;,\n  &quot;intent&quot;: &quot;product&quot;,\n  &quot;phenomenon&quot;: &quot;natural|&lt;b&gt;Я &amp; \\&quot;X\\&quot;&lt;/b&gt;|&lt;b&gt;Я &amp; \\&quot;X\\&quot;&lt;/b&gt;&quot;,\n  &quot;answerable&quot;: true,\n  &quot;systems&quot;: {\n    &quot;engine&quot;: {\n      &quot;results&quot;: [],\n      &quot;understanding&quot;: {\n        &quot;intent&quot;: &quot;product&quot;\n      }\n    }\n  }\n}</pre></details></article><article class='failure'><h4>&amp;lt;b&amp;gt;Я &amp; &quot;X&quot;&amp;lt;/b&amp;gt;</h4><p>&amp;lt;b&amp;gt;Я &amp; &quot;X&quot;&amp;lt;/b&amp;gt; / test; id-1. Размеченное явление: natural|&amp;lt;b&amp;gt;Я &amp; &quot;X&quot;&amp;lt;/b&amp;gt;|&amp;lt;b&amp;gt;Я &amp; &quot;X&quot;&amp;lt;/b&amp;gt;. Ниже наблюдаемые ранги и метрики; тег описывает запрос, но сам по себе не доказывает причинность провала.</p><p>Размеченная цель: group:synthetic.</p><div class='scroll'><table><thead><tr><th>Система</th><th>Ожидаемое намерение</th><th>Предсказанное намерение</th><th>Итог намерения</th></tr></thead><tbody><tr><td>Наивная подстрока</td><td>product</td><td>Недоступно</td><td>Недоступно</td></tr><tr><td>Сайт: кэш</td><td>product</td><td>Недоступно</td><td>Недоступно</td></tr><tr><td>Наш поиск</td><td>product</td><td>product</td><td>Намерение верно</td></tr></tbody></table></div><div class='scroll'><table><thead><tr><th>Система</th><th>Hit@1</th><th>Recall@4</th><th>Карточек</th><th>Наблюдение</th></tr></thead><tbody><tr><td>Наивная подстрока</td><td>Недоступно</td><td>Недоступно</td><td>None</td><td>недоступно</td></tr><tr><td>Сайт: кэш</td><td>Недоступно</td><td>Недоступно</td><td>None</td><td>недоступно</td></tr><tr><td>Наш поиск</td><td>0.0000</td><td>0.0000</td><td>0</td><td>измерено</td></tr></tbody></table></div><p>Наивная подстрока: Сравнение недоступно: фактической выдачи нет.</p><p>Сайт: кэш: Сравнение недоступно: фактической выдачи нет.</p><p>Наш поиск: Цель отсутствует в первых четырёх кандидатах без явных дополнений.</p><div class='scroll'><table><thead><tr><th>Система</th><th>Позиция показа</th><th>Товар</th><th>Ключ</th><th>Дополнение</th></tr></thead><tbody></tbody></table></div><details><summary>Ожидание, фактические товары и объяснения</summary><pre>{\n  &quot;query_id&quot;: &quot;id-1&quot;,\n  &quot;query&quot;: &quot;&amp;lt;b&amp;gt;Я &amp; \\&quot;X\\&quot;&amp;lt;/b&amp;gt;&quot;,\n  &quot;expected_product_keys&quot;: &quot;group:synthetic&quot;,\n  &quot;intent&quot;: &quot;product&quot;,\n  &quot;phenomenon&quot;: &quot;natural|&amp;lt;b&amp;gt;Я &amp; \\&quot;X\\&quot;&amp;lt;/b&amp;gt;|&amp;lt;b&amp;gt;Я &amp; \\&quot;X\\&quot;&amp;lt;/b&amp;gt;&quot;,\n  &quot;answerable&quot;: true,\n  &quot;systems&quot;: {\n    &quot;engine&quot;: {\n      &quot;results&quot;: [],\n      &quot;understanding&quot;: {\n        &quot;intent&quot;: &quot;product&quot;\n      }\n    }\n  }\n}</pre></details></article><details><summary>Происхождение метрик и ограничения</summary><pre>{}</pre></details><details><summary>Задержки: движок и HTTP отдельно</summary><pre>null</pre></details><details><summary>Команда измерения и контрольная сумма качества</summary><pre>{\n  &quot;command&quot;: null,\n  &quot;quality_sha256&quot;: null\n}</pre></details></section><section id='recommendations'><h2>4. Рекомендации каталогу</h2><div class='scroll'><table><thead><tr><th>Основание</th><th>Действие</th><th>Число / знаменатель</th></tr></thead><tbody><tr><td>missing_descriptions</td><td>Add sourced purpose and feature descriptions for these products.</td><td>1 / 1 products</td></tr></tbody></table></div><p>Для провалов жаргона и переименований проверить алиасы с источниками; для провалов категорий — назначение и исходную ветку; для неясных назначений добавить проверенные описания. Теги провалов — кандидаты для проверки, а не доказательство отсутствия конкретного алиаса.</p><h3>Находимость по естественным запросам</h3><p>Проверяется только top-4 на natural-запросах с единственным явным ключом. Категорийные и искусственно испорченные запросы не доказывают ненахождение продукта. Отсутствие успеха на проверенных запросах не означает невозможность найти товар любым естественным запросом. Непроверенные продукты остаются неизмеренными.</p><details><summary>&lt;b&gt;Я &amp; &quot;X&quot;&lt;/b&gt;/test: без успеха на проверенных natural-запросах</summary><pre>{\n  &quot;group:synthetic&quot;: [\n    [\n      &quot;&lt;b&gt;Я &amp; \\&quot;X\\&quot;&lt;/b&gt;&quot;,\n      0.0\n    ]\n  ]\n}</pre></details><details><summary>&amp;lt;b&amp;gt;Я &amp; &quot;X&quot;&amp;lt;/b&amp;gt;/test: без успеха на проверенных natural-запросах</summary><pre>{\n  &quot;group:synthetic&quot;: [\n    [\n      &quot;&amp;lt;b&amp;gt;Я &amp; \\&quot;X\\&quot;&amp;lt;/b&amp;gt;&quot;,\n      0.0\n    ]\n  ]\n}</pre></details><div class='scroll'><table><thead><tr><th>Набор</th><th>Сплит</th><th>Проверено продуктов</th><th>Без успеха top-4</th><th>Не проверено</th><th>Цели вне индекса</th></tr></thead><tbody><tr><td>&lt;b&gt;Я &amp; &quot;X&quot;&lt;/b&gt;</td><td>test</td><td>1</td><td>1</td><td>0</td><td>0</td></tr><tr><td>&amp;lt;b&amp;gt;Я &amp; &quot;X&quot;&amp;lt;/b&amp;gt;</td><td>test</td><td>1</td><td>1</td><td>0</td><td>0</td></tr></tbody></table></div><details><summary>Не измерено каталоговым аудитом</summary><pre>{\n  &quot;orphan_categories&quot;: &quot;not_measured: products.json has no complete category tree; missing paths do not prove orphan categories&quot;,\n  &quot;missing_aliases&quot;: &quot;not_measured: requires sourced knowledge and query evaluation&quot;,\n  &quot;undiscoverable_products&quot;: &quot;not_measured: requires natural-query evaluation&quot;\n}</pre></details></section><section id='financial'><h2>5. Модель эффекта в деньгах</h2><p>Сценарная модель, не измерение и не обещание роста выручки. Среднее положительных непротиворечивых цен уникальных SKU — прокси корзины, не фактический средний чек. Нулевые и неизвестные цены исключены; каждый SKU учитывается один раз во всех продуктах. SKU с противоречивой ценой или валютой исключены. RUB и RUR считаются обозначениями рубля, конвертации валют нет; восстановление и конверсия являются допущениями.</p><div class='scroll'><table><thead><tr><th>Допущение / показатель</th><th>Значение</th></tr></thead><tbody><tr><td>Поисков в день (SPEC)</td><td>500.0</td></tr><tr><td>Доля неудачных (SPEC)</td><td>40%</td></tr><tr><td>Конверсия восстановленных (SPEC)</td><td>5% … 10%</td></tr><tr><td>Горизонт, дней</td><td>30</td></tr><tr><td>Исходных строк вариантов</td><td>0</td></tr><tr><td>Повторных строк SKU (сверх первой)</td><td>0</td></tr><tr><td>Уникальных SKU (знаменатель)</td><td>0</td></tr><tr><td>SKU с положительной непротиворечивой ценой</td><td>0</td></tr><tr><td>SKU только с неизвестной/нулевой ценой</td><td>0</td></tr><tr><td>SKU исключено из-за конфликтов</td><td>0</td></tr><tr><td>Средняя цена / прокси корзины, RUB</td><td>None</td></tr><tr><td>Медианная цена, RUB</td><td>None</td></tr><tr><td>Неудачных запросов в день (модель)</td><td>200.0</td></tr></tbody></table></div><div class='scroll'><table><thead><tr><th>Допущение восстановления</th><th>Восстановлено/день</th><th>Заказы/день</th><th>Заказы/период</th><th>Выручка RUB/день</th><th>Выручка RUB/период</th></tr></thead><tbody><tr><td>10%</td><td>20.0</td><td>1.00 … 2.00</td><td>30.00 … 60.00</td><td>Недоступно</td><td>Недоступно</td></tr><tr><td>25%</td><td>50.0</td><td>2.50 … 5.00</td><td>75.00 … 150.00</td><td>Недоступно</td><td>Недоступно</td></tr><tr><td>50%</td><td>100.0</td><td>5.00 … 10.00</td><td>150.00 … 300.00</td><td>Недоступно</td><td>Недоступно</td></tr></tbody></table></div><details><summary>Формулы, источники допущений и ограничения</summary><pre>{\n  &quot;kind&quot;: &quot;financial_scenario_model&quot;,\n  &quot;assumptions&quot;: {\n    &quot;searches_per_day&quot;: 500.0,\n    &quot;failure_rate&quot;: 0.4,\n    &quot;conversion_range&quot;: [\n      0.05,\n      0.1\n    ],\n    &quot;recovery_rates&quot;: [\n      0.1,\n      0.25,\n      0.5\n    ],\n    &quot;days&quot;: 30,\n    &quot;sources&quot;: {\n      &quot;searches_per_day&quot;: &quot;SPEC §0 / F6 defaults; caller-configurable assumption&quot;,\n      &quot;failure_rate&quot;: &quot;SPEC §0 / F6 default; caller-configurable assumption&quot;,\n      &quot;conversion_range&quot;: &quot;SPEC §0 / F6 defaults; assumed for recovered searches&quot;,\n      &quot;recovery_rates&quot;: &quot;Scenario assumptions; not observed recovery rates&quot;,\n      &quot;days&quot;: &quot;Caller-configurable modeling horizon&quot;,\n      &quot;basket_proxy&quot;: &quot;Arithmetic mean of positive nonconflicting catalogue SKU prices, once per SKU&quot;\n    },\n    &quot;basket_proxy&quot;: &quot;mean_positive_catalog_variant_price&quot;,\n    &quot;recovery_is_assumed&quot;: true,\n    &quot;measured_order_data_available&quot;: false,\n    &quot;causal_uplift_claimed&quot;: false,\n    &quot;price_unit&quot;: &quot;RUB&quot;,\n    &quot;formulas&quot;: {\n      &quot;daily_failed_queries&quot;: &quot;searches_per_day * failure_rate&quot;,\n      &quot;daily_recovered_queries&quot;: &quot;daily_failed_queries * recovery_rate&quot;,\n      &quot;daily_modeled_incremental_orders&quot;: &quot;daily_recovered_queries * conversion_range&quot;,\n      &quot;daily_modeled_incremental_revenue&quot;: &quot;daily_modeled_incremental_orders * basket_proxy&quot;,\n      &quot;period&quot;: &quot;daily * days&quot;\n    }\n  },\n  &quot;prices&quot;: {\n    &quot;total_count&quot;: 0,\n    &quot;known_count&quot;: 0,\n    &quot;excluded_unknown_count&quot;: 0,\n    &quot;mean&quot;: null,\n    &quot;median&quot;: null,\n    &quot;basket_proxy&quot;: null,\n    &quot;unavailable_reason&quot;: &quot;No positive known variant prices; basket proxy unavailable&quot;,\n    &quot;excluded_conflict_count&quot;: 0\n  },\n  &quot;daily_failed_queries&quot;: 200.0,\n  &quot;scenarios&quot;: [\n    {\n      &quot;recovery_rate&quot;: 0.1,\n      &quot;daily_recovered_queries&quot;: 20.0,\n      &quot;modeled_incremental_orders&quot;: {\n        &quot;daily&quot;: {\n          &quot;low&quot;: 1.0,\n          &quot;high&quot;: 2.0\n        },\n        &quot;period&quot;: {\n          &quot;low&quot;: 30.0,\n          &quot;high&quot;: 60.0\n        }\n      },\n      &quot;modeled_incremental_revenue&quot;: {\n        &quot;daily&quot;: null,\n        &quot;period&quot;: null\n      },\n      &quot;unavailable_reason&quot;: &quot;No positive known variant prices; basket proxy unavailable&quot;\n    },\n    {\n      &quot;recovery_rate&quot;: 0.25,\n      &quot;daily_recovered_queries&quot;: 50.0,\n      &quot;modeled_incremental_orders&quot;: {\n        &quot;daily&quot;: {\n          &quot;low&quot;: 2.5,\n          &quot;high&quot;: 5.0\n        },\n        &quot;period&quot;: {\n          &quot;low&quot;: 75.0,\n          &quot;high&quot;: 150.0\n        }\n      },\n      &quot;modeled_incremental_revenue&quot;: {\n        &quot;daily&quot;: null,\n        &quot;period&quot;: null\n      },\n      &quot;unavailable_reason&quot;: &quot;No positive known variant prices; basket proxy unavailable&quot;\n    },\n    {\n      &quot;recovery_rate&quot;: 0.5,\n      &quot;daily_recovered_queries&quot;: 100.0,\n      &quot;modeled_incremental_orders&quot;: {\n        &quot;daily&quot;: {\n          &quot;low&quot;: 5.0,\n          &quot;high&quot;: 10.0\n        },\n        &quot;period&quot;: {\n          &quot;low&quot;: 150.0,\n          &quot;high&quot;: 300.0\n        }\n      },\n      &quot;modeled_incremental_revenue&quot;: {\n        &quot;daily&quot;: null,\n        &quot;period&quot;: null\n      },\n      &quot;unavailable_reason&quot;: &quot;No positive known variant prices; basket proxy unavailable&quot;\n    }\n  ],\n  &quot;limitations&quot;: [\n    &quot;Scenario model, not a measurement or causal revenue uplift claim.&quot;,\n    &quot;Catalogue basket proxy is not measured average order value; unknown prices excluded&quot;,\n    &quot;No order or traffic logs used; conversion and recovery are assumptions.&quot;,\n    &quot;Known catalogue prices may not represent actual baskets or license quantities.&quot;,\n    &quot;Revenue is gross modeled value, not profit; costs, taxes and repeats unmodeled.&quot;,\n    &quot;Repeated SKU rows do not add weight; contradictory known price/currency evidence excludes that SKU. Raw catalogue rows are preserved.&quot;\n  ],\n  &quot;catalogue_price_population&quot;: {\n    &quot;identity&quot;: &quot;exact SKU across all catalogue products&quot;,\n    &quot;raw_row_count&quot;: 0,\n    &quot;raw_known_row_count&quot;: 0,\n    &quot;raw_unknown_row_count&quot;: 0,\n    &quot;unique_sku_count&quot;: 0,\n    &quot;duplicate_row_count&quot;: 0,\n    &quot;known_sku_count&quot;: 0,\n    &quot;unknown_sku_count&quot;: 0,\n    &quot;excluded_conflict_count&quot;: 0,\n    &quot;conflicts&quot;: [],\n    &quot;observed_known_currencies&quot;: [],\n    &quot;currency_policy&quot;: &quot;RUB and RUR are aliases; no FX; conflicting SKUs excluded&quot;,\n    &quot;unknown_policy&quot;: &quot;Missing/zero rows stay unknown; known evidence is counted once&quot;,\n    &quot;denominator&quot;: &quot;unique_sku_count = known + unknown + excluded conflicts&quot;\n  }\n}</pre></details></section></main></html>"
  },
  "query_same_id_True": {
    "input": {
      "schema_version": 1,
      "quality": {
        "datasets": {
          "<b>Я & \"X\"</b>": {
            "splits": {
              "test": {
                "systems": {
                  "engine": {
                    "per_query": {
                      "reused-local-id": {
                        "query_id": "reused-local-id",
                        "answerable": true,
                        "observed": true,
                        "expected_intent": "product",
                        "phenomena": [
                          "natural",
                          "<b>Я & \"X\"</b>"
                        ],
                        "relevance_status": "available",
                        "target": "product_keys",
                        "relevant_set_size": 1,
                        "result_count": 0,
                        "raw_result_count": 0,
                        "duplicate_count": 0,
                        "hit_at_1": 0.0,
                        "recall_at_4": 0.0,
                        "ndcg_at_10": 0.0,
                        "mrr": 0.0,
                        "empty_rate": 1.0,
                        "four_card_rate": 0.0,
                        "intent_accuracy": 1.0
                      }
                    },
                    "aggregate": {
                      "hit_at_1": 0.0,
                      "recall_at_4": 0.0,
                      "ndcg_at_10": 0.0,
                      "mrr": 0.0,
                      "empty_rate": 1.0,
                      "four_card_rate": 0.0,
                      "intent_accuracy": 1.0,
                      "counts": {
                        "queries": 1,
                        "observed": 1,
                        "unavailable": 0,
                        "answerable": 1,
                        "no_answer": 0,
                        "answerable_observed": 1
                      },
                      "denominators": {
                        "hit_at_1": 1,
                        "recall_at_4": 1,
                        "ndcg_at_10": 1,
                        "mrr": 1,
                        "empty_rate": 1,
                        "four_card_rate": 1,
                        "intent_accuracy": 1
                      },
                      "coverage": 1.0,
                      "metric_coverage": {
                        "hit_at_1": 1.0,
                        "recall_at_4": 1.0,
                        "ndcg_at_10": 1.0,
                        "mrr": 1.0,
                        "empty_rate": 1.0,
                        "four_card_rate": 1.0,
                        "intent_accuracy": 1.0
                      }
                    },
                    "per_phenomenon": {
                      "<b>Я & \"X\"</b>": {
                        "hit_at_1": 0.0,
                        "recall_at_4": 0.0,
                        "ndcg_at_10": 0.0,
                        "mrr": 0.0,
                        "empty_rate": 1.0,
                        "four_card_rate": 0.0,
                        "intent_accuracy": 1.0,
                        "counts": {
                          "queries": 1,
                          "observed": 1,
                          "unavailable": 0,
                          "answerable": 1,
                          "no_answer": 0,
                          "answerable_observed": 1
                        },
                        "denominators": {
                          "hit_at_1": 1,
                          "recall_at_4": 1,
                          "ndcg_at_10": 1,
                          "mrr": 1,
                          "empty_rate": 1,
                          "four_card_rate": 1,
                          "intent_accuracy": 1
                        },
                        "coverage": 1.0,
                        "metric_coverage": {
                          "hit_at_1": 1.0,
                          "recall_at_4": 1.0,
                          "ndcg_at_10": 1.0,
                          "mrr": 1.0,
                          "empty_rate": 1.0,
                          "four_card_rate": 1.0,
                          "intent_accuracy": 1.0
                        }
                      },
                      "natural": {
                        "hit_at_1": 0.0,
                        "recall_at_4": 0.0,
                        "ndcg_at_10": 0.0,
                        "mrr": 0.0,
                        "empty_rate": 1.0,
                        "four_card_rate": 0.0,
                        "intent_accuracy": 1.0,
                        "counts": {
                          "queries": 1,
                          "observed": 1,
                          "unavailable": 0,
                          "answerable": 1,
                          "no_answer": 0,
                          "answerable_observed": 1
                        },
                        "denominators": {
                          "hit_at_1": 1,
                          "recall_at_4": 1,
                          "ndcg_at_10": 1,
                          "mrr": 1,
                          "empty_rate": 1,
                          "four_card_rate": 1,
                          "intent_accuracy": 1
                        },
                        "coverage": 1.0,
                        "metric_coverage": {
                          "hit_at_1": 1.0,
                          "recall_at_4": 1.0,
                          "ndcg_at_10": 1.0,
                          "mrr": 1.0,
                          "empty_rate": 1.0,
                          "four_card_rate": 1.0,
                          "intent_accuracy": 1.0
                        }
                      }
                    },
                    "definitions": {
                      "recall_at_4": "Binary success@4: any acceptable relevant product in top 4; not set recall.",
                      "relevance": "Explicit acceptable keys take precedence; otherwise exact category membership.",
                      "ndcg_at_10": "Binary gain / log2(rank+1); IDCG from labels or complete category catalogue.",
                      "mrr": "Reciprocal first judged-relevant rank over all strict retrieved candidates.",
                      "deduplication": "First product_key occurrence wins before all rank cutoffs; preserve order.",
                      "retrieval": "After deduplication remove explicit relevant:false cards; compress remaining ranks from 1. Hit@1 uses rank 1; Recall@4 ranks 1-4; nDCG@10 ranks 1-10; MRR all strict ranks. Unflagged cards remain eligible for label judgment; sections are ignored.",
                      "cardinality": "Empty/four-card rates and result counts use all deduplicated displayed cards.",
                      "aggregation": "Macro means; exclude None; overlapping tags do not duplicate aggregate rows.",
                      "no_answer": "Excluded from relevance; included in observed cardinality and intent.",
                      "unavailable": "Missing/None observation is excluded from every metric denominator.",
                      "intent_accuracy": "Exact expected intent match; missing prediction is unavailable.",
                      "percentile95": "Nearest rank: sorted values[ceil(0.95*n)-1]; empty -> None."
                    }
                  },
                  "naive": {
                    "per_query": {
                      "reused-local-id": {
                        "query_id": "reused-local-id",
                        "answerable": true,
                        "observed": false,
                        "expected_intent": "product",
                        "phenomena": [
                          "natural",
                          "<b>Я & \"X\"</b>"
                        ],
                        "relevance_status": "unavailable",
                        "target": null,
                        "relevant_set_size": null,
                        "result_count": null,
                        "raw_result_count": null,
                        "duplicate_count": null,
                        "hit_at_1": null,
                        "recall_at_4": null,
                        "ndcg_at_10": null,
                        "mrr": null,
                        "empty_rate": null,
                        "four_card_rate": null,
                        "intent_accuracy": null
                      }
                    },
                    "aggregate": {
                      "hit_at_1": null,
                      "recall_at_4": null,
                      "ndcg_at_10": null,
                      "mrr": null,
                      "empty_rate": null,
                      "four_card_rate": null,
                      "intent_accuracy": null,
                      "counts": {
                        "queries": 1,
                        "observed": 0,
                        "unavailable": 1,
                        "answerable": 1,
                        "no_answer": 0,
                        "answerable_observed": 0
                      },
                      "denominators": {
                        "hit_at_1": 0,
                        "recall_at_4": 0,
                        "ndcg_at_10": 0,
                        "mrr": 0,
                        "empty_rate": 0,
                        "four_card_rate": 0,
                        "intent_accuracy": 0
                      },
                      "coverage": 0.0,
                      "metric_coverage": {
                        "hit_at_1": 0.0,
                        "recall_at_4": 0.0,
                        "ndcg_at_10": 0.0,
                        "mrr": 0.0,
                        "empty_rate": 0.0,
                        "four_card_rate": 0.0,
                        "intent_accuracy": 0.0
                      }
                    },
                    "per_phenomenon": {
                      "<b>Я & \"X\"</b>": {
                        "hit_at_1": null,
                        "recall_at_4": null,
                        "ndcg_at_10": null,
                        "mrr": null,
                        "empty_rate": null,
                        "four_card_rate": null,
                        "intent_accuracy": null,
                        "counts": {
                          "queries": 1,
                          "observed": 0,
                          "unavailable": 1,
                          "answerable": 1,
                          "no_answer": 0,
                          "answerable_observed": 0
                        },
                        "denominators": {
                          "hit_at_1": 0,
                          "recall_at_4": 0,
                          "ndcg_at_10": 0,
                          "mrr": 0,
                          "empty_rate": 0,
                          "four_card_rate": 0,
                          "intent_accuracy": 0
                        },
                        "coverage": 0.0,
                        "metric_coverage": {
                          "hit_at_1": 0.0,
                          "recall_at_4": 0.0,
                          "ndcg_at_10": 0.0,
                          "mrr": 0.0,
                          "empty_rate": 0.0,
                          "four_card_rate": 0.0,
                          "intent_accuracy": 0.0
                        }
                      },
                      "natural": {
                        "hit_at_1": null,
                        "recall_at_4": null,
                        "ndcg_at_10": null,
                        "mrr": null,
                        "empty_rate": null,
                        "four_card_rate": null,
                        "intent_accuracy": null,
                        "counts": {
                          "queries": 1,
                          "observed": 0,
                          "unavailable": 1,
                          "answerable": 1,
                          "no_answer": 0,
                          "answerable_observed": 0
                        },
                        "denominators": {
                          "hit_at_1": 0,
                          "recall_at_4": 0,
                          "ndcg_at_10": 0,
                          "mrr": 0,
                          "empty_rate": 0,
                          "four_card_rate": 0,
                          "intent_accuracy": 0
                        },
                        "coverage": 0.0,
                        "metric_coverage": {
                          "hit_at_1": 0.0,
                          "recall_at_4": 0.0,
                          "ndcg_at_10": 0.0,
                          "mrr": 0.0,
                          "empty_rate": 0.0,
                          "four_card_rate": 0.0,
                          "intent_accuracy": 0.0
                        }
                      }
                    },
                    "definitions": {
                      "recall_at_4": "Binary success@4: any acceptable relevant product in top 4; not set recall.",
                      "relevance": "Explicit acceptable keys take precedence; otherwise exact category membership.",
                      "ndcg_at_10": "Binary gain / log2(rank+1); IDCG from labels or complete category catalogue.",
                      "mrr": "Reciprocal first judged-relevant rank over all strict retrieved candidates.",
                      "deduplication": "First product_key occurrence wins before all rank cutoffs; preserve order.",
                      "retrieval": "After deduplication remove explicit relevant:false cards; compress remaining ranks from 1. Hit@1 uses rank 1; Recall@4 ranks 1-4; nDCG@10 ranks 1-10; MRR all strict ranks. Unflagged cards remain eligible for label judgment; sections are ignored.",
                      "cardinality": "Empty/four-card rates and result counts use all deduplicated displayed cards.",
                      "aggregation": "Macro means; exclude None; overlapping tags do not duplicate aggregate rows.",
                      "no_answer": "Excluded from relevance; included in observed cardinality and intent.",
                      "unavailable": "Missing/None observation is excluded from every metric denominator.",
                      "intent_accuracy": "Exact expected intent match; missing prediction is unavailable.",
                      "percentile95": "Nearest rank: sorted values[ceil(0.95*n)-1]; empty -> None."
                    }
                  },
                  "website": {
                    "per_query": {
                      "reused-local-id": {
                        "query_id": "reused-local-id",
                        "answerable": true,
                        "observed": false,
                        "expected_intent": "product",
                        "phenomena": [
                          "natural",
                          "<b>Я & \"X\"</b>"
                        ],
                        "relevance_status": "unavailable",
                        "target": null,
                        "relevant_set_size": null,
                        "result_count": null,
                        "raw_result_count": null,
                        "duplicate_count": null,
                        "hit_at_1": null,
                        "recall_at_4": null,
                        "ndcg_at_10": null,
                        "mrr": null,
                        "empty_rate": null,
                        "four_card_rate": null,
                        "intent_accuracy": null
                      }
                    },
                    "aggregate": {
                      "hit_at_1": null,
                      "recall_at_4": null,
                      "ndcg_at_10": null,
                      "mrr": null,
                      "empty_rate": null,
                      "four_card_rate": null,
                      "intent_accuracy": null,
                      "counts": {
                        "queries": 1,
                        "observed": 0,
                        "unavailable": 1,
                        "answerable": 1,
                        "no_answer": 0,
                        "answerable_observed": 0
                      },
                      "denominators": {
                        "hit_at_1": 0,
                        "recall_at_4": 0,
                        "ndcg_at_10": 0,
                        "mrr": 0,
                        "empty_rate": 0,
                        "four_card_rate": 0,
                        "intent_accuracy": 0
                      },
                      "coverage": 0.0,
                      "metric_coverage": {
                        "hit_at_1": 0.0,
                        "recall_at_4": 0.0,
                        "ndcg_at_10": 0.0,
                        "mrr": 0.0,
                        "empty_rate": 0.0,
                        "four_card_rate": 0.0,
                        "intent_accuracy": 0.0
                      }
                    },
                    "per_phenomenon": {
                      "<b>Я & \"X\"</b>": {
                        "hit_at_1": null,
                        "recall_at_4": null,
                        "ndcg_at_10": null,
                        "mrr": null,
                        "empty_rate": null,
                        "four_card_rate": null,
                        "intent_accuracy": null,
                        "counts": {
                          "queries": 1,
                          "observed": 0,
                          "unavailable": 1,
                          "answerable": 1,
                          "no_answer": 0,
                          "answerable_observed": 0
                        },
                        "denominators": {
                          "hit_at_1": 0,
                          "recall_at_4": 0,
                          "ndcg_at_10": 0,
                          "mrr": 0,
                          "empty_rate": 0,
                          "four_card_rate": 0,
                          "intent_accuracy": 0
                        },
                        "coverage": 0.0,
                        "metric_coverage": {
                          "hit_at_1": 0.0,
                          "recall_at_4": 0.0,
                          "ndcg_at_10": 0.0,
                          "mrr": 0.0,
                          "empty_rate": 0.0,
                          "four_card_rate": 0.0,
                          "intent_accuracy": 0.0
                        }
                      },
                      "natural": {
                        "hit_at_1": null,
                        "recall_at_4": null,
                        "ndcg_at_10": null,
                        "mrr": null,
                        "empty_rate": null,
                        "four_card_rate": null,
                        "intent_accuracy": null,
                        "counts": {
                          "queries": 1,
                          "observed": 0,
                          "unavailable": 1,
                          "answerable": 1,
                          "no_answer": 0,
                          "answerable_observed": 0
                        },
                        "denominators": {
                          "hit_at_1": 0,
                          "recall_at_4": 0,
                          "ndcg_at_10": 0,
                          "mrr": 0,
                          "empty_rate": 0,
                          "four_card_rate": 0,
                          "intent_accuracy": 0
                        },
                        "coverage": 0.0,
                        "metric_coverage": {
                          "hit_at_1": 0.0,
                          "recall_at_4": 0.0,
                          "ndcg_at_10": 0.0,
                          "mrr": 0.0,
                          "empty_rate": 0.0,
                          "four_card_rate": 0.0,
                          "intent_accuracy": 0.0
                        }
                      }
                    },
                    "definitions": {
                      "recall_at_4": "Binary success@4: any acceptable relevant product in top 4; not set recall.",
                      "relevance": "Explicit acceptable keys take precedence; otherwise exact category membership.",
                      "ndcg_at_10": "Binary gain / log2(rank+1); IDCG from labels or complete category catalogue.",
                      "mrr": "Reciprocal first judged-relevant rank over all strict retrieved candidates.",
                      "deduplication": "First product_key occurrence wins before all rank cutoffs; preserve order.",
                      "retrieval": "After deduplication remove explicit relevant:false cards; compress remaining ranks from 1. Hit@1 uses rank 1; Recall@4 ranks 1-4; nDCG@10 ranks 1-10; MRR all strict ranks. Unflagged cards remain eligible for label judgment; sections are ignored.",
                      "cardinality": "Empty/four-card rates and result counts use all deduplicated displayed cards.",
                      "aggregation": "Macro means; exclude None; overlapping tags do not duplicate aggregate rows.",
                      "no_answer": "Excluded from relevance; included in observed cardinality and intent.",
                      "unavailable": "Missing/None observation is excluded from every metric denominator.",
                      "intent_accuracy": "Exact expected intent match; missing prediction is unavailable.",
                      "percentile95": "Nearest rank: sorted values[ceil(0.95*n)-1]; empty -> None."
                    }
                  }
                },
                "cases": [
                  {
                    "query_id": "reused-local-id",
                    "query": "<b>Я & \"X\"</b>",
                    "expected_product_keys": "group:synthetic",
                    "intent": "product",
                    "phenomenon": "natural|<b>Я & \"X\"</b>|<b>Я & \"X\"</b>",
                    "answerable": true,
                    "systems": {
                      "engine": {
                        "results": [],
                        "understanding": {
                          "intent": "product"
                        }
                      }
                    }
                  }
                ],
                "population": "Synthetic T-1365 only"
              }
            }
          },
          "&lt;b&gt;Я & \"X\"&lt;/b&gt;": {
            "splits": {
              "test": {
                "systems": {
                  "engine": {
                    "per_query": {
                      "reused-local-id": {
                        "query_id": "reused-local-id",
                        "answerable": true,
                        "observed": true,
                        "expected_intent": "product",
                        "phenomena": [
                          "natural",
                          "&lt;b&gt;Я & \"X\"&lt;/b&gt;"
                        ],
                        "relevance_status": "available",
                        "target": "product_keys",
                        "relevant_set_size": 1,
                        "result_count": 0,
                        "raw_result_count": 0,
                        "duplicate_count": 0,
                        "hit_at_1": 0.0,
                        "recall_at_4": 0.0,
                        "ndcg_at_10": 0.0,
                        "mrr": 0.0,
                        "empty_rate": 1.0,
                        "four_card_rate": 0.0,
                        "intent_accuracy": 1.0
                      }
                    },
                    "aggregate": {
                      "hit_at_1": 0.0,
                      "recall_at_4": 0.0,
                      "ndcg_at_10": 0.0,
                      "mrr": 0.0,
                      "empty_rate": 1.0,
                      "four_card_rate": 0.0,
                      "intent_accuracy": 1.0,
                      "counts": {
                        "queries": 1,
                        "observed": 1,
                        "unavailable": 0,
                        "answerable": 1,
                        "no_answer": 0,
                        "answerable_observed": 1
                      },
                      "denominators": {
                        "hit_at_1": 1,
                        "recall_at_4": 1,
                        "ndcg_at_10": 1,
                        "mrr": 1,
                        "empty_rate": 1,
                        "four_card_rate": 1,
                        "intent_accuracy": 1
                      },
                      "coverage": 1.0,
                      "metric_coverage": {
                        "hit_at_1": 1.0,
                        "recall_at_4": 1.0,
                        "ndcg_at_10": 1.0,
                        "mrr": 1.0,
                        "empty_rate": 1.0,
                        "four_card_rate": 1.0,
                        "intent_accuracy": 1.0
                      }
                    },
                    "per_phenomenon": {
                      "&lt;b&gt;Я & \"X\"&lt;/b&gt;": {
                        "hit_at_1": 0.0,
                        "recall_at_4": 0.0,
                        "ndcg_at_10": 0.0,
                        "mrr": 0.0,
                        "empty_rate": 1.0,
                        "four_card_rate": 0.0,
                        "intent_accuracy": 1.0,
                        "counts": {
                          "queries": 1,
                          "observed": 1,
                          "unavailable": 0,
                          "answerable": 1,
                          "no_answer": 0,
                          "answerable_observed": 1
                        },
                        "denominators": {
                          "hit_at_1": 1,
                          "recall_at_4": 1,
                          "ndcg_at_10": 1,
                          "mrr": 1,
                          "empty_rate": 1,
                          "four_card_rate": 1,
                          "intent_accuracy": 1
                        },
                        "coverage": 1.0,
                        "metric_coverage": {
                          "hit_at_1": 1.0,
                          "recall_at_4": 1.0,
                          "ndcg_at_10": 1.0,
                          "mrr": 1.0,
                          "empty_rate": 1.0,
                          "four_card_rate": 1.0,
                          "intent_accuracy": 1.0
                        }
                      },
                      "natural": {
                        "hit_at_1": 0.0,
                        "recall_at_4": 0.0,
                        "ndcg_at_10": 0.0,
                        "mrr": 0.0,
                        "empty_rate": 1.0,
                        "four_card_rate": 0.0,
                        "intent_accuracy": 1.0,
                        "counts": {
                          "queries": 1,
                          "observed": 1,
                          "unavailable": 0,
                          "answerable": 1,
                          "no_answer": 0,
                          "answerable_observed": 1
                        },
                        "denominators": {
                          "hit_at_1": 1,
                          "recall_at_4": 1,
                          "ndcg_at_10": 1,
                          "mrr": 1,
                          "empty_rate": 1,
                          "four_card_rate": 1,
                          "intent_accuracy": 1
                        },
                        "coverage": 1.0,
                        "metric_coverage": {
                          "hit_at_1": 1.0,
                          "recall_at_4": 1.0,
                          "ndcg_at_10": 1.0,
                          "mrr": 1.0,
                          "empty_rate": 1.0,
                          "four_card_rate": 1.0,
                          "intent_accuracy": 1.0
                        }
                      }
                    },
                    "definitions": {
                      "recall_at_4": "Binary success@4: any acceptable relevant product in top 4; not set recall.",
                      "relevance": "Explicit acceptable keys take precedence; otherwise exact category membership.",
                      "ndcg_at_10": "Binary gain / log2(rank+1); IDCG from labels or complete category catalogue.",
                      "mrr": "Reciprocal first judged-relevant rank over all strict retrieved candidates.",
                      "deduplication": "First product_key occurrence wins before all rank cutoffs; preserve order.",
                      "retrieval": "After deduplication remove explicit relevant:false cards; compress remaining ranks from 1. Hit@1 uses rank 1; Recall@4 ranks 1-4; nDCG@10 ranks 1-10; MRR all strict ranks. Unflagged cards remain eligible for label judgment; sections are ignored.",
                      "cardinality": "Empty/four-card rates and result counts use all deduplicated displayed cards.",
                      "aggregation": "Macro means; exclude None; overlapping tags do not duplicate aggregate rows.",
                      "no_answer": "Excluded from relevance; included in observed cardinality and intent.",
                      "unavailable": "Missing/None observation is excluded from every metric denominator.",
                      "intent_accuracy": "Exact expected intent match; missing prediction is unavailable.",
                      "percentile95": "Nearest rank: sorted values[ceil(0.95*n)-1]; empty -> None."
                    }
                  },
                  "naive": {
                    "per_query": {
                      "reused-local-id": {
                        "query_id": "reused-local-id",
                        "answerable": true,
                        "observed": false,
                        "expected_intent": "product",
                        "phenomena": [
                          "natural",
                          "&lt;b&gt;Я & \"X\"&lt;/b&gt;"
                        ],
                        "relevance_status": "unavailable",
                        "target": null,
                        "relevant_set_size": null,
                        "result_count": null,
                        "raw_result_count": null,
                        "duplicate_count": null,
                        "hit_at_1": null,
                        "recall_at_4": null,
                        "ndcg_at_10": null,
                        "mrr": null,
                        "empty_rate": null,
                        "four_card_rate": null,
                        "intent_accuracy": null
                      }
                    },
                    "aggregate": {
                      "hit_at_1": null,
                      "recall_at_4": null,
                      "ndcg_at_10": null,
                      "mrr": null,
                      "empty_rate": null,
                      "four_card_rate": null,
                      "intent_accuracy": null,
                      "counts": {
                        "queries": 1,
                        "observed": 0,
                        "unavailable": 1,
                        "answerable": 1,
                        "no_answer": 0,
                        "answerable_observed": 0
                      },
                      "denominators": {
                        "hit_at_1": 0,
                        "recall_at_4": 0,
                        "ndcg_at_10": 0,
                        "mrr": 0,
                        "empty_rate": 0,
                        "four_card_rate": 0,
                        "intent_accuracy": 0
                      },
                      "coverage": 0.0,
                      "metric_coverage": {
                        "hit_at_1": 0.0,
                        "recall_at_4": 0.0,
                        "ndcg_at_10": 0.0,
                        "mrr": 0.0,
                        "empty_rate": 0.0,
                        "four_card_rate": 0.0,
                        "intent_accuracy": 0.0
                      }
                    },
                    "per_phenomenon": {
                      "&lt;b&gt;Я & \"X\"&lt;/b&gt;": {
                        "hit_at_1": null,
                        "recall_at_4": null,
                        "ndcg_at_10": null,
                        "mrr": null,
                        "empty_rate": null,
                        "four_card_rate": null,
                        "intent_accuracy": null,
                        "counts": {
                          "queries": 1,
                          "observed": 0,
                          "unavailable": 1,
                          "answerable": 1,
                          "no_answer": 0,
                          "answerable_observed": 0
                        },
                        "denominators": {
                          "hit_at_1": 0,
                          "recall_at_4": 0,
                          "ndcg_at_10": 0,
                          "mrr": 0,
                          "empty_rate": 0,
                          "four_card_rate": 0,
                          "intent_accuracy": 0
                        },
                        "coverage": 0.0,
                        "metric_coverage": {
                          "hit_at_1": 0.0,
                          "recall_at_4": 0.0,
                          "ndcg_at_10": 0.0,
                          "mrr": 0.0,
                          "empty_rate": 0.0,
                          "four_card_rate": 0.0,
                          "intent_accuracy": 0.0
                        }
                      },
                      "natural": {
                        "hit_at_1": null,
                        "recall_at_4": null,
                        "ndcg_at_10": null,
                        "mrr": null,
                        "empty_rate": null,
                        "four_card_rate": null,
                        "intent_accuracy": null,
                        "counts": {
                          "queries": 1,
                          "observed": 0,
                          "unavailable": 1,
                          "answerable": 1,
                          "no_answer": 0,
                          "answerable_observed": 0
                        },
                        "denominators": {
                          "hit_at_1": 0,
                          "recall_at_4": 0,
                          "ndcg_at_10": 0,
                          "mrr": 0,
                          "empty_rate": 0,
                          "four_card_rate": 0,
                          "intent_accuracy": 0
                        },
                        "coverage": 0.0,
                        "metric_coverage": {
                          "hit_at_1": 0.0,
                          "recall_at_4": 0.0,
                          "ndcg_at_10": 0.0,
                          "mrr": 0.0,
                          "empty_rate": 0.0,
                          "four_card_rate": 0.0,
                          "intent_accuracy": 0.0
                        }
                      }
                    },
                    "definitions": {
                      "recall_at_4": "Binary success@4: any acceptable relevant product in top 4; not set recall.",
                      "relevance": "Explicit acceptable keys take precedence; otherwise exact category membership.",
                      "ndcg_at_10": "Binary gain / log2(rank+1); IDCG from labels or complete category catalogue.",
                      "mrr": "Reciprocal first judged-relevant rank over all strict retrieved candidates.",
                      "deduplication": "First product_key occurrence wins before all rank cutoffs; preserve order.",
                      "retrieval": "After deduplication remove explicit relevant:false cards; compress remaining ranks from 1. Hit@1 uses rank 1; Recall@4 ranks 1-4; nDCG@10 ranks 1-10; MRR all strict ranks. Unflagged cards remain eligible for label judgment; sections are ignored.",
                      "cardinality": "Empty/four-card rates and result counts use all deduplicated displayed cards.",
                      "aggregation": "Macro means; exclude None; overlapping tags do not duplicate aggregate rows.",
                      "no_answer": "Excluded from relevance; included in observed cardinality and intent.",
                      "unavailable": "Missing/None observation is excluded from every metric denominator.",
                      "intent_accuracy": "Exact expected intent match; missing prediction is unavailable.",
                      "percentile95": "Nearest rank: sorted values[ceil(0.95*n)-1]; empty -> None."
                    }
                  },
                  "website": {
                    "per_query": {
                      "reused-local-id": {
                        "query_id": "reused-local-id",
                        "answerable": true,
                        "observed": false,
                        "expected_intent": "product",
                        "phenomena": [
                          "natural",
                          "&lt;b&gt;Я & \"X\"&lt;/b&gt;"
                        ],
                        "relevance_status": "unavailable",
                        "target": null,
                        "relevant_set_size": null,
                        "result_count": null,
                        "raw_result_count": null,
                        "duplicate_count": null,
                        "hit_at_1": null,
                        "recall_at_4": null,
                        "ndcg_at_10": null,
                        "mrr": null,
                        "empty_rate": null,
                        "four_card_rate": null,
                        "intent_accuracy": null
                      }
                    },
                    "aggregate": {
                      "hit_at_1": null,
                      "recall_at_4": null,
                      "ndcg_at_10": null,
                      "mrr": null,
                      "empty_rate": null,
                      "four_card_rate": null,
                      "intent_accuracy": null,
                      "counts": {
                        "queries": 1,
                        "observed": 0,
                        "unavailable": 1,
                        "answerable": 1,
                        "no_answer": 0,
                        "answerable_observed": 0
                      },
                      "denominators": {
                        "hit_at_1": 0,
                        "recall_at_4": 0,
                        "ndcg_at_10": 0,
                        "mrr": 0,
                        "empty_rate": 0,
                        "four_card_rate": 0,
                        "intent_accuracy": 0
                      },
                      "coverage": 0.0,
                      "metric_coverage": {
                        "hit_at_1": 0.0,
                        "recall_at_4": 0.0,
                        "ndcg_at_10": 0.0,
                        "mrr": 0.0,
                        "empty_rate": 0.0,
                        "four_card_rate": 0.0,
                        "intent_accuracy": 0.0
                      }
                    },
                    "per_phenomenon": {
                      "&lt;b&gt;Я & \"X\"&lt;/b&gt;": {
                        "hit_at_1": null,
                        "recall_at_4": null,
                        "ndcg_at_10": null,
                        "mrr": null,
                        "empty_rate": null,
                        "four_card_rate": null,
                        "intent_accuracy": null,
                        "counts": {
                          "queries": 1,
                          "observed": 0,
                          "unavailable": 1,
                          "answerable": 1,
                          "no_answer": 0,
                          "answerable_observed": 0
                        },
                        "denominators": {
                          "hit_at_1": 0,
                          "recall_at_4": 0,
                          "ndcg_at_10": 0,
                          "mrr": 0,
                          "empty_rate": 0,
                          "four_card_rate": 0,
                          "intent_accuracy": 0
                        },
                        "coverage": 0.0,
                        "metric_coverage": {
                          "hit_at_1": 0.0,
                          "recall_at_4": 0.0,
                          "ndcg_at_10": 0.0,
                          "mrr": 0.0,
                          "empty_rate": 0.0,
                          "four_card_rate": 0.0,
                          "intent_accuracy": 0.0
                        }
                      },
                      "natural": {
                        "hit_at_1": null,
                        "recall_at_4": null,
                        "ndcg_at_10": null,
                        "mrr": null,
                        "empty_rate": null,
                        "four_card_rate": null,
                        "intent_accuracy": null,
                        "counts": {
                          "queries": 1,
                          "observed": 0,
                          "unavailable": 1,
                          "answerable": 1,
                          "no_answer": 0,
                          "answerable_observed": 0
                        },
                        "denominators": {
                          "hit_at_1": 0,
                          "recall_at_4": 0,
                          "ndcg_at_10": 0,
                          "mrr": 0,
                          "empty_rate": 0,
                          "four_card_rate": 0,
                          "intent_accuracy": 0
                        },
                        "coverage": 0.0,
                        "metric_coverage": {
                          "hit_at_1": 0.0,
                          "recall_at_4": 0.0,
                          "ndcg_at_10": 0.0,
                          "mrr": 0.0,
                          "empty_rate": 0.0,
                          "four_card_rate": 0.0,
                          "intent_accuracy": 0.0
                        }
                      }
                    },
                    "definitions": {
                      "recall_at_4": "Binary success@4: any acceptable relevant product in top 4; not set recall.",
                      "relevance": "Explicit acceptable keys take precedence; otherwise exact category membership.",
                      "ndcg_at_10": "Binary gain / log2(rank+1); IDCG from labels or complete category catalogue.",
                      "mrr": "Reciprocal first judged-relevant rank over all strict retrieved candidates.",
                      "deduplication": "First product_key occurrence wins before all rank cutoffs; preserve order.",
                      "retrieval": "After deduplication remove explicit relevant:false cards; compress remaining ranks from 1. Hit@1 uses rank 1; Recall@4 ranks 1-4; nDCG@10 ranks 1-10; MRR all strict ranks. Unflagged cards remain eligible for label judgment; sections are ignored.",
                      "cardinality": "Empty/four-card rates and result counts use all deduplicated displayed cards.",
                      "aggregation": "Macro means; exclude None; overlapping tags do not duplicate aggregate rows.",
                      "no_answer": "Excluded from relevance; included in observed cardinality and intent.",
                      "unavailable": "Missing/None observation is excluded from every metric denominator.",
                      "intent_accuracy": "Exact expected intent match; missing prediction is unavailable.",
                      "percentile95": "Nearest rank: sorted values[ceil(0.95*n)-1]; empty -> None."
                    }
                  }
                },
                "cases": [
                  {
                    "query_id": "reused-local-id",
                    "query": "&lt;b&gt;Я & \"X\"&lt;/b&gt;",
                    "expected_product_keys": "group:synthetic",
                    "intent": "product",
                    "phenomenon": "natural|&lt;b&gt;Я & \"X\"&lt;/b&gt;|&lt;b&gt;Я & \"X\"&lt;/b&gt;",
                    "answerable": true,
                    "systems": {
                      "engine": {
                        "results": [],
                        "understanding": {
                          "intent": "product"
                        }
                      }
                    }
                  }
                ],
                "population": "Synthetic T-1365 only"
              }
            }
          }
        }
      }
    },
    "html": "<!doctype html><html lang='ru'><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Аналитика умного поиска Softline</title><style>body{font:16px/1.55 system-ui,sans-serif;max-width:1150px;margin:auto;padding:24px;color:#172b3a;background:#f7f9fc}h1,h2{color:#123b63}section,article{background:white;padding:20px;margin:24px 0;border:1px solid #d4dfe9;border-radius:8px}table{border-collapse:collapse;width:100%;font-size:14px}td,th{padding:8px;text-align:left;border:1px solid #cdd7e1;vertical-align:top}th{background:#e7eff7}pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:12px}.scroll{overflow:auto}summary{cursor:pointer;font-weight:600}details{margin:12px 0}a{color:#164d81}</style><header><h1>Аналитика умного поиска Softline</h1><p>Популяция: Synthetic test population; not catalogue observations. Продуктов: 1; вариантов: 0.</p><p>Наблюдения каталога, результаты размеченного корпуса и сценарные деньги имеют разные источники и знаменатели.</p></header><nav><a href='#catalog'>1. Каталог</a> · <a href='#queries'>2. Запросы</a> · <a href='#failures'>3. Поломки: до и после</a> · <a href='#recommendations'>4. Рекомендации каталогу</a> · <a href='#financial'>5. Модель эффекта в деньгах</a></nav><main><section id='catalog'><h2>1. Каталог</h2><p>Знаменатели относятся только к проверенному индексу; экстраполяции нет.</p><div class='scroll'><table><thead><tr><th>Тип</th><th>Продукты</th><th>Варианты</th></tr></thead><tbody><tr><td>софт</td><td>1</td><td>0</td></tr></tbody></table></div><div class='scroll'><table><thead><tr><th>Диагностика</th><th>Число</th><th>Знаменатель</th><th>Единица</th><th>Определение</th></tr></thead><tbody><tr><td>large_families</td><td>0</td><td>1</td><td>products</td><td>Products with at least 1000 variant rows</td></tr><tr><td>unknown_price_variants</td><td>0</td><td>0</td><td>variant_rows</td><td>Normalized price is null; includes raw zero and absent prices</td></tr><tr><td>raw_zero_price_variants</td><td>0</td><td>0</td><td>variant_rows</td><td>Explicit raw price equals zero; absent raw price is not zero</td></tr><tr><td>all_unknown_price_products</td><td>0</td><td>1</td><td>products</td><td>Nonempty families with no known positive variant price</td></tr><tr><td>truncated_name_proxy</td><td>0</td><td>0</td><td>variant_rows</td><td>Raw name length exactly 119; proxy, not proven truncation</td></tr><tr><td>duplicate_raw_names</td><td>0</td><td>0</td><td>variant_rows</td><td>Rows participating in exact nonempty raw_name groups of size &gt;= 2; review candidates, not necessarily redundant products</td></tr><tr><td>duplicate_display_names</td><td>0</td><td>1</td><td>products</td><td>Rows participating in exact nonempty name groups of size &gt;= 2; review candidates, not necessarily redundant products</td></tr><tr><td>repeated_skus</td><td>0</td><td>0</td><td>variant_rows</td><td>Rows participating in exact nonempty sku groups of size &gt;= 2; review candidates, not necessarily redundant products</td></tr><tr><td>category_anomalies</td><td>0</td><td>1</td><td>products</td><td>Explicit identity/category or typed-parameter contradictions; rule-based candidates, not exhaustive category validation</td></tr><tr><td>missing_descriptions</td><td>1</td><td>1</td><td>products</td><td>Empty description; no claim about search discoverability</td></tr></tbody></table></div><p>DEPO Race ST918: рабочая станция в исходной ветке «Серверы и опции → Rack-серверы». Членство в этой ветке само по себе не доказывает, что товар — полноценный сервер. Исходное дерево сохранено. Ветка «Портативные компьютеры» также требует проверки по идентичности товара: повербанк не является ноутбуком. Это известные риски классификации; наличие в текущей популяции подтверждают только примеры диагностики ниже.</p><details><summary>Примеры: large_families (не более 10)</summary><pre>[]</pre></details><details><summary>Примеры: unknown_price_variants (не более 10)</summary><pre>[]</pre></details><details><summary>Примеры: raw_zero_price_variants (не более 10)</summary><pre>[]</pre></details><details><summary>Примеры: all_unknown_price_products (не более 10)</summary><pre>[]</pre></details><details><summary>Примеры: truncated_name_proxy (не более 10)</summary><pre>[]</pre></details><details><summary>Примеры: duplicate_raw_names (не более 10)</summary><pre>[]</pre></details><details><summary>Примеры: duplicate_display_names (не более 10)</summary><pre>[]</pre></details><details><summary>Примеры: repeated_skus (не более 10)</summary><pre>[]</pre></details><details><summary>Примеры: category_anomalies (не более 10)</summary><pre>[]</pre></details><details><summary>Примеры: missing_descriptions (не более 10)</summary><pre>[\n  {\n    &quot;product_key&quot;: &quot;group:synthetic&quot;,\n    &quot;name&quot;: &quot;&lt;b&gt;Я &amp; \\&quot;X\\&quot;&lt;/b&gt;&quot;,\n    &quot;category_ids&quot;: [],\n    &quot;category_path&quot;: []\n  }\n]</pre></details><details><summary>Корни и происхождение каталога</summary><pre>{\n  &quot;population&quot;: {\n    &quot;kind&quot;: &quot;synthetic&quot;,\n    &quot;label&quot;: &quot;Synthetic test population; not catalogue observations&quot;,\n    &quot;products&quot;: 1,\n    &quot;variant_rows&quot;: 0,\n    &quot;unique_skus&quot;: 0,\n    &quot;source_metadata&quot;: {},\n    &quot;limitations&quot;: [\n      &quot;Denominators refer only to supplied products; no population extrapolation.&quot;,\n      &quot;No customer frequency, traffic, orders, revenue or search-quality measurements.&quot;,\n      &quot;Examples capped at 10 per diagnostic; raw paths are not semantic classifications.&quot;,\n      &quot;Root counts use retained paths; alternate variant ancestry is not reconstructed.&quot;\n    ]\n  },\n  &quot;counts&quot;: {\n    &quot;products&quot;: 1,\n    &quot;variant_rows&quot;: 0,\n    &quot;unique_skus&quot;: 0,\n    &quot;by_type&quot;: [\n      {\n        &quot;name&quot;: &quot;софт&quot;,\n        &quot;products&quot;: 1,\n        &quot;variant_rows&quot;: 0\n      }\n    ],\n    &quot;by_root&quot;: [\n      {\n        &quot;name&quot;: &quot;(missing)&quot;,\n        &quot;products&quot;: 1,\n        &quot;variant_rows&quot;: 0\n      }\n    ]\n  }\n}</pre></details></section><section id='queries'><h2>2. Запросы</h2><p>Это распределение размеченного корпуса, включая сгенерированные опечатки, а не реальный клиентский трафик. Логов поисков и заказов нет. Теги пересекаются; сумма по явлениям может превышать число запросов. Dev/test и дополнительный challenge показаны отдельно.</p><h3>&lt;b&gt;Я &amp; &quot;X&quot;&lt;/b&gt; / test</h3><div class='scroll'><table><thead><tr><th>Явление в корпусе</th><th>Запросов</th></tr></thead><tbody><tr><td>&lt;b&gt;Я &amp; &quot;X&quot;&lt;/b&gt;</td><td>1</td></tr><tr><td>natural</td><td>1</td></tr></tbody></table></div><div class='scroll'><table><thead><tr><th>Размеченное намерение</th><th>Запросов</th></tr></thead><tbody><tr><td>product</td><td>1</td></tr></tbody></table></div><details><summary>Популяция и полнота перечня случаев</summary><pre>{\n  &quot;population&quot;: &quot;Synthetic T-1365 only&quot;,\n  &quot;case_count&quot;: 1,\n  &quot;metric_query_counts&quot;: {\n    &quot;engine&quot;: {\n      &quot;queries&quot;: 1,\n      &quot;observed&quot;: 1,\n      &quot;unavailable&quot;: 0,\n      &quot;answerable&quot;: 1,\n      &quot;no_answer&quot;: 0,\n      &quot;answerable_observed&quot;: 1\n    },\n    &quot;naive&quot;: {\n      &quot;queries&quot;: 1,\n      &quot;observed&quot;: 0,\n      &quot;unavailable&quot;: 1,\n      &quot;answerable&quot;: 1,\n      &quot;no_answer&quot;: 0,\n      &quot;answerable_observed&quot;: 0\n    },\n    &quot;website&quot;: {\n      &quot;queries&quot;: 1,\n      &quot;observed&quot;: 0,\n      &quot;unavailable&quot;: 1,\n      &quot;answerable&quot;: 1,\n      &quot;no_answer&quot;: 0,\n      &quot;answerable_observed&quot;: 0\n    }\n  }\n}</pre></details><h3>&amp;lt;b&amp;gt;Я &amp; &quot;X&quot;&amp;lt;/b&amp;gt; / test</h3><div class='scroll'><table><thead><tr><th>Явление в корпусе</th><th>Запросов</th></tr></thead><tbody><tr><td>&amp;lt;b&amp;gt;Я &amp; &quot;X&quot;&amp;lt;/b&amp;gt;</td><td>1</td></tr><tr><td>natural</td><td>1</td></tr></tbody></table></div><div class='scroll'><table><thead><tr><th>Размеченное намерение</th><th>Запросов</th></tr></thead><tbody><tr><td>product</td><td>1</td></tr></tbody></table></div><details><summary>Популяция и полнота перечня случаев</summary><pre>{\n  &quot;population&quot;: &quot;Synthetic T-1365 only&quot;,\n  &quot;case_count&quot;: 1,\n  &quot;metric_query_counts&quot;: {\n    &quot;engine&quot;: {\n      &quot;queries&quot;: 1,\n      &quot;observed&quot;: 1,\n      &quot;unavailable&quot;: 0,\n      &quot;answerable&quot;: 1,\n      &quot;no_answer&quot;: 0,\n      &quot;answerable_observed&quot;: 1\n    },\n    &quot;naive&quot;: {\n      &quot;queries&quot;: 1,\n      &quot;observed&quot;: 0,\n      &quot;unavailable&quot;: 1,\n      &quot;answerable&quot;: 1,\n      &quot;no_answer&quot;: 0,\n      &quot;answerable_observed&quot;: 0\n    },\n    &quot;website&quot;: {\n      &quot;queries&quot;: 1,\n      &quot;observed&quot;: 0,\n      &quot;unavailable&quot;: 1,\n      &quot;answerable&quot;: 1,\n      &quot;no_answer&quot;: 0,\n      &quot;answerable_observed&quot;: 0\n    }\n  }\n}</pre></details></section><section id='failures'><h2>3. Поломки: до и после</h2><p>Hit@1 и Recall@4 — попадание любого допустимого продукта. Явные relevant:false карточки дополнения исключены из качества поиска. Пустота и правило четырёх карточек используют все показанные различные продукты. Недоступный сайт исключён из знаменателей; это не нулевая точность сайта.</p><p>Намерение оценивается отдельно от релевантности: правильный первый товар не исключает ошибку намерения. Измеренная ошибка намерения требует наблюдения, размеченного намерения, предсказания и метрики. Отсутствие предсказания остаётся недоступным, а не ошибкой. Покрытие намерения — доля измеренных среди запросов с размеченным намерением; теги могут пересекаться.</p><h3>&lt;b&gt;Я &amp; &quot;X&quot;&lt;/b&gt; / test: до и после</h3><p>Покрытие сайта: наблюдалось 0 из 1 запросов; недоступно 1. Вывод о превосходстве над сайтом требует не менее 100 реальных test-снимков и сравнения на общем покрытии.</p><div class='scroll'><table><thead><tr><th>Система</th><th>Метрика</th><th>Значение</th><th>Знаменатель</th></tr></thead><tbody><tr><td>Наивная подстрока</td><td>hit_at_1</td><td>Недоступно</td><td>0</td></tr><tr><td>Наивная подстрока</td><td>recall_at_4</td><td>Недоступно</td><td>0</td></tr><tr><td>Наивная подстрока</td><td>ndcg_at_10</td><td>Недоступно</td><td>0</td></tr><tr><td>Наивная подстрока</td><td>mrr</td><td>Недоступно</td><td>0</td></tr><tr><td>Наивная подстрока</td><td>empty_rate</td><td>Недоступно</td><td>0</td></tr><tr><td>Наивная подстрока</td><td>four_card_rate</td><td>Недоступно</td><td>0</td></tr><tr><td>Наивная подстрока</td><td>intent_accuracy</td><td>Недоступно</td><td>0</td></tr><tr><td>Сайт: кэш</td><td>hit_at_1</td><td>Недоступно</td><td>0</td></tr><tr><td>Сайт: кэш</td><td>recall_at_4</td><td>Недоступно</td><td>0</td></tr><tr><td>Сайт: кэш</td><td>ndcg_at_10</td><td>Недоступно</td><td>0</td></tr><tr><td>Сайт: кэш</td><td>mrr</td><td>Недоступно</td><td>0</td></tr><tr><td>Сайт: кэш</td><td>empty_rate</td><td>Недоступно</td><td>0</td></tr><tr><td>Сайт: кэш</td><td>four_card_rate</td><td>Недоступно</td><td>0</td></tr><tr><td>Сайт: кэш</td><td>intent_accuracy</td><td>Недоступно</td><td>0</td></tr><tr><td>Наш поиск</td><td>hit_at_1</td><td>0.0000</td><td>1</td></tr><tr><td>Наш поиск</td><td>recall_at_4</td><td>0.0000</td><td>1</td></tr><tr><td>Наш поиск</td><td>ndcg_at_10</td><td>0.0000</td><td>1</td></tr><tr><td>Наш поиск</td><td>mrr</td><td>0.0000</td><td>1</td></tr><tr><td>Наш поиск</td><td>empty_rate</td><td>1.0000</td><td>1</td></tr><tr><td>Наш поиск</td><td>four_card_rate</td><td>0.0000</td><td>1</td></tr><tr><td>Наш поиск</td><td>intent_accuracy</td><td>1.0000</td><td>1</td></tr></tbody></table></div><div class='scroll'><table><thead><tr><th>Явление</th><th>Система</th><th>Hit@1</th><th>Recall@4</th><th>N Hit</th><th>N Recall</th><th>Точность намерения</th><th>Верно / измерено намерений</th><th>Размечено намерений</th><th>Намерение недоступно</th><th>Покрытие намерения</th></tr></thead><tbody><tr><td>&lt;b&gt;Я &amp; &quot;X&quot;&lt;/b&gt;</td><td>Наивная подстрока</td><td>Недоступно</td><td>Недоступно</td><td>0</td><td>0</td><td>Недоступно</td><td>0 / 0</td><td>1</td><td>1</td><td>0.0000</td></tr><tr><td>natural</td><td>Наивная подстрока</td><td>Недоступно</td><td>Недоступно</td><td>0</td><td>0</td><td>Недоступно</td><td>0 / 0</td><td>1</td><td>1</td><td>0.0000</td></tr><tr><td>&lt;b&gt;Я &amp; &quot;X&quot;&lt;/b&gt;</td><td>Сайт: кэш</td><td>Недоступно</td><td>Недоступно</td><td>0</td><td>0</td><td>Недоступно</td><td>0 / 0</td><td>1</td><td>1</td><td>0.0000</td></tr><tr><td>natural</td><td>Сайт: кэш</td><td>Недоступно</td><td>Недоступно</td><td>0</td><td>0</td><td>Недоступно</td><td>0 / 0</td><td>1</td><td>1</td><td>0.0000</td></tr><tr><td>&lt;b&gt;Я &amp; &quot;X&quot;&lt;/b&gt;</td><td>Наш поиск</td><td>0.0000</td><td>0.0000</td><td>1</td><td>1</td><td>1.0000</td><td>1 / 1</td><td>1</td><td>0</td><td>1.0000</td></tr><tr><td>natural</td><td>Наш поиск</td><td>0.0000</td><td>0.0000</td><td>1</td><td>1</td><td>1.0000</td><td>1 / 1</td><td>1</td><td>0</td><td>1.0000</td></tr></tbody></table></div><div class='scroll'><table><thead><tr><th>Порог движка</th><th>Измерено</th><th>Цель</th><th>Итог</th></tr></thead><tbody></tbody></table></div><details><summary>Покрытие сайта, сравнения и пороги</summary><pre>{\n  &quot;website_evidence&quot;: null,\n  &quot;comparisons&quot;: null,\n  &quot;thresholds&quot;: null\n}</pre></details><h3>&amp;lt;b&amp;gt;Я &amp; &quot;X&quot;&amp;lt;/b&amp;gt; / test: до и после</h3><p>Покрытие сайта: наблюдалось 0 из 1 запросов; недоступно 1. Вывод о превосходстве над сайтом требует не менее 100 реальных test-снимков и сравнения на общем покрытии.</p><div class='scroll'><table><thead><tr><th>Система</th><th>Метрика</th><th>Значение</th><th>Знаменатель</th></tr></thead><tbody><tr><td>Наивная подстрока</td><td>hit_at_1</td><td>Недоступно</td><td>0</td></tr><tr><td>Наивная подстрока</td><td>recall_at_4</td><td>Недоступно</td><td>0</td></tr><tr><td>Наивная подстрока</td><td>ndcg_at_10</td><td>Недоступно</td><td>0</td></tr><tr><td>Наивная подстрока</td><td>mrr</td><td>Недоступно</td><td>0</td></tr><tr><td>Наивная подстрока</td><td>empty_rate</td><td>Недоступно</td><td>0</td></tr><tr><td>Наивная подстрока</td><td>four_card_rate</td><td>Недоступно</td><td>0</td></tr><tr><td>Наивная подстрока</td><td>intent_accuracy</td><td>Недоступно</td><td>0</td></tr><tr><td>Сайт: кэш</td><td>hit_at_1</td><td>Недоступно</td><td>0</td></tr><tr><td>Сайт: кэш</td><td>recall_at_4</td><td>Недоступно</td><td>0</td></tr><tr><td>Сайт: кэш</td><td>ndcg_at_10</td><td>Недоступно</td><td>0</td></tr><tr><td>Сайт: кэш</td><td>mrr</td><td>Недоступно</td><td>0</td></tr><tr><td>Сайт: кэш</td><td>empty_rate</td><td>Недоступно</td><td>0</td></tr><tr><td>Сайт: кэш</td><td>four_card_rate</td><td>Недоступно</td><td>0</td></tr><tr><td>Сайт: кэш</td><td>intent_accuracy</td><td>Недоступно</td><td>0</td></tr><tr><td>Наш поиск</td><td>hit_at_1</td><td>0.0000</td><td>1</td></tr><tr><td>Наш поиск</td><td>recall_at_4</td><td>0.0000</td><td>1</td></tr><tr><td>Наш поиск</td><td>ndcg_at_10</td><td>0.0000</td><td>1</td></tr><tr><td>Наш поиск</td><td>mrr</td><td>0.0000</td><td>1</td></tr><tr><td>Наш поиск</td><td>empty_rate</td><td>1.0000</td><td>1</td></tr><tr><td>Наш поиск</td><td>four_card_rate</td><td>0.0000</td><td>1</td></tr><tr><td>Наш поиск</td><td>intent_accuracy</td><td>1.0000</td><td>1</td></tr></tbody></table></div><div class='scroll'><table><thead><tr><th>Явление</th><th>Система</th><th>Hit@1</th><th>Recall@4</th><th>N Hit</th><th>N Recall</th><th>Точность намерения</th><th>Верно / измерено намерений</th><th>Размечено намерений</th><th>Намерение недоступно</th><th>Покрытие намерения</th></tr></thead><tbody><tr><td>&amp;lt;b&amp;gt;Я &amp; &quot;X&quot;&amp;lt;/b&amp;gt;</td><td>Наивная подстрока</td><td>Недоступно</td><td>Недоступно</td><td>0</td><td>0</td><td>Недоступно</td><td>0 / 0</td><td>1</td><td>1</td><td>0.0000</td></tr><tr><td>natural</td><td>Наивная подстрока</td><td>Недоступно</td><td>Недоступно</td><td>0</td><td>0</td><td>Недоступно</td><td>0 / 0</td><td>1</td><td>1</td><td>0.0000</td></tr><tr><td>&amp;lt;b&amp;gt;Я &amp; &quot;X&quot;&amp;lt;/b&amp;gt;</td><td>Сайт: кэш</td><td>Недоступно</td><td>Недоступно</td><td>0</td><td>0</td><td>Недоступно</td><td>0 / 0</td><td>1</td><td>1</td><td>0.0000</td></tr><tr><td>natural</td><td>Сайт: кэш</td><td>Недоступно</td><td>Недоступно</td><td>0</td><td>0</td><td>Недоступно</td><td>0 / 0</td><td>1</td><td>1</td><td>0.0000</td></tr><tr><td>&amp;lt;b&amp;gt;Я &amp; &quot;X&quot;&amp;lt;/b&amp;gt;</td><td>Наш поиск</td><td>0.0000</td><td>0.0000</td><td>1</td><td>1</td><td>1.0000</td><td>1 / 1</td><td>1</td><td>0</td><td>1.0000</td></tr><tr><td>natural</td><td>Наш поиск</td><td>0.0000</td><td>0.0000</td><td>1</td><td>1</td><td>1.0000</td><td>1 / 1</td><td>1</td><td>0</td><td>1.0000</td></tr></tbody></table></div><div class='scroll'><table><thead><tr><th>Порог движка</th><th>Измерено</th><th>Цель</th><th>Итог</th></tr></thead><tbody></tbody></table></div><details><summary>Покрытие сайта, сравнения и пороги</summary><pre>{\n  &quot;website_evidence&quot;: null,\n  &quot;comparisons&quot;: null,\n  &quot;thresholds&quot;: null\n}</pre></details><h3>Измеренные разборы провалов: 1</h3><p>Недостаточно данных: требуется минимум 10 фактически измеренных провалов.</p><article class='failure'><h4>&lt;b&gt;Я &amp; &quot;X&quot;&lt;/b&gt;</h4><p>&lt;b&gt;Я &amp; &quot;X&quot;&lt;/b&gt; / test; reused-local-id. Размеченное явление: natural|&lt;b&gt;Я &amp; &quot;X&quot;&lt;/b&gt;|&lt;b&gt;Я &amp; &quot;X&quot;&lt;/b&gt;. Ниже наблюдаемые ранги и метрики; тег описывает запрос, но сам по себе не доказывает причинность провала.</p><p>Размеченная цель: group:synthetic.</p><div class='scroll'><table><thead><tr><th>Система</th><th>Ожидаемое намерение</th><th>Предсказанное намерение</th><th>Итог намерения</th></tr></thead><tbody><tr><td>Наивная подстрока</td><td>product</td><td>Недоступно</td><td>Недоступно</td></tr><tr><td>Сайт: кэш</td><td>product</td><td>Недоступно</td><td>Недоступно</td></tr><tr><td>Наш поиск</td><td>product</td><td>product</td><td>Намерение верно</td></tr></tbody></table></div><div class='scroll'><table><thead><tr><th>Система</th><th>Hit@1</th><th>Recall@4</th><th>Карточек</th><th>Наблюдение</th></tr></thead><tbody><tr><td>Наивная подстрока</td><td>Недоступно</td><td>Недоступно</td><td>None</td><td>недоступно</td></tr><tr><td>Сайт: кэш</td><td>Недоступно</td><td>Недоступно</td><td>None</td><td>недоступно</td></tr><tr><td>Наш поиск</td><td>0.0000</td><td>0.0000</td><td>0</td><td>измерено</td></tr></tbody></table></div><p>Наивная подстрока: Сравнение недоступно: фактической выдачи нет.</p><p>Сайт: кэш: Сравнение недоступно: фактической выдачи нет.</p><p>Наш поиск: Цель отсутствует в первых четырёх кандидатах без явных дополнений.</p><div class='scroll'><table><thead><tr><th>Система</th><th>Позиция показа</th><th>Товар</th><th>Ключ</th><th>Дополнение</th></tr></thead><tbody></tbody></table></div><details><summary>Ожидание, фактические товары и объяснения</summary><pre>{\n  &quot;query_id&quot;: &quot;reused-local-id&quot;,\n  &quot;query&quot;: &quot;&lt;b&gt;Я &amp; \\&quot;X\\&quot;&lt;/b&gt;&quot;,\n  &quot;expected_product_keys&quot;: &quot;group:synthetic&quot;,\n  &quot;intent&quot;: &quot;product&quot;,\n  &quot;phenomenon&quot;: &quot;natural|&lt;b&gt;Я &amp; \\&quot;X\\&quot;&lt;/b&gt;|&lt;b&gt;Я &amp; \\&quot;X\\&quot;&lt;/b&gt;&quot;,\n  &quot;answerable&quot;: true,\n  &quot;systems&quot;: {\n    &quot;engine&quot;: {\n      &quot;results&quot;: [],\n      &quot;understanding&quot;: {\n        &quot;intent&quot;: &quot;product&quot;\n      }\n    }\n  }\n}</pre></details></article><details><summary>Происхождение метрик и ограничения</summary><pre>{}</pre></details><details><summary>Задержки: движок и HTTP отдельно</summary><pre>null</pre></details><details><summary>Команда измерения и контрольная сумма качества</summary><pre>{\n  &quot;command&quot;: null,\n  &quot;quality_sha256&quot;: null\n}</pre></details></section><section id='recommendations'><h2>4. Рекомендации каталогу</h2><div class='scroll'><table><thead><tr><th>Основание</th><th>Действие</th><th>Число / знаменатель</th></tr></thead><tbody><tr><td>missing_descriptions</td><td>Add sourced purpose and feature descriptions for these products.</td><td>1 / 1 products</td></tr></tbody></table></div><p>Для провалов жаргона и переименований проверить алиасы с источниками; для провалов категорий — назначение и исходную ветку; для неясных назначений добавить проверенные описания. Теги провалов — кандидаты для проверки, а не доказательство отсутствия конкретного алиаса.</p><h3>Находимость по естественным запросам</h3><p>Проверяется только top-4 на natural-запросах с единственным явным ключом. Категорийные и искусственно испорченные запросы не доказывают ненахождение продукта. Отсутствие успеха на проверенных запросах не означает невозможность найти товар любым естественным запросом. Непроверенные продукты остаются неизмеренными.</p><details><summary>&lt;b&gt;Я &amp; &quot;X&quot;&lt;/b&gt;/test: без успеха на проверенных natural-запросах</summary><pre>{\n  &quot;group:synthetic&quot;: [\n    [\n      &quot;&lt;b&gt;Я &amp; \\&quot;X\\&quot;&lt;/b&gt;&quot;,\n      0.0\n    ]\n  ]\n}</pre></details><details><summary>&amp;lt;b&amp;gt;Я &amp; &quot;X&quot;&amp;lt;/b&amp;gt;/test: без успеха на проверенных natural-запросах</summary><pre>{\n  &quot;group:synthetic&quot;: [\n    [\n      &quot;&amp;lt;b&amp;gt;Я &amp; \\&quot;X\\&quot;&amp;lt;/b&amp;gt;&quot;,\n      0.0\n    ]\n  ]\n}</pre></details><div class='scroll'><table><thead><tr><th>Набор</th><th>Сплит</th><th>Проверено продуктов</th><th>Без успеха top-4</th><th>Не проверено</th><th>Цели вне индекса</th></tr></thead><tbody><tr><td>&lt;b&gt;Я &amp; &quot;X&quot;&lt;/b&gt;</td><td>test</td><td>1</td><td>1</td><td>0</td><td>0</td></tr><tr><td>&amp;lt;b&amp;gt;Я &amp; &quot;X&quot;&amp;lt;/b&amp;gt;</td><td>test</td><td>1</td><td>1</td><td>0</td><td>0</td></tr></tbody></table></div><details><summary>Не измерено каталоговым аудитом</summary><pre>{\n  &quot;orphan_categories&quot;: &quot;not_measured: products.json has no complete category tree; missing paths do not prove orphan categories&quot;,\n  &quot;missing_aliases&quot;: &quot;not_measured: requires sourced knowledge and query evaluation&quot;,\n  &quot;undiscoverable_products&quot;: &quot;not_measured: requires natural-query evaluation&quot;\n}</pre></details></section><section id='financial'><h2>5. Модель эффекта в деньгах</h2><p>Сценарная модель, не измерение и не обещание роста выручки. Среднее положительных непротиворечивых цен уникальных SKU — прокси корзины, не фактический средний чек. Нулевые и неизвестные цены исключены; каждый SKU учитывается один раз во всех продуктах. SKU с противоречивой ценой или валютой исключены. RUB и RUR считаются обозначениями рубля, конвертации валют нет; восстановление и конверсия являются допущениями.</p><div class='scroll'><table><thead><tr><th>Допущение / показатель</th><th>Значение</th></tr></thead><tbody><tr><td>Поисков в день (SPEC)</td><td>500.0</td></tr><tr><td>Доля неудачных (SPEC)</td><td>40%</td></tr><tr><td>Конверсия восстановленных (SPEC)</td><td>5% … 10%</td></tr><tr><td>Горизонт, дней</td><td>30</td></tr><tr><td>Исходных строк вариантов</td><td>0</td></tr><tr><td>Повторных строк SKU (сверх первой)</td><td>0</td></tr><tr><td>Уникальных SKU (знаменатель)</td><td>0</td></tr><tr><td>SKU с положительной непротиворечивой ценой</td><td>0</td></tr><tr><td>SKU только с неизвестной/нулевой ценой</td><td>0</td></tr><tr><td>SKU исключено из-за конфликтов</td><td>0</td></tr><tr><td>Средняя цена / прокси корзины, RUB</td><td>None</td></tr><tr><td>Медианная цена, RUB</td><td>None</td></tr><tr><td>Неудачных запросов в день (модель)</td><td>200.0</td></tr></tbody></table></div><div class='scroll'><table><thead><tr><th>Допущение восстановления</th><th>Восстановлено/день</th><th>Заказы/день</th><th>Заказы/период</th><th>Выручка RUB/день</th><th>Выручка RUB/период</th></tr></thead><tbody><tr><td>10%</td><td>20.0</td><td>1.00 … 2.00</td><td>30.00 … 60.00</td><td>Недоступно</td><td>Недоступно</td></tr><tr><td>25%</td><td>50.0</td><td>2.50 … 5.00</td><td>75.00 … 150.00</td><td>Недоступно</td><td>Недоступно</td></tr><tr><td>50%</td><td>100.0</td><td>5.00 … 10.00</td><td>150.00 … 300.00</td><td>Недоступно</td><td>Недоступно</td></tr></tbody></table></div><details><summary>Формулы, источники допущений и ограничения</summary><pre>{\n  &quot;kind&quot;: &quot;financial_scenario_model&quot;,\n  &quot;assumptions&quot;: {\n    &quot;searches_per_day&quot;: 500.0,\n    &quot;failure_rate&quot;: 0.4,\n    &quot;conversion_range&quot;: [\n      0.05,\n      0.1\n    ],\n    &quot;recovery_rates&quot;: [\n      0.1,\n      0.25,\n      0.5\n    ],\n    &quot;days&quot;: 30,\n    &quot;sources&quot;: {\n      &quot;searches_per_day&quot;: &quot;SPEC §0 / F6 defaults; caller-configurable assumption&quot;,\n      &quot;failure_rate&quot;: &quot;SPEC §0 / F6 default; caller-configurable assumption&quot;,\n      &quot;conversion_range&quot;: &quot;SPEC §0 / F6 defaults; assumed for recovered searches&quot;,\n      &quot;recovery_rates&quot;: &quot;Scenario assumptions; not observed recovery rates&quot;,\n      &quot;days&quot;: &quot;Caller-configurable modeling horizon&quot;,\n      &quot;basket_proxy&quot;: &quot;Arithmetic mean of positive nonconflicting catalogue SKU prices, once per SKU&quot;\n    },\n    &quot;basket_proxy&quot;: &quot;mean_positive_catalog_variant_price&quot;,\n    &quot;recovery_is_assumed&quot;: true,\n    &quot;measured_order_data_available&quot;: false,\n    &quot;causal_uplift_claimed&quot;: false,\n    &quot;price_unit&quot;: &quot;RUB&quot;,\n    &quot;formulas&quot;: {\n      &quot;daily_failed_queries&quot;: &quot;searches_per_day * failure_rate&quot;,\n      &quot;daily_recovered_queries&quot;: &quot;daily_failed_queries * recovery_rate&quot;,\n      &quot;daily_modeled_incremental_orders&quot;: &quot;daily_recovered_queries * conversion_range&quot;,\n      &quot;daily_modeled_incremental_revenue&quot;: &quot;daily_modeled_incremental_orders * basket_proxy&quot;,\n      &quot;period&quot;: &quot;daily * days&quot;\n    }\n  },\n  &quot;prices&quot;: {\n    &quot;total_count&quot;: 0,\n    &quot;known_count&quot;: 0,\n    &quot;excluded_unknown_count&quot;: 0,\n    &quot;mean&quot;: null,\n    &quot;median&quot;: null,\n    &quot;basket_proxy&quot;: null,\n    &quot;unavailable_reason&quot;: &quot;No positive known variant prices; basket proxy unavailable&quot;,\n    &quot;excluded_conflict_count&quot;: 0\n  },\n  &quot;daily_failed_queries&quot;: 200.0,\n  &quot;scenarios&quot;: [\n    {\n      &quot;recovery_rate&quot;: 0.1,\n      &quot;daily_recovered_queries&quot;: 20.0,\n      &quot;modeled_incremental_orders&quot;: {\n        &quot;daily&quot;: {\n          &quot;low&quot;: 1.0,\n          &quot;high&quot;: 2.0\n        },\n        &quot;period&quot;: {\n          &quot;low&quot;: 30.0,\n          &quot;high&quot;: 60.0\n        }\n      },\n      &quot;modeled_incremental_revenue&quot;: {\n        &quot;daily&quot;: null,\n        &quot;period&quot;: null\n      },\n      &quot;unavailable_reason&quot;: &quot;No positive known variant prices; basket proxy unavailable&quot;\n    },\n    {\n      &quot;recovery_rate&quot;: 0.25,\n      &quot;daily_recovered_queries&quot;: 50.0,\n      &quot;modeled_incremental_orders&quot;: {\n        &quot;daily&quot;: {\n          &quot;low&quot;: 2.5,\n          &quot;high&quot;: 5.0\n        },\n        &quot;period&quot;: {\n          &quot;low&quot;: 75.0,\n          &quot;high&quot;: 150.0\n        }\n      },\n      &quot;modeled_incremental_revenue&quot;: {\n        &quot;daily&quot;: null,\n        &quot;period&quot;: null\n      },\n      &quot;unavailable_reason&quot;: &quot;No positive known variant prices; basket proxy unavailable&quot;\n    },\n    {\n      &quot;recovery_rate&quot;: 0.5,\n      &quot;daily_recovered_queries&quot;: 100.0,\n      &quot;modeled_incremental_orders&quot;: {\n        &quot;daily&quot;: {\n          &quot;low&quot;: 5.0,\n          &quot;high&quot;: 10.0\n        },\n        &quot;period&quot;: {\n          &quot;low&quot;: 150.0,\n          &quot;high&quot;: 300.0\n        }\n      },\n      &quot;modeled_incremental_revenue&quot;: {\n        &quot;daily&quot;: null,\n        &quot;period&quot;: null\n      },\n      &quot;unavailable_reason&quot;: &quot;No positive known variant prices; basket proxy unavailable&quot;\n    }\n  ],\n  &quot;limitations&quot;: [\n    &quot;Scenario model, not a measurement or causal revenue uplift claim.&quot;,\n    &quot;Catalogue basket proxy is not measured average order value; unknown prices excluded&quot;,\n    &quot;No order or traffic logs used; conversion and recovery are assumptions.&quot;,\n    &quot;Known catalogue prices may not represent actual baskets or license quantities.&quot;,\n    &quot;Revenue is gross modeled value, not profit; costs, taxes and repeats unmodeled.&quot;,\n    &quot;Repeated SKU rows do not add weight; contradictory known price/currency evidence excludes that SKU. Raw catalogue rows are preserved.&quot;\n  ],\n  &quot;catalogue_price_population&quot;: {\n    &quot;identity&quot;: &quot;exact SKU across all catalogue products&quot;,\n    &quot;raw_row_count&quot;: 0,\n    &quot;raw_known_row_count&quot;: 0,\n    &quot;raw_unknown_row_count&quot;: 0,\n    &quot;unique_sku_count&quot;: 0,\n    &quot;duplicate_row_count&quot;: 0,\n    &quot;known_sku_count&quot;: 0,\n    &quot;unknown_sku_count&quot;: 0,\n    &quot;excluded_conflict_count&quot;: 0,\n    &quot;conflicts&quot;: [],\n    &quot;observed_known_currencies&quot;: [],\n    &quot;currency_policy&quot;: &quot;RUB and RUR are aliases; no FX; conflicting SKUs excluded&quot;,\n    &quot;unknown_policy&quot;: &quot;Missing/zero rows stay unknown; known evidence is counted once&quot;,\n    &quot;denominator&quot;: &quot;unique_sku_count = known + unknown + excluded conflicts&quot;\n  }\n}</pre></details></section></main></html>"
  }
}
```
