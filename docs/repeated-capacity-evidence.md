# Repeated SKU capacity evidence (T-1249)

`search.rank._capacity(variant, key)` intersects independently stated capacity
evidence for users and devices. `_constraint_status` and `_select_variants` keep
their existing signatures and public response shape. Recommendations and context
can continue using that shared validator; this task adds no competing parser.

Two exact assertions, such as 5 and 50, cannot establish coverage for 20. Their
intersection is empty and conflicts with every requested count, including 5 and
50. A source value `5-50` or `от 5 до 50` explicitly establishes a range. A range
plus an exact assertion narrows the supported capacity to that exact count.
Repeated overlapping ranges intersect rather than union. Title and parameter
evidence both count; a description range cannot suppress an exact contradiction.

The S-1248 review found that a colon or dash before `от` hid a description
range. The corrected validator accepts punctuation separators in descriptions
and titles while leaving numeric bounds raw. An exact 19 plus
`Количество устройств: от 7 до 17` now conflicts, as does the equivalent user
evidence with an em dash. Without the exact parameter, the range supports 13.
Repeated punctuated ranges still intersect. Negative, leading-decimal and
fractional lower bounds remain unknown rather than becoming positive integers.
The 106 added review controls reproduced 74 failures and 32 passes before this
correction; all 221 capacity regression cases and 524 extended focused tests pass.

Raw parameter values retain range and decimal punctuation until parsing. Ordered
parameters and original units survive unchanged in the returned variants. Positive
integer counts, recognized count units, upper-bound fields, title counts and
description ranges remain supported. Missing, placeholder, zero, unsupported
units and malformed numeric fragments do not prove suitability. An unspecified
"unlimited" value remains unknown rather than manufacturing a numeric bound.
Version and term validation are unchanged.

The synthetic public-search regressions are in
`tests/test_repeated_capacity_evidence.py`. They include the contract's 5/50/20
case and independent 7/31/19 controls, both parameter orders, endpoints, users,
devices, unit attributes/suffixes, title contradictions, overlapping/disjoint
ranges and selection of a genuinely suitable SKU before a cheaper conflicting
one. Existing rank and term/version evidence tests are retained.

## Frozen DEV measurement

The complete before/after responses, their source/input manifests, official
`search.metrics.evaluate` results, and every changed response field are recorded
under [repeated-capacity-evidence/corrected/](repeated-capacity-evidence/corrected/). This is a
466-query frozen DEV comparison, not customer traffic. There is no held-out
tuning and no latency, profile, billing or market-currentness claim.

The complete comparison found **zero changed response fields across all 466
queries**, and zero changes to aggregate, per-query or per-phenomenon metrics.
This frozen population does not exercise the contradictory synthetic assertions;
the regression tests provide that negative-control evidence. The first 99 new
cases reproduced 32 failures and 67 passes on the original rank implementation.
The current expanded 221-case suite includes the punctuation review controls;
the 524-test focused command also covers existing rank, term, SKU identity and
version evidence.

| Metric | Before | After | Denominator |
| --- | ---: | ---: | ---: |
| Hit@1 | 0.958695652174 | 0.958695652174 | 460 |
| Recall@4 | 0.965217391304 | 0.965217391304 | 460 |
| nDCG@10 | 0.967153957470 | 0.967153957470 | 457 |
| MRR | 0.961542443064 | 0.961542443064 | 460 |
| Empty rate | 0 | 0 | 466 |
| Four-card rate | 1 | 1 | 466 |
| Intent accuracy | 0.924892703863 | 0.924892703863 | 466 |

All 466 responses are observed. Six no-answer queries have no relevance score;
nDCG has a further three unavailable denominators under the unchanged official
metric rules. The manifests preserve those coverage limits explicitly. Only
`source/rank.py` differs between the paired source manifests; all catalogue,
knowledge, evaluation, lock and tool-setting hashes remain identical.

The pair uses fresh source snapshots after merging main at `695929d`, with
baseline `rank.py` from `8727278` and corrected `rank.py` from `ee1a3cf`. All
other application source files match. The new manifests and complete bodies
live in the separate `corrected/` directory. S-1248's rejected-revision
evidence remains available in commit `610b52d` and ignored `s1248-*` files.

