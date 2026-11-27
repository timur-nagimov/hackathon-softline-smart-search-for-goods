# Hardware family diversity integration (T-1244)

`search.rank.search` and `search.recommend.recommend` consume the independent
`search.families.hardware_family_identity(Product)` contract. A proven key is
opaque, derived diversity metadata; original product keys, SKUs, URLs, names,
prices, variant lists and source fields remain unchanged. Proven cards expose
the helper's fresh `family_identity` evidence. Unconfirmed hardware and software
retain their exact product keys. No vendor, category or URL similarity establishes
a family in this integration.

The [T-1240 witness](audits/family-diversity/README.md#minimal-server-failure-witness)
joins genuine original XML SKUs 467607/467608/467609 to one complete
`Rack-сервер DEPO Storm 3470E2A` model. The independent helper additionally
requires original vendor, server series, type, category, title and variant
agreement. Its exact implementation is prerequisite T-1377, commit
`4bd408a818fe3be4157c7591b8f8bf0658c4857a`, source SHA-256
`9201ab4365e69c10d9243b8f3d803c48245f3441d02086a8d1e3d44632ef01d9`.
See that component's `docs/hardware-family-identity.md` after reviewed assembly.

Ranking establishes relevance, exclusions and selected-SKU constraint verdicts
before selecting one representative per family. Representatives preserve identity
priority and prefer fewer conflicting/unknown selected-SKU constraints. Within
one proven family, an explicitly requested original SKU/article or a complete
textual source parameter value can select its configuration ahead of commercial
tie breakers. Pure numeric parameter values cannot establish configuration fit.
This bounded comparison supplies no new constraint or compatibility verdict.
The chosen cards retain their original scores and source-selected variants.

`relevant_count` counts surviving relevant family representatives. When multiple
configurations were suppressed, additive `family_diversity` metadata reports
`suppressed_configurations`, `suitable_family_count` (all existing constraint
verdicts match), and `shortage`. If this reveals fewer than four suitable families
for a hardware-category request, unrelated fallback cards are omitted and each
remaining explanation states the confirmed count. Existing honestly labelled
fallback behavior otherwise continues. Missing source proof remains ambiguity;
an unconfirmed key is not a claim that its model is independently distinct.

Recommendations exclude matched families as well as matched product keys.
Candidates retain existing relation evidence and selected-SKU checks, and query
exclusions apply before they can occupy a family slot. All eligible candidates
are checked before one representative is chosen, so an earlier conflicting
configuration cannot hide a later matching SKU. Category alternatives retain
their caveats, observations and dates; family identity never certifies equivalence
or compatibility. Relations and software editions remain separately sourced.

## Bounded verification

`tests/test_hardware_family_diversity.py` pins the genuine fixture hash
`33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678` and
independently compares all four witness rows' original fields, parameters and
attributes. Only these four offers reach the production parser/build entry points.
They yield two families for `сервер` and `сервер Depo`, with honest shortage.
Separately labelled synthetic copies add unseen CPU configurations, explicit
distinct models and another vendor. With four suitable models, top four contain
one Storm representative; DEPO scope remains DEPO. Exact SKU and CPU requests,
software groups, insufficient family evidence, recommendation constraints,
exclusions, source fidelity and catalogue nonmutation have strict controls.
Search controls exercise memory, a fresh tiny FTS index, injected HTTP and indexed
HTTP via TestClient. No server remains running. These are fixture controls, not
catalogue quality or performance measurements.

At the bounded checkpoint, the helper is absent from local main. Its exact git
bytes are stored only under ignored
`data/hardware-family-integration-check/overlay/search/families.py`; no unowned
tracked source is recreated. Reproduce using the installed environment:

```bash
.venv/bin/python -c 'import search; search.__path__.append("data/hardware-family-integration-check/overlay/search"); import pytest; raise SystemExit(pytest.main(["-q", "tests/test_hardware_family_diversity.py"]))'
.venv/bin/ruff check --config 'lint.isort.known-first-party = ["search"]' src/search/rank.py src/search/recommend.py tests/test_hardware_family_diversity.py
```

The Ruff first-party override accounts for the prerequisite module's absence
from the tracked tree; it changes no lint selection or application settings.
Once the reviewed helper is assembled, ordinary pytest/Ruff imports apply.

## Mandatory remaining gates

This bounded phase is not final acceptance. Reviewed current-main assembly of
T-1243/T-1237/T-1377 and completed parser/rank/API checkpoints is still required.
No whole-tree neighbour merge, full feed, full suite, DEV benchmark or publication
was authorized in this phase. Full-catalogue durable independently hash-verified
custody, complete paired 466 DEV response bodies with official quality/no-regression
analysis, independent T-1240 public selected-SKU checks, canonical
`bash scripts/check.sh`, actual other-vendor/Claude account review and new native
validation remain unverified. Tiny overlay passes do not replace these gates.
