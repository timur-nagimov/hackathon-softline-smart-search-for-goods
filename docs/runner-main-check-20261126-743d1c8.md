# Main executor incident and recovery: 743d1c8 / b90c404

T-1355 records the current main-check failure on **2026-11-26 UTC**. The
investigation was performed on 2026-11-27 local time (Europe/Moscow). This is an
operator incident and recovery record. The operator subsequently corrected the
selected uv; current-main hub verification remains outstanding. T-1316 and
T-1337 remain historical operator records. Earlier observations below retain
their original SHA and attempt identity.

## Original failure: 743d1c8

Read-only SQLite inspection of
`/Users/mikemoiseev/.agflow/runner/runner.db` found the latest local
`check_main` command below. The connection used SQLite URI `mode=ro`.

| Field | Observed value |
| --- | --- |
| Runner | R-1002, configured name `agflow-allorak-mac` |
| Command ID | `2-R-1002-1008` |
| Main SHA | `743d1c8e691b99a36ba1d5fbc91d41f89fb6f832` |
| Started | `2026-11-26T21:42:34.996Z` |
| Finished | `2026-11-26T21:42:42.992Z` |
| Journal state | `done` |
| Check command | `bash scripts/check.sh` |
| Check status | `failed` |
| Check `durationMs` | `45` |
| Dependency preparation | `bash scripts/install.sh` exit 101 |
| Check exit | 101 |

The journal's 45 ms is the check duration, not the entire approximately eight
seconds between command start and finish. Its exact failure tail is:

```text
thread 'main2' (24792621) panicked at /Users/runner/.cargo/registry/src/index.crates.io-1949cf8c6b5b557f/system-configuration-0.6.1/src/dynamic_store.rs:154:1:
Attempted to create a NULL object.
note: run with `RUST_BACKTRACE=1` environment variable to display a backtrace

thread 'main' (24792620) panicked at /Users/runner/work/uv/uv/crates/uv/src/lib.rs:2646:10:
Tokio executor failed, was there a panic?: Any { .. }
The check exited with code 101.
The dependencies could not be prepared (bash scripts/install.sh exited with code 101). The check ran anyway.
```

This reports a uv initialization failure before pytest, with no failing Python
test node. The dependency preparation and check both failed. The system's
T-1355 messages #3627/#3628 report the same SHA and failure.

## Original runner selection (attempt e2-a1)

Bounded inspection used `hostname`, `pwd`, `uname -mrs`, `command -v uv`,
`uv --version`, `python3` interpreter metadata, and selected fields from
`runner.json`. No credentials or complete configuration were printed.

| Field | Observed value |
| --- | --- |
| Hostname | `10.211.59.139-vpn.dhcp.yndx.net` |
| OS | Darwin 25.3.0 arm64 |
| Workspace | `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1355-e2-a1` |
| Worker HEAD and local `origin/main` | `743d1c8e691b99a36ba1d5fbc91d41f89fb6f832` at initial inspection |
| Config | `/Users/mikemoiseev/.agflow/runner/runner.json` |
| Persisted `checkMinutes` | 10 |
| `capturedPath` selected uv | `/Users/mikemoiseev/.local/bin/uv` |
| Selected uv version | `0.9.27 (b5797b2ab 2026-01-26)` |
| Separate installed uv | `/Users/mikemoiseev/.agflow/bin/uv` |
| Separate uv version | `0.13.10 (e3e7c1eac 2026-11-24 aarch64-apple-darwin)` |
| `capturedPath` selected `python3` | `/opt/homebrew/bin/python3`, Python 3.14.7 |
| Resolved shell `python3` executable | `/opt/homebrew/opt/python@3.14/bin/python3.14` |
| `capturedPath` selected `python` | absent |
| Task `.venv` | absent |
| `.python-version` | absent |

The persisted PATH contains `/Users/mikemoiseev/.local/bin` and does not contain
`/Users/mikemoiseev/.agflow/bin`. Resolving executable names against the entire
captured PATH with `shutil.which(..., path=capturedPath)` selected the old uv.
The worker shell selected the same uv. `VIRTUAL_ENV`, `UV_PYTHON`,
`UV_PYTHON_DOWNLOADS` and `UV_OFFLINE` were unset in the worker shell. These shell
facts do not establish the interpreter that a successful uv preparation would
choose; no successful preparation or environment was available in this attempt.

## Source and historical controls

`git diff 743d1c8^1 743d1c8 --name-status` shows only:

- `src/search/feed.py`: reject nested scalar XML markup;
- `tests/test_feed_nested_scalar_rejection.py`: new parser regressions;
- `docs/feed-nested-scalar-rejection.md`: evidence.

