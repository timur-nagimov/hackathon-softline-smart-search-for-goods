# XML catalogue monetary precision

`parse_feed` validates every `price` and `oldprice` occurrence before constructing a
variant or computing a product minimum. Blank fields and actual decimal zero remain
unknown (`None`). Negative and nonfinite amounts raise `ValueError`.

The existing JSON/model numeric contract is retained. Integral amounts are stored as
Python integers, including integers beyond binary64's consecutive integer range.
Fractional amounts are accepted only when `Decimal(str(float(source)))` equals the
source decimal value. This uses the decimal spelling emitted by Python JSON, so ordinary
values such as `0.1`, `17.17`, `1.717e1` and trailing-zero equivalents remain supported.
It does not claim that binary floating point represents every decimal fraction exactly.
Unsupported values fail with `Unsupported catalogue monetary precision`, the field name
and SKU. For example, `9007199254740992.01` and `.02` cannot collapse to one known price.

Parsing is bounded to 1,024 characters after trimming outer whitespace. Nonzero values
must have adjusted decimal exponents between -324 and 308, convert to finite nonzero
binary64, and pass the decimal spelling check (or be integral). These bounds prevent
unbounded integer expansion for adversarial exponents and preserve the existing model's
finite-number constraint. Positive underflow is rejected rather than becoming unknown.
Decimal construction uses a local context; no process precision, exponent limits, traps
or flags are changed. Original XML bytes and raw monetary strings are never rewritten.
Repeated monetary fields retain their original order and first-field selection, but every
occurrence must validate.

The existing `python -m search.build` entry point propagates parse errors before creating
an index generation. No builder changes are needed. Synthetic CLI regressions verify
that failure creates no new output and preserves every file and pointer of an existing
successful generation. They also verify exact large integer JSON output, exponent
equivalence and source SHA-256 metadata.

Bounded verification commands (existing environment, no dependency installation):

```sh
uv run --offline --no-sync ruff check src/search/feed.py tests/test_feed_monetary_precision.py
uv run --offline --no-sync pytest -q tests/test_feed_monetary_precision.py
uv run --offline --no-sync pytest -q tests/test_feed.py tests/test_feed_xml_boundaries.py tests/test_feed_nested_scalar_rejection.py
```

The new monetary suite initially passed 61 tests. The existing feed/XML suites exercise
the genuine fixture, SKU/group/category/availability preservation and XML entity/scalar
boundaries. These are focused checks, not full-feed measurement or a canonical full check.
Full `bash scripts/check.sh` and submission require separate actual-runner serial admission.

## Author canonical attempt, 2026-11-27

Normal merge of main `b48db3049e34558dcd76aeeca7901a9d6ebcee9e` produced frozen
HEAD `981c4a823678715dd152ecb608d596b49f5fc23e`. All three owned files were
byte-identical to ready `552976e`; no install or focused repeat was run.

The ONE admitted unfiltered `bash scripts/check.sh` ran on actual R1002
`10.211.59.139-vpn.dhcp.yndx.net`, from this task checkout,
02:19:03.064061Z–02:28:51.730954Z. Ruff passed; pytest reported **2 failed,
5,328 passed, 1 upstream deprecation warning in 576.65s**. External wall time
was 588.667261459s. Command exit 1, guard wrapper exit 75, no memory guard stop.
This is **not a passing full check**. All 61 dedicated monetary tests passed.

Both failures are unchanged fetch-data semantic validation cases
`test_a2_invalid_fixture_never_publishes[nonnumeric-refresh]` and
`[nonnumeric-first-download]`. They require `could not convert` for
`<price>broken</price>`; Decimal parsing instead reports unsupported monetary
precision. Rejection remains effective, but diagnostic compatibility needs repair.
No automatic retry followed the failure; lead #4646 authorizes bounded repair and
focused checks separately, with a new full-check admission still required.

