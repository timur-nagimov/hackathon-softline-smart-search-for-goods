#!/usr/bin/env bash
# Usage: bash t1530-scratch/gc_subset.sh <GC_MODE>
cd "$(dirname "$0")/.."
export GC_MODE="$1"
export PYTHONPATH=t1530-scratch
uv run --offline --no-sync pytest -q -p no:xdist -p gcplugin \
  tests/test_deployed_api_root_audit.py tests/test_understand_fractional_duration.py \
  tests/test_api_query_transport.py tests/test_unavailable_identity_retrieval.py \
  tests/test_api.py tests/test_cli_index_diagnostics.py 2>&1 | tail -1
