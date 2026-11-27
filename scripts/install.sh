#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
# Check-time tools are declared, never installed here: the web DOM tests execute web/app.js
# with Node.js and the TLS test generates a throwaway certificate with the openssl CLI.
if ! command -v node >/dev/null 2>&1; then
  echo "error: Node.js 18 or newer (verified with v24) is required for the web DOM tests, but 'node' is not on PATH." >&2
  echo "Install it yourself, e.g. 'brew install node' (macOS), 'apt-get install nodejs' or from https://nodejs.org, then rerun." >&2
  exit 1
fi
if ! command -v openssl >/dev/null 2>&1; then
  echo "error: an openssl CLI (OpenSSL 1.1.1 or newer, or LibreSSL 3 or newer) is required for the TLS test, but 'openssl' is not on PATH." >&2
  echo "Install it yourself, e.g. 'brew install openssl' (macOS) or 'apt-get install openssl', then rerun." >&2
  exit 1
fi
# The committed lock is the dependency source of truth, including development tools.
exec uv sync --locked --group dev "$@"
