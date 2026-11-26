# T-1386 writer boundary audit

Initial result: **18 passed, 2 failed**. The two strict short-write regressions
expose a new production defect, assigned separately to **T-1395**. No production
file, existing test, frozen data or shared interface was changed by this audit.
A1 is not fully satisfied until that repair passes the unchanged regressions.
A2 holds for the exercised pre-write failures, with the partial-write limits
below. The canonical check has **not run** for this branch: actual-runner serial
admission and the production repair remain required before submission.

## Source, scope and reproduction

Initial source revision: `ab5141a4559901e5c89a83eb837e9988637c30d8`.
Host: `10.211.59.139-vpn.dhcp.yndx.net`; Python **3.14.7**.
Source SHA-256:

```text
10e20b7548579752c5ada66068860b1d7c494db541f1eeeb55d80b819817d438  src/search/events.py
1f0edf31a786dbf61366b7e5e04f2f82f3409651fd66844e9b9789a5ab840f12  src/search/event_analytics.py
```

The input is explicitly synthetic, with no catalogue acquisition or measurement.
The test helper supplies a minimal zero-result response in the documented smart
response shape to public `build_event`, source `mock`, latency **0** (an arithmetic
control, not measured latency), fixed UTC clock `2026-11-27T00:00:00Z`, and a
deterministic UUID5 replacing the builder-generated identity for byte reproduction.
There are no fabricated SKU rows or claims of actual shopper searches. The public
functions under test are `build_event` and `append_event`; `load_events` supplies
a secondary reconstruction check. No API wiring is present or claimed here.

Run from the checkout, using already installed dependencies:

```bash
uv run --offline --no-sync ruff check tests/test_event_writer_boundaries.py docs/qa/event_writer_boundaries/capture.py
uv run --offline --no-sync pytest -q tests/test_event_writer_boundaries.py
uv run --offline --no-sync python docs/qa/event_writer_boundaries/capture.py --output docs/qa/event_writer_boundaries/replay-evidence.json
```

Use a new output filename for a repair replay; retain the initial evidence.
The capture command exits zero on successful evidence capture even when it observes
contract failures. It prints those failures explicitly; **pytest is the strict
pass/fail oracle**. All calls are bounded and exit without opening a server.
No feed, installation, network, full-suite or full-catalogue command was used.

Retained outputs:

- [focused-initial.txt](focused-initial.txt): complete pytest output, exit **1**,
  `2 failed, 18 passed in 0.06s`.
- [initial-evidence.json](initial-evidence.json): full deterministic events,
  codepoints, base64 before/after/expected bytes, exceptions, writer return status,
  reader event IDs and complete diagnostics for all six injected stream outcomes.
- [capture.py](capture.py): one-shot evidence recorder reusing the exact test
  controls, rather than implementing a separate writer simulation.

Both focused ruff runs returned `All checks passed!`, exit **0**. The one-shot
capture printed `observed_contract_failures: ["short", "zero"]`, exit **0**.
The raw pytest output retains its original whitespace, including two blank diff
display lines reported by `git diff --check`; it has not been cleaned or rewritten.

## Cases, independent expectations and actual results

The 20 tests extend prior writer/schema tests in `tests/test_events.py` and reader
audits T-1305 (`tests/test_audit_event_tail.py`), T-1334
(`tests/test_event_lf_framing.py`) and T-1288 UUID-conflict handling. Those cover
ordinary malformed events, basic tail refusal and reader framing/aggregation.
This audit adds stream fault timing and exact remaining bytes, validation of new
nested non-JSON inputs against an existing log, writer-first Unicode construction,
and path failure modes. It does not re-certify the reader's full ingestion matrix.

| New control | Expected | Actual on initial revision |
| --- | --- | --- |
| Builder and writer with Cyrillic, emoji, decomposed/composed accents, NEL, U+2028/U+2029, LF/CRLF, tab, quote, backslash, NUL in query | Exact original query, one physical LF-terminated record, reconstructable event; caller unchanged | Pass; exact bytes and codepoints retained in JSON |
| Four invalid nested synthetic-profile values: tuple, integer object key, set, positive infinity | `ValueError` before write; existing bytes and caller unchanged | Pass for all four |
| Builder constraints containing tuple or integer object key | `ValueError` before any append; existing bytes and response unchanged | Pass for both |
| Path types `None`, integer `7`, boolean `False`, bytes | `TypeError`; existing independent log and caller event unchanged | Pass for all four |
| Target is a directory; target parent is an existing regular file | `OSError`, preserve original evidence and directory entries | Pass for both |
| Inject pre-write `ENOSPC` | Propagate failure; original bytes unchanged | Pass |
| Write seven bytes then raise `ENOSPC` | Propagate failure; explicitly account for remaining partial bytes | Pass; tail retained, retry refused without mutation |
| Inject flush error after real flush | Propagate failure, avoid assuming rollback | Pass; complete second event remains |
| Inject close error after real close | Propagate failure, avoid assuming rollback | Pass; complete second event remains |
| Existing valid event plus two bytes of a four-byte UTF-8 character; arm a failing `write` | Refuse incomplete tail before calling `write`, preserve bytes and close stream | Pass; zero write calls |
| `write` returns seven after writing seven bytes | Reject as failure or finish the record before normal return | **Fail: normal `None` return, only seven appended bytes** |
| `write` returns zero without writing | Reject as failure or finish the record before normal return | **Fail: normal `None` return, zero appended bytes** |

