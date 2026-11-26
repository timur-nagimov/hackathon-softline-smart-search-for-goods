"""Reproducible in-process warmed latency measurements; no network or server.

Run ``uv run python -m search.bench --index data/index --output data/bench.json``.
The catalogue hash and counts identify the measured data; fixture measurements
must never be presented as full-feed results. Cold startup is reported separately.
"""

import argparse
import hashlib
import json
import math
import platform
import statistics
import sys
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter_ns

from search import project_path
from search.build import load_products
from search.catalog_audit import _load_cli_index
from search.suggest import clear_cache, suggest

SUGGEST_QUERIES = (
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
    "maxpatrol vm",
)
SEARCH_QUERIES = (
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
    "неизвестный товар zzqx",
)

# Stable local dependency inventory; scope and maintenance rules are documented in
# docs/audits/benchmark-provenance.md. Includes API enrichment dependencies without
# changing the component calls timed below.
IMPLEMENTATION_FILES = (
    "__init__.py",
    "bench.py",
    "build.py",
    "catalog_audit.py",
    "feed.py",
    "knowledge.py",
    "models.py",
    "normalize.py",
    "rank.py",
    "suggest.py",
    "understand.py",
    "recommend.py",
    "badges.py",
)
KNOWLEDGE_FILES = ("aliases.yaml", "intents.yaml", "relations.yaml", "promos.json", "prices.json")


def _sha256(path: Path) -> str | None:
    """Hash actual bytes; optional missing inputs have no digest."""
    if not path.is_file():
        return None
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _stats(samples: list[float]) -> dict:
    ordered = sorted(samples)
    return {
        "samples": len(samples),
        "p50_ms": statistics.median(ordered),
        "p95_ms": ordered[math.ceil(len(ordered) * 0.95) - 1],
        "max_ms": ordered[-1],
        "mean_ms": statistics.mean(ordered),
    }


def measure(call: Callable, queries: tuple[str, ...], iterations: int, warmup: int) -> dict:
    """Nearest-rank p95 of complete calls; warmup is excluded from measured samples."""
    if iterations < 1 or warmup < 1 or not queries:
        raise ValueError("iterations, warmup and query count must be positive")
    start = perf_counter_ns()
    call(queries[0])
    cold_ms = (perf_counter_ns() - start) / 1_000_000
    for _ in range(warmup):
        for query in queries:
            call(query)
    samples = {q: [] for q in queries}
    for _ in range(iterations):
        for query in queries:
            start = perf_counter_ns()
            call(query)
            samples[query].append((perf_counter_ns() - start) / 1_000_000)
    return {
        "status": "measured",
        "cold_first_call_ms": cold_ms,
        **_stats([value for values in samples.values() for value in values]),
        "per_query": {q: {**_stats(values), "samples_ms": values} for q, values in samples.items()},
    }


def benchmark(
    index: str | Path,
    *,
    iterations: int = 20,
    warmup: int = 2,
    knowledge_dir: str | Path = "knowledge",
) -> dict:
    """Measure actual catalogue, including search when the ranking module is installed."""
    path = Path(index).resolve()
    products_file = path / "products.json" if path.is_dir() else path
    products = load_products(path)
    if not products:
        raise ValueError("benchmark requires a nonempty catalogue")
    digest = _sha256(products_file)
    knowledge = project_path(knowledge_dir)
    knowledge_hashes = {name: _sha256(knowledge / name) for name in KNOWLEDGE_FILES}
    sqlite_path = products_file.parent / "search.sqlite3"
    sqlite_digest = _sha256(sqlite_path)
    metadata_path = products_file.parent / "metadata.json"
    metadata = json.loads(metadata_path.read_text()) if metadata_path.is_file() else None
    clear_cache()
    report = {
        "schema_version": 1,
        "measured_at": datetime.now(UTC).isoformat(),
        "method": "perf_counter_ns; sequential complete calls; nearest-rank p95; warmed process",
        "machine": {
            "platform": platform.platform(),
            "machine": platform.machine(),
            "processor": platform.processor(),
            "python": sys.version,
        },
        "catalogue": {
            "path": str(products_file),
            "sha256": digest,
            "products": len(products),
            "variants": sum(len(p.variants) for p in products),
            "build_metadata": metadata,
            "sqlite": {
                "path": str(sqlite_path.resolve()),
                "status": "present" if sqlite_digest is not None else "absent",
                "sha256": sqlite_digest,
            },
        },
        "knowledge_sha256": knowledge_hashes,
        "implementation_sha256": {
            name: _sha256(Path(__file__).with_name(name)) for name in IMPLEMENTATION_FILES
        },
        "config": {
            "iterations": iterations,
            "warmup_rounds": warmup,
            "suggest_limit": 8,
            "search_limit": 10,
            "suggest_queries": list(SUGGEST_QUERIES),
            "search_queries": list(SEARCH_QUERIES),
        },
        "suggest": measure(
            lambda q: suggest(q, products, knowledge_dir), SUGGEST_QUERIES, iterations, warmup
        ),
    }
    # Ranking is owned independently. Never substitute a fake search or fixture latency.
    try:
        from search.rank import search
    except ModuleNotFoundError as exc:
        if exc.name != "search.rank":
            raise
        report["search"] = {"status": "unavailable", "reason": "search.rank is not installed"}
    else:
        report["search"] = measure(
            lambda q: search(
                q, products, index_dir=products_file.parent, knowledge_dir=knowledge_dir, limit=10
            ),
            SEARCH_QUERIES,
            iterations,
            warmup,
        )
    return report


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index", type=Path, default=project_path("data/index"))
    parser.add_argument("--knowledge-dir", type=Path, default=project_path("knowledge"))
    parser.add_argument("--iterations", type=int, default=20)
    parser.add_argument("--warmup", type=int, default=2)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    if args.iterations < 1 or args.warmup < 1:
        parser.error("--iterations and --warmup must be positive")
    products, _ = _load_cli_index(parser, args.index)
    if not products:
        parser.error(f"invalid index {str(args.index)!r}: benchmark requires a nonempty catalogue")
    del products
    report = benchmark(
        args.index, iterations=args.iterations, warmup=args.warmup, knowledge_dir=args.knowledge_dir
    )
    encoded = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(encoded + "\n", encoding="utf-8")
    print(encoded)


if __name__ == "__main__":
    main()
