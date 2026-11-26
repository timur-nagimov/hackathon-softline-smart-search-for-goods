# Synthetic raw-JSON stock boundary audit (T-1399)

Audited base: `ab5141a`; actual runner: `10.211.59.139-vpn.dhcp.yndx.net`.
Every product, SKU, URL and amount here is invented synthetic test data. No original
feed, frozen evaluation queries, labels or measurements were used or modified.

## Result and required repair

The JSON loader accepts explicitly non-Boolean stock evidence. A source SKU with
`available: "false"` receives an availability score of **2**, is serialized with
that string unchanged, and receives a dated feed discount through
`GET /variant-badges`. The independent inspector rejects exactly the same bytes.
The same false confirmation occurs with `"true"`, `1`, `[false]` and
`{"in_stock": false}`. These are source-type defects, not valid XML availability
combinations or a claim about the original feed.

Four two-variant controls pair malformed stock at price 40 with real Boolean
`true` at price 80. Actual rank, suggest and both HTTP endpoints choose the cheaper
malformed SKU. Thus malformed stock changes commercial priority, rather than
merely remaining in an unused raw field. Selection evidence independently emits
a discount for each malformed SKU. Price, oldprice, URL and catalogue date are
otherwise valid, so stock type is the isolated boundary.

Repair belongs to **T-1401**, after the shared loader's monetary repair T-1366.
This audit changes no production code. Conservative rejection is sufficient;
the tests do not require a particular exception message. Explicitly unknown,
non-confirming output is acceptable to the audit stock policy. Raw source bytes
and nested raw metadata must remain preserved.

## Controls and limits

The 29 cases comprise nine malformed values at each of the variant and product
aggregate fields, four mixed-SKU controls, Boolean true/false controls, two
contradictory aggregate-versus-selected-SKU controls, and three missing-field
controls. Missing fields exercise the documented default `false`, separately
from explicit `null`.

All 29 load successfully on the audited base. The inspector rejects all 22
cases containing explicit malformed stock and accepts the seven valid/default
controls. Boolean true earns the availability signal; Boolean false does not.
Product aggregate `true` does not override selected SKU `false`; aggregate
`false` does not erase selected SKU `true`. Missing SKU stock defaults to false
even when the aggregate is true. Missing aggregate stock does not erase the
selected SKU's true value. No source or caller mutation was observed.

The strict regression run has **25 failures and 149 passes**: nine malformed
truthy ranking-bonus failures, nine selected-badge failures, four mixed-SKU
priority failures and three serialized unknown-shape failures (`0`, `[]`, `{}`).
Those final three earn no Python availability bonus, but remain unclassified raw
values in public variant stock instead of an explicit unknown value. `null`
already remains non-confirming. The failures remain strict and unmarked.
Several parametrized checks apply only to their named controls; the pass count
is test invocations, not independent real catalogue observations.

The API runs its real file-backed lifespan and loader through TestClient, then
serves `/search`, `/suggest` and `/variant-badges`. Direct rank/suggest and
`inspect_product` use their public Python entry points. Complete JSON response
bodies and HTTP status codes are retained. No browser was executed: the
truthiness stock label at `web/app.js:274` is additional source-review context,
not a claimed browser observation. No lasting server, external requests,
dependency installation, full-feed run or benchmark occurred.

## Replay and evidence

```sh
uv run --offline --no-sync pytest -q tests/test_json_stock_type_boundaries.py
uv run --offline --no-sync ruff check tests/test_json_stock_type_boundaries.py
```

The first command intentionally fails until the production repair lands. The
second passed. `git diff --check` passed. Local `git merge origin/main` reported
already up to date; no network fetch was performed because this bounded task
does not have network admission.

- `inputs/*.json`: exact original UTF-8 input bytes, retained independently of
  consumer workspace lifetime. The recorder refuses to replace different bytes.
- `observations.json`: all loader/model, rank, suggest, file-backed API and
  inspector outputs/errors; input hashes before/after and caller preservation.
- `expected-actual.json`: source-specific expected stock/selection verdicts and
  compact actual observations for every case.
- `manifest.json`: source/code/artifact SHA-256 pins and environment details.
- `focused-pytest.txt`: complete final focused failure report, with trailing
  whitespace removed for Git's whitespace check.

The minimal source is `inputs/variant-string-false.json`, SHA-256
`307338b1b9157c0131e876716da1ef360093c073daecabf922e653e0d81d67e0`.
Its original selected SKU is `a-source`, URL
`https://example.test/synthetic/a-source`, price 40 RUR, oldprice 60, dated
2026-11-25. Actual rank and API availability score is 2; actual selection badge
count is 1; expected stock confirmation and eligible selected badge count are 0.

`bash scripts/check.sh` was **not run**. Lead message #4116 explicitly withheld
actual-runner canonical admission, and T-1401 is a formal dependency. The task
must remain blocked until the separate repair passes the unchanged independent
oracle, origin/main is integrated, and the required canonical check is admitted
and passes. Historical failing evidence must be retained during validation.
