#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
# Install once with install.sh; checks never resolve or download dependencies.
uv run --offline --no-sync ruff check .
# Pytest exits 5 when no tests are collected, and set -e preserves that failure.
# Bound parallelism rather than using every CPU: retained-evidence tests use substantial RAM.
# Grouped archive checks share one worker; the other tests still run in parallel.
# Explicit loading also supports isolated runs with PYTEST_DISABLE_PLUGIN_AUTOLOAD=1.
uv run --offline --no-sync pytest -p xdist -n 4 --dist loadgroup --durations=40 "$@"
