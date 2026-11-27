# Supplied catalogue stock fields

`from search.catalogue_stock import validate_stock_fields`

Call `validate_stock_fields(record, *, path="product") -> None` on one decoded
Product dictionary before model construction. It accepts only exact Python
`bool` values for explicitly present product and variant `available` fields.
JSON `null`, numbers (including `0`/`1`), strings, arrays and objects are rejected;
no truthiness conversion occurs. Missing stock fields remain absent, allowing
the existing models to apply their `False` defaults.

The helper raises `ValueError` with a structural path, for example
`product.variants[2].available must be a Boolean`. A caller can set
`path="products[7]"` for catalogue-level diagnostics. Product and variant records
must be dictionaries; supplied `variants` must be a list of dictionaries.
Malformed navigation containers also raise a path-specific `ValueError`.
Validation checks product stock first, then variants in their supplied order,
and stops at the first error.

The helper reads without modifying, sorting, copying into or caching caller
containers. Repeated variant records and ordered source fields remain intact,
on success and failure. It does not traverse raw source metadata, validate
money/URLs/identity, reconcile product stock with variant stock, or compute
prices. Successful validation establishes only that supplied stock values have
the required type; it does not certify availability when stock is missing.
It validates decoded values, not original JSON tokens or duplicate JSON keys.
There are no dependencies, I/O or import-time actions.

T-1401 owns loader integration after the reviewed merge of this helper and its
other prerequisites. This task supplies no build/model/API wiring. Focused
synthetic coverage: `uv run --offline --no-sync pytest -q tests/test_catalogue_stock_fields.py`.

## Author validation, 2026-11-27

Recovered helper commit `d66f508196f9c50a8cff91371d7a769e708e43d0` and
tests/documentation commit `2c2d9434e1eead49cb0b9c90836a3d9f1376370a`.
The earlier 56 focused tests and scoped Ruff passed; neither was repeated
separately. Source SHA-256 remains
`ac838327a99d27d1358533961a3651faa3b13bd7da4b1f9cc79458a41f4dddf8`;
test SHA-256 remains
`c6b0823e0db2f66c51a663f91b584f9c72e45341a6af7b3b81efd767c03ff9b2`.

Merged main `b48db3049e34558dcd76aeeca7901a9d6ebcee9e` normally, then ran
one unfiltered `bash scripts/check.sh` at frozen merge commit
`266c7ae90f663bce72b59cb1fc929c3e61651b63`, using the existing Python 3.14.7
environment on R1002 (`10.211.59.139-vpn.dhcp.yndx.net`). Lead clearances
4691/4697 authorized this author run only. Ruff passed; **5,325 tests passed**,
including all 56 stock-helper cases, in 570.64 s with one Starlette deprecation
warning. A1 covers exact Boolean controls, rejected explicit types and missing
defaults; A2 covers malformed navigation, structural paths, repeated containers,
order and byte preservation, and untouched unrelated metadata.

The unchanged 4,842-byte guard has SHA-256
`2485ada3ab865a9f6803cf28e75bb925b8b1cfe1b90ed6ecc906fd07fad80ded`.
Its immediate PID-deduplicated runner preflight was 713,326,592 B with no heavy
job. Start: 02:59:39.438587Z; terminal: 03:09:22.608778Z; wall: 583.169473 s;
exit: 0. Job 7e9 B / runner-union 8e9 B guards did not fire. Sampled peaks:
5,603,360,768 B job and 6,245,236,736 B runner union. Configured polling was
0.5 s across 1,065 snapshots. Actual gaps in seconds: min 0.534946,
median 0.545122, p95 0.550445, p99 0.591438, max **2.012472**; one gap exceeded
1 s. These are sampled observations, not a continuous memory bound. No retry.

All 1,637 tracked hashes and HEAD were equal before/after. The guard cleanup
and an independent complete numeric host snapshot at 03:09:22.769035Z found
all 170 seen job PIDs/descendants, job PGID 13655, and guard PID/PGID 13651
absent. Raw evidence, full gaps/PID lists and file hashes remain under ignored
`data/catalogue-stock-check/`. The complete `summary.json` SHA-256 is
`aafa8d6dc68558620ac4d9310b63f4e69f7ba1c85189be5449f464907f5e483d`;
`canonical/check.log` is
`8928e9f91fc953a8836ec3804c3aa1019eb7c1408da1705fea685ce9b2b86746`;
both freeze files are
`486f24527ba72f85b669963715a89ea9863bcdf65d4bdfebf284cfff78807bd0`.

Publication remains blocked pending the required actual-Claude account review,
actual other-vendor task review, and new native placement authorization. This
pure-helper result does not establish loader integration, public SKU/API
acceptance, or full-feed/466-query DEV acceptance. T-1401 retains integration.
