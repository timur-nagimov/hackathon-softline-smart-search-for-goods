# Price and availability priority audit — T-1234

Observed 2026-11-26, approximately 17:13–17:16 UTC. Base after merging main:
`8eff8c7c3f41debc524b71243ee1f795036ca355`. Audit tests committed as `5da38ea`.
This is a bounded fixture/synthetic audit, not a full-feed benchmark or held-out evaluation.
No production code, source observations or evaluation labels were changed.

## Finding

No new price/availability priority defect was established. At equal observed identity,
intent and constraint scores, known price wins when stock is equal, and availability wins
when price knowledge is equal. In the mixed tradeoff, an available unknown-price offer wins
over an unavailable priced offer; this records existing behavior, not an organizer-specified
numerical weight. Edition, version, OS, term and device-count matches beat cheap in-stock
conflicts. Unknown selected prices remain JSON `null`, including four-card fallback.

The public in-memory `search.rank.search` and real FastAPI `create_app` lifespan plus
`GET /search` were both exercised. API calls include understanding, ranking, recommendation
assembly and badge loading; no search/recommendation functions were mocked. TestClient exits
each lifespan without leaving a server running. Both catalogue and SKU input orders are
tested for the commercial pairs. Inputs are checked for mutation.

## Sources and suitability

Requirements: SPEC F2/F3, AC-5, shared `docs/architecture.md` card/variant contracts, and
organizer answer 2168 as supplied in this task and standing instruction 2172: available/priced
goods are primary among suitable goods. There is no supplied numerical criterion weight.

