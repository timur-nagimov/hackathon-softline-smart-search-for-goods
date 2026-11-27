# Кроме exclusions: bounded parser checkpoint

Interface: `understand`, `is_excluded` and `positive_query` keep their signatures.
Explicit Russian `кроме` uses the existing sourced product/vendor/category
selector grammar. Positive application identity, year and purchase conditions
remain outside the negative clause. Unknown negative text cannot supply positive
qualifiers or invent an exclusion. Exact complete catalogue/source names
containing the literal word `кроме` protect that occurrence from query syntax.
There is no query, group, vendor or year whitelist in the implementation.

This is a bounded **incomplete** checkpoint, not acceptance or publication.
The lead's contract requires a blocked handoff after focused verification.
No current-main merge, full suite, install, feed/DEV evaluation, benchmark,
native push or submission is admitted in this phase.

## Additive selector interface

Lead objective amendment #5391/#5392 authorizes optional
`raw_span: {start: int, end: int}` only on a `кроме` selector whose `matched`
raw text also occurs inside a protected positive literal name. Ordinary
selectors retain `{kind, target, matched}`. The coordinates are half-open
Python string **character** offsets into the exact original query; they are
neither UTF-8 byte positions nor normalized-query coordinates.

`positive_query` validates integer types (excluding booleans), bounds and
`query[start:end] == matched` before removal. It merges overlapping validated
ranges and removes them in descending position order. Invalid or stale offsets
leave text untouched; that selector never falls back to global replacement.
The existing rank caller already passes the original query. No rank, API,
model or shared architecture edits are needed. Architecture owner T1338 was
sent this exact interface in message #5394.

Example: `Всё кроме Beacon Suite кроме Beacon Suite` keeps the complete
synthetic product name `Всё кроме Beacon Suite` and excludes the separate
`Beacon Suite` selector. Both excluded occurrences in a repeated multiclause
query retain their own offsets. A raw delimiter that already distinguishes
the occurrences does not require extra metadata.

## Source custody and unchanged guards

Started at `b48db3049e34558dcd76aeeca7901a9d6ebcee9e`; fast-forwarded only to the
explicitly authorized original T1270 checkpoint
`a9058cfd28163b105abbb97c2a7ce578a1735184`.
Original parser: 70,217 bytes, SHA-256
`bf16cc8f586aa490a6ba8494dba0ad6d557e8778bf3ddaea32535679e0928129`.

The original five failing `кроме` tests and five passing `без` controls remain
unchanged in `tests/test_office_application_year_identity.py`, SHA-256
`9e0559fd222455367d84981fa6158f93faeae99f2d72b09a901417c95ea46ef7`.
Its fixture uses the genuine sample feed plus complete ordered SKU projections
from the original nine-group manifest, SHA-256
`d86e4d834aa737cd2f98cf4c7cb839b0a677728dcbb80f8d5851d6c9ae2fe0b6`.
These are tiny source-derived controls, not a new full-feed measurement.

Exact unmerged original helpers are read-only ordinary files in the owned,
ignored `data/krome-exclusion-check/overlay/`, appended to `search.__path__`:

| Git revision / source | SHA-256 |
| --- | --- |
| `35e8e566ec84ef5d2b3e5b7c17fe920a4ca75d19:src/search/identity_candidates.py` | `71c379f442aa46c5db02561e26ffdf06351af04f323c1763b259b7267f1e4931` |
| `7a1ece8239660e68c395d586016e9cbc7066f139:src/search/router_scope.py` | `77620e76f59c8cde070f91dec1860a00c2ab10cae57207f442f0820c58d89ccc` |

No helper was reconstructed, stubbed or tracked. Original parser/doc bytes
were independently read from Git and sent losslessly with lengths and hashes
to the lead and T1437; helper originals were also sent to T1437.
The baseline parser copy is separately read-only under the owned ignored
`baseline/` directory. Rank remains unchanged, SHA-256
`9e2acb16157e219a369ffa1b31659e0e321dede27753c2c30781f5a36eb3e5ff`.

## Focused evidence