Fresh preflight at 02:18:54.449779Z found no heavy host process or predecessor
job/PGID; deduplicated runner roots 3074+27403 used 671,219,712 bytes RSS. The
approved guard repeated preflight at 02:19:03.063628Z: root 27403,
755,777,536 bytes, no heavy process. Guard: 4,842 bytes, SHA-256
`2485ada3ab865a9f6803cf28e75bb925b8b1cfe1b90ed6ecc906fd07fad80ded`,
extracted from the committed memory-verifier report appendix.

Configured polling: 0.5s; 1,070 snapshots, 1,069 observed gaps. Gap seconds:
minimum 0.536966500, median 0.546225416, nearest-rank p95 0.552254083,
p99 0.593024000, maximum 3.245683875; **one gap exceeded 1s**. Sampled
maxima: job 5,710,790,656 bytes, runner union 6,335,512,576 bytes, below
7,000,000,000/8,000,000,000-byte guards. Samples establish no continuous RSS bound.

All 1,636 tracked hashes and HEAD matched before/after and were independently
reconfirmed before this documentation edit. Guard cleanup was empty. Independent
numeric process check at 02:29:28.665247Z found no seen job PID, guard PID 3088 or
check PGID 3093. The first broad command filter matched its verifier itself; that
snapshot is preserved and numeric PID/PGID verification corrected the false match.
No process was killed or restarted.

Fresh ignored artifacts and SHA-256/byte manifest remain under
`data/feed-monetary-precision-check/a2-preparation/`. Previous-checkout ignored
logs were unavailable and were not reconstructed. A1 parser/build protection
and A2 dedicated numeric/raw preservation cases passed; the whole-project check
remains failed pending repair and newly admitted validation. Publication remains held.

Failed-run artifact SHA-256 pins (original bytes retained):

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| check.log | 24671 | 92a913a0ca3b4be7bf2f0c9f22b9751b852c603c474d5d13c831d54b4bb69bb4 |
| memory.jsonl | 243001 | 7fefd9408af4a983fcee19490ab0847ed7245772f1af62a1a17022e536fc36b6 |
| result.json | 27759 | 7fd95c4692160bbb4b1950985cc8042a25335ab1cfae19c6d25096109900b824 |
| frozen-before.json / frozen-after.json | 204728 each | 7223b270fc73efa7e0c7df1df63332de8595d531b3dc4412c033b0f5429073f9 |
| independent-cleanup.json | 2053 | 8b6dd12f229b6227050b39dd967e3a34c20b38dd7f42d3294c3f6fbb8eb0b31e |

## Bounded diagnostic correction

Under amended A3, malformed Decimal tokens now raise a concise `could not convert`
ValueError with field/SKU context. Syntactically numeric values outside supported
precision still raise the precision diagnostic. InvalidOperation is trapped only
inside the local constructor context, including when the caller disables that trap;
caller flags/traps stay unchanged. Existing tests and shared files were not edited.

Owned Ruff passed. The dedicated suite plus unchanged fetch semantic validation and
feed/XML boundary/nested-scalar suites passed **138 tests in 6.54s** after the parser
and two parser/build controls were added. Four additional fetch controls then passed
in the final dedicated suite: **67 passed in 1.70s**, with owned Ruff passing again.
The new controls cover malformed price and oldprice through public parser, build CLI
and actual fetch script, both first download and refresh; valid output/source bytes
and temporary-file cleanup are checked. No whole-project retry has been run.

## Corrected author canonical: passed

Lead #4654 separately admitted ONE new unfiltered `bash scripts/check.sh` at clean
corrected `8a259fba0c2e5143b83bb0458a07efe30bc11f4c`. No further source, test,
environment or configuration changes preceded or occurred during this run.
Actual host/cwd remained R1002 and this task checkout. Fresh all-host preflight
02:32:49.526516Z: deduplicated runner roots 7224+27403, 641,499,136 bytes,
no heavy process or previous job. Approved guard repeated preflight at
02:32:57.961082Z: root 27403, 725,336,064 bytes, no heavy process.

