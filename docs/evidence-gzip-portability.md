# Historical evidence gzip portability

The review-fix packer now uses one compressor for delta creation and complete
response reconstruction: `gzip.GzipFile(filename="", mode="wb", compresslevel=9,
mtime=0)`, backed by `BytesIO`. The empty filename suppresses filename metadata;
the header is `1f8b08000000000002ff` (zero timestamp, level-9 flag, OS 255).
Python 3.15 changed `gzip.compress`'s default level to 6. Python 3.12's
`gzip.compress(..., mtime=0)` can also emit a platform-dependent OS byte through
its zlib fast path. GzipFile avoids both dependencies without modifying archives
or normalizing bytes during verification.

The historical `capture.py`, archives, manifests, comparison and metrics are
unchanged. Verification still checks all retained compressed hashes, the capture
source hash, both complete raw and recompressed hashes, the full 466 responses,
official metric equality, changed paths and exact delta key completeness. Both
reconstructed historical bodies must retain raw SHA-256
`d15303486c7c0363a7b37e5958988c57f816ab9a937854b14b45a3cc93c70f54`
and gzip SHA-256
`c004c14ecbf3a7c6641f0323ff09998e80c9d8c7f7af7efa8386cc153d3ab6b1`.
Different zlib implementations may still produce different compressed payloads;
the exact checks remain strict and will expose that incompatibility.

New controls in `tests/test_evidence_gzip_portability.py` exercise explicit
compression settings under changed defaults, exact headers, Unicode payloads,
packing and reconstructing two complete changed responses in a tiny synthetic
466-row pair, corrupt base/delta bytes, rehashed tampering, missing changes,
redundant changes and out-of-range delta keys. They also verify the complete
retained real pair against the fixed historical raw and compressed hashes.
The synthetic pair makes no quality or timing claim.

Validation uses the locked Python 3.14.7 environment (zlib 1.2.12). The focused
command `uv run --offline --no-sync pytest -q tests/test_evidence_gzip_portability.py
tests/test_recommend_alternative_terms.py` passed all 57 controls, including the
unchanged 47 recommendation controls.

An isolated ignored installation of CPython 3.15.0a5 also reports zlib 1.2.12 and
the level-6 default. This early alpha cannot import locked pytest 9.2.0
(`frozendict` missing), and the locked AnyIO backend requires missing `sentinel`.
For gzip-specific checks only, its separate environment uses pytest 9.0.2 and
`PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`; project dependencies and lock remain unchanged.
The unchanged real reconstruction test function is additionally executed directly
from its parsed AST with ordinary Python assertions, bypassing unrelated module
imports. This is not a claim that the whole application suite supports that alpha.

On that Python 3.15.0a5 installation, the 10 new portability controls passed in
80.30 seconds, including both complete raw and original compressed SHA checks.
The directly executed unchanged
`test_a3_review_pair_reconstructs_both_complete_artifacts` also passed. No
assertions were disabled; no original test, artifact or manifest was edited.

T-1530 keeps both literal hashes and the 466-response length check. The complete
pair's digests now come from the verifier's streaming `response_hashes`. That
function runs the same canonical chunks through the same pinned `GzipFile` writer,
so the test no longer materializes 1.3 GB per body and recompresses it. A body
whose members are the very objects of an already digested body reuses that
digest. `test_streaming_digests_equal_materialized_encoding_and_archive` checks
that streamed digests equal the hashes of `encode` and `compress` on a multi-chunk
Unicode payload with string tokens longer than one chunk. See
[check performance](check-performance.md) for timings.

After merging origin/main `d3af49f` via `31f7476`, the canonical
`bash scripts/check.sh` passed ruff and all 4,503 tests in 430.18 seconds on
Python 3.14.7, with one existing Starlette/httpx deprecation warning. The final
diff contains only the three assigned paths; there is no shared wiring change.
