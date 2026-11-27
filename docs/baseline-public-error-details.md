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