The same comparison for `scripts/install.sh`, `scripts/check.sh`,
`pyproject.toml`, `uv.lock` and `.agflow/config.json` is empty. The reviewed merge
timing does not identify a source change capable of causing the recorded uv
panic. The existing [parser evidence](feed-nested-scalar-rejection.md) records
an R-1001 author canonical on frozen `e8851b5` with ruff clean, 4944 tests passed,
one dependency warning and exit 0. That historical author result does not make
the current R-1002 main check green.

The same read-only local journal contains these earlier failures:

| Command ID | SHA | Started UTC | Check ms | Result |
| --- | --- | --- | ---: | --- |
| `2-R-1002-690` | `b999d8d2ad4c9fec87e38d81c565ca14fb4d8adf` | `2026-11-26T20:47:33.632Z` | 37 | Same uv panic, install/check 101 |
| `2-R-1002-652` | `d8dc7733d24b7b4d45601cdfde0d28ab91d967f9` | `2026-11-26T20:44:58.218Z` | 36 | Same uv panic, install/check 101 |
| `2-R-1002-454` | `4b8802592142202ccbb9726b068a3e3806ba2522` | `2026-11-26T19:50:04.974Z` | 67 | Same uv panic, install/check 101 |

T-1316 notes report a controlled old/new uv comparison: old uv exited 101;
the dedicated uv 0.13.10 completed locked preparation under the production
sandbox policy. A separate controlled full check passed all 4560 pytest cases
but was killed at 600.17 seconds, so it was **not** a successful executor check.
These are attributed historical results, not experiments repeated by T-1355.
T-1337 independently recorded the same persisted uv selection and ten-minute
budget. A prior main pass on R-1001, including `78b4dbb` in system #3454, does
not establish R-1002 remediation or a passing check on current `743d1c8`.

## Original operator handoff and completion gate

The project owner reserved runner configuration to the AgFlow operator in
T-1316. T-1337 message #3183 preserves the concrete procedure from
#2931/#2993/#2996. T-1355 has not performed any of these changes:

1. Preserve the exact original `capturedPath` privately. Drain R-1002 and wait
   until all attempts, pushes and main checks are idle; then stop the runner.
   Its configuration is read at startup, and setup refuses locked edits.
2. Through the supported runner setup, select the already installed
   `/Users/mikemoiseev/.agflow/bin/uv` by prepending only its directory to the
   original captured PATH. The historical handoff specifies
   `setup --yes --no-service` with `SHELL=/bin/sh` and that PATH, followed by
   runner installation and undrain. Preserve runner identity, vendor and
   capacity; verify the intended PATH prefix change. Operator tooling/version
   compatibility must be confirmed before executing this historical procedure.
3. Assess the supported check-time allowance separately. The persisted
   ten-minute limit remains a second concern because the prior controlled
   full run was killed at 600.17 seconds. Fifteen minutes was a historical
   trial suggestion, not a measured guarantee of sufficient headroom for the
   current suite. Do not alter the repository's check or tests to fit it.
4. In the actual executor, verify selected uv/Python, successful locked install,
   and one admitted full unfiltered `bash scripts/check.sh` exit 0 on the
   exact current main. Obtain authoritative hub `main.checked` evidence with
   SHA, runner, timestamp and passed status. A worker-shell success or old
   R-1001 main pass cannot satisfy this gate.

Rollback uses the same drain/idle/stop conditions and restores the exact original
PATH via supported setup/install/undrain, together with any operator-owned
timeout setting that was changed. Do not restart active jobs. Historical
#3183 also warns that the staged RAM-guard runner protocol required a hub
upgrade acknowledgement; this investigation did not verify current protocol
compatibility and does not authorize activating a staged binary.

T-1316's tool/source investigation found no supported force/requeue of a
terminal same-SHA main result. The operator must confirm current tooling before
choosing a supported validation path. Preserve the recorded failure; use an
independent authorized check and a normal genuine subsequent merge/hub check
where appropriate. Do not manufacture a source commit or edit events to trigger
a green result. This documentation records the incident and is not a claimed
runner remedy.

## Original validation (attempt e2-a1)

T-1355 performed only bounded read-only diagnostics, wrote this incident report
and reviewed its diff. No install, full suite, reduced suite, alternate-uv
reproduction or product entry point was launched. The amended contract and
lead #3640 explicitly prohibit a canonical retry while the operator condition
is unresolved and T-1323 holds R-1002's admitted heavy slot.

- **A1: not verified.** Exact current-main executor evidence is failed with
  install/check exit 101. A successful actual current-main canonical and hub
  confirmation remain required from the operator. No completion claim is made.
- **A2: verified by the task diff.** The only changed path is this incident
  report. No tests were removed, edited or skipped, and no runtime, dependency,
  check, install, hub or runner settings changed.