Tests-first commit: `e67f105`. Parser/tests checkpoint:
`9dac9470d5085556fea085235d13d12f4324630e`.
Parser SHA-256:
`1baebfd8ef751f07fc360371dc84dc90835b24bd2e77ba89d1f62ae2b6669473`.
New tests SHA-256:
`f8958ba5ee1a7cf5b2c9efed2399464c2f945bac1367b6940495d2f8db21c802`.

Commands, using existing locked dependencies only:

```sh
uv run --offline --no-sync ruff check src/search/understand.py tests/test_krome_exclusions.py
uv run --offline --no-sync python data/krome-exclusion-check/run-focused.py -q tests/test_krome_exclusions.py tests/test_office_application_year_identity.py -k 'krome or native_identity_purchase_and_exclusion'
uv run --offline --no-sync python data/krome-exclusion-check/run-baseline.py -q tests/test_krome_exclusions.py -k complete_positive_source_names
git diff --check
```

Scoped ruff and diff checks pass. Final focused run: **83 passed, 2 failed,
78 deselected**, one existing dependency deprecation warning, 3.33 seconds.
All original 10 controls pass; the new file contributes 73 passes and the two
retained independent failures. Baseline replay: **2 passed, 2 failed**, with the
same two alias failures on exact original parser bytes.

A1 evidence: the unchanged original query
`Microsoft Office Word 2019 на 2 года кроме Microsoft Office Excel 2021`
now retains Word `group:162037`, year 2019, duration 24 months, exact Excel
exclusion and no false unavailable identity. The corresponding `без` query
continues to pass. The parser, memory, fresh SQLite FTS, injected HTTP and disk
HTTP entry paths all pass. Ranked Word has year `match`, term `unknown`; no
excluded Excel result card survives. Every HTTP client closes.

A2 evidence: novel genuine reordered, comma/newline/conjunction, uppercase,
multiclause, native/translit, vendor and category controls pass through those
same five entry paths. Unknown and misspelled selectors invent no exclusion
or positive year. Synthetic literal product names, punctuated full selectors,
repeated literal/exclusion strings, Unicode character coordinates and ordering
pass, including the existing memory and FTS rank callers. Mutation, stale
offset and overlapping-range controls preserve unrelated text. Product/source
objects remain unchanged. A2 is **not fully verified** because the independent
alias-priority failures below remain active.

## Active independent failures and retained history

The exact synthetic aliases `Всё кроме Beacon Suite` and `кроме Beacon Suite`
map to `group:literal` (`Orbit Tool`), alongside a separate product named
`Beacon Suite`. Neither original nor repaired parser creates an exclusion, but
both choose the shorter product instead of the complete alias. The same
assertions fail unchanged in the original-parser replay. General alias/product
precedence belongs to T1438 under lead #5392; no identity-priority patch was
made here. Node IDs:

- `test_a2_complete_positive_source_names_protect_literal_krome[alias-Всё кроме Beacon Suite]`
- `test_a2_complete_positive_source_names_protect_literal_krome[alias-кроме Beacon Suite]`

Ignored retained logs under `data/krome-exclusion-check/` include
`original-red.log` (original 5 FAIL / 5 PASS), `first-patch.log`,
`second-patch.log`, `third-patch.log`, `fourth-patch.log`, `final.log`, and
`alias-baseline.log`. Initial authored oracle mistakes were corrected against
actual source bytes: Microsoft is `Microsoft Corporation`, AnyDesk's supplied
translit source is `каталог`, and the synthetic exact alias uses a group target.
The semicolon order control explicitly checks omission of unnecessary span
metadata. No historical failure log or original test was removed or weakened.
`checkpoint.json` records current source/test/manifest/feed hashes.
Unrelated inherited spelling failures remain assigned to T1437 and were not
rerun or repaired here.

gap: T1438 must resolve the two retained exact-alias versus shorter-product failures under assigned ownership.
gap: Integrate reviewed T1270/current-main and completed rank/helper/API checkpoints before final acceptance.
gap: After admission, run canonical scripts/check.sh, independent original-oracle review, full verified catalogue and complete 466 DEV paired responses, and retained actual-vendor/Claude-account/NEW-native gates.
