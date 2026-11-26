# Independent commercial clock audit — 2026-11-26

Observed production revision: `955b45e63fa8896894d4091d3faa5596225176c8`.
Scope: T-1318, SPEC F4/AC-7; public `badges_for_variant` and `load_badges`.
Result: 126 passing controls, 24 strict failures exposing one UTC normalization
overflow defect. Production repair dependency: T-1324. This is an audit of synthetic
controls, not evidence of live offers, fresh catalogue prices or website coverage.

## Inputs and preservation

The genuine identity is copied by `parse_feed` from the committed fixture:
product `url:https://store.softline.ru/terramaster/t9-500-pro-542149/`, SKU `542149`,
article `T9-500 Pro`, URL `https://store.softline.ru/terramaster/t9-500-pro-542149/`,
price `164876 RUR`, available `true`, catalogue date `2026-11-25 14:12`.
The test deep-copies the parsed product. Its original name, URL, parameters, price,
currency and identity remain intact. Only the copy receives explicitly synthetic
commercial configuration: one user/device, hardware term not applicable, VAT included,
physical delivery, RU, business, public membership, one item, standalone purchase.
The competitor costs 100 RUR more. All capture authorization/status claims, conditions,
promotion titles and dates are synthetic; `example.org` is a control URL, never fetched.
The fixture is not independent full-feed evidence and no historical reconstruction is claimed.

Every public invocation compares input dictionaries and the copied product before/after,
including exception paths. Both temporary JSON input files are SHA-256 checked before/after.
The module fixture also checks the original parsed product and original fixture bytes.
The following local bytes were separately compared against `git show` at the pinned
revision and matched exactly. No knowledge or production file was edited.

| Path | Bytes | SHA-256 |
| --- | ---: | --- |
| `src/search/badges.py` | 17341 | `a339b1e1cbf20119cb04dcac5d3ecea53d5d460ee735d26fd06e1f90ca0fa05e` |
| `tests/fixtures/feed_sample.xml` | 4213999 | `33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678` |
| `knowledge/prices.json` | 3 | `37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570` |
| `knowledge/promos.json` | 3 | `37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570` |

## Existing policy and arithmetic

External evidence requires timezone-aware observations with age in inclusive `[0, 24h]`.
Promotions additionally require inclusive `starts_at <= now <= ends_at`.
These are existing implementation semantics, not a proposed precision policy.
The legacy feed discount is separate: `oldprice > price > 0` can survive replay with
an original calendar date or null; it is not subject to external comparison freshness.
This audit uses a genuine variant without a feed discount so that no feed badge hides
the result of an external gate. It does not reinterpret missing feed dates as fresh proof.

Pinned main clock: `2026-11-26T12:00:00Z`, also represented as `05:00:00-07:00`.
Subtracting 24h gives `2026-11-25T12:00:00Z`, which is also `15:00:00+03:00`,
`05:00:00-07:00`, or `2026-11-26T02:00:00+14:00`.
`2026-11-25T11:59:59.999999Z` is 24h plus one microsecond old;
`2026-11-26T12:00:00.000001Z` is one microsecond in the future.
Leap control: `2024-03-01T00:00:00Z` minus 24h is `2024-02-29T00:00:00Z`,
also `2024-02-29T05:30:00+05:30`. One microsecond earlier is February 28.
Output dates normalize external observations to UTC; original timestamp strings remain
unchanged in inputs and returned `conditions`, rather than being replaced by the clock.

## Public invocation inventory and observed results

Each row runs both `badges_for_variant(product, variant, prices=..., promos=..., now=clock)`
and `load_badges(product, variant, temporary_directory, now=clock)`. The latter reads
complete `prices.json` and `promos.json` controls; no private helper is called.
Exact parameter values and reusable full inputs are in `tests/test_independent_badge_clock.py`.

| Test | Cases | Invocation/result |
| --- | ---: | --- |
| `test_equivalent_instants_at_inclusive_24h` | 16 | Four equivalent observations and two equivalent clocks; both external badges present, comparison delta 100, normalized date identical, original timestamps preserved. |
| `test_each_observation_clock_is_gated` | 88 | Independently mutate price row, own capture, competitor capture or promo observation. Exact 24h and age zero yield one badge; one microsecond older/future, naive datetime, date only, invalid non-leap February 29, garbage, null, numeric and missing yield none. |
| `test_promotion_endpoints` | 16 | Exact offset start/end accepted; one microsecond before start/after end rejected; zero-length interval accepted at its instant; reversed interval, missing start, naive end rejected. |
| `test_leap_day_24h_rollover` | 6 | Leap-day equivalent offsets yield both badges at 24h; February 28 one microsecond earlier yields neither. |
| `test_unrepresentable_utc_observation_is_hidden` | 24 | Two offset overflow timestamps independently placed in six external time fields; all raise `OverflowError`, expected no badges. Strict failures, no skip/xfail or exception oracle. |

## Concrete defect and reproduction

