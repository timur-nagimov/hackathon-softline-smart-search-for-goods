# Literal query transport audit — 2026-11-26

Task T-1343, agent A-1362. Observed application revision:
`b999d8d2ad4c9fec87e38d81c565ca14fb4d8adf`.
`git fetch origin main` and `git merge origin/main` returned already up to date.
Runner: `10.211.59.139-vpn.dhcp.yndx.net` (R1002), checkout
`/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1343-e2-a1`.

## Scope and independent expectations

The new test uses four explicitly synthetic products, including Полярный Архив
with two synthetic licences. It loads empty temporary knowledge; it does not load
the feed, use a live store, start a server, or change frozen evaluation inputs.
This complements the existing feed-backed transport tests by examining cold and
warm `/variant-badges` selection as well as `/search` and `/suggest`.

The shared purchase clause is exactly:
`версия 8.7 на 19 месяцев на 43 устройства продление`.
Its hand-derived constraints are version `8.7`, duration `19` months, devices `43`,
and licence type `renewal`. A synthetic SKU whose name states those four facts
must match all four. A cheaper SKU stating version `9.6`, seven months, two devices
and a new licence must conflict on all four. These literal assertions are separate
from the canonical engine comparison and cannot pass by sharing a transport bug.

Four novel query strings concatenate that clause with these literal fragments:

1. `Полярный Архив 61%+& #Ё ` followed by the clause.
2. `Полярный Архив %23q%3Dчужой%26sku%3Dиной ` followed by the clause.
3. `Полярный Архив %2526 +ёж&mode=site#хвост ` followed by the clause.
4. `Полярный Архив ` followed by the clause and ` &q=версия%209.6+#終`.

The fourth suffix deliberately resembles another query/version but remains
literal text: its percent escape must not be decoded again. Each query travels
through both `urlencode(parameters)` and
`urlencode(parameters, quote_via=quote)`. For example, literal `%2526` becomes
`%252526`, literal `+` becomes `%2B`, `&` becomes `%26`, and `#` becomes `%23`.
Form encoding uses `+` for spaces; percent encoding uses `%20`. `parse_qs`
independently verifies that the constructed URL contains exactly one original
query value. Test middleware observes the actual decoded ASGI request on each
route, including suggestions whose response does not echo the input.

## Public invocations and results

The executable reproduction is `tests/test_independent_literal_query.py`:

```bash
uv run --offline --no-sync ruff check tests/test_independent_literal_query.py
uv run --offline --no-sync pytest -q tests/test_independent_literal_query.py
```

On the revision above, ruff exited 0. Pytest exited 0 with **11 passed in 0.52s**
after adding the decoded-request observation. The only warning is the installed
FastAPI/Starlette TestClient httpx deprecation. The earlier run also passed all
11 tests (2.95s). Dependencies were installed from the committed lock with
`bash scripts/install.sh --offline`, exit 0.

For each query/encoder pair the test invokes:

- `GET /variant-badges?product_key=...&sku=...&q=...` for both SKUs before search:
  200, exact original query and SKU, independently expected match/conflict map.
  The matching SKU itself contains `+`, `%26`, `&`, `#` and `ё`.
- `GET /search?q=...`: 200, exact original query, four distinct synthetic products,
  complete payload equality with public `search()` apart from API catalogue
  metadata and explicit public `recommend()` integration. The matching SKU wins
  over the cheaper conflicting licence. All four selected constraints match.
- Both selection requests again after search: 200, same exact query and verdicts
  through the application's recent-query interpretation cache.
- `GET /suggest?q=...`: 200, payload equality with public `suggest()` and exact
  observed request query. No suggestion quality claim is made for arbitrary
  literal suffixes. Recommendations equal public `recommend()`; with empty local
  relation knowledge this is an empty list, not evidence of recommendation quality.

Three further cases, one per route, issue a valid request, then raw malformed
UTF-8/percent inputs `%ED%A0%80%` and `%F0%28%8C%BC%xy`, and repeat the valid
request after each. Malformed inputs return 200 under current HTTP replacement
decoding; later valid JSON is unchanged. An encoded `拒否` plus U+0007 and literal
delimiters returns 422, and the later valid request again matches the original.
This is a recovery check, not a duplicate comprehensive validator/concurrency audit.

## Findings and gate

No production defect was found in this bounded audit. There is no production
change and no weakened, skipped or expected-failure regression.
The new assertions cover A1; this pinned, reproducible report covers A2.

Full `bash scripts/check.sh` has **not been run**: a lead-assigned R1002 serial
slot is required and has been requested. Focused green does not establish the
mandatory canonical gate. Scheduling wait is outside the 25-minute active budget.

## Recovery preparation — 2026-11-27

Agent A-1507 recovered original audit commit
`b6a39115963339e8ce9df212a61407c9f908d4a4` and normally merged authoritative
green main `b48db3049e34558dcd76aeeca7901a9d6ebcee9e`, without conflicts, at
merge commit `0804852234ec653648847586c661c4fcb58f5e9e`.
The entire owned diff was reviewed; the test bytes remain unchanged (SHA-256
`ae17cc42fc0bf774bcd7480909e617b125f1ba747687587a31f2212c5ea6e948`).
This is preparation, not evidence that the merged revision passes checks.

Actual host is now `nagimov-timur-x` (R1001), checkout
`/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1343-e2-a2`.
The existing environment reports Python 3.15.0 and uv 0.13.8; `.venv/bin/ruff`
and `.venv/bin/pytest` are present. No installation or test was repeated.
The historical measurements above are retained; the prior handoff separately
records the final focused run as 11 passed in 0.47s, exit 0, and Ruff exit 0.
No new quality or resource result is claimed.

Current contract and lead messages #4867/#4868 supersede the historical queue:
R1001 admission requires T-1341 then T-1342 author checks to terminate, all-seen
PID/PGID and guard cleanup, and explicit ROOT release. None has been relayed to
this attempt. Preparation pins are retained in the owned ignored directory
`data/literal-query-check/`; the future run must freshly freeze HEAD and all
tracked bytes and perform its own physical-host preflight after release.
Use the committed T-1427 guard appendix, with the prescribed R1001 union limit
change only (10 GB), 7 GB job limit and configured 0.5-second polling. Retain
actual sampling gaps, sampled maxima, terminal results and independent cleanup.
There is no current admission to run `bash scripts/check.sh`.

A1 remains supported only by the historical focused run, not reverified on the
merged revision. A2 now also records this preparation and pending gate. The task
must remain blocked pending scheduled author validation; publication additionally
requires the specified actual other-vendor review and new native placement.
