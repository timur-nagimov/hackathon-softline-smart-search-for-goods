# Cached baseline public diagnostics

T-1367 repairs the SPEC F7/F8, AC-11/AC-13 diagnostic disclosure reported by
T-1364 at source revision `b90c404f9b9f756b3f0a9c90e27d14eb5cc9887f`.
All test observations below are synthetic and are not website quality evidence.

`GET /search?mode=site` now reports the stable reason `Недостоверный снимок`
when cache reading, decoding or provenance validation fails. It retains
`unavailable_provenance`, empty results and empty recommendations. The failure
boundary clears source, date and original status because these fields were copied
before validation and could contain rejected source content. No exception text,
filename or traceback is included. Valid observations and validated unavailable
records keep their original behavior, ordering, source and date. The shared
validator still rejects invalid evidence with its existing validation errors.

`WebsiteBaseline.observation()` also handles a metadata hash read failure as
`unavailable_provenance`, with no observation and a null cache hash. Its generic
reason uses the same constant. Its provenance evidence remains an internal
evaluation record; its path is not copied to the public HTTP response. The
existing raw-hash, missing, robots and parse categories are preserved.

Focused verification uses the installed Python environment without acquisition,
installation, a full feed, or a listening server:

```sh
.venv/bin/python -m pytest tests/test_baseline_public_error_details.py \
  tests/test_baseline.py tests/test_api.py tests/test_baseline_cache_integrity.py \
  data/t1367-audit/test_independent_api_error_detail.py -q --tb=short
.venv/bin/ruff check src/search/api.py src/search/baseline.py \
  src/search/baseline_cache.py tests/test_baseline_public_error_details.py
```

The new tests cover metadata and raw-original PermissionError, OSError and
UnicodeDecodeError; malformed JSON and UTF-8; rejected date, URL and status
content; raw-byte/hash corruption; manual and robots-authorized automated
controls; ordered known/unknown results; byte preservation; and recovery through
the same client or adapter. They also exercise the unchanged shared validator.

In the previous attempt, the independent T-1364 test was staged unchanged under
ignored `data/t1367-audit/`
from commit `fa8aece`. Its 6,709 original bytes were verified against independently
supplied SHA-256
`15b3ccfc0dbb64dd563c2eac7babacee5e3e8b67bc47b0735059417d4d958493`.
The artifact is neither modified nor committed by this task.

On actual runner `10.211.59.139-vpn.dhcp.yndx.net` (R1002), the initial 11 new
cases reproduced nine failures and two valid controls. After repair, all 17 new
cases passed; the final combined run above passed all 138 cases in 10.82 seconds,
including all nine unchanged independent T-1364 cases. Ruff and
`git diff --check` passed. Origin main was fetched and merged
(already up to date at `b90c404`).

That attempt held the canonical check under the then-current T-1355 reservation.
T-1349 retains ownership of its later authorized-provenance feature; this repair
does not add new provenance types.

## Admitted canonical attempt: stopped by memory guard

Lead messages 4459/4467 and the amended contract admitted one unfiltered
`bash scripts/check.sh` on actual R1002. Attempt e2-a2 normally merged main
`84a1054` (including T-1366) into frozen revision
`64340dc2dba4c3fc2f8a20c187eeef5f4b5987e3`, reviewed the whole owned diff,
and used the existing usable environment without installing dependencies.
The checkout was
`/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1367-e2-a2`
on `10.211.59.139-vpn.dhcp.yndx.net`.

Fresh launch preflight at `2026-11-27T00:55:25.699941Z` found no heavy process
and 617,807,872 bytes of PID-deduplicated runner-tree RSS, below the
2,000,000,000-byte admission limit. Runner PID was 27403, external guard 84497,
check PID/process group 84502, uv 84508, pytest 84509, and tool session 8633.
The check started at `00:55:26.114154Z`, with `PYTHONHASHSEED=0` and task-owned
`TMPDIR=data/baseline-public-error-check/tmp`. No scripts, configuration, source,
tests or frozen evaluation inputs changed during the attempt.

Ruff passed and pytest collected 5,273 tests. All 17 owned regressions passed,
but the suite stopped at about 33% during `tests/test_evidence_gzip_portability.py`.
At `2026-11-27T01:00:03.536012Z`, sampled job RSS reached **7,294,484,480 bytes**,
crossing the exact **7,000,000,000-byte** job threshold. Sampled runner/job-union
RSS reached 7,923,253,248 bytes, below its exact 8,000,000,000-byte threshold.
The guard sent SIGTERM to the isolated check group; check exit was **-15** and
guard exit **1**, after 276.65143991587684 seconds. This is an **incomplete full
check**, not a passing canonical result. No timeout or automatic retry occurred.

The external monitor retained descendants and check process-group members,
counting each PID once per job or runner/job-union set. Across 506 snapshots,
configured polling was 0.5 seconds; actual snapshot gaps were minimum
0.5356895830482244, median 0.545594833092764, nearest-rank p95
0.5737015001941472, p99 0.5928985418286175 and maximum 0.5974463750608265 seconds.
None exceeded one second. RSS maxima are sampled: scheduling and `ps` latency
prevent a continuous memory bound or a guarantee against between-sample peaks.
The observed threshold overshoot is retained rather than treated as compliance.

