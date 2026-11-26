"""Synthetic public controls and opt-in, seeded full-catalogue paired profiling.

One-shot: PYTHONHASHSEED=0 uv run --offline --no-sync python
tests/test_normalization_work_reuse.py --phase before (then --phase after).
Raw full responses and manifests remain ignored under data/normalization-profile.
"""

import argparse
import cProfile
import csv
import gzip
import hashlib
import importlib
import importlib.util
import json
import os
import platform
import pstats
import resource
import subprocess
import sys
import time
import tracemalloc
from copy import deepcopy
from pathlib import Path

import pytest

norm = importlib.import_module("search.normalize")


@pytest.mark.parametrize("text,expected", [
    ("ЁЖ\u00a0ＣＳＰ５．００．０３!", "еж csp 5.00.03"),
    ("Е\u0308лка—v12,03,004 / ２０２９", "елка v 12.03.004 2029"),
    ("Astra Аstra İ ß ١٢.٠٣", "astra аstra i ss ١٢.٠٣"),
    ("\x00\ud800CSP5.01\U0001f680", "csp 5.01"),
    ("", ""),
])
def test_a2_public_unicode_attached_versions_and_changed_values(text, expected):
    for _ in range(3):
        assert norm.normalize(text) == expected
        assert norm.compact(text) == expected.replace(" ", "")
    assert norm.normalize(text + " 2031") == (expected + " 2031").strip()
    assert norm.normalize(text) == expected


def test_a2_layout_transliteration_and_errors_after_reuse():
    for _ in range(3):
        assert norm.normalize(norm.correct_layout("фыекф дштгч")) == "astra linux"
        assert norm.correct_layout("CSP5.01", "en_to_ru") == "сы з5ю01".replace(" ", "")
        assert norm.transliterate("Ёж CSP5.01") == "ezh csp 5.01"
        assert norm.transliterate("shch 5.01", "en_to_ru") == "щ 5.01"
        for function in (norm.correct_layout, norm.transliterate):
            with pytest.raises(ValueError, match="direction must be"):
                function("CSP5.01", "invalid")


def test_a2_unhashable_string_subclass_keeps_public_semantics():
    class Unhashable(str):
        __hash__ = None

    assert norm.normalize(Unhashable("Ёж CSP5.009")) == "еж csp 5.009"
    assert norm.compact(Unhashable("Ёж CSP5.009")) == "ежcsp5.009"


def test_a1_a2_entry_count_and_large_unique_input_retention_are_bounded():
    norm._normalize_cached.cache_clear()
    norm._compact_cached.cache_clear()
    for i in range(norm._NORMALIZE_CACHE_SIZE + 17):
        assert norm.normalize(f"Ёж{i}") == f"еж{i}"
        assert norm.compact(f"Ёж{i}") == f"еж{i}"
    assert norm._normalize_cached.cache_info().currsize == norm._NORMALIZE_CACHE_SIZE
    assert norm._compact_cached.cache_info().currsize == norm._COMPACT_CACHE_SIZE
    before = [f.cache_info() for f in (norm._normalize_cached, norm._compact_cached)]
    for i in range(41):
        text = "Ё—" * (norm._MAX_CACHE_TEXT_LENGTH + i) + "CSP5.009"
        expected = "е " * (norm._MAX_CACHE_TEXT_LENGTH + i) + "csp 5.009"
        assert norm.normalize(text) == expected
        assert norm.compact(text) == expected.replace(" ", "")
    assert before == [f.cache_info() for f in (norm._normalize_cached, norm._compact_cached)]
    # Exactly at the length bound is eligible; a changed string cannot reuse its value.
    text = "A" * norm._MAX_CACHE_TEXT_LENGTH
    assert norm.normalize(text) == text.lower()
    assert norm.normalize(text[:-1] + "B") == text[:-1].lower() + "b"


def test_a1_repeated_content_avoids_transform_work(monkeypatch):
    norm._normalize_cached.cache_clear()
    norm._compact_cached.cache_clear()
    original = norm.unicodedata.normalize
    seen = []

    def counted(form, text):
        seen.append(text)
        return original(form, text)

    monkeypatch.setattr(norm.unicodedata, "normalize", counted)
    for text in ("Ёж CSP5.009", "Ёж CSP5.009", "Ёж CSP6.009", "Ёж CSP5.009"):
        assert norm.compact(text) == norm.normalize(text).replace(" ", "")
    assert seen == ["Ёж CSP5.009", "Ёж CSP6.009"]


