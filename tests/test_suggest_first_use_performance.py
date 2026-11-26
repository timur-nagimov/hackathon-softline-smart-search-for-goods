"""Bounded suggestion optimization controls and reproducible full-feed profiling.

Run directly with --phase before/after. Raw measurements stay in ignored data/;
fixture and synthetic tests never constitute full-catalogue latency evidence.
"""

import argparse
import cProfile
import hashlib
import importlib.util
import json
import platform
import pstats
import subprocess
from pathlib import Path
from time import perf_counter_ns

from search.bench import SUGGEST_QUERIES, _stats
from search.build import load_products
from search.normalize import correct_layout


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def module_at(path):
    spec = importlib.util.spec_from_file_location("suggest_baseline", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


NOVEL = [
    "Microsoft 365 бизнес стандарт новая лицензия на 7 пользователей",
    "Microsoft 365 Personal new license for 3 users",
    "Microsoft 365 Business Basic for 11 users",
    "Microsoft Office для дома и бизнеса 2024 на 6 пользователей",
    "КриптоПро CSP 5.0 на 7 пользователей",
    "КриптоПро CSP 4.0 на 3 пользователей",
    "Microsoft 365 Business Platinum",
    "Microsoft 365 Personal Extra",
    "Microsoft Office для дома и бизнеса 2022",
    "Astra Linux 2023 Common edtion",
    "AnyDesk Ultra Extra",
    "MDaemon Alien Suite",
    correct_layout("Microsoft 365 Personal new license for 3 users", "en_to_ru"),
]


def measure(phase, root):
    import search.suggest as current

    expected = json.loads((root / "expected.json").read_text())
    observed = {name: digest(root / name) for name in expected}
    assert expected == observed and len(expected) == 4
    baseline_path = root / "suggest_before.py"
    module = module_at(baseline_path) if phase == "before" else current
    source_paths = sorted(Path("src/search").glob("*.py")) + sorted(Path("knowledge").glob("*"))
    source_paths += [Path(__file__), baseline_path]
    source_paths = [p for p in source_paths if p.is_file()]
    sources = {str(p): digest(p) for p in source_paths}
    old = json.loads((root / "T1149-audit.json").read_text())
    audit = old["unique_identity_fallback_first_use"]["queries"]
    queries = list(dict.fromkeys([*audit, *NOVEL, *SUGGEST_QUERIES]))
    start = perf_counter_ns()
    products = load_products(root / "index")
    load_ms = (perf_counter_ns() - start) / 1e6
    assert len(products) == 12538 and sum(len(p.variants) for p in products) == 136040
    module.clear_cache()
    start = perf_counter_ns()
    startup_payload = module.suggest("аст", products)
    startup_ms = (perf_counter_ns() - start) / 1e6
    first, payloads = {}, {}
    for query in queries:
        start = perf_counter_ns()
        payloads[query] = module.suggest(query, products)
        first[query] = (perf_counter_ns() - start) / 1e6
    repeated = []
    for _ in range(3):
        for query in queries:
            start = perf_counter_ns()
            assert module.suggest(query, products) == payloads[query]
            repeated.append((perf_counter_ns() - start) / 1e6)
    # Instrument a separate pass; these samples are excluded from latency claims.
    from search.understand import _match

    for vocab in module._CACHE.values():
        vocab.resolutions.clear()
    _match.cache_clear()
    profile = cProfile.Profile()
    profile.enable()
    for query in queries:
        assert module.suggest(query, products) == payloads[query]
    profile.disable()
    profile.dump_stats(str(root / f"{phase}.prof"))
    stats = pstats.Stats(profile)
    hotspots = [
        {"file": k[0], "line": k[1], "function": k[2], "calls": v[1],
         "self_seconds": v[2], "cumulative_seconds": v[3]}
        for k, v in sorted(stats.stats.items(), key=lambda item: item[1][3], reverse=True)[:25]
    ]
    assert sources == {str(p): digest(p) for p in source_paths}
    assert observed == {name: digest(root / name) for name in expected}
    result = {
        "phase": phase, "revision": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True).strip(),
        "python": platform.python_version(), "machine": platform.platform(),
        "catalogue_products": len(products), "catalogue_variants": 136040,
        "expected_sha256": expected, "observed_sha256": observed,
        "source_sha256": sources, "inputs_unchanged": True,
        "queries": queries, "audit_queries": audit, "novel_queries": NOVEL,
        "load_ms": load_ms, "vocabulary_cold_ms": startup_ms,
        "startup_payload": startup_payload, "first_use_ms": first,
        "audit_first_use": _stats([first[q] for q in audit]),
        "novel_first_use": _stats([first[q] for q in NOVEL]),
        "repeated": {**_stats(repeated), "samples_ms": repeated},
        "payloads": payloads, "separate_instrumented_pass_hotspots": hotspots,
    }
    (root / f"{phase}.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    if phase == "after":
        before = json.loads((root / "before.json").read_text())
        assert before["queries"] == queries
        assert before["payloads"] == payloads
        assert before["startup_payload"] == startup_payload
        assert before["expected_sha256"] == expected
        pairs = {q: {"before": before["payloads"][q], "after": payloads[q]} for q in queries}
        (root / "payload-pairs.json").write_text(json.dumps(pairs, ensure_ascii=False, indent=2))
    print(json.dumps({"phase": phase, "load_ms": load_ms, "startup_ms": startup_ms,
                      "audit": result["audit_first_use"], "novel": result["novel_first_use"]}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--phase", choices=["before", "after"], required=True)
    parser.add_argument("--root", type=Path, default=Path("data/first-use-profile"))
    args = parser.parse_args()
    measure(args.phase, args.root)
