# Scoped retrieval exclusions

`search.understand.understand` preserves the normalized original query and adds
`constraints.excluded_entities` only when an explicit RU `не` / `без` or EN
`not` / `without` clause resolves to supplied catalogue evidence. Positive
identity, intent and licence constraints are interpreted from the remaining raw
text, so layout correction, optical units, decimal terms and software versions
keep their existing behavior. `не только` and `not only` are nonexclusive.

The JSON field is a list of `{kind, target, matched}` objects:

| kind | target | Meaning |
| --- | --- | --- |
| product | Exact `Product.product_key` string | Exclude that family |
| vendor | Actual catalogue vendor string | Exclude its vendor identity using the existing legal-name normalization |
| category | `{product_keys: [string, ...]}` | Exclude the resolved members of that category in this catalogue snapshot |

`matched` is the exact raw span including its negative marker, for example
`without Microsoft`. The longest complete known name immediately following a
marker wins. Exact product names take precedence over identical vendor/category
labels; catalogue vendor forms take precedence over category labels. Catalogue
category labels and existing alias/slang rows resolve to genuine family keys.
A vendor-page slug is accepted only when corroborated by the supplied vendor
name or its own product brand. Unknown words receive no fuzzy, layout or
transliteration correction on the negative side. No synthetic aliases are added
to knowledge. Existing source evidence is retained when a knowledge row resolves
the negative span.

`search.understand.is_excluded(product, excluded_entities) -> bool` is the shared
consumer helper. Consumers must use the interpretation for the same catalogue
snapshot; category membership is resolved once, not inferred from broad ancestors
again. `positive_query(query, excluded_entities) -> str` removes those exact raw
spans for lexical/FTS retrieval. Public `search.rank.search` uses it before FTS,
intent accessory checks and lexical scoring, and removes excluded families before
relevance scoring and fallback selection. Its `relevant_count` describes allowed
families only. Fewer than four results are returned if explicit exclusions leave
fewer than four actual families; excluded cards never fill the minimum.

`excluded_entities` and `unavailable_identity` are retrieval metadata, omitted
from SKU `constraint_status`, constraint scores and licence explanations. The
per-SKU evaluator also ignores both keys when called directly. Neither metadata
key is evidence about version, platform, seats or purchase eligibility.

General English `office` / `office suites` uses the existing sourced
`office-suites` semantic category, both with and without negatives. This is a
workplace category, while exact qualified product names keep their product
identity and requested edition/year. The scope clarification was authorized in
task amendment #2948/#2949; knowledge files remain unchanged.

The parser is bounded to known identity prefixes, not universal negative grammar.
Multiple clauses each need their own marker. Unrecognized negative text is kept
unchanged and creates no exclusion. Negated numeric comparisons, arbitrary
conjunction scopes and negative SKU predicates are outside this interface.

T-1233 must apply the same helper to assembled recommendations and presentation
and hide retrieval metadata from licence controls. T-1218 audits that integration;
this task changes direct retrieval only. No API, UI, recommendation, shared model,
knowledge or frozen evaluation files are changed here.

## Verification

`tests/test_negation_retrieval.py` exercises unchanged source fixture products and
an explicitly synthetic neutral catalogue through public search, in memory and
SQLite. It covers all three selector kinds, positive requirements, corrected
identities, exact negative names, nonexclusive/unknown clauses, sparse allowed
catalogues, FTS masking, SKU metadata and general English office identity.

Full-catalogue evidence uses ordinary consumer-owned files in
`data/negation/verified`, copied from the stable R1002 handoff after lead message
#2925 supplied independent expectations. The original feed is dated 2026-11-25;
the snapshot was acquired 2026-11-26. All four hashes, index metadata/feed binding,
SQLite integrity and 12,538 FTS rows were verified before measurement.

| File | Independently expected and observed SHA-256 |
| --- | --- |
| feed.xml | 27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148 |
| index/products.json | f59dc02ce25f843b2b735a3ab2ff0526926881ad0d3c98549cce9da64d21f4ab |
| index/search.sqlite3 | 68f6deaae6e917a30c1e9ddffeb55a0606e08544b29d4f10b3d57925c89b04c6 |
| index/metadata.json | 9802bf329bbd46a135651d55b30c69b2efd4e511e309c9312bc480614e61c7ef |

The paired baseline is reviewed main `4b88025` understanding/rank, with the same
remaining runtime and inputs in both arms. The seed is zero. Capture uses only
the fixed 466 DEV queries, never held-out tuning. Complete public response bodies
are retained as separate gzip JSONL archives, alongside 20 complete source control
pairs, the harness and comparison manifest under ignored `data/negation/`.
The manifest identifies all runtime/frozen input hashes and all response hashes.
These ordinary artifacts are retained for independent consumer verification.
