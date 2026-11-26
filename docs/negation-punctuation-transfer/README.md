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

## Full check on R-1002

R-1002 ran `bash scripts/check.sh` on commit
`7d6094f1c729efcbf6fde1dfdc44cb6880ea752c`, which includes main
`ab5141a4559901e5c89a83eb837e9988637c30d8`. The stock locked install used
CPython 3.14.7 and installed 31 packages from the offline cache. Ruff passed.
Pytest passed all 5,050 tests in 588.59 seconds with one dependency warning.
The command exited 0. The monitor ran from 2026-11-26 23:30:24.738 to
23:40:25.474 UTC, a total of 600.735 seconds.

Across 1,142 samples taken approximately every half second, the check process
tree peaked at 5,066,539,008 bytes RSS. The check and runner trees together
peaked at 5,996,118,016 bytes, counting each PID once. The limits were
7,000,000,000 and 8,000,000,000 bytes respectively. The check process exited
and the monitor reported no cleanup errors.

| Verified input or record | Identifier |
| --- | --- |
| Application Git tree (`src`) | `3ae7ec851f763412b9b27112596ce4e8942e65ee` |
| Tests Git tree | `c2a6e2850698866ce56ecd6410052e7765703ff5` |
| Scripts Git tree | `8fd9dfff567d4fa2d045ffdd5b16da7071f18652` |
| Dependency lock Git blob | `60202b6842580741d9c688bf51ae41cffe46e822` |
| Evidence payload Git tree | `7baef07ecfc62a274449562b68afd658cc548d6d` |
| Check log SHA-256 | `3ed006995348b37acbc6b116208704d1fe650a6028cc5d97cc4fffa21fb1fb74` |
| RSS samples SHA-256 | `dc61c150e156ea8fa9e83af4bb54bb76976f3b4a5de6863e49d5891fc0146628` |
| Terminal record SHA-256 | `f0e4e0bf7d38ea5d418e306e28bf8d86e0bee6796ca13b9c60aa02d173f1eea2` |
