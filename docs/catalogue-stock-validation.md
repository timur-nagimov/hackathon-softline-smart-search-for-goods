# Catalogue stock validation at load time

`search.build.load_products(path)` accepts a JSON file or an index directory.
After the existing `search.monetary_json._loads_products` decoder returns, it calls
`search.catalogue_stock.validate_stock_fields(row, path="products[index]")` for
every row before constructing any `Product` or `Variant` model. An explicit
`available` field on either level must be exactly a Boolean. Strings (including
`"false"`), integers, fractional numbers, null, arrays and objects raise a
field-specific `ValueError`. The caller receives no partial catalogue.

Absent fields retain the existing model default `False`. Validation does not
insert fields, coerce values, reorder variants or derive product aggregates.
For example, a source product with `available: true` and a selected SKU with
`available: false` remains that way; ranking and selected-SKU badges use the
SKU's own evidence. Metadata named `available` in `raw_fields` is preserved.

All file-backed API startup, search and suggestion consumers use this loader.
The fix changes no ranking, suggestion, badge, API, inspector or dataclass code.
The independent inspector continues to reject explicit non-Boolean availability.
The monetary decoder remains responsible for exact supported monetary values;
stock validation neither replaces it nor reparses JSON. Source files are read
without rewriting their original bytes.

## Dedicated regressions

`tests/test_catalogue_stock_validation.py` uses tiny literal synthetic JSON
catalogues and an empty knowledge directory. It covers:

- A1: truthy and falsy invalid JSON stock types at both structural levels, in
  either variant order; loader and inspector rejection; file-backed API failure
  during startup before public stock/discount output; no model construction even
  when only a later row is invalid.
- A2: all true/false/missing product and SKU combinations, including aggregate
  contradictions; source variant order; actual loader to search/suggest and
  file-backed `/search`, `/suggest`, `/variant-badges`; selected-SKU availability
  score, URL and discount evidence; inspector agreement and source SHA-256;
  ordinary/exponent/exact large integer/null monetary controls and unsupported
  monetary precision rejection.

The missing-field cases check both reconstructed model defaults and the original
source's continued field absence. Valid aggregate contradictions are accepted
without inventing a recomputed source fact.

## Branch implementation and remaining gates

Implementation is based on `origin/main`
`b48db3049e34558dcd76aeeca7901a9d6ebcee9e`, which includes T-1366's monetary
decoder. Normal `git fetch origin` and `git merge origin/main` found the branch
up to date. Scoped Ruff and `git diff --check` pass.

T-1402 owns the stock helper; this task only imports its documented callback.
The supplied original helper pin is
`d66f508196f9c50a8cff91371d7a769e708e43d0:src/search/catalogue_stock.py`,
SHA-256 `ac838327a99d27d1358533961a3651faa3b13bd7da4b1f9cc79458a41f4dddf8`,
with follow-up `2c2d9434e1eead49cb0b9c90836a3d9f1376370a` and final
`95c86336b158f45776a693c3d619ba68efc1bc64`. Those objects were absent from
this attempt's Git object database and normal origin refs at implementation time.
No helper was recreated or written into an unowned tracked path.

Required reviewed merges of T-1402 and T-1406 remain external gates. The original
T-1399 audit at `5a265ce` must be replayed unchanged after integration:
`tests/test_json_stock_type_boundaries.py`, 11495 bytes, SHA-256
`344c1908c958b99b24a6f79627768e12c15474a99cadf4cb8bd94b543cf9af82`.
That oracle is absent from this attempt's Git database; its source and historical
negative observations have not been modified or replaced by these new tests.

The HUMAN4939 implementation phase permits only dedicated tiny focused tests.
It expressly withholds full-suite, native submission and publication admission.
`bash scripts/check.sh`, integrated independent audit replay and final acceptance
therefore remain unverified until the required reviewed prerequisites and actual
physical-runner clearance arrive. A diagnostic run with an exact helper overlay,
if performed, is evidence about the branch implementation only and does not
establish a reviewed integrated checkout or final acceptance.

## Exact-helper diagnostic, 2026-11-27

The recovered producer packet #4986/#4987 was independently decoded into the
owned ignored `data/catalogue-stock-integration-check/catalogue_stock.py`:
1,265 bytes, matching the original helper SHA-256 above. The file was made
read-only; no tracked helper was created. Consumer checksum acknowledgements
were sent to T-1402 and the lead before execution.

One process ran the existing dedicated tests at implementation HEAD
`f74962efdfc5e8ed0c85961545faf47b9b4ebfe0`:

```text
uv run --offline --no-sync python data/catalogue-stock-integration-check/run_diagnostic.py
79 passed, 1 warning in 2.60s
```

The ignored harness loaded the exact original helper using `importlib`, registered
it as `search.catalogue_stock`, and called `pytest.main` for only
`tests/test_catalogue_stock_validation.py`. Other application imports came from
this checkout's `src`. This was a source-overlay diagnostic, not a merged-main
run. It used existing dependencies on host `10.211.59.139-vpn.dhcp.yndx.net`,
Python 3.14.7, from 05:41:43.114411 to 05:41:45.949504 UTC (exit 0). The single
warning was the existing Starlette TestClient/httpx deprecation.

- A1 diagnostic evidence: 52 malformed stock-token/level/order cases passed
  through actual loader rejection, inspector rejection and file-backed API
  startup rejection. The later-invalid-row case also proved that no model was
  constructed before all stock fields were validated.
- A2 diagnostic evidence: 18 Boolean/missing/order cases passed through actual
  loader, search, suggestion, API search/suggestion/variant badges and inspector.
  Selected-SKU stock evidence, source bytes/default absence and aggregate
  contradictions were preserved. Eight monetary acceptance/rejection controls
  passed without changing the existing decoder.

Before/after snapshots confirmed identical HEAD, all 35 tracked application
source/dedicated-test hashes, and the original helper length/hash. The ignored
directory retains `before.json`, `after.json`, `summary.json`, the exact helper,
harness, generated tiny inputs and `pytest.log`. The log SHA-256 is
`fbf290271f1523d347f17d58daf4c291fd25d4f8dd5ad8e09d8a3442c40e3f28`.
No production or test repair was necessary.

Final A1/A2 acceptance remains pending the reviewed prerequisite merges,
unchanged T-1399 oracle replay, canonical check and required native/actual
other-vendor review clearance listed above. No full suite, feed run, dependency
installation or publication was performed in this diagnostic phase.
