# hackathon-softline-smart-search-for-goods

SPEC.md is the source of truth: it says what to build. The originals it was made from are in docs/spec/.

## Stack

Python 3, managed with uv (pyproject.toml); tests with pytest; ruff when configured.
Node.js 18 or newer and an `openssl` CLI (OpenSSL 1.1.1+ or LibreSSL 3+) on PATH are required at check time:
the web DOM tests execute `web/app.js` with Node.js, and the TLS test generates a throwaway certificate with openssl.

## Where things go

- `src/<package>/`: the application code; `tests/`: the pytest tests.
- `pyproject.toml`: the dependencies (`uv add <package>`) and the tools' settings; `uv.lock` is committed.
- A `demo` entry under `[project.scripts]` is what `scripts/demo.sh` runs.
- `scripts/`: the three commands below. `docs/`: notes, and the spec's originals in `docs/spec/`.
- `src/search/models.py` and `docs/architecture.md` fix shared data and feature contracts. Read
  them before implementing a feature; coordinate interface changes with the shared-files owner.
- `src/search/agent/` holds the agent layer: parse, tools, verify, clarify, bundle, profiles,
  loop, business, LLM provider and telemetry. The rules pipeline remains the fast path and fallback.
  See [agent architecture](docs/agent-architecture.md) for module responsibilities; task `ownedPaths`
  determine who may edit each module. `src/search/agent/contracts.py` fixes the shared task-record,
  provider, tool, result and trace interfaces. Read it before implementing an agent module and
  coordinate interface changes with its assigned owner.
- Configure the LLM provider through `SEARCH_LLM_*` environment variables; credentials such as
  `SEARCH_LLM_API_KEY` belong only in the environment, never in committed files or recordings.
  See [LLM provider settings](docs/agent-llm.md) (T-1450) for exact supported settings.
  Without a key, or on provider timeout/error, search falls back to rules and works offline (AC-13).
  Tests use fake/replay providers without live keys or external network calls.
- `knowledge/agent_replay/` holds LLM responses for deterministic offline tests and demos.
  Commit only non-sensitive, deliberately authored demo/test recordings; never arbitrary customer
  queries, credentials or tokens. Review the recorded requests and responses before committing.
  Record explicitly during preparation, never during `scripts/check.sh`.
- `search.project_path()` resolves default data, knowledge and web assets from the checkout,
  independently of cwd. `SEARCH_PROJECT_ROOT` can override that root for a deployed wheel.
- Raw files and generated caches under `data/` are ignored; `data/eval/` remains versioned.
- Before measuring, keep a durable consumer-owned copy of the full feed/index and verify
  SHA-256 against independently supplied expected hashes. Follow [data handoff](docs/data-handoff.md):
  pin one completed generation and copy dereferenced canonical files or the complete generation;
  never depend on another worker's workspace lifetime or symlink-only copies.
- Preserve frozen evaluation queries, splits and labels; raw/cache handoffs do not authorize
  changing them. Commit evaluation provenance and reports only within assigned ownership.
- Workers change only their task's `ownedPaths`. Before modifying any shared file, including
  one-line wiring, the lead must assign ownership of that path via a task update or a separate
  curation task. Reporting a change does not authorize it.

## Commands

- `bash scripts/install.sh`: installs the dependencies. The runner runs it before agents start.
  It exits non-zero if Node.js or openssl is missing and does not install it.
- `bash scripts/check.sh`: the linters and the tests. It must pass before you submit.
- `bash scripts/demo.sh`: shows the product as a person would see it.

Install uses the committed uv lock including dev tools. Check runs ruff and pytest offline
without syncing, with pytest-xdist bounded to three workers and the 40 slowest test phases reported.
The two complete retained-archive checks share one worker to bound peak memory;
no tests collected is a failure. Check forwards pytest arguments (use `-n 0` for serial debugging).
Demo forwards arguments (`--host`, `--port`,
`--smoke`); smoke prints the landing response once and exits without starting a server.

## Definition of done

A task is done when `bash scripts/check.sh` passes and every acceptance criterion holds, and you saw it hold through
the product's real entry point: a test or a one-shot command, never a server left running.

- Try inputs of your own, not only the examples in SPEC.md and the task.
- Add or extend a test for each criterion. Never weaken, skip or delete a test to make the check pass.
- Leave no stub or TODO.
- Read your whole diff before you submit.

When SPEC.md is covered, keep improving the product until the deadline: fix defects, add tests, polish the demo, add
features.

Keep this file current: when the layout, a command or a convention changes, a curation task changes it here.
