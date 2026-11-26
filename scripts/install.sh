#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
# Installs the dependencies. The runner runs it before agents start (.agflow/config.json).
if [ ! -f pyproject.toml ]; then
  echo "no pyproject.toml yet: nothing to install"
  exit 0
fi
uv sync
