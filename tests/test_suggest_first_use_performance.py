"""Bounded suggestion optimization controls and reproducible full-feed profiling.

Run directly with --phase before/after. Raw measurements stay in ignored data/;
fixture and synthetic tests never constitute full-catalogue latency evidence.
"""

import argparse
import cProfile
import hashlib
import importlib.util
import json
import os
import platform
import pstats
import subprocess
from copy import deepcopy
from pathlib import Path
from time import perf_counter_ns

import pytest

from search.bench import SUGGEST_QUERIES, _stats
from search.build import load_products
from search.feed import parse_feed
from search.models import Product, Variant
from search.normalize import correct_layout
from search.suggest import clear_cache, suggest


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


@pytest.fixture(scope="module")
def catalog():
    return parse_feed(Path(__file__).parent / "fixtures/feed_sample.xml")


@pytest.mark.parametrize("query", NOVEL)
def test_a1_novel_first_use_payload_matches_repeated_and_fresh_snapshot(catalog, query):
    clear_cache()
    first = suggest(query, catalog)
    assert suggest(query, catalog) == first
    # A new sequence is a separate snapshot even with identical catalogue rows.
    assert suggest(query, tuple(catalog)) == first
    unsupported = query in NOVEL[6:12]
    if unsupported:
        assert first == {"queries": [], "categories": [], "products": []}
    else:
        assert len(first["products"]) == 1
        card = first["products"][0]
        product = next(p for p in catalog if p.product_key == card["product_key"])
        assert card["name"] == product.name
        assert any(
            (card["price"], card["url"], card["picture"])
            == (v.price, v.url, v.picture or product.picture)
            for v in product.variants
        )
        for source in card["sources"]:
            assert source["source"] and source["date"] and source["verified_by"]


def synthetic_knowledge(directory, scope="Synthetic first-use regression"):
    # Explicitly synthetic controls; never production knowledge or feed evidence.
    (directory / "aliases.yaml").write_text(
        "schema_version: 1\nentries:\n"
        "  - type: alias\n    source: Nebula Suite\n    target: family:Nebula Suite\n"
        "    direction: source_to_target\n    source_url: catalog\n"
        "    verified_on: '2026-11-26'\n    verified_by: synthetic-test\n"
        f"    evidence_status: proposed\n    scope: {scope}\n    note: Synthetic test\n"
    )


def synthetic_product(snapshot, name="Nebula Suite Team (Командный)", key="synthetic:team"):
    return Product(
        key,
        name,
        category_ids=[snapshot],
        category_path=[f"Synthetic {snapshot}"],
        variants=[
            Variant(
                f"{snapshot}-{users}",
                name,
                f"https://example.test/{snapshot}/{users}",
                price=None if users == 2 else 71,
                available=True,
                picture=f"https://example.test/{snapshot}/{users}.png",
                params=[{"name": "К-во пользователей", "value": str(users), "unit": None}],
            )
            for users in (2, 7)
        ],
    )


def test_a2_interleaved_disjoint_and_same_key_catalogs(tmp_path):
    synthetic_knowledge(tmp_path)
    a = [synthetic_product("A")]
    b = [synthetic_product("B", "Nebula Suite Basic", "synthetic:basic")]
    c = [synthetic_product("C")]
    originals = deepcopy((a, b, c))
    for products in (a, b, c, a, c, b):
        response = suggest("Nebula Suite Командный", products, tmp_path)
        if products is b:
            assert response == {"queries": [], "categories": [], "products": []}
        else:
            assert response["products"][0]["url"] == products[0].variants[1].url
            assert response["categories"][0]["category_id"] == products[0].category_ids[0]
    assert (a, b, c) == originals


def test_a2_nested_mutation_clear_cache_and_knowledge_rewrite(tmp_path):
    synthetic_knowledge(tmp_path)
    products = [synthetic_product("A")]
    query = "Nebula Suite Командный"
    expected = suggest(query, products, tmp_path)
    changed = suggest(query, products, tmp_path)
    changed["products"][0]["sources"][0]["scope"] = "Caller mutation"
    changed["queries"][0]["sources"].append({"source": "Caller mutation"})
    changed["categories"][0]["name"] = "Caller mutation"
    changed["products"].clear()
    assert suggest(query, products, tmp_path) == expected
    synthetic_knowledge(tmp_path, "Synthetic revised evidence at the same directory")
    current = suggest(query, products, tmp_path)
    assert current["products"][0]["sources"][0]["scope"].startswith("Synthetic revised")
    assert expected["products"][0]["sources"][0]["scope"] == "Synthetic first-use regression"
    products[0].variants[0].price = 93
    products[0].variants[0].url = "https://example.test/changed"
    clear_cache()  # Documented protocol after in-place catalogue mutation.
    assert suggest(query, products, tmp_path)["products"][0]["price"] == 71
    products[0].variants[1].price = 99
    clear_cache()
    assert suggest(query, products, tmp_path)["products"][0]["url"].endswith("/changed")
    products[0].name = "Nebula Suite Basic"
    clear_cache()
    assert suggest(query, products, tmp_path) == {"queries": [], "categories": [], "products": []}


