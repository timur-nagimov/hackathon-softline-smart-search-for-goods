#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
# Web DOM tests (tests/test_web_long_query.py) execute web/app.js with Node.js; never installed here.
if ! command -v node >/dev/null 2>&1; then
  echo "error: Node.js 18 or newer (verified with v24) is required for the web DOM tests, but 'node' is not on PATH." >&2
  echo "Install it yourself, e.g. 'brew install node' (macOS), 'apt-get install nodejs' or from https://nodejs.org, then rerun." >&2
  exit 1
fi
# The committed lock is the dependency source of truth, including development tools.
exec uv sync --locked --group dev "$@"
