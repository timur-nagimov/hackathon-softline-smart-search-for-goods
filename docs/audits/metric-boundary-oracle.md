# Retrieval metric boundary audit — T-1065

Audited on 2026-11-26 through the public `search.metrics.evaluate` entry point.
The new controls agree with the documented metric rules; **no new actionable
defect was found**. This is arithmetic and evidence-accounting validation, not
a catalogue quality measurement or an AC-9 pass claim.

## Existing coverage and selected additions

Read `tests/test_metrics.py` before selecting cases. It already tests each of
the following separately: first duplicate wins; removal of `relevant:false`
padding before quality cutoffs; unflagged baseline cards; explicit-key priority
over category; category membership/unknown category universe; unavailable versus
empty observations; no-answer rows; basic overlapping tags; intent coverage;
rank cutoffs and p95. Those individual cases were not added again.

| Missing combination | Added regression |
| --- | --- |
| Conflicting duplicate flags, unflagged cards, fallback-only acceptable identities, and misleading card categories in every input order | `test_a1_a2_all_duplicate_flag_permutations_with_conflicting_categories`, parameterized for explicit keys and category-only targets |
| Sparse category, intent and website evidence combined with duplicate phenomenon tags, unavailable-only groups and an untagged query | `test_a1_a2_sparse_evidence_cohort_has_independent_phenomenon_denominators` |

The first regression enumerates all 6! = 720 permutations in each target mode,
for **1,440 rankings**. Four displayed identities include two duplicate pairs.
Identity `c` is always fallback; identity `a` has contradictory flags on its two
occurrences. `b` is unflagged; `x` has contradictory flags but is never an
acceptable identity. Cards deliberately disagree with authoritative catalogue
categories. Explicit labels accept `{a,b}` even though the category accepts
`{b,c}`. Thus changing target mode exercises key priority, and changing input
order exercises first-occurrence authority before padding removal. Every
ordering checks all seven per-query and aggregate metrics plus cardinality and
quality target size. First positions are selected by index comparison; expected
DCG uses independently tabulated discounts rather than production helpers.

## Hand calculation for the sparse cohort

All nine rows are synthetic. In q1, raw cards are
`a(false), a(true), x(unflagged), b(true)`. Explicit acceptable keys are `a|b`
and the category is C; x belongs to C but is excluded by the explicit keys.
After first-occurrence deduplication and padding removal, strict ranks are
`x,b`. Therefore Hit@1=0, Recall@4=1, MRR=1/2 and
`nDCG@10 = (1/log2(3)) / (1 + 1/log2(3)) = 0.38685280723454163`.
There are three displayed products, four raw cards and one duplicate.

The remaining rows deliberately mix distinct kinds of unavailable evidence:

| Row | Observation and quality evidence | Intent evidence |
| --- | --- | --- |
| q2 | Padding, known nonmember, category hit at strict rank 2; category universe unknown, so nDCG unavailable | Missing prediction |
| q3 | Observed card with unknown category membership; all quality unavailable | Incorrect prediction |
| q4 | No-answer row with four distinct fallback cards; all quality unavailable | Correct unknown intent |
| q5 | Explicit `None` observation | Unavailable |
| q6 | Absent observation, no-answer row | Unavailable |
| q7 | Observed empty results, explicit acceptable key; quality zero | Missing prediction |
| q8 | Acceptable key at rank 1; no phenomenon tag | Missing expected intent |
| q9 | Answerable but missing relevance target; quality unavailable | Correct vendor intent |

| Aggregate metric | Hand-calculated value | Denominator / eligible population |
| --- | --- | --- |
| Hit@1 | 1/4 | 4/7 |
| Recall@4 (binary success) | 3/4 | 4/7 |
| nDCG@10 | (1 + 0.38685280723454163)/3 | 3/7 |
| MRR | 1/2 | 4/7 |
| Empty rate | 1/7 | 7/9 |
| Four-card rate | 1/7 | 7/9 |
| Intent accuracy | 1/2 | 4/8 |

Observation coverage is 7/9. Every metric denominator, eligible coverage, mean
and population count is independently specified for all seven phenomenon
groups in the regression. `alias` appears twice on q1 but counts once. The
`unavailable_only` group has two rows and zero observed responses: all metric
values remain null with zero denominators. The `no_answer` group has zero
quality-eligible rows, so quality coverage is null. The `category` group has
three answerable observed rows but no nDCG evidence, so nDCG coverage is zero.
The untagged q8 contributes to the aggregate without creating a tag group.

## Provenance, exclusions and defect deduplication

Only `tests/test_metric_boundary_oracle.py` and this note are owned/changed.
Every new identity, category and ranking is explicitly synthetic. No genuine
catalogue fixture, full source, full index or website result is used to estimate
quality. Existing genuine acquisition evidence is
`tests/fixtures/baseline/server-denied.json`: status `unavailable_robots`, with
no search response; the acquisition audit confirms no imported snapshots.
It is unavailable evidence, not a zero-quality website result. The pure metric
API accepts normalized responses/None, not raw acquisition status records; q5
and q6 exercise its caller-facing unavailable contract. This audit does not
claim to test the baseline adapter's normalization.

Read the agflow metric findings and prior QA notes before assessing defects.
T-1038 owns the metric definitions; the fallback contamination already reported
by QA and fixed in merged T-1047 is covered by existing tests. It is not a new
finding here. No product fixes, new defect reports, frozen v1/challenge edits,
held-out evaluations, rank tuning or synthetic published quality reports were
performed. No wiring or interface changes are required.

## Reproduction and validation

Run the result-based controls through the real public metric entry point:

```sh
uv run --offline --no-sync pytest -q tests/test_metric_boundary_oracle.py
```

Result: **3 passed**, comprising both permutation target modes and the sparse
cohort. A separate public-entry one-shot also verified the q1 calculation with
an additional unavailable observation:

```sh
uv run --offline --no-sync python -c '
from search.metrics import evaluate
rows = [dict(query_id=q, answerable=True, expected_product_keys="a|b", expected_category="C", phenomenon="alias|typo|alias", intent="product") for q in ("observed", "missing")]
ranking = {"understanding": {"intent": "vendor"}, "results": [{"product_key": "a", "relevant": False}, {"product_key": "a", "relevant": True}, {"product_key": "x", "category_ids": ["C"]}, {"product_key": "b"}]}
r = evaluate(rows, {"observed": ranking, "missing": None})
p = r["per_query"]["observed"]
assert (p["result_count"], p["raw_result_count"], p["duplicate_count"]) == (3, 4, 1)
assert (p["hit_at_1"], p["recall_at_4"], p["mrr"]) == (0, 1, .5)
assert abs(p["ndcg_at_10"] - .38685280723454163) < 1e-14
assert r["aggregate"]["coverage"] == .5
assert r["aggregate"]["denominators"]["mrr"] == 1
assert r["per_query"]["missing"]["mrr"] is None
print("synthetic control passed; unavailable observation excluded")
'
```

The one-shot exits; no server or network acquisition is started.

Final repository validation: initially `origin/main` was up to date at
`0cb6dac`; ruff and 642 tests passed. Fetched and merged the subsequent main
`ac6b588`, then reran `bash scripts/check.sh`: ruff passed and **645 tests passed**
in 14.78 seconds. Read the entire owned diff against the task contract;
`git diff --check` passed. A1 is covered by the independent fractions and
unavailable-evidence assertions; A2 is covered by the coverage inventory, novel
controls, provenance limits and reproducible public-entry command above.