def test_a2_alternating_raw_constraints_limits_and_nullable_sku_fields(tmp_path):
    synthetic_knowledge(tmp_path)
    products = [synthetic_product("A")]
    for users, limit in [(2, 1), (7, 8), (2, 8), (7, 1), (2, 0), (7, 8)]:
        query = f"Nebula Suite Командный на {users} пользователей"
        response = suggest(query, products, tmp_path, limit=limit)
        assert all(len(group) <= limit for group in response.values())
        if limit:
            card = response["products"][0]
            variant = products[0].variants[users == 7]
            assert (card["price"], card["url"], card["picture"]) == (
                variant.price,
                variant.url,
                variant.picture,
            )


def test_a1_failed_audit_cannot_retain_success(tmp_path, monkeypatch):
    monkeypatch.setenv("PYTHONHASHSEED", "0")
    (tmp_path / "expected.json").write_text("{}")
    (tmp_path / "before.json").write_text('{"status": "measured", "payloads": {}}')
    with pytest.raises(AssertionError):
        measure("before", tmp_path)
    result = json.loads((tmp_path / "before.json").read_text())
    assert result["status"] == "failed"
    assert "payloads" not in result


@pytest.mark.parametrize("seed", [None, "1"])
def test_a1_measurement_requires_fixed_hash_seed(tmp_path, monkeypatch, seed):
    if seed is None:
        monkeypatch.delenv("PYTHONHASHSEED", raising=False)
    else:
        monkeypatch.setenv("PYTHONHASHSEED", seed)
    with pytest.raises(AssertionError, match="PYTHONHASHSEED=0"):
        measure("before", tmp_path)
    assert json.loads((tmp_path / "before.json").read_text())["status"] == "failed"


def _measure(phase, root):
    import search.suggest as current

    assert os.environ.get("PYTHONHASHSEED") == "0", "Run with PYTHONHASHSEED=0"
    expected = json.loads((root / "expected.json").read_text())
    observed = {name: digest(root / name) for name in expected}
    assert expected == observed and set(expected) == {
        "feed.xml",
        "index/products.json",
        "index/search.sqlite3",
        "index/metadata.json",
    }
    assert digest(root / "T1149-audit.json") == (
        "745456975700527092a1abc66dc14083f4afb401287e96c11e35793338f51478"
    )
    baseline_path = root / "suggest_before.py"
    module = module_at(baseline_path) if phase == "before" else current
    source_paths = sorted(Path("src/search").glob("*.py")) + sorted(Path("knowledge").glob("*"))
    source_paths += [
        Path(__file__),
        baseline_path,
        root / "expected.json",
        root / "T1149-audit.json",
    ]
    source_paths = [p for p in source_paths if p.is_file()]
    sources = {str(p): digest(p) for p in source_paths}
    old = json.loads((root / "T1149-audit.json").read_text())
    audit = old["unique_identity_fallback_first_use"]["queries"]
    assert len(audit) == len(set(audit)) == 13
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
        {
            "file": k[0],
            "line": k[1],
            "function": k[2],
            "calls": v[1],
            "self_seconds": v[2],
            "cumulative_seconds": v[3],
        }
        for k, v in sorted(stats.stats.items(), key=lambda item: item[1][3], reverse=True)[:25]
    ]
    assert sources == {str(p): digest(p) for p in source_paths}
    assert observed == {name: digest(root / name) for name in expected}
    result = {
        "status": "measured",
        "phase": phase,
        "revision": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "python": platform.python_version(),
        "python_hash_seed": os.environ["PYTHONHASHSEED"],
        "machine": platform.platform(),
        "catalogue_products": len(products),
        "catalogue_variants": 136040,
        "expected_sha256": expected,
        "observed_sha256": observed,
        "source_sha256": sources,
        "inputs_unchanged": True,
        "queries": queries,
        "audit_queries": audit,
        "novel_queries": NOVEL,
        "load_ms": load_ms,
        "vocabulary_cold_ms": startup_ms,
        "startup_payload": startup_payload,
        "first_use_ms": first,
        "audit_first_use": _stats([first[q] for q in audit]),
        "novel_first_use": _stats([first[q] for q in NOVEL]),
        "repeated": {**_stats(repeated), "samples_ms": repeated},
        "payloads": payloads,
        "separate_instrumented_pass_hotspots": hotspots,
    }
    if phase == "after":
        before = json.loads((root / "before.json").read_text())
        assert before["status"] == "measured"
        assert before["source_sha256"] == sources
        assert before["machine"] == result["machine"] and before["python"] == result["python"]
        assert before["python_hash_seed"] == result["python_hash_seed"] == "0"
        assert before["queries"] == queries
        assert before["payloads"] == payloads
        assert before["startup_payload"] == startup_payload
        assert before["expected_sha256"] == expected
        pairs = {q: {"before": before["payloads"][q], "after": payloads[q]} for q in queries}
        (root / "payload-pairs.json").write_text(json.dumps(pairs, ensure_ascii=False, indent=2))
    (root / f"{phase}.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(
        json.dumps(
            {
                "phase": phase,
                "load_ms": load_ms,
                "startup_ms": startup_ms,
                "audit": result["audit_first_use"],
                "novel": result["novel_first_use"],
            }
        )
    )


