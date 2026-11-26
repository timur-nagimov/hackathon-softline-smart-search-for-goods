# Original catalogue-name reachability diagnostic

`search.audit_reachability` asks the real `search.rank.search` for each selected
product's original, unmodified display name. It reads canonical `products.json`,
sorts products lexicographically by `product_key`, and queries one bounded slice.
It does not read evaluation queries, splits or labels, change ranking/knowledge,
or publish evaluator/analytics reports. No network or server is involved.

```bash
uv run --offline --no-sync python -m search.audit_reachability \
  --index data/index --limit 20 --offset 0 \
  --output data/reachability.json --raw-output data/reachability-raw.json
```

`--limit` defaults to 20 and must be 1–200; `--offset` defaults to zero and must
be nonnegative. There is no full-catalogue loop. `--knowledge-dir` defaults to
the checkout's knowledge directory, independently of cwd. Explicit index/output
paths are relative to cwd. `--source-population` can label `stratified_fixture`
or `synthetic`; the default is `unspecified`, with no inferred full-feed claim.
Before measuring a full-feed index, obtain and verify a consumer-owned durable
copy as described in [data-handoff.md](data-handoff.md).

Python callers can use
`audit_reachability(index, limit=20, offset=0, knowledge_dir="knowledge",
source_population="unspecified") -> (report, raw_report)`.

## Reading schema version 1

- `observed_at` is the UTC observation start, not a feed/source date.
- `catalogue.products` and `variants` are actual loaded counts; build metadata
  retains source date and declared feed hash without claiming independent feed
  verification. `selection` records requested limit, offset, actual count,
  maximum, coverage fraction and whether the catalogue was only partly selected.
- Each row retains `product_key`, original `query`, `observed_first_key`,
  `observed_top4_keys`, and `relevant_top4_keys`. Relevant keys are filtered from
  the actual first four cards, without promoting a fifth card. Recommendations
  are not counted as retrieval results.
- `self_hit1` requires the first card to have the source identity and explicit
  `relevant=true`. `self_recall4` requires that identity among the relevant first
  four. Each target is a singleton, so row recall is boolean. Fallback presence
  never earns a hit. These are engine relevance flags, not human relevance labels
  or a guarantee that the selected SKU satisfies every purchase constraint.
- `summary` gives numerator, denominator and rate for both metrics. Denominators
  contain only scored observations; zero denominators yield `null` rates.
  `observed_rows` counts rows with usable evidence; `unscored_rows` counts null
  metrics. Rates never replace unavailable observations with zero retrieval.
- Exact nonempty display-name collisions are counted over the entire loaded
  population, even outside the slice. Each affected row lists all colliding keys
  and explains the ambiguity. Unambiguous metric denominators exclude these
  rows. Distinct configurations sharing a name are not assumed to be redundant
  products, and normalized-name collisions are not inferred.
- Blank names, failed searches, malformed responses and missing boolean relevance
  evidence have explicit row statuses/explanations and null self metrics. A
  successful empty result list is an observed miss. Unknown intent with genuine
  fallback cards is also an observation, not an unavailable call.
- Optional raw output preserves every complete JSON response immediately after
  its call, including understanding, cards, recommendations and additional
  fields. Missing calls have `response=null`; exceptions retain their message.
  Matching identity/query, timestamp and provenance connect raw records to rows.

The index publication generation is pinned once for both loading and search.
Before/after inventories hash `products.json`, SQLite and metadata, all installed
package Python sources, every knowledge file, and `pyproject.toml`/`uv.lock`.
Individual records include SHA-256, resolved path, size and change timestamps;
aggregate hashes cover the sorted filename-to-digest mappings. Python/platform
and relevant installed dependency versions are recorded separately. Absent
optional SQLite/metadata files have null hashes; search uses its actual fallback
path. A missing search/knowledge observation cannot become a successful score.

Changed files, knowledge additions/removals, unstable file reads or publication
pointer changes mark the run `preliminary`. Before/after checks cannot detect
every transient edit restored between checks. Freeze inputs/source and use a
fresh CLI process; an already imported module can otherwise outlive disk edits.
The CLI exits zero for `observed`, including observed retrieval misses; it exits
one for `partial`, `preliminary`, `empty_catalogue` or `empty_selection`, while
still writing diagnostic evidence. Invalid arguments/input exit two. Output
paths cannot overwrite index generations, knowledge, package source, fixtures,
frozen labels or project configuration, or alias one another.

