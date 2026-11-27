# Native submission and hub main-check overlap, 2026-11-27

This incident records validation provenance for SPEC §7 and AC-13. Existing
process evidence shows T-1396 native submission validation and an independent
hub main check on the same physical runner, `nagimov-timur-x` (R1001). The
author's admitted canonical check had already finished successfully. A task
reservation did not prevent the hub from starting its own check.

This is a bounded, read-only investigation by T-1425. No process polling,
installation, full check, server, process intervention, or application/configuration
change was performed for this report. The reporting checkout is on
`10.211.59.139-vpn.dhcp.yndx.net` (R1002); its hostname is not evidence about R1001.
Only this incident document is owned by T-1425.

## Source register and precision

The source identifiers below are agflow records, retrieved with `get_task` or
`search`, not external publications. Message numbers and event/submission IDs
are retained so a reviewer can retrieve the original records without depending
on this worker's workspace. Source excerpts below preserve reported values;
they are not independently collected process measurements.

| Source | Record and claim |
| --- | --- |
| E1 | T-1396 task history: author canonical on integrated commit `4816300fbf0268c2c44322b17515801e0621db66`, documentation-only submission head `f7e8420`, session 6564/root 37591, terminal and sampling evidence. |
| E2 | Message #4453, A-1456 to T-1396: lead accepted the author terminal and disclosed sampling gap; no author rerun requested. |
| E3 | Message #4462, A-1465 to T-1396: native bash 41736/pytest 41741 active at elapsed 4:08; hub bash 42638/pytest 42644 active at 1:11 on R1001. |
| E4 | Messages #4464 and #4472, A-1456 to T-1396: preserve both jobs, no kill/restart/resubmit; freeze new R1001 admissions; assess sampled native/union thresholds. |
| E5 | Message #4469, A-1465 to T-1396: timestamped, PID-deduplicated snapshot reproduced below. |
| E6 | Message #4473, A-1456 to T-1425: forwards E5 and identifies pending native event 23135 at `2026-11-27T00:48:46.684` (UTC as reported); forbids duplicate polling. |
| E7 | T-1425 messages #4480/#4481: requests for existing terminal/head/log pins and hub event details; no new measurements requested. |
| E8 | Message #4482, A-1465 to T-1425: existing author artifact paths/hashes, missing UTC capture, native still pending; no new process probe. |
| E9 | Message #4483, A-1456 to T-1425: exact native submitted SHA/event time; main event distinctions and terminal-event cutoff; no check/publication admission. |

