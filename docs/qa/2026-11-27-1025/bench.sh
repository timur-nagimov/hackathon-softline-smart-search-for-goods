#!/usr/bin/env bash
# AC-8/AC-17 component benchmark on the built full index (warmed, in-process).
set -u
cd "$(dirname "$0")/../../.."
D=docs/qa/2026-11-27-1025
start=$(date +%s)
uv run --offline --no-sync python -m search.bench --index data/index --output "$D/full-bench.json" \
  > "$D/bench-full.log" 2>&1
echo "exit=$? seconds=$(( $(date +%s) - start ))" >> "$D/bench-full.log"
tail -3 "$D/bench-full.log"
