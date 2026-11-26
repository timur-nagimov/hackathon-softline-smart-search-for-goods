# Nested XML scalar rejection (T-1314)

The parser now rejects XML child markup in category names and every direct offer
field, including parameters and fields retained only in `raw_fields`. It raises a
`ValueError` identifying the scalar tag, offer/category ID and parameter name when
applicable, before interpreting a price, currency default or product identity.
Literal escaped strings and CDATA remain text; they are not treated as markup.

`_check_scalar` validates completed scalar nodes, including comments and processing
instructions that would otherwise hide trailing text. A streaming start-event
check rejects element children before a nested `category` or `offer` could be
interpreted or cleared. Existing DTD/entity/network parser settings, subtree
release, model shapes and build publication code are unchanged. There is no new
shared-file wiring or interface change.

## Source and controls

The independent reproducer and report were read unchanged from commit `3a09125`
using `git show`. Its original observation was on `e34b264`: nested price,
currency and parameter values silently produced null, RUR and empty text.

The dedicated tests independently verify the committed fixture SHA-256 against
`tests/fixtures/feed_provenance.json`, then copy the original categories and SKUs
504, 2467 and 57805 into temporary consumer-owned files. Source SKU **57805** is
`group:58327`, URL `https://store.softline.ru/bystorm/fdwlist-57805/`, with original
price/oldprice `0.00`, currency `RUR`, and `Разрядность` value `32`, unit `bit`.
All malformed mutations are explicitly synthetic; no malformed original feed row
is claimed and no source catalogue or frozen evaluation data changes.

The three reported mutations replace only the selected scalar's text with
`<synthetic-value>64</synthetic-value>` (price/parameter) or
`<synthetic-value>EUR</synthetic-value>` (currency). Both public `parse_feed` and
`build_index` now reject them. For example:

```text
Nested XML markup in scalar <price> in offer id='57805'; expected literal or CDATA text
Nested XML markup in scalar <currencyId> in offer id='57805'; expected literal or CDATA text
Nested XML markup in scalar <param> name='Разрядность' in offer id='57805'; expected literal or CDATA text
```

Each case checks the prior `.current` target, SHA-256 of **all three** canonical
artifacts, public reload equality, unchanged input hashes and unchanged directory
entries (no staging residue). A subsequent valid build changes the generation,
preserves the previous generation's hashes, roundtrips the original products and
passes SQLite integrity/count checks.

Novel negative controls cover name, URL, oldprice, categoryId, vendor, vendorUrl,
vendorCode, picture, description, sales_notes, delivery, pickup and an arbitrary
raw source field with valid leading text plus nested markup. Other cases cover
functional/group category names, reserved nested offer/category/param tags and
comments/processing instructions with trailing text. Positive controls retain
original SKU names, URLs, currency, zero-price unknown values, repeated licence
parameters in order and original `bit` units. Synthetic escaped/CDATA strings and
repeated parameters with different/nonexistent units roundtrip through the real
build/load entry points with unchanged product identities. Existing full-fixture
and protected XML boundary tests are run without edits.

## Verification

Runtime: macOS 26.3.1 arm64, CPython 3.14.7, lxml 6.1.3, SQLite 3.53.4.
Locked dependencies installed with `bash scripts/install.sh` (exit 0).

- Regression commit `00bebdd`, before production repair: dedicated suite
  **23 failed, 1 passed**; positive control passed, negative controls exposed loss
  or an unrelated error after misinterpreting nested tags.
- Production repair `a638b98`: `uv run --offline --no-sync pytest -q
  tests/test_feed_nested_scalar_rejection.py tests/test_feed_xml_boundaries.py
  tests/test_feed.py tests/test_build.py` — **51 passed in 6.16s**, exit 0.
  Dedicated ruff check also passed.
- `origin/main` was fetched and merged before the canonical check, incorporating
  reviewed main revision `4b88025`.
- On merged revision `89d3bbf` (report committed as `322a0e3` while the check ran),
  unfiltered `bash scripts/check.sh` passed: ruff clean, **4584 passed, 1 warning
  in 768.38s (12:48)**, exit 0. The warning is the dependency's Starlette/httpx
  deprecation. All 24 dedicated rejection/preservation/positive regressions and
  the unchanged protected XML boundary suite passed in this run.

### Resumed integration

The first submission, S-1291, was refused because the runner's canonical check
timed out after ten minutes around `test_recommend.py`; it reported no failing
assertion. Work was parked pending the main-check repair. The earlier local pass
above remains historical evidence, not a pass for a newer merged revision.

On resume, current `origin/main` revision `c69a82b` was merged without conflicts
as `fefb987`. On R1001 (`nagimov-timur-x`, workspace under
`/Users/nagimov-timur`), the same four-file focused pytest command above passed
**51 tests in 9.11s**, exit 0. The parser, dedicated regressions and protected XML
tests required no changes. The complete diff against that main revision contains
only the three task-owned paths. A fresh canonical check requires the lead's
serial runner admission; its result will be recorded separately.

On the next resume, `git fetch origin` and `git merge origin/main` confirmed that
main remained `c69a82b` and was already integrated. Message #3538 admitted one
canonical run after confirming R1001 (`nagimov-timur-x`, workspace under
`/Users/nagimov-timur`). On **2026-11-26 UTC**, unfiltered `bash scripts/check.sh`
on frozen revision **`e8851b5c5e9b24f3ee780678652fa34dbcc93030`** passed: ruff clean,
**4944 passed, 1 warning in 406.85s (0:06:46)**, exit **0**. All 24 dedicated
regressions and 10 unchanged protected XML boundary tests passed. The warning
was the Starlette/httpx dependency deprecation. The process exited and the serial
slot was released; there was no retry. Runtime was macOS 26.6.2 arm64, CPython
3.15.0, lxml 6.1.3 and SQLite 3.54.1. This report update is documentation only
after that check; runtime, tests, fixture and provenance bytes stayed frozen.
The independent oracle commit `3a09125` remains absent from this attempt's local
objects, as on the prior resume; its unchanged read in the original attempt is
historical evidence, and its owner still performs the independent rerun.

This evidence covers parser/build correctness on committed genuine fixture data
and labelled synthetic mutations. It is not a full-catalogue performance or
process-crash durability measurement. Independent T-1303 retains ownership of its
unchanged oracle and post-integration audit.