| Corrected evidence | SHA-256 |
| --- | --- |
| final rank.py | `3ec731b1cfaad79207f5762854b7a97f22ab63d2829ceff12f176ccfc30dfa1a` |
| before response archive | `02e9765e2925163e65cb22c9f31bcf651460b46cfd8da1e3312e88781af206ca` |
| after response archive | `e0431476707dc928800e891239dbf83d37e3a320329e3851d3d6c776544a4c24` |

Final validation after merging `695929d`: `bash scripts/check.sh` passed ruff
and **3,898 pytest tests**. The existing FastAPI/Starlette deprecation warning
is unrelated. The archive-only comparison also verifies all 466 complete bodies
without a catalogue and reproduces zero response and metric changes. The whole
task diff was reviewed and `git diff --check` passed; no shared wiring edit was
required.

The complete raw gzip pair totals **33,467,713 bytes**, below the task's explicit
50 MB evidence limit. `corrected/comparison.json` contains the two raw-file SHA-256 values;
`compare.py` verifies them, checks the complete frozen rows and compares every
response field. `corrected/changes.json.gz` is the deterministic, unabridged empty change
list. Original ignored raw files remain in `data/t1249/`.

No full feed/index files are committed. The original feed was downloaded using
`bash scripts/fetch_data.sh data/t1249/feed.xml`; its SHA-256 matches the
independently supplied original-feed hash. A local index was built once with
`PYTHONHASHSEED=0 uv run --offline --no-sync python -m search.build
data/t1249/feed.xml --output data/t1249/index`. It contains 12,538 products and
136,040 SKUs; its product JSON matches the independently supplied product hash.

| File | SHA-256 |
| --- | --- |
| feed.xml | `27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148` |
| products.json | `f59dc02ce25f843b2b735a3ab2ff0526926881ad0d3c98549cce9da64d21f4ab` |
| locally rebuilt search.sqlite3 | `68f6deaae6e917a30c1e9ddffeb55a0606e08544b29d4f10b3d57925c89b04c6` |
| locally rebuilt metadata.json | `9802bf329bbd46a135651d55b30c69b2efd4e511e309c9312bc480614e61c7ef` |

The local SQLite and metadata hashes differ from the older producer generation
(`7b1ba7d9b205f2eeb2eca3c8065a0a1a2aeb2ceb66bb7c05dfc4a7de2dcb2e74`
and `b40d49c937f07c22336ff9ad55ba286a04481d3dcbf35cbc61c8c75668c6b62a`).
The lead explicitly authorized a real local rebuild because that runner's files
were inaccessible. Metadata retains the actual build source, elapsed time and
knowledge provenance. SQLite runtime was 3.53.4, integrity check returned `ok`,
and the FTS table contains 12,538 distinct product keys. No binary-equivalence
claim is made for independently rebuilt SQLite. Both paired runs pin this same
completed local generation, including its FTS and metadata, for their lifetime.

## Reproduction

Use an ignored consumer-owned `data/t1249` with the verified feed and completed
index. Copy the current `src/search` package into
`data/t1249/review-before-source/search`, excluding bytecode, and replace only its
`rank.py` with `git show 8727278:src/search/rank.py`. The baseline and corrected
packages must otherwise match. Run from the checkout root:

```bash
SEARCH_PROJECT_ROOT="$PWD" PYTHONHASHSEED=0 PYTHONPATH=data/t1249/review-before-source \
  uv run --offline --no-sync python docs/repeated-capacity-evidence/pair.py before
SEARCH_PROJECT_ROOT="$PWD" PYTHONHASHSEED=0 \
  uv run --offline --no-sync python docs/repeated-capacity-evidence/pair.py after
uv run --offline --no-sync python docs/repeated-capacity-evidence/compare.py
```

Verify the published evidence alone, without a feed or index:

```bash
uv run --offline --no-sync python docs/repeated-capacity-evidence/compare.py \
  docs/repeated-capacity-evidence/corrected
```

The harness preserves catalogue and query order, checks the independently supplied
feed/product hashes, verifies all source/input hashes again at the end, and uses
the frozen CSV manifest. The comparison requires that only `source/rank.py`
changed and that all 466 complete row/response pairs survived losslessly. The
gzip response archives retain the original source catalogue fields as returned by
public search; they contain neither the full feed nor the full index.

The recorded review-fix runs invoke the committed `pair.py` commands above.
[executed-harness.txt](repeated-capacity-evidence/executed-harness.txt) retains
the exact execution script. The
application source manifests identify the actual loaded baseline package snapshot
and corrected package, rather than assuming the Git revision alone determines
the snapshot's contents.