Recheck the newest main SHA and authoritative result after maintenance; this
report's exact SHA remains the historical incident identity if main advances.
The local SQLite journal alone is not a global hub event readback. Current hub
failure attribution comes from system #3627/#3628 and the lead's confirmation;
no newer authoritative main pass was available during this investigation.

## Latest main failure: b90c404

The lead's #3705 confirms authoritative hub `main.checked` event **18934** at
`2026-11-26T21:52:38.821Z`: main
`b90c404f9b9f756b3f0a9c90e27d14eb5cc9887f`, runner R-1002, **failed**.
Attempt e2-a2 independently read the local SQLite journal using `mode=ro`:

| Field | Observed value |
| --- | --- |
| Command ID | `2-R-1002-1033` |
| Started | `2026-11-26T21:52:32.964Z` |
| Finished | `2026-11-26T21:52:38.787Z` |
| SHA | `b90c404f9b9f756b3f0a9c90e27d14eb5cc9887f` |
| Check | `bash scripts/check.sh`, failed, 42 ms |
| Install / check exits | 101 / 101 |
| Failure | Same SystemConfiguration NULL-object / Tokio panic before pytest |

This supersedes 743d1c8 as the latest observed main failure. Neither the local
journal's successful command delivery (`ok: true`) nor its terminal `done` state
means the contained check passed. The failed check status is explicit.

## Operator repair and readiness (attempt e2-a2)

Operator A-1190 supplied the repair procedure in #3757, expanding the repair
reported in #3727. These are attributed operator actions, not worker changes:

1. Drain with `agflow runner drain`; verify the coordinated maintenance window.
2. Stop through `agflow runner stop` with normal handoff and service removal.
3. In the stopped service configuration, atomically prepend
   `/Users/mikemoiseev/.agflow/bin` to the prior `capturedPath`, retain mode 0600
   and all other properties. The operator reports this avoided login-shell
   reordering of `python3`.
4. Install the existing protocol-4 service with
   `~/.local/bin/agflow runner install`, verify online PID 27403 started at
   `2026-11-26T22:51:26.650Z`, then `agflow runner undrain`.

The operator reports no AgFlow version or `checkMinutes` change. This records
the actual repair; it does not claim the historical setup proposal above was
executed. Workers retain no authority to modify the service or configuration.

In #3751, the operator reports a post-repair stock `mainCheckEnv` + `PrepSandbox`
control on b90c404 using the actual service configuration and captured PATH,
real project tools path, a disposable clone/cache and zero network:

- Sandbox `command -v uv`: `/Users/mikemoiseev/.agflow/bin/uv`, version 0.13.10.
- Unchanged stock `scripts/install.sh` and committed lock: exit 0 in 832 ms,
  CPython 3.14.7, 32 packages resolved and 31 installed.
- Offline imports of `search`, `fastapi`, `lxml`, `pytest`, `pymorphy3`: exit 0.
- An initial offline fixture lacked the PyYAML cp314 wheel; the successful
  control used a complete copied offline cache. This was dependency readiness,
  not a full suite or a hub main check.

Attempt e2-a2 made these independent bounded observations:

| Field | Observed value |
| --- | --- |
| Hostname / runner | `10.211.59.139-vpn.dhcp.yndx.net` / R-1002 |
| Task checkout | `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1355-e2-a2` |
| Integrated main | `b90c404f9b9f756b3f0a9c90e27d14eb5cc9887f` |
| Integration commit | `633ff6aefc25682810e559c77a52fb5dff981282` |
| Persisted captured PATH selected uv | `/Users/mikemoiseev/.agflow/bin/uv` |
| Worker shell selected uv | Same path; `0.13.10 (e3e7c1eac 2026-11-24 aarch64-apple-darwin)` |
| Persisted `checkMinutes` | 10, unchanged |
| Task interpreter | `.venv/bin/python`, CPython 3.14.7; `pyvenv.cfg` records uv 0.13.10 |

The worker ran `uv run --offline --no-sync python -c '...'` importing `search`,
`fastapi`, `lxml`, `pytest`, `pymorphy3` and `ruff`: exit 0. No duplicate install
was launched. The previous attempt's missing `.venv` observation does not apply
to this new checkout.

The branch retained substantive report commits 6f95367 and 0269383. After
reviewing the intervening T-1323 source/test delta, `git fetch origin` and
`git merge --no-edit origin/main` produced 633ff6a. Relative to integrated main,
the task changes only this report; it does not change or skip tests.

## Admitted integrated canonical: passed

Lead #3774 and the amended contract admitted exactly one unfiltered author
canonical on R-1002, frozen at 633ff6a, with external process-tree monitoring.
Readiness report 114d0f1 had been committed before admission arrived. The worker
temporarily detached at the exact admitted 633ff6a for the run, then returned to
the task branch after terminal success. The two commits differ only in this
report. Source, tests and inputs remained frozen throughout; no install, test
filter, retry or configuration change was used.

