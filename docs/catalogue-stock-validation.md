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
That oracle was absent from the implementation attempt's Git database. Its exact
source was subsequently recovered by lossless producer relay for the diagnostic
below; historical negative observations remain unchanged.

The HUMAN4939 implementation phase permits only dedicated tiny focused tests.
It expressly withholds full-suite, native submission and publication admission.
`bash scripts/check.sh`, merged-checkout independent audit replay and final acceptance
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
source/dedicated-test hashes, and the original helper length/hash. That attempt's
ignored directory retained `before.json`, `after.json`, `summary.json`, the exact helper,
harness, generated tiny inputs and `pytest.log`. The log SHA-256 is
`fbf290271f1523d347f17d58daf4c291fd25d4f8dd5ad8e09d8a3442c40e3f28`.
No production or test repair was necessary.

Final A1/A2 acceptance remains pending the reviewed prerequisite merges,
merged-checkout T-1399 oracle replay, canonical check and required native/actual
other-vendor review clearance listed above. No full suite, feed run, dependency
installation or publication was performed in this diagnostic phase.

## Unchanged independent audit diagnostic, 2026-11-27

At clean HEAD `960cc38d1279f308b1b341ba58f72dbddd0e4518`, the current task
contract admitted one replay of the original T-1399 audit. Producer packets
#5078/#5080/#5082/#5084/#5086 were independently concatenated and decoded:
15,328 base64 characters became exactly 11,495 bytes, matching the pinned
`5a265ce2f7b61c695a86c48aa65fe4cb34ce4089` oracle SHA-256 above. Readback
matched and the owned ignored copy was made mode 0444. Consumer acknowledgements
#5121/#5122 preceded execution. Source inspection confirmed no additional input
files: the original fixture generates all 29 tiny synthetic catalogues itself.

This fresh worktree did not retain the preceding attempt's ignored artifacts.
The original T-1402 helper was recovered again from packet #4986, independently
verified against its 1,265-byte/SHA-256 pin, and kept read-only. The prior 79-test
diagnostic was not repeated. No tracked application or test source changed.

```text
uv run --offline --no-sync python data/catalogue-stock-integration-check/run_strict_diagnostic.py
174 passed, 1 warning in 3.00s
```

The single process loaded the exact helper as `search.catalogue_stock` using
`importlib`, then ran `pytest.main` on the byte-for-byte original audit only.
All other search modules came from this checkout's `src/search`. A pytest plugin
captured the existing fixture results without changing the oracle or adding
consumer calls. `--record` was never invoked; historical evidence was untouched.
Execution used existing dependencies on host `10.211.59.139-vpn.dhcp.yndx.net`,
Python 3.14.7, from 06:15:14.388668 to 06:15:17.862959 UTC, exit 0. Harness wall
time was 3.5415 seconds including evidence capture. The warning was the existing
Starlette TestClient/httpx deprecation.

- A1: all 22 malformed catalogues were rejected by the actual loader,
  file-backed API startup and inspector. All seven Boolean/default controls
  were accepted, including rank, suggest and all three HTTP endpoints. The
  original 25-failure/149-pass baseline remains historical evidence.
- A2: all 29 input byte hashes were preserved. Valid selected-SKU stock alone
  controlled the availability bonus and feed badge: false/missing SKU stock
  yielded zero/no badge even with aggregate true; SKU true yielded +2/one badge
  even with aggregate false or missing. Selected prices, URLs, raw evidence,
  caller models and API catalogue preservation passed the unchanged oracles.
  Monetary/order coverage remains in the preceding dedicated 79-test result.

Before/after HEAD, clean status, all 35 tracked application/dedicated-test hashes,
helper and oracle length/hash were identical. Retained owned ignored artifacts:

| Artifact | SHA-256 |
| --- | --- |
| `strict-before.json`, `strict-after.json` (identical) | `4e1fcef0099c6397afb9bf2bde1ec39ab520575ecaddf8e51f225469c68d161e` |
| `strict-observations.json` (29 full records, 125,759 bytes) | `42dc551498a58607fcbc2d83e4c6191a741c3d969a1527ab84f618b38447b104` |
| `strict-pytest.log` | `9833f07afb98add107b59fa2f1b1c84fbf1f51ebc4300ee69aeef69f4b2a919e` |
| `run_strict_diagnostic.py` | `7a99bba5810b7e87bf3f08ee4149052f661d8ed0f3c074040d3b5aa4f51b763a` |
| `strict-summary.json` | `c35de53844caffe6e803e332c31d6798a870bfc1493af353ab45023d26f97fd4` |

This is an exact-source overlay diagnostic of the branch implementation. Required
reviewed prerequisite merges, current-main replay, admitted canonical
`bash scripts/check.sh`, and native/actual other-vendor reviews remain pending.
The current bounded contract requires blocking after this evidence commit and
prohibits another suite run or submission/publication. No source repair was needed.
