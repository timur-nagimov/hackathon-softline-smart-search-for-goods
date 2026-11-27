# Monetary JSON precision

`search.build.load_products` and `search.inspect_product` validate source numeric
tokens before constructing models or emitting a report. Their shared private
decoder checks only `Product.min_price` and `Variant.price` / `Variant.oldprice`.
It does not interpret text, parameters or `raw_fields` as prices.

The public models and JSON shapes still use ordinary `int`, `float` and `None`.
Integer tokens remain exact Python integers, including `9007199254740993`.
Fractional and exponent tokens are supported when their exact source decimal
value equals `Decimal(str(float(token)))`. This is decimal-value equality, not
exact binary float equality: `0.1`, `17.17`, `0.1000` and `1717e-2` remain valid.
Trailing zeroes and token spelling are not preserved in model output; source
bytes are never rewritten. Existing finite-positive model validation still
rejects zero (including negative zero), negative, boolean and nonfinite prices.
Missing/null prices stay unknown. Currency and RUB/RUR comparison rules are unchanged.

A token such as `9007199254740992.01`, `1.00000000000000001` or `1e-400`
cannot survive that contract. Readers raise `ValueError` with
`Unsupported monetary precision` and the monetary field location before returning
any products. Overflow is rejected through the same diagnostic. Exact Decimal
values are used only for validation; no Decimal objects enter public models.
This conservative policy also applies to old prices and product minima, even
when a financial adapter would otherwise ignore them.

`search.effect` and `search.analytics` inherit validation through `load_products`.
Their CLIs fail before printing financial results or creating/replacing an
analytics report. The inspector also validates the entire input before selecting
a product and before writing JSON/HTML, keeping existing output intact on rejection.
This check cannot recover precision already lost by another producer before
serialization, or validate raw XML prices before index building.

Small synthetic regression command:

```sh
.venv/bin/python -m pytest -q tests/test_monetary_json_precision.py
```

Tests cover literal conflicting source tokens in both orders, exponent spellings,
large fractions, overflow/underflow, all three monetary fields, ordinary decimals,
large integers, nulls, invalid prices, metadata boundaries, RUB/RUR and the actual
inspector, effect and analytics CLIs. No full catalogue or external network is used.

## Validation and continuation

Implementation commits: `568d10b` (regressions) and `3bd2b38` (decoder/readers).
The preceding attempt recorded these completed checks:

- A1/A2: `.venv/bin/python -m pytest -q tests/test_monetary_json_precision.py`
  passed all 56 tests, including actual inspector, effect and analytics CLI calls.
- Existing readers: `.venv/bin/python -m pytest -q tests/test_inspect_product.py
  tests/test_effect.py tests/test_analytics.py` passed all 89 tests.
- Owned-file ruff and `git diff --check` passed.
- The unchanged independent T-1363 oracle reproduced the original defect before
  the fix (4 failed / 5 passed). Its post-fix run remains unverified: the external
  workspace file disappeared. The independent oracle/report was not modified.

Continuation A-1458 merged `origin/main` at `dad92d310701e2f470d4b8c4b6784f3b88ca4bbc`
normally, producing `788659fbc0e2219b0de0e03e24799e2e271c1715`, and reviewed the whole
task diff against the contract. `git diff --check` remained clean. Upstream changed
analytics failure-display identities, with no monetary loading change, so completed
focused checks were not repeated.

