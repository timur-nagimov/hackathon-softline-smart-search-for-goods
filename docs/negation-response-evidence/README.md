# Scoped-negation final response retention

This directory contains the consumer verifier and independently supplied expectations
for T-1232's **closed corrected final** DEV capture, dated 2026-11-26. The original
catalogue snapshot is dated 2026-11-25. The rejected preliminary comparison is never
an input to this verifier. This is historical DEV evidence, not a final held-out
quality claim; T-1155 owns the integrated held-out measurement.

The producer supplied the original nine artifact sizes and SHA-256 values in agflow
messages #3024/#3025 before consumer copying. Their total is 34,958,359 bytes, below
50 MiB. Both original complete gzip response streams must be retained unchanged.
`original-expectations.json` records those independent expectations. Frozen Python
programs use a `.py.txt` storage suffix with identical bytes; `audit.py` maps their
original names to that suffix. No feed or generated index belongs in this archive.

Producer baseline: `4b88025`; corrected runtime commit: `82e54ce`; observed application
revision: `68e830fa2dbeee8fa12361b780e533974e21f6b3`; seed: zero. The producer reports
466 complete pairs and 24 synthetic queries/backend controls over genuine full-source
products. There are 12 queries, each through memory and SQLite. The reported single
changed DEV response, `q-de9f8547da2e624e`, drops unused alias provenance only in
`/understanding/sources` and `/results/0/sources`; rankings, selected SKUs, prices,
URLs, constraints, scores and official aggregate metric objects remain identical.
These producer observations require consumer verification when the corpus arrives.

Run the standard-library reader from any directory:

```sh
python /absolute/checkout/docs/negation-response-evidence/audit.py
```

It checks original compressed bytes, complete paired bodies, original official metric
objects, source identities and baseline module identities, and repeats the control
assertions including both original camera SKU/price/URL selections. It reuses the
unchanged optical evidence reader through an owned adapter. It does not rerun search.
The original `capture.py` is provenance only and must not be rerun as an old measurement.
`comparison.json` preserves the producer's runtime/frozen-input manifest and all four
source hashes; checking those manifest identities does not independently remeasure
the original feed/index.

Current transport status: **not received**. The producer's stable retention path under
`/Users/mikemoiseev/.../data/catalogue-source-handoff/negation-staging/` does not exist
on this consumer's `/Users/nagimov-timur/` runner. Lead and retention owner were asked
for supported exact Git blob transport (#3051/#3052). The consumer has not ACKed
receipt of the nine originals, has not executed the final corpus verifier, and makes
no A1/A2 archive completion claim. The independent expectations and miniature tests
are committed so the next attempt can continue without reconstructing history.
Lead #3094 formally assigned T-1323 the `docs/negation-transfer/` Git transport and
made this task depend on it. Its original nine blobs and manifest must arrive via
normal publication before this consumer can verify and acknowledge receipt. The
two original producer programs have already arrived by exact small-message transport
and match their independent original sizes and hashes.

Validation so far: `bash scripts/check.sh tests/test_negation_response_retention.py`
passes Ruff and all 15 tests. This targeted command is not the full canonical suite.
The preliminary full `bash scripts/check.sh` exited zero: Ruff and 4,594 tests in
424.66 seconds (one FastAPI deprecation warning). It collected 14 consumer tests;
the fifteenth test and the exact query-matrix assertion were added during that run,
so this is expressly **not** frozen final-source proof. The final 15-test module
passed separately. Main `d8dc773` was merged after the preliminary run; its additional
tests are not included in that result. A final frozen full check is required after
T-1323 publishes the corpus and actual archive validation is complete.
