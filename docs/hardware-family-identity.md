# Conservative hardware model identity

`search.families.hardware_family_identity(product: Product) -> dict` returns
`{key: str, proven: bool, evidence: list[dict]}`. It has no filesystem access,
cache, catalogue-wide state or mutation. Each call creates independent evidence.
Unconfirmed evidence returns the exact input `product_key`, `False`, and `[]`.
This preserves the existing hardware URL and software group contracts.

A proven key is `hardware-family:` followed by the compact JSON encoding of
`[vendor, server_series, complete_model]`. Only case and whitespace are normalized.
Punctuation, hyphens, numbers and model suffixes remain significant. Tuple
encoding avoids delimiter collisions. Callers should treat the key as opaque.
Distinct independently proven vendors, series or models get different keys.

## Bounded evidence rule

The enabled grammar covers complete rack servers. It requires all of:

- Product type `электроника`, original hardware category `86563`, no software
  group, at least one variant, and no explicitly false `complete_server` flag.
- A nonempty product vendor matching the retained original product vendor and
  each variant's single original `vendor` field.
- A complete title of exactly `Rack-сервер <vendor> <server series> <model>`.
  The vendor and series boundaries come from their independent source fields.
  The final model is one 3–40 character ASCII alphanumeric/dot/hyphen token
  containing both letters and digits. Extra title text is not stripped.
- Exactly one `Серия сервера` parameter and one `Тип продукта=электроника`
  parameter per variant. Generic `Storm` or a CPU series alone is insufficient.
- Every explicit `Модель` / `Модель сервера` parameter, if present, must agree
  with the title model, optionally prefixed with the same series and vendor.
  Empty, generic or conflicting model fields and laptop-series fields reject
  proof. No explicit model parameter is required when the complete title and
  independent server-series field already corroborate the model identity.
- Every variant must agree with the product title/vendor and original category,
  SKU, URL and name fields. One conflicting variant rejects the entire Product.

This is a narrow interpretation of explicit source positioning, not a generic
model-token extractor. No vendor or model is allowlisted. Category membership
only guards against unrelated product types; it cannot establish a family.
URL similarity, SKU, vendor article, CPU, memory and disk configuration never
establish a model. Missing original fields remain unconfirmed. Other title
grammars, laptops, storage systems, model-only fields, microservers and software
remain unconfirmed even if a later source review could prove their identities.
No broad alias, transliteration or fuzzy model matching is attempted.

## Source witness and regression evidence

