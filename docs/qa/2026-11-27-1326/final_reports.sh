#!/usr/bin/env bash
# Rerun the real report entry points on the final merged main; earlier outputs stay intact.
set -u
cd "$(dirname "$0")/../../.."
D=docs/qa/2026-11-27-1326
run() {
  name="$1"; shift
  start=$(date +%s)
  uv run --offline --no-sync "$@" > "$D/$name.log" 2>&1
  result=$?
  echo "exit=$result seconds=$(( $(date +%s) - start ))" >> "$D/$name.log"
  printf '%s: ' "$name"; tail -1 "$D/$name.log"
}
run final-eval-full python -m search.eval --split test --index data/index --feed data/feed.xml \
  --output "$D/final-full-metrics.md" --json-output "$D/final-full-metrics.json"
run final-analytics-full python -m search.analytics --index data/index \
  --metrics "$D/final-full-metrics.json" --output "$D/final-analytics-full.html"
run final-analytics-full-events python -m search.analytics --index data/index \
  --metrics "$D/final-full-metrics.json" --events "$D/audit-events.jsonl" \
  --output "$D/final-analytics-full-events.html"
run final-analytics-missing-events python -m search.analytics --index data/index \
  --metrics "$D/final-full-metrics.json" --events "$D/no-such-events.jsonl" \
  --output "$D/final-analytics-missing-events.html"
run final-analytics-bad-index python -m search.analytics --index "$D/no-such-index" \
  --output "$D/final-analytics-bad-index.html"
run final-business-full python -m search.agent.business --events "$D/audit-events.jsonl" \
  --index data/index --out "$D/final-business"
run final-business-missing python -m search.agent.business \
  --events "$D/no-such-events.jsonl" --index data/index --out "$D/final-business-missing"
run final-bench-full python -m search.bench --index data/index --output "$D/final-full-bench.json"