The Unicode input deliberately goes beyond the HTTP query policy (which rejects
NUL); this tests the public writer's UTF-8 JSON contract, not HTTP acceptance.
The exact Python string is committed in the regression; JSON evidence records
its entire event and codepoint sequence without display-dependent normalization.

## Defect and atomicity limits

The initial writer calls `stream.write(payload)` once and discards its byte count,
then flushes and returns normally. The independent success expectation is a
complete appended record. A failure exception is also an acceptable truthful
outcome; preserving partial bytes is permitted. The strict test requires one of
those outcomes and fails if the writer silently loses an observation. It has no
skip, xfail or weakened success expectation. T-1395 owns the production repair.

`FaultStream` wraps the **real** target `a+b` file. Only its write/flush/context-exit
behavior is injected; `seek`, `tell`, `read` and the underlying bytes remain real.
This demonstrates behavior under the prescribed synthetic stream faults, not a
claim that the normal blocking buffered filesystem stream spontaneously short
writes on this host. No disk-full, power-loss or external-process experiment was
performed. Error messages are labeled synthetic and preserve errno.

For the fixed existing/attempted observations, the initial file is **368 bytes**;
a successful append would produce **737 bytes**:

| Fault | Normal return? | Error | Actual file size | Reconstructable observations |
| --- | --- | --- | --- | --- |
| Write before any byte | No | `OSError`, errno 28 | 368 | Existing only |
| Partial write then raise | No | `OSError`, errno 28 | 375 | Existing only; malformed physical line 2 |
| Flush after full write | No | `OSError`, errno 5 | 737 | Existing and attempted |
| Close after full write | No | `OSError`, errno 5 | 737 | Existing and attempted |
| Seven-byte short return | **Yes** | None | 375 | Existing only; malformed physical line 2 |
| Zero-byte short return | **Yes** | None | 368 | Existing only; no reader corruption to expose the loss |

The seven-byte suffix is exactly `b'{"schem'`. After a partial-write exception,
retrying against that same target raises `ValueError: Event log has an incomplete
final line` and preserves the damaged evidence. Following all four exception
cases, a separate real append/reconstruction succeeds, checking release of the
module lock and stream closure. Flush/close failures show why a caller must not
infer that an exception means the attempted UUID is absent. No rollback,
exactly-once retry, crash durability or multiprocess atomicity is promised or
established. Pre-write validation preservation does not imply post-write rollback.

## Handoff and remaining verification

The novel defect was reported immediately to the lead in message **#4037** and
deduplicated/assigned to T-1395 in **#4043**. T-1386 now depends on T-1395;
T-1221 API integration also depends on that repair. The API owner still needs to
surface logging failures without turning a failed append into a recorded-observation
claim or replacing an otherwise valid shopper response. This audit does not wire
or certify that behavior.

The unchanged oracle, capture code and initial evidence are committed at
`69ae8d3d53832fe081a40f42672f90812e5787b6`. The oracle path is
`tests/test_event_writer_boundaries.py`, size **8947 bytes**, SHA-256
`191d1905d2a7c7077b1e32a73e06c228ba31f916c5e7efd83146c8774d7a507b`.
These lossless retrieval coordinates were sent to T-1395 and the lead in
messages **#4059/#4060**. No audit test edits are needed to consume the repair.

Next: retain these strict tests and initial evidence, integrate T-1395 through
main, replay the focused regressions with a new evidence filename, merge current
`origin/main`, and obtain explicit serial admission on the actual runner for
unfiltered `bash scripts/check.sh`. No canonical green or publication readiness
is claimed by these focused observations.

gap: T-1395 must repair short/zero-write handling and pass both strict regressions.
gap: Final merged-branch unfiltered scripts/check.sh needs actual-runner serial admission.
gap: T-1221 must verify truthful API logging diagnostics with the repaired writer.