The A-1458 continuation stopped before the full check because actual R1002 was
reserved for T-1232 (#4260); the unused R1001 reservation did not transfer.
After T-1232 merged, the amended contract and lead #4355 admitted the next single
R1002 check, conditional on the hub check exiting and idle runner RSS <= 2 GB.

## Canonical terminal evidence (A-1462)

Actual hostname: `10.211.59.139-vpn.dhcp.yndx.net` (R1002).
Checkout: `/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1366-e2-a3`.
Normal integration of `origin/main` at `3fcbff85be59b33abc18f6b454e98b4e83226502`
produced frozen revision `2f96c479abb1ae1629d07cb9c37dfcf8efea4c6f`.
The existing locked CPython 3.14.7 environment was usable; no install ran.
Hub check PIDs 71027/71033 were observed active and allowed to exit first.
The launch preflight at 2026-11-27 00:25:21 UTC found no heavy process and
416,956,416 bytes of idle runner-tree RSS, below 2,000,000,000 bytes.

One unfiltered `bash scripts/check.sh` ran with `PYTHONHASHSEED=0` and task-owned
`TMPDIR=data/monetary-precision-check/tmp`. Runner PID was 27403, external guard
74961, check PID/process group 74969, uv 74977, pytest 74978, tool session 83657.
The external guard configured 0.5-second polling and exact limits of
7,000,000,000 check-tree bytes / 8,000,000,000 runner/check-union bytes, counting
each PID once per set and retaining descendants and process-group members.
Timeout was 900 seconds. No tracked inputs changed during the run.

Ruff passed; pytest reported **5,221 passed, one dependency deprecation warning,
in 558.05 seconds**. This includes all 56 monetary precision regressions and the
existing inspector, effect and analytics tests through their actual entry points.
The child and guard exited zero, with no memory stop or timeout, at
2026-11-27 00:34:53 UTC. Monitored wall time was 570.6077971658669 seconds across
1,120 snapshots. Sampled RSS maxima were 6,393,102,336 check-tree bytes and
6,895,255,552 union bytes, below the configured thresholds.

Actual snapshot intervals had minimum 0.4541461248882115 seconds, median
0.5097204172052443, nearest-rank p95 0.5126915001310408 and p99
0.5384177919477224. Exactly one interval exceeded one second: the maximum
2.0682336669415236 seconds, between elapsed 77.26189245795831 and
79.33012612489983. Surrounding samples were 1,318,912,000 / 1,276,772,352 check
bytes and 2,051,162,112 / 2,014,330,880 union bytes. This scheduling deviation was
reported in #4419 and acknowledged in #4423. Sampling cannot establish a
continuous memory bound or exclude unobserved peaks; no automatic retry ran.

All 1,606 tracked input SHA-256 values matched before/after, and HEAD stayed
unchanged. Their aggregate digest is
`a6c68fca5c227bc89c250564ecb7925a7f653f21bf02ad470551954b3cffe6b3`;
the 157 tests/frozen-evaluation files have digest
`7ad41e60f2d6adcdaf9717d85dfd92ad1c066ce669b8d50bcc25dccf89d3b4d6`.
Records use `git ls-files -z` order, path bytes, NUL, then binary content SHA-256.
The terminal monitor found no remaining check PIDs. An independent post-run
`ps -p 74961,74969,74977,74978` returned no rows (exit 1), confirming cleanup.

After the terminal run, latest-main integration at
`0cc3553` produced merge `f70f06d`. It adds T-1345's retained punctuation evidence
and `tests/test_negation_punctuation_retention.py`; application code and existing
tests are unchanged. A byte-level integration check verified all original tracked
files unchanged except this pending evidence note and all 26 additions exactly
equal to main `0cc3553`. Those additions were outside the 5,221-test run.

The amended contract (#4424/#4425) required a separate guarded run of only
`uv run --offline --no-sync pytest tests/test_negation_punctuation_retention.py`.
It passed **35 tests in 8.41 seconds** on merged revision
`f70f06dc66acb0413928fd9dcc4f712002b28b53`, from 00:37:02 to 00:37:12 UTC,
with child/guard exit zero. Launch idle RSS was 542,064,640 bytes with no heavy
process. Guard PID 80413, check 80417, pytest 80419 and verifier 80420 ran in
session 80688, with the same limits and separate logs. Monitored wall time was
8.713739625178277 seconds over 18 samples. Sampled maxima were 523,468,800 check
bytes / 1,147,600,896 union bytes. Configured period was 0.5 seconds; actual gaps
were minimum 0.5072695838753134, median 0.5103129579219967, and p95/p99/maximum
0.515656832838431 seconds, with none over one second. There was no guard stop or
timeout. All 1,632 tracked hashes and HEAD matched before/after, with no remaining
check PIDs. Independent `ps` found none of 80413/80417/80419/80420 (exit 1).
Only this owned note changed after validation. No second full suite ran;
production sources, frozen labels, financial interfaces and report assumptions
remain unchanged. The native hub check validates the combined tree under the
amended submission contract.
No full-feed or benchmark claim is made.

Original ignored records remain under `data/monetary-precision-check/`:

| Record | Bytes | SHA-256 |
| --- | ---: | --- |
| `guard.py` | 7260 | `a3c04b38504f79d8617d29bff7ce495ef36832c1015ee12a823e24446fe05a4b` |
| `check.log` | 16559 | `cfe1477a495974b85a6b165c4111d342dc63830ddc9120e5ea02f786c5631f02` |
| `memory.jsonl` | 249253 | `484061a0c6d1b350b8f1940757780598e6ea76c06a7db566ebdb0eb9ff0e4b99` |
| `preflight.json` | 419 | `8275772ce01054f9d8df1780755a81a8aac1784308d3e4c306cb5ba5b8494ba3` |
| `start.json` | 832 | `e330067768618cd2b32f9f93051bd74c559c38836a878dd54760c1e5e59774a1` |
| `result.json` | 549 | `08298f6631883e1eb1015540d4f9d773ef4a4d6edd5b40285c2f6bc47fc67832` |
| `inputs-before.json` | 197714 | `5755aba8c8c132c3807641ffff52592fe44e7e437352a584698d76dee4143efe` |
| `inputs-after.json` | 197714 | `5755aba8c8c132c3807641ffff52592fe44e7e437352a584698d76dee4143efe` |
| `guard-retention.py` | 7418 | `e112726c25f4a8139bb30d88318820678ec1ad75a0aba523369cff50274e7aa9` |
| `integration-proof.json` | 1756 | `44de57477ddf5718cb74a0da690a5cffb97063e4ea77afaaa41927797645eb15` |
| `retention-check/check.log` | 543 | `23ea0c4372ee1a82fa456375e5498878ce7329e15b790ccdb28da8668649c2a6` |
| `retention-check/memory.jsonl` | 3663 | `1859a485e93b9a8ad38fc20c086d83f00d14de6dcdef8540c4e319b0ed27ebb1` |
| `retention-check/start.json` | 933 | `86fbc82de41133faa7a93d4dfd89329c4d541e8cb3082e664b15c9d34bbe3cf2` |
| `retention-check/result.json` | 543 | `d0b370b4b7229e9473c541a27950c8c66132d75f61b4be3ab686ab20714d2f03` |
| `retention-check/inputs-before.json` | 200940 | `d40eb1fb316be4dad64e9f163b6033af448a05b6edf810e4225a016875e7bdba` |
| `retention-check/inputs-after.json` | 200940 | `d40eb1fb316be4dad64e9f163b6033af448a05b6edf810e4225a016875e7bdba` |