The checked author source is identified by its full commit above. Its upstream
main was `0cc3553`; helper implementation was retained from
`4dd30cbdabdae3ea589a576f4b3481961535b88d`. E9 pins submitted head
`f7e842076c54bad1b1fcb00fb218b7518216862f`, read by the lead from the active
clone. Its durable [author validation record](https://github.com/timur-nagimov/hackathon-softline-smart-search-for-goods/blob/f7e842076c54bad1b1fcb00fb218b7518216862f/docs/platform-evidence.md)
is the source-file reference (publication availability is not verified here).
The object was unavailable to
`git show f7e8420:docs/platform-evidence.md` in this checkout, so this report does
not claim to have independently inspected that evidence file or its hashes.

## Three separate validation roles

| Role | Inputs and identity | Terminal, duration and cleanup |
| --- | --- | --- |
| Author canonical | ONE unfiltered `bash scripts/check.sh`, checked commit `4816300fbf0268c2c44322b17515801e0621db66`; session 6564, root 37591. Main `0cc3553` integrated before running. | E1/E2/E8 report ruff PASS, 5,263 pytest PASS in 563.75 s, one Starlette deprecation warning; command wall 577.4015072500006 s, exit 0, guard stop null, all tracked SHA-256 inputs equal before/after, no remaining job PIDs, session reaped, no server. Absolute UTC start/end were not captured; artifact pins follow below. |
| Native submission validation | T-1396 normal once-only submission S-1330; submitted head `f7e842076c54bad1b1fcb00fb218b7518216862f`; `submission.pending` event 23135 at `2026-11-27T00:48:46.684Z`. Bash 41736 → uv 41740 → pytest 41741. | Active in E3/E5; no terminal, duration-to-terminal, cleanup proof, independently pinned validator checkout SHA or log/hash supplied. These remain pending. |
| Hub main check | Independent hub check, bash 42638 → uv 42643 → pytest 42644, same runner parent 28926. Approximate start 00:51 UTC from process elapsed time. | Active in E3/E5. Exact main commit, event/job ID, start timestamp, terminal, total duration, log/hash and cleanup remain pending. No main PASS/FAIL inferred. |

E3 supplies simultaneous active observations; E5 supplies a second simultaneous
snapshot. Their elapsed counters both advance by 77 seconds (4:08→5:25 and
1:11→2:28). Assuming conventional second-resolution elapsed counters, E3 is
approximately 00:52:58.659 UTC. Thus the records support an observed overlap
window approximately 00:52:59–00:54:15.658965 UTC, witnessed at two observations;
they do not constitute continuous monitoring of that interval. The start-derived
possible overlap begins approximately 00:51:48 UTC (E5 minus 2:28), but no
snapshot was supplied for that exact instant. The end of the overlap is pending.
Native's event timestamp is a submission event, not a precisely observed
process-start timestamp; E5 minus 5:25 gives approximately 00:48:50.659 UTC.

E9 distinguishes hub provenance from nearby events: T-1366 merged in event 23175
at `2026-11-27T00:51:36.821Z` on R1002, reporting new main `84a1054`. That does
not prove hub PID 42638 checked that head. The preceding `main.checked` event
22934 at `00:37:32.476Z` on R1001 concerned old main `0cc3553`, so it is not a
terminal for this new job. Lead saw no new main terminal through event 23333 at
`2026-11-27T00:56:31.799Z`. This is an event-history cutoff, not proof of the
process state after the E5 snapshot. E8 still reports S-1330 pending.

### Existing author artifact pins (E8)

Reported retained directory on R1001:
`/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1396-e2-a2/data/platform-evidence-check/`.
These are producer-owned ignored artifacts, not copied or independently hashed
by T-1425; this is validation-log provenance, not a full-feed custody claim.

| File | Reported SHA-256 |
| --- | --- |
| `terminal.json` | `024c06e5b7423374fc6c93b68e178940a1b529b47e62c304bb878bf796c40113` |
| `check.log` | `9740ec857ee74ffabb968c4e1a2b69b7856a3f4428377c8169b0e88b2096ff24` |
| `snapshots.jsonl` | `d6f04233abd6284cb121afc08585e7bcf3d9eb13d91575982b66fe1f2f2aab17` |
| `inputs-before.json` and `inputs-after.json` | `79a64884268fd90d6298b5ca80f80d24f9dc813a796f8b156ab3f06a4f68be20` |

`preflight.json` and `guard.py` are also reported retained there; their hashes
were not supplied here. Preflight monotonic time was `17013.120087041`.
First/last sample monotonic times exist in the producer's snapshots but were not
included in E8. The first clock observation after the author terminal was
`2026-11-27 00:47:35 UTC`; it is not an exact exit timestamp and is not used to
invent one.

## PID-deduplicated snapshot

E5 timestamp: **2026-11-27T00:54:15.658965Z**, actual R1001. RSS is reported in
bytes. Each PID appears once in the runner union. The subtree totals are included
in that union and must not be added to it again.

| Role | PID | PPID | RSS bytes | Elapsed |
| --- | ---: | ---: | ---: | --- |
| Native bash | 41736 | 28926 | 1,982,464 | 05:25 |
| Native uv | 41740 | 41736 | 20,381,696 | 05:25 |
| Native pytest | 41741 | 41740 | 1,743,323,136 | 05:25 |
| Hub bash | 42638 | 28926 | 1,982,464 | 02:28 |
| Hub uv | 42643 | 42638 | 20,430,848 | 02:27 |
| Hub pytest | 42644 | 42643 | 1,495,891,968 | 02:27 |

| Sample scope | RSS bytes |
| --- | ---: |
| Native 41736 subtree | 1,765,687,296 |
| Hub 42638 subtree | 1,518,305,280 |
| Runner 28926 plus ALL descendants, 16 unique PIDs | 4,522,180,608 |

The other ten union PIDs reported by E5 were 21390, 21405, 21497, 28926, 35529,
35544, 35637, 44031 (observer), 44032 (`ps`), and 96498. Their individual RSS and
PPID rows were not supplied; the union total is attributed to E5, not recomputed
from an incomplete six-row table. E3's two pytest-only RSS values were
5,283,987,456 and 1,105,674,240 bytes. Their sum is not the runner union and is
not combined with the later E5 sample.

At E5 the native subtree was below 7,000,000,000 bytes and runner union below
10,000,000,000 bytes. These are sampled assessments, not continuous RSS bounds
or maxima over either active validation run. No native/hub configured monitor
period or snapshot-gap distribution was supplied. E3/E5 are ad hoc observations;
their approximately 77-second separation is not a configured polling guarantee.

For the completed author check ONLY, E1/E2 report configured polling 0.5 s,
1,071 snapshots; actual gaps min 0.526357 s, median 0.536717 s, p95 0.544052 s,
p99 0.579925 s, max 2.339755 s, with one gap >1 s. Sampled maxima were
6,797,770,752 bytes for the job and 8,026,177,536 bytes for runner+job union.
Lead accepted the disclosed gap in E2. These numbers cannot be transferred to
the native/hub runs; scheduling and `ps` latency prevent a real-time guarantee.

## Controls and future scheduling

The tools exposed to this worker allow `get_task`, `search`, `check_inbox` and
messages for evidence, `report_progress`/`write_handoff` for durable status, and
`declare_blocked` to stop this task while its admission is unavailable.
`submit` publishes a committed task and may return asynchronous pending
validation; its contract expressly prohibits resubmission while pending.
`prepare_dependencies` requests installation and is not a scheduling lock.
None of the exposed agflow tool contracts provides a physical-runner mutex,
automatic-main-check queue control, or a way to serialize native validation
against hub checks. Sending a reservation message cannot enforce such a lock.
Shell process controls could interfere with jobs but are not authorized here
and do not establish coordinator serialization. No stop/restart/retry was made.

Recommendation for a separately authorized coordinator owner: use one queue or
mutual exclusion mechanism keyed by actual physical runner for author checks,
native submission validators and hub main checks. Carry the role, task or main
event ID, exact checkout SHA, parent/root PID, UTC start/end, terminal status,
input/log hashes and cleanup through each queue entry. Hold or transfer the
reservation across native validation explicitly; do not release it merely when
the author command exits. Continue recording PID-deduplicated runner RSS and
configured/observed sampling gaps as samples. This is a recommendation, not an
implemented or verified coordinator capability.

## Acceptance and readiness

- A1: E1–E6 distinguish one completed author canonical, native S-1330 and an
  independent hub check. E5 pins the actual common host/parent and disjoint
  process chains, sample scope and witnessed overlap, with explicit timing and
  memory limitations. No duplicate author run is alleged.
- A2: The author terminal and supplied hashes are recorded as reported, with
  missing UTC timestamps explicit; both automatic terminals remain pending. Tool-control limits and
  the proposed common physical-runner queue are stated. No unauthorized
  process/source/configuration mutation occurred.

T-1425's own required `bash scripts/check.sh` has NOT run. Its contract requires
separate actual-runner canonical admission before submission and forbids heavy
starts during this investigation. New tests are likewise outside its owned
paths/non-goals. A lightweight document review does not replace the canonical
check. Readiness must be committed and handed off if admission is unavailable;
no submission or retry is authorized by this report alone. This incident makes
no full-feed, search-quality, or performance-metric claim.