Run 02:32:57.961528Z–02:42:41.526493Z: **Ruff passed; 5,336 tests passed**,
one upstream Starlette/httpx deprecation warning, pytest 571.82s, external wall
583.564450875s. Command and guard exited 0, no guard stop. All 67 owned monetary
tests and the unchanged fetch semantic tests passed. A1 parser/build rejection
and output preservation, A2 source numeric/raw semantics and A3 malformed-token
parser/build/fetch diagnostics and publication protection are verified.

Exact guard limits remained 7,000,000,000-byte job / 8,000,000,000-byte runner union;
sampled maxima were 5,885,427,712 / 6,514,212,864 bytes. Configured period 0.5s;
1,062 snapshots, 1,061 observed gaps: minimum 0.534849291s, median 0.545663917s,
nearest-rank p95 0.551396500s, p99 0.591979584s, maximum 3.313579375s;
**one gap exceeded 1s**. These are sampled RSS maxima, not a continuous bound.

All 1,636 tracked hashes and HEAD were equal before/after, independently reconfirmed
before this documentation edit. Guard cleanup was empty. Independent numeric check
02:43:10.946329Z found no seen job PID, guard PID 7237 or check PGID 7241.
Fresh artifacts are in the distinct ignored `a2-preparation/corrected-author-canonical/`
directory with a separate `corrected-artifact-manifest.json`; failed-run bytes and
the preceding failure report remain intact. No further full check is needed for this
documentation-only record. Publication remains held under the task contract for
actual other-vendor reviews and new native placement/release.

| Corrected artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| check.log | 16959 | 0cc4f6332ee13deee4519059965e440c7abfb938175865542a4f619928eb6211 |
| memory.jsonl | 241513 | efa926834452e2757fbf43bf5593355d3a141cf9fd0aa05959a9ddecb554bf1d |
| result.json | 27595 | 263f2e8f31c6b6e734410fd86511e05d74f2da0634d5e9885b2b8d2b7567479c |
| frozen-before.json / frozen-after.json | 204728 each | dae2741f8e667bfdb7fd27c0d5eff58a2f8ee95f3c690b3fa6a9d19ab7944c9e |
| cleanup.json | 1930 | 0c7c08dc925d361ab3f2881d522da17ee049816d5a7add1ee522027616b8cb82 |
| independent-cleanup.json | 1972 | 23733429667aa60612492212a1521fc3a99178302d1c0617345c077f2230ac53 |

## Post-main validation, 2026-11-27

The current task contract and lead message #5457 lift the historical publication
holds above and require merging main, checking once and submitting. Main `e44e020`
merged without conflicts as `88642c1`; the task diff remains the same three owned
files. `bash scripts/install.sh` installed the updated committed lock successfully.

The single subsequent `bash scripts/check.sh` exited 0: Ruff passed and **6,340 tests
passed, 3 warnings in 525.55s**, using the current three-worker check. This includes
all 67 monetary regressions and the unchanged fetch semantic tests. A1 build output
protection, A2 source-correct values and metadata, and A3 parser/fetch diagnostics and
safe refresh behavior remain verified after integration. No source or test edits
were needed. The initial log redirection failed before launching any check because
this checkout lacked the ignored evidence directory; creating it resolved that.

The new check log is retained locally at
`data/feed-monetary-precision-check/a3-check.log`. Historical run evidence above
describes earlier checkouts and remains unchanged.

## Review correction: validate monetary syntax before conversion

Review T-1521 found that Decimal silently removed malformed underscores before
the previous exception-path syntax check. The new `1_e_2` controls reproduced
this through both monetary fields: all six parser/build/fetch cases failed before
the correction. Numeric syntax is now validated before Decimal construction.
Malformed tokens retain the concise `could not convert` diagnostic; nonfinite
values retain the invalid-price diagnostic and unsupported numeric precision
remains distinct.

