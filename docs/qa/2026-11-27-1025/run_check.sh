#!/usr/bin/env bash
# One canonical, unfiltered project check on the merged HEAD, with wall time and exit code.
set -u
cd "$(dirname "$0")/../../.."
D=docs/qa/2026-11-27-1025
git rev-parse HEAD > "$D/check.meta"
start=$(date +%s)
bash scripts/check.sh > "$D/check.log" 2>&1
code=$?
echo "exit=$code seconds=$(( $(date +%s) - start ))" >> "$D/check.meta"
