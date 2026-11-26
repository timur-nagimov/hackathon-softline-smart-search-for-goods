# Selected source compatibility certificates

`recommend(..., selected_sources={product_key: selected_sku})` accepts an optional
keyword-only source selection mapping. `/search` supplies selections from its assembled,
relevant rank cards. Standalone callers that want SKU-scoped certification must also pass
the actual source selection. Existing calls remain valid; missing selections suppress
certificate cards rather than choosing a source SKU on the caller's behalf.

The retained catalogue supplies all metadata. An unknown, cross-product, ambiguous or
non-string binding cannot certify a pair. The existing `_compatible` validator now receives
the bound source variant and the target actually chosen during card assembly. It requires
the explicit matrix SKU, version, platform, edition and architecture on both endpoints,
alongside valid sourced evidence and dates. It runs before constructing a compatibility
badge, so missing matrix keys safely suppress the card. No cheapest-source substitution,
second validator, new family-wide certificate policy or import cycle is introduced.

Task-template complements and functional alternatives keep their original caveats,
source/date and target-selected commercial fields. They do not become certificates.
Bindings and returned nested certificate evidence are isolated between calls.

## Verification

- Reproduction commit `d9d174a`: three new controls failed against the original runtime:
  two novel-name TestClient cases selected `src2` but received the `src1` certificate;
  an omitted binding certified a single-variant source without evidence of selection.
- `PYTHONHASHSEED=0 uv run --offline --no-sync pytest -q
  tests/test_selected_source_certificate_binding.py
  .agflow/run/tmp/T1246-unmodified/tests/test_selected_sku_compatibility_audit.py`:
  **82 passed** (59 new controls plus all 23 unchanged independent audit controls).
  The independent audit was extracted byte-for-byte from `0ef0612` into an ignored temporary
  root, with fixture/knowledge/source links to this checkout. Its test SHA-256 is
  `811f434bab2f9168b206e8285df69cfd66f20d4ebd7feff1d4d3fe1f3d68e7a7`;
  its replay SHA-256 is
  `acbfe884016b462c4909df67cf4e6fa8564fdd11bd6f89be86da6e4bfb2506f2`.
- New controls cover both source versions as non-vacuous positives, direct and actual API
  entry points, novel names, missing/wrong/cross-family/forged bindings, missing and
  contradictory endpoint scope, target selection changes, ambiguous SKU IDs, absent
  evidence keys, interleaved requests and deep caller mutations. Genuine Astra/Office
  controls preserve complete recommendation responses with and without an unknown binding.
- Four formally assigned existing test files only gain explicit selections in synthetic
  matrix positives and paired gate negatives. Every original assertion remains intact.

All example.org matrices are synthetic behavior controls, not vendor certifications.
The independent genuine ledger remains 12 unknown compatibility observations; no certificate
was invented or added to knowledge. Full canonical validation follows integration of the
separate T-1292 gzip portability dependency.