The existing parser/build and first-download/refresh fetch tests now additionally
cover `1_e_2`, `1__2`, `1._2`, `+_17.17`, `17_.17` and `1e_2` for both fields,
with all original source/output preservation assertions retained. Supported
exponents and trailing-zero forms remain covered by the existing positive cases.
The monetary suite plus unchanged fetch semantic/feed/XML suites passed
**178 tests in 22.43s**, and owned-file Ruff passed. Main `5da6138` merged cleanly
as `7e60637`; the locked dependency install succeeded.

The subsequent full `bash scripts/check.sh` at `99b8b72` exited 0: **Ruff passed;
6,706 tests passed, 3 upstream deprecation warnings in 508.42s**. This includes
all 103 monetary tests and unchanged fetch semantic tests. The log is retained at
`data/feed-monetary-precision-check/underscore-check.log`; the six failing pre-fix
controls remain in `underscore-before.log` in the same ignored directory.

## Timeout-only hub refusal and single retry

Hub submission S-1436 was refused after its 600-second check timeout; the reported
output reached 85% without assertion failures. The prior complete local full check
above remains passing. Main-only integration commits did not change the monetary
implementation, its tests, the check script or the locked dependencies.

A local full check started at `9f0b449` before lead rule #5996 arrived. The runner
restart interrupted it: its session is unavailable and the retained
`timeout-retry-check.log` ends at 45% without a terminal result. This run is
**unverified**, not a pass. No further full check was launched. Following #5996,
current main `91f651d` merged as `e526c74`; focused monetary plus unchanged fetch
semantic/feed/XML checks passed **178 tests in 17.29s**, owned-file Ruff passed,
and `git diff --check` was clean. The focused log is
`data/feed-monetary-precision-check/timeout-retry-focused.log`.

This is the single timeout retry allowed by #5975. A second timeout-only hub
refusal requires blocking on check-performance task T-1530, preserving all tests.

The single retry S-1450 was also refused solely for the 600-second hub check
timeout. Its reported run collected 7,035 items and reached 49% without reported
assertion failures. Under #5975 this task now blocks on T-1530; no further full
check or submission retry is launched. A1–A3 remain verified by the 178 passing
focused tests and the earlier complete 6,706-test local pass; the latest hub full
suite has not completed. All tests and check infrastructure remain unchanged.

## Validation after T-1530 merged

T-1530 is now merged, resolving the timeout-performance dependency. Current main
`8262f190702680297102923c02983d7042082daa` merged cleanly as
`4e4ead8e3e0e1e148bb3969048be5ef3d4e30e7f`. The complete task diff still contains
only this document, `src/search/feed.py` and `tests/test_feed_monetary_precision.py`.
No implementation or test changes were needed after the review correction.

Focused acceptance and direct-caller checks passed **208 tests in 60.96s**:
`test_feed_monetary_precision.py`, `test_fetch_data_semantic_validation.py`,
`test_feed.py`, `test_feed_xml_boundaries.py`, `test_feed_nested_scalar_rejection.py`,
`test_build.py`, `test_build_semantic_determinism.py` and
`test_build_knowledge_diagnostics.py`. Repository-wide Ruff passed.

The subsequent single unfiltered `bash scripts/check.sh` exited 0: **Ruff passed;
7,472 tests passed, 3 upstream deprecation warnings in 552.64s**, with three
workers. The branch remained unchanged throughout the run. A1 precision rejection
and build publication protection, A2 supported numbers and source/SKU/XML
preservation, and A3 malformed-token diagnostics and safe fetch refresh all passed
through their public entry points. The local log is
`data/feed-monetary-precision-check/a4-check.log`. The whole owned diff was reviewed;
no shared wiring, frozen inputs or check infrastructure changed.
