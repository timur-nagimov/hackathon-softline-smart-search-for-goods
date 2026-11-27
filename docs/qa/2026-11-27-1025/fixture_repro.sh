#!/usr/bin/env bash
# Reproduce the defect queries on a README-style fixture index built into data/fixture-index:
#   uv run --offline --no-sync python -m search.build tests/fixtures/feed_sample.xml \
#     --output data/fixture-index
set -u
cd "$(dirname "$0")/../../.."
export SEARCH_INDEX_DIR=data/fixture-index
uv run --offline --no-sync python docs/qa/2026-11-27-1025/probe_api.py fixture-defect-repro.json \
  "windows 10 pro" "drweb" "dr.web на 1 год" "kasperski" "kaspersky" "антивирус, не касперский" \
  "аналог teamviewer" "замена microsoft office" "МойОфис или Р7-Офис" "межсетевой экран" "офис" \
  2>/dev/null
