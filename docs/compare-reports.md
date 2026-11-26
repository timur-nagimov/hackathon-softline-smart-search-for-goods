# Comparing measured evaluation reports

Run from the checkout with the existing uv environment:

```sh
uv run --offline --no-sync python -m search.compare_reports BEFORE.json AFTER.json --output comparison.md
```

The command reads both files once, records their SHA256 hashes, and writes Markdown.
Exit 0 means comparable provenance; exit 1 writes rejection reasons without quality
deltas; argument/read errors exit 2. Output cannot overwrite either input, including
through a symlink or hardlink. It never runs evaluation, fetches observations, changes
labels, or regenerates published reports. The output directory must already exist.

Python callers use `compare_reports(before, after) -> dict` on parsed evaluator JSON
objects and `render_comparison(result) -> str`. The result uses `schema_version: 1`;
`status` is `comparable` or `incomparable`. Rejections have `reasons` and empty
`datasets`. Compatible results contain `datasets[dataset][split].systems[system][metric]`
with before/after values, signed delta, denominators, coverage and observation status.
Returned containers are independent of the input dictionaries.

Serialized `quality_sha256` must match the evaluator's canonical quality serialization
(sorted keys, UTF-8, `ensure_ascii=False`, `allow_nan=False`). This checks integrity;
it does not authenticate who produced a report. Synthetic controls can recompute a
valid digest and are still synthetic. Unknown schema versions are rejected.

Compatibility requires identical catalog source/counts/scope and `products.json`
artifact, frozen CSV/manifest hashes, dataset population/split counts/freeze/metric
contract, evaluated splits, actual query IDs/text/labels, metric definitions, metric
implementation hash, and label-audit artifact when supplied. Per-query observations
must agree with aggregate metric values and denominators. Observation flags must be
booleans and match whether case results are present: null means unavailable, while
an empty list is an observed empty response. Unobserved records must have null for
every metric; even digest-valid zero scores on those records reject the report.
Paths may move between
checkouts. Rank, understanding, knowledge and index implementation hashes may change:
all supplied artifact hashes remain visible so reviewers can inspect those changes.

Deltas are **after minus before**, without clipping negative values. A negative empty
rate delta means fewer empty results; a positive four-card delta means more complete
displays. Dev, v1 test, and challenge remain separate. The headline always refers to
v1/test; it is unavailable if that split is absent. Challenge never substitutes for it.
These comparisons establish no website superiority. Missing observations remain
`unavailable` with null values/deltas and zero denominators. Different observed query
subsets suppress that metric's delta even if their denominator counts happen to match.
No threshold success or statistical significance is inferred from a delta.

Latency is shown as two separate recorded samples, including environment, date,
workload, warmup policy, sample count, raw samples and p95 when supplied. No latency
delta or causal speedup claim is made. Latency lies outside the quality digest, so
its integrity is not verified by that digest. Catalog product-level scores do not
certify selected-SKU version, purchase term or capacity compliance.

## Recorded genuine self-comparison

Observed on 2026-11-26, using the committed report; its latency sample is dated
2026-11-26T14:38:09.426511+00:00. This is a comparison of existing evidence, not a new
measurement of the current implementation.

```sh
mkdir -p .review
uv run --offline --no-sync python -m search.compare_reports reports/metrics.json reports/metrics.json --output .review/self-comparison.md
```

Exit status: 0 (`comparable`). Both input file hashes:
`e23c5151820f734f1ddabff1423f3afe49d93cdd425827ab8c06284889c470b1`.
Both verified quality hashes:
`efb6c4c59ccd6440efb9aaa9da73520acbd093da1e8d627adfc1a185fbab4ed8`.
The file hash remained unchanged after the command.

| Dataset/split | Queries before/after | Engine Hit/Recall/MRR n | Engine nDCG n | Engine intent/empty/four-card n | All engine deltas |
|---|---:|---:|---:|---:|---:|
| v1/dev | 466 / 466 | 460 / 460 | 457 / 457 | 466 / 466 | +0.000000 |
| v1/test (headline) | 169 / 169 | 167 / 167 | 167 / 167 | 169 / 169 | +0.000000 |
| challenge/test (supplemental) | 70 / 70 | 62 / 62 | 62 / 62 | 70 / 70 | +0.000000 |

Website observations are unavailable in all three cohorts: every metric has
denominator 0 before/after and null delta. Available naive metrics also have zero
deltas; unavailable naive intent remains unavailable. The generated Markdown lists
the original implementation and query provenance hashes for both sides.

## Explicitly synthetic controls

`tests/test_compare_reports.py` creates synthetic mutations of the serialized report
in memory, recomputes the quality digest, and leaves the genuine file untouched.
These are behavior controls, not evidence of a measured quality improvement.

| Synthetic control | Result |
|---|---|
| All available v1/test per-query metrics 0.50 → 0.75, aggregates derived again | Every v1/test delta +0.250000; dev/challenge unchanged |
| All available v1/test per-query metrics 0.50 → 0.25, challenge → 1.00 | Every v1/test delta -0.250000; positive challenge remains separate |
| After intent observations all null, aggregate null, denominator/coverage 0 | Intent unavailable; delta null; no fabricated zero score |
| Same denominator but different observed intent query IDs | Delta null, status `different observations` |
| Changed CSV/manifest, population/split, query/text/label, catalog source/products, metric contract/implementation | Incomparable, no headline deltas despite recomputed digest |
| Modified aggregate without updating digest | Rejected: serialized quality digest mismatch |
| Modified aggregate with recomputed digest but contradictory per-query scores | Rejected: inconsistent metric evidence |
| Review reproduction: all seven website metrics set to 0, denominators/coverage filled, but observed flags false and case results null; digest recomputed | CLI exits 1, incomparable, no quality deltas or metric table |
| Each individual metric filled on an unobserved record, in before/after/both reports | Rejected: unobserved record supplies metrics |
| Observation flag changed to true while case results remain null | Rejected: contradictory observation evidence |
| Synthetic observed empty website response with results `[]` | Zero relevance score remains measured with denominator 1; absent before observation keeps delta unavailable |
| Different latency machine/workload/count | Quality remains comparable; separate samples and no causal speedup claim |
| Challenge-only self-comparison | Supplemental deltas available; v1/test headline unavailable |

Run the controls and the genuine one-shot CLI test:

```sh
uv run --offline --no-sync pytest tests/test_compare_reports.py -q
bash scripts/check.sh
```

The genuine command and tests do not need the raw feed/index: they compare the
committed serialized measurements. Anyone producing new measurements must still
follow the independently verified durable data-copy procedure in `data-handoff.md`.
