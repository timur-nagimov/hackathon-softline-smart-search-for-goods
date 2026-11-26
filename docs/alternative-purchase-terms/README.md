# Scoped 466-query purchase-term comparison

The fresh review-correction comparison, complete reversible payload archive and
verification command are under [`review-fix/`](review-fix/). They preserve both
466-response arrays in Git. The older comparison described below is historical;
its raw payload copy was lost during the previous lead's workspace cleanup,
confirmed by lead #2666. Message #2475 records verification at that earlier time
and does not establish current retention.

`comparison.json` records every changed path in complete API responses, all
selected-SKU changes, official engine aggregates, four canonical source hashes,
raw-artifact hashes and manifest hashes. Each manifest contains the complete
tracked-tree/input fingerprint and proves it stayed fixed during its run. Only
`src/search/recommend.py` differs between the retained measured trees.

The raw complete response arrays and official reports were retained consumer-owned at
`data/t1204/api-{before,after}.{responses.json.gz,metrics.json,md}` in the original
measurement workspace; their hashes
are versioned here. They contain the genuine full catalogue's returned variants,
not invented snapshots. The frozen query set contains curated/synthetic query
variants and is not customer search history. Lead message #2475 acknowledged a
durable copy under `.review/T1204`, with all six raw-artifact hashes and both
manifest hashes verified. These ignored files are not part of a fresh checkout.

`captured-script.txt` is the exact byte-preserved Python capture program used for
both retained runs. Its SHA-256 agrees with both manifests and is checked by the
artifact regression. `measure.py` is the formatted equivalent for future runs.
Its wrapper sends the official evaluator through actual `/search` TestClient
requests; the API retains the unmodified real rank function loaded at startup.
No result, relevance label or score is fabricated. TestClient exits after the
one-shot evaluation; no lasting server is started.

To repeat, use the measured source revisions `1eb9636` (before) and `bdd0e8c`
(after), the locked environment, the same independently verified ordinary
canonical feed/index copy and unchanged knowledge/evaluation inputs. From each
checkout root run the capture program, retaining each label's complete outputs.
First copy this report's `captured-script.txt` to the ignored
`data/t1204/measure_api.py` in each checkout and copy `compare.py` to the ignored
`data/t1204/compare.py` alongside the combined outputs. The older measured
revisions contain the initial engine-only documentation script, so reproducing
the retained API run requires this exact external capture snapshot.

```sh
PYTHONHASHSEED=0 uv run --offline --no-sync python data/t1204/measure_api.py api-before
PYTHONHASHSEED=0 uv run --offline --no-sync python data/t1204/measure_api.py api-after
uv run --offline --no-sync python data/t1204/compare.py
```

The current retained runs used the exact `captured-script.txt` copy from outside
the tracked tree, at `data/t1204/measure_api.py`. Their hash seed was not pinned,
so no timing/profile comparison is retained or claimed. The commands above pin
the seed for future work. `--inputs` and `--output` let the capture use explicit
consumer-owned paths. The default is `data/full-handoff` and `data/t1204`.
Run `compare.py` with both retained labels together under that output directory;
it verifies every raw artifact hash, all 466 query pairs, each selected variant's
price/URL and target observation witness, complete official engine metric
equality, and the sole runtime source difference.

The separate Windows term regression is a genuine feed-fixture API test, not an
improvement observed in these frozen DEV metrics. The comparison predates
T-1249; final merged-runtime evaluation belongs to T-1155. Reviewed T-1249 was
subsequently integrated from `origin/main` at `af453bb` via merge `2850cfa`.
All 113 recommendation tests passed on that merged source, including the repeated
capacity controls that previously failed. The required project check result is
recorded in the task submission; this scoped comparison remains unchanged.
