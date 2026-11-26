# Portable replay of the fixed catalogue-name sample

The [historical archive](audits/catalogue-name-sample/README.md) and its measured
README are retained byte-for-byte. Its original measure.py uses an absolute author
workspace path from the frozen plan; use the command here for a portable replay.

This remains a 70/12538 partial diagnostic, not a representative sample, held-out
quality result, customer demand or popularity claim.

After installing this checkout, replay with your own durable copy of the feed and
the exact completed generation identified by the archive's
[independent hashes](audits/catalogue-name-sample/expected.json) and
[source provenance](audits/catalogue-name-sample/verification.json)
(see [data handoff](data-handoff.md)).
Use absolute paths; the installed Python command works from an unrelated cwd:

```bash
/absolute/checkout/.venv/bin/python -m search.replay_name_sample \
  --index /absolute/local-copy/index --feed /absolute/local-copy/feed.xml \
  --expected /absolute/checkout/docs/audits/catalogue-name-sample/expected.json \
  --output /absolute/new-replay-directory
```

`--index` overrides the historical author's absolute path without editing the
plan. `--expected` defaults to this checkout's independently received manifest;
all four canonical SHA-256 values must match both it and the frozen plan. Feed
binding, SQLite integrity/count and every selected original name/key are checked
before output. Missing, wrong or tampered inputs fail without publishing output.
`--output` must be a new directory outside the archive and inputs; any existing
file/directory is a collision and is preserved. The generation is resolved once
and passed explicitly to all seven fresh CLI processes, with `PYTHONHASHSEED=0`.

The wrapper uses the same `search.audit_reachability` public CLI, offsets and
counts as the historical measurement. It writes fresh reports, lossless raw gzip
responses and command records to the new directory. `replay.json` records the
original plan hash, historical revision/provenance, current observation times,
physical local input paths/hashes, independent manifest hash and wrapper hash.
Each new report records current runtime/knowledge/configuration inventories and
environment. This replays the selection against the **current runtime**; it does
not reproduce historical runtime, timestamps or guarantee the same outcomes.
The optional `--plan` override is for separately labelled diagnostics such as the
synthetic fixture regression; it does not replace this frozen 70-name evidence.
No full-70 remeasurement is claimed by the wrapper's fixture tests.

`measure.py` is retained unchanged as historical evidence; it is not the portable
replay entry point. Do not run `prepare`, historical `measure`, or `summarize.py`
over this frozen archive when replaying. Independently verify it from the checkout
with `uv run --offline --no-sync pytest -q tests/test_catalogue_name_sample_evidence.py`.
