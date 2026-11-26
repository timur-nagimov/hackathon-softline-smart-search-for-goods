# Independent benchmark accounting audit

Date: 2026-11-26 UTC. Task: T-1321. Auditor: A-1338.

Observed production revision: `ec1a50df92cbde35da030c1a81f0aaa41c050239`.
Before final validation, merged origin/main
`4dc5c05cedf5ceaf95afaa83e78efdb1f897f3cc`; all 51 original source/input
files listed below still matched their original byte counts and SHA-256.
Test implementation commit: `f01047d`.

## Finding and scope

No new production defect was uncovered. Public `search.bench.measure` truthfully
counts every repeated query occurrence and combines occurrences of the same exact
string in one per-query row. Aggregate sample count is iterations times the length
of the supplied tuple, including duplicates; it is not the number of unique strings.

This audit checks accounting for SPEC F5/F8/AC-8/AC-9. It makes no latency threshold,
full-feed performance, HTTP endpoint timing, search quality or historical-evidence
claim. No full-catalogue benchmark, network request, source mutation or frozen
label/split change was performed.

The existing `tests/test_bench.py` accounting case used one query and two samples.
The existing provenance suite recomputed statistics with production `bench._stats`.
The new suite uses neither that helper nor production statistics code as its oracle.

## Independent deterministic inputs and results (A1)

All timing workloads below are synthetic. The fake monotonic clock starts at
2^60 ns and advances only inside the controlled callable, by integer milliseconds.
One cold call takes exactly 4096 ms. Warmup calls take 8192+i ms, with i starting
at zero across warmup calls. Every measured call has its own specified duration.
The test asserts the entire phase/query/duration sequence and every clock read
boundary. Exactly 2*(1+N) clock reads bracket cold and measured calls; warmup has
no clock reads. Exactly 1+Q*W+Q*I callable invocations occur.

The independent oracle uses rank (95*N+99)//100, an integer ceiling of 95*N/100,
and selects that one-based position from sorted samples. It computes arithmetic
mean using exact rational representations followed by one float conversion, max
directly, and median from the middle element(s). No timing tolerance is used for
the deterministic results.

| Query tuple | Iterations | Warmup rounds | Total calls | Measured N | Mean ms | Max ms | Median ms | p95 ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| zeta, альфа, middle | 7 | 1 / 4 | 25 / 34 | 21 | 10 | 20 | 10 | 19 |
| q5, q1, q4, q2, q3 | 4 | 2 / 5 | 31 / 46 | 20 | 10.5 | 20 | 10.5 | 19 |
| later, first | 3 | 1 / 7 | 9 / 21 | 6 | 5 | 13 | 3.5 | 13 |
| repeat, other, repeat | 7 | 3 | 31 | 21 | 10 | 20 | 10 | 19 |
| repeat, repeat, repeat | 7 | 3 | 31 | 21 | 10 | 20 | 10 | 19 |
| single | 1 | 6 | 8 | 1 | 0 | 0 | 0 | 0 |

For 21 calls, measured durations in call order are
`[20,0,11,3,18,7,1,15,8,5,19,2,14,6,12,4,16,9,13,17,10]`.
Their sum is 210; sorted samples are 0..20. Rank 20 selects 19 rather than max 20.
Per-query rows reconcile exactly:

| Query | Samples in observed call order | Sum | Count | Mean | p95 / max |
| --- | --- | ---: | ---: | ---: | --- |
| zeta | 20,3,1,5,14,4,13 | 60 | 7 | 60/7 | 20 / 20 |
| альфа | 0,18,15,19,6,16,17 | 91 | 7 | 13 | 19 / 19 |
| middle | 11,7,8,2,12,9,10 | 59 | 7 | 59/7 | 12 / 12 |

For 20 calls, durations are
`[20,1,19,2,18,3,17,4,16,5,15,6,14,7,13,8,12,9,11,10]`.
Their sum is 210; sorted samples are 1..20. Rank 19 selects 19; median is
(10+11)/2. Each of five per-query rows contains four exact samples.

