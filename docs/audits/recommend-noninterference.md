# Recommendation noninterference and provenance audit

Scope: SPEC F4/AC6, public `search.recommend.recommend`, fixed clock
2026-11-26 12:00 UTC. This audit changes tests and this note only.

## Existing coverage and additions

`tests/test_recommend.py` already covers Astra category diversity, Office alternatives,
five task templates, absent FineReader recognition, incidental-name rejection, real target
resolution/deduplication, invalid evidence, compatibility eligibility and exact SKU
bindings, expired matrices, unavailable-category alternatives and asset paths.
`tests/test_relation_data.py` validates curated relation references and evidence.
Those checks are not repeated as separate new acceptance tests here.

`tests/test_recommend_noninterference.py` adds these result-based cases:

| Case | Data | Observation checked |
| --- | --- | --- |
| Astra → Office → backup → unrelated → Astra | Genuine fixture and repository knowledge | Caller products, matched identities and earlier results remain unchanged; repeated output agrees |
| Duplicate Astra identities plus Office, both linking office alternatives | Genuine fixture and repository knowledge | One card per target; source/date/reason/relation belong to one actual eligible edge; matched-key order does not change output |
| Caller edits returned categories, variant parameters or template entry IDs | Genuine fixture; edit marker explicitly synthetic | Catalog and subsequent calls retain their original values |
| Caller edits one workplace card's nested template entries | Genuine fixture; edit marker explicitly synthetic | Sibling cards retain their independent evidence |
| Valid directed certificate, target-only lookup, then swapped identities | Synthetic products and certificate-shaped YAML | Positive forward result, no invented inverse, no transfer of SKU-bound certificate when only endpoints are swapped |
| Invalid future edge, valid task edge, repeated task edge, valid matrix to same target | Synthetic products and evidence | Invalid edge cannot suppress valid evidence; duplicate matches/edges yield one card with coherent task evidence and no compatibility badge |

All real-card checks resolve identity, selected SKU, URL, variants and categories against
the supplied catalog. Synthetic controls use `synthetic:` IDs and `example.org` URLs;
they establish behavior only, never real compatibility or measured catalog quality.
No network acquisition, full-feed measurement or website-quality claim is involved.

## Findings resolved by T-1082

1. Returned `category_ids` aliased the caller's Product list. Changing a recommendation
   card mutated the genuine catalog and contaminated later responses. Initial regression:
   `test_genuine_returned_card_edits_do_not_change_catalog_or_later_calls[categories]`.
   Reported to lead in message #1434; production owner fix assigned T-1082.
2. Workplace sibling cards shared nested `task_templates[*].entry_ids`. Editing one card
   changed the other cards' evidence within that response. Initial regression:
   `test_genuine_sibling_cards_have_independent_template_evidence`.
   Reported in message #1438 for inclusion in T-1082. Separate later calls already reload
   knowledge independently; this finding concerns siblings in one call.

The initial audit found six other cases passing. Neither finding duplicates the existing
recommendation tests; agflow search for recommendation mutation/noninterference returned
no prior finding before the first report. Suggestion snapshot auditing concerns a different
entry point and is not claimed here.

Minimal public-entry reproduction for both findings (run from repository root):

```bash
uv run --offline --no-sync python -c 'from copy import deepcopy; from datetime import UTC, datetime; from search.feed import parse_feed; from search.recommend import recommend; p=parse_feed("tests/fixtures/feed_sample.xml"); before=deepcopy(p); c=[card for card in recommend("audit",p,["group:286676"],now=datetime(2026,11,26,12,tzinfo=UTC)) if card["task_templates"]]; siblings=deepcopy(c[1:]); c[0]["category_ids"].append("synthetic:caller-edit"); print("catalog preserved:",p==before); c[0]["task_templates"][0]["entry_ids"].append("synthetic:caller-edit"); print("siblings preserved:",c[1:]==siblings)'
```

Before the fix, both printed values were `False`. After merging T-1082, the command prints
`catalog preserved: True` and `siblings preserved: True`.
To replay all audit assertions:

```bash
uv run --offline --no-sync pytest -q tests/test_recommend_noninterference.py
```

## Validation

Initial focused run: six passing cases, category isolation failure; the additional sibling
isolation case also failed independently.

Final replay after merging `origin/main` at `1817512` (reviewed T-1082):

- `uv run --offline --no-sync pytest -q tests/test_recommend_noninterference.py`:
  **8 passed**, including both previously failing isolation regressions.
- The exact public-entry command above printed **True / True** for catalog and sibling
  preservation.
- `bash scripts/check.sh`: **ruff passed; 723 tests passed** in 26.48 seconds.

A1 is covered by the repeated/interleaved, mutation, real-target/provenance, duplicate-source
and directed-matrix assertions. A2 is covered by the case inventory, explicit data labels
and public reproduction above. Both findings are resolved; no remaining audit defect was
observed. Tests remain strict; no skips, expected failures or product edits by this task.
