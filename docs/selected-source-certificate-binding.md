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

## Attempt A7 author validation recovery

The updated contract and messages #5059/#5060 superseded the earlier host restriction.
On R-1002 (`10.211.59.139-vpn.dhcp.yndx.net`), in
`/Users/mikemoiseev/.agflow/work/hackathon-softline-smart-49043f6c86/T-1253-e2-a7`,
reviewed main `b48db3049e34558dcd76aeeca7901a9d6ebcee9e` merged normally without
conflicts into `00560b222d78350eb6bd58d20e5069692aa3838c`. No source or tests were edited.
The whole nine-path task diff, AGENTS, SPEC, models and architecture were reviewed.
Existing Python 3.14.7 dependencies imported successfully; no installation was needed.
Pytest was 9.2.0 and Ruff 0.17.6. The earlier 82 focused passes, smoke responses and
4,563-test author check remain historical; no focused or smoke check was repeated.

The exact original audit test, replay and observations were restored from lead messages
#2873/#2889/#2890–#2892 into ignored `data/selected-source-binding-check/audit/`.
Their lengths and all three expected SHA-256 values above matched before and after the run.
They were preserved unchanged and were not re-executed. The R-1002 guard was extracted
unchanged from the T-1427 report appendix: 4,842 bytes, SHA-256
`2485ada3ab865a9f6803cf28e75bb925b8b1cfe1b90ed6ecc906fd07fad80ded`.
Fresh ALL-host numeric process preflight at `2026-11-27T05:51:53.056626Z` found no
heavy job; PID-deduplicated runner-root 27403 memory was 926,515,200 bytes.
The guard's immediate preflight found no heavy job and 1,008,156,672 bytes.

One plain, unfiltered `bash scripts/check.sh` ran on frozen `00560b2` from
`05:52:09.725735Z` to `06:02:33.602594Z` on 2026-11-27. **Ruff passed and all
5,328 tests passed in 610.46 seconds**, with the existing Starlette/httpx warning.
The guard exited 0, with no guard stop, after 623.875447 seconds. All 1,636 tracked
file hashes and HEAD remained equal; independent post-run verification also confirmed
the original audit and all owned-file pins remained equal.

Polling was configured at 0.5 seconds, with 1,134 samples. Observed peak job RSS was
4,741,513,216 bytes and runner-union RSS 6,744,768,512 bytes, below 7e9/8e9 limits.
Actual gaps: minimum 0.537354, median 0.547692, p95 0.552771, p99 0.568524 seconds.
One gap exceeded one second: **3.715246 seconds**, between `06:00:02.334854Z` and
`06:00:06.050128Z`. These are sampled observations, not continuous memory bounds.
Independent ALL-host numeric process verification at `06:03:16.846937Z` examined
752 rows and found none of the 175 observed job PIDs, their descendants, job PGID
60378, or guard PID/PGID 60374 remaining.

Complete logs, manifests, numeric preflights and cleanup proof remain under ignored
`data/selected-source-binding-check/`; canonical artifacts are in `canonical-a7/`.

| Artifact | SHA-256 |
| --- | --- |
| check.log (16,959 bytes) | `7084a77799aee73b89606ee0ab6285d984f05c32f9801523c39356d88d3ca660` |
| memory.jsonl | `2bde1d86b2c1a158b4e415eb8a1751dbfb9e279d2c649d5682237a96536bd0e9` |
| frozen-before.json = frozen-after.json | `8d3cd5075258ec2741816f768d54954c494b1e4f5ad98a171735a0af4e363ab8` |
| independent-cleanup.json | `21fb45b13b348feb133c1b38c451f012c433efc13ed592c865d4ccc24c0a9851` |
| src/search/api.py | `e0341d81fd9b863a2ca8f8ca9c4410861618df31c6f94eddd9ca8d28fa551bdc` |
| src/search/recommend.py | `08dd54d8f7c06d31c0ecad2b2b6caf025d254165d89465d23ef6e2e7afd49eb4` |
| tests/test_selected_source_certificate_binding.py | `246c88591aa0996c21f0131cdc79e656c691e9d44fefcfe648001135c13b727a` |

