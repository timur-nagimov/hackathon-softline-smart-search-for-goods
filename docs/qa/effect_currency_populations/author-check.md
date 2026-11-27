# T-1392 author validation: passed; publication pending

Interface: this audit adds four synthetic population/financial-scenario tests and
their evidence. Production APIs and shared contracts are unchanged. Preserve the
original test/input/evidence commits `84b768a668e464911f443a8d882a59c4475c5c8e`
and `838b6f3e2b3feef015ef7922c7471c2a74651f12`.

## Admitted check

Lead releases #4817/#4818 authorized exactly one author check on actual R1002 after
T-1312's terminal result and verified cleanup. Attempt A-1500 ran on
`Mike Moiseev MacBook Pro` / `Mike-Moiseev-MacBook-Pro`, hostname
`10.211.59.139-vpn.dhcp.yndx.net`, cwd
`/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1392-e2-a3`.
Existing Python 3.14.7, uv 0.13.10, Ruff 0.17.6 and pytest 9.2.0 were used.
No installation or environment/configuration change was made.

Frozen clean HEAD: `65b616a3fb1d81ce5631b6665587b35f2d1b4552`, containing normal
merge `567881371f2b9ffa77a84f623ff5af00f9347810` of main
`b48db3049e34558dcd76aeeca7901a9d6ebcee9e`. A normal merge of the available
`origin/main` again reported `Already up to date`. All 15 recovered file pins and
all six original audit files matched. The whole eight-file owned diff was read.

Fresh all-host numeric process preflight at 04:06:06.802657Z found 751 processes,
runner root 27403, no heavy job, and 558,727,168 B of PID-deduplicated runner RSS.
The exact committed T-1427 R1002 guard was extracted without edits: 4,842 bytes,
SHA-256 `2485ada3ab865a9f6803cf28e75bb925b8b1cfe1b90ed6ecc906fd07fad80ded`.
Its immediate preflight at 04:06:17.389909Z also found no heavy job and
640,319,488 B of runner RSS. Fresh ignored outputs:
`data/effect-currency-check/author-a1500/`.

```text
.venv/bin/python data/effect-currency-check/guard.py author-a1500 bash scripts/check.sh
Ruff: All checks passed!
pytest: 5273 passed, 1 warning in 592.06s (0:09:52)
guard exit: 0; guard reason: null
```

The warning is the existing Starlette TestClient/httpx deprecation. The unfiltered
command ran 2026-11-27T04:06:17.390340Z–04:16:21.492970Z; monitored wall time was
604.1018225 s. There was no extra focused run, retry, full-feed measurement, new
audit case, production edit or financial claim in this continuation.

## Freeze, sampling and cleanup

All 1,642 tracked file hashes and HEAD were identical before/after the check.
Both freeze JSON files have SHA-256
`cdef3b2c524d2960333418706619f4eb2642c5db99bd2668ccb04630d54aab2e`.
The 7e9 B job / 8e9 B runner-union guard did not fire. **Sampled** maxima were
5,594,136,576 B for the job and 5,993,381,888 B for the runner union.

Configured polling was 0.5 s, with 1,098 snapshots. Actual snapshot gaps in seconds:

| Minimum | Median | p95 | p99 | Maximum | Count > 1 s |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0.535670 | 0.546854 | 0.554624 | 0.593499 | 3.250309 | 1 |

The p95/p99 values use the nearest-rank method. The single gap over one second was
elapsed 505.818510–509.068819 s. This scheduling deviation is retained, rather
than treated as a continuous memory bound. Preflight and terminal snapshots plus
the sampled runner-union scope do not prove absence of every possible short-lived
overlap between samples. No automatic rerun followed the completed check.

Guard cleanup found no remaining observed job process/group. An independent
complete all-host numeric process readback at 04:16:24.854126Z checked all 178
observed job PIDs and descendants, job PGID 31250, and guard PID/group 31246:
remaining `{}`. The final cleanup JSON SHA-256 is
`1c960fabefa9473d64c4ea263368cb9450d04253b50c5bad8e6385968c3151f3`.

[author-check.json](author-check.json) records exact pins, all observed job IDs,
preflight/cleanup details, gap statistics, sampled maxima and every raw evidence
file's byte count and SHA-256. The original raw outputs remain under the ignored
run directory. Durable byte-preserving gzip copies of the complete
[check log](author-check-check.log.gz) and
[memory trace](author-check-memory.jsonl.gz) are committed beside this report;
their uncompressed hashes are in the JSON manifest. The original audit files and
historical evidence remain unchanged.

## Acceptance evidence and remaining gates

evidence A1: the unfiltered check passed the independent 12-row currency ledger
and public population/effect/real CLI assertions: seven SKUs partition into one
known, four unknown and two conflicts; independent positive EUR evidence rejects
with CLI exit 2 and empty stdout, without supplied FX rates or a combined total.

evidence A2: the same check passed the single 37.5 RUB eligible-price case and
zero-eligible case: finite modeled bounds or reasoned null revenue, visible
assumptions, byte-identical source/index inputs and unchanged parsed model records
after success/rejection.
These tiny synthetic cases do not establish measured customer financial effect
or current catalogue quality.

This author pass permits documentation evidence and handoff only. The formal
contract still prohibits submit, native push and main-check triggers until the
remaining external gates are resolved.

gap: actual Claude T-1429/account review remains required.
gap: this task's actual other-vendor review remains required; verify runtime vendor.
gap: new native placement/publication admission remains required from the lead.