For the warmup-invariance case, durations are `[2,13,0,8,5,2]`; the entire
returned report is identical with one versus seven warmup rounds.
For both duplicate cases, measured durations are 0..20 in call order.
The mixed case records repeat=[0,2,3,5,6,8,9,11,12,14,15,17,18,20]
and other=[1,4,7,10,13,16,19], with counts 14+7=21. The all-identical
tuple records all 21 durations in a single row. Cold/warmup durations are absent
from every measured population.

## Real public CLI smoke and original bytes (A2)

The ninth test invokes the actual, unmocked application in a child process:

```text
<sys.executable> -m search.bench --index "<tmp>/tiny catalogue" \
  --knowledge-dir "<tmp>/empty knowledge" --iterations 3 --warmup 2 \
  --output "<tmp>/accounting.json"
```

The temporary catalogue is explicitly synthetic: four Product families named
Synthetic Accounting 0..3 with one SKU each and example.test URLs. The input is
JSON-only, with an empty temporary knowledge directory. No real feed or website
latency is inferred. Genuine application sources and the repository knowledge
are byte-compared before and after the child process, as is the original committed
feed fixture; the fixture is a preservation control, not a timed input.

Observed result: CLI exit 0; stdout JSON equals the saved JSON; four products/four
variants; config iterations=3/warmup_rounds=2; suggest has 12 query strings and
36 measured samples, search has 14 query strings and 42 samples. Each configured
query occurrence contributes three samples. All per-query count, mean, max,
median and independent nearest-rank p95 reconcile with the aggregate.
The real clock values are deliberately neither retained as performance evidence
nor subjected to a wallclock threshold. The input index directory contains only
its original products.json afterward; the empty knowledge directory stays empty.

## Invocations and validation

- `uv run --offline --no-sync ruff check tests/test_independent_bench_accounting.py`:
  passed after adding explicit strict zip checks.
- `uv run --offline --no-sync pytest -q tests/test_independent_bench_accounting.py`:
  **9 passed in 6.66s** on the originally observed production revision.
- `uv run --offline --no-sync python -c '...runpy.run_path(...); ...scripted_measure(...)...'`:
  independently displayed the complete public measure reports for the first
  21-call, 20-call, mixed-duplicate and all-duplicate cases; exact results above.
  The complete executable input plans are in the committed test, without external
  data dependencies.
- `git fetch origin main` and `git merge origin/main`: fast-forward integration
  to 4dc5c05; no audit source/input bytes changed.
- Full canonical check: pending the lead's scheduled runner slot.

No new concrete defect requires a production dependency. Only the two assigned
audit paths are changed; no wiring or shared-file edit is needed.

## Original source/input manifest

Before running the audit, byte counts and SHA-256 were captured for the following
51 files. A separate read after the smoke, tests and main integration matched
every entry. This is preservation evidence for the currently supplied originals,
not reconstruction or authentication of historical benchmark responses.

