#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
# Install once with install.sh; checks never resolve or download dependencies.
uv run --offline --no-sync ruff check .
# Pytest exits 5 when no tests are collected, and set -e preserves that failure.
uv run --offline --no-sync pytest "$@"
