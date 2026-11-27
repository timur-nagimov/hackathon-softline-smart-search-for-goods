"""rank.search scores light records and builds full cards only for returned products.

The pytest checks are cheap fixture invariants. Two one-shot commands produce the
evidence in docs/rank-lazy-cards.md; they compare against a saved baseline rank.py:

    uv run --offline --no-sync python tests/test_rank_lazy_cards.py compare \
        --baseline-rank BASELINE.py [--index FULL_INDEX] --output REPORT.json
    uv run --offline --no-sync python tests/test_rank_lazy_cards.py measure \
        --baseline-rank BASELINE.py --index FULL_INDEX --output REPORT.json
"""

import argparse
import csv
import gc
import hashlib
import importlib.util
import json
import platform
import sys
import time
import tracemalloc
from copy import deepcopy
from functools import partial
from itertools import product as combinations
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from search import project_path, rank
from search.api import create_app
from search.feed import parse_feed
from search.models import Product, Variant

FIXTURE = "tests/fixtures/feed_sample.xml"
# SPEC §1.2: the ten organiser queries, then the eight further stress queries of
# docs/spec/feed-profile.md §7 (data/eval/manifest.json "stress_discrepancy").
ORGANISER = [
    "astra linux", "Microsoft Office для дома и бизнеса", "kaspersky small office security",
    "крипто про csp 5.0", "anydesk", "кибер бэкап", "сканер-вс", "мтс", "max patrol", "365",
    "сервер", "ноутбук", "антивирус", "офис", "винда", "антивирь", "мдаемон", "астра линукс",
]
# Our own inputs: exclusions, editions, versions, terms, seats, platforms, add-on roles,
# hardware families and parts, unavailable identities, typos and empty or junk text.
PROBES = [
    "антивирус кроме Kaspersky", "антивирус без касперского", "Kaspersky", "сервер dell",
    "rack-сервер", "серверы", "купить сервер", "шасси для сервера", "блок питания для сервера",
    "память для сервера", "маршрутизатор", "роутер", "ноутбук lenovo", "рабочая станция",
    "Microsoft Office 2021 для дома и бизнеса", "office standard edition",
    "Windows Server 2022 Standard на 16 ядер",
    "Kaspersky Endpoint Security для бизнеса Стандартный на 25 устройств на 1 год",
    "крипто про csp 5.0 новая на 1 год", "Astra Linux Special Edition на 2 года",
    "антивирус для linux", "мс офис кроме 2016", "dr.web на 3 пк продление",
    "anydesk без дополнительных подключений", "anydesk additional connection",
    "Microsoft 365 Business Premium", "ьшскщыщае", "фотошоп", "1с бухгалтерия",
    "офис для дома на 5 пользователей", "nonexistent qzxv product 2027", "", "   ", "!!!",
]
EXTRA_LIMITS = (0, 1, 4, 25)
MEASURED = ("антивирус кроме Kaspersky", "сервер")


@pytest.fixture(scope="module")
def catalog():
    return parse_feed(project_path(FIXTURE))


def canonical(response) -> str:
    return json.dumps(response, ensure_ascii=False, allow_nan=False)


def sample(catalog, query, **kwargs):
    return rank.search(query, catalog, knowledge_dir=project_path("knowledge"), **kwargs)


@pytest.mark.parametrize("query", ["astra linux", "кибер бэкап", "мтс", "сервер",
                                   "антивирус кроме Kaspersky",
                                   "Microsoft Office 2021 для дома и бизнеса", "nonexistent qzxv",
                                   "шасси для сервера", ""])
def test_a1_returned_cards_are_a_prefix_of_every_ranked_representative(catalog, query):
    """Lazy cards equal the eager ranking: every representative carded, then cut."""
    everything = sample(catalog, query, limit=len(catalog) + 1)
    cards = everything["results"]
    assert len({card["product_key"] for card in cards}) == len(cards)
    # The eager order, family collapse and counts, read back from full cards.
    assert cards == sorted(cards, key=lambda c: (-c["relevant"], -c["score"], c["product_key"]))
    families = [card["family_identity"]["key"] for card in cards if "family_identity" in card]
    assert len(families) == len(set(families))
    assert everything["relevant_count"] == sum(card["relevant"] for card in cards)
    for card in cards:
        assert card["score"] == sum(card["score_components"].values())
        assert card["selected_sku"] == (card["variants"][0]["sku"] if card["variants"] else None)
    if diversity := everything.get("family_diversity"):
        assert diversity["suitable_family_count"] == sum(
            card["relevant"] and all(v == "match" for v in card["constraint_status"].values())
            for card in cards
        )
    for limit in (0, 10):
        response = sample(catalog, query, limit=limit)
        count = max(4, limit) if query else limit
        assert canonical(response) == canonical({**everything, "results": cards[:count]})


