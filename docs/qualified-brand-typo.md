# Qualified brand typo recovery

The parser uses the ordinary `search.identity_candidates.candidate_identities`
helper to propose a bounded leading-brand correction from supplied catalogue
names and sourced aliases. It does not add generated typo aliases to knowledge.
For example, `atsra linux special edition` can identify the supplied Astra Linux
Special Edition product while retaining the original normalized query and the
`typo` mechanism.

The untouched suffix still passes the existing family and edition guards. A
corrected brand does not prove that an unknown edition, plan or year exists.
Version, year, capacity, platform, term and licence requirements remain available
for selected-SKU verification. Exact sourced identities take priority over edit
proposals; a complete-name span cannot authorize trailing unknown plan words.

Negative identities are interpreted before brand repair, as described in
[negative identity scope](unresolved-negative-identity.md). Thus
`Independent Utility without neubla Ledger Basic Edition` keeps Utility as the
positive identity and does not apply Basic Edition to it. The misspelled negative
name does not invent a Nebula exclusion.

When a corrected requested identity is absent, `unavailable_identity` uses its
interpreted spelling. Raw response query and normalized query retain the user's
spelling, and all independent requirements remain in the constraints mapping.
The integration's twenty realigned spelling assertions compare those fields and
the exact corrected constraints; no cases or fallback-card assertions were removed.

`tests/test_qualified_brand_typo.py` covers genuine Astra and Microsoft names,
neutral synthetic families, exact-before-edit priority, unknown qualifications,
negative polarity, raw invalid terms and platform boundaries. Tests in
`tests/test_unavailable_identity_retrieval.py` exercise the strict absence contract
through memory and FTS retrieval.

```sh
uv run --offline --no-sync pytest -q tests/test_qualified_brand_typo.py \
  tests/test_unavailable_identity_retrieval.py
```
