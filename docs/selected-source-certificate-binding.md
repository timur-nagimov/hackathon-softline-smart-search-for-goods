# Selected source compatibility certificates

`recommend(..., selected_sources={product_key: selected_sku})` accepts an optional
keyword-only source selection mapping. `/search` supplies selections from its assembled,
relevant rank cards. Standalone callers that want SKU-scoped certification must also pass
the actual source selection. Existing calls remain valid; missing selections suppress
certificate cards rather than choosing a source SKU on the caller's behalf.

The retained catalogue supplies all metadata. An unknown, cross-product, ambiguous or
non-string binding cannot certify a pair. The existing `_compatible` validator now receives
the bound source variant and the target actually chosen during card assembly. It requires
the explicit matrix SKU, version, platform, edition and architecture on both endpoints,
alongside valid sourced evidence and dates. It runs before constructing a compatibility
badge, so missing matrix keys safely suppress the card. No cheapest-source substitution,
second validator, new family-wide certificate policy or import cycle is introduced.

Task-template complements and functional alternatives keep their original caveats,
source/date and target-selected commercial fields. They do not become certificates.
Bindings and returned nested certificate evidence are isolated between calls.

## Verification

- Reproduction commit `d9d174a`: three new controls failed against the original runtime:
  two novel-name TestClient cases selected `src2` but received the `src1` certificate;
  an omitted binding certified a single-variant source without evidence of selection.
- `PYTHONHASHSEED=0 uv run --offline --no-sync pytest -q
  tests/test_selected_source_certificate_binding.py
  .agflow/run/tmp/T1246-unmodified/tests/test_selected_sku_compatibility_audit.py`:
  **82 passed** (59 new controls plus all 23 unchanged independent audit controls).
  The independent audit was extracted byte-for-byte from `0ef0612` into an ignored temporary
  root, with fixture/knowledge/source links to this checkout. Its test SHA-256 is
  `811f434bab2f9168b206e8285df69cfd66f20d4ebd7feff1d4d3fe1f3d68e7a7`;
  its replay SHA-256 is
  `acbfe884016b462c4909df67cf4e6fa8564fdd11bd6f89be86da6e4bfb2506f2`.
- New controls cover both source versions as non-vacuous positives, direct and actual API
  entry points, novel names, missing/wrong/cross-family/forged bindings, missing and
  contradictory endpoint scope, target selection changes, ambiguous SKU IDs, absent
  evidence keys, interleaved requests and deep caller mutations. Genuine Astra/Office
  controls preserve complete recommendation responses with and without an unknown binding.
- Four formally assigned existing test files only gain explicit selections in synthetic
  matrix positives and paired gate negatives. Every original assertion remains intact.

All example.org matrices are synthetic behavior controls, not vendor certifications.
The independent genuine ledger remains 12 unknown compatibility observations; no certificate
was invented or added to knowledge.

## Earlier author validation

Reviewed main `e34b264`, including the merged T-1292 gzip portability fix, was integrated
without conflicts in `6e8597e`. The merge did not change `api.py` or `recommend.py` from
the implementation in `66cbe07`. The fresh attempt used `bash scripts/install.sh` to install
the committed lock; no dependency manifest or lockfile changed.

- `PYTHONHASHSEED=0 bash scripts/check.sh` on the fixed integrated tree: ruff passed;
  **4,563 tests passed in 481.42 seconds** on Python 3.14.7. There was one existing
  Starlette/httpx deprecation warning.
- The focused command above was rerun after integration: **82 passed in 3.76 seconds**.
  This includes the exact original independent actual-source regression and its positive
  control. The original test (9,698 bytes), replay (9,263 bytes) and observations
  (128,069 bytes) were restored losslessly from lead-supplied `0ef0612` artifacts into
  ignored staging, with lengths and SHA-256 verified before execution. Test/replay hashes
  match those above; the original observations SHA-256 is
  `c94b0d149574c2eff294af6aaecc105f1e3e2944bfcac74b8c8dd0be0f2b72a1`.
  No independent audit file was edited or added to this task's tracked tree.
