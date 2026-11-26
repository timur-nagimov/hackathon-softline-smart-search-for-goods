#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
# Shows the product: the demo entry under [project.scripts] in pyproject.toml.
if [ -f pyproject.toml ] && grep -Eq '^demo[[:space:]]*=' pyproject.toml; then
  exec uv run demo
fi
echo "no demo yet: add a demo entry under [project.scripts] in pyproject.toml"
