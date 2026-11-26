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

## Integrated canonical validation

After merging `origin/main` at `b999d8d2ad4c9fec87e38d81c565ca14fb4d8adf`,
the unfiltered `bash scripts/check.sh` passed at frozen revision
`9ed5529842f2670b0b14fd0df44549423a0aa0c8` on runner `nagimov-timur-x`
under `/Users/nagimov-timur` (R1001). Repository ruff passed; pytest reported
**4916 passed, 1 warning in 422.09s**. The command exited **0** after **433.99s**
including startup and ruff. The warning was the existing Starlette TestClient
deprecation concerning httpx. All 18 LF framing regression cases passed within
that run, including the real CLI checks for A1 and A2.

Runtime, test and input files remained frozen during the retained check. This
validation attribution was added afterward as a documentation-only change; it
does not claim the later documentation commit itself was the tested revision.
