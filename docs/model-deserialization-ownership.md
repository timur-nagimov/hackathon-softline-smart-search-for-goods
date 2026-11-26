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

Deserialization now allocates copies of nested containers. Product reconstruction
copies its non-variant fields once and reconstructs each variant with its own copy;
it avoids first copying the entire product/variant tree and then copying variants
again. This incurs allocation and traversal cost relative to retaining references.
No latency, memory benchmark or speed improvement is claimed.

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
