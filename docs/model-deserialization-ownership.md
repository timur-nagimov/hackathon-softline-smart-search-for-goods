# Model deserialization ownership

`Category.from_dict`, `Variant.from_dict`, `Product.from_dict` and
`QueryUnderstanding.from_dict` establish an independent ownership boundary for JSON
containers. Nested dictionaries and lists belong to the reconstructed instance;
editing them cannot change the input mapping or another reconstruction from that
mapping. Editing the input after reconstruction cannot change the instance either.
Product reconstruction also restores independent `Variant` instances. Original
parameter order, repeated parameter names, category order, values, prices and URLs
are preserved. Optional defaults, price validation and rejection of unknown
top-level fields retain their existing behavior.

This is an explicit strengthening of the deserialization contract. Earlier mutable
dataclasses did not promise isolation from input containers. It does not establish
a historical product defect or an immutability guarantee.

Direct dataclass constructors such as `Variant(..., params=params)` retain the
supplied container reference. Callers choosing that interface remain responsible
for ownership. Default factories still give separate instances separate empty
containers. All model instances remain mutable; assigning a container after
construction can create shared references. Mutations do not recompute product
aggregates such as `min_price` or `available`.

`to_dict()` continues to return a deep snapshot through `dataclasses.asdict`.
Editing nested snapshot containers cannot edit the model, and subsequent model
edits cannot change an earlier snapshot. Extension fields must contain JSON values;
this boundary adds no new type coercion or general schema validation.

Public deserialization allocates copies of nested containers. Product reconstruction
copies its non-variant fields once and reconstructs each variant with its own copy;
it avoids first copying the entire product/variant tree and then copying variants
again. This incurs allocation and traversal cost relative to retaining references.

## Trusted no-copy path for `load_products` (T-1563)

Review #6118 measured that the copy tripled full-catalogue loading (12,538 products
/ 136,040 SKUs: 9.48 s instead of 2.97 s, peak RSS growth 1360 MiB instead of
927 MiB), a cost paid by server startup and every eval, bench, analytics and export
CLI. `search.build.load_products` alone owns the rows it has just decoded: nothing
else references them and they are discarded after loading. It therefore constructs
products through private `Product._from_owned_dict` and `Variant._from_owned_dict`.
These run the same constructors, so validation, defaults, unknown-field rejection
and error order (variant errors before product errors) stay identical; the only
difference is that instances adopt the row's nested containers instead of copying
them. No other caller may use them; every public caller keeps `from_dict` and its
isolation guarantee. Freshly decoded JSON never shares a container between two
places, so loaded products still share no containers with each other.

Removing the copy alone was not enough on Python 3.15.0: the guarded monetary
decoder `_loads_products` walks the whole decoded tree a second time to restore
deferred float tokens. `load_products` now first decodes with a float hook. When
every float token is already the shortest `repr` of its float — `build_index`
writes every float that way — the guard can neither reject nor change any value,
so those rows are used directly. Any other float token (for example `1.50`, `1e3`
or a lossy monetary value) makes `load_products` decode again through the unchanged
`_loads_products`, so its acceptance, values and error messages are exactly as
before. Malformed JSON raises the same `JSONDecodeError` either way.

The edge-case, parity and spy tests are in `tests/test_fast_catalogue_load.py`.
Its catalogue-scale test streams a synthetic export with exactly 12,538 products
and 136,040 SKUs, each SKU with three parameters and nested raw attribute/field
containers. That export is about 100 MB. Real catalogue strings are longer; the
values here are ASCII so the decoded payload string uses one byte per character.
Both loaders are first warmed on a 200-product export, so imports and first calls
are not timed. The test then times `load_products` and the former public path in
process CPU time, compares every product field by exact type and `repr` hash, and
holds only one catalogue in memory at a time. It requires at least a 2× speed-up.
Per standing rule #6185, only that timing is retried, with at most three attempts
in all; equality is checked once. Further tests check
type-strict field equality on edge-case rows and on a `build_index` export of the
feed fixture, isolation of each loaded product, adoption by the private constructor
versus isolation by public `from_dict`, and identical errors for 30 invalid exports.

One-shot measurement on 2026-11-27, Python 3.15.0, R1001 (`nagimov-timur-x`; load
average about 75, so wall time is mostly queueing). Each load ran in a fresh process
over the same synthetic export (99,844,940 bytes, SHA-256
`406fd0cf39d52f731025df206a6fe3220f1ce40ba1b56f807c1d8b3b7d2badfc`), three runs each:

| Path | CPU seconds | Wall seconds | RSS growth |
| --- | --- | --- | --- |
| `load_products` (no copy, single-pass decode) | 1.43–1.68 | 3.08–4.40 | 638–662 MiB |
| no copy, guarded decoder kept | 2.76–2.82 | 5.88–6.95 | 580–684 MiB |
| public `from_dict` (previous `load_products`) | 5.14–5.20 | 10.23–11.42 | 750–816 MiB |

`load_products` is 3.1–3.6× faster in CPU time than the public path; dropping the
copy alone would give only 1.8–1.9×. These are synthetic figures. The full feed was
not available in this workspace, so the real catalogue was not re-measured here.

