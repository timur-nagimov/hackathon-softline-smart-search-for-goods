# Purchase terms for functional alternatives

`recommend(query, products, matched_keys, knowledge_dir="knowledge", *, now=None)`
keeps its public signature. Initial SKU selection for `alternative` cards now
uses the same three-valued SKU evidence and ordering as direct search
(`rank._select_variants`, imported at runtime to avoid a circular module import).

Only explicitly parsed `duration_months`, `users`, `devices` and `license_type`
transfer. The existing query parser and normalization determine these values;
this change does not add query syntax. Source version, year, edition, OS and
OS edition describe a different product identity and are not applied to the
replacement. Complements and certified compatibility bindings retain their
existing SKU selection and evidence checks.

Both curated alternatives (including sources absent from the feed) and generated
same-category alternatives use this selection. Fewer conflicts, then fewer
unknown constraints, precede availability, known price, price and SKU tie-breaks,
as in direct ranking. All requested purchase terms are evaluated together.
The algorithm can select an unavailable matching SKU ahead of an available
conflicting SKU, following the existing ranking contract. Catalogue availability
and variant availability remain the supplied observations.

Alternative cards with parsed purchase terms add `constraint_status`, mapping
only those requested keys to `match`, `conflict` or `unknown`. Missing metadata
never proves fulfilment. Human explanations state each verdict in Russian;
conflicts and unknowns remain visible alongside the original suitability caveat.
A term match does not establish feature equivalence, platform compatibility or
that a support SKU is a new licence. For example the genuine 24-month Astra SKU
482095 is feed-labelled technical support; requesting a new licence separately
requires suitable evidence for that term as well.

All existing card fields are retained. `selected_sku`, price, URL, picture and
commercial badges come from the selected target variant. Generated
`provenance.catalog_observations.target` records that same SKU and URL. The
source witness remains independent. Original feed dates, shared-date validation,
null dates and their explicit caveat follow
[the existing observation policy](recommendation-observation-dates.md).
Curated source dates and relationship provenance are unchanged. The supplied
product objects, relation dictionaries and nested evidence remain unmodified.

Validation uses genuine feed-fixture `/search` requests for `Windows 10 на 2 года`
and `Windows 10 Pro на 2 года`, public `recommend()` calls and direct target
search. Both select available Astra Special SKU 482095 with its own 8400 RUR
price and URL. Synthetic controls explicitly cover 18 months, 17 users, 9 devices,
new versus renewal licences, jointly requested constraints, contradictory and
missing metadata, absent sources, historical/unknown dates, certified bindings,
complements, unconstrained requests and empty variant lists.

Run `uv run --offline --no-sync pytest -q tests/test_recommend_alternative_terms.py`.
Full-feed DEV comparison and reproducibility instructions are recorded under
[`alternative-purchase-terms/`](alternative-purchase-terms/).