Evidence A1: the full check includes the 59 selected-source controls, including actual
API src1/src2 selection, non-vacuous exact-source positives and both-endpoint scope negatives.
Evidence A2: it also includes missing/evidence/ambiguous/mutation controls, genuine
commercial-evidence controls and the unchanged assertions in the four scoped recommendation
test files. The earlier byte-identical independent 23-control result remains historical.

This completes the admitted author check, not final integrated acceptance. The phase now
owns only this evidence document and ignored check data; the source/test changes retain
their earlier authorization. Publication stays blocked: required reviewed prerequisite
integrations (T-1204/1252/1292/1367/1338/1398), actual other-vendor runtime-verified task
review, actual Claude T-1429/account review, restored original path ownership after T-1233,
and new native placement/admission remain final gates. No submission, push or native/main
validation was triggered.

## Attempt A8 bounded API assembly

The current contract supersedes A7's documentation-only ownership for a bounded
API assembly phase. Base `56e2cb86ffe823834a521924b12c61716f08b3e0` was clean.
Actual runtime is Codex/OpenAI on R-1002, hostname
`10.211.59.139-vpn.dhcp.yndx.net`; this provides no actual-Claude review evidence.
Only `src/search/api.py`, the new `tests/test_api_phase_integration.py`, this
document and ignored task evidence were changed. No main merge, installation,
full check, full-feed measurement, independent review or publication occurred.

The API changes were read from these exact independent checkpoint snapshots and
assembled as feature hunks, preserving the historical `selected_sources` wiring:

| Feature | Exact source commit |
| --- | --- |
| Current-catalogue site identities | `fa918b2803d22de9361166253de5edb5cbaf7946` |
| Actual smart-search events | `b2e920d0d6de70f716a1654b4f08fdec2d39405d` |
| Catalogue-resolved exclusions | `474c74980a3a87f8cfdbf7013475bda7eaad1da5` |
| Pinned catalogue scope | `170949d1d9d3bced35bac23b2451efc6846b02a2` |
| Optional synthetic context | `a860f9448bdd94c19d6c4b6d97475ca6ae00bfd2` |
| Present-FTS startup validation | `4b27609de8f0d94fe819dc78da138aac505fb373` |

`create_app` accepts the completed checkpoints' `event_log`, `event_source` and
`context_profiles_path` arguments. `/search?context=<id>` applies the existing
context helper once to the completed response. Exclusions filter engine cards
before selecting recommendation sources and filter the generated recommendations
again before context. Actual selected source SKU bindings remain request-local.
Logging receives the same final response that is returned, including the synthetic
context notice. Site mode and rejected profile requests do not record smart events.
Site identities use the app's copied catalogue. Present FTS is probed read-only at
startup; intentionally absent FTS still supports JSON retrieval. Source scope uses
the same resolved generation as products and FTS, preserving `catalog.fixture`.

Two prerequisite helpers are absent from this tracked base. Their exact original
blobs were staged read-only under the owned ignored directory, without editing
neighbour tracked paths:

| Helper | Bytes | SHA-256 |
| --- | --- | --- |
| `fa918b2:src/search/baseline.py` | 9304 | `a7b7eba2e2a6e492b8bdad4a21bca9b7bbb7fcbc696b6a91943863d02f5e7a0c` |
| `170949d:src/search/catalogue_scope.py` | 4828 | `f363e2dd73d68ad7545f0c1c6d3dcaee3dba9b179bc8007e23410f4c916698db` |

One new dedicated subset ran in one existing Python process:

```sh
.venv/bin/python -c 'import pathlib,search,pytest; search.__path__.insert(0,str(pathlib.Path("data/selected-source-binding-check/assembly-a8/overlay/search").resolve())); raise SystemExit(pytest.main(["-q","tests/test_api_phase_integration.py"]))'
```

Result: **4 passed in 3.69 seconds**, exit 0, one existing Starlette warning.
The spies in the combined test wrap and call the real context/event builders;
ranking, recommendations, event appends and HTTP handling execute normally.
The file-backed scope control builds the genuine fixture through `build_index`,
uses actual FTS and JSON-only lifespans, moves the public generation pointer,
and checks corrupt present SQLite rejection without modifying its bytes.

