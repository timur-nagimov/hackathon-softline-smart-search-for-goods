# Dated independent helper review — 2026-11-27

Verdict: no concrete defect found in the 11 novel boundaries below. All 19
complete synthetic Product inputs produced the independently expected outputs.
This verdict applies only to the archived T-1377 helper at
`4bd408a818fe3be4157c7591b8f8bf0658c4857a`, SHA-256
`9201ab4365e69c10d9243b8f3d803c48245f3441d02086a8d1e3d44632ef01d9`.
It does not certify current-main integration, selected-SKU suitability,
compatibility, actual top four families, or full-catalogue/466 DEV acceptance.

## Inputs, expectations and observations

`cases.json` contains every full input, full expected output, independent
rationale and comparison with the original author tests. Expectations were
committed at `817ad3b` before the first helper execution. `observed.json` stores
every actual output, including complete nested source evidence, keyed by case.
Final input refinement `768bd69` makes the unknown twin's SKU/URL/raw fields
internally consistent with its independent offer key. Expected outputs remain
unchanged; the affected case passed again (1 passed, 15 deselected in 0.01s).
The strict tests compare newly executed outputs with both files. All products
are explicitly synthetic; none is a new catalogue row or vendor source claim.

| Novel case | Expected and observed |
| --- | --- |
| Identical vendor repeated twice | Exact original key / false / empty evidence |
| Identical server series repeated twice | Exact original key / false / empty evidence |
| Identical hardware type repeated twice | Exact original key / false / empty evidence |
| Agreeing repeated model aliases, all three accepted prefixes | Proven, all three source model values retained in order |
| Late conflicting alias following three agreeing models | Exact key including surrounding spaces / false / empty evidence |
| Same full title and model, independently different vendor/series boundary | Two different proven tuple keys |
| RV-12, RV.12, RV12 | Three different proven keys; punctuation preserved |
| ASCII AB12, Cyrillic АB12, fullwidth ＡB12 | ASCII proven; both unsupported Unicode models unknown |
| Unicode vendor/series containing regex punctuation | Proven literal source boundaries, ASCII BX7 model |
| Two variants with internally consistent but different complete model titles | Whole Product unknown for either ordering/displayed title |
| Proven product and identical-title duplicate-type twin | Proven / unknown / proven, independent calls |

Duplicate vendor/series/type cardinality follows the author's explicit interface;
identical duplication is conservatively unknown even though it need not be a
semantic contradiction. Repeated model fields differ: every agreeing value is
allowed and retained. Unsupported Unicode model tokens are interface limits,
not evidence of a defect. Unicode vendor/series strings themselves are supported.
The original tests cover different numbers/vendors, conflicting duplicate
fields, and a second variant with a contradictory model parameter; this review
adds distinct cardinality, punctuation, boundary and internally consistent
mixed-title cases rather than copying those author tests.

## Execution and strict controls

The replay verifies the archived bytes before compiling them into an isolated
module and calling the original public `hardware_family_identity(Product)`.
It never imports a current-main `search.families`, replaces that package, edits
production source, or reimplements the helper. Product/Variant reconstruction
uses the shared public model contract. No server or network acquisition runs.

Focused command using existing dependencies:

```bash
.venv/bin/python -m pytest -q tests/test_preflight_families.py
.venv/bin/ruff check tests/test_preflight_families.py
```

Observed: 16 tests passed in 0.04s; owned ruff passed. Controls verify:

- Every archived source/reference file matches separately pinned length/SHA-256.
- Same-length alteration and truncation are rejected before execution.
- Syntax and execution errors propagate visibly rather than returning unknown.
- An isolated copy with the single-vendor guard weakened incorrectly proves the
  duplicate-vendor input. The unchanged strict oracle raises AssertionError.
  The exact archived helper remains untouched.
- Caller Product snapshots, archived bytes and case records remain unchanged;
  mutations of returned nested evidence cannot contaminate later calls, including
  reverse-order runs and independently proved versus unknown products.

No strict test was weakened, skipped, marked xfail or deleted. No repair
dependency is requested because no concrete defect was reproduced. The author
still owns implementation; integration owners retain actual product acceptance.

## Fresh-checkout replay and remaining gate

A fresh archive of committed `768bd69` replayed all 16 strict tests unchanged:
16 passed in 0.02s. The one-shot command extracted only these committed paths
with `git archive 768bd69`: `src/search/__init__.py`, `src/search/models.py`,
`tests/test_preflight_families.py`, and `docs/helper-preflight/families/`.
It used a temporary directory under this review folder, the existing absolute
`.venv/bin/python`, `PYTHONPATH=<fresh>/src`, and disabled pytest's cache.
It asserted that `search.models.__file__` came from the fresh tree before calling
`pytest.main(["-q", "-c", "/dev/null", "--rootdir=.", "--confcutdir=.",
"-p", "no:cacheprovider", "tests/test_preflight_families.py"])` there.
The archive contained neither `.git` nor `search.families`; no source Git object,
author checkout, current-main helper, installation or network was required.
Temporary extraction was removed on command exit. All three archived files
were also independently checked byte-for-byte against their original Git paths.

Canonical `bash scripts/check.sh`: not run and not verified. Lead #4316 directs
committed readiness and scheduling block; actual R1002 remains reserved for
T-1232 followed by T-1366. No full check, installation or publication is admitted.
Before eventual submission: obtain explicit actual-runner admission, fetch and
merge origin/main, follow the lead's process/resource preflight, run the mandatory
canonical check successfully, and report its exact head/result. Focused review
and fresh replay results do not replace that gate.
