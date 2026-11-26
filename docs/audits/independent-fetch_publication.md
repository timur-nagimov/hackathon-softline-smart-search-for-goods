# Independent feed publication audit — 2026-11-26

Task: T-1317. Observation time: 20:13 UTC. Scope: SPEC F1/AC-13,
local acquisition preservation through the public shell entry point.

Observed production revision: `955b45e63fa8896894d4091d3faa5596225176c8`.
Audit tests committed in `da3edda`; fetching and merging `origin/main` after that
commit reported “Already up to date”, with main still at the observed revision.
Only the dedicated audit test and this report were changed.

## Inputs and source identity

The existing genuine catalogue fixture is a projection of the provided feed,
not a new website observation or a new full-feed acquisition. Its committed
provenance supplies the expected fixture size and SHA-256 independently of
the audit's generated copies. Each test checks both against the original.
The full original feed was neither accessed nor reconstructed.

| Unmodified repository input | Bytes | SHA-256 |
| --- | ---: | --- |
| `tests/fixtures/feed_sample.xml` | 4213999 | `33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678` |
| `tests/fixtures/feed_provenance.json` | 228334 | `c5c4e8cf36b2669fb99302ee0e4b603e889c206bd60f9edb9d290a99c2a4bfd5` |
| `scripts/fetch_data.sh` | 697 | `a2fc91c21a574978c688e355c95e9dc4fe9224c9ddb34e2fd2d5bf6bf58dfd15` |
| `src/search/validate_feed.py` | 779 | `d002d66678eef6a18474a7dba1da462d3115ea298d7f549228a93272da027d9c` |
| `src/search/feed.py` | 6415 | `6034e18304f3235d949ca5c57e19ca2841c7fccfd48fcffcc827261ca3be64a0` |

Sentinel feeds, unrelated files, the fake curl executable, transfer outcomes,
the consent-page HTML and truncations are explicitly synthetic controls.
The successful replacement and complete-but-failed transfer use an unchanged
local copy of the genuine fixture. No network requests are made.

## Public invocations and observations

Reproduce the seven cases from the checkout:

```bash
bash scripts/install.sh --offline
uv run --offline --no-sync pytest -q tests/test_independent_fetch_publication.py
uv run --offline --no-sync ruff check tests/test_independent_fetch_publication.py
```

The install succeeded using the committed lock and local cache. It was needed
because the initial worktree had no installed pytest or ruff. The focused run
returned **7 passed in 3.15s**; ruff returned **All checks passed!**

Every case invokes the actual script as an absolute path, from a separate
temporary caller directory, with this public command and environment:

```text
cwd: <tmp>/external caller directory
command: bash <checkout>/scripts/fetch_data.sh
         "<tmp>/publication directory with spaces/published feed.xml"
PATH: <tmp>/fake transport bin:<original PATH>
FEED_URL: local-audit://catalogue-only
AUDIT_SOURCE: <tmp>/local source catalogue.xml
AUDIT_MODE: <case from table below>
AUDIT_CALL: <tmp>/curl arguments.json
```

The test-owned curl replacement records the real script's arguments, writes
only to its `--output` path and returns the selected transport outcome. It
never delegates to a network client. `uv`, `search.validate_feed`, and its
streaming semantic parser execute unchanged. Each subprocess has a 60-second
timeout and exits; no server is started.

| AUDIT_MODE | Transport behavior | Observed script exit | Observed validator behavior |
| --- | --- | ---: | --- |
| `partial-exit18` | Write first 4096 genuine bytes, exit 18 | 18 | Not invoked |
| `complete-exit22` | Write complete valid fixture, exit 22 | 22 | Not invoked |
| `partial-sigterm` | Write first 4096 genuine bytes, terminate curl itself with SIGTERM | 143 | Not invoked |
| `empty-success` | Write zero bytes, exit 0 | 1 | `Feed validation failed` |
| `truncated-success` | Remove final root closing tag after all genuine offers, exit 0 | 1 | `Premature end of data` |
| `non-yml-success` | Write well-formed synthetic HTML, exit 0 | 1 | `Expected yml_catalog` |
| `valid-success` | Write unchanged genuine fixture, exit 0 | 0 | Validated catalogue includes `2263 SKUs`; publication success printed |

For all six failures, the binary preexisting feed sentinel remains exactly
unchanged and no publication success is printed. For success, destination
bytes equal the source and the independently recorded fixture hash above.
In every case, the recorded temporary sibling is absent after exit and the
publication directory contains exactly its original two entries. A preexisting
`published feed.xml.download.keep` survives byte-for-byte, so cleanup is
checked for both leaks and accidental removal of similarly named files.

Every case also checks its original local source bytes/hash, original fixture
bytes, provenance bytes and unrelated caller `feed.xml` after execution.
The caller directory gains no entries. This proves preservation assertions
through the public entry point, including failures after a successful transport.

## Novel boundaries, conclusions and limits

Existing acquisition coverage was inspected in `tests/test_fixture_tools.py`,
`tests/test_fetch_data_semantic_validation.py` and `tests/test_documentation.py`.
It already exercises local file curl, missing sources, malformed/semantic
catalogue rejection and successful genuine replacement. Four additional
transport boundaries here are partial-write exit 18, complete-valid-write
exit 22, transfer-process SIGTERM and empty successful transfer. The unrelated
lookalike temporary sibling supplies an additional cleanup boundary.

No concrete production defect was uncovered by these seven cases. A1 and A2
are covered by `test_a1_a2_public_fetch_preserves_inputs` and this dated report.
The interruption control terminates the transport process; it does not claim
cleanup after killing the parent shell or an uncatchable SIGKILL. Actual
network retries, remote availability, full-feed performance and concurrent
publication are outside this local audit.

Final integration check: `bash scripts/check.sh` exited 0: ruff passed and
**4587 tests passed, 1 warning in 788.63s (13m08s)**. The warning is the
existing FastAPI/Starlette TestClient deprecation for httpx. This was the only
full canonical run; it completed despite shared-runner contention. All seven
new cases also passed within that full run. No further heavy run was launched.
