#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
# The project's check: the linters and the tests. A task is done only when it passes.
if [ ! -f pyproject.toml ]; then
  echo "no pyproject.toml yet: nothing to check"
  echo "agflow-check: no tests ran"
  exit 0
fi
if grep -q '^\[tool\.ruff' pyproject.toml || [ -f ruff.toml ] || [ -f .ruff.toml ]; then
  uv run ruff check .
fi
if [ -d tests ]; then
  uv run pytest
else
  echo "agflow-check: no tests ran"
fi
