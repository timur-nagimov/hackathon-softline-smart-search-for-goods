# Independent analytics rendering audit — 2026-11-26

Task T-1320, original auditor A-1330; canonical validation by A-1351.
Observed production revision:
`955b45e63fa8896894d4091d3faa5596225176c8`. Regression commit:
`e87b3f5754d3dc909ace74965e2178387b75da63` (tests only; same production bytes).
Fetching and merging `origin/main` after that commit returned “Already up to date.”

## Scope and inputs

This audits SPEC F6, AC-10 and the reproducibility portion of AC-13. All exercised
catalogue, query, ranking and metric observations are **explicitly synthetic**.
There are no genuine website observations, traffic, orders, full-catalogue
measurements or external acquisitions in this audit. Published reports and frozen
evaluation inputs are unchanged.

The self-contained generator in `tests/test_independent_analytics_render.py`
creates three families, five distinct SKU rows and one labelled natural query.
The first family has prices 12, 48 and unknown with explicit raw zero evidence;
the second has two missing prices; the third has no variants. A second population
has all five prices unknown while retaining exactly one explicit source zero.
The website has no response; the synthetic engine hits and the synthetic naive
response is observed empty. Metrics are generated through public `evaluate`.
Assertions calculate their expected denominators and amounts independently.

Existing analytics tests already check simple script/image injection and missing
website results. This audit additionally exercises closing `pre` and `section`
tags, SVG event attributes, a JavaScript link, entity-looking literal text,
combining Unicode, CJK, an emoji, quotes, newline and Unicode line separator.
These occur in names, query text, nested rationale/evidence, card explanations,
threshold names, website reasons, command text, limitations and source metadata.
The nested rationale is decoded from rendered evidence JSON and compared exactly.

## Public invocations and observed results

Run from the repository root:

```sh
uv run --offline --no-sync pytest -q tests/test_independent_analytics_render.py
bash scripts/check.sh -q tests/test_independent_analytics_render.py
```

The first command passed all four cases in 3.41 seconds. The second ran the
repository-wide ruff check and the four dedicated cases: all passed in 0.19 seconds.
An earlier targeted ruff run found one overlong new test line; it was wrapped,
then the targeted and repository-wide lint checks passed. No oracle was relaxed.

Each CLI test writes isolated UTF-8 JSON inputs and invokes the actual installed
entry point, with a 30-second subprocess timeout, from outside the checkout:

```sh
python -m search.analytics --index TEMP/products.json \
  --metrics TEMP/metrics.json --output TEMP/audit.html
```

`python` here is `sys.executable` from the uv environment; `TEMP` is a fresh pytest
directory. Both invocations exited zero and printed `Wrote TEMP/audit.html`.
Metadata supplies `source_population=synthetic`. No server is started. The tests
check the report's actual parsed DOM and evidence, rather than mocking rendering.

## A1 observations

- Exactly five sections, in order: `catalog`, `queries`, `failures`,
  `recommendations`, `financial`; navigation targets exactly those sections.
- Hostile text remains literal text. No injected SVG, script, image, iframe,
  object, event handler or JavaScript link appears in the parsed DOM.
- Website coverage is 0 observed of 1 query, 1 unavailable. All seven website
  metrics display `Недоступно` with denominator 0. Comparison evidence retains
  unavailable status and the original reason; no numeric website uplift is
  supplied. The failure discussion explicitly says comparison is unavailable.
- The catalogue denominator is five variant rows and three families. Mixed-price
  input has three unknown rows and one nonempty all-unknown family; all-unknown
  input has five unknown rows and two nonempty all-unknown families. The empty
  family does not become a family with observed unknown-price SKU. Explicit raw
  zero remains one row of five in both cases.
- Financial tables retain five unique SKU, two known and three unknown, or zero
  known and five unknown. The known mean is `(12+48)/2 = 30` RUB. At 10% recovery,
  `500 × .4 × .1 = 20` recovered queries/day; 5–10% conversion gives 1–2 modelled
  orders/day, 30–60 RUB/day and 900–1800 RUB over 30 days. All-unknown input keeps
  the order scenario but both revenue columns are unavailable.
- The report preserves synthetic population, overlapping corpus/traffic caveats,
  bounded natural-query conclusions, assumed scenario labels, basket-proxy caveat,
  and explicit false flags for causal uplift and measured order data.

No concrete production defect was uncovered in these cases. This is bounded
rendering evidence, not a claim that all possible source strings are supported,
or that genuine website coverage or production search-quality goals are met.

## A2 input and source preservation

Direct rendering leaves deep snapshots of product dictionaries and metrics equal.
CLI tests save original `products.json`, `metrics.json` and `metadata.json` bytes
before invocation and require exact byte equality afterwards. They also independently
hash index and metric bytes and require those hashes in the generated report.
These are newly generated test inputs, not historical evidence reconstruction.

For the following pre-existing files, this auditor recorded these source sizes
and SHA-256 hashes. They identify the observed checkout, not independently supplied
historical originals. `git diff 955b45e63fa8896894d4091d3faa5596225176c8 -- src data
knowledge reports SPEC.md tests/fixtures` was empty after the audit tests.

| Source | Bytes | SHA-256 |
| --- | ---: | --- |
| `SPEC.md` | 168838 | `16c24874f51c6968a455a3c735298d58dd3c0ed474e0452d66d0f42dd81f996b` |
| `src/search/analytics.py` | 28149 | `0197f27f30bd59b1d3ea0528cc0121feb34251b80321e58226617e4fd2745564` |
| `src/search/catalog_audit.py` | 15657 | `76fb08ab95ef251ce9ba72d0cdf450b43e8d8ab645be6277b0c32f5466c420ab` |
| `src/search/effect.py` | 9785 | `f48db27c764cac60f069e60d485e11fb35afdcf5df4257bf2d207bfc98cf64d1` |
| `src/search/metrics.py` | 13788 | `ab6b0ff3a6dd7df1f8c1084e3beb87137a4ca6c07db598ae1e5dec6d5eb63fcb` |
| `tests/fixtures/feed_sample.xml` | 4213999 | `33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678` |
| `reports/metrics.json` | 6808250 | `e23c5151820f734f1ddabff1423f3afe49d93cdd425827ab8c06284889c470b1` |
| `reports/analytics.html` | 482719 | `755311dfa98a4cde1a5d51442d5c465b52ebffb881851b40639c11c1e1682b2b` |

## Canonical validation

The initial attempt deferred the full check under runner contention rule #3014.
Lead messages #3161/#3162 subsequently granted the exclusive R1001 slot after
the preceding run completed. On 2026-11-26, A-1351 fetched and merged
`origin/main` at `d8dc7733d24b7b4d45601cdfde0d28ab91d967f9`, producing frozen
check revision `b441a9eca01ed7f1ac76d054490bd0086e92c44b`.

One unfiltered `bash scripts/check.sh` completed with **exit 0**: repository-wide
ruff passed; **4806 tests passed in 416.26 seconds**, including all four dedicated
analytics cases. The sole warning was the existing Starlette/httpx TestClient
deprecation. The test file's Git blob was
`d8a3567f0ebc118b067f834f8030a37ec19a0c70` throughout this run.

`git diff 955b45e63fa8896894d4091d3faa5596225176c8 -- src data knowledge reports
SPEC.md tests/fixtures` remained empty after integration and validation, so the
source sizes and hashes above still describe the exercised production files.
Only the owned test and this report differ from merged main. No full-catalogue
benchmark was launched. The R1001 slot was released to the lead and queued tasks
after observing process exit 0; this report update changes documentation only.
