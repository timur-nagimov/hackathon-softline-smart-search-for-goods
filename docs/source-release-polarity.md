# Selected-SKU release and edition polarity integration

`search.rank._constraint_status` delegates version/year evidence to
`search.release_evidence.release_status`. It passes original selected-SKU
parameter values in their original order, including repeated names. Parameter
names alone are normalized for field selection. The helper owns release grammar,
contradictions, major-version equality, exact dotted precision and year boundaries.
Group names, descriptions and compatibility targets do not establish releases.

`_sku_identity_title` retains both original compatibility-removal expressions,
but returns the filtered original text. Its only production caller is the release
branch. This preserves semicolons, number boundaries and malformed punctuation
for the helper rather than destroying evidence before interpretation.

`_variant_edition` delegates the ordered original edition parameter values and
original SKU title to `search.edition_evidence.edition_status`. Nonempty unknown
fields cannot be repaired by a title, and title contradictions veto confirmation.
The existing `_edition_status` product-title identity evaluator is unchanged.
Fallback cards also evaluate their actual selected SKU's edition, with `unknown`
when no SKU exists. Their edition explanation follows that verdict. Product-level
edition relevance and fallback sorting are unchanged; a positive sibling cannot
certify the cheaper selected SKU.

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

Release source: original commit `55deee72bdf63d6c69c634324946702f56607453`, path
`src/search/release_evidence.py`, SHA-256
`55fe21788d7c00824d26db5a55ef0afc15b070d6c3b0cb5cf1ac7ac3ba3d1054`.
Its full caller contract is `docs/release-evidence.md` at the same commit.

Edition source from T-1412: original implementation `87baf12`, final
author evidence commit `19bffaf494b55d053763bb670c96e3fb27cd13b4`, path
`src/search/edition_evidence.py`, expected SHA-256
`45b6f0cbe33b22418f25e124e64e61f20c11472e0cf5c9aae1be0b638cde208d`.
These edition objects were unavailable in the local vault; ROOT recovered the
original Git blob and relayed lossless packets in messages 5053/5054. Independent
decoding verified exactly 4,125 bytes and the expected SHA-256 before execution.
Both helpers are read-only under the owned ignored
`data/source-release-integration-check/overlay/`; no helper was recreated.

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

Edition cases cover Special, Common and novel Cobalt labels; RU/EN exclusions,
attached qualifiers, unknown fields, absent/title fallback, repeated positive and
negative fields in either order, distinct editions and title contradictions.
The helper contract returns `unknown` for mixed positive/negative editions and
for a contradictory title vetoing a positive field. These expectations follow
the original helper, while explicit exclusions alone return `conflict`.

The initial release diagnostic (56 passed, 2 failed) exposed normalized title
clause loss for `Synthetic Meridian not 4.0; version 5.0`. The authorized
return-line change resolves both strict cases. An exact-byte comparison verifies
both compatibility expressions and all surrounding filtering code are unchanged.

The expanded 100-case diagnostic against exact baseline rank source at
`b48db3049e34558dcd76aeeca7901a9d6ebcee9e` reports 52 failed, 48 passed in
0.89 seconds. Baseline rank source SHA-256:
`6cdafbdcf64661b0564009413ecb8df34b7a5db723e3db3dc844171290b672e3`.
Final caller integration reports **100 passed in 1.27 seconds**, with one existing
Starlette TestClient deprecation warning. An intermediate 98/2 result exposed a
fallback-card issue: a neutral family with both positive and negative edition
SKUs selected the cheaper negative SKU but copied aggregate edition `match` onto
its card. Formal contract extension 5064/5065 authorized correcting only that
fallback edition status/reason block. Both strict memory/FTS regressions now
verify card and direct/cached endpoint `conflict` plus a matching explanation.

The diagnostic invocation (after recovering the exact read-only helpers) is:

```sh
uv run --offline --no-sync python -c 'import search, pytest; from pathlib import Path; search.__path__.append(str(Path("data/source-release-integration-check/overlay").resolve())); raise SystemExit(pytest.main(["-q", "tests/test_source_release_polarity.py", "--tb=short"]))'
```

For the baseline run, use the same test file and prepend the directory holding
the exact baseline `rank.py` to `search.__path__` instead. No runtime evaluator
or query interpreter is mocked. Logs and a hash manifest remain under the owned
ignored diagnostic directory. Log SHA-256 pins:

- `before.log`: `060d90516617da748689bfecab62375781a0d8d531b3153a19baa3555b65109f`
- `after.log`: `9f6f3d9f75e41b218d7172ed65239e72422d9bfcf275ae22c294ae231125d672`

Both helper lengths and SHA-256 pins above were independently verified unchanged
after execution. Final rank source SHA-256:
`71788e4f5b5f4b223ce4530b6f954dbd5e44985847f370ce084449ccc1d2cc12`.

Owned Ruff and `git diff --check` pass. Full suite, full-feed, DEV and publication were not run:
the current task contract reserves these for admitted later phases.
