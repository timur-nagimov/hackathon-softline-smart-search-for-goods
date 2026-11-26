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
