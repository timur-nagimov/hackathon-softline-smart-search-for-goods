# HTTP query transport audit — 2026-11-26

T-1200, SPEC F2/F7 and AC4/AC5/AC11. This is a dated observation of
the checked tree, not a claim that future or empty reruns passed. Reproduce with:

```bash
uv run --offline --no-sync pytest -q tests/test_api_query_transport.py
bash scripts/check.sh
```

The targeted run passed **96 tests**. No transport defect was observed in this
matrix. No production files, frozen query labels, source inputs or existing
indexes were edited. This audit makes no full-feed relevance or latency claim.
After fetching and merging `origin/main` (already up to date), the full
`bash scripts/check.sh` passed ruff and **3,015 tests** in 329.52 seconds, with the
single TestClient deprecation warning described below.

The test builds the genuine 348-product `tests/fixtures/feed_sample.xml` with
`build_index`, then independently loads its products for direct public calls and
starts the actual FastAPI application through `TestClient(index_dir=...)`.
Fixture SHA-256:
`33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678`.
Its source observation is 2026-11-25 14:12; provenance is recorded in
`tests/fixtures/feed_provenance.json`. No acquisition or persistent server is used.

The test copies knowledge into its own temporary directory before building and
pins only the badge clock to 2026-11-26 12:00 UTC. It hashes the source fixture,
knowledge and completed temporary index before/after requests; all hashes remained
equal and the index gained no files. The source and measurement inputs were held
fixed during the runs. Runtime: Python 3.15.0, FastAPI 0.165.0, Starlette 1.10.0,
httpx 0.28.1, pytest 9.2.0. The installed stack emits a Starlette TestClient/httpx
deprecation warning; requests and assertions complete successfully.

## A1: valid transport matrix

Nineteen exact decoded strings × two endpoints × two encoders = 76 cases.
The encoders are httpx `params={"q": query}` and a manually constructed URL
escaping every UTF-8 byte as `%HH`, including unreserved bytes. Inputs cover RU/EN,
`Ё`, case, leading/trailing spaces, literal `+`, `%`, `&`, `#`, slash, both quote
styles, percent-looking text (`%2B`, `%20`, `%26q%3DAstra`, nested `%252B`), newline,
tab and version/year/device/user/duration punctuation with novel counts such as
17, 23, 29 and 37. Recognized prefixes also exercise populated suggestion groups.

Every `/search` response preserves the exact raw decoded `query` and contains at
least four distinct products with sections and explanations. Full equality uses
public `search`, `recommend` and `load_badges` calls assembled independently of
the HTTP endpoint; catalog metadata is checked as well. It includes nested
understanding, constraints, relevance, scores, variants, selected SKU, evidence,
recommendations and badges. `/suggest` is compared in full to public `suggest`;
that response has no raw input-query field. Unknown punctuation strings are
tested for equivalence, without asserting that they identify a product.

Two additional endpoint cases each check all three explicit distinctions:

| Wire query value | Exact decoded input |
| --- | --- |
| `AnyDesk+731` | `AnyDesk 731` |
| `AnyDesk%2B731` | `AnyDesk+731` |
| `%252B` | `%2B` |

These checks and the raw query assertions guard against plus-to-space corruption
of encoded literals and double percent decoding. They do not redefine search
normalization or FTS syntax.

## A2: source-backed constrained controls

Each control is exercised through both encoders (six cases). Literal expectations
are independently checked against the source XML offer's group, SKU, price, URL
and version/year/term text. The first HTTP result is relevant, all requested
constraint statuses match, and the complete response equals direct public calls.

| Decoded query | Product | Selected SKU | Price, RUB | Original URL |
| --- | --- | --- | --- | --- |
| `КриптоПро CSP (5.0)` | `group:22268` | `197894` | 1850 | https://store.softline.ru/kripto-pro/-197894/ |
| `Microsoft Office 2024 для дома и бизнеса` | `group:391338` | `473582` | 36584 | https://store.softline.ru/microsoft/ep2-06605-473582/ |
| `AnyDesk\tна 1 год` (actual tab) | `group:306539` | `402265` | 37358 | https://store.softline.ru/anydesk/-402265/ |

The extracted constraints respectively are `version: "5.0"`, `year: 2024` and
`duration_months: 12`. These are fixture observations, not current store quotes.

## Malformed encodings: observed behavior only

Twelve cases record six wire inputs through both endpoints. All returned HTTP 200
on this installed stack, with complete semantics equal to the public calls for
the strings below. This is not an acceptance requirement that malformed requests
must succeed; a dependency policy change needs review of these observations.

| Wire query value | Observed decoded input |
| --- | --- |
| `%` | literal `%` |
| `%2` | literal `%2` |
| `%GG` | literal `%GG` |
| `%FF` | U+FFFD replacement character |
| `%C3%28` | U+FFFD followed by `(` |
| `%E2%82` | U+FFFD replacement character |

The malformed wire strings are distinct from valid transport of literal
percent-looking text: the latter escapes the percent sign itself. Invalid UTF-8
bytes are replaced by the HTTP stack before the application receives the string.
This audit does not cover duplicate parameters, concurrency, FTS grammar or live
browser rendering; those are outside its assigned transport scope.