The [T-1240 audit](audits/family-diversity/README.md#minimal-server-failure-witness)
independently establishes that genuine SKUs `467607`, `467608`, `467609` share
the complete title `Rack-сервер DEPO Storm 3470E2A`, vendor `DEPO`, server
series `Storm`, hardware type and rack-server category. CPU series, RAM, storage,
vendor articles, URLs and prices differ. Original SKU `531625` names the distinct
microserver `DEPO Stream 1040C2X`; its title grammar is currently unconfirmed.

`tests/test_hardware_family_identity.py` pins the committed fixture SHA-256,
independently reads the XML, compares all four complete extracted rows and row
hashes with the saved audit witness, and sends only those four offers through
the production `parse_feed` entry point. It verifies that helper calls preserve
complete Product snapshots, including all original identities and metadata.

Labelled synthetic controls cover an unseen CPU/RAM configuration, a second
vendor/model configuration pair (`Synthetic Vendor / Helix / ZX9000A`) under
the identical rule, distinct proven vendors/models, unsupported models,
software, generic/missing/conflicting evidence, multiple variants, mutation and
reversed call order. Synthetic objects are local tests, not catalogue additions
or external vendor evidence. The evidence `review` field references the origin
of this rule, not an assertion that T-1240 inspected every caller-supplied row.
Actual source vendor/title/series/type/category values accompany each proof.

## Integration boundary

T-1244 owns importing this helper into ranking/recommendations, keeping source
constraints and selected-SKU suitability intact, and verifying actual top four
results plus the required full-catalogue/466-dev evidence. This helper does not
change grouping, Product/Variant schemas, search results, URLs or index files.
It does not establish compatibility, relevance, availability, or query fit.
There is no shared-file wiring in T-1377.

Focused verification uses existing dependencies:

```bash
.venv/bin/ruff check src/search/families.py tests/test_hardware_family_identity.py
.venv/bin/python -m pytest -q tests/test_hardware_family_identity.py
```

The canonical `bash scripts/check.sh` remains mandatory before submission and
requires actual-runner serial admission under the current resource rules.
Focused helper tests alone do not certify product-wide four-family compliance.

## Author validation, 2026-11-27

Recovered implementation commit `4bd408a818fe3be4157c7591b8f8bf0658c4857a`
was merged normally with green main
`b48db3049e34558dcd76aeeca7901a9d6ebcee9e`. The clean validation HEAD was
`38462555026dc54b8a41f1b259bd06a0e9df1623`. Source and tests were unchanged:

| File | SHA-256 |
| --- | --- |
| `src/search/families.py` | `9201ab4365e69c10d9243b8f3d803c48245f3441d02086a8d1e3d44632ef01d9` |
| `tests/test_hardware_family_identity.py` | `48e93834b15e2599fdf8b4f33d9e0cccb58da5caf96d9ebca6065e5806b0a1b6` |

The previous 41 focused passes and owned Ruff pass were preserved without
repeating them. One admitted, unfiltered `bash scripts/check.sh` ran through
the existing environment on actual R1001, hostname `nagimov-timur-x`, checkout
`T-1377-e2-a2`, Python 3.15.0 and uv 0.13.8. Ruff passed and **5,310 tests
passed**, including all 41 hardware-family controls, in 578.93 s, with one
FastAPI/Starlette TestClient dependency deprecation warning. Both A1 and A2
therefore passed on the integrated tree through the production parser and
helper test entry points. No dependencies, catalogue, frozen labels, check
configuration or application source changed during validation.

The exact guard from [T-1427](evidence-verifier-peak-memory.md#guardpy), with
only its union threshold changed from 8,000,000,000 to 10,000,000,000 bytes,
was 4,843 bytes, SHA-256
`73ae787e3d5e50d69c0bd89bd8c3e16f367cd6befb41d70664ed6129928bd8b1`.
It ran `bash scripts/check.sh` once with a 7,000,000,000-byte job threshold,
10,000,000,000-byte PID-deduplicated runner-union threshold, and configured
0.5 s polling. Fresh whole-host preflight found no heavy jobs; runner root
28926 had 1,226,375,168 bytes RSS, and the guard's launch preflight measured
1,308,344,320 bytes. Root had confirmed predecessor T-1412 terminal cleanup.

The run started at 02:49:26.576302 UTC and finished at 02:59:18.860472 UTC;
guard exit was 0, external elapsed time 592.399520 s, and no guard threshold
fired. Across 1,099 snapshots, sampled peaks were 5,713,379,328 bytes for the
job and 6,952,763,392 bytes for the runner union. Actual snapshot gaps were
minimum 0.526536 s, median 0.536557 s, p95 0.542926 s, p99 0.579618 s,
maximum 2.040741 s; **one gap exceeded 1 s**. These observations establish
sampled peaks only, without a continuous memory-bound claim.

All 1,637 tracked file hashes and HEAD matched before, after and at independent
cleanup. A fresh whole-host numeric process snapshot at 02:59:24.215749 UTC
confirmed all 174 observed job PIDs, their descendants and process group 76135,
plus guard PID/process group 76131, were absent. The guard session exited 0.
Full snapshots, gaps, hashes and cleanup records remain in the owned ignored
directory `data/hardware-family-check/canonical/`:

| Evidence file | SHA-256 |
| --- | --- |
| `check.log` | `f99ec8fc0d52928998a1905a6334d3324c1c0515c77d30f4fa17f62c8e2a037a` |
| `memory.jsonl` | `56b4de87e7f311470703a8a709e9e1bc4adcc4acec15974c1b6dc4c711d1cd57` |
| `frozen-before.json` and `frozen-after.json` | `6c2ae912618ea1be1bfd225a9036e8f4646977c90feabf38c875d70f5646cba7` |
| `result.json` | `5ec2711d49d2dee547d692a53a77c82aee2ee449905b08cf501615372d57b21e` |
| `cleanup-final.json` | `a5ba37f857165143ecfd269495562232bbcb10c88e1171992bfd8f398aba009f` |

The contract permits this documentation-only evidence addition after the pass.
Submission remains held pending actual other-vendor review and new native
validation placement. This component check does not replace T-1244's ranking,
recommendation, API, top-four or full-catalogue/466-dev integration evidence.