Evidence A1: the combined interleaving control selects src1/version1 and emits
its exact target certificate, selects src2/version2 and suppresses it, then
returns to src1 without profile leakage. A cheaper target outside the matrix
suppresses certification under both synthetic profiles. Manual target selection
returns no certificate or previous sibling's discount.

Evidence A2: explicit Microsoft exclusion removes both fallback cards and generated
complements before context; four allowed families remain. The logged response equals
the returned completed payload, with actual query/count/order/context and one event
per successful smart search. An ambiguous current site title ignores the stale
stored mapping while preserving observed name/URL/source/date. Caller catalogue and
returned evidence mutation do not contaminate subsequent requests. Pinned scope,
source SHA, selected commercial evidence and JSON-only support hold together.

Owned Ruff and `git diff --check` pass. All 1,634 inherited tracked inputs outside
the owned API/document are byte-identical before and after; both overlay hashes
also remain equal. Original recommend SHA remains
`08dd54d8f7c06d31c0ecad2b2b6caf025d254165d89465d23ef6e2e7afd49eb4`,
and the historical binding-test SHA remains
`246c88591aa0996c21f0131cdc79e656c691e9d44fefcfe648001135c13b727a`.
Assembly API SHA is `ef37c737408b887e3c9a7c9c7f8113ad9a44837678d52110a69d82de50c4842a`;
new test SHA is `67f734f3f8fd30b4f916a7559bcc17b365a6388d4b3e96b6fd0652df4c67c764`.
Manifests and the retained console-result summary are under ignored
`data/selected-source-binding-check/assembly-a8/`.

This is branch assembly proof with exact overlays, not merged prerequisite or
final acceptance proof. Without prerequisite helper integration, this tracked
branch cannot import the assembled API on its own. Original independent audit
object `0ef0612` and A7's ignored audit directory are absent in this attempt;
its historical byte-verified result is preserved above and was not repeated.
Restore its exact pinned custody before the later required independent rerun.
All final reviewed prerequisite integrations/signoffs, T-1367 privacy handling,
T-1338 architecture refresh, original strict oracles, current-main public API/FTS/SKU
checks, 466-query DEV if required, canonical check, actual other-vendor review,
actual Claude T-1429/account review, original ownership restoration and new native
placement/admission remain gates. The current contract requires handoff and block;
no submit or main/native trigger is authorized.

## Attempt A9 original audit custody and branch replay

On 2026-11-27, the bounded replay phase recovered the three original T-1246
files from historical messages #2873, #2889 and #2890–#2892. Base/runtime was
exact clean `cc5f7700ebf83298f83540532be4a0f4a187f1e0`; this phase changes only
this document and owned ignored evidence. Actual executor was Codex/OpenAI,
Python 3.14.7 on R-1002, hostname `10.211.59.139-vpn.dhcp.yndx.net`.

Files were decoded losslessly into
`data/selected-source-binding-check/audit-a9/original/`, preserving the original
relative layout, and made read-only. Both scripts were read before execution.
The lead independently acknowledged all original and helper pins in #5276,
against its separate recovery of the historical payloads.

| Original file | Bytes | SHA-256 |
| --- | --- | --- |
| `tests/test_selected_sku_compatibility_audit.py` | 9698 | `811f434bab2f9168b206e8285df69cfd66f20d4ebd7feff1d4d3fe1f3d68e7a7` |
| `docs/audits/selected-sku-compatibility/replay.py` | 9263 | `acbfe884016b462c4909df67cf4e6fa8564fdd11bd6f89be86da6e4bfb2506f2` |
| `docs/audits/selected-sku-compatibility/observations.json` | 128069 | `c94b0d149574c2eff294af6aaecc105f1e3e2944bfcac74b8c8dd0be0f2b72a1` |

The exact original baseline and scope helper blobs listed in A8 were recovered
again into `audit-a9/overlay/search/`, hash-verified and made read-only. The
mirrored root resolves `tests/fixtures`, `knowledge` and `src` to the current
checkout's unchanged originals. Required saved-report input hashes matched:

