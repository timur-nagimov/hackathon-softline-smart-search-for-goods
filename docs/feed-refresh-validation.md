# Raw feed refresh validation

Install the committed Python dependencies with `bash scripts/install.sh`, then run
`bash scripts/fetch_data.sh` (default destination: `data/feed.xml`). An optional first
argument selects another destination. `FEED_URL` overrides the download source; offline
tests use `file://` URLs pointing to local copies of the genuine committed fixture.

The script downloads into a sibling `DESTINATION.download.XXXXXX` temporary file.
Curl retains its redirect handling, three retries, 30-second connection timeout and
900-second transfer timeout. Before replacing the destination, the script runs:

```bash
uv run --offline --no-sync python -m search.validate_feed PATH_TO_STAGED_FEED
```

This command calls `search.feed.parse_feed`, the authoritative parser also used by
`search.build`. It reads the entire input through the streaming XML parser, including
the tail, and applies existing application/model semantics. Negative, nonfinite or
nonnumeric prices, missing required offer identity/category fields, unresolved category
references and malformed XML fail validation. Zero/missing prices retain the parser's
normal «цена по запросу» behavior. The standard inert `shops.dtd` declaration remains
accepted without loading external resources. Validation adds no separate XML rules,
file-size cap, full XML tree or serialized product copy; it retains the same grouped
products/SKUs as the application parser and creates no index or listener.

On success the command prints product/SKU counts and exits zero; only then does the
script atomically rename the sibling file over the destination and print its saved
message. On a download or validation failure the script exits nonzero, removes the
temporary download and preserves any existing destination byte for byte. A failed first
download leaves no destination file. Validation errors identify the staged path and
parser reason on stderr. An unavailable uv environment also stops publication; validation
uses the installed locked stack without downloading dependencies or falling back to a
different interpreter. Build an index separately with `python -m search.build` under uv.

Run the offline regressions with:

```bash
uv run --offline --no-sync pytest -q tests/test_fetch_data_semantic_validation.py tests/test_fixture_tools.py
```

The tests deliberately damage temporary copies of `tests/fixtures/feed_sample.xml`;
the genuine fixture, feed provenance and evaluation data remain unchanged. They compare
destination SHA-256 before/after failure, check sibling cleanup, and run the real build
CLI on the preserved source and on a successfully refreshed source. Coverage includes
nonfinite prices, missing identity/category, malformed/truncated tails, failed local
downloads, first-download failures, paths containing spaces and invocation outside the
checkout. These are fixture checks, not a full-catalog performance measurement.
