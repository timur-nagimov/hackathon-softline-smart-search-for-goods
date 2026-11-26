# Corrected punctuation evidence transfer

`payload/` contains the nine original files from the corrected T-1232 punctuation
comparison, totaling **35,770,752 bytes**. The SHA-256 of `payload/manifest.json`
is `3d0d713c4035a76e916505f8de178f09c2411b0b140ba5ed7546999669ea2543`.

The producer recorded names, byte counts and SHA-256 digests in AgFlow messages
#3396/#3397 before transfer. Message #3410 relayed that inventory independently.
R-1002 checked `producer-pins.json` against the nine producer rows, verified its
ordinary source files, copied them into inert `.blob` files and materialized a
fresh ordinary-file receipt. Both copies matched all nine original sizes and
digests. The stable source on R-1002 is
`data/catalogue-source-handoff/punctuation-staging/` under the project checkout.

Capture revision `b63759f52a5dcf0e739c11dd7df49e20fe2ec1fc` includes the
production correction `a7d2510`. For the baseline the producer substituted
`understand.py` from `24053006f93e169c7db944cd1a83aae23cd98f6e` into the
same runtime. The producer reported equal results on 466 paired queries and
checked 32 source controls. T-1345 independently verifies the complete response
bodies after taking its own receipt. R-1002 retains the source until that receipt.

## Recover the original files

Run from the repository root using a fresh destination whose parent exists and
has no symlink components.

```bash
bundle=docs/negation-punctuation-transfer
.venv/bin/python "$bundle/transport.py" materialize "$bundle/payload" NEW_RECEIPT --pins "$bundle/producer-pins.json"
```

The tool checks the file set, revisions, relative paths, sizes and digests,
writes into a temporary directory, verifies the copied bytes, and renames the
directory into place. The producer's Python files are handled as bytes.

To recreate the bundle from the nine verified ordinary files, use the same independent pins.

```bash
.venv/bin/python "$bundle/transport.py" publish SOURCE NEW_BLOBS --pins "$bundle/producer-pins.json"
```

The earlier rejected S-1304 capture has its own inventory of 34,958,359 bytes
under [the historical transfer directory](../negation-transfer/).

## Validate the transfer tool

```bash
.venv/bin/ruff check docs/negation-punctuation-transfer/transport.py tests/test_corrected_negation_transport.py
.venv/bin/python -m pytest -q tests/test_corrected_negation_transport.py
```

The 28 synthetic tests cover exact CLI readback, changed bytes, mismatched
producer pins and revisions, missing, extra or duplicate entries, unsafe paths
and preservation of an existing output when validation fails.
