#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
# The committed lock is the dependency source of truth, including development tools.
exec uv sync --locked --group dev "$@"
