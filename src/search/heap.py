"""Keep a loaded catalogue's long-lived objects out of cyclic-GC traversal.

A full catalogue is millions of tracked containers (products, variants,
parameters, warmed vocabularies) that live as long as the server. Every
generation-2 collection traverses all of them, so a request whose allocations
trigger one pauses for seconds (docs/heap.md). Frozen objects stay alive and
reference counted; only the cycle detector skips them. GC stays enabled with
its thresholds unchanged for everything allocated afterwards.
"""

import gc
import json
import os
import sys
from argparse import ArgumentParser
from collections.abc import Iterator
from contextlib import contextmanager
from math import ceil
from statistics import median
from threading import Lock
from time import perf_counter, thread_time

_lock = Lock()
_settled = 0


def settle_long_lived() -> int:
    """Collect garbage, then freeze every surviving tracked object.

    Call once a snapshot is loaded and warmed; collecting first keeps existing
    garbage out of the permanent generation. Pair every call with
    ``release_long_lived`` when that snapshot is discarded. Returns the number
    of frozen objects.
    """
    global _settled
    with _lock:
        gc.collect()
        gc.freeze()
        _settled += 1
        return gc.get_freeze_count()


def release_long_lived() -> None:
    """Undo one settle; the last one returns frozen objects to the oldest generation.

    The cycle detector never examines frozen objects, so without this a
    discarded app (app -> router -> endpoint closure -> app) and the catalogue
    it holds would stay in memory for the rest of the process. While another
    settled snapshot is still served, its objects stay frozen until it ends.
    """
    global _settled
    with _lock:
        if _settled == 0:
            raise RuntimeError("release_long_lived() without a matching settle_long_lived()")
        _settled -= 1
        if _settled == 0:
            gc.unfreeze()


@contextmanager
def gc_pauses() -> Iterator[list[tuple[int, float, float]]]:
    """Record (generation, wall ms, thread CPU ms) for each collection in the block.

    Measures through ``gc.callbacks``; it observes collections, never prevents them.
    CPU time excludes waiting for a core, so it stays comparable on a loaded host.
    """
    pauses: list[tuple[int, float, float]] = []
    started: list[tuple[float, float]] = []

    def observe(phase, info):
        if phase == "start":
            started.append((perf_counter(), thread_time()))
        elif started:
            wall, cpu = started.pop()
            pauses.append((
                info["generation"], (perf_counter() - wall) * 1000, (thread_time() - cpu) * 1000,
            ))

    gc.callbacks.append(observe)
    try:
        yield pauses
    finally:
        gc.callbacks.remove(observe)


def _summary(values: list[float]) -> dict[str, float]:
    ordered = sorted(values)
    return {
        "p50": round(median(ordered), 3),
        # Nearest rank: the smallest value at least 95% of calls do not exceed.
        "p95": ordered[ceil(0.95 * len(ordered)) - 1],
        "max": ordered[-1],
    }


def measure_search_catalog(tools, query, filters, *, calls=30, warm=3, settle=True) -> dict:
    """Time consecutive warm ``CatalogTools.search_catalog`` calls with their GC pauses.

    Latency is the tool trace's own ``latency_ms``; pauses come from ``gc_pauses``.
    """
    for _ in range(warm):
        tools.search_catalog(query, filters)
    clock, cpu_clock = perf_counter(), thread_time()
    frozen = settle_long_lived() if settle else 0
    settling = {
        "wall": round((perf_counter() - clock) * 1000, 3),
        "cpu": round((thread_time() - cpu_clock) * 1000, 3),
    }
    latencies, cpu, per_call = [], [], []
    try:
        with gc_pauses() as pauses:
            for _ in range(calls):
                seen, started = len(pauses), thread_time()
                tools.search_catalog(query, filters)
                cpu.append(round((thread_time() - started) * 1000, 3))
                latencies.append(round(tools.calls[-1].latency_ms, 3))
                per_call.append(round(sum(wall for _, wall, _ in pauses[seen:]), 3))
    finally:
        if settle:
            release_long_lived()
    generations = {}
    for generation in range(3):
        own = [(wall, used) for g, wall, used in pauses if g == generation]
        generations[str(generation)] = {
            "collections": len(own),
            "total_ms": round(sum(wall for wall, _ in own), 3),
            "max_ms": round(max((wall for wall, _ in own), default=0.0), 3),
            "cpu_total_ms": round(sum(used for _, used in own), 3),
            "cpu_max_ms": round(max((used for _, used in own), default=0.0), 3),
        }
    return {
        "query": query,
        "filters": filters,
        "settled": settle,
        "frozen_objects": frozen,
        "settle_ms": settling,
        "gc_enabled": gc.isenabled(),
        "gc_threshold": list(gc.get_threshold()),
        "warm_calls": warm,
        "calls": calls,
        "latency_ms": _summary(latencies),
        "cpu_ms": _summary(cpu),
        "latencies_ms": latencies,
        "cpu_ms_per_call": cpu,
        "gc_pause_ms_per_call": per_call,
        "gc": generations,
    }


def _parser() -> ArgumentParser:
    parser = ArgumentParser(description="Measure warm agent catalogue calls and GC pauses.")
    parser.add_argument("--index", required=True, help="Index directory or products.json")
    parser.add_argument("--knowledge", default="knowledge")
    parser.add_argument("--query", default="антивирус кроме Kaspersky")
    parser.add_argument("--exclude", action="append", default=None,
                        help="vendors_exclude entry (repeatable; default Kaspersky)")
    parser.add_argument("--calls", type=int, default=30)
    parser.add_argument("--warm", type=int, default=3)
    parser.add_argument("--no-settle", dest="settle", action="store_false",
                        help="Measure without settle_long_lived() (the 'before' state)")
    return parser


def main(argv: list[str] | None = None) -> None:
    from search import project_path
    from search.agent.tools import CatalogTools
    from search.build import load_products

    args = _parser().parse_args(argv)
    path = project_path(args.index)
    products = load_products(path)
    index = (path if path.is_dir() else path.parent).resolve()
    tools = CatalogTools(
        products,
        index_dir=index if (index / "search.sqlite3").is_file() else None,
        knowledge_dir=project_path(args.knowledge),
    )
    load = os.getloadavg()
    report = measure_search_catalog(
        tools, args.query, {"vendors_exclude": args.exclude or ["Kaspersky"]},
        calls=args.calls, warm=args.warm, settle=args.settle,
    )
    report.update(
        products=len(products),
        skus=sum(len(p.variants) for p in products),
        python=sys.version.split()[0],
        cpu_count=os.cpu_count(),
        # Wall latency includes waiting for a core; the 1-minute load shows contention.
        load_average_before=[round(x, 2) for x in load],
        load_average_after=[round(x, 2) for x in os.getloadavg()],
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
