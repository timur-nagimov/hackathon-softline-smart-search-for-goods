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
