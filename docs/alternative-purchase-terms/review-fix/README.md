# Original-query interpretation review correction

`270ed95` (rejected runtime plus regression/capture harness) and `2a69f72`
(shared interpreter correction) each captured all 466 frozen DEV queries through
the real full-index FastAPI `/search` TestClient and official `search.eval`.
Only `src/search/recommend.py` differs between the 1,484-entry source/input
fingerprints. The tracked check tree and all inputs stayed unchanged within
each run. No server was left running and no labels or catalogue rows changed.

All complete responses and selected SKUs are identical, as are the entire
official per-query/per-phenomenon/aggregate engine quality objects. Hit@1 is
0.9586956521739131, Recall@4 0.9652173913043478, nDCG@10
0.9671539574701183, MRR 0.9615424430641821, intent accuracy
0.924892703862661, empty rate 0 and four-card rate 1. Separate genuine-fixture
HTTP/direct tests establish the layout and malformed-number corrections; this
frozen DEV corpus does not demonstrate their SKU-selection improvement.

`before.responses.json.gz` is the complete baseline array, with all returned
variants and nested evidence. `changed-responses.json.gz` maps changed array
indices to complete replacement responses. The map is empty for this observed
pair. Replacing those indices reconstructs the entire after array. `pack.py
--verify` checks all retained hashes, both full reconstructed JSON and gzip
artifact hashes, the complete official metric objects, and the exact response
diff. Nothing is projected or omitted. All eight retained raw/report/manifest
artifacts total 40,647,725 bytes (38.76 MiB), below the authorized 50 MiB bound.

```sh
uv run --offline --no-sync python docs/alternative-purchase-terms/review-fix/pack.py --verify
```

Both reconstructed compressed arrays have SHA-256
`c004c14ecbf3a7c6641f0323ff09998e80c9d8c7f7af7efa8386cc153d3ab6b1`;
their complete uncompressed JSON SHA-256 is
`d15303486c7c0363a7b37e5958988c57f816ab9a937854b14b45a3cc93c70f54`.
The serializer uses UTF-8, sorted object keys, `ensure_ascii=False`, finite JSON
numbers and Python gzip with `mtime=0`; verification reconstructs that exact
capture format. The locked run used Python 3.14.7.

The ordinary consumer-owned input copy is `data/review-inputs`, independently
received in messages #2692/#2693 before copying and acknowledged in #2696.
It contains the original Google Drive feed, acquired 2026-11-26 with catalogue
date 2026-11-25 14:12, plus the completed R1002 generation built by A1250/T1249
at `c7b4f24`. The original R1001 generation had different SQLite/metadata hashes;
those older values are not substituted for this rebuilt generation.

| File | Independently expected and verified SHA-256 |
| --- | --- |
| feed.xml | `27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148` |
| index/products.json | `f59dc02ce25f843b2b735a3ab2ff0526926881ad0d3c98549cce9da64d21f4ab` |
| index/search.sqlite3 | `68f6deaae6e917a30c1e9ddffeb55a0606e08544b29d4f10b3d57925c89b04c6` |
| index/metadata.json | `9802bf329bbd46a135651d55b30c69b2efd4e511e309c9312bc480614e61c7ef` |

All four are dereferenced ordinary files, copied from T-1189's immutable
`data/hardware-vendor-final` handoff. Metadata source hash, SQLite integrity,
12,538 product/FTS rows and 136,040 variants were checked before measuring.
Feed/index files remain ignored and are not committed.

To repeat, restore each measured revision, the exact committed `capture.py`
(SHA in both manifests), unchanged locked/knowledge/evaluation inputs, and the
verified ordinary input copy plus its independently received `expected.json`.
From each revision, retain its outputs together under `data/review-pair`:

```sh
PYTHONHASHSEED=0 uv run --offline --no-sync python docs/alternative-purchase-terms/review-fix/capture.py before
PYTHONHASHSEED=0 uv run --offline --no-sync python docs/alternative-purchase-terms/review-fix/capture.py after
uv run --offline --no-sync python docs/alternative-purchase-terms/review-fix/pack.py
```

The harness injects only the recommendation clock, fixed at 2026-11-26 12:00 UTC,
through the real function's existing `now` argument. It does not substitute
search results or recommendation evidence. Both runs use `PYTHONHASHSEED=0` and
the same catalogue/query order. Timing fields are retained but no timing
comparison is claimed. No held-out tuning was performed. This fresh comparison
includes reviewed shared capacity/query fixes; later merged-runtime evaluation
remains T-1155's responsibility. The older pre-T1249 pair remains historical and
its raw files have not been recovered.