def measure(phase, root):
    destination = root / f"{phase}.json"
    destination.write_text('{"status": "running"}\n')
    try:
        _measure(phase, root)
    except Exception as error:
        destination.write_text(json.dumps({"status": "failed", "error": str(error)}) + "\n")
        raise


def write_report(root):
    before = json.loads((root / "before.json").read_text())
    after = json.loads((root / "after.json").read_text())
    assert before["status"] == after["status"] == "measured"
    assert before["payloads"] == after["payloads"]
    artifacts = [
        "before.json",
        "after.json",
        "payload-pairs.json",
        "before.prof",
        "after.prof",
        "suggest_before.py",
        "expected.json",
        "T1149-audit.json",
    ]
    manifest = {name: digest(root / name) for name in artifacts}
    (root / "sha256-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    total = before["separate_instrumented_pass_hotspots"][0]["cumulative_seconds"]
    understand_time = next(
        row["cumulative_seconds"]
        for row in before["separate_instrumented_pass_hotspots"]
        if row["function"] == "understand"
    )
    report = {
        "status": "scoped_no_gain",
        "production_changed": False,
        "speedup_claimed": False,
        "reason": (
            "Complete-query understanding dominates; no safe material optimization in suggest.py."
        ),
        "scope": (
            "In-process component only; not HTTP, headline evaluation or an AC8 first-use pass."
        ),
        "revision": after["revision"],
        "machine": after["machine"],
        "python": after["python"],
        "python_hash_seed": after["python_hash_seed"],
        "catalogue": {
            "products": 12538,
            "variants": 136040,
            "source_date": "2026-11-25",
            "source": "SPEC supplied Mindbox feed; producer R1001, handoff lead message 2272",
        },
        "expected_sha256": after["expected_sha256"],
        "observed_sha256": after["observed_sha256"],
        "source_sha256": after["source_sha256"],
        "inputs_unchanged_within_and_between_phases": before["source_sha256"]
        == after["source_sha256"],
        "method": (
            "Fresh process per phase with PYTHONHASHSEED=0, same ordered inputs, "
            "cold vocabulary via аст; "
            "unique calls then three repeated rounds. Separate instrumented pass clears "
            "resolver and match caches; its times excluded from latency statistics. "
            "No held-out evaluation queries read."
        ),
        "queries": after["queries"],
        "original_audit_queries": after["audit_queries"],
        "novel_queries": after["novel_queries"],
        "exact_payload_pairs": len(after["payloads"]),
        "payload_parity": True,
        "before": {
            key: before[key]
            for key in (
                "load_ms",
                "vocabulary_cold_ms",
                "audit_first_use",
                "novel_first_use",
                "repeated",
            )
        },
        "after": {
            key: after[key]
            for key in (
                "load_ms",
                "vocabulary_cold_ms",
                "audit_first_use",
                "novel_first_use",
                "repeated",
            )
        },
        "audit_first_use_mean_after_over_before": after["audit_first_use"]["mean_ms"]
        / before["audit_first_use"]["mean_ms"],
        "hotspot_understand_fraction": understand_time / total,
        "before_instrumented_hotspots": before["separate_instrumented_pass_hotspots"],
        "after_instrumented_hotspots": after["separate_instrumented_pass_hotspots"],
        "decision": (
            "Do not add selected-SKU memoization: all work outside resolution is only the "
            "remaining fraction of the profile. Do not narrow parser inputs: doing so can "
            "change family/absence, alias, category, fuzzy and layout evidence."
        ),
        "proposal": (
            "Parser-owned immutable snapshot metadata should reuse normalized names/vendors "
            "and sourced family membership. Key by catalog snapshot and knowledge stamp, "
            "bound retained snapshots and pure transform caches, invalidate on "
            "clear_cache/in-place edit policy, and copy mutable entity evidence on return. "
            "Re-run this paired audit before claiming first-use improvement. Lead assigned "
            "separate T1239 pure normalization reuse; family membership needs its own scope."
        ),
        "artifact_root": str(root.resolve()),
        "artifact_sha256": manifest,
        "manifest_sha256": digest(root / "sha256-manifest.json"),
        "reproduce": [
            "PYTHONHASHSEED=0 uv run --offline --no-sync python "
            "tests/test_suggest_first_use_performance.py --phase before",
            "PYTHONHASHSEED=0 uv run --offline --no-sync python "
            "tests/test_suggest_first_use_performance.py --phase after",
        ],
    }
    Path("reports/suggestion-first-use-profile.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--phase", choices=["before", "after"], required=True)
    parser.add_argument("--root", type=Path, default=Path("data/first-use-profile"))
    args = parser.parse_args()
    measure(args.phase, args.root)
    if args.phase == "after":
        write_report(args.root)
