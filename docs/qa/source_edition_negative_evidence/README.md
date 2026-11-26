# Selected-SKU source edition audit

This audit uses an explicitly synthetic `Orchid Ledger` catalogue, not original
feed rows, real vendor metadata, live offers or catalogue quality measurements.
It evaluates SPEC F3/F4 and task A1/A2 through FastAPI TestClient requests to the
real `/search` and `/variant-badges` endpoints. No server remains running.

The production source is unchanged from
`ab5141a4559901e5c89a83eb837e9988637c30d8`. The recorded checkout revision is
`f4c925d45188ddda56e374c2a9d42800621a09da`, including the committed audit test.
`observations.json` pins the SHA-256 of rank, understand, API, models, normalize
and the exact test used, and preserves the full synthetic catalogue, ordered
parameters, all expected verdicts with independent reasons, full search responses
and actual direct/after-search selection responses. No fixture identity, title,
URL or repeated source value was changed by the product (`source_preserved=true`
for every case).

## Result

The focused strict run produced **24 failed, 20 passed**, in 1.84 seconds.
There are 22 source cases, each tested directly and after `/search` warmed the
query-constraint cache. Each path has 12 false confirmations and 10 passing
controls. The complete pytest output is retained in `pytest.txt`.

| Acceptance | Source cases | Actual selected-SKU verdict | Independently required verdict |
| --- | --- | --- | --- |
| A1 | English/Russian negative field, explicit excluded field, negative Common field, English/Russian negative title (6 cases) | `match` | `conflict` or `unknown`; never confirmation |
| A2 | Positive/negative repeated fields in either order (2 cases) | `match` | `conflict` or `unknown`; retain contradiction |
| A2 | Special field/Common title and reverse (2 cases) | `match` | `conflict` or `unknown`; neither source may hide the other |
| A2 | Positive field/negative title and reverse (2 cases) | `match` | `conflict` or `unknown`; exclusion remains evidence |
| A1 | Special/Common affirmative fields, affirmative title (3 controls) | `match` | `match` |
| A1 | Absent field, placeholder field (2 controls) | `unknown` | `unknown` |
| A1 | Other affirmative edition (1 control) | `conflict` | `conflict` |
| A2 | Identical repeated affirmative fields (1 control) | `match` | `match` |
| A2 | Distinct repeated editions, transitions in both directions (3 controls) | `unknown` | Conservative unresolved verdict accepted |

Each case and its independent rationale is in `CASES` in the owned test and in
the retained JSON `observations[].input`. The table groups failures by cause,
not by a claim that every row requires a different production fix.

## Reproduction and diagnosis

The smallest false confirmation uses product key `synthetic:orchid-ledger`,
product/title `Orchid Ledger`, SKU `negative-en-field`, and the ordered parameter
`{"name":"Редакция","value":"not Special Edition","unit":null}`.
Request:

```text
GET /variant-badges
  product_key=synthetic:orchid-ledger
  sku=negative-en-field
  q=Orchid Ledger Special Edition
```

Actual: `constraint_status={"edition":"match"}`. Required: no confirmation,
allowing `conflict` or `unknown`. No source syntax recognition beyond this
safety property is demanded. The Russian negation and explicit exclusion
witnesses are independently retained.

A second concrete defect uses SKU `field-title-disagree`, purchased title
`Orchid Ledger Common Edition` and field `Редакция=Special Edition`, with the
same requested Special edition. Actual is again `match`; the contradictory
title prevents a justified confirmation. The reverse field/title case also
fails for the Common request.

`rank._edition_status` currently collects a set of edition labels after
normalization, without clause polarity. `rank._variant_edition` chooses the
edition field text in preference to the title. These explain the public
failures but are not used as the test entry point or expected-value oracle.

Both public requests extract `edition=special edition` or `common edition`
without aliases, injected understanding, private constraint calls or query
patches. The neutral family plus qualified edition has no product entity in
the recorded search understanding. Retrieval identity is outside this audit:
the selected-SKU endpoint explicitly evaluates exact product/SKU suitability
independently of retrieval relevance. No missing-family, absent-qualified-name,
unknown-plan or original-Astra query failure is claimed here.

The transition strings mention both editions and currently yield `unknown`.
They do not establish entitlement or a purchase destination under the current
supported source grammar. This audit accepts conservative uncertainty and
does not require the product to invent upgrade semantics.

Run with existing locked dependencies:

```bash
uv run --offline --no-sync ruff check tests/test_source_edition_negative_evidence.py
uv run --offline --no-sync pytest -q tests/test_source_edition_negative_evidence.py
uv run --offline --no-sync python tests/test_source_edition_negative_evidence.py --record /tmp/source-edition-observations.json
```

The focused ruff check passes. The strict pytest command fails as recorded;
no assertion is skipped, weakened or marked xfail. No full feed, dependency
installation, full-suite check or publication was run. Actual runner R1002
(hostname `10.211.59.139-vpn.dhcp.yndx.net`) has no canonical admission while
T-1356 PID54540 owns its slot, per lead messages 4173/4182.

## Handoff

Lead message 4174 received the initial exact exclusion reproduction immediately.
Lead message 4182 assigned pure helper work T-1412 and expanded serialized
production integration T-1408, which is now a formal dependency of T-1411.
This audit owns only the new test and this report directory; production,
shared contracts and frozen evaluation data remain unchanged.

After T-1408 lands, merge origin/main, retain this historical evidence, run
the unchanged strict tests, and record fresh results in a new evidence file.
Obtain explicit R1002 canonical admission before `bash scripts/check.sh`.
Submit only after A1/A2 and the required canonical check pass. Until then,
the task is blocked on the production repair and canonical scheduling.