| Field | Observed result |
| --- | --- |
| Runner / hostname | R-1002 / `10.211.59.139-vpn.dhcp.yndx.net` |
| Frozen integrated SHA | `633ff6aefc25682810e559c77a52fb5dff981282` |
| Main included | `b90c404f9b9f756b3f0a9c90e27d14eb5cc9887f` |
| Command | `bash scripts/check.sh`, no arguments |
| Check PID / PGID | 31848 / 31848 |
| Started UTC | `2026-11-26T22:56:27.236521Z` |
| Finished UTC | `2026-11-26T23:06:08.468662Z` |
| Exact outer command wall time | 581.2375674999785 seconds |
| Ruff | `All checks passed!` |
| Pytest | 5022 passed, 1 warning, 569.58 seconds |
| Warning | FastAPI's TestClient import emits Starlette's httpx deprecation warning |
| Command exit | **0** |
| Guard stop / timeout | None |

The external monitor sampled `ps -axo pid=,ppid=,pgid=,rss=` approximately once
per second. It iteratively found descendants of service PID 27403 and of the
check PID, included the check process group, and counted the union of PIDs once
for the runner bound. An orphaned check group therefore remained covered.
It made **563 samples**. Sampled RSS peaks were **5,720,457,216 bytes** for the
check tree and **6,783,533,056 bytes** for the runner tree, below the respective
7,000,000,000 and 8,000,000,000 byte limits. RSS includes shared mappings, so
these sums are conservative rather than deduplicated physical-memory totals;
short peaks between samples are unobserved. No guard signal was sent.

The normal workspace sandbox disallowed `ps`. Only the external monitor ran
with approved process-inspection access; the actual check used the normal
workspace execution environment. The monitor was prepared before the run and
did not edit any source, tests or check scripts. It would terminate only the
check's isolated process group upon crossing a limit. Both tool sessions
terminated after the command; no server or monitoring process was left running.

Ignored local artifacts under `data/runner-recovery-check/` retain `guard.py`,
`check.log`, `samples.jsonl`, `check-pid.json`, `check-terminal.json` and
`guard-terminal.json`. The monitor's 590.9038200001232 seconds includes waiting
before check startup; it is not the command duration.

Final readback found the check PID absent (`ps -p 31848` returned no rows).
The working tree and index were clean. Git object identities for `src`, `tests`,
`scripts`, `knowledge`, `data/eval`, `web`, `pyproject.toml` and `uv.lock` were
equal at frozen 633ff6a and the report branch. In particular:

| Frozen object / retained local artifact | Identity |
| --- | --- |
| `tests` Git tree | `8ffdf987365ac6ed423ffb1b5e0f4a5d4fda6f52` |
| `data/eval` Git tree | `94ef71403daa04736de8261a1a878c1e48d469f9` |
| `uv.lock` Git blob | `60202b6842580741d9c688bf51ae41cffe46e822` |
| `check.log` SHA-256 | `c9aa787c63f40a76564c687d7b27b0de754a1ef2c9c2b2022f7bddefce09fbdb` |
| `check-terminal.json` SHA-256 | `69f0ba3f8bdfbd0683c7dd97d8bb07c44ab88526290a8f9c66f68e1386792adf` |
| `guard-terminal.json` SHA-256 | `4f0d0d672c01cd8cfed79417b61af57e848069cbf0b581395810c32d3931a310` |

The observed service `checkMinutes` remains **10 (600 seconds)**. This author
command completed 18.7624325000215 seconds below that allowance. One author
run does not guarantee executor headroom under different load, and it is not
an actual hub check. The historical 600.17-second stop and the separately
reported 601.548-second successful command remain distinct observations.
Operator A-1190 assessed this in #3907 as approximately 3.1% headroom, with
variable margin across revisions and runs. The operator proposes no timeout
change unless the stock executor itself times out; the existing operator grant
covers uv only. The worker did not alter the timeout. The next actual main-check
result remains necessary.

## Recovery acceptance and remaining main gate

- **A1: verified on the integrated author branch.** The exact unfiltered check
  above exited 0 with main b90c404 merged in. Subsequent task edits are report
  only; `git diff --quiet 633ff6a -- src tests scripts pyproject.toml uv.lock
  data/eval knowledge web` passed after returning to the task branch.
- **A2: verified by the task diff.** Only this owned report differs from main;
  no test or check/install script was edited, removed or skipped.

After successful canonical validation, the amended contract permits normal
submission/review/merge of this substantive recovery report. That merge is the
supported route to a new main check; there is no same-SHA retry or hub mutation.
Incident closure still requires the authoritative **current merged main**
`main.checked` passed event, with SHA, runner and timestamp. A local branch
pass and executable readiness alone cannot close the main gate.
