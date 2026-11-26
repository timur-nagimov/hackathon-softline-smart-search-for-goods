# Serialization isolation audit — 2026-11-26

Observed production revision: `b999d8d2ad4c9fec87e38d81c565ca14fb4d8adf`.
Audit tests committed as `dde7aadea3a278e64643ea9832d7264fb11988cc`.
Runner: `nagimov-timur-x` (R1001), checkout
`/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1340-e2-a1`.
Only the dedicated test and this report are changed. No original catalogue,
evaluation, knowledge, historical artifact or production bytes were edited.

## Inputs and independently derived expectations

All inputs are explicitly synthetic, hand-built in
`tests/test_independent_serialization_isolation.py`; no feed is loaded.
Synthetic Larch has two available version 8.6 SKUs priced at exactly 43.875
(oldprice 87.75) and one available version 8.5 SKU priced at 0.125.
The matching SKUs tie on constraints, availability and price. Synthetic Sedge
is an unrelated second family with unknown price. These inputs differ from the
existing genuine-feed model audit and Synthetic Nimbus price audit.

The expected version constraint for `Synthetic Larch 8.6` is `8.6`.
Either matching SKU may win a tie; no lexical direction or complete response
variant order is asserted. The selected identity must remain stable across all
six variant permutations and both family orders. The conflicting cheap SKU
must not replace it. Selected price and URL must come from that same SKU.
Repeated `Audit tag` params retain `first` then `second`, including the `µ`
unit and null unit. Percent-escape casing, repeated query keys and URL fragment
are retained literally. Prices are binary-exact fractions, so equality needs
no rounding tolerance.

The deep snapshot promise in `docs/architecture.md` supplies the oracle for
`to_dict()`: editing nested returned data must leave the source unchanged.
JSON roundtrip must restore Variant objects, exact field values and independence
from the original catalogue. The stricter reconstruction-input ownership oracle
was derived from task A1's “independent object ownership”; architecture explicitly
documents mutable dataclasses and independent default factories, but does not
explicitly require `from_dict()` to deep-copy caller-supplied nested collections.
Consequently the failures below are not a retroactive SPEC production defect.
Lead decision #3272 confirms task A1 requires the stronger ownership boundary:
formal dependency T-1346 owns the model repair and contract clarification.
All five strict regressions remain unchanged; resume only after its reviewed merge.

## Actual public invocations and results

At the observed production revision, with the new test file present:

```text
uv run --offline --no-sync pytest -q tests/test_independent_serialization_isolation.py
5 failed, 7 passed in 3.41s; exit 1

uv run --offline --no-sync ruff check tests/test_independent_serialization_isolation.py
All checks passed!; exit 0
```

Passing: `Product.to_dict()`, JSON encode/decode and `Product.from_dict()`
preserve source values and original-catalogue ownership; all six permutation
cases pass public `search.rank.search()`. Search result edits to category IDs,
duplicate parameter dictionaries and nested variant raw fields leave caller
products and a fresh response unchanged. Each case also reverses family order.
No public search-response isolation defect was observed.

Failing: four parametrized Product reconstruction checks (`category_ids`,
`category_path`, `raw_fields`, variant `params`) and one Variant reconstruction
raw-fields check. Reconstructing twice from one mapping creates new dataclass
instances but retains nested input references. The first input-preservation
assertion fails; the subsequent sibling assertion is not reached. This does
not invalidate independence from the original product's deep `to_dict()` snapshot.

Minimal public reproduction, using only valid JSON fields:

```python
from search.models import Variant

payload = {
    "sku": "x", "name": "Synthetic", "url": "https://example.invalid/x",
    "raw_fields": {"a": [1]},
}
restored = Variant.from_dict(payload)
restored.raw_fields["a"].append(2)
assert payload["raw_fields"]["a"] == [1]  # actual: [1, 2]
```

Expected `[1]` is conditional on input-independent reconstruction being required.
No claim is made that the documented deep-snapshot promise alone establishes it.
No production repair, xfail, skip or weakened assertion was introduced.

## Completion limits

A1 is partial: source roundtrip and public response isolation pass; stronger
input/sibling ownership checks await separately owned repair T-1346.
A2 is evidenced by the pinned revision, reproducible inputs and
honest results above. A full canonical check has not been run: explicit lead
admission is required by runner scheduling rules, and focused failures remain.
No full-feed measurement or broader product-quality conclusion is claimed.

Handoff: integrate reviewed T-1346 via origin/main, rerun this unchanged test
file and record the new revision separately from the historical observation.
Report actual hostname/cwd and obtain a new serial runner admission before
`bash scripts/check.sh`. Read the complete final diff, commit report updates,
and submit only after the canonical check passes. The two initial audit commits
are `dde7aad` (tests) and `7342ed8` (report); this later report-only attribution
does not change the production or test bytes used by the focused run.
