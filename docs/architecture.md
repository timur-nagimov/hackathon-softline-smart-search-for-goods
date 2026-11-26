# Shared application contracts

[SPEC.md §§0–7](../SPEC.md) define the product; this document describes implemented
interfaces, not acceptance or measured readiness. Source audit refreshed: 2026-11-27,
reviewed main `b90c404f9b9f756b3f0a9c90e27d14eb5cc9887f`
([revision](https://github.com/timur-nagimov/hackathon-softline-smart-search-for-goods/tree/b90c404f9b9f756b3f0a9c90e27d14eb5cc9887f)). This document fixes the interfaces shared by independently
owned features. Python 3.12+, uv, src/search and pytest are required. There is one in-process
application and one offline index; no database service or frontend build is needed.

## Installation, commands and paths

From the checkout, run `bash scripts/install.sh` to install the locked runtime and development
dependencies, then `bash scripts/check.sh` for offline ruff and pytest. Empty test collection
is a failure. `bash scripts/demo.sh` runs the installed `demo = search.demo:main` entry point;
arguments such as `--host`, `--port` and `--smoke` are forwarded.
[Smoke](../src/search/demo.py) uses TestClient to print the landing response and exercise
`/search?q=сервер` and `/suggest?q=аст`, then exits without opening a listening socket.
Normal mode runs uvicorn with the FastAPI application and the unbuilt assets in `web/`.
The page includes smart/site comparison, grouped suggestions and licence selection.

Scripts change to the checkout root, so they also work when invoked by absolute path from
another directory. Python callers use `search.PROJECT_ROOT` and `search.project_path(path)`
for default assets (`knowledge`, `web`, `data/index`). Absolute paths pass through unchanged;
relative asset paths are rooted at PROJECT_ROOT. Explicit feed/build CLI input paths are
relative to the caller's cwd. The default root derives from the installed editable src layout;
set `SEARCH_PROJECT_ROOT` before import for a wheel deployed alongside external assets.
Wheels contain Python code; catalogue, knowledge and web assets remain in the checkout.

## Runtime flow and source map

```mermaid
flowchart LR
    Feed[YML feed] --> Build[feed.parse_feed / build.build_index]
    Build --> Index[products.json + search.sqlite3 + metadata.json]
    Index --> App[api.create_app snapshot]
    Fixture[Committed feed fixture or explicit products] --> App
    Browser[web/index.html + app.js] --> App
    App --> Understand[understand + rank]
    Understand --> Recommend[recommend + badges]
    App --> Suggest[suggest]
    App --> Selection[variant-badges selected SKU evidence]
    App --> Replay[Local dated site replay]
```

The [application factory](../src/search/api.py) accepts keyword-only `products=None`,
`index_dir=None`, `knowledge_dir="knowledge"`, `baseline_dir=None`, `web_root="web"`.
Use TestClient as a context manager to run its lifespan. Startup deep-copies explicit
products, otherwise uses explicit `index_dir`, then `SEARCH_INDEX_DIR`, then the default
index if its products.json exists; absent these it parses the committed fixture and labels
it as a demonstration subset. An explicit broken index fails rather than falling back.
Startup resolves products.json to pin one generation and uses its sibling SQLite file if
present; a JSON-only export is supported without FTS. The snapshot is loaded once and
suggestions are warmed once. Injected products bypass local index loading.

| Public entry point | Implementation / verification |
| --- | --- |
| `GET /`, `/app.js`, `/style.css` | [API](../src/search/api.py), [page](../web/index.html), [browser](../web/app.js), [HTTP tests](../tests/test_api.py) |
| `GET /search?q=&mode=smart` (default) | [rank](../src/search/rank.py), [understanding](../src/search/understand.py), [recommendations](../src/search/recommend.py) |
| `GET /search?q=&mode=site` | [local replay](../src/search/api.py), [cache validation](../src/search/baseline_cache.py), [acquisition/provenance policy](baseline-acquisition.md) |
| `GET /suggest?q=` | [grouped suggestions](../src/search/suggest.py) |
| `GET /variant-badges?product_key=&sku=&q=` | [API selection handler](../src/search/api.py), [feed badges](../src/search/badges.py), [browser selection](../web/app.js) |
| Offline build / JSON models / asset roots | [build](../src/search/build.py), [feed](../src/search/feed.py), [models](../src/search/models.py), [project_path](../src/search/__init__.py) |

All query text parameters accept at most 1000 characters and reject forbidden control
characters (422); invalid `mode` also yields 422. Smart search adds
`catalog: {label, fixture, count}` to the rank response. Explicit injected products are
labelled as a supplied snapshot (`fixture: false`); callers must still identify test
provenance. Site mode returns the query/results/recommendations envelope with empty
understanding and `baseline: {status, reason, source, date, original_status}`.
It reads the newest dated exact-query cache entry, validates provenance and never fetches
the website. Missing, denied or invalid evidence stays explicitly unavailable. Observed
site rows retain order/name/URL and optional mapped key, without invented SKU prices.

## Dataclasses and JSON

[`search.models`](../src/search/models.py) exports mutable stdlib dataclasses. Each has `to_dict()` (a deep dataclass
snapshot) and `from_dict(mapping)`. Serialize via
`json.dumps(product.to_dict(), ensure_ascii=False, allow_nan=False)`; reconstruct via
`Product.from_dict(json.loads(text))`. Product reconstruction restores nested Variant objects.
All extension fields must be JSON values; do not put Path, datetime, sets or Decimal in them.
Absent optional fields receive the defaults shown in code. Unknown top-level fields are
errors; preserve additional feed data explicitly in `raw_fields` rather than discarding it.
Lists and mappings have independent default factories.

| Model | Fields and semantics |
| --- | --- |
| Category | `id: str`, `name: str`, `parent_id: str \| None = None` |
| Variant | `sku: str`, `name: str`, `url: str`, `price: float \| None`, `oldprice: float \| None`, `currency: str = 'RUR'`, `available: bool = False`, `params: list[Parameter]`, `picture: str \| None`, `vendor_code: str \| None`, `description: str = ''`, `raw_fields: dict = {}` |
| Product | `product_key: str`, `name: str`, `vendor: str = ''`, `vendor_url: str \| None`, `category_ids: list[str]`, `category_path: list[str]`, `product_type: str = 'софт'`, `variants: list[Variant]`, `min_price: float \| None`, `available: bool = False`, `picture: str \| None`, `description: str = ''`, `raw_fields: dict = {}` |
| QueryUnderstanding | `normalized: str`, `intent: str = 'unknown'`, `entities: list[dict]`, `constraints: dict`, `mechanisms: list[str]`, `sources: list[dict]` |

All nullable fields default to None and all collections default to empty. `Parameter` is an
ordered list element shaped `{name: str, value: str, unit: str | None}`; never turn params into
a dict keyed by name. Repeated names and original order must survive JSON round trips. A
missing unit is represented as null. Preserve raw SKU names, URLs, parameters and versions.

Prices, oldprices and minimum prices are finite positive numbers or None; constructors reject
zero, negative, nonnumeric, boolean and nonfinite values. The feed parser converts feed price
0 or missing price to None, meaning «цена по запросу», and preserves raw values if needed.
`min_price` is the minimum known positive variant price, or None. `available` on a product
means at least one variant is available. These aggregates are computed by the feed builder,
not automatically recomputed by the dataclass. A promotion is derived from evidence, never
from `sales_notes` or a zero price.

Software uses exactly `group:<group_id>`; its product name is the group's leaf category name.
Hardware uses exactly `url:<offer-url>` with the full original offer URL, without stripping
variants, decoding or normalizing its path. The reference appendix's proposed path key does
not override this task contract. `category_ids` holds the unique functional categories from
offers, excluding software group IDs; `category_path` contains human-readable ancestor names
from root to functional leaf. `product_type` values are `софт`, `электроника`, `услуга`.
Vendor normalization must preserve the source string in raw fields when it changes.

The parser rejects nested XML markup in category names and every direct offer field,
including parameters and raw-only fields, before silently truncating scalar values.
Escaped strings and CDATA remain text. See the reviewed
[nested scalar contract](feed-nested-scalar-rejection.md) for parser/build rejection
and preservation checks; this adds no model fields or index schema changes.

## Offline index and feature entry points

`uv run python -m search.build data/feed.xml` builds `data/index/` by default. The canonical
exchange file is `products.json`: a UTF-8 JSON array of Product dictionaries with unique keys.
The companion SQLite FTS5 database is `search.sqlite3`. Its virtual table `products_fts`
has columns `product_key UNINDEXED, name, vendor, aliases, category, description`, using
`tokenize='unicode61'`. There is one row per product; `category` joins category_path and
`aliases` contains sourced entity aliases. FTS scores only generate/rank candidates; exact
identity, intent and hard constraints remain explicit. Additional SQLite tables and metadata
files may be added by the build owner without changing products.json. Build/load owners must
coordinate schema changes with rank; retain the source JSON for deterministic rebuilds.

The [builder](../src/search/build.py) publishes complete generations through an atomic
`.current` symlink swap. The public directory contains stable links to all three canonical
files, including metadata with feed SHA-256, bytes, catalogue date and build statistics.
Old generations remain usable. Consumers must pin a completed generation and copy durable,
dereferenced data before measurement; follow [data handoff](data-handoff.md) rather than
using a live pointer or depending on another workspace's lifetime.

The following implemented entry points are shared contracts:

```python
# search.build
load_products(path) -> list[Product]
# path can be an index directory (products.json inside) or a products.json file.

# search.understand
understand(query, products, knowledge_dir="knowledge") -> QueryUnderstanding

# search.rank
search(query, products, index_dir=None, knowledge_dir="knowledge", limit=10) -> dict

# search.suggest
suggest(query, products, knowledge_dir="knowledge", limit=8) -> dict

# search.recommend
recommend(query, products, matched_keys, knowledge_dir="knowledge", *, now=None) -> list[dict]
```

`query` is a string; `products` is a sequence of Product objects; paths accept str or Path.
`matched_keys` is a collection of product key strings. A rank call without index_dir works
from in-memory products. Default asset paths use project_path. Optional keyword-only injected
clock/config arguments may be added for deterministic tests. Feature modules belong to their
assigned owners; request a task/contract update before changing shared interfaces.

## Query understanding

`normalized` is the normalized query. Canonical intents are `product`, `vendor`,
`hardware_category`, `software_category`, `task`, `unknown`. `entities` is an ordered list of
JSON objects, for example `{kind: 'product', product_key: 'group:121231', name: 'Astra Linux',
matched: 'астра линукс', mechanism: 'translit'}`. Vendor/category entities use `vendor` or
`category_id` instead of product_key. Additional JSON evidence fields are allowed.

`constraints` preserves extracted requirements before fuzzy expansion: optional `version`
(string, e.g. '5.0'), `year` (integer), `duration_months` (integer), `users`/`devices` (integers),
`os` (list of strings), `license_type` ('new' or 'renewal'). Omit unknown keys instead of
inventing values. Additional documented JSON constraint keys are allowed. `mechanisms`
contains stable labels such as `normalization`, `alias`, `slang`, `former_name`, `layout`,
`translit`, `morphology`, `typo`, `exact`. These labels support explanations and evaluation.

`constraints.unavailable_identity`, when present, is a nonempty normalized requested identity
whose specific sourced family/edition/plan or year is absent from the supplied catalogue.
It retains the interpreted spelling after layout or bounded edition-marker repair and omits
recognized purchase/platform clauses. It does not assert a correction of unknown plan labels.
The parsed version syntax word is omitted while its identity number remains.
Edition syntax matching may cross complete parsed version/year spans, including constraints
preserved through layout correction, without changing their values in the interpreted request.
Platform context is checked across all clauses: a preposition inside a product name cannot
hide a later sourced OS clause, whose edition remains separate as `os_edition`.
Unknown text, broad families/categories and valid or exact historical identities omit it.
Version, year, edition, OS, term and capacity constraints remain independently available.
This key is identity metadata, not a SKU constraint: rank checks it before lexical/FTS
candidate relevance, excludes it from `constraint_status` and constraint scoring, and fills
the response with genuine nonrelevant fallback cards. Human explanations describe the absent
requested product without exposing the metadata key. No QueryUnderstanding dataclass change
is required.

`sources` holds the evidence actually used: objects with `source` (URL or 'каталог'), `date`
(ISO YYYY-MM-DD), `verified_by` (person/agent identifier), and optional `relation`, `from`, `to`,
`note`. Alias, slang, former_name, successor, alternative, compatible_with and complements
are distinct directed relations in knowledge files. A former name does not relabel historical
SKUs. Synthetic typo generation belongs in evaluation fixtures, not verified knowledge.

## Search, cards and recommendations

`search` returns `{query: str, understanding: dict, results: list[dict],
recommendations: list[dict], relevant_count: int}`; serialize understanding with to_dict(). Cards include:

| Field | Contract |
| --- | --- |
| product_key, name | Real catalogue identity and display name |
| section, explanation | Honest human-readable section and reason, both nonempty |
| score, score_components | Finite numeric score and dictionary of named numeric contributions |
| variants, selected_sku | Variant dictionaries; selected_sku identifies a listed variant |
| price, url, picture | Selected variant's known price or None, actual SKU URL, image or None |
| relevant, constraint_status | Retrieval relevance boolean; per-requirement match/conflict/unknown verdicts |
| badges | List of JSON objects with label, source/date and supporting conditions |

`relevant_count` counts strict relevant families before display limiting/padding; four
fallback cards do not imply four relevant matches. [Ranking](../src/search/rank.py) owns
per-SKU constraint evaluation, also reused by selection and optional context.

Choose variants satisfying the query's version, term, user/device count, OS and licence status
before relaxing other ranking signals. Unknown price remains null. Do not display an unrelated
cheap SKU price for the selected constrained licence. Deduplicate results by product_key.
`limit` is the desired results count; rank enforces the product requirement of at least four
distinct real products for nonempty queries when the supplied catalogue has four products.
Small test catalogues cannot justify inventing products. Empty queries have no four-product
guarantee. Recommendations are separate cards and may also fill honestly labelled fallback
sections; never count duplicate product keys as extra results.

Sections distinguish «Точное совпадение», «Альтернатива», «Совместимо / может понадобиться»
and honest fallback «Популярное в категории». The latter is a fallback label required by SPEC,
not a claim of measured sales popularity. Do not invent order frequencies or compatibility.
Recommendation cards add `relation`, `source`, `date` and a reason explaining the relationship;
compatibility requires a certificate/matrix, alternatives require caveats about suitability.
Every relation resolves to catalogue keys. Promo badges require oldprice > price > 0 or an
active dated snapshot. Competitor comparisons require matching article/term/device count,
comparable conditions and observations no older than 24 hours; otherwise hide the badge.

`suggest` returns `{queries: list[dict], categories: list[dict], products: list[dict]}`.
Query suggestions contain `query` and `explanation`. Category suggestions contain `category_id`
and `name`. Product suggestions contain `product_key`, `name`, `price`, `url`, `picture` and
`explanation`. Price is nullable; optional evidence fields may be added. Suggestions work from
one character and preserve meaningful groups rather than mixing unrelated strings.

## API, evidence and ownership

`GET /variant-badges?product_key=<exact key>&sku=<exact SKU>` returns
`{product_key: str, sku: str, badges: list[dict]}` for one existing variant (404 for
unknown/cross-product SKU, 422 for absent/invalid query parameters). It reads the
application's catalogue snapshot and validates at most one feed discount through
`selected_feed_badges` (which delegates validation to `badges_for_variant`); it does not search, read external observations or compute
evidence for other variants. Unavailable SKUs, invalid prices, missing/invalid/future
catalogue dates or non-HTTP source URLs yield an empty badges list. Feed badges
include additive `sku`, original SKU URL, catalogue observation date and
`conditions: {sku, price, oldprice}`. No request date is substituted for provenance.
Unrepresentable UTC conversions also suppress the affected evidence; the
[timezone overflow contract](badge-timezone-overflow.md) describes these boundaries.

An optional `q` asks how this SKU fits the original search. The response then
includes `query` (the exact submitted string) and `constraint_status`, keyed by
the interpreted requirements. Each value is `match`, `conflict` or `unknown`,
using the same per-SKU evaluator as ranking. Missing metadata yields `unknown`.
The internal `unavailable_identity` flag controls retrieval and is omitted.
These verdicts describe the selected licence, independently of its price, stock,
discount eligibility and the relevance of the product to the search.

Each application instance keeps the constraints from its 128 most recent distinct
smart search strings. An explicit selection reuses that interpretation when
available. A direct request or an evicted query uses the query interpreter for
the current catalogue snapshot. Only the requested SKU is evaluated. Neither
path runs product ranking. Omitting `q` returns the original three-field badge
response.

The browser requests selection evidence when a shopper picks another variant.
For a ranked card with licence requirements it sends the query that produced the
displayed results. Editing the search box clears the earlier cards. While waiting,
the card shows the product-level reason and clears claims tied to the previous
SKU. It makes at most one request per change. The response must still refer to
the current search, card and selection. A failed request leaves unverified claims
hidden. Reselecting the originally ranked SKU restores its original explanation
and badges. Recommendation reasons and their source dates refer to the product
relationship. Discount badges have their own SKU, price, source and date checks.

FastAPI `search.api` and the unbuilt web assets implement the routes above. Tests inject fixture
products and local evidence, never fetch the network or start a lasting server. Runtime works
without LLM keys and embeddings. Full-feed latency/build measurements must be recorded from
the full feed; synthetic fixture results cannot be represented as production measurements.

Shared settings, scripts, models, architecture and AGENTS conventions require assigned ownership.
Feed/build, query understanding, ranking, recommendations, suggestions, API/UI, evaluation and
analytics owners implement only their assigned paths.

Workers change only their task's `ownedPaths`. Before modifying any shared file, including
one-line wiring, the lead must assign ownership of that path via a task update or a separate
curation task. Reporting a change does not authorize it.

Preserve all source/date evidence. Raw feed, index and baseline are ignored;
data/eval stays versioned. Tests label synthetic data explicitly. No catalogue rows, cached
website results or metrics may be fabricated. Website baseline acquisition obeys robots:
the live 2026-11-26 policy disallows automated `/search/`; genuine authorized manual snapshots
may be imported with provenance. Missing baseline evidence stays unavailable.

## Optional modules and pending integration

[Context](../src/search/context.py) implements
`apply_context(response, products, profile=None) -> dict`, a separate postprocessing step.
Its [owned contract](context-contract.md) defines synthetic profiles, explicit-query precedence,
selected-SKU evidence and bounded reordering. It neither selects new SKUs nor invents customer
history. At the pinned revision `create_app` has no profile parameter or context HTTP route;
API/UI integration T-1217 remains separate.

[Events](../src/search/events.py) provides `build_event`, `validate_event` and
`append_event`; [event analytics](../src/search/event_analytics.py) produces standalone local
reports. See the [schema/CLI contract](search-events.md) and the later
[duplicate/conflict policy](event-conflict-handling.md) and
[LF record framing](event-lf-framing.md). These modules distinguish fixture,
mock, offline evaluation and observed sessions. No automatic event logging, event-path
factory argument or report endpoint exists in the pinned API; integration T-1221 is pending.
These observations do not measure orders, conversion or causal revenue effects.

As of this audit, T-1232 scoped vendor/category negation and T-1253 certificate-source
validation remain blocked and unmerged. Their proposed behavior is pending,
not a guarantee of this snapshot. In particular the compatibility requirements in SPEC
remain requirements; this document does not certify every current knowledge relation.
The [independent certificate-source audit](audits/catalogue-compatibility-source/README.md)
documents the observed gap in the pinned implementation.
Current source is linked above; detailed context/event policies stay in their owned docs.
Full-feed measurements and final quality claims belong to the separately owned reports.

## Runnable fixture example

After installation, save the following Python block to an absolute path such as
`/tmp/architecture-example.py`. From an unrelated directory run the checkout's installed
interpreter: `/absolute/checkout/.venv/bin/python /tmp/architecture-example.py`.
The [regression](../tests/test_architecture_example.py) executes this exact block from a
temporary unrelated cwd, denies network connections/listening sockets and independently
checks identities against the original XML. No feed download, index build or lasting server
is needed. [Fixture provenance](../tests/fixtures/feed_provenance.json) records its feed
source, selection rules and SHA-256. This demonstrates a committed subset, not full-feed
performance.

<!-- architecture-example -->
```python
import json
from fastapi.testclient import TestClient
from search import project_path
from search.api import create_app
from search.feed import parse_feed

# Genuine committed subset; no default local index and no website acquisition.
products = parse_feed(project_path("tests/fixtures/feed_sample.xml"))
by_key = {product.product_key: product for product in products}
with TestClient(create_app(products=products)) as client:
    root = client.get("/")
    search = client.get("/search", params={"q": "крипто про csp 5.0"})
    suggest = client.get("/suggest", params={"q": "аст"})
    assert [root.status_code, search.status_code, suggest.status_code] == [200] * 3
    result, groups = search.json(), suggest.json()
    assert result["results"][0]["product_key"] == "group:22268"
    assert len({card["product_key"] for card in result["results"]}) >= 4
    for card in result["results"]:
        source = by_key[card["product_key"]]
        sku = next(v for v in source.variants if v.sku == card["selected_sku"])
        assert (card["price"], card["url"]) == (sku.price, sku.url)
        assert card["selected_sku"] in {v["sku"] for v in card["variants"]}
    first = result["results"][0]
    selected = client.get("/variant-badges", params={
        "product_key": first["product_key"], "sku": first["selected_sku"],
        "q": result["query"],
    })
    assert selected.status_code == 200
    evidence = selected.json()
    assert (evidence["product_key"], evidence["sku"]) == (
        first["product_key"], first["selected_sku"])
    assert evidence["constraint_status"]["version"] == "match"
    assert all(groups[name] for name in ("queries", "categories", "products"))
    assert any(p["product_key"] == "group:121231" for p in groups["products"])
    category_ids = {cid for p in products for cid in p.category_ids}
    assert all(c["category_id"] in category_ids for c in groups["categories"])
    assert all(q["query"] and q["explanation"] for q in groups["queries"])
    for item in groups["products"]:
        assert any((item["price"], item["url"]) == (v.price, v.url)
                   for v in by_key[item["product_key"]].variants)
    print(json.dumps({"results": result["results"], "suggestions": groups,
                      "selection": evidence}, ensure_ascii=False))
```
