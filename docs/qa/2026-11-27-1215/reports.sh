#!/usr/bin/env bash
# Documented report CLIs on the built full index: analytics (with and without the audit's
# mock events), business agents, evaluation and benchmark; invalid inputs as a user might type.
set -u
cd "$(dirname "$0")/../../.."
D=docs/qa/2026-11-27-1215
run() {
  name="$1"; shift
  start=$(date +%s)
  uv run --offline --no-sync "$@" > "$D/$name.log" 2>&1
  echo "exit=$? seconds=$(( $(date +%s) - start ))" >> "$D/$name.log"
  printf '%s: ' "$name"; tail -1 "$D/$name.log"
}
run eval-full python -m search.eval --split test --index data/index --feed data/feed.xml \
  --output "$D/full-metrics.md" --json-output "$D/full-metrics.json"
run analytics-full python -m search.analytics --index data/index --metrics "$D/full-metrics.json" \
  --output "$D/analytics-full.html"
run analytics-full-events python -m search.analytics --index data/index \
  --metrics "$D/full-metrics.json" --events "$D/audit-events.jsonl" \
  --output "$D/analytics-full-events.html"
run analytics-missing-events python -m search.analytics --index data/index \
  --metrics "$D/full-metrics.json" --events "$D/no-such-events.jsonl" \
  --output "$D/analytics-missing-events.html"
run analytics-bad-index python -m search.analytics --index "$D/no-such-index" \
  --output "$D/analytics-bad-index.html"
run business-full python -m search.agent.business --events "$D/audit-events.jsonl" \
  --index data/index --out "$D/business"
run business-missing python -m search.agent.business --events "$D/no-such-events.jsonl" \
  --index data/index --out "$D/business-missing"
run bench-full python -m search.bench --index data/index --output "$D/full-bench.json"
