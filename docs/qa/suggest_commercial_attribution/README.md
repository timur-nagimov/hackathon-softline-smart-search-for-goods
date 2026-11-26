# T-1393 suggestion commercial attribution audit

All offers in this audit are explicitly synthetic. No feed rows, frozen labels,
production knowledge or shared modules were changed. There is no full-catalogue,
frontend, market freshness or performance claim.

The test module exercises the public `suggest()` function and actual FastAPI
`GET /suggest` through TestClient without a listening server. The four offers
have different stock, currencies, prices and URLs. URL/name text deliberately
contradicts structured prices/currencies. The family minimum is 1 EUR on an
unavailable SKU; the expected selected offer is the available 25 USD SKU with
its original `rub-700` URL. The family display name remains the product name,
as required by the shared contract; it is not an asserted SKU description.

The independent oracle binds price, URL and displayed currency together to an
explicit source SKU. It also checks stock/currency fields if emitted. The current
suggestion schema omits stock and a separate currency field; omission conveys no
availability claim. An unavailable-only source may therefore produce a priced
suggestion without establishing that it can be ordered. Unknown selected price
must remain `null` with `Цена по запросу` despite a known sibling minimum.

Coverage added beyond existing basic single-currency and snapshot checks:

- A1: mixed commercial fields through Python and HTTP; duplicate source URLs;
  all-unavailable sources; a sole available offer with unknown price.
- A2: all 24 orders of four source offers, combined amount/URL/currency/stock
  response poisoning, source replacement with documented `clear_cache()`, and
  HTTP snapshot isolation after caller source and response mutations.
- Five oracle controls independently corrupt amount, URL, currency label, stock
  and currency and prove that each corrupted response is rejected.

No new defect was found by these bounded cases. The known browser dropdown
currency issue remains owned by **T-1205**: a correct API `25 USD` label may still
be displayed as rubles by `web/app.js`. This audit neither duplicates that browser
regression nor claims to fix or clear it. Cross-currency amounts are not a
currency conversion or a claim about comparable purchasing cost.

Reproduce with existing locked dependencies:

```sh
uv run --offline --no-sync pytest -q tests/test_suggest_commercial_attribution.py
uv run --offline --no-sync ruff check tests/test_suggest_commercial_attribution.py docs/qa/suggest_commercial_attribution/probe.py
uv run --offline --no-sync python docs/qa/suggest_commercial_attribution/probe.py
```

The first focused run passed all 13 tests in 2.16 seconds on
`10.211.59.139-vpn.dhcp.yndx.net`, base
`ab5141a4559901e5c89a83eb837e9988637c30d8`. One existing FastAPI/Starlette
TestClient deprecation warning was emitted. `observations.json` records complete
synthetic inputs, explicit expected SKU tuples and actual public responses for
29 observations, with source/test hashes and revision. Mutation checks are
preserved as executable tests rather than inferred from these static snapshots.

Canonical `bash scripts/check.sh` and publication await explicit actual-runner
serial admission from the lead. Focused results do not certify current main.
