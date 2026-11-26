# Purchase terms for functional alternatives

`recommend(query, products, matched_keys, knowledge_dir="knowledge", *, now=None)`
keeps its public signature. Initial SKU selection for `alternative` cards now
uses the same three-valued SKU evidence and ordering as direct search
(`rank._select_variants`, imported at runtime to avoid a circular module import).

Only explicitly parsed `duration_months`, `users`, `devices` and `license_type`
transfer. Shared `understand(query, products, knowledge_dir)` interprets the
original query, preserving raw numeric validation and recovered keyboard-layout
terms. Filtering its constraints does not add query syntax. Source version, year, edition, OS and
OS edition describe a different product identity and are not applied to the
replacement. Complements and certified compatibility bindings retain their
existing SKU selection and evidence checks.

Selection also checks the replacement's own explicit version, year, edition and
OS parsed from its catalogue product name. These identity requirements precede
purchase-term ordering, as in direct search. They come from the target, never
from the source request. This distinction selects the fully identified Astra
Special Edition SKU 482095 instead of an abbreviated academic ALSE variant.

Both curated alternatives (including sources absent from the feed) and generated
same-category alternatives use this selection. After target identity, fewer
conflicts, then fewer unknown constraints, precede availability, known price,
price and SKU tie-breaks, as in direct ranking. All requested purchase terms are evaluated together.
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

Review S-1264 identified that reparsing a normalized raw query lost layout terms
and discarded signs or malformed separators. Commit `2a69f72` replaces that
reparse with the shared original-query interpretation. Nineteen new controls
cover real HTTP and direct recommendation calls, the wrong-layout Windows
two-year request, negative/signed/fractional/malformed durations, novel valid
fractional terms in both orders, and a synthetic layout user-count/renewal query.
Ten failed on the rejected code; all 132 recommendation tests passed after the fix.

The fresh fixed-tree comparison `270ed95` → `2a69f72` retains all 466 complete
API responses and full official reports in a lossless reversible archive under
[`review-fix/`](alternative-purchase-terms/review-fix/). All complete responses,
selected SKUs and official engine quality metric objects are identical in this
DEV corpus. The new layout/malformed-input behavior is proven by the separate
real-entry regressions, not an improvement observed in those frozen DEV queries.
Both runs pin hash seed 0 and the same injected recommendation clock; only
`recommend.py` changes between their fixed trees. Raw artifacts total
40,647,725 bytes, below the authorized 50 MiB limit. Reconstruction verifies both
full uncompressed and compressed SHA-256 values. Final integrated evaluation
after later tasks still belongs to T-1155; no timing or held-out tuning claim is made.

The scoped comparison of commits `1eb9636` and `bdd0e8c` used all 466 frozen DEV
queries through the real full-index API. Exactly one complete response changed:
`продление AnyDesk` gained licence-status verdicts and explanations for two
alternatives. No DEV selected SKUs changed. All official per-query,
per-phenomenon and aggregate engine quality metrics were exactly equal:
Hit@1 0.9586956521739131, Recall@4 0.9652173913043478, nDCG@10
0.9671539574701183, MRR 0.9615424430641821, intent accuracy
0.924892703862661, empty rate 0 and four-card rate 1. The Windows term defect
is covered separately by the genuine fixture API/direct-target regressions;
this DEV corpus does not demonstrate a SKU-selection improvement for it.

The older comparison above measures the T-1204 change on the fixed `d54396f` base. It excludes
the later T-1249 shared capacity fix and is not final merged-runtime evidence.
No held-out tuning or timing comparison was performed. Hash seed was uncontrolled;
the official reports' latency fields are unused. The initial `before` engine-only
run and cancelled `final-before` engine-only run are preliminary and excluded.
Its original raw payloads are now unavailable following the previous lead's
workspace cleanup (lead message #2666); the earlier #2475 hash verification is
historical. The newly committed `review-fix/` pair supplies durable current evidence.

Reviewed T-1249 was integrated through `origin/main` at `af453bb` in merge
`2850cfa`. Four synthetic recommendation
controls distinguish repeated exact device assertions `5` and `50` from the
explicit interval `5-50` for a request of `20`. All four now pass: both orders
of contradictory exact assertions remain conflicts, and an explicitly supported
range is selected ahead of a cheaper contradictory SKU. The complete recommendation
suite (`uv run --offline --no-sync pytest -q tests/test_recommend*.py`) passed
all 113 tests after integration, including both genuine Windows API cases.
Before that dependency, the focused purchase-term file had 23 passes and 3 failures.
At `bdd0e8c`, the initial 52 purchase-term/observation-date tests passed.
The required project check is `bash scripts/check.sh`; its final result is
recorded with the task submission. The earlier 466-query pair is unchanged and
retains its original source scope.
The separate selected-source certificate binding defect belongs to T-1253;
this change preserves the existing compatibility gate and does not claim to fix it.