The synthetic tests in `tests/test_models_deserialization_ownership.py` exercise
input/sibling isolation, nested snapshots, ordered repeated parameters, validation
and unknown-field rejection. Independent T1340 audit tests remain unchanged and
provide additional ownership and SKU permutation controls.

## Focused verification, 2026-11-27

Runtime and test revision: `404bc573614e1f3168504978dc6a5f35467d44be`.
Runner: `nagimov-timur-x`, workspace prefix `/Users/nagimov-timur` (R1001).

- `.venv/bin/ruff check src/search/models.py tests/test_models_deserialization_ownership.py`:
  exit 0.
- `.venv/bin/pytest -q tests/test_models_deserialization_ownership.py tests/test_skeleton.py
  tests/test_model_boundary_audit.py`: 74 passed, exit 0 (4.89 seconds).
- Unchanged T1340 module from `dde7aad:tests/test_independent_serialization_isolation.py`,
  copied to `/tmp/t1346-oracle-iolxfh13/test_independent_serialization_isolation.py`:
  `.venv/bin/python -m pytest -q <that path>`: 12 passed, exit 0 (0.14 seconds).
  This includes all five strict ownership regressions, six SKU permutation controls
  and the snapshot/JSON round-trip check. The module is 5,930 bytes with SHA-256
  `6c5ba51bbf12aff794b8716567ab9874fb7fe2da86fc6b61fe8b6c9c2430c3ab`.

`origin/main` at `b999d8d` was merged (already up to date). The full required
`bash scripts/check.sh` remains unverified, awaiting explicit lead admission to
the serial R1001 runner slot. These focused results do not replace that gate.
This verification note is a later documentation-only addition; runtime and test
bytes remain frozen at the tested revision above. After reviewed merge, the
T1338 architecture owner must incorporate the strengthened ownership contract.

## Resumed integration, 2026-11-27

Attempt T-1346-e2-a2 runs on `10.211.59.139-vpn.dhcp.yndx.net`, workspace prefix
`/Users/mikemoiseev` (R1002). Lead messages #3461/#3462 admit the full check only
on R1001 and explicitly prohibit starting it after migration to R1002. No full
check was started here.

Current main `c69a82bb36291627a11607fd590e5d3335612dc5` was merged cleanly as
`118a362d632d77e173519a4a3d44801e31f71897`. Runtime and task test bytes remain
unchanged from `404bc57`. The entire task diff was reviewed and
`git diff origin/main HEAD --check` passed. Attempts to repeat the focused ruff
and 74-test commands above both exited 127 because this migrated workspace has
neither `.venv/bin/ruff` nor `.venv/bin/pytest`. No new test pass is claimed.
The historical focused results above remain attributed to R1001; a required
canonical pass on an explicitly admitted runner with dependencies remains pending.

## Author canonical verification, 2026-11-27

Attempt T-1346-e2-a3 recovered the existing implementation without source or test
changes. Main `b48db3049e34558dcd76aeeca7901a9d6ebcee9e` merged cleanly as
`4c599bf024b92d7f66a5c156c97595e8c331bbbf`; the whole owned diff was reviewed.
ROOT #4839/#4844 admitted one author check on actual R1002,
`10.211.59.139-vpn.dhcp.yndx.net`, workspace prefix `/Users/mikemoiseev`.
The existing venv supplied Python 3.14.7; uv was 0.13.10. No dependency install,
focused repetition, independent-oracle replacement or full-feed evaluation ran.
Historical focused/independent greens and the failed a2 setup above remain
separate evidence. Initial sandbox heredoc and ps denials occurred before their
operations; approved reruns prepared evidence and read the physical host.

Frozen source/test pins, byte-identical to implementation `404bc57`:

| Path | Bytes | SHA-256 |
| --- | ---: | --- |
| `src/search/models.py` | 3129 | `2548cd5346d1e2f1c9e8f7b9c24e7e4c5551a36172f32d7afaf248b0f32ff0a7` |
| `tests/test_models_deserialization_ownership.py` | 6041 | `c5d097a8d67b6c01e9e7de81b50b1749c9646eb5e6670235e52d2575ed5b5a0b` |

The pre-run document was 4734 bytes, SHA-256
`142889d939f0645e23dd3d859654466bad88395ba77cbe758ad86ab1e7c1ec0f`.
The unmodified R1002 guard from the committed T1427 appendix was 4842 bytes,
SHA-256 `2485ada3ab865a9f6803cf28e75bb925b8b1cfe1b90ed6ecc906fd07fad80ded`,
with job/runner-union thresholds 7e9/8e9 bytes and configured polling 0.5 s.
Own complete numeric physical-host preflight at 04:22:03.136186Z found runner
root 27403, no heavy job and PID-deduplicated runner RSS 551632896 bytes.
The guard's fresh 04:22:21.715467Z preflight found no heavy job and 650346496
bytes. Guard PID/PGID was 35150; job PGID/bash 35154, uv 35160, pytest 35161.

