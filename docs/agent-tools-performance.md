# Selective catalogue tool performance (T-1576)

`CatalogTools.search_catalog` returns a plain list. For nonempty filters, it
intersects vendor, kind and category eligibility before retrieval. Unambiguous
exact sourced categories use the core `_resolve` membership rules before scoring;
compound requests and exact product identities use the normal interpreter.
Ranking runs at most once, with a bounded output prefix. Only cards marked
`relevant: true` are returned for filtered calls. No unrelated item fills a limit.

When a filtered call returns fewer cards than requested, the corresponding
`ToolCall.args.shortage` is `{requested, returned, note}`. `result_count` remains
the list length. The caller's filter dictionary is unchanged. No ToolCall field
or return-type change is required. Unfiltered calls (`None` or `{}`) retain
the core's honest `relevant: false` padding, including nonsense queries.

Bare `сервер` retains the hardware intent required by SPEC AC-2, so a software
filter yields an empty, traced shortage. `ПО для сервера` with that filter finds
software. A filter does not silently rewrite the buyer's query.

## Reproduce

Acquire a consumer-owned feed and verify its independently recorded SHA-256
before building (see [data handoff](data-handoff.md)).

```sh
bash scripts/fetch_data.sh
shasum -a 256 data/feed.xml
uv run --offline --no-sync python -m search.build data/feed.xml
uv run --offline --no-sync pytest -q tests/test_agent_tools_filters.py tests/test_agent_tools.py
uv run --offline --no-sync python -c 'from pathlib import Path; exec(Path("docs/agent-tools-performance.md").read_text().split("```python\n")[1].split("```")[0])'
```

The one-shot benchmark below loads the completed local index, constructs the
same tool used by agent callers, then times five calls per case. It includes
filter resolution, retrieval/ranking, serialization and trace construction.
Import, index load and tool construction are startup costs, reported separately.
Each case has one warmup, reported separately, then five measured calls using
the tool's own trace latency. Cases share the same process.
It uses no LLM, live key or external service.

```python
import hashlib
import json
import platform
from pathlib import Path
from time import perf_counter

from search.agent.tools import CatalogTools
from search.build import load_products

index = Path("data/index")
started = perf_counter()
products = load_products(index)
tools = CatalogTools(products, index_dir=index)
print(json.dumps({
    "python": platform.python_version(), "platform": platform.platform(),
    "products": len(products), "variants": sum(len(p.variants) for p in products),
    "startup_ms": round((perf_counter() - started) * 1000, 3),
}))
for name in ("feed.xml", "index/products.json", "index/search.sqlite3", "index/metadata.json"):
    with (Path("data") / name).open("rb") as stream:
        print(name, hashlib.file_digest(stream, "sha256").hexdigest())
cases = [
    ("ноутбук", {"vendors_include": ["Dell Technologies"]}),
    ("ноутбук", {"vendors_include": ["IRU"]}),
    ("антивирус", {"kind": "hardware"}),
    ("антивирус", {"vendors_exclude": ["Kaspersky"]}),
    ("сервер", {"kind": "software"}),
    ("ПО для сервера", {"kind": "software"}),
]
for query, filters in cases:
    tools.search_catalog(query, filters, limit=4)
    warmup_ms = round(tools.calls[-1].latency_ms, 3)
    durations = []
    for _ in range(5):
        cards = tools.search_catalog(query, filters, limit=4)
        durations.append(round(tools.calls[-1].latency_ms, 3))
        assert isinstance(cards, list) and all(c["relevant"] for c in cards)
        assert tools.calls[-1].result_count == len(cards)
        assert all(c["kind"] == filters["kind"] for c in cards) if "kind" in filters else True
    print(json.dumps({
        "query": query, "filters": filters, "warmup_ms": warmup_ms,
        "milliseconds": durations,
        "keys": [c["product_key"] for c in cards],
        "shortage": tools.calls[-1].args.get("shortage"),
    }, ensure_ascii=False))
    assert max(durations) < 1000, (query, filters, durations)
```

## Verification scope

Fixture regressions exercise memory and built-FTS entry points, the IRU and Dell
laptop identities, hardware antivirus shortage, Kaspersky exclusion and ordering,
software server scope, combined filters, empty intersections with no ranking,
product/category name collisions, unchanged list results and unfiltered padding.
The fixture assertions require tool trace latency below 300 ms after a fixture warmup.
Only the two contract-authorized assertion blocks in `tests/test_agent_tools.py`
change; its synthetic-scale guard and nonsense-padding test are retained.

This measures the deterministic catalogue tool, not HTTP latency, provider time,
agent end-to-end p95 or evaluation quality on a frozen split. Synthetic scale
tests are workload guards and are not substituted for full-feed measurements.
