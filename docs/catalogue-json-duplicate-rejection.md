# Duplicate catalogue JSON source members

`search.monetary_json._loads_products` supplies the T-1405
`search.source_json.unique_object_pairs` callback to its existing single JSON
parse. `load_products` therefore rejects repeated decoded member names before
constructing any products. File-backed API startup uses that loader before
publishing its product snapshot, search, suggestions or SKU selection evidence.
Escaped names collide after normal JSON string decoding. Equal-value duplicates
and duplicates inside arbitrary nested metadata are also rejected; ordinary
unique metadata retains its values. This policy concerns members within an
object, not repeated parameter names in separate list objects or repeated rows.

The inspector already supplies a strict duplicate callback. Its callback and
error text remain intact, as does its nonfinite-number callback. The decoder's
monetary token checks, exact integer decoding and public int/float/null model
shapes are unchanged. No build, API, inspector, ranking, model or frozen data
files are edited by this task. No shared wiring is needed: both public readers
already call the monetary decoder.

## Immutable input custody

The dedicated test embeds exact raw bytes obtained with `git show` from audit
commit `4112f9d65c724fbf33a3264f4bac35adac29fbd4`, under
`docs/qa/json_duplicate_source_members/inputs/`. Each of the eleven literal byte
strings is checked against the original manifest's byte count and SHA-256.
There is no JSON reserialization or modification of the original audit, its
strict assertions, observations or input blobs. These embedded copies allow
the dedicated test to run without another worker's workspace or Git objects.

Seven conflicts cover SKU, variant name 4.0/5.0, vendor article, false/true stock,
URL, product key and escaped SKU. Two more duplicate controls cover equal values
and nested metadata. Two unique controls exercise actual file-backed `/search`,
`/suggest` and `/variant-badges`, including version matching and unknown SKU 404.
Additional synthetic cases reverse stock/version order and include duplicate
money and an escaped nested metadata key. JSON and HTML inspection rejection
preserve existing reports, input bytes and directory contents. Unique monetary
controls cover all three money fields, ordinary decimals/exponents, exact large
integers, nulls and precision/range rejection. A callback counter checks that
the existing decoder performs one parse.

## Bounded branch evidence

Actual host: `10.211.59.139-vpn.dhcp.yndx.net` (R1002), existing Python 3.14
environment; main `b48db3049e34558dcd76aeeca7901a9d6ebcee9e` was fetched and
merged normally (already current). Test commit: `583030b65fca3091b267a521808f830842298799`.

Before the fix, the dedicated standard command yielded **13 failed, 56 passed**
in 2.57 seconds. All seven original conflicts plus equal-value/nested and novel
duplicates failed rejection. Original inspector controls already passed.

T-1405 is not yet a reviewed merge in this checkout. The exact original helper
was read from Git commit `697e7ea2db7c194e3dad2fb848289c28c5551eba` into the ignored
`data/catalogue-json-duplicate-rejection/source_json.py`, then made read-only.
Its **943 bytes**, SHA-256
`1814832b29a4a6ae95dbab54785cd4ea9872edc199c0410e51fd4260c01693b9`, match the
independent T-1405/lead pin. The hash was verified before and after the diagnostic.
Only this original module was loaded with `importlib.util.spec_from_file_location`
under `search.source_json`; `pytest.main` ran the dedicated test in that same
process. No unowned tracked file was copied, replaced or patched.

That isolated diagnostic yielded **69 passed** in 0.39 seconds. It exercised real
loader, inspector, API startup and HTTP entry points with the original helper,
but **does not establish integrated-main acceptance**. Both runs reported the
existing Starlette/httpx deprecation warning. Scoped Ruff passed for the owned
Python files, and `git diff --check` passed.

Retained ignored evidence:

| File | Result |
| --- | --- |
| `data/catalogue-json-duplicate-rejection/baseline.txt` | Original 13-fail/56-pass output |
| `data/catalogue-json-duplicate-rejection/diagnostic.txt` | Isolated 69-pass output |
| `data/catalogue-json-duplicate-rejection/source_json.py` | Exact read-only prerequisite helper |

## Required continuation

The human4939 branch-phase contract forbids full-suite, native publication and
submit operations now. T-1366 and T-1405 reviewed-merge prerequisites, integrated
public replay, canonical check, actual other-vendor review and native clearance
remain external gates. The normal command below requires the real prerequisite
merge; the diagnostic overlay is never a substitute for that merge:

```bash
uv run --offline --no-sync pytest -q tests/test_catalogue_json_duplicate_rejection.py
```

Replay the original T-1400 strict audit unchanged after its normal integration.
Obtain actual-runner admission before `bash scripts/check.sh`. No install,
full-feed, DEV/evaluation, benchmark, full-suite, server, submit, push or native
publication was performed in this bounded phase.

evidence A1: diagnostic 69-test run rejects all seven pinned source conflicts at
the real loader and file-backed API startup, with inspector rejection consistent;
integrated reviewed-main proof remains unverified.

evidence A2: the same diagnostic passes pinned unique/duplicate metadata controls,
novel reversed/escaped/nested cases, monetary semantics, read-only source and
retained-output checks; integrated reviewed-main proof remains unverified.

gap: prerequisite reviewed merges and unchanged independent T-1400 audit replay.
gap: actual-runner canonical admission/check, actual other-vendor review and native clearance.
