#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
# The entry point prints its actual address and the scenario, including custom ports.
exec uv run --offline --no-sync demo "$@"
