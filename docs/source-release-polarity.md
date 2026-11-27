# Selected-SKU release and edition polarity integration

`search.rank._constraint_status` delegates version/year evidence to
`search.release_evidence.release_status`. It passes original selected-SKU
parameter values in their original order, including repeated names. Parameter
names alone are normalized for field selection. The helper owns release grammar,
contradictions, major-version equality, exact dotted precision and year boundaries.
Group names, descriptions and compatibility targets do not establish releases.

This branch is an implementation phase, not a publication candidate. The final
reviewed prerequisites T-1407, T-1397 and T-1412, independent public audits,
full check, durable verified source/index paired 466-DEV payloads and official
quality comparison, canonical/native placement and actual other-vendor review
remain required. Frozen labels and source files are unchanged.

## Exact-source diagnostic setup

The helper modules are not published in this checkout. Diagnostic execution may
append an ignored directory to `search.__path__` containing **exact original Git
blobs**, without changing tracked helpers or replacing runtime functions.
This is provisional integration evidence, not evidence of a prerequisite merge.

Release source: original commit `55deee7`, path
`src/search/release_evidence.py`, SHA-256
`55fe21788d7c00824d26db5a55ef0afc15b070d6c3b0cb5cf1ac7ac3ba3d1054`.
Its full caller contract is `docs/release-evidence.md` at the same commit.

Edition source requested from T-1412: original implementation `87baf12`, final
author evidence commit `19bffaf494b55d053763bb670c96e3fb27cd13b4`, path
`src/search/edition_evidence.py`, expected SHA-256
`45b6f0cbe33b22418f25e124e64e61f20c11472e0cf5c9aae1be0b638cde208d`.
These edition objects were unavailable in the local vault at implementation start;
fetching the final SHA returned `not our ref`. No helper was recreated.

## Dedicated public regression coverage

`tests/test_source_release_polarity.py` creates explicitly synthetic YML and calls
the real feed builder to obtain fresh JSON and FTS. Both in-memory and FTS search
are compared to real FastAPI `/search` and direct/cached `/variant-badges` calls.
Assertions bind the selected SKU to its original parameters, price and URL and
check source nonmutation. A cheaper excluded sibling cannot replace a positive
release. Cases include attached EN and RU negatives, repeated contradictory
values in both orders, positive repetitions, major 5 versus 15, dotted precision,
unknown/malformed fields, isolated SKU titles, OS compatibility, years and
independent platform/duration/licence controls.

Initial release diagnostic: 56 passed, 2 failed in 2.93 seconds. Both strict
failures expose normalized title clause loss for
`Synthetic Meridian not 4.0; version 5.0`. A narrow ownership request covers
preserving the already-filtered title's punctuation before delegation; neither
compatibility-removal expression needs to change. Tests have not been weakened.
Owned Ruff passes. Full suite, full-feed, DEV and publication were not run:
the current task contract reserves these for admitted later phases.