| Original path | Bytes | SHA-256 |
| --- | ---: | --- |
| `AGENTS.md` | 3137 | `e27d70eafea7f7761e428e6bcccd7b8c23a4155d828d9de6516587f73fcdbde6` |
| `SPEC.md` | 168838 | `16c24874f51c6968a455a3c735298d58dd3c0ed474e0452d66d0f42dd81f996b` |
| `data/eval/challenge.csv` | 26510 | `391108ea2ecbdb6d8c09268fd27f4dd5449c98bdb6bce58a28b9f6ed2866e9ac` |
| `data/eval/challenge_manifest.json` | 130651 | `3fb8ba97dc229872945756bd806faf708539657a2b0ec16e77944e0321ee3f5f` |
| `data/eval/label_audit.json` | 5076 | `e3ade437a85259d5d98079b1993486b6d8bcb9acd6509dca743d55628fbf0a5d` |
| `data/eval/manifest.json` | 32900 | `fe2db0dffb5757d8ee39bdb4f2f6a9242c6c698b80f5206fe6a416a8e32ce7f3` |
| `data/eval/queries.csv` | 172098 | `c8f7c5f369a0f205c0f1249d47795555e2fd85c5c251f5383abcd9296884239c` |
| `data/eval/sku_constraints.csv` | 14207 | `9151ebeceda97c4aad0e6a09643c89ff0f8f609ade211de2c5646b2950b7ae8b` |
| `data/eval/sku_constraints_manifest.json` | 1162417 | `d86e4d834aa737cd2f98cf4c7cb839b0a677728dcbb80f8d5851d6c9ae2fe0b6` |
| `knowledge/aliases.yaml` | 24798 | `9ccb3701532c0864ff9ec465b3b7dcc0a46d486f950a27012579b3e8ba11dfbf` |
| `knowledge/intents.yaml` | 7180 | `0b3410e37848a08a01c09200bb1d0112a6c4139c608e0250115e0b5a4bfa6d92` |
| `knowledge/prices.json` | 3 | `37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570` |
| `knowledge/promos.json` | 3 | `37517e5f3dc66819f61f5a7bb8ace1921282415f10551d2defa5c3eb0985b570` |
| `knowledge/relations.yaml` | 18131 | `470745eaa3bd94439ae566027aa0950e7a5b85cf423f587140c1c26828c715d3` |
| `knowledge/sources.md` | 9681 | `895d7db3bc00e08b661c6cc455446cb7001088c444ec237c8627c2488beab17d` |
| `src/search/__init__.py` | 431 | `792c044530a91f1c245b21a64e2ca7dc0426507a91bd6ec0f7002e55d4a55be4` |
| `src/search/analytics.py` | 28149 | `0197f27f30bd59b1d3ea0528cc0121feb34251b80321e58226617e4fd2745564` |
| `src/search/api.py` | 9293 | `6283ed17200c9a752f75a33052c52c2421b96c4b0cf3cf53a7ef3dcabacfc3dd` |
| `src/search/audit_reachability.py` | 14839 | `fea4973c088fc41bc84d599958eaa3d251f5ac19872095521abec744a96b4f12` |
| `src/search/badges.py` | 17341 | `a339b1e1cbf20119cb04dcac5d3ecea53d5d460ee735d26fd06e1f90ca0fa05e` |
| `src/search/baseline.py` | 8941 | `109d9ec5a3e80828069022a400397c37ae488c97df12c0582258559491437eb4` |
| `src/search/baseline_cache.py` | 5095 | `20cf839d11d7ec0366bc3147a1b556b650b2b54d7db5875c9a606bccc364ffc4` |
| `src/search/bench.py` | 7705 | `a1e0b8b3aa0a815c4e072780a0c3e128b34a29c22ac08e6cfb45c39bc6b8b5b6` |
| `src/search/build.py` | 8715 | `d4f0c3b44f76dd7c6c7c3301b0c5dd624936a34e811cd71c584ccb9c8e08c771` |
| `src/search/catalog_audit.py` | 15657 | `76fb08ab95ef251ce9ba72d0cdf450b43e8d8ab645be6277b0c32f5466c420ab` |
| `src/search/catalogue_prices.py` | 3884 | `cfd3aca8ebe98b4d106b0b0960d5d95b75549426b472fcb82f7c6b5ec167a46c` |
| `src/search/compare_reports.py` | 15260 | `3aa701110bf293837a6a973dbb20ba6f16f3fca3e8fd504d11728119def09947` |
| `src/search/context.py` | 7307 | `8d7d5639852ccba4b81a2083dec678c5121bc07995a3f2f7702cd876d8dd92fc` |
| `src/search/demo.py` | 2275 | `547cfcbac893c09c7056967eaeb4969108a81a7e1076c134460e6e31ed1bffca` |
| `src/search/effect.py` | 9785 | `f48db27c764cac60f069e60d485e11fb35afdcf5df4257bf2d207bfc98cf64d1` |
| `src/search/eval.py` | 24192 | `d0336af9497f6ebd5e0bcd1b535a0ef6e08fb3334da1159cb06c7fac5afb5524` |
| `src/search/event_analytics.py` | 12535 | `8b403ecd88d33d95a1e8f70c5453bec0aa7d978bd2392038812e3d17a3ba2140` |
| `src/search/events.py` | 9251 | `10e20b7548579752c5ada66068860b1d7c494db541f1eeeb55d80b819817d438` |
| `src/search/explore_knowledge.py` | 9903 | `e44cbd08cdbe2fbc9b8aea0f90f47c30e9bcaa8b26b24adff216190c88a9a775` |
| `src/search/export_session.py` | 17116 | `542bf489f31d211e752e92bc7f17704ac13c9331d9e7ac0c193108af2dc1c12a` |
| `src/search/feed.py` | 6415 | `6034e18304f3235d949ca5c57e19ca2841c7fccfd48fcffcc827261ca3be64a0` |
| `src/search/inspect_product.py` | 10137 | `a819e91540fd4363bfc6ab1f71a0171695188681ca7fd3dcc352bb6cd6a22cd9` |
| `src/search/knowledge.py` | 4336 | `98182b1e838fd39218adf0818aebf86159af259fae8686f33d859be1c0ba04f7` |
| `src/search/metrics.py` | 13788 | `ab6b0ff3a6dd7df1f8c1084e3beb87137a4ca6c07db598ae1e5dec6d5eb63fcb` |
| `src/search/models.py` | 2878 | `c3723d587994b8188c6610137556f6d9ca17d0dfd57b8bd32f418af487d962db` |
| `src/search/normalize.py` | 3534 | `27b740cd84fce88af54eb72a23f1e286370df94c41d2f9f02d76c2aa77b9be48` |
| `src/search/operating_cost.py` | 8419 | `95a608fbf83332703cc1b256fa88365d4df80a316cc11fe3c8691871611ed4fc` |
| `src/search/rank.py` | 32057 | `f42fc2de5c704fbc2ad6fe90efbe56f1a7a83a282af64e774b6b715f1080d778` |
| `src/search/recommend.py` | 14062 | `f61109858d57eceb8444ed0552fbf7f45e48498e9901b31f7291f37d47d1ae93` |
| `src/search/replay_name_sample.py` | 9750 | `168aec36642abb1cb9f240bbca042ed153f66dc65e361f3dc89473dfee21b57e` |
| `src/search/suggest.py` | 14418 | `c82f755dce80659db8440a454c0986cf654daa7edc6c87aebaf013f41511dbf7` |
| `src/search/understand.py` | 54537 | `517c62fc9ea81a1af23a158920b0399bb86410cd56634d2e3dfd59a1ec3c6997` |
| `src/search/validate_feed.py` | 779 | `d002d66678eef6a18474a7dba1da462d3115ea298d7f549228a93272da027d9c` |
| `tests/fixtures/feed_sample.xml` | 4213999 | `33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678` |
| `tests/test_bench.py` | 4894 | `ea427ba42c1820b51bdcd943c154be0ed26783886a96ff4fdb523cccb20dbf98` |
| `tests/test_bench_provenance.py` | 6482 | `c7996cd1af2b16e14f00090a64f5026dce7cff698daf75f675213aed315de80a` |