@pytest.mark.parametrize("query", ["сервер", "антивирус кроме Kaspersky", "Kaspersky",
                                   "nonexistent qzxv"])
def test_a1_a2_full_cards_sku_lists_and_selection_only_for_needed_products(
    catalog, monkeypatch, query
):
    calls = {"card": 0, "to_dict": 0, "evidence": 0, "select": 0}

    def counted(name, function):
        def wrapper(*args, **kwargs):
            calls[name] += 1
            return function(*args, **kwargs)
        return wrapper

    monkeypatch.setattr(rank, "_card", counted("card", rank._card))
    monkeypatch.setattr(Variant, "to_dict", counted("to_dict", Variant.to_dict))
    monkeypatch.setattr(rank, "_variant_evidence", counted("evidence", rank._variant_evidence))
    monkeypatch.setattr(rank, "_select_variants", counted("select", rank._select_variants))
    response = sample(catalog, query, limit=4)
    seen = dict(calls)
    returned = response["results"]
    assert seen["card"] == len(returned) == 4
    assert seen["to_dict"] == sum(len(c["variants"]) for c in returned)
    # Ordered SKU lists exist only for returned relevant cards; every other product
    # relevant before family collapse evaluates its SKUs once, for the score.
    assert seen["select"] == sum(c["relevant"] for c in returned)
    everything = sample(catalog, query, limit=len(catalog) + 1)
    suppressed = everything.get("family_diversity", {}).get("suppressed_configurations", 0)
    assert seen["evidence"] == everything["relevant_count"] + suppressed + seen["select"]


def test_a1_fallback_score_matches_the_first_fallback_sku():
    """The fallback score needs no ordered SKU list, for every stock/price shape."""
    shapes = list(combinations([True, False], [None, 5.0, 70.0]))
    for size in range(4):
        for chosen in combinations(shapes, repeat=size):
            variants = [Variant(f"s{n}", "SKU", "https://example.test", price=price,
                                available=available)
                        for n, (available, price) in enumerate(reversed(chosen))]
            product = Product("synthetic:shape", "Shape", variants=variants)
            ordered = sorted(variants, key=rank._fallback_order)
            first = ordered[0] if ordered else None
            expected = (2.0 if first and first.available else 0.0) + (
                1.0 if first and first.price else 0.0
            )
            assert rank._fallback_score(product) == expected
            assert (min(variants, key=rank._fallback_order) if variants else None) is first


@pytest.mark.parametrize(("constraints", "query"), [
    ({}, ""),
    ({}, "anydesk additional connection"),
    ({"version": "5.0", "duration_months": 12, "license_type": "new"}, "csp 5.0 без продления"),
    ({"users": 25, "os": ["Linux"], "edition": "standard edition"}, "не upgrade"),
])
def test_a1_scored_sku_is_the_first_of_the_card_order(catalog, constraints, query):
    for product in catalog:
        variants, status = rank._select_variants(product, constraints, query)
        selected, scored = rank._first_variant(product, constraints, query)
        assert selected is (variants[0] if variants else None)
        assert scored == status


def peak_containers(function):
    """Peak net GC-tracked containers during one call, sampled at every call/return.

    The collector is paused only inside the measured call, so the young-generation
    count is the number of containers allocated and still alive since it began.
    """
    peak = 0

    def observe(frame, event, arg):
        nonlocal peak
        peak = max(peak, gc.get_count()[0])

    gc.collect()
    enabled = gc.isenabled()
    gc.disable()
    sys.setprofile(observe)
    try:
        result = function()
    finally:
        sys.setprofile(None)
        if enabled:
            gc.enable()
    return peak, result


def test_a2_live_scoring_state_is_one_record_per_product(monkeypatch):
    """Fallback-only search keeps about one tuple per product, not a card each."""
    catalog = [
        Product(f"synthetic:{n:04d}", f"Synthetic Item {n}", vendor="Vendor",
                category_ids=[str(n % 7)], variants=[
                    Variant(f"{n}-a", "A", "https://example.test/a", price=10.0 + n,
                            available=bool(n % 2)),
                    Variant(f"{n}-b", "B", "https://example.test/b"),
                ])
        for n in range(3000)
    ]
    understanding = rank.understand("zzqv", catalog, project_path("knowledge"))
    monkeypatch.setattr(rank, "understand", lambda *args: deepcopy(understanding))
    rank.search("zzqv", catalog)  # warm the bounded text caches first
    peak, response = peak_containers(lambda: rank.search("zzqv", catalog))
    assert response["relevant_count"] == 0 and len(response["results"]) == 10
    # The eager design kept a card dict, its component/status dicts and four lists
    # per product (> 7 containers each); light records are one tuple per product.
    assert peak < 1.5 * len(catalog), peak


