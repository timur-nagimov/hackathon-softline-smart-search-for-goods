# Event append completion (T-1395)

Current status: the task contract and lead message #5458 lifted the historical
gates recorded below. The final post-merge check passed all 5,880 tests; see the
a4 verification section. The earlier checkpoints remain as historical evidence.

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

At that initial checkpoint, the full `bash scripts/check.sh` had **not been run**.
Lead message #4071 required
freezing completed bounded work and blocking for scheduling until explicit
actual-runner serial admission is granted. Focused results are not a canonical
suite pass or permission to publish. T-1221 owns later API integration after
reviewed merge.

## Recovered oracle replay (2026-11-27)

The original oracle was recovered losslessly from agflow messages #4770–#4774
(manifest #4769), decoded into the consumer-owned ignored path
`data/event-append-completion-check/oracle/test_event_writer_boundaries.py`,
and made read-only (mode `0444`). Its size and SHA-256 matched the author's pin
above before use and after replay. The packet and decoded file were retained in
the a2 checkout; neither depended on the producer's workspace. The oracle was unchanged.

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

Raw command/output/timestamps and before/after input pins were retained in a2's
`data/event-append-completion-check/focused-run.json` and `focused-pytest.txt`.
This is bounded readiness evidence, not a full-suite pass or independent audit
acceptance. Under the updated contract and lead #4786/#4801, full canonical,
native validation and publication still require separate actual-runner admission
and review. No install, full-feed work or full check was performed here.

## Admitted author full check (2026-11-27)

The a3 resumption began at clean
`6573c83a384ed5750cc79b09605ec8341a1978b1`. Normal fetch and merge of
`origin/main` were already up to date at the main pin above. Actual host was
`nagimov-timur-x`, cwd
`/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1395-e2-a3`,
using the existing Python 3.15.0 environment. No source, test, configuration,
environment or frozen evaluation input changed, and no install or focused replay
was repeated. The a2 raw focused artifacts were not carried into this checkout
and were unavailable at their old path; the committed result above remains the
historical evidence. The exact original oracle was recovered directly from its
immutable Git blob, verified as 8,947 bytes with its original hash, and stored
read-only under the same consumer-owned ignored oracle path.

The current contract and lead messages #4807–#4809 admitted exactly one author
full check. The standard guard extracted from the committed appendix in
`docs/evidence-verifier-peak-memory.md` was 4,842 bytes, SHA-256
`2485ada3ab865a9f6803cf28e75bb925b8b1cfe1b90ed6ecc906fd07fad80ded`.
Changing only the runner-union threshold from 8e9 to 10e9 produced the required
4,843 bytes, SHA-256
`73ae787e3d5e50d69c0bd89bd8c3e16f367cd6befb41d70664ed6129928bd8b1`.
The job threshold remained 7e9 bytes and polling period 0.5 seconds.

The complete numeric host preflight at 03:59:56.414932 UTC found runner root
28926, no heavy jobs, and PID-deduplicated runner-tree RSS 1,254,506,496 bytes.
The guard's immediate preflight at 04:00:12.618174 UTC independently found no
heavy jobs and runner-tree RSS 1,340,850,176 bytes, below the 2e9 admission limit.
The exact one-shot command was:

```sh
.venv/bin/python data/event-append-completion-check/guard.py \
  author-a3-20261127T0400 bash scripts/check.sh
```

**PASS:** Ruff reported `All checks passed!`; pytest reported **5,289 passed,
1 warning in 579.16s** (an upstream Starlette TestClient deprecation warning).
The command exited 0; the guard did not fire. Start/finish were
04:00:12.618631–04:10:06.769902 UTC, guard elapsed 594.156151 seconds.
All tracked file hashes and HEAD matched before and after. The original ignored
oracle hash also matched before and after, as did source, test and guard pins.

There were 1,102 samples and 1,101 actual gaps: minimum 0.526244 seconds,
median 0.536541, p95 0.542717, maximum **2.042096 seconds**, with **one gap over
one second** (04:08:15.188903–04:08:17.230986 UTC). This late sample is preserved
as a deviation for review; there was no retry. Sampled maxima were
**5,657,853,952 bytes job RSS** and **6,931,464,192 bytes runner-union RSS**.
These samples do not establish continuous memory bounds or a resource improvement.
A separate full-host snapshot at 04:03:19.281503 UTC identified only this author
guard/check/pytest as heavy jobs; no native/main overlap was observed in that
snapshot. This is not continuous evidence of host isolation.

The guard's terminal cleanup was empty. A separate complete numeric host snapshot
at 04:10:12.114692 UTC confirmed all 181 seen job PIDs, their descendants,
job process group 99121 and guard PID 99109 absent. Current raw evidence lives
under `data/event-append-completion-check/author-a3-20261127T0400/`; the adjacent
`terminal-a3.json` retains postflight rows, gap statistics, input equality and
artifact hashes. Key SHA-256 pins are:

| Artifact | SHA-256 |
| --- | --- |
| `check.log` | `a2cc22042e34a74507e247848e90f981086bd78e1c52b2f96a7dffabf56dabbf` |
| `memory.jsonl` | `2f967655599f9523aff246a158db9db292f9a76925af3f57e94224d188f95b1a` |
| `result.json` | `995a129af211dd82a098444058dc134dafb64f6a3919e386e4338e81c050f7bc` |
| `frozen-before.json` / `frozen-after.json` | `73bb2a78a44958a63b52366a854178d197b136603430e41b146fdf08c54a80cc` |
| `cleanup.json` | `970d1cb253de6ecb5d89169515e527bd8ed2eb031b9a88f6ccb6865da41950f6` |
| `terminal-a3.json` (adjacent) | `52cb7676f82224426bdf23ec3700deeeb4d7ad3cf60e82a47ad82c807bca0742` |

A1 and A2 retain the unchanged 40-case focused result above; this full check also
passed all 20 owned regressions through the public writer/builder/reader. This is
author validation only. Publication remains blocked by the contract pending
actual other-vendor reviews and new native placement/admission. There was no
native validation, submission, push or main trigger. T-1221 still owns later API
integration; this change makes no API or observed-demand claim.

## Final a4 verification (2026-11-27)

Resumed from clean `751d0f88b4bdd4dcbe769804800886464e37bc84`.
`git fetch origin main` and `git merge --no-edit origin/main` merged
`07af805761fc55266ad7a44fe730cdefe2aa75a3` without conflicts, producing
`165a12677303a1859cd70790c524ebc36c6e3c0a`. The task diff against that main
contains only this document, `src/search/events.py` and
`tests/test_event_append_completion.py`; no shared wiring was needed.
`bash scripts/install.sh` installed the committed lock, including pytest-xdist
3.8.0 and execnet 2.1.2, before the check.

On host `10.211.59.139-vpn.dhcp.yndx.net`, Python 3.14.7, one unfiltered
`bash scripts/check.sh` ran from 09:37:01.855320 to 09:46:28.812998 UTC.
**PASS:** Ruff clean; **5,880 passed, 3 warnings in 563.67s**, exit 0.
Total command elapsed time was 566.953 seconds. The shell initially rejected
the logging wrapper's here-document before launching the check; the approved
retry launched the only check. Pytest used three workers with the committed
loadgroup scheduler. T-1470 was not in this main pin, and this result does not
claim validation of its later archive optimization.

A1: the complete run passed all short/zero-write cases using real temporary
files, both with and without prior records; each failed call attempts one write
and preserves exactly the accepted bytes.

A2: the complete run passed invalid/stalled progress, write/flush/close error,
prior-record preservation, damaged-tail refusal, later healthy append and
Unicode/newline/source round-trip cases. All 20 owned regressions passed through
the public builder/writer/reader entry points. The historical unchanged strict
oracle replay above remains separate evidence and was not repeated in a4.

Source and owned-test SHA-256 pins matched before and after the full check:
`c4578c305293ace186a820a016369f92a533a5083158b73bb7948614df3140c9`
and `47fe7c57021fe0db5a650547220a0e859a845d011502d182cd5898ba6b9b91e9`,
respectively. Raw output and command metadata are retained in this attempt's
ignored `data/event-append-completion-check/a4/check.log` and `result.json`.
The log SHA-256 is
`86da7c1ecacfe19683bf8b1c7fe598368b39f2871e421b946c9e23e012e60243`.
The whole task diff was reviewed against A1/A2; `git diff --check` was clean.
T-1221 owns subsequent API integration.
