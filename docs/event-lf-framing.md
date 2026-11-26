# Observed event LF framing

T-1334 fixes the event reader's record boundaries. JSONL records are delimited only
by byte `0x0A` (LF). Bare CR is part of the record and can be valid JSON whitespace;
a CRLF terminator therefore remains valid. Each LF closes one physical record,
including empty records. A nonempty tail without LF is one incomplete record. An
empty file has no records, and a final LF creates no additional empty record.

`load_events` preserves the complete record bytes for validation and duplicate
comparison. Diagnostic line numbers count these LF records. JSON syntax and schema
validation still determine whether each record is admissible; BOM-prefixed JSON,
empty records and incomplete tails remain malformed. The reader does not rewrite
the source log. Source cohorts, conflict quarantine, retry numeric equality and
CLI exit-status policy retain their existing behavior.

The independent tests in `tests/test_event_lf_framing.py` build an event from a real
search over `tests/fixtures/feed_sample.xml`, explicitly labeled `fixture`. They
hand-frame JSON whitespace rather than using the event writer as the framing
oracle. The single-CR test independently checks `json.loads(raw) == event`, invokes
`python -m search.event_analytics`, and verifies one valid event, one physical line,
zero malformed lines, exit status 0 and unchanged log bytes.

Controls cover malformed CR neighbors, multiple bare CRs, CRLF, escaped CR content,
empty LF records, BOM, unterminated valid JSON and CR tails, an empty file, equivalent
numeric retries, decimal distinctions lost by binary float, and boolean versus
numeric conflicts. Real CLI controls check partial/unavailable statuses and unchanged
source bytes; quarantine tests assert physical line numbers and retained neighbors.

Initial validation on this task branch:

- `uv run --offline --no-sync pytest -q tests/test_event_lf_framing.py
  tests/test_event_analytics.py tests/test_audit_event_tail.py`: 47 passed in 9.71s.
- `uv run --offline --no-sync ruff check src/search/event_analytics.py
  tests/test_event_lf_framing.py`: passed.

The accepted T-1305 audit test and report are unchanged. These are fixture-based
correctness checks, not measurements of customer traffic or search quality.