def test_a1_comparison_reports_byte_differences(catalog):
    queries = [("probe", "сервер"), ("probe", "anydesk")]

    def shifted(*args, **kwargs):
        response = rank.search(*args, **kwargs)
        response["results"] = response["results"][1:]
        return response

    with served(catalog, None) as client:
        same = compare_search(rank.search, rank.search, client, queries)
        changed = compare_search(rank.search, shifted, client, queries)
        limits = compare_limits(rank.search, shifted, client.app.state.products, None,
                                queries[:1])
    assert same["count"] == 2 and same["differences"] == []
    assert [row["query"] for row in changed["differences"]] == ["сервер", "anydesk"]
    assert limits["count"] == 4 and len(limits["differences"]) == 4


# One-shot evidence commands (not collected by pytest).


def load_baseline(path):
    spec = importlib.util.spec_from_file_location("baseline_rank", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def corpus():
    """Frozen v1 dev queries, the SPEC organiser/stress queries, SKU cases and probes."""
    with project_path("data/eval/queries.csv").open(encoding="utf-8") as stream:
        rows = [("dev", row["query"]) for row in csv.DictReader(stream) if row["split"] == "dev"]
    assert len(rows) == 466
    with project_path("data/eval/sku_constraints.csv").open(encoding="utf-8") as stream:
        rows += [("sku", row["query"]) for row in csv.DictReader(stream)]
    return rows + [("organiser", q) for q in ORGANISER] + [("probe", q) for q in PROBES]


def served(products, index):
    """The real app over the fixture snapshot or a built index directory."""
    return TestClient(create_app(products=products) if index is None
                      else create_app(index_dir=index))


def compare_search(before, after, client, queries):
    """Byte-compare public /search bodies; only the app's search function differs."""
    differences, combined = [], hashlib.sha256()
    original = client.app.state.search
    try:
        for source, query in queries:
            bodies = []
            for function in (before, after):
                client.app.state.search = function
                response = client.get("/search", params={"q": query})
                assert response.status_code == 200, (query, response.status_code)
                bodies.append(response.content)
            combined.update(hashlib.sha256(bodies[0]).digest())
            if bodies[0] != bodies[1]:
                differences.append({"source": source, "query": query})
    finally:
        client.app.state.search = original
    return {"count": len(queries), "differences": differences,
            "before_bodies_sha256": combined.hexdigest()}


def compare_limits(before, after, products, index, queries):
    """Direct rank.search payloads at limits the endpoint never asks for."""
    differences = []
    for (source, query), limit in combinations(queries, EXTRA_LIMITS):
        left = canonical(before(query, products, index, project_path("knowledge"), limit))
        right = canonical(after(query, products, index, project_path("knowledge"), limit))
        if left != right:
            differences.append({"source": source, "query": query, "limit": limit})
    return {"count": len(queries) * len(EXTRA_LIMITS), "differences": differences}


def run_compare(args):
    baseline = load_baseline(args.baseline_rank)
    queries = corpus()
    report = {"baseline_rank_sha256": digest(args.baseline_rank),
              "candidate_rank_sha256": digest(project_path("src/search/rank.py")),
              "python": sys.version, "queries": {
                  source: sum(row[0] == source for row in queries)
                  for source in ("dev", "sku", "organiser", "probe")}}
    catalogs = [("fixture", parse_feed(project_path(FIXTURE)), None)]
    if args.index:
        catalogs.append(("full", None, args.index))
        report["index_sha256"] = {name: digest(args.index / name) for name in
                                  ("products.json", "search.sqlite3", "metadata.json")}
    total = 0
    for label, products, index in catalogs:
        started = time.perf_counter()
        with served(products, index) as client:
            served_products = client.app.state.products
            section = report[label] = {
                "products": len(served_products),
                "variants": sum(len(p.variants) for p in served_products),
                "search_endpoint": compare_search(baseline.search, rank.search, client, queries),
                # Every query at extra limits on the fixture; the full feed repeats
                # the organiser, SKU and probe queries there.
                "direct_limits": compare_limits(
                    baseline.search, rank.search, served_products, client.app.state.index,
                    queries if index is None else [row for row in queries if row[0] != "dev"],
                ),
            }
        section["seconds"] = round(time.perf_counter() - started, 1)
        for part in ("search_endpoint", "direct_limits"):
            total += len(section[part]["differences"])
            print(label, part, section[part]["count"], "compared,",
                  len(section[part]["differences"]), "differences", flush=True)
    report["differences"] = total
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    return total


def containers(value):
    if isinstance(value, dict):
        return 1 + sum(containers(item) for item in value.values())
    if isinstance(value, list | tuple):
        return 1 + sum(containers(item) for item in value)
    return 0


def peak_bytes(function):
    gc.collect()
    tracemalloc.start()
    try:
        base = tracemalloc.get_traced_memory()[0]
        result = function()
        current, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    return peak - base, current - base, result


def summary(samples):
    ordered = sorted(samples)
    return {"median_ms": round(ordered[len(ordered) // 2], 1),
            "p95_ms": round(ordered[max(0, -(-len(ordered) * 95 // 100) - 1)], 1),
            "min_ms": round(ordered[0], 1), "count": len(ordered)}


def run_measure(args):
    from search.build import load_products
    from search.heap import release_long_lived, settle_long_lived
    from search.understand import understand

    baseline = load_baseline(args.baseline_rank)
    knowledge = project_path("knowledge")
    products = load_products(args.index)
    arms = {"before": baseline, "after": rank}
    prepared = {query: understand(query, products, knowledge) for query in MEASURED}

    def whole(arm, query):
        return lambda: arms[arm].search(query, products, args.index, knowledge)

    def own(arm, query):
        # understand() precomputed: a fresh copy is made before the clock starts.
        copy = deepcopy(prepared[query])
        module = arms[arm]

        def call():
            original, module.understand = module.understand, lambda *a, **k: copy
            try:
                return module.search(query, products, args.index, knowledge)
            finally:
                module.understand = original
        return call

    for query in MEASURED:
        reference = canonical(whole("before", query)())
        for arm in arms:
            for _ in range(args.warm):
                assert canonical(whole(arm, query)()) == reference
                assert canonical(own(arm, query)()) == reference
    frozen = settle_long_lived()
    report = {"baseline_rank_sha256": digest(args.baseline_rank),
              "candidate_rank_sha256": digest(project_path("src/search/rank.py")),
              "index_sha256": {name: digest(Path(args.index) / name) for name in
                               ("products.json", "search.sqlite3", "metadata.json")},
              "python": sys.version, "platform": platform.platform(),
              "products": len(products), "variants": sum(len(p.variants) for p in products),
              "settled_objects": frozen, "gc_threshold": gc.get_threshold(),
              "calls": args.calls, "warm": args.warm, "queries": {}}
    try:
        cpu = {(query, kind, arm): [] for query in MEASURED for kind in ("own", "whole")
               for arm in arms}
        for repetition in range(args.calls):
            order = ["before", "after"] if repetition % 2 == 0 else ["after", "before"]
            for query in MEASURED:
                for kind, make in (("own", own), ("whole", whole)):
                    for arm in order:
                        call = make(arm, query)
                        start = time.thread_time_ns()
                        call()
                        cpu[query, kind, arm].append((time.thread_time_ns() - start) / 1e6)
            print(f"cpu round {repetition + 1}/{args.calls}", flush=True)
        for query in MEASURED:
            alone = partial(understand, query, products, knowledge)
            floor_containers, _ = peak_containers(alone)
            floor_bytes, _, _ = peak_bytes(alone)
            row = report["queries"][query] = {"understand_alone": {
                "peak_containers": floor_containers, "peak_traced_bytes": floor_bytes,
            }}
            for kind, make in (("own", own), ("whole", whole)):
                for arm in arms:
                    containers_peak, response = peak_containers(make(arm, query))
                    bytes_peak, retained, _ = peak_bytes(make(arm, query))
                    row[f"{kind}_{arm}"] = {
                        "cpu": summary(cpu[query, kind, arm]),
                        "peak_containers": containers_peak,
                        "peak_traced_bytes": bytes_peak,
                        "response_containers": containers(response),
                        "response_traced_bytes": retained,
                        # Own calls start with understand() done, so beyond the
                        # response this is what rank itself keeps alive at once.
                        "containers_beyond_response": containers_peak - containers(response),
                        "response_skus": sum(len(card["variants"])
                                             for card in response["results"]),
                        "response_json_bytes": len(canonical(response).encode()),
                    }
                before, after = row[f"{kind}_before"], row[f"{kind}_after"]
                row[f"{kind}_ratio"] = {
                    key: round(before[key] / after[key], 2) if after[key] > 0 else None
                    for key in ("peak_containers", "peak_traced_bytes",
                                "containers_beyond_response")
                }
                row[f"{kind}_ratio"]["cpu_median"] = round(
                    before["cpu"]["median_ms"] / after["cpu"]["median_ms"], 2)
            print(query, json.dumps({k: v for k, v in row.items() if k.endswith("ratio")}),
                  flush=True)
    finally:
        release_long_lived()
    Path(args.output).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["compare", "measure"])
    parser.add_argument("--baseline-rank", type=Path, required=True)
    parser.add_argument("--index", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--calls", type=int, default=11)
    parser.add_argument("--warm", type=int, default=2)
    args = parser.parse_args()
    if args.command == "compare":
        sys.exit(1 if run_compare(args) else 0)
    if args.index is None:
        parser.error("measure needs --index")
    run_measure(args)


if __name__ == "__main__":
    main()
