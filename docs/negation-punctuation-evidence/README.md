# Corrected punctuation comparison

This package retains the nine CLOSED T-1232 originals byte for byte, independently
received on R1001 from the reviewed T-1356 transport. The receipt records all nine
names, byte counts and SHA-256 values from producer inventory #3410. Consumer ACK
#4247/#4248 preceded producer cleanup. The original ignored consumer copy remains
at the destination recorded in `receipt.json`.

Capture revision `b63759f52a5dcf0e739c11dd7df49e20fe2ec1fc` contains production
correction `a7d2510`. The rejected baseline is
`24053006f93e169c7db944cd1a83aae23cd98f6e`. Both arms used the same merged runtime;
only the baseline understanding module was substituted. The correction was
unmerged at capture. These are DEV observations, with no final heldout or current
main quality claim. All 466 complete DEV pairs are equal; the 32 source controls
include eight punctuation witnesses across memory and SQLite that distinguish the
corrected behavior from the rejected baseline.

Run the standalone verifier from any directory with Python 3.12 or newer:

```bash
python3 -B -E -S /absolute/path/to/negation-punctuation-evidence/verify.py
```

It authenticates the retained files, reads both complete response bodies, verifies
ordered body hashes and changed-body inventory, and replays both entire official
evaluation objects: per-query, aggregate, phenomenon summaries and definitions.
Metric evaluation consumes each complete response without retaining both full
archives in memory. The frozen evaluator and queries match capture input hashes.
The category universe is the independently pinned optical evidence derivative of
the same full products SHA-256 `f59dc02ce25f843b2b735a3ab2ff0526926881ad0d3c98549cce9da64d21f4ab`.
`comparison.json` retains all tracked runtime input hashes and all four feed/index
pins. `runtime-pyproject.toml` and `runtime-uv.lock` retain dependency versions.
Captured production scripts are evidence bytes and are never executed by the verifier.

The package is below 50 MiB and contains no raw feed or index. Historical S1304
files remain separate under `docs/negation-transfer/`. `historical-readback.json`
records the nine original #3025 identities, checked against their transport and
the corrected capture's before/after historical inventory. Retention tests check
those historical files again. Tiny synthetic tests exercise changes to nested
response fields, both original changed-row schemas, corruption, truncation,
missing/extra/duplicate/reordered records and incorrect body hashes.

## Verification on R1001

The manifest SHA-256 is
`ed1aa1be0be9c1ad647ef3ab09e43b04db1915d6a2abf4aecc1ac05b6d0a2672`.
The tested integrated commit is `507c90e9cfb62410381adad36f5e8bb443b3787d`,
including origin main `dad92d310701e2f470d4b8c4b6784f3b88ca4bbc`.
Only this verification report and documentation were added after that check.

On `nagimov-timur-x`, Python 3.15.0 verified a fresh `git archive` of the committed
package from an unrelated directory, with `-B -E -S` and no application imports.
It reconstructed all 466 complete pairs, checked 32 actual source controls and
replayed both entire official evaluation objects exactly. It exited 0 in
8.300946 seconds. Then one unfiltered `bash scripts/check.sh` passed Ruff and
all **5,113 tests**, with one dependency warning, in 557.17 pytest seconds
(569.044973 seconds under the guard). The 35 retention tests passed, including
the detached standalone entry point and unchanged historical originals.

Both stages compared hashes of every tracked file before and after: unchanged.
The original nine corrected source files and historical nine files retained their
recorded identities. Neither stage stopped for memory or timeout; neither left
child processes. Runner idle RSS before admission was 1,468,956,672 bytes.

| Stage | Samples | Sampled job peak (bytes) | Sampled runner + job peak (bytes) | Observed snapshot gaps (seconds), min / mean / max |
| --- | ---: | ---: | ---: | --- |
| Committed export | 15 | 537,739,264 | 2,006,204,416 | 0.516328 / 0.523377 / 0.524603 |
| Full check | 1,081 | 6,497,239,040 | 7,701,725,184 | 0.513944 / 0.525984 / 2.063616 |

The external monitor configured a 0.5-second polling interval, deduplicated PIDs,
and used limits of 7,000,000,000 bytes for the job and 10,000,000,000 bytes for the
runner/job union. **One full-check snapshot gap exceeded one second**. OS
scheduling and `ps` latency prevent a continuous memory-bound guarantee; these
are sampled maxima. The completed check was not repeated to hide that deviation.

`verification-report.json` records exact terminal objects, gap statistics and
SHA-256 values for the logs, samples, frozen input inventory and monitor. The
full check log SHA-256 is
`4ec69abfdb359e45a30b74f356d472bf1a98e250b55cc890c31e21bea9e3f171`;
the complete tracked input inventory SHA-256 for both stages is
`c0fb7bb4108a83bf33c8c930c5abff5a91aa71a910710f6a03e28315a38a0b6e`.
The raw monitoring records remain in consumer-owned ignored
`data/negation-punctuation-staging/`. All task changes were reviewed against the
contract; production, frozen labels and historical evidence paths were untouched.