def test_a2_disjoint_catalogue_nested_mutation_and_changed_source():
    from search.models import Product, Variant
    from search.rank import search
    from search.suggest import clear_cache, suggest

    def product(key, name, version):
        return Product(key, name, variants=[Variant(
            key, f"{name} {version}", f"https://example.test/{key}", price=17,
            params=[{"name": "Версия", "value": version, "unit": None}],
            raw_fields={"synthetic": ["original"]},
        )])

    a = [product("synthetic:a", "Nebula Quartz", "7.009")]
    b = [product("synthetic:b", "Nebula Cobalt", "8.004")]
    original = deepcopy(a)
    expected = search("Nebula Quartz 7.009", a)
    returned = search("Nebula Quartz 7.009", a)
    returned["results"][0]["variants"][0]["params"][0]["value"] = "corrupted"
    returned["results"][0]["variants"][0]["raw_fields"]["synthetic"].clear()
    assert search("Nebula Cobalt 8.004", b)["results"][0]["product_key"] == "synthetic:b"
    assert search("Nebula Quartz 7.009", a) == expected
    assert a == original
    clear_cache()
    first = suggest("Nebula Quartz", a)
    assert first["products"][0]["product_key"] == "synthetic:a"
    first["products"].clear()
    assert suggest("Nebula Quartz", a)["products"]
    a[0].name = "Nebula Cobalt"
    a[0].variants[0].name = "Nebula Cobalt 8.004"
    a[0].variants[0].params[0]["value"] = "8.004"
    a[0].variants[0].price = 29
    clear_cache()  # Existing suggest snapshot protocol after an in-place edit.
    card = search("Nebula Cobalt 8.004", a)["results"][0]
    assert card["name"] == "Nebula Cobalt" and card["price"] == 29
    assert card["constraint_status"]["version"] == "match"
    assert suggest("Nebula Cobalt", a)["products"][0]["price"] == 29


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False)


def cache_info(module):
    return {name: getattr(module, name).cache_info()._asdict()
            for name in ("_normalize_cached", "_compact_cached") if hasattr(module, name)}


def timed(function):
    wall, cpu = time.perf_counter_ns(), time.process_time_ns()
    value = function()
    return value, {"wall_ms": (time.perf_counter_ns() - wall) / 1e6,
                   "cpu_ms": (time.process_time_ns() - cpu) / 1e6}