## Actual small genuine-fixture observation

This is a five-name diagnostic of the committed stratified fixture, **not a
whole-catalogue quality result, frozen-test score, popularity or load benchmark**.
The fixture's SHA-256 was independently checked against its committed
`tests/fixtures/feed_provenance.json` before building. Source feed date is
2026-11-25 14:12; observation start was 2026-11-26T17:21:45.228881+00:00, on code
revision `adbe85dcd7982b74a8d9084f410d46e363565184` (implementation commits
`2b9dc6b` and `adbe85d`, merged with main `702640b`). Commands:

```bash
uv run --offline --no-sync python -m search.build tests/fixtures/feed_sample.xml \
  --output data/reachability-fixture-index
uv run --offline --no-sync python -m search.audit_reachability \
  --index data/reachability-fixture-index --limit 5 --offset 0 \
  --source-population stratified_fixture \
  --output data/reachability-sample.json --raw-output data/reachability-sample-raw.json
```

Loaded population: 348 products, 2,263 variants. Selected: 5/348 (1.44%), the
first five lexicographic keys; `status=observed`, `stable_inputs=true`. Both self
metrics were 5/5, with zero unscored or colliding selected rows. The loaded
fixture contained 11 exact-name collision groups involving 27 identities;
none was queried by this slice. Every row below had just its own key flagged
relevant in the top four; the remaining cards were fallback.

| Source key | Original query | Observed top-four keys, in order |
| --- | --- | --- |
| group:107777 | Microsoft Office 365 Advanced Security Management | group:107777, group:165034, group:283494, group:391335 |
| group:1107 | Microsoft Core CAL | group:1107, group:17067, group:64247, group:121231 |
| group:11877 | Lahey Fortran для Windows | group:11877, group:402910, group:380978, group:14321 |
| group:12018 | C360 Multi-Forms for Microsoft Dynamics CRM 4.0 | group:12018, group:121231, group:123659, group:124091 |
| group:121231 | Astra Linux Special Edition | group:121231, group:165644, group:387995, group:388019 |

The `group:12018` response also reports `version: conflict` in the first card's
constraint status/explanation. It still carries `relevant=true` and thus earns
a self-name hit. This concrete observation is a candidate for reviewing the
source variant version against the display name; a self-name hit alone cannot
establish edition/SKU suitability. No source correction or alias is inferred.

Recorded hashes for that fixed run:

| Input | SHA-256 |
| --- | --- |
| Fixture feed | `33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678` |
| products.json | `2e7c5762dcec25043ff1dfa635fc53862d6cf87865a8c4dce459f2a60e39d7dc` |
| search.sqlite3 | `a9701455170df7eed8f9b41edac4cfe5e9e46c12c7462bd53466205187095d5f` |
| metadata.json | `78a8e057c3d0c2abdab6ad23d2e9459d07529732bc5eb21f1e2db750c76985ce` |
| Runtime aggregate | `c99946814b97b14a8a77627d38d72119012cb472bec2e6712e40e995574bf1b4` |
| Knowledge aggregate | `cdd869bc5a45bb4af1095ff8eb832bf67b61d2bf9c1a832341d4c9591c34edf2` |
| Configuration aggregate | `b91409a18d47fe64c9b624ff017f592c84780d8ab18e02316ef8480cbe046d1b` |

Metadata includes measured build time and absolute provenance paths, so its hash
and the catalogue aggregate can differ after rebuilding identical products.
Generated report/raw files remain ignored under `data/`; this owned note records
only the small actual sample and its limits. Reproduce commands to inspect full
responses. No full-feed search reachability measurement was performed here.

## Acceptance checks

`uv run --offline --no-sync pytest -q tests/test_audit_reachability.py` covers the
genuine fixture CLI from another cwd, independently checked source hashes,
unchanged index/knowledge bytes, exact original names, raw response equality
against real search calls, summary denominators, selection bounds and top-four
positions. Explicitly synthetic controls cover real-engine duplicate names,
unknown/fallback output, empty results/catalogue/selection, blank names, failed
calls, missing relevance, invalid identities, snapshots independent of later
response mutation, changed catalogue/knowledge/runtime/publication, ignored read
access-time changes versus detected content changes, and protected output paths.
Synthetic observations are not catalogue measurements.
