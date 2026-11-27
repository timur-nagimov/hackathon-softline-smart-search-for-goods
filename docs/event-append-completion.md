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
this repair. That historical result is separate from the successful replay below.

The full `bash scripts/check.sh` has **not been run**. Lead message #4071 requires
freezing completed bounded work and blocking for scheduling until explicit
actual-runner serial admission is granted. Focused results are not a canonical
suite pass or permission to publish. T-1221 owns later API integration after
reviewed merge.

## Recovered oracle replay (2026-11-27)

The original oracle was recovered losslessly from agflow messages #4770–#4774
(manifest #4769), decoded into the consumer-owned ignored path
`data/event-append-completion-check/oracle/test_event_writer_boundaries.py`,
and made read-only (mode `0444`). Its size and SHA-256 matched the author's pin
above before use and after replay. The packet and decoded file remain in this
checkout; neither depends on the producer's workspace. The oracle was unchanged.

On actual host `nagimov-timur-x`, in
`/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1395-e2-a2`,
normal `git fetch origin main` and `git merge --no-edit origin/main` merged
main `b48db3049e34558dcd76aeeca7901a9d6ebcee9e` without conflicts, producing
`c452987ca36665c3eaf641b70fc02e12f46d061b`. The implementation commits remain
`c83d49c6577155617fe9d9b5967690a6e93c4dca` and
`d79f116f19845122c35e4b9f04aba09991946b4e`.

Using the existing Python 3.15.0 virtual environment, the exact command was:

```sh
.venv/bin/python -m pytest -q \
  data/event-append-completion-check/oracle/test_event_writer_boundaries.py \
  tests/test_event_append_completion.py \
  --basetemp=data/event-append-completion-check/pytest-tmp
```

Result: **40 passed in 0.06s**, exit 0, from 03:52:58 to 03:52:59 UTC.
This comprises all 20 original strict oracle cases and all 20 completion cases.
A1's short/zero writers now raise explicitly. A2's prior-record/tail preservation,
invalid progress, write/flush/close failures and exact Unicode/source readback
all pass through the public writer/builder/reader entry points. No production or
test repair was needed during this replay.

Input hashes were identical before and after the command:

| Input | SHA-256 |
| --- | --- |
| `src/search/events.py` | `c4578c305293ace186a820a016369f92a533a5083158b73bb7948614df3140c9` |
| `tests/test_event_append_completion.py` | `47fe7c57021fe0db5a650547220a0e859a845d011502d182cd5898ba6b9b91e9` |
| `src/search/event_analytics.py` | `1f0edf31a786dbf61366b7e5e04f2f82f3409651fd66844e9b9789a5ab840f12` |
| `pyproject.toml` | `fcbcbe040a5597e9e1fc2699453f9a587463ac8b1ba7ef98da77d26fcac148aa` |
| `uv.lock` | `586800279ba9475ea1276fdac4a231f1fcac5dffeb5718dc7ec0886235257ead` |

Raw command/output/timestamps and before/after input pins are preserved in
`data/event-append-completion-check/focused-run.json` and `focused-pytest.txt`.
This is bounded readiness evidence, not a full-suite pass or independent audit
acceptance. Under the updated contract and lead #4786/#4801, full canonical,
native validation and publication still require separate actual-runner admission
and review. No install, full-feed work or full check was performed here.
