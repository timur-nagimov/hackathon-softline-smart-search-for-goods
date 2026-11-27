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
