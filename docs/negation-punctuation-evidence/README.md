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
