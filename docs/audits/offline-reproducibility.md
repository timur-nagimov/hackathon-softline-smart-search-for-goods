# Clean offline Python setup and smoke audit

Audit date: 2026-11-26. Task: T-1094. Scope: SPEC §4 / reproducibility portion of AC-13.

The committed install/check/demo commands reproduce successfully without a raw feed or
catalog index on the environment below. This establishes locked setup, nonempty automated
checks and one-shot landing response only. It does not establish full-catalog search quality,
latency, production readiness or a working search UI through the demo entry point.

## Pinned source and environment

Initial audited commit: `4337f2d2587cd8e0eda86dc2f99d0c16872508f5`.
Git tree: `00d5550d3da79bc4d8e75f05197441885b5c0c61`.
`uv.lock` SHA-256: `586800279ba9475ea1276fdac4a231f1fcac5dffeb5718dc7ec0886235257ead`.

- Platform: `macOS-26.6.2-arm64-arm-64bit-Mach-O`.
- Interpreter: CPython 3.13.4, selected via `/opt/homebrew/bin/python3.13`.
- uv: `0.13.8 (3d97a6aad 2026-11-12 aarch64-apple-darwin)`.
- Installed pytest 9.2.0, ruff 0.17.6. Project requires Python >=3.12.
- Cache: `/Users/nagimov-timur/.agflow/cache/uv` (existing dependency artifacts).

A separate local clone was created with
`git clone --no-hardlinks --no-checkout "$ORIGINAL" "$SOURCE"`, then
`git checkout --detach 4337f2d2587cd8e0eda86dc2f99d0c16872508f5`.
`SOURCE` was a new `source` directory inside a temporary directory under `.agflow/run/`.
The clone copied committed assets and Git objects; it did not copy the caller virtual
environment, ignored raw feed, index, baseline cache or other mutable workspace assets.
Git metadata was retained because existing tests inspect tracked files and ignore rules.

Inherited variables starting with `UV_`, `PYTHON`, `PYTEST`, `SEARCH_`, `VIRTUAL_ENV` or
`CONDA` were removed, then these values were set for all subprocesses:

```sh
export UV_OFFLINE=1
export UV_PYTHON=/opt/homebrew/bin/python3.13
export UV_PYTHON_DOWNLOADS=never
export UV_CACHE_DIR=/Users/nagimov-timur/.agflow/cache/uv
export UV_PROJECT_ENVIRONMENT="$SOURCE/.venv"
export TMPDIR="$AUDIT_TMP"
export PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
```

The fresh environment reported `include-system-site-packages = false`. No dependency or
interpreter download was permitted by uv. This was an offline uv run, not an OS-wide network
firewall test. Existing tests use local file URLs and short-lived loopback HTTP servers.
No live website or feed acquisition command was run.

## Commands and observations

| Command, run in clean source unless stated | Exit | Observation |
| --- | --- | --- |
| `bash scripts/install.sh --offline` | 0 | Resolved committed 32-package graph; installed 31 packages including editable project and dev tools. Built project locally using cached build dependencies. |
| `bash scripts/check.sh` | 0 | Ruff: `All checks passed!`; pytest: `collected 725 items`, `725 passed in 26.80s`. No skipped tests or empty collection. |
| `bash "$SOURCE/scripts/demo.sh" --smoke`, from outside checkout | 0 | HTTP/1.0 200 OK; completed in 0.553 seconds; stderr empty. |
| `bash "$SOURCE/scripts/demo.sh" --smoke --host 127.0.0.1 --port 18127`, from outside checkout | 0 | Same response; completed in 0.067 seconds with probe port already occupied; stderr empty. |

Both smoke subprocesses had a 30-second timeout and were awaited to completion. The custom
port was bound/listening in the audit parent for the entire smoke invocation, so opening a
server on the requested address would fail. After closing that guard, a fresh socket bound
port 18127 successfully. Existing `test_smoke_prints_shared_landing_response_without_binding_socket`
patches HTTPServer to fail if instantiated; the full suite passed that check and the
cross-directory script argument-forwarding test. No persistent demo server was started.

Smoke output began with:

```text
Сценарий: сервер → винда → фыекф дштгч → astra linux
HTTP/1.0 200 OK
Content-Type: text/html; charset=utf-8
Content-Length: 1329

<!doctype html>
<html lang="ru">
```

The body contained `<title>Умный поиск Softline</title>` and explicitly said:
`Сейчас доступна стартовая страница проекта. Поиск и каталог подключаются следующим этапом.`
Inspection of the installed `demo = search.demo:main` confirms it serves the starter
stdlib landing handler rather than the FastAPI search application. Therefore this successful
smoke is not evidence for SPEC F7 / AC-11 search/suggest HTTP integration. This wiring remains
outside this audit ownership; scripts and production code were not changed.

## Verification after merging origin/main

Merged `origin/main` at `66d52f8` before final verification. A **second** independent clone
and fresh environment repeated the same offline install/check procedure at:

- Commit: `813e6be4325667c995ede981eb96bdbc835e407b`.
- Git tree: `0b8ca5cba36168cf0ad0117bd85ad6ddbbc3b14b`.
- Lock SHA-256: unchanged from the initial run above.
- `bash scripts/install.sh --offline`: exit 0 (0.350 seconds).
- `bash scripts/check.sh`: exit 0; ruff clean; `collected 840 items`,
  `840 passed in 28.20s`, no skips; total command time 30.039 seconds.
- From outside the clone, `bash "$SOURCE/scripts/demo.sh" --smoke --host 127.0.0.1 --port 18128`: exit 0 (0.066 seconds), empty stderr. Port 18128 was held occupied
  during the run and rebound successfully after guard cleanup.
- Smoke stdout was byte-for-byte identical across all three runs; SHA-256 of its UTF-8
  bytes (including scenario line and trailing newlines):
  `52a73f7eec933aede96ebe15ffc020323be10bede1f998e06bafbb74ec58b485`.
- `git status --porcelain` after all commands: empty. No tracked asset/evaluation mutations.
  `data/feed.xml` and `data/index` remained absent.

All subprocesses exited before cleanup. Both temporary clones, their fresh environments,
logs and temporary test artifacts were removed after extracting this evidence. The existing
shared dependency cache and original caller environment were retained. The final audit-only
edit adds these observations; it changes no executable code, dependencies or frozen data.

## Acceptance and limits

A1: the actual locked install, ruff/pytest and demo smoke commands completed in an independent
checkout and fresh supported Python environment using the existing cache. The existing
check-script regression also exercised passing, failing, empty and lint-failing temporary
projects; empty pytest collection returns exit 5 rather than success.

A2: source and lock identities, platform, interpreter, nonempty test count, actual smoke
headers, process completion and port cleanup are recorded above. The copied checkout had
neither `data/feed.xml` nor `data/index`. Versioned fixture/evaluation assets were copied by
Git and were not relabeled as full-catalog measurements. README/pitch figures and frozen
labels remain unchanged. Full-feed download/build, complete search UI/API behavior and
website-baseline evidence were not reproduced by this audit.
