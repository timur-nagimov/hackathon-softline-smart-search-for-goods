# T-1392 sparse currency population audit

All inputs here are explicitly synthetic. They describe neither Softline inventory
nor observed customer purchases. The audit found no new defect in its bounded cases.
It adds composition coverage beyond the isolated duplicate, FX rejection and cost-unit
tests already in the repository. Production modules, shared contracts and frozen data
are unchanged.

The real path is `parse_feed(synthetic XML)` → serialized `products.json` →
`python -m search.effect --index <products.json>`. The same products also go through
the public `catalogue_price_population` and `catalogue_effect_scenarios` functions.
Every child command exits; nothing downloads data or starts a server.

## Independent inputs and expected results

The committed [synthetic.xml](synthetic.xml) contains 12 rows across three families.
[expected.json](expected.json) holds the independently counted ledger and hand-calculated
scenario outputs. The first test reads XML tokens directly with the standard library
and Decimal, without sharing the ingestion or financial aggregation being audited.

| Currency token | Positive rows | Zero rows | Missing rows | All rows |
| --- | ---: | ---: | ---: | ---: |
| RUB | 2 | 0 | 0 | 2 |
| RUR | 2 | 0 | 1 | 3 |
| USD | 1 | 2 | 0 | 3 |
| EUR | 1 | 0 | 1 | 2 |
| GBP | 0 | 0 | 1 | 1 |
| JPY | 0 | 1 | 0 | 1 |
| Total | 6 | 3 | 3 | 12 |

These are counts of source rows, not monetary totals. There is no addition or comparison
of amounts across currencies. Exact SKU identities govern the financial population:

| SKU | Source observations | Financial treatment |
| --- | --- | --- |
| K | 37.50 RUB, 37.50 RUR, zero USD | One known 37.50 RUB observation; unknown row cannot confirm or contradict it |
| X | 19 USD, 19 EUR | Currency conflict; excluded even though numeric amounts agree |
| Y | 75 RUB, 90 RUR | Amount conflict after currency alias normalization; excluded |
| U | zero USD, missing EUR | One unknown SKU |
| V | missing GBP | One unknown SKU |
| W | zero JPY | One unknown SKU |
| Z | missing RUR | One unknown SKU |

Thus 12 raw rows = 6 positive + 6 unknown, and seven unique SKUs = one known +
four unknown + two conflicts. Five repeated rows contribute no extra weight.
Only K determines mean, median and basket proxy: 37.5 RUB.

The parameterized test generates two further complete inputs deterministically in a
temporary directory. `no_eligible` replaces all existing K price tokens with `0.00`;
it retains the same seven identities, now zero known + five unknown + two conflicts,
with four positive and eight unknown raw rows. `independent_foreign` appends SKU F in
family c with price `0.125 EUR`, name `Synthetic independent EUR`, category `root`,
and URL `https://example.test/F`. X's excluded foreign evidence must not suppress
the independent unsupported-currency error caused by F.

No FX rate is supplied or inferred. RUB/RUR is the documented alias. For sparse and
no-eligible cases the sales conversion range remains an explicit assumption of 5–10%,
with 500 searches/day, 40% failed, 30 days and recovery assumptions of 10%, 25%, 50%.
That gives 30–60, 75–150 and 150–300 modeled orders per period. Multiplication by
37.5 gives the expected sparse revenue ranges 1125–2250, 2812.5–5625 and 5625–11250 RUB.
With no eligible price, all revenue bounds and the basket proxy are null with a reason;
modeled orders still have those finite bounds. Neither output claims measured sales.

## Observed evidence

Runner: `nagimov-timur-x`. Production base:
`ab5141a4559901e5c89a83eb837e9988637c30d8`. Test/input commit: `84b768a`.
[actual.json](actual.json) records selected actual fields from the assertion run, including
the exact rejected CLI error. It is an evidence summary, not a raw stdout capture.
[source-hashes.json](source-hashes.json) pins the audited source, inputs and test bytes.

```text
.venv/bin/python -m pytest -q -s tests/test_effect_currency_populations.py
4 passed in 4.80s

.venv/bin/ruff check tests/test_effect_currency_populations.py
All checks passed!
```

One initial ruff E501 on a 102-character test line was corrected by line wrapping;
the subsequent owned-file lint passed. The focused test run passed before that
whitespace-only correction. `git diff --check` also passed. No failures were weakened,
skipped or marked expected. Public/CLI equality, all exclusion denominators and
conflict evidence matched the independent expectations. Strict JSON serialization
accepted the successful outputs; the independent foreign case exited 2 with empty
stdout and the explicit no-FX error. In-memory records and all input XML/JSON bytes
were unchanged after both success and rejection.

`git fetch origin` used the local vault remote; `git merge --no-edit origin/main`
reported `Already up to date` at the pinned production base. No network acquisition,
installation, full feed, broad suite or listening server was used.

## Handoff and limits

A1 is verified for the source currency ledger, alias/conflict exclusion partition and
the mixed-currency rejection boundary. A2 is verified for exactly one eligible price,
no eligible prices, finite/null outputs, explicit assumptions and unchanged records.
There is no claim about full-catalogue performance, all of AC-10's report sections,
financial forecasting validity or current-main canonical quality.

The remaining gate is an explicitly admitted `bash scripts/check.sh` run after the
T1355 current-main hub check. Standing rules 4003/3939 and lead message 4035 prohibit
that canonical run and publication before actual-runner serial admission. No canonical
success is claimed by this audit. Preserve these inputs, expected values and observed
evidence while arranging that check; do not repeat focused tests just to occupy a slot.