**Unfiltered `bash scripts/check.sh` passed: Ruff and 5305 tests, exit 0**, with
one existing Starlette TestClient deprecation warning. Pytest took 592.46 s;
the guarded command took 605.531928 s, 04:22:21.715925Z–04:32:27.248734Z.
Guard exit was 0 and neither RSS threshold fired. All 1636 tracked hashes and
HEAD were equal before/after; model ownership tests ran through the real pytest
entry point. A1 and the own snapshot/validation/unknown-field portion of A2 are
covered by this full run; the unchanged T1340 oracle's 12 historical passes
above remain the independent A2 evidence, without a new oracle run here.

There were 1102 snapshots. Observed gap distribution (seconds): minimum
0.534757, median 0.545759, p95 0.550367, p99 0.591129, maximum **3.193103**.
Exactly one gap exceeded 1 s, elapsed 502.013023–505.206125 s. Sampled maxima
were job **5742084096 bytes** and runner union **6320914432 bytes**. These
samples do not establish continuous bounds or a resource improvement. The gap
was reported to the lead; no automatic retry followed the completed check.

Guard cleanup found no remaining job processes. An independent complete numeric
host snapshot at 04:32:30.599376Z also found all 180 observed job PIDs, their
descendants, job PGID 35154 and guard PID/PGID 35150 absent (`remaining: {}`).
Original evidence is retained under ignored `data/model-deserialization-check/`:

| Artifact (relative to that directory) | Bytes | SHA-256 |
| --- | ---: | --- |
| `canonical-a3/check.log` | 16959 | `77465189175869fdc63125bff2e83401e17f4105d2b1352501ca466251f4919a` |
| `canonical-a3/memory.jsonl` | 271643 | `e7f0825f87983ba7036c1012171b0d5f5b6f860178071f648104b04e5d6e20a0` |
| `canonical-a3/result.json` | 28729 | `5dc16ed42dd20b71fde6a706be45a990d5614c8b1149b38060afdde2527f4657` |
| `canonical-a3/cleanup.json` | 2094 | `93183606f745567135cc410db95c4e0f3dc04b1f8929cfe04efef7505101ef91` |
| `canonical-a3/preflight.json` | 1923 | `af9c24f55da80da5faccd9b9118e1d10c160ee924f48ca21176b6b8526e66560` |
| `canonical-a3/frozen-before.json`, `canonical-a3/frozen-after.json` | 204745 each | `350cef9a21dda0b8a03fb44981c131d1b65f9f8af6c5479da9f5c5a322e7be44` |
| `preflight-physical.json` | 209258 | `a036d28a9766463fb73d8b902709d7a57e2e35d63d84b2d6b2de071379fa07bd` |
| `cleanup-physical.json` | 212013 | `ac5818b0af6c5e1b698cb0f9571ddd4f024f3544da27f910e405e71a930e99b8` |
| `recovery-pins.json` | 713 | `5038812ceef71e2ae340ac3bb4742342c74f99539bdc1a632c5d3c82b10d7415` |

That attempt ended with a documentation-only evidence update and publication
blocked by external review and placement gates. The current task objective and
lead #5460 subsequently lifted those gates under standing rule #5424: merge
current main, run the project check once and submit. Shared architecture
documentation remains the architecture owner's responsibility.

## Submission integration, 2026-11-27

Attempt T-1346-e2-a4 merged main
`87e19d92a747e6aa1becf9f63acdfbb6e773a7b4` cleanly as
`61c9d8154efbae0eb75c7aeb5479441faf8dd6e9`. The entire task diff was reviewed;
only the model, its owned regression module and this note differ from main.
Model and regression bytes remain identical to `404bc57`. Locked dependencies
were installed successfully with `bash scripts/install.sh`, including the
pytest-xdist configuration now used by the project check. The runtime is
Python 3.14.7 on `10.211.59.139-vpn.dhcp.yndx.net`.

The original T1340 regression module exists at commit
`dde7aadea3a278e64643ea9832d7264fb11988cc`, blob
`7e7844cc079530010f9acf95114174f137c0b59f` (5,930 bytes, the SHA-256 recorded
above); lead #6064 identified it. It passed unchanged during review #6118:
12 passed on the T-1346 branch, while the same module gave 5 failed / 7 passed on
the main before T-1346. After T-1563 (no-copy `load_products`), the byte-identical
module, extracted with `git show` into a temporary directory, again gave
**12 passed** against T-1563 commit `5f10744`.

The single unfiltered `bash scripts/check.sh` completed successfully: Ruff passed
and **7033 tests passed, exit 0**, in 523.82 s, with three existing Starlette
TestClient deprecation warnings (one per worker). The run started at merge
`61c9d815`; documentation-only commit `31c3716` was made while it ran. Source,
tests and dependency configuration were unchanged throughout. This includes the
owned A1 input/sibling ownership and exact-value regressions and the owned A2
snapshot, validation and unknown-field regressions. No tests were changed,
deselected or skipped for this run. The log is retained at
`data/model-deserialization-check/current-a4/check.log` (13595 bytes, SHA-256
`f1abc6e3a2414e27c58d489d5f07a0f356726b0cd8a70761c164168655a7bd83`).
