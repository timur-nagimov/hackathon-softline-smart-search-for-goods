# Cache audit oracle controls

Task T-1201; synthetic offline regression audit, 2026-11-26.
Scope: SPEC F8 and AC-13 test evidence. These controls supply no genuine website
observations and do not close the T-1036 external evidence gap.

## Before control

The starting tree, `8803f7f`, already required collector exit status **2** and
unconditionally parsed stdout as JSON in
`test_a2_public_cli_rejects_missing_original_without_network`. The reported
conditional-stdout/nonzero oracle defect was absent from this tree.

Before editing, a one-shot `uv run --offline --no-sync python -c` loaded the
current test with `runpy.run_path`, patched `subprocess.run` to return
`CompletedProcess(..., returncode=1, stdout='', stderr='Traceback: unrelated startup crash')`,
and invoked that test against a temporary saved cache. It printed
`CURRENT ORACLE REJECTS CRASH: ('', 'Traceback: unrelated startup crash')` after
catching the expected assertion failure. This is an already-correct baseline,
not a newly repaired production or test defect.

## Permanent controls

The test-local `assert_cli_summary` retains exact status and unconditional JSON
parsing, and additionally checks the complete single-query summary. Permanent
negative controls require rejection of the unrelated startup crash, empty stdout
even with exit 2, malformed JSON, and an incomplete JSON object.

The real `scripts/capture_baseline.py` entry point runs in one-shot subprocesses
against temporary saved fixtures. A socket-connect guard fails any attempted
network connection. No server or live acquisition is involved.

| Cache case | CLI outcome | Evaluation outcome |
| --- | --- | --- |
| Missing saved original | Exit 2; available 0, missing 1; `unavailable_provenance` and precise missing-original diagnostic | Unavailable evidence |
| Valid mapped result | Exit 0; available 1, missing 0; `ok`, no diagnostics | Observed, Hit@1 1, empty rate 0 |
| Valid unmapped result | Exit 0; available 1, missing 0; `ok`, no diagnostics | Product-quality evaluation rejects unknown `product_key` |
| Valid explicit empty result | Exit 0; available 1, missing 0; `ok`, no diagnostics | Observed, Hit@1 0, empty rate 1 |

All four CLI controls compare every cache file's relative path and exact bytes
before and after execution. Existing malformed-source, identity, hash, explicit
empty and unknown-mapping tests remain intact.

## Verification

`uv run --offline --no-sync pytest tests/test_baseline_cache_integrity.py -q`:
**23 passed**. `uv run --offline --no-sync ruff check tests/test_baseline_cache_integrity.py`:
**all checks passed**.

After committing as `86b6026`, `git fetch origin main` and `git merge origin/main`
reported already up to date. On that unchanged tree, `bash scripts/check.sh`
exited **0**: ruff passed and **2,926 tests passed** in 313.92 seconds. One existing
Starlette/httpx deprecation warning was emitted. Only this verification paragraph
was added after the full check.