| Input | SHA-256 |
| --- | --- |
| `tests/fixtures/feed_sample.xml` | `33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678` |
| `tests/fixtures/feed_provenance.json` | `c5c4e8cf36b2669fb99302ee0e4b603e889c206bd60f9edb9d290a99c2a4bfd5` |
| `knowledge/relations.yaml` | `470745eaa3bd94439ae566027aa0950e7a5b85cf423f587140c1c26828c715d3` |

One audit process ran, with existing offline dependencies, without changing the
oracle, assertions or saved observations. The driver command was:

```sh
.venv/bin/python data/selected-source-binding-check/audit-a9/run_audit.py
```

It launched exactly this Python code with `.venv/bin/python -B -c`, setting
`PYTHONHASHSEED=0` and `PYTHONDONTWRITEBYTECODE=1`:

```python
import inspect, json, pathlib, search, pytest
root = pathlib.Path("data/selected-source-binding-check/audit-a9").resolve()
search.__path__.insert(0, str(root / "overlay/search"))
import search.api, search.baseline, search.catalogue_scope, search.recommend
print(json.dumps({"runtime_modules": {m.__name__: inspect.getfile(m) for m in (search.api, search.baseline, search.catalogue_scope, search.recommend)}}), flush=True)
raise SystemExit(pytest.main(["-q", str(root / "original/tests/test_selected_sku_compatibility_audit.py")]))
```

Result: **23 passed, 2 warnings in 1.48 seconds**, exit 0. Process elapsed time
was 4.354 seconds; UTC interval was `2026-11-27T06:48:33.452478+00:00` through
`2026-11-27T06:48:38.244341+00:00` including final hash verification. Warnings
were pytest's already-imported anyio assertion-rewrite warning and the existing
Starlette/httpx deprecation warning. Runtime module paths confirmed the tracked
API/recommendation modules and the two exact helper overlays. No server remained.

Evidence A1: the unchanged original actual-API src2/version2 regression passes;
the src1/version1 positive matrix control remains non-vacuous and passes. Invalid
target platform/version, reversed endpoints and missing matrix controls pass.

Evidence A2: unchanged missing-observation and unsupported-scope oracle controls
pass. Genuine fixture observations retain truthful source/date/caveat and actual
selected endpoints; the saved ledger remains 12 unknown cases and does not
establish any genuine selected-SKU certification. The historical original focused
22-pass/1-fail and full 3475-pass/1-fail results remain historical evidence of the
defect. A8's four combined controls and the older 82/4563/5328 results were not
rerun or reclassified as current integrated acceptance.

All 1,641 frozen tracked and custody files have equal before/after hashes,
including runtime modules, all knowledge/fixtures, original audit bytes and helper
overlays. API/recommendation/binding-test SHA-256 remain the A8 values above.
Retained evidence is under ignored `data/selected-source-binding-check/audit-a9/`:

| Artifact | SHA-256 |
| --- | --- |
| `custody.json` | `b426c1d5db0e19b20036883c70a2f2bbe3b3516a2ea9e609ee3b0843bcdcbf64` |
| `frozen-before.json`, `frozen-after.json` (202226 bytes each) | `3b176c6d5039a848d286204dad618be5559a6fa2d2ba148cf15dd3cb1314a6c8` |
| `stdout.txt` (1637 bytes) | `394d8f162cb8d016c385a779d6d61d1d47f9b758cd066b09124a716be465d89b` |
| `result.json` (1288 bytes) | `49a2047b7edbb71ed4cee95b556c94a43063953c667d2ab29ac95f1a14f8c201` |
| `run_audit.py` (2351 bytes) | `1f3e1d59ebcb5e334dc35b2d59471608ca416efc714c78da7a3e04226beda567` |

`stderr.txt` is empty. This is author branch evidence with original independent
oracle bytes and diagnostic helper overlays. The helper prerequisites still need
reviewed integration before the tracked API imports independently. No source/test
edits, observation overwrite, installation, full suite, main merge, feed/DEV run,
submission or native publication occurred. Whole phase diff and whitespace were
reviewed. The contract requires handoff and block after this evidence commit.
Current-main unchanged strict/public API/FTS/SKU checks, 466-query DEV if required,
canonical check, all prerequisite integration/signoffs, actual other-vendor and
actual-Claude/account reviews, original ownership restoration and new native
placement/clearance remain external gates.
