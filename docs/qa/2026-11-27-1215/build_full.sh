#!/usr/bin/env bash
# README's documented full-catalogue build over the verified data/feed.xml, then smoke.
set -euo pipefail
cd "$(dirname "$0")/../../.."
D=docs/qa/2026-11-27-1215
uv run --offline --no-sync python "$D/verify_feed.py"
start=$(date +%s)
uv run --offline --no-sync python -m search.build data/feed.xml > "$D/build-full.log" 2>&1
echo "exit=$? seconds=$(( $(date +%s) - start ))" >> "$D/build-full.log"
bash scripts/demo.sh --smoke > "$D/smoke-full.log" 2>&1
echo "exit=$?" >> "$D/smoke-full.log"
tail -2 "$D/build-full.log"
tail -1 "$D/smoke-full.log"
