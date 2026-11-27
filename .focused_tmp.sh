set -e
uv run --offline --no-sync ruff check .
files=$(git grep -lE "load_products|from search\.build import|search\.(bench|effect|analytics|eval|export_session|audit_reachability|agent_vocabulary|agent\.business)\b" -- tests)
echo "$files" | wc -l
uv run --offline --no-sync pytest -p xdist -n 3 --dist loadgroup --durations=5 -q \
  tests/test_models_deserialization_ownership.py tests/test_model_boundary_audit.py tests/test_skeleton.py \
  tests/test_feed_monetary_precision.py tests/test_api_context.py \
  $files > "$TMPDIR/focused.log" 2>&1 || true
tail -9 "$TMPDIR/focused.log"
dir="$TMPDIR/t1340-oracle"
mkdir -p "$dir"
git show dde7aad:tests/test_independent_serialization_isolation.py > "$dir/test_independent_serialization_isolation.py"
shasum -a 256 "$dir/test_independent_serialization_isolation.py"
git rev-parse --short HEAD
uv run --offline --no-sync pytest -q -n 0 -p no:cacheprovider --rootdir "$dir" "$dir/test_independent_serialization_isolation.py" 2>&1 | tail -1
