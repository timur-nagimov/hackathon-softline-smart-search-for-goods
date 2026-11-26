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
under [repeated-capacity-evidence/](repeated-capacity-evidence/). This is a
466-query frozen DEV comparison, not customer traffic. There is no held-out
tuning and no latency, profile, billing or market-currentness claim.

The complete comparison found **zero changed response fields across all 466
queries**, and zero changes to aggregate, per-query or per-phenomenon metrics.
This frozen population does not exercise the contradictory synthetic assertions;
the regression tests provide that negative-control evidence. The first 99 new
cases reproduced 32 failures and 67 passes on the original rank implementation;
the final expanded 115-case regression suite passes. Together with existing rank
and term evidence tests, the focused run passes 269 tests.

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

The pair ran against the source snapshots recorded in `before.json` and
`after.json`, before merging main's standalone reachability audit module and
additional audit tests at `20fd4dc`. That merge leaves the measured search
implementation unchanged. The post-merge project check is recorded separately.

Post-merge validation: `bash scripts/check.sh` passed ruff and **3,696 pytest
tests** after merging `20fd4dc`. The existing FastAPI/Starlette deprecation warning
remains unrelated to capacity validation. The whole task diff and owned-path
list were reviewed, and `git diff --check` passed. No shared wiring change was
needed outside the assigned paths.

The complete raw gzip pair totals **33,467,713 bytes**, below the task's explicit
50 MB evidence limit. `comparison.json` contains the two raw-file SHA-256 values;
`compare.py` verifies them, checks the complete frozen rows and compares every
response field. `changes.json.gz` is the deterministic, unabridged empty change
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
`data/t1249/before-source/search`, excluding bytecode, and replace only its
`rank.py` with `git show 8727278:src/search/rank.py`. The baseline and corrected
packages must otherwise match. Run from the checkout root:

```bash
SEARCH_PROJECT_ROOT="$PWD" PYTHONHASHSEED=0 PYTHONPATH=data/t1249/before-source \
  uv run --offline --no-sync python docs/repeated-capacity-evidence/pair.py before
SEARCH_PROJECT_ROOT="$PWD" PYTHONHASHSEED=0 \
  uv run --offline --no-sync python docs/repeated-capacity-evidence/pair.py after
uv run --offline --no-sync python docs/repeated-capacity-evidence/compare.py
```

The harness preserves catalogue and query order, checks the independently supplied
feed/product hashes, verifies all source/input hashes again at the end, and uses
the frozen CSV manifest. The comparison requires that only `source/rank.py`
changed and that all 466 complete row/response pairs survived losslessly. The
gzip response archives retain the original source catalogue fields as returned by
public search; they contain neither the full feed nor the full index.

The recorded runs invoked `python data/t1249/pair.py before` and `after` with
the environment above. [executed-harness.txt](repeated-capacity-evidence/executed-harness.txt)
retains that exact ignored execution script; the committed `pair.py` is its
formatted counterpart with an optional consumer-directory argument. The
application source manifests identify the actual loaded baseline package snapshot
and corrected package, rather than assuming the Git revision alone determines
the snapshot's contents.
