#!/usr/bin/env bash
# Documented fixture build and one-shot smoke, logged for the T-1587 demo check.
set -u
cd "$(dirname "$0")/../../.."
D=docs/qa/2026-11-27-1215
SUFFIX="${1:-}"
start=$(date +%s)
uv run --offline --no-sync python -m search.build tests/fixtures/feed_sample.xml > "$D/build-fixture$SUFFIX.log" 2>&1
echo "exit=$? seconds=$(( $(date +%s) - start ))" >> "$D/build-fixture$SUFFIX.log"
bash scripts/demo.sh --smoke > "$D/smoke$SUFFIX.log" 2>&1
echo "exit=$?" >> "$D/smoke$SUFFIX.log"
tail -3 "$D/build-fixture$SUFFIX.log"
tail -3 "$D/smoke$SUFFIX.log"
