# Current main executor incident: 743d1c8

T-1355 records the current main-check failure on **2026-11-26 UTC**. The
investigation was performed on 2026-11-27 local time (Europe/Moscow). This is an
operator handoff, not evidence that the runner has been repaired. T-1316 and
T-1337 remain historical operator records.

## Exact current failure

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

## Actual runner selection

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

## Operator action and completion gate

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

## Validation and remaining acceptance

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
