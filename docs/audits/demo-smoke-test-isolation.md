# Demo smoke test isolation — 2026-11-26

## Interface and scope

`tests/test_skeleton.py` derives a temporary `products.json` snapshot from the committed,
genuine `tests/fixtures/feed_sample.xml` through `search.feed.parse_feed`. TestClient calls
pass `index_dir` explicitly; demo entry-point calls use the supported `SEARCH_INDEX_DIR`
environment override. Baseline paths are also temporary. No runtime selection rules,
product flags, scripts, search/suggestion implementations or shared interfaces change.

The real `bash scripts/demo.sh --smoke --port 8127` runs from an unrelated directory with
its original 30-second subprocess timeout. It must print the address, scenario, landing
response and successful search/suggestion responses. Returned product keys and catalog
count must belong to the supplied fixture snapshot. The in-process smoke test still
forbids both socket binding and `uvicorn.run`; landing tests still check client cleanup,
HTML, status codes and response headers. Unrelated model, tool and check-script assertions
remain intact.

## Active controls

The shell smoke test runs with three ambient defaults: the ordinary checkout, a temporary
project root with no default index, and a temporary root whose default `products.json`
contains invalid JSON. Temporary roots copy the real web/knowledge assets. Every successful
run explicitly selects the genuine fixture snapshot. In the invalid case, removing only
`SEARCH_INDEX_DIR` must produce a nonzero exit with `JSONDecodeError` before a successful
landing response. This proves that the decoy is active rather than silently ignored by
the control setup. No user's ignored catalog is moved or modified.

## Observations

- Targeted `uv run --offline --no-sync pytest tests/test_skeleton.py -q`: **27 passed**,
  32.73 seconds for the entire module, including three successful shell smoke cases and
  the invalid-default failure control. Each subprocess retains its 30-second timeout.
- `uv run --offline --no-sync ruff check tests/test_skeleton.py`: passed.
- Ordinary `bash scripts/check.sh` with default index absent at `a067f93`: ruff passed;
  **1,592 tests passed** in 313.82 seconds.
- Ordinary `bash scripts/check.sh` with genuine full index present at merge `21ceac6`:
  ruff passed; **1,643 tests passed** in 212.88 seconds. All skeleton smoke/landing cases
  passed while the checkout's default index held the full catalog. Both full checks
  reported only the existing FastAPI TestClient deprecation warning.

These are fixture correctness observations, not full-catalog startup measurements.
Before that run, origin/main `697ba31` was merged, adding 51 independent ranking tests;
the presence run therefore collects 1,643 tests.

## Full-index handoff for the presence check

Lead A-1145 supplied expected hashes independently in message #1725 before copying from
`lead-e2-a1007/.review/full-data/`. The source is the 2026-11-25 genuine catalog; index
metadata identifies 12,538 products and 136,040 variants. Its old source path is provenance,
not a dependency. The receiving worker copied ordinary dereferenced files into its own
previously absent `data/feed.xml` and `data/index/`, refusing to overwrite existing files.
All four observed hashes matched the following independently supplied values. Metadata's
source hash matched the feed, SQLite integrity returned `ok`, and the FTS table contained
12,538 rows. `git check-ignore` confirmed all four local paths remain ignored. The ordinary
presence check ran without setting a global fixture override. After it passed, all four
hashes were checked again and remained identical; tests did not modify the copied feed/index.

| Canonical file | Independently supplied SHA-256 |
| --- | --- |
| feed.xml | `27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148` |
| products.json | `f59dc02ce25f843b2b735a3ab2ff0526926881ad0d3c98549cce9da64d21f4ab` |
| search.sqlite3 | `7b1ba7d9b205f2eeb2eca3c8065a0a1a2aeb2ceb66bb7c05dfc4a7de2dcb2e74` |
| metadata.json | `30a375240c57e87f3fdf7bc02443721728059c7af6ac9cd3c13b9df534e7a21f` |

## Historical reproduction reviewed

T-1140 artifact `docs/qa/2026-11-26-1404/isolated-smoke-test.json`, read from commit
`56d3be7`, records the old test at checked head `8278a5d2341b1a42b3aec265dc30458afb91cb5b`:
exit 1 after 30.951 seconds, with `TimeoutExpired` at the unchanged 30-second subprocess
limit. Its population was a SHA-verified ambient full index with 12,538 products and
136,040 variants, and no other QA cold startup running. This is historical failure
evidence, not a rerun or a production startup budget. Production full-catalog cold timing
remains separate T-1140 evidence; this change makes no startup performance claim.
