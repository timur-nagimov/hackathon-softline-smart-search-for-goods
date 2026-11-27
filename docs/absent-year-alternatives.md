# Functional alternatives for absent product identities

`recommend(query, products, matched_keys, knowledge_dir, *, now=None)` keeps its public
interface. For `constraints.unavailable_identity`, it consumes
`search.alternative_family.resolve_alternative_families` from T-1380 using the original
query, its existing `QueryUnderstanding`, the same catalogue, and a snapshot containing
`load_knowledge(directory)` aliases plus the existing parsed `relations.yaml` document.
No new identity parser, knowledge edge or year-specific rule is introduced.

The helper proposes relation anchors. They never enter `matched_keys`, the query's
entities, strict results or relevance counts. An unavailable identity also prevents a
caller-supplied anchor from selecting the ordinary matched-product recommendation path.
Only proposed functional alternatives enter the existing evidence and card gates;
complements and compatibility edges are not inherited from an absent release.

For `Microsoft Office 2021 для дома и бизнеса`, the current Office catalogue product
anchors the existing outgoing МойОфис and Р7-Офис relations. Office 2021 remains absent,
with no strict matches. The API may retain ordinary nonrelevant fallback results while
these separately labelled recommendations explain the functional options. Available
Office 2024 and generic Office retain their existing recommendation behavior.

The consumer rejects future alias observations using its injected clock, then applies
the existing relation date/source/direction/evidence gates. Proposed targets pass the
shared `is_excluded(product, excluded_entities)` helper for the original interpretation.
The helper's unavailable identity already retains positive identity text after resolved
exclusion and purchase spans; the integration does not delete words or parse negation.
An excluded Microsoft vendor can still leave domestic targets available. An excluded
target product, target vendor or office category cannot reappear through this new path.
This scoped filtering does **not** establish T-1233's pending protection of every other
recommendation/API/UI path.

Only the existing transferable purchase constraints (duration, users, devices and licence
type) reach the existing target SKU selector. The target keeps its own identity. Selected
price and URL come from that SKU; missing or conflicting target metadata remains unknown
or conflicting. A matching renewal metadata field does not establish the customer's
entitlement to renew; T-1357's later shared entitlement integration remains required.
Requested source year, edition and platform are not claimed as replacement fulfilment.

The original relation reason, caveat, source and date remain unchanged. Each new card's
explanation states that the requested product is absent, that the relation describes its
family, and that the requested version and edition are unconfirmed. Compatibility badges
remain ineligible. `provenance.family_resolution` adds detached evidence:

```text
requested_identity: original constraints.unavailable_identity
source_family: typed verified family alias target
source_product_keys: existing relation anchors, not requested-release matches
evidence.family_alias: complete original family alias
evidence.alternative: complete original functional alternative relation
```

All original relation fields remain at the provenance root. Existing cards without this
family-resolution path retain their original provenance. No catalogue, source, knowledge,
evaluation query, split or label was changed. Only the three task-owned paths changed;
there is no shared wiring edit.

## Bounded implementation evidence

Base: `b48db30`; tests commit `207551e`; implementation commit `4c6658e`.
Actual host: `10.211.59.139-vpn.dhcp.yndx.net`.

T-1380 is not merged into this checkout. Diagnostics loaded the exact Git blob
`10f61bc7324375e50adb9b5671b8a471d9f607c3:src/search/alternative_family.py` in memory
as `search.alternative_family` before invoking pytest. No substitute helper, tracked helper
copy, test skip or unowned source edit was used. This is diagnostic evidence against the
documented prerequisite, not evidence of a reviewed merged dependency. Native tests of
this new path require that dependency to be present.

- A1/A2 dedicated tests: `tests/test_absent_year_alternatives.py` — **22 passed in 3.17s**
  with the exact source overlay. Real fixture API and direct calls cover both Office 2021
  word orders, Office 2024, generic Office, strict absence, selected SKU price/URL,
  original relation evidence, and vendor/product/category exclusions. Synthetic Helio
  Ledger release 2022 and Enterprise Edition controls cover another sourced family,
  joint target term/user/renewal metadata selection, unknown/conflicting metadata,
  unknown/no-relation/reversed/wrong-type/future-date negatives and mutation isolation.
- Existing bounded controls: `test_astra_real_categories_and_office_alternatives`,
  `test_incidental_or_unknown_request_cannot_trigger_absent_family`,
  `test_absent_family_has_real_target_and_no_fake_source` in `tests/test_recommend.py`,
  and `test_a2_identity_platform_independent_and_all_terms_jointly_checked` in
  `tests/test_recommend_alternative_terms.py` — **12 passed in 0.78s**, same overlay.
- Focused ruff for `src/search/recommend.py` and `tests/test_absent_year_alternatives.py`:
  **All checks passed**. `git diff --check`: passed.
- Initial red run: **8 failed, 10 passed**. Seven failures exposed missing absent-identity
  alternatives. One newly authored generic Office assertion incorrectly prohibited
  existing additional related families; it was corrected before the first tests commit
  to require both sourced Office alternatives while preserving other valid families.
  No existing test or contract oracle was weakened. The first implementation run passed
  all 18 then-existing controls; four further anchor/exclusion controls brought it to 22.

After reviewed dependencies are integrated, the native focused command is:

```bash
.venv/bin/python -m pytest tests/test_absent_year_alternatives.py -q
```

## Remaining acceptance gates

Required `bash scripts/check.sh`, genuine full-index FTS/SKU integration, frozen 466 DEV
raw before/after captures with official quality comparison, independent other-vendor
review, and native/publication validation have **not** run. The bounded implementation
contract and lead messages #5010/#5020 permit tiny focused checks only; T-1342 currently
owns full-check admission. There is no quality/no-regression or final acceptance claim.
Final reviewed-merge prerequisites remain T-1233 and T-1380. Full source custody/hash
freezing, actual-host admission and original validation guards still apply. The branch
must merge current `origin/main` and complete the required project check when admitted.