Genuine observations use the versioned `tests/fixtures/feed_sample.xml` unchanged, parsed
through `search.feed.parse_feed`. Its independently supplied `feed_provenance.json` identifies
the organizer [feed download](https://drive.usercontent.google.com/download?id=1l0PIJWQ6u7nwymZhp-A2tVTTkg7ugg2E&export=download&confirm=t),
source date **2026-11-25 14:12**, full source SHA-256
`27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148`, and fixture SHA-256
`33f98a92f94d4fa871f8dc2ee99bbfda8f709eef32926c0d96cf9b1c2c99f678`.
The test independently hashes the fixture and checks that supplied expected fixture hash.
This task did not acquire or claim to verify the full feed.

Exact genuine SKU witnesses (price in feed RUR; `null` means price on request):

| Family | SKU / source URL | Price | Available |
| --- | --- | ---: | --- |
| group:283494 Microsoft 365 Personal | [195982](https://store.softline.ru/microsoft/qq2-00004-195982/) | 9105 | true |
| group:414853 МойОфис Стандартный. Сертифицированный | [502704](https://store.softline.ru/ncloudtech/x5-std-cf-3ndnl-a-502704/) | 34810 | false |
| group:161788 Microsoft Office Standard 2019 | [3040](https://store.softline.ru/microsoft/021-05426-3040/) | null | false |

The genuine query is `офис`. These families share the observed office-category intent and
equal noncommercial score components. That broad relevance does not assert interchangeability
of editions, users, platforms or purchase terms. All fixture families have uniform
price-knowledge/availability within each family, so controlled synthetic SKU pairs are needed
to isolate the axes. Synthetic fixtures are explicitly named `Synthetic Nimbus`, use
`synthetic:*` keys and `example.test` URLs, and assert no real catalogue or sales facts.

## Exact commercial pair outputs

Run `uv run --offline --no-sync pytest -q tests/test_price_availability_priority_audit.py`.
All ten novel pairs run through both public entries and in both input orders. Query:
`Synthetic Nimbus`; constraints `{}`. Distinct synthetic families `Nimbus Alpha` and
`Nimbus Beta` share vendor `Synthetic Nimbus`, giving equal vendor identity relevance.
SKU pairs belong to one `Synthetic Nimbus` group. Test code contains complete constructors.
State below is `(available, price)`; the selected SKU is **`z-preferred` in every row**.
The secondary SKU is `a-secondary`, so lexical SKU ordering cannot explain the result.

| Pair | Scope | Preferred input and selected output state | Secondary state |
| --- | --- | --- | --- |
| P1 | distinct families | `(true, 930)` | `(true, null)` |
| P2 | distinct families | `(true, 930)` | `(false, 930)` |
| P3 | distinct families | `(false, 930)` | `(false, null)` |
| P4 | distinct families | `(true, null)` | `(false, null)` |
| P5 | SKUs | `(true, 930)` | `(true, null)` |
| P6 | SKUs | `(true, 930)` | `(false, 930)` |
| P7 | SKUs | `(false, 930)` | `(false, null)` |
| P8 | SKUs | `(true, null)` | `(false, null)` |
| P9 | distinct families, mixed tradeoff | `(true, null)` | `(false, 1)` |
| P10 | SKUs, mixed tradeoff | `(true, null)` | `(false, 1)` |

Family rows return `synthetic:z-preferred` before `synthetic:a-secondary`, both relevant;
SKU rows return variants `[z-preferred, a-secondary]`. Family rows explicitly compare
identity, full-text, intent and constraint score components for equality. These tests do not
invent a numerical business weight or require cheapest-first family ordering.

Genuine pairs through both entries, with query `офис`:

| Preferred family / selected SKU / price | Secondary family / selected SKU / price | Axis |
| --- | --- | --- |
| group:283494 / 195982 / 9105 | group:414853 / 502704 / 34810 | stock, both priced |
| group:414853 / 502704 / 34810 | group:161788 / 3040 / null | price knowledge, both unavailable |
| group:283494 / 195982 / 9105 | group:161788 / 3040 / null | combined |

## Identity, positive constraints and fallback outputs

Each following synthetic query runs with distinct-family and mixed-SKU setups through both
entries. Correct SKU `valid-unknown` is unavailable with price `null`; conflicting SKU
`wrong-cheap` is available with price `1`. Every result selects `valid-unknown` first with
price `null` and the listed positive status. In the family edition control, the Home Edition
card is explicitly nonrelevant. Other conflicts are not asserted to disappear from honest
fallback or constraint-warning cards.

| Query | Correct title suffix | Wrong suffix | Selected constraint status |
| --- | --- | --- | --- |
| Synthetic Nimbus Professional Edition | Professional Edition | Home Edition | `edition: match` |
| Synthetic Nimbus 7.2 | 7.2 | 6.1 | `version: match` |
| Synthetic Nimbus на Linux | на Linux | на Windows | `os: match` |
| Synthetic Nimbus на 2 года | на 2 года | на 1 год | `duration_months: match` |
| Synthetic Nimbus на 13 устройств | на 13 устройств | на 7 устройств | `devices: match` |

The genuine `КриптоПро CSP 5.0 новая лицензия на 1 год` query selects `group:22268`,
SKU `411620`, price `1850`, all constraint statuses `match`, from the unmodified mixed-version
family. The genuine `AnyDesk` query selects `group:306539`, price `24586`; remaining
`group:61968` TeamViewer card retains price `null` and `relevant: false`. The assembled API
also returns sourced, dated alternative recommendations `group:360667` / SKU `487234` /
price `14000` and `group:33846` / SKU `173820` / price `700`. Rank itself returns no assembled
recommendations, as its interface delegates that step to the API.

For four wholly unknown-price synthetic groups, both `Synthetic Nimbus` and nonsense
`zzqxvplk` return four distinct cards, all selected and variant prices `null`. The nonsense
query gives only nonrelevant, honestly labelled fallback cards.

## Reproducibility and checks

The module snapshots hashes of application Python sources, knowledge files, evaluation files
and the fixture before exercising queries and verifies them again afterward. Evaluation
content is only hashed for integrity; no frozen query is used for selection or tuning.
There are no xfails, skipped cases or hidden failing expectations.

Source/evaluation fingerprints after the required merge (before full check):

| Tracked path set | Files | SHA-256 of manifest |
| --- | ---: | --- |
| src/search | 24 | `0894ac5d676f942fe1894c712a2123a1030dec7ebdadd2c844500ff41993127b` |
| knowledge | 6 | `95f35bcea03ede40bb144cd6de1c41bb995355c07d2ba734bf91f6b688f1dd76` |
| data/eval | 7 | `075cfd2b2484da724c3bc90b28e542704e7895cff44cabdb3e574c23f910ee95` |

Manifest algorithm: take lexically ordered paths from `git ls-files <path set>`; concatenate
`path + " " + sha256(file bytes) + "\n"` for each; SHA-256 the UTF-8 concatenation.
This permits verification without depending on another workspace or an ignored cache.

Focused check after merge: **70 passed in 6.31s**, ruff passed. The initial exploratory run
had invalid synthetic setup: duplicate exact display names selected only one entity, and
bare `Professional` did not request the parser's explicit `<label> Edition` constraint.
Those setups were corrected before committing tests; no genuine product failure was
reclassified or suppressed. Source inputs were frozen for each reported run.

Full project check on this fixed source tree: `bash scripts/check.sh` passed ruff and
**3294 tests in 450.80s (7m30s)**. One existing Starlette/httpx deprecation warning was
reported. After the check, all three manifest hashes above were recomputed and were
identical. Whole owned diff reviewed; only the audit test and this report were added.
No new failure requires a separate rank-owner task. Full-feed ordering and held-out quality
remain outside this task's bounded audit.
