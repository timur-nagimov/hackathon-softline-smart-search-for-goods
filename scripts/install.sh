#!/usr/bin/env bash
# Sourcing exposes only the requirement check; installation is an explicit entry point.
check_requirements() {
  local node_version node_major openssl_version ssl_flavor ssl_major ssl_minor ssl_patch ssl_ok
  # Check-time tools are declared, never installed here: the web DOM tests execute web/app.js
  # with Node.js and the TLS test generates a throwaway certificate with the openssl CLI.
  local node_help="Install Node.js 16 or newer yourself, e.g. 'brew install node' (macOS), 'apt-get install nodejs' or from https://nodejs.org, then rerun."
  local openssl_help="Install OpenSSL 1.1.1+ or LibreSSL 3+ yourself, e.g. 'brew install openssl' (macOS) or 'apt-get install openssl', then rerun."

  if ! command -v node >/dev/null 2>&1; then
    echo "error: Node.js 16 or newer (verified with v16.20.2 and v24) is required for the web DOM tests, but 'node' is not on PATH." >&2
    echo "$node_help" >&2
    return 1
  fi
  if ! node_version="$(node --version 2>&1)"; then
    echo "error: Node.js 16 or newer is required, but 'node --version' failed: ${node_version}" >&2
    echo "$node_help" >&2
    return 1
  fi
  node_major="${node_version#v}"
  node_major="${node_major%%.*}"
  if ! [[ "$node_major" =~ ^[0-9]+$ ]] || [ "$node_major" -lt 16 ]; then
    echo "error: Node.js 16 or newer is required, but 'node --version' reported: ${node_version}" >&2
    echo "$node_help" >&2
    return 1
  fi

  if ! command -v openssl >/dev/null 2>&1; then
    echo "error: an openssl CLI (OpenSSL 1.1.1 or newer, or LibreSSL 3 or newer) is required for the TLS test, but 'openssl' is not on PATH." >&2
    echo "$openssl_help" >&2
    return 1
  fi
  if ! openssl_version="$(openssl version 2>&1)"; then
    echo "error: an openssl CLI (OpenSSL 1.1.1+ or LibreSSL 3+) is required, but 'openssl version' failed: ${openssl_version}" >&2
    echo "$openssl_help" >&2
    return 1
  fi
  if ! [[ "$openssl_version" =~ (OpenSSL|LibreSSL)[[:space:]]+([0-9]+)\.([0-9]+)\.([0-9]+) ]]; then
    echo "error: an openssl CLI (OpenSSL 1.1.1+ or LibreSSL 3+) is required, but 'openssl version' reported: ${openssl_version}" >&2
    echo "$openssl_help" >&2
    return 1
  fi
  ssl_flavor="${BASH_REMATCH[1]}"
  ssl_major="${BASH_REMATCH[2]}"
  ssl_minor="${BASH_REMATCH[3]}"
  ssl_patch="${BASH_REMATCH[4]}"
  if [ "$ssl_flavor" = "LibreSSL" ]; then
    ssl_ok=$(( ssl_major >= 3 ))
  else
    ssl_ok=$(( ssl_major > 1 || (ssl_major == 1 && (ssl_minor > 1 || (ssl_minor == 1 && ssl_patch >= 1))) ))
  fi
  if [ "$ssl_ok" -ne 1 ]; then
    echo "error: OpenSSL 1.1.1+ or LibreSSL 3+ is required, but 'openssl version' reported: ${openssl_version}" >&2
    echo "$openssl_help" >&2
    return 1
  fi
}

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
  set -euo pipefail
  cd "$(dirname "$0")/.."
  check_requirements
  # The committed lock is the dependency source of truth, including development tools.
  exec uv sync --locked --group dev "$@"
fi
