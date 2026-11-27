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

## Prior attempt: bounded branch evidence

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

Ignored evidence retained by the prior attempt (not copied into this checkout):

| File | Result |
| --- | --- |
| `data/catalogue-json-duplicate-rejection/baseline.txt` | Original 13-fail/56-pass output |
| `data/catalogue-json-duplicate-rejection/diagnostic.txt` | Isolated 69-pass output |
| `data/catalogue-json-duplicate-rejection/source_json.py` | Exact read-only prerequisite helper |

## Unchanged independent audit replay

The newly authorized single T-1400 replay ran on 2026-11-27 at 06:19:49 UTC,
on actual host `10.211.59.139-vpn.dhcp.yndx.net`, macOS 26.3.1 arm64, existing
Python 3.14.7 and uv 0.13.10. Application HEAD was
`18ce7fd0caf46b6c5bfb59fd29964f9eeacb2635`; local `origin/main` remained
`b48db3049e34558dcd76aeeca7901a9d6ebcee9e`. This was a diagnostic source replay,
not canonical admission or reviewed-main acceptance. The prior 69-case suite
was not repeated. T-1400's original **14 failed / 12 passed** baseline remains
unchanged.

Original Git commit `4112f9d65c724fbf33a3264f4bac35adac29fbd4` supplied:

| Immutable file | Bytes | SHA-256 |
| --- | ---: | --- |
| `tests/test_json_duplicate_source_members.py` | 8058 | `123de036388692b856aa2777711664b887e4adf615bbffee70ce6aa15806d62e` |
| `docs/qa/json_duplicate_source_members/manifest.json` | 3993 | `d853ff5065b165a8499f1976c9b4892bd0212637dc76ccf746fee476507da403` |

All eleven raw input sizes and hashes matched that immutable manifest. These
files were copied byte-for-byte into the owned ignored
`data/catalogue-json-duplicate-check/` with the same tests/docs layout, then made
read-only. The oracle's `__file__` resolution and every assertion stayed intact.
Custody was acknowledged to the lead and T-1400 before execution (#5141/#5142).

The exact 943-byte helper from Git `697e7ea2db7c194e3dad2fb848289c28c5551eba`,
with the independently pinned SHA-256 `1814832b29a4a6ae95dbab54785cd4ea9872edc199c0410e51fd4260c01693b9`,
was supplied from ignored `overlay/source_json.py`. An ignored `sitecustomize.py`
loaded only this missing module through `importlib`; inherited `PYTHONPATH`
supplied the same original helper to the inspector subprocess. Runtime records
confirm both parent and child helper paths/hashes. All other application modules
resolved to this checkout's real `src/search/` files. No tracked helper, oracle,
historical observations or logs were written. No `--record` was used.

The one-shot harness called `pytest.main` once, with `-q`, the mirrored original
test path, `--tb=short` and `-p no:cacheprovider`; project configuration also added
`-ra`. It captured the oracle's existing `observed` fixture without replacing it:

```bash
PYTHONPATH="$PWD/data/catalogue-json-duplicate-check/overlay:$PWD/src" PYTHONDONTWRITEBYTECODE=1 uv run --offline --no-sync python data/catalogue-json-duplicate-check/run_replay.py
```

Result: **26 passed, one existing Starlette/httpx deprecation warning, 2.62 seconds,
exit 0**. Actual loader and API startup rejected all seven conflicts, same-value
duplicates and nested metadata duplicates with `Duplicate JSON field`. Inspector
rejection remained consistent. Both unique controls returned HTTP 200 for search,
suggest and selection, HTTP 404 for the earlier SKU, selected `SYN-LAST`, and
reported `version: match`; unique arbitrary metadata survived. The real inspector
CLI exited 1 on the stock conflict with no stdout or traceback, preserving source
bytes and the previous report.

Before/after snapshots contain exact sizes and SHA-256 for all tracked application,
knowledge and web files, project/lock files, original oracle/manifest/inputs,
helper and harness. Their file mappings were identical; aggregate SHA-256:
`347b2f665b78e18dd47e6e84e80afd58f113e8f167a0b1caa4926231abc7abea`.
In particular the real monetary decoder was 2767 bytes, SHA-256
`322735c96c14fa17cec505085a9484911204f343898da39af5c914db8d4f7a7d`.

Retained evidence under the owned ignored `data/catalogue-json-duplicate-check/`:

| File | SHA-256 |
| --- | --- |
| `before.json` | `21ff488ab31862f71bd03ea4af2bc11c052f8ad312a3ac4dd87471de968d0da8` |
| `after.json` | `7de8a72ffcd34e56682fb8cf0bcca68b37f9f0a972acb560a7796c54fe1b8bb8` |
| `replay.txt` | `409d9a9c0d717c04cbdc3ca095d0c6c8a8ec87e7a09c2607b3b9f6adff6536fb` |
| `public-outcomes.json` | `1f8a967cc051e2fca108e9c2322cf2b912cfa3ff5502c6dbffe072ed513e51e1` |
| `runtime-imports.jsonl` | `5be07411501c0e1d017e652ee3af489e56a3b407b40b29175b5b42aedb4286c9` |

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

evidence A1: unchanged original 26-case diagnostic passes all seven conflicts
through the real loader, file-backed API startup and inspector, confirming the
prior 69-test result; integrated reviewed-main proof remains unverified.

evidence A2: original 26-case diagnostic passes unique/equal/nested/escaped source
controls, public values, input preservation and real CLI retained-output checks.
Prior 69-case monetary/reversed/JSON/HTML controls remain recorded without repeat;
integrated reviewed-main proof remains unverified.

gap: prerequisite reviewed merges and integrated unchanged T-1400 replay on current main.
gap: actual-runner canonical admission/check, actual other-vendor review and native clearance.