`_time` parses offset ISO datetimes and calls `astimezone(UTC)` but does not catch
`OverflowError`. `0001-01-01T00:00:00+14:00` underflows Python's UTC year range;
`9999-12-31T23:59:59-14:00` overflows it. The former is ancient and the latter future;
neither can support fresh commercial proof at the pinned clock.

Minimal complete public reproduction using the genuine copied variant and full synthetic
offer/condition/source records is the parametrized regression above. Run:

```sh
uv run --offline --no-sync pytest -q tests/test_independent_badge_clock.py --tb=short
```

Actual: exception at `src/search/badges.py:16`, propagated through both public entry points.
Expected: return `[]` for each unusable observation, without mutating source inputs.
Affected fields: comparison `checked_at`, both offer `source.checked_at`, and promotion
`checked_at`, `starts_at`, `ends_at`. Reported immediately to lead in agflow #2996;
lead created T-1324 and assigned it as a dependency (#3001/#3002). No production edit made.

## Validation and remaining work

`bash scripts/install.sh` installed committed locked dependencies after the initial
environment had no installed `search` package. Initial one-shot probes therefore first
failed with `ModuleNotFoundError`; after install the minimal overflow probe reproduced.
`uv run --offline --no-sync ruff check tests/test_independent_badge_clock.py`: passed.
The full audit invocation above, also rerun with `--tb=no`, produced
`24 failed, 126 passed`; all failures are the documented overflow regression.
`git diff --check`: passed. The original byte comparisons all returned true.

A1 is partially verified: all ordinary boundary controls pass, but unusable extreme dates
crash. A2 is verified by this dated inventory, pinned revision, reproduction and preservation
assertions. Per lead #3002, no known-failing full project check is run while the repair is
pending. This task is blocked, not submitted. After reviewed T-1324 integration, resume,
merge origin/main, rerun the unchanged audit and `bash scripts/check.sh`, update this report
with the integrated revision and outcomes, then submit only if all checks pass.

gap: T-1324 must repair UTC overflow handling and reach reviewed main.
gap: T-1318 must resume after that merge and run unchanged regressions and canonical check.

## Independent integration replay — 2026-11-26

The sections above preserve the original failing observation and its then-pending gaps.
Reviewed repair T-1324 is now integrated from main revision
`b999d8d2ad4c9fec87e38d81c565ca14fb4d8adf`; the exact replay checkout is merge
`0503a314e1fe0f983c76108fb3d682102b7dcaeb`. This attempt edits no production files.

The original 150-case oracle is byte-identical to audit commit
`b1b5f481054f9ae3f69ab042d36e8b740e79fa3a`: 7912 bytes, SHA-256
`1598098eb0fbdd1c30173bfb5bfdd6e19dd409dc251f328c7fe050ff73010851`.
No assertions, parameters, skips or exception expectations were changed.

After `git fetch origin` and `git merge origin/main`, the first pytest invocation
could not spawn pytest because this attempt had no installed dependencies.
`bash scripts/install.sh` succeeded using the committed lock. Then:

```sh
uv run --offline --no-sync pytest -q tests/test_independent_badge_clock.py --tb=short
```

Result: **150 passed in 0.83s**. The invocation inventory above still applies:
16 equivalent-instant controls, 88 observation gates, 16 promotion endpoints,
6 leap-day controls and all 24 original strict overflow regressions pass through
both public APIs. Unrepresentable dates now return no badge, preserving source inputs.
This independently verifies A1 against the integrated repair.

The fixture and both knowledge JSON files retain exactly the original sizes and
SHA-256 values in the historical table, and match integrated main byte-for-byte.
The only production byte change since the original observation is the reviewed repair:
`src/search/badges.py` is now 17601 bytes with SHA-256
`becc54a2cfcfe1b68204efcd001297c0eadadf3611dd5715637f651f6df5bcb4`, matching
integrated main byte-for-byte. Source-file comparisons used `git show` and local
bytes directly; the oracle also verifies product, observation and temporary input
preservation on every invocation. All commercial controls remain explicitly synthetic.

Canonical check scheduling was requested from the lead with the runner hostname;
its result will be appended before submission. The original production dependency
and unchanged-oracle replay gaps are resolved.

Current validation status: owned-test ruff and `git diff --check` pass. The full
task diff against integrated main contains only the two owned audit files and was
reviewed. Per lead instructions #3191/#3192 and the reserved runner queues,
`bash scripts/check.sh` has not been launched in this attempt. Scheduling requests
#3199/#3202/#3203 identify macOS hostname `10.211.59.139-vpn.dhcp.yndx.net`.
No slot assignment had arrived at handoff. This is a scheduling blocker, not a
production failure or a canonical pass. A1 and A2 have independent audit evidence;
the required canonical check remains unverified, so the task is not submitted.

gap: Lead must assign a canonical check slot; resume T-1318, integrate current main,
rerun the unchanged oracle and `bash scripts/check.sh`, and append actual outcomes.
