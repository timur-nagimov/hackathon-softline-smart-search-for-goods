# Source duration polarity audit (T-1409)

Interface: `tests/test_source_duration_negative_evidence.py` exercises actual `search`,
`build_index`/`load_products`, HTTP `/search` and direct/cached `/variant-badges?q=`.
Production helper T-1414 and integration T-1415 must preserve these strict source-side
oracles. Query compound-duration work remains owned by T-1350.

All inputs are synthetic: 20 small cases, 20 product families and 21 SKUs. This is no
claim about occurrence or frequency in the original feed. `synthetic-feed.xml` contains
the complete raw ordered fields; `cases.json` preserves exact query strings, independently
specified expected selection/verdicts and a reason for each case. Unknown is permitted for
unsupported negative syntax; a negated number cannot certify a positive purchased period.

The product source is unchanged from `ab5141a4559901e5c89a83eb837e9988637c30d8`.
The final test/capture revision is `3520d11` (full revision and SHA-256 pins in `observed.json`).
`observed.json` preserves all parsed raw products and complete responses for all 80
case/entry combinations. Each HTTP combination includes the selection response before
search interpretation is cached and after it is cached. No mocked evaluator or server
left running is involved. Full expected verdicts accompany the captured responses.

Confirmed defects:

- `не 12 месяцев` and `not 12 months` incorrectly prove a positive 12-month request.
- Negative/unsupported title fallback and a selected-SKU description explicitly contradicting
  a positive term parameter incorrectly prove 12 months.
- Repeated positive and negative fields incorrectly prove 12 months in either field order.
- Explicit positive 18 plus negated 12 incorrectly conflicts with requested 18. A negative-only
  12 statement also invents a positive 12 period and incorrectly conflicts with requested 18.
- A cheap available negative-only SKU is selected ahead of the genuine positive 12-month SKU.
- Direct and cached selection API responses reproduce the incorrect duration verdicts.

Separate presentation finding: compact negations and the ordinary unknown control correctly
return `unknown`, but their cards still use `Точное совпадение`. Their explanation does state
the unknown condition. The strict card-section assertion remains intact; this presentation
finding must be distinguished from the false duration verdicts above when reviewing the repair.

Positive parameter and title controls match; genuine perpetual conflicts with a finite term.
Compound `1 год и 6 месяцев` is conservatively a conflict for requested 18, and does not match
the standalone 12-month fragment. The 18-month compound control permits unknown, conflict or
match: it requires no new universal source grammar; the separate fragment control is strict.
Raw SKU text, descriptions, parameter order, source bytes and public query strings survive.

Reproduce the strict regression run:

```sh
uv run --offline --no-sync pytest -q tests/test_source_duration_negative_evidence.py --tb=no
uv run --offline --no-sync ruff check tests/test_source_duration_negative_evidence.py docs/qa/source_duration_negative_evidence/capture.py
```

The final bounded run is recorded verbatim in `pytest.txt`: **78 failed, 46 passed in 2.01s**.
That comprises 80 search cases (56 fail), 40 independent HTTP selection cases (22 fail),
and four source/order preservation checks (all pass). Ruff passes. No xfail, skip, production
edit, original-feed change or frozen-label change was made.

To recapture current behavior (this deliberately overwrites `observed.json`):

```sh
uv run --offline --no-sync python docs/qa/source_duration_negative_evidence/capture.py
```

`git fetch origin` and `git merge origin/main` found main already incorporated at ab5141a.
The full `bash scripts/check.sh` was not run: lead message #4172 explicitly withheld canonical
admission on actual runner R1002 (hostname `10.211.59.139-vpn.dhcp.yndx.net`), whose heavy slot
is reserved for T-1356. No submission/publication is claimed. Lead messages #4188/#4192
instruct preserving red evidence, then handing off/blocking pending repair and admission.

evidence A1: actual memory/FTS/API search and independent direct/cached selection tests expose
false duration matches; ordinary positive controls remain match. Criterion is not satisfied.

evidence A2: all four source/order preservation checks pass; repeated negative evidence and
title fallback expose false confirmation, and negative-only terms invent a positive period
for conflict comparison. Criterion is not satisfied.

gap: T-1414/T-1415 must repair source duration polarity without weakening these oracles.
gap: Review the additional unknown-card exact-section finding under the shared card contract.
gap: After T-1415 lands, merge current origin/main and obtain actual-runner serial admission
before running the required canonical check and submitting this audit.