All **1,634 tracked file hashes and HEAD matched** before and after the attempt.
The aggregate SHA-256 is
`65927fe267290f527f4def43eafb3da12334024636b467a3dec8ea5a24bbb584`.
It hashes each `git ls-files -z` path, NUL and binary content SHA-256 in order.
The immediate terminal snapshot still listed uv/pytest while termination settled;
two subsequent independent `ps -p 84497,84502,84508,84509` checks returned no
rows (exit 1), confirming cleanup. No server or monitor remains running.
At `2026-11-27T01:01:55.734361Z`, a further full numeric process snapshot
found no sampled job/guard PID, descendant or member of check process group
84502. `cleanup-final.json` retains the complete sampled PID list and empty
remaining-process list.

Ignored records under `data/baseline-public-error-check/`:

| Record | Bytes | SHA-256 |
| --- | ---: | --- |
| `guard.py` | 7581 | `221a4378d8fdc01368f9735ec170b5d58a316fb1dad45092e08e93389c4450fa` |
| `check.log` | 5588 | `85d7f973f431f1c3a92846b6f7378975e118c9d0db8fb050d89a935cc8e55c98` |
| `memory.jsonl` | 135491 | `da8722c0fb07e36d076542bd9d5303f3be9044c081d62ba3f516dd18ba6688e7` |
| `preflight.json` | 1794 | `18e44633d43e5adb3da9a9f5558016ec7e5dd6b577134d58b7d982059ceec6d5` |
| `start.json` | 698 | `5ca7dbf5e99b13cab4d5174117ee25ddbbefdfabb0be6a48f6d63f167edc1a79` |
| `result.json` | 581 | `0adcd3ad093bfd8443fcadad13e5d9513a5d4393d2af92c56e0272609707c970` |
| `inputs-before.json` / `inputs-after.json` | 237277 each | `023cd567a2dc14cec7664d370fc467ceb6d03374bc30f94fca6830f1cb2c272c` |
| `cleanup.txt` | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `cleanup-final.json` | 1135 | `beff5124a83073843b471a68beee367a5391e78f7951ce7b07c5d6bf0c1fa919` |

A1 and A2 retain the prior 138-case focused evidence and the 17 passing owned
cases in this attempt. Required full-check completion is **not verified**.
The contract prohibits an automatic retry after a guard stop. Lead scheduling
amendment 4487 also holds native publication until explicit release. This task
therefore requires a lead resource/recovery decision before further heavy work
or submission; it does not weaken tests or change unrelated archive code.

## Fresh admitted canonical after T-1427: passed

Lead admission 4616 authorized one author check after the authoritative main
`b48db304` pass. Attempt e2-a4 recovered clean integrated revision
`ecd083098983dc7d4ca705648eeb36970c9b068e`, containing T-1427, and reviewed
the whole owned diff. All five owned files matched the previous implementation
and report hashes. The existing Python 3.14.7 environment was usable; 31 installed
locked package versions matched (Windows-only colorama was absent). No install,
focused repeat, environment/configuration change or source/test edit occurred.

The checkout was
`/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1367-e2-a4`
on actual R1002, `10.211.59.139-vpn.dhcp.yndx.net`. Historical ignored logs and
the independent oracle staging were unavailable in this fresh checkout. Their
committed historical report above is preserved; those bytes were not recreated
and their recovery is not claimed. A fresh 4,842-byte guard was extracted exactly
from the committed `docs/evidence-verifier-peak-memory.md` appendix, with SHA-256
`2485ada3ab865a9f6803cf28e75bb925b8b1cfe1b90ed6ecc906fd07fad80ded`.

Fresh numeric process preflight at `2026-11-27T02:05:53.963604Z` found no heavy
job and 690,274,304 bytes in the PID-deduplicated physical runner 27403 tree.
The guard repeated preflight at `02:06:03.729334Z`: no heavy job and
764,313,600 bytes, below the exact 2,000,000,000-byte idle limit. Session was
29419, guard PID 99122, check PID/process group 99127, uv 99133 and pytest 99134.

The single unfiltered `bash scripts/check.sh` ran from
`2026-11-27T02:06:03.729763Z` to `02:15:46.076538Z` and exited **0**;
the guard also exited **0**. Ruff passed and **all 5,286 tests passed**, including
all 17 owned regressions, in 570.21 seconds (external wall 582.3461293750443
seconds). One upstream Starlette/httpx deprecation warning was reported.
The formerly failing gzip portability phase and the verifier memory tests passed.

Across 1,063 snapshots, sampled job RSS peaked at **5,644,140,544 bytes** and
the PID-deduplicated runner/job union at **6,320,701,440 bytes**, below the exact
7,000,000,000/8,000,000,000-byte guard thresholds. Configured polling was
0.5 seconds. The 1,062 actual gaps were minimum 0.5332365420181304, median
0.5446419790387154, nearest-rank p95 0.5492236251011491, p99
0.5909002090338618 and maximum **2.808178958017379 seconds**; **one gap exceeded
one second**. This scheduling/monitoring deviation is retained: these are sampled
maxima, not continuous memory bounds. No threshold stop or automatic retry occurred.