def measure(phase, root):
    assert os.environ.get("PYTHONHASHSEED") == "0", "Run with PYTHONHASHSEED=0"
    # Install the saved baseline before importing any consumer of its functions.
    path = root / "normalize_before.py" if phase == "before" else Path("src/search/normalize.py")
    spec = importlib.util.spec_from_file_location("search.normalize", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules["search.normalize"] = module
    spec.loader.exec_module(module)
    from search.build import load_products
    from search.rank import search
    from search.suggest import _CACHE, clear_cache, suggest
    from search.understand import _match

    source_paths = sorted(Path("src/search").glob("*.py"))
    source_paths += sorted(p for p in Path("knowledge").glob("*") if p.is_file())
    source_paths += [Path(__file__), Path("data/eval/queries.csv"), root / "normalize_before.py",
                     root / "prior-report.json", root / "expected.json", Path("uv.lock")]
    sources = {str(p): digest(p) for p in source_paths}
    expected = json.loads((root / "expected.json").read_text())
    observed = {name: digest(root / (name if name == "feed.xml" else "index/" + name))
                for name in expected}
    assert expected == observed
    prior = json.loads((root / "prior-report.json").read_text())
    queries = prior["queries"]
    assert len(queries) == len(set(queries)) == 38
    products, load = timed(lambda: load_products(root / "index"))
    assert len(products) == 12538 and sum(len(p.variants) for p in products) == 136040
    clear_cache()
    cache_start = cache_info(module)
    startup_payload, startup = timed(lambda: suggest("аст", products))
    cache_startup = cache_info(module)
    rss_startup = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    payloads, first = {}, {}
    for query in queries:
        payloads[query], first[query] = timed(lambda q=query: suggest(q, products))
    repeated = []
    for _ in range(3):
        for query in queries:
            value, sample = timed(lambda q=query: suggest(q, products))
            assert value == payloads[query]
            repeated.append(sample)
    cache_first = cache_info(module)
    # Separate instrumented resolver pass follows T1214's reset/warmup protocol.
    for vocabulary in _CACHE.values():
        vocabulary.resolutions.clear()
    _match.cache_clear()
    profile = cProfile.Profile()
    profile.enable()
    for query in queries:
        assert suggest(query, products) == payloads[query]
    profile.disable()
    profile.dump_stats(str(root / f"{phase}.prof"))
    rows = [{"file": k[0], "line": k[1], "function": k[2], "calls": v[1],
             "self_s": v[2], "cumulative_s": v[3]}
            for k, v in pstats.Stats(profile).stats.items()]
    with Path("data/eval/queries.csv").open() as stream:
        dev = [(r["query_id"], r["query"]) for r in csv.DictReader(stream) if r["split"] == "dev"]
    assert len(dev) == 466
    dev_samples = []
    with gzip.open(root / f"{phase}-dev.jsonl.gz", "wt", encoding="utf-8") as stream:
        for number, (query_id, query) in enumerate(dev, 1):
            response, sample = timed(lambda q=query: search(q, products, root / "index"))
            stream.write(canonical({"query_id": query_id, "response": response}) + "\n")
            dev_samples.append(sample)
            if number % 50 == 0:
                print(f"{phase} DEV {number}/466", flush=True)
    assert sources == {str(p): digest(p) for p in source_paths}
    assert observed == {name: digest(root / (name if name == "feed.xml" else "index/" + name))
                        for name in expected}
    result = {"phase": phase, "status": "measured", "python": platform.python_version(),
              "machine": platform.platform(), "python_hash_seed": "0", "source_sha256": sources,
              "revision": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
              "normalization_sha256": digest(path), "expected_sha256": expected,
              "observed_sha256": observed, "queries": queries, "load": load,
              "cold_vocabulary": startup, "startup_payload": startup_payload,
              "first_use": first, "repeated": repeated, "payloads": payloads,
              "profile_rows": rows, "dev_samples": dev_samples,
              "cache_initial": cache_start, "cache_after_startup": cache_startup,
              "cache_after_first_use": cache_first, "cache_after_dev": cache_info(module),
              "peak_rss_bytes_after_startup": rss_startup,
              "peak_rss_bytes_after_dev": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    # Separate allocation experiment, after all timings; never prefill timed queries.
    for name in ("_normalize_cached", "_compact_cached"):
        if hasattr(module, name):
            getattr(module, name).cache_clear()
    tracemalloc.start()
    for _ in range(2):
        for product in products:
            for text in (product.name, product.vendor):
                module.normalize(text)
                module.compact(text)
    result["isolated_source_text_cache_bytes"], result["isolated_source_text_peak_bytes"] = (
        tracemalloc.get_traced_memory())
    tracemalloc.stop()
    (root / f"{phase}.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(f"{phase} measured and raw payloads retained", flush=True)


def write_report(root):
    before, after = [json.loads((root / f"{phase}.json").read_text())
                     for phase in ("before", "after")]
    assert before["source_sha256"] == after["source_sha256"]
    for key in ("machine", "python", "python_hash_seed", "expected_sha256", "queries",
                "payloads", "startup_payload"):
        assert before[key] == after[key], key
    pairs = {q: {"before": before["payloads"][q], "after": after["payloads"][q]}
             for q in before["queries"]}
    (root / "suggest-payload-pairs.json").write_text(json.dumps(pairs, ensure_ascii=False))
    count = 0
    with gzip.open(root / "before-dev.jsonl.gz", "rt") as left, gzip.open(
        root / "after-dev.jsonl.gz", "rt"
    ) as right:
        for a, b in zip(left, right, strict=True):
            assert json.loads(a) == json.loads(b), count
            count += 1
    assert count == 466
    artifacts = [p for p in root.iterdir() if p.is_file() and p.name != "manifest.json"]
    manifest = {p.name: digest(p) for p in artifacts}
    (root / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    report = {"status": "measured", "scope": "Component only; no HTTP or AC8 pass claim",
              "catalogue_products": 12538, "catalogue_variants": 136040,
              "source_date": "2026-11-25", "expected_sha256": after["expected_sha256"],
              "python_hash_seed": "0", "source_sha256": after["source_sha256"],
              "method": "Fresh process per arm; same 38 T1214 ordered queries; cold аст warmup; "
              "three repeated rounds; separate resolver profile; 466 DEV full search responses. "
              "No benchmark prepopulation; separate post-timing source-text allocation experiment.",
              "suggest_full_payload_pairs_equal": 38, "dev_full_payload_pairs_equal": count,
              "artifact_root": str(root.resolve()), "artifact_sha256": manifest,
              "manifest_sha256": digest(root / "manifest.json")}
    for phase, result in (("before", before), ("after", after)):
        excluded = {"payloads", "startup_payload", "source_sha256", "profile_rows"}
        report[phase] = {k: v for k, v in result.items() if k not in excluded}
        report[phase]["profile_rows"] = sorted(result["profile_rows"],
                                               key=lambda r: -r["cumulative_s"])[:30]
    Path("reports/normalization-profile.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase", choices=["before", "after"], required=True)
    parser.add_argument("--root", type=Path, default=Path("data/normalization-profile"))
    args = parser.parse_args()
    measure(args.phase, args.root)
    if args.phase == "after":
        write_report(args.root)
