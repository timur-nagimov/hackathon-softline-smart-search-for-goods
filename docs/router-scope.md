# Complete-router source evidence

`search.router_scope.router_evidence(product: Product) -> dict` is a pure public helper
for T-1236 integration. It returns detached JSON values:

```python
{"complete": True, "evidence": [{"field": "name", "value": "…", "reason": ""}],
 "exclusions": []}
```

`complete=False` means the supplied source does not confirm a complete physical router.
It does not remove or rename products, assert availability, prove query relevance or check
compatibility. T-1236 owns the semantic query scope and rank/FTS/API integration; exact module
search must continue to retrieve the original module. There is no shared wiring in this task.

The caller passes original catalogue Product/Variant fields. An explicit electronics
`product_type`, an explicit router noun in the complete title, and a router functional leaf
or a router device-type parameter are required. Router identities may appear after arbitrary
vendor/model prefixes. There is no vendor allowlist and no query argument. The known noun
forms cover Russian маршрутизатор/роутер and English router, including Wi-Fi, wired and LTE
source leaves. Router ancestors, numeric category IDs, descriptions, price, availability,
WAN protocols and compatibility mentions do not independently prove completeness.

Every supplied SKU title and original `Variant.raw_fields.fields.name` entry is checked.
Different normalized original titles leave identity unconfirmed, including different model
numbers. Explicit model parameters (`Модель`, `Модель устройства`, `model`) must occur as a
whole normalized span in that SKU title. Missing model parameters are not invented. Repeated
source type/device-type/delivery/model parameters are checked individually; a good value
cannot override a conflicting or unknown one. Missing optional SKU params may be supported
by explicit Product type/category fields; a missing Product type never is.

Accessory, option, chassis, service, licence/software and other-device nouns are checked
before positive router words, anywhere in the title or functional leaf. An explicit
for/compatible reference also stays unconfirmed. This deliberately conservative helper can
reject mixed modem/router identities, descriptions in titles, or unfamiliar leaves until
source evidence is reviewed. A broad `Сетевое оборудование` leaf needs an explicit router
device-type parameter; missing category paths can also use that parameter. Unknown or
conflicting supplied leaves cannot be overridden by a positive device-type parameter.
It is not a general networking taxonomy and does not infer identity from model-number lists.

Evidence entries identify the exact input field, its original string value and an optional
reason. `exclusions` contains unique machine-readable reason codes in encounter order:

| Code | Meaning |
| --- | --- |
| `type_unconfirmed` | Product type is missing, unknown or not electronics |
| `type_conflict` | A supplied SKU product-type parameter is not electronics |
| `delivery_unconfirmed` | A supplied delivery-type parameter is not physical |
| `device_type_unconfirmed` | A supplied device-type parameter is unknown or not a router |
| `model_unconfirmed` | An explicit model parameter is absent from the original SKU title |
| `accessory_or_service` | Component, option, software or service identity evidence |
| `other_device_identity` | Another device identity appears in a title |
| `incidental_router_reference` | The title describes a for/compatible relationship |
| `router_identity_missing` | A supplied complete title has no explicit router identity |
| `source_identity_conflict` | Original Product/SKU titles disagree |
| `category_conflict` | The functional leaf identifies another device |
| `category_unconfirmed` | A supplied functional leaf is unfamiliar/unconfirmed |
| `router_kind_unconfirmed` | Neither functional leaf nor device-type param corroborates router |

Callers should depend on `complete` for scope membership and use evidence for diagnosis;
these reason codes are not localized customer explanations. Calls do not mutate source
fields, cache mutable Product objects, read files, access the network or retain output aliases.

## Source and verification

[router-scope-source.json](router-scope-source.json) is the **exact original** source-only
XML title inventory from commit `4348fb85b44ba7ff01519339e203943f3085db18`, original path
`docs/qa/2026-11-26-1636/router-source-witness.json`. The lead supplied a lossless compressed
handoff with independently pinned size **283063 bytes** and SHA-256
`9cde5d0a13a7df84533724c5c130d1ced05bcd83db8407ee3412ce34dffe0f7c`, both verified before writing.
The original method, rows and feed SHA
`27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148` remain unchanged.

The witness has 166 matching-title rows. Tests reconstruct **derived Product wrappers**
using only recorded title, URL, SKU, type params, stock and categories. Vendor is absent,
prices remain unknown, and unrecorded parameter units are `None`; these are not claimed to
be full parser output. The versioned feed sample contains one genuine complete router,
TL-MR3020 SKU84937, and no expansion-module witness. Its 348 products provide actual
`parse_feed()` output for that positive and other-product/immutability controls.

All nine available LTE witnesses (84937, 371481, 372541, 424281, 462209, 490422, 535738,
535739, 535745) confirm completeness. The original modules 473263/473262 remain false
with their exact original identities. Extra genuine Wi-Fi/wired and unavailable router
controls avoid treating those nine as an exhaustive catalogue inventory or tying identity
to stock. All invented vendor/accessory/ambiguity controls are explicitly synthetic tests,
not knowledge records, source products or evaluation-label changes.

Focused verification using existing dependencies:

```sh
.venv/bin/ruff check src/search/router_scope.py tests/test_router_scope.py
.venv/bin/pytest -q tests/test_router_scope.py
```

Full canonical `bash scripts/check.sh`, merge of current origin/main and publication require
separate actual-runner serial admission. Focused helper tests do not certify T-1236 search
integration, real full-catalogue HTTP/FTS behavior or the fixed 466 DEV quality comparison.