## Original tiny CLI JSON

The following is the original output file content (including its final newline),
retained solely as synthetic accounting evidence. Observed size: 10735 bytes;
observed SHA-256: `1ad23d36b78e32b8720d288f615fb56b4fea03b48b7ee7096d79c2c9d845cf31`.
This is a newly generated local smoke observation, not historical full-feed evidence.
The absolute paths identify the temporary consumer-owned inputs used in this run.

```json
{
  "schema_version": 1,
  "measured_at": "2026-11-26T20:41:22.265918+00:00",
  "method": "perf_counter_ns; sequential complete calls; nearest-rank p95; warmed process",
  "machine": {
    "platform": "macOS-26.6.2-arm64-arm-64bit-Mach-O",
    "machine": "arm64",
    "processor": "arm",
    "python": "3.15.0 (main, Oct  9 2026, 11:16:41) [Clang 21.0.0 (clang-2100.3.34.2)]"
  },
  "catalogue": {
    "path": "/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1321-e2-a1/.agflow/run/tmp/pytest-of-nagimov-timur/pytest-0/test_a2_tiny_public_cli_reconc0/tiny catalogue/products.json",
    "sha256": "a902f23ea3abe6a33e83a27d151ad53f2e5ee4061c4d8edefd5dc085c1eca989",
    "products": 4,
    "variants": 4,
    "build_metadata": null,
    "sqlite": {
      "path": "/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1321-e2-a1/.agflow/run/tmp/pytest-of-nagimov-timur/pytest-0/test_a2_tiny_public_cli_reconc0/tiny catalogue/search.sqlite3",
      "status": "absent",
      "sha256": null
    }
  },
  "knowledge_sha256": {
    "aliases.yaml": null,
    "intents.yaml": null,
    "relations.yaml": null,
    "promos.json": null,
    "prices.json": null
  },
  "implementation_sha256": {
    "__init__.py": "792c044530a91f1c245b21a64e2ca7dc0426507a91bd6ec0f7002e55d4a55be4",
    "bench.py": "a1e0b8b3aa0a815c4e072780a0c3e128b34a29c22ac08e6cfb45c39bc6b8b5b6",
    "build.py": "d4f0c3b44f76dd7c6c7c3301b0c5dd624936a34e811cd71c584ccb9c8e08c771",
    "catalog_audit.py": "76fb08ab95ef251ce9ba72d0cdf450b43e8d8ab645be6277b0c32f5466c420ab",
    "feed.py": "6034e18304f3235d949ca5c57e19ca2841c7fccfd48fcffcc827261ca3be64a0",
    "knowledge.py": "98182b1e838fd39218adf0818aebf86159af259fae8686f33d859be1c0ba04f7",
    "models.py": "c3723d587994b8188c6610137556f6d9ca17d0dfd57b8bd32f418af487d962db",
    "normalize.py": "27b740cd84fce88af54eb72a23f1e286370df94c41d2f9f02d76c2aa77b9be48",
    "rank.py": "f42fc2de5c704fbc2ad6fe90efbe56f1a7a83a282af64e774b6b715f1080d778",
    "suggest.py": "c82f755dce80659db8440a454c0986cf654daa7edc6c87aebaf013f41511dbf7",
    "understand.py": "517c62fc9ea81a1af23a158920b0399bb86410cd56634d2e3dfd59a1ec3c6997",
    "recommend.py": "f61109858d57eceb8444ed0552fbf7f45e48498e9901b31f7291f37d47d1ae93",
    "badges.py": "a339b1e1cbf20119cb04dcac5d3ecea53d5d460ee735d26fd06e1f90ca0fa05e"
  },
  "config": {
    "iterations": 3,
    "warmup_rounds": 2,
    "suggest_limit": 8,
    "search_limit": 10,
    "suggest_queries": [
      "аст",
      "фыек",
      "каспер",
      "криптоп",
      "мдае",
      "серв",
      "а",
      "m",
      "kaspersjy",
      "zzqx",
      "max patrol vm",
      "maxpatrol vm"
    ],
    "search_queries": [
      "astra linux",
      "Microsoft Office для дома и бизнеса",
      "kaspersky small office security",
      "крипто про csp 5.0",
      "anydesk",
      "кибер бэкап",
      "сканер-вс",
      "мтс",
      "max patrol",
      "365",
      "сервер",
      "антивирь",
      "офис на 10 человек на линуксе",
      "неизвестный товар zzqx"
    ]
  },
  "suggest": {
    "status": "measured",
    "cold_first_call_ms": 25.190834,
    "samples": 36,
    "p50_ms": 0.0414165,
    "p95_ms": 0.051542,
    "max_ms": 0.053292,
    "mean_ms": 0.042345,
    "per_query": {
      "аст": {
        "samples": 3,
        "p50_ms": 0.040334,
        "p95_ms": 0.040458,
        "max_ms": 0.040458,
        "mean_ms": 0.03916666666666667,
        "samples_ms": [
          0.040334,
          0.040458,
          0.036708
        ]
      },
      "фыек": {
        "samples": 3,
        "p50_ms": 0.042375,
        "p95_ms": 0.043583,
        "max_ms": 0.043583,
        "mean_ms": 0.042152666666666665,
        "samples_ms": [
          0.042375,
          0.043583,
          0.0405
        ]
      },
      "каспер": {
        "samples": 3,
        "p50_ms": 0.045584,
        "p95_ms": 0.046083,
        "max_ms": 0.046083,
        "mean_ms": 0.044611333333333336,
        "samples_ms": [
          0.046083,
          0.045584,
          0.042167
        ]
      },
      "криптоп": {
        "samples": 3,
        "p50_ms": 0.043292,
        "p95_ms": 0.045584,
        "max_ms": 0.045584,
        "mean_ms": 0.043875333333333336,
        "samples_ms": [
          0.043292,
          0.045584,
          0.04275
        ]
      },
      "мдае": {
        "samples": 3,
        "p50_ms": 0.0405,
        "p95_ms": 0.0405,
        "max_ms": 0.0405,
        "mean_ms": 0.04041666666666667,
        "samples_ms": [
          0.0405,
          0.0405,
          0.04025
        ]
      },
      "серв": {
        "samples": 3,
        "p50_ms": 0.040333,
        "p95_ms": 0.040666,
        "max_ms": 0.040666,
        "mean_ms": 0.04040266666666667,
        "samples_ms": [
          0.040209,
          0.040666,
          0.040333
        ]
      },
      "а": {
        "samples": 3,
        "p50_ms": 0.03475,
        "p95_ms": 0.034958,
        "max_ms": 0.034958,
        "mean_ms": 0.034694333333333334,
        "samples_ms": [
          0.034958,
          0.03475,
          0.034375
        ]
      },
      "m": {
        "samples": 3,
        "p50_ms": 0.034542,
        "p95_ms": 0.035042,
        "max_ms": 0.035042,
        "mean_ms": 0.034666666666666665,
        "samples_ms": [
          0.035042,
          0.034542,
          0.034416
        ]
      },
      "kaspersjy": {
        "samples": 3,
        "p50_ms": 0.045542,
        "p95_ms": 0.046084,
        "max_ms": 0.046084,
        "mean_ms": 0.04561133333333333,
        "samples_ms": [
          0.046084,
          0.045542,
          0.045208
        ]
      },
      "zzqx": {
        "samples": 3,
        "p50_ms": 0.040583,
        "p95_ms": 0.045417,
        "max_ms": 0.045417,
        "mean_ms": 0.042139,
        "samples_ms": [
          0.045417,
          0.040583,
          0.040417
        ]
      },
      "max patrol vm": {
        "samples": 3,
        "p50_ms": 0.05075,
        "p95_ms": 0.051542,
        "max_ms": 0.051542,
        "mean_ms": 0.050694666666666666,
        "samples_ms": [
          0.051542,
          0.05075,
          0.049792
        ]
      },
      "maxpatrol vm": {
        "samples": 3,
        "p50_ms": 0.048292,
        "p95_ms": 0.053292,
        "max_ms": 0.053292,
        "mean_ms": 0.049708666666666665,
        "samples_ms": [
          0.053292,
          0.048292,
          0.047542
        ]
      }
    }
  },
  "search": {
    "status": "measured",
    "cold_first_call_ms": 0.42,
    "samples": 42,
    "p50_ms": 0.13810450000000002,
    "p95_ms": 0.202666,
    "max_ms": 0.211875,
    "mean_ms": 0.1451330238095238,
    "per_query": {
      "astra linux": {
        "samples": 3,
        "p50_ms": 0.140208,
        "p95_ms": 0.143542,
        "max_ms": 0.143542,
        "mean_ms": 0.14034733333333332,
        "samples_ms": [
          0.140208,
          0.137292,
          0.143542
        ]
      },
      "Microsoft Office для дома и бизнеса": {
        "samples": 3,
        "p50_ms": 0.203583,
        "p95_ms": 0.211875,
        "max_ms": 0.211875,
        "mean_ms": 0.20604133333333333,
        "samples_ms": [
          0.211875,
          0.203583,
          0.202666
        ]
      },
      "kaspersky small office security": {
        "samples": 3,
        "p50_ms": 0.160292,
        "p95_ms": 0.161083,
        "max_ms": 0.161083,
        "mean_ms": 0.159375,
        "samples_ms": [
          0.160292,
          0.161083,
          0.15675
        ]
      },
      "крипто про csp 5.0": {
        "samples": 3,
        "p50_ms": 0.177083,
        "p95_ms": 0.177959,
        "max_ms": 0.177959,
        "mean_ms": 0.17680566666666667,
        "samples_ms": [
          0.177959,
          0.177083,
          0.175375
        ]
      },
      "anydesk": {
        "samples": 3,
        "p50_ms": 0.126875,
        "p95_ms": 0.136791,
        "max_ms": 0.136791,
        "mean_ms": 0.129861,
        "samples_ms": [
          0.126875,
          0.136791,
          0.125917
        ]
      },
      "кибер бэкап": {
        "samples": 3,
        "p50_ms": 0.138875,
        "p95_ms": 0.140333,
        "max_ms": 0.140333,
        "mean_ms": 0.13904166666666667,
        "samples_ms": [
          0.140333,
          0.138875,
          0.137917
        ]
      },
      "сканер-вс": {
        "samples": 3,
        "p50_ms": 0.132292,
        "p95_ms": 0.134917,
        "max_ms": 0.134917,
        "mean_ms": 0.13247233333333333,
        "samples_ms": [
          0.132292,
          0.134917,
          0.130208
        ]
      },
      "мтс": {
        "samples": 3,
        "p50_ms": 0.117667,
        "p95_ms": 0.132125,
        "max_ms": 0.132125,
        "mean_ms": 0.12183366666666666,
        "samples_ms": [
          0.117667,
          0.132125,
          0.115709
        ]
      },
      "max patrol": {
        "samples": 3,
        "p50_ms": 0.134333,
        "p95_ms": 0.142833,
        "max_ms": 0.142833,
        "mean_ms": 0.13690233333333332,
        "samples_ms": [
          0.134333,
          0.142833,
          0.133541
        ]
      },
      "365": {
        "samples": 3,
        "p50_ms": 0.107416,
        "p95_ms": 0.107917,
        "max_ms": 0.107917,
        "mean_ms": 0.10706933333333334,
        "samples_ms": [
          0.107917,
          0.107416,
          0.105875
        ]
      },
      "сервер": {
        "samples": 3,
        "p50_ms": 0.12525,
        "p95_ms": 0.127209,
        "max_ms": 0.127209,
        "mean_ms": 0.12558366666666665,
        "samples_ms": [
          0.127209,
          0.124292,
          0.12525
        ]
      },
      "антивирь": {
        "samples": 3,
        "p50_ms": 0.128,
        "p95_ms": 0.138292,
        "max_ms": 0.138292,
        "mean_ms": 0.13075033333333333,
        "samples_ms": [
          0.125959,
          0.138292,
          0.128
        ]
      },
      "офис на 10 человек на линуксе": {
        "samples": 3,
        "p50_ms": 0.154709,
        "p95_ms": 0.156792,
        "max_ms": 0.156792,
        "mean_ms": 0.155181,
        "samples_ms": [
          0.156792,
          0.154709,
          0.154042
        ]
      },
      "неизвестный товар zzqx": {
        "samples": 3,
        "p50_ms": 0.17075,
        "p95_ms": 0.172709,
        "max_ms": 0.172709,
        "mean_ms": 0.17059766666666668,
        "samples_ms": [
          0.17075,
          0.172709,
          0.168334
        ]
      }
    }
  }
}
```

