# Hardware family diversity integration (T-1244)

`search.rank.search` and `search.recommend.recommend` consume the independent
`search.families.hardware_family_identity(Product)` contract (T-1377, see
[hardware-family-identity.md](hardware-family-identity.md)). A proven key is
opaque, derived diversity metadata; original product keys, SKUs, URLs, names,
prices, variant lists and source fields remain unchanged. Proven cards expose
the helper's fresh `family_identity` evidence. Unconfirmed hardware and software
retain their exact product keys and stay distinct cards. No vendor, category or
URL similarity establishes a family in this integration, and rank/recommend add
no family grammar of their own: products the helper leaves unproven (for example
INFERIT RS108/RS212 configurations) are not collapsed here.

The [T-1240 witness](audits/family-diversity/README.md#minimal-server-failure-witness)
joins genuine original XML SKUs 467607/467608/467609 to one complete
`Rack-сервер DEPO Storm 3470E2A` model. The helper additionally requires original
vendor, server series, type, category, title and variant agreement.

## Search

Ranking establishes relevance, exclusions and selected-SKU constraint verdicts
before selecting one representative per family. Representatives preserve
relevance and identity priority and prefer fewer conflicting/unknown selected-SKU
constraints. Within one proven family, an explicitly requested original
SKU/article or a complete textual source parameter value can select its
configuration ahead of commercial tie breakers. A value or identifier mentioned
under `без`/`не`/`кроме` (`without`/`not`/`no`) counts against its configuration
instead: `сервер Depo без Xeon Gold` keeps a Xeon Silver configuration of each mixed
model and `кроме 467609` never selects 467609. Scope follows the software-modifier
rule: punctuation and `но`/`а`/`but`/`однако` end it, and `не только`/`кроме того`
are not negations. Pure numeric parameter values cannot establish configuration fit. This comparison supplies no new constraint
or compatibility verdict. The chosen cards retain their original scores and
source-selected variants.

Deduplication applies to every card, including fallback, so a response never
shows two configurations of one proven model. `relevant_count` counts surviving
relevant family representatives. When relevant configurations were collapsed,
additive `family_diversity` metadata reports `suppressed_configurations` (relevant
configurations represented by another card of their family),
`suitable_family_count` (relevant representatives whose existing constraint
verdicts all match) and `shortage`. Collapsed fallback configurations say nothing
about the query, so unrelated queries carry no such metadata.

If a hardware-category request has fewer than four suitable families after
collapsing, `shortage` is true and each relevant card's explanation states the
confirmed count. Honestly labelled fallback cards (`relevant: false`) still pad
the response as SPEC AC-4 requires; they are never counted as suitable families
or as satisfying a vendor scope.

## Recommendations

Recommendations exclude matched families as well as matched product keys.
Candidates retain existing relation evidence and selected-SKU checks, and query
exclusions apply before they can occupy a family slot. All eligible candidates
are checked before one representative is chosen, so an earlier conflicting
configuration cannot hide a later matching SKU. Category alternatives retain
their caveats, observations and dates; family identity never certifies equivalence
or compatibility. Relations and software editions remain separately sourced.

## Verification

`tests/test_hardware_family_diversity.py` pins the genuine fixture hash
`33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678` and
exercises memory search, a fresh FTS index, injected HTTP and indexed HTTP:

- Full genuine fixture (348 products): `сервер` and `сервер Depo` show exactly
  one Storm 3470E2A configuration among all results, four relevant cards in the
  top four (all DEPO for `сервер Depo`), no shortage and distinct family keys.
- The four witness offers alone (fields, parameters and attributes compared
  with the T-1240 audit row by row) yield two families for `сервер` and
  `сервер Depo`, with an honest shortage and no duplicate configuration.
- `сервер dell`, `антивирус касперский` and `ноутбук` keep at least four cards
  with sections and explanations and carry no family metadata.
- Separately labelled synthetic copies add unseen CPU configurations, explicit
  distinct models and another vendor: four suitable models give one Storm card
  in the top four, and other-vendor cards follow as labelled fallback.
- Negated CPU series and SKUs (`без`/`кроме`/`не`, plus `кроме того` and
  `Xeon Gold, но не 467609` controls) never pick the excluded configuration, on
  the full fixture, the synthetic catalogue and recommendations.
- Exact SKU and CPU requests, selected-SKU term constraints, software groups,
  insufficient family evidence, recommendation constraints, exclusions, category
  alternatives, source fidelity and catalogue non-mutation have strict controls.

These are fixture controls, not catalogue quality or performance measurements.
