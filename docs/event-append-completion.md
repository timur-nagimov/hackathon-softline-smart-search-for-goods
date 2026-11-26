# Event append completion (T-1395)

`search.events.append_event(path, event)` still validates and snapshots the event,
serializes UTF-8 JSON plus one LF, and appends under the existing process-local
lock. It now requires `write(payload)` to return an actual integer equal to the
payload's byte length. Any short, zero, negative, oversized or non-integer count
raises `OSError` with an incomplete-append diagnostic. There is one write attempt;
there is no retry, rewind, truncation or rollback. Successful return also requires
the existing explicit flush and context-manager close to finish without error.

A failed append can leave bytes behind. Prior records and any partial tail remain
unchanged. The existing final-LF check refuses subsequent appends to a damaged
tail with `ValueError`. A zero-byte failure leaves no damaged tail, so a healthy
later append can succeed. Flush or close errors can leave a complete record even
though the call raised; callers must not interpret the exception as proof that
no record exists. This does not add crash durability, multiprocess synchronization
or an all-or-nothing append guarantee.

## Focused evidence

On `nagimov-timur-x`, starting from main
`ab5141a4559901e5c89a83eb837e9988637c30d8`:

- A1: `.venv/bin/python -m pytest -q tests/test_event_append_completion.py`:
  **20 passed in 0.04s**. Real-file wrappers accepting seven or zero bytes raise
  promptly on both empty and previously populated logs. Exact preserved bytes
  are asserted, and each faulty append makes exactly one write call.
- A2: The same run covers `None`, negative, boolean, float (including a numerically
  exact full count), string and oversized counts; thrown write/flush/close errors;
  preserved prior records and partial tails; refusal of subsequent damaged-tail
  appends; healthy later appends; and exact Unicode, embedded CR/LF, tab, quote,
  backslash and U+2028 round trips for every supported source label. Inputs are
  explicitly synthetic and require no catalogue or network.
- `.venv/bin/ruff check src/search/events.py tests/test_event_append_completion.py`:
  **All checks passed**.
- `git fetch origin main` followed by `git merge origin/main`: already up to date
  at the main commit above. No shared wiring or API changes are required.

Independent T-1386 oracle pin supplied by its author:
`69ae8d3d53832fe081a40f42672f90812e5787b6`,
`tests/test_event_writer_boundaries.py`, 8,947 bytes,
SHA-256 `191d1905d2a7c7077b1e32a73e06c228ba31f916c5e7efd83146c8774d7a507b`.
The author reported 18 passing and two strict short/zero-write failures before
this repair. Local replay is pending access to the exact committed blob: normal
fetch of the named origin task branch failed because the remote ref is absent.
The oracle has not been edited or substituted.

The full `bash scripts/check.sh` has **not been run**. Lead message #4071 requires
freezing completed bounded work and blocking for scheduling until explicit
actual-runner serial admission is granted. Focused results are not a canonical
suite pass or permission to publish. T-1221 owns later API integration after
reviewed merge.
