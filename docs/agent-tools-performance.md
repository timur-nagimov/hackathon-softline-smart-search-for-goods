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
        "all_calls_under_1s": max(durations) < 1000,
        "keys": [c["product_key"] for c in cards],
        "shortage": tools.calls[-1].args.get("shortage"),
    }, ensure_ascii=False))
    # A1's strict full-index bound covers the first three cases.
    # A2 reports raw broad-query timings, including pauses (follow-up T-1603).
    if (query, filters) in cases[:3]:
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

## Full-feed observations, 2026-11-27

Measured on macOS 26.3.1 arm64, Python 3.14.7, implementation `bfe7da2` with
main `80eafee` merged. Knowledge's last change is `8262f190702680297102923c02983d7042082daa`.
The consumer-owned feed was downloaded with `bash scripts/fetch_data.sh` and
verified against the independent original-feed hash in `docs/data-handoff.md`.
The local builder produced 12,538 products / 136,040 SKUs in 79.405 s with
1,592,279,040 bytes peak RSS. The feed catalogue date is `2026-11-25 14:12`.
Build revision was `dfa7b8c`; the completed generation is
`data/.index-uttfm2ic`, owned by this checkout, with canonical links under `data/index/`.
No other worker's workspace or symlink-only transfer is used.

| Local file | Observed SHA-256 |
| --- | --- |
| `data/feed.xml` (also matches independently supplied expected hash) | `27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148` |
| `data/index/products.json` | `f59dc02ce25f843b2b735a3ab2ff0526926881ad0d3c98549cce9da64d21f4ab` |
| `data/index/search.sqlite3` | `68f6deaae6e917a30c1e9ddffeb55a0606e08544b29d4f10b3d57925c89b04c6` |
| `data/index/metadata.json` | `6904ed95dfbdd71235b5675798930afdc71b1334f34481f4a5659725f30e6247` |

The final diagnostic used the Python block above, adding a `gc.callbacks`
observer around the cases and printing the bound verdict for every case. The
observer measured collections; it did not disable, freeze or trigger GC.
Five raw trace latencies after one warmup, all in milliseconds:

| Query / filter | Warmup | Five measured calls | Results |
| --- | ---: | --- | --- |
| `ноутбук` / include Dell Technologies | 149.911 | 22.635, 6.137, 29.102, 25.937, 10.368 | Exactly Dell laptop SKU 532884 |
| `ноутбук` / include IRU | 5.969 | 11.929, 5.212, 5.340, 26.044, 19.078 | Exactly IRU laptop SKU 125344; no desktop 68844 |
| `антивирус` / hardware | 142.878 | 16.238, 49.346, 24.059, 46.839, 29.780 | Empty list; result_count 0 and shortage note |
| `антивирус` / exclude Kaspersky | 502.257 | 447.884, 492.455, **2310.498**, 516.348, 514.345 | Four relevant non-Kaspersky families |
| `сервер` / software | 7.772 | 32.563, 27.865, 7.771, 7.667, 13.236 | Empty list; honest scope shortage |
| `ПО для сервера` / software | 174.814 | 106.307, 191.437, 81.981, 154.191, 107.150 | Four relevant software families |

A1's specified full-index cases are all below 1 s, including their warmups.
The notebook keys are `url:https://store.softline.ru/dell/pro14-5653-532884/`
and `url:https://store.softline.ru/iru/491028-125344/`. Antivirus exclusion yields
`group:437421`, `group:164360`, `group:192868`, `group:193420`; explicit server
software yields `group:126832`, `group:168603`, `group:16940`, `group:182531`.

The broad exclusion case still has a tail-latency limitation. Its diagnostic
included an observed generation-2 collection lasting **1846.313 ms**. Earlier
uninstrumented five-call trials recorded 1458.330, 1948.517 and 5587.454 ms spikes;
these are retained here rather than discarded as outliers. The final diagnostic
ran alongside the repository check, with 40,791.189 ms index-load/tool startup
excluded from query timings. An earlier run without a concurrent local check
also had a spike, so this is not attributed solely to test contention.

Lead decision #6220 accepts A2's bounded relevant retrieval with these raw spikes
disclosed. Shared catalogue-heap/GC work is separately assigned to **T-1603**
(full-feed maximum target below 1.5 s). This change does not alter GC policy or
claim that all broad filtered searches meet a 1 s maximum. The strict 1 s
assertion in the reproducer applies to A1; A2's broader cases print their raw
latencies and `all_calls_under_1s` verdict.

Final validation on main `80eafee` merged into this branch:

- `uv run --offline --no-sync pytest -q tests/test_agent_tools_filters.py tests/test_agent_tools.py`:
  **93 passed**, including fixture trace-latency bounds and unchanged nonsense padding.
- Direct callers: `tests/test_agent_verify.py` and `tests/test_agent_vendor_alias_docs.py`
  passed with the tool tests (235 tests before the two graph-once cases were added;
  those two additional cases also passed separately and in the complete check).
- `bash scripts/check.sh`: Ruff clean; **8,197 passed** in **536.98 s**, exit 0.
- AST source comparison against `origin/main` confirms that only
  `test_kind_filter_and_limit` and `test_filtered_retrieval_expands_only_as_needed`
  changed in the existing `tests/test_agent_tools.py`.
