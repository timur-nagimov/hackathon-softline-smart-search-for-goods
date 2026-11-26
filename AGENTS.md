# hackathon-softline-smart-search-for-goods

SPEC.md is the source of truth: it says what to build. The originals it was made from are in docs/spec/.

## Stack

Python 3, managed with uv (pyproject.toml); tests with pytest; ruff when configured.

## Where things go

- `src/<package>/`: the application code; `tests/`: the pytest tests.
- `pyproject.toml`: the dependencies (`uv add <package>`) and the tools' settings; `uv.lock` is committed.
- A `demo` entry under `[project.scripts]` is what `scripts/demo.sh` runs.
- `scripts/`: the three commands below. `docs/`: notes, and the spec's originals in `docs/spec/`.

## Commands

- `bash scripts/install.sh`: installs the dependencies. The runner runs it before agents start.
- `bash scripts/check.sh`: the linters and the tests. It must pass before you submit.
- `bash scripts/demo.sh`: shows the product as a person would see it.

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
