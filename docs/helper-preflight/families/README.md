# Family identity preflight — T-1385

This review targets the unmerged T-1377 helper at commit
`4bd408a818fe3be4157c7591b8f8bf0658c4857a`, path `src/search/families.py`.
It is a dated helper review, not a certificate for current-main search,
recommendations, API output, source suitability, compatibility or 466 DEV queries.

## Independent expectations

The amended T-1377 contract requires explicit, mutually consistent source evidence
for a complete hardware model and vendor. A model-looking title alone is insufficient.
The public entry point is `hardware_family_identity(Product)`, returning
`{key: str, proven: bool, evidence: list[dict]}`. Unknown or contradictory evidence
must keep the exact original `product_key`, `proven=False`, and empty evidence.
Independently proved different vendors/models may have distinct proved keys;
one unknown product must not revoke a different product's independent proof.

These expectations follow SPEC §§0, F1, F3 and F4 and the shared model contract:
original SKU identity, source fields, repeated parameters and URLs survive;
family evidence does not establish relevance or selected-SKU suitability.

The current production parser (`src/search/feed.py`, base
`b90c404f9b9f756b3f0a9c90e27d14eb5cc9887f`) preserves repeated non-parameter
XML children in `Variant.raw_fields["fields"]` lists, and repeated parameters
as separate ordered list elements. It takes the first `vendor` for the product
and the first `Тип продукта` for product type. Thus a plausible public-helper
input can contain additional contradictory raw evidence even when the product's
display vendor/type is well formed. A first-value-only interpretation must not
silently promote such contradictory evidence to proof. This is a review
expectation, not by itself a finding about the helper.

The adversarial review will compare the author's original tests before selecting
new cases. Boundaries to examine include repeated raw vendor/model/series/type
fields, independent vendors sharing a model label, Unicode and punctuation model
distinctions, mixed models inside one product, and independently proved versus
unknown source evidence. Unsupported title grammar is an interface limit, not
automatically a defect.

## Source receipt

On 2026-11-27 the assigned checkout on `nagimov-timur-x` had no Git object for
`4bd408a`; `git show 4bd408a:src/search/families.py` returned invalid object name.
The normal local origin had no published matching T-1377 branch. Lead-pinned
lossless transfer of helper, original tests and documentation was requested in
agflow message #3957. No helper was reconstructed or read from a live workspace.

On resumption, actual runner `10.211.59.139-vpn.dhcp.yndx.net` (R1002) has
the exact Git object. All three archives in `manifest.json` were independently
verified against the lead/broker pins (#4302, #4284–4291, #4304) before execution.
The helper was read with normal `git show`; original tests/docs arrived as
lossless base64 chunks. Helper: 5030 bytes, SHA-256
`9201ab4365e69c10d9243b8f3d803c48245f3441d02086a8d1e3d44632ef01d9`.
Original tests and interface docs remain inert `.txt` references for novelty and
grammar review. No author workspace lifetime is required. Canonical
`bash scripts/check.sh` requires actual-runner serial admission before submission.

## Review artifacts

See [report.md](report.md) for the dated verdict, novel boundary summary and
verification scope. [cases.json](cases.json) freezes complete synthetic inputs
and independently justified expected outputs; [observed.json](observed.json)
records every actual output. `tests/test_preflight_families.py` verifies the
archives and replays the original public helper with strict controls.