- `bash scripts/demo.sh --smoke`: HTTP 200 for the landing page, `/search` and `/suggest`;
  the command exited without starting a lasting server.
- Full owned diff reviewed against the contract; `git diff --check` passed. Changes stay
  within the nine assigned paths, with no additional shared wiring.

These are author verification results. T-1246 still needs its own post-merge audit run
and independent signoff after this change is reviewed and merged.

## Current integrated validation

Attempt A4 merged reviewed main `c69a82b` without conflicts in `0c67730` on
`nagimov-timur-x` (`/Users/nagimov-timur`, R-1001). The selected-source implementation
remains unchanged. The earlier submission was refused after its executor installation
failed and its full check timed out; the earlier passing author check above is historical.
The lead subsequently reported an actual current-main passing check and authorized
integration and focused verification. A full check still requires a serial runner slot.

The original independent `0ef0612` test, replay and observations were restored from Git
into ignored `data/t1253-validation/audit`, with the same independently supplied lengths
and SHA-256 values recorded above. Fixture, knowledge and source links point to this
checkout; the three restored audit artifacts are unchanged.

On `0c67730`, Python 3.15.0 and uv 0.13.8:

```sh
PYTHONHASHSEED=0 uv run --offline --no-sync pytest -q \
  tests/test_selected_source_certificate_binding.py \
  data/t1253-validation/audit/tests/test_selected_sku_compatibility_audit.py
```

All **82 tests passed in 7.74 seconds** (59 owned controls and 23 unchanged independent
controls), including the original actual-source regression and its exact-selection positive.
The existing Starlette/httpx deprecation warning remains. The complete owned diff was
reviewed against A1/A2 and the scoped shared-test amendment; `git diff --check` passed.

## Attempt A5 runner migration

Attempt A5 resumed at `c33c017` on
`10.211.59.139-vpn.dhcp.yndx.net` (`/Users/mikemoiseev`, R-1002).
`git fetch origin main` confirmed reviewed main remains `c69a82b`, already integrated;
`git merge origin/main` reported “Already up to date.” The complete nine-path task diff
was reviewed against A1/A2 and the shared-test amendment, and `git diff --check` passed.
There are no new runtime or test changes.

Migration invalidated the R-1001 full-check admission. Lead messages #3537/#3539
released that reservation and explicitly withheld R-1002 canonical admission while
T-1323's guarded isolated diagnostic and memory repair remain unverified. No dependency
installation, test suite or demo was run in A5. A version probe found uv 0.9.27 and
Python 3.14.7 and created an otherwise empty ignored `.venv`; runner configuration,
lockfile and check script were unchanged. The original independent audit Git object
`0ef0612` and ignored A4 validation artifacts are absent on this runner.

The A4 focused results above remain historical evidence from R-1001, not fresh A5
results. Completion still requires explicit admission for the actual runner, restoration
and hash verification of the original independent audit artifacts, and one retained
unfiltered `bash scripts/check.sh` on frozen current inputs. No fresh full-check result
is claimed, and the task remains blocked on runner admission.

## Attempt A6 runner gate

Attempt A6 resumed from clean `a16c82c` on the same R-1002 hostname,
`10.211.59.139-vpn.dhcp.yndx.net`, in
`/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1253-e2-a6`.
Lead message #3607 conditionally admits one canonical check only on R-1001
(`nagimov-timur-x`, `/Users/nagimov-timur`) after dependency and original-audit
verification. It explicitly directs R-1002 resumptions to preserve the handoff and
block without installing dependencies, running checks or repeating focused tests;
T-1323 retains the exclusive R-1002 guarded full-check admission.

The contract, branch history and existing evidence were reviewed before changes.
No runtime, test, dependency, source-data or frozen-evaluation changes were made.
No installation, tests or demo were started; earlier passing results remain historical.
Completion still requires an eligible actual runner and serial admission, followed by
current-main integration, original-audit restoration and hash verification, frozen-input
validation and one retained unfiltered canonical check.
