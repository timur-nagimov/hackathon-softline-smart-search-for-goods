# Unresolved negative identity: bounded parser checkpoint

The public `understand()` entry point now interprets positive identity and purchase
requirements independently of an unresolved negative product clause. An unknown
negative name creates no catalogue exclusion and receives no spelling repair.
The original normalized request remains in the response.

## Interface and scope

Only the existing `_scoped_negations` pass changes. It uses the existing RU/EN
negative markers, source vocabulary and exact selector resolution. Before calling
the identity/constraint interpreter, it masks unresolved negative text and
qualifiers following a resolved negative name. A negative clause ends at the next
negative marker, comma outside a decimal number, semicolon, newline, or explicit
`but` / `а` / `но` contrast. Reversed requests need one of these boundaries.
Complete known names resolve before punctuation is treated as a boundary, so a
comma inside a supplied catalogue name retains its original selector.
`not only` and `не только` retain their existing nonexclusive behavior.

`excluded_entities` still contains only source-resolved `{kind, target, matched}`
selectors, with the original raw matched span. Unknown negative text is never
encoded as a selector or an unavailable positive identity. There are no new
aliases, data fields or changes to Product/SKU bytes.

The public `positive_query(query, excluded_entities)` and `is_excluded()` helpers
are unchanged. The former still removes only the supplied resolved spans; unknown
negative text remains in its output. This checkpoint establishes public parser
behavior only. It does **not** establish final memory/FTS/API retrieval behavior
or change those consumers. In particular, lexical retrieval can still see an
unresolved negative phrase through the existing helper. Final integration must
check that separately before acceptance.

## Exact prerequisite and reproduced defect

The branch was fast-forwarded from main snapshot
`b48db3049e34558dcd76aeeca7901a9d6ebcee9e` to the explicitly authorized original
T-1235 source/test commit `ce0274d03bfe2bbef5e6d28ccd3b7de89f3f141d`.
This retains that prerequisite history; it does not claim reviewed main integration.
The inherited `tests/test_qualified_brand_typo.py` remains byte-identical:
7,227 bytes, SHA-256
`005eef5596400b5fe49b61545147ff846fb8a5b71fce735ee6b6bbf0cd858967`.

Before this repair, direct public calls using that test module's exact synthetic
fixture reproduced both reported failures:

| Request | Expected | Actual at ce0274d |
| --- | --- | --- |
| `Independent Utility without neubla Ledger Basic Edition` | Product `synthetic:other`, no negative selector or edition | Vendor Independent, `edition=basic edition`, no exclusion |
| `Independent Utility without coblat Workshop Basic Edition` | Same positive product, no negative selector or edition | Same vendor/edition failure |

These observations use the original synthetic fixture, not real catalogue claims.
Original parser SHA-256:
`63ea6de1e774978ecf5752a3875f3e9430eaa0583caee5c219022795ccdfe80d`.

The original T-1378 helper was recovered without modification from
`35e8e566ec84ef5d2b3e5b7c17fe920a4ca75d19:src/search/identity_candidates.py`.
Its 7,283 bytes have SHA-256
`71c379f442aa46c5db02561e26ffdf06351af04f323c1763b259b7267f1e4931`.
It lives only in the task's ignored overlay, not as a recreated tracked module.

## Focused evidence

Implementation commit: `fead765`.
Existing dependencies were used; no install or environment synchronization ran.
Owned Ruff command passed:

```sh
.venv/bin/ruff check src/search/understand.py tests/test_unresolved_negative_identity.py
```

One Python process appended the exact helper overlay to `search.__path__`, then
ran the immutable original 39 controls and the new 66 controls together:

```sh
.venv/bin/python -c 'import pathlib,search,pytest; search.__path__.append(str(pathlib.Path("data/unresolved-negative-identity/overlay").resolve())); raise SystemExit(pytest.main(["-q", "tests/test_qualified_brand_typo.py", "tests/test_unresolved_negative_identity.py"]))'
```

Terminal result: **105 passed in 0.62s**, exit 0. This was the only focused pytest
run after the source change; it includes the two original failing assertions.
The new controls use explicitly synthetic Meridian Planner and Saffron Archive
families, an independent Harbor Utility family, unknown Unlisted Orbit, and
separate raw SKU/source fields. Fixture teardown checks Product, SKU and source
bytes remain unchanged.

- **A1 evidence:** original two failures now pass; new RU/EN controls retain the
  positive Utility identity, omit the unknown exclusion/negative edition, and
  retain explicit positive Basic Edition requirements in either clause order.
- **A2 partial evidence:** public understanding preserves positive version 5.1,
  year 2026 and Enterprise Edition across reversed punctuation/contrast clauses,
  unknown brands, exact known negatives, multiple negatives, decimal purchase
  terms and nonexclusive controls. Exact negative selectors and normalized input
  are checked. No frozen evaluation, catalogue or knowledge file was changed.

Ignored local evidence is under `data/unresolved-negative-identity/`:
`baseline.json` SHA-256
`9e52f2cf9cf0b4e59326c3389826a082653449b48fc3cda36c183f8350b69aa6`;
`focused.log` SHA-256
`e2a5919efb824204d67679b6a56e450866bcc8f2797dcb3a1d3d82f0cdf37ce6`.
These ignored files need explicit custody transfer if this workspace disappears.

## Remaining acceptance gates

The current formal task phase requires a committed handoff and BLOCK after this
bounded proof. It prohibits fullsuite, feed, DEV, install, benchmark, submit,
native push and main triggers without separate formal clearance.
`bash scripts/check.sh` has therefore **not** run for this checkpoint.

Final acceptance still needs reviewed T-1235/T-1232/T-1378 prerequisite integration
with current main; actual public memory/FTS/API verification; the unchanged
official 466-DEV comparison; canonical check admission and terminal evidence;
native placement; and an actual other-vendor review verified by its runtime.
The focused result does not close those gates or authorize publication.