All **1,636 tracked file hashes and HEAD matched** before and after the run,
and were independently rechecked before this documentation-only update.
The guard's terminal cleanup was empty. An independent full numeric process
snapshot at `2026-11-27T02:16:07.894032Z` found no sampled job PID, guard PID
99122 or member of check process group 99127 remaining.

Fresh ignored artifacts are under
`data/baseline-public-error-check/a4-preparation/author-canonical/`:

| Record | Bytes | SHA-256 |
| --- | ---: | --- |
| `check.log` | 16879 | `6faae2cc12c7ebe335af9ace259b20c50d3db88ca2d91ed42358905a8eecab51` |
| `memory.jsonl` | 252909 | `ca3fefbe78d9429d70c227f30f19ec745ad887c804b2a4829853c3beb80f2305` |
| `preflight.json` | 1587 | `3dcc111790b75826bfdd9a7bb923a7ea7dbdabd55bc81c4186299a75ab610bb9` |
| `result.json` | 27549 | `d4aefc4e3a71937a1c28a0595d3eddeab8619f67506d266a9b84345a76ee45e8` |
| `frozen-before.json` / `frozen-after.json` | 204740 each | `37194a8a860e413a7d7af9a2134c310351b847658b658b7d5a1f1d4c51b37175` |
| `gap-summary.json` | 187 | `9cec0638fb29a39a5d1c09ea1aafdc34e876b3682735644b08c3af08dbdc6836` |
| `cleanup.json` | 1846 | `7649ef0cdf692842f8e9c61f2a50cc8242c7f2b25b709aa8278a5a69a838eb02` |
| `cleanup-independent.json` | 1868 | `4d3c59694260eca42dc41dfb006391df42b6ccb2d4f5542fc7fd7fc370dca1d9` |

A1 and A2 now also have the successful full-suite evidence above. Publication
remains explicitly held by the contract: actual Claude T-1429 review, new native
admission and this task's actual other-vendor review remain external gates.
Author validation does not authorize submission or acceptance.

## Attempt e2-a5: awaiting check timeout repair

At `2026-11-27T07:57:09Z`, the branch was clean at `7fa6cb2` and a fresh
`git fetch origin` followed by `git merge origin/main` reported already up to
date with main `b48db304`. The complete five-file task diff was reviewed against
the contract; `git diff --check` passed. Production code and all 17 owned test
cases remain unchanged from the passing check above. No new test run, dependency
installation or artifact recovery is claimed in this attempt.

The current task objective and lead rules 5424/5459 supersede the historical
publication holds above: after merging current main, run `bash scripts/check.sh`
once and submit. The newer standing rule 5525 adds an external timeout blocker:
the hub stops checks after 600 seconds, while the expanded suite takes about
660 seconds. T-1443 owns the performance repair; it is ready and unassigned,
and has not merged. Rule 5525 directs this task to finish available work and
block with reason `waiting on T-1443` until that repair merges. Accordingly this
attempt does not launch a redundant full check or submit under the known blocker.

Next: once T-1443 merges and this task is unblocked, fetch and merge current
`origin/main`, review the resulting task diff, run `bash scripts/check.sh` once,
and submit with A1/A2 evidence if it passes. Do not modify the shared check,
other tests or the independent T-1364 oracle to address that external blocker.

## Attempt e2-a6: current-main check passed

T-1443 merged as main `71407baa424a39de439587513b9861fa43a1a8d1`.
This attempt normally fetched and merged it into the task branch as
`53f9523468cde4ebdfad5ae8070ca77b2a0408d4`. The current contract and latest
lead rules 5424/5459/5645 supersede the historical scheduling/publication holds.
`bash scripts/install.sh` passed with the updated committed lock, installing
pytest-xdist 3.8.0 and execnet 2.1.2. The full five-file task diff was reviewed
against A1/A2, and `git diff --check` passed. No production or test changes were
needed in this attempt.

One unfiltered `/usr/bin/time -p bash scripts/check.sh` at integrated `53f9523`
exited **0** on macOS with Python 3.15.0. Ruff passed and **all 5,288 tests
passed**, including all 17 owned regressions, with three xdist workers. Pytest
reported 601.34 seconds; the external time command reported real 567.31 seconds,
user 872.87 seconds and sys 72.57 seconds. Both reported timings are retained
without treating them as interchangeable. Three worker-local upstream
Starlette/httpx deprecation warnings were reported. The slowest phase was the
complete historical gzip portability check at 464.14 seconds; it passed.

A1 is verified through the actual HTTP TestClient entry point for metadata and
raw-original PermissionError redaction, empty unavailable responses and recovery
on the same client. A2 is verified by the owned OS/decode/malformed-cache cases,
ordered manual/automated provenance controls, byte-preservation assertions and
adapter recovery within that complete passing suite. No frozen inputs, shared
check scripts or independent oracle assertions were changed, and no server was
left running. Historical ignored artifacts remain unavailable in this checkout;
their recovery is not claimed. This documentation-only update records the
successful current-main validation for submission.
