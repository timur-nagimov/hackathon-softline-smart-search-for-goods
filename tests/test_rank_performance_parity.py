"""Public search regressions and an opt-in full-catalog paired measurement command.

Synthetic catalogues below test isolation, never full-feed performance. Run this file
directly with --baseline-rank and --index to reproduce the owned profile report.
"""

import argparse
import cProfile
import csv
import gzip
import hashlib
import importlib.util
import json
import math
import platform
import pstats
import resource
import subprocess
import sys
import time
from copy import deepcopy
from pathlib import Path

import pytest

from search import rank
from search.build import load_products
from search.models import Product, Variant

MANUAL = [
    "антивирь", "офис", "винда", "сервер", "astra linux", "anydesk",
    "крипто про csp 5.0", "Microsoft Excel 2021", "крипто про csp 5.0 новая на 1 год",
    "неизвестный zyxqv",
]


def synthetic_product(key="synthetic:vault", name="Synthetic Vault", version="7.3"):
    return Product(key, name, variants=[
        Variant("wrong", f"{name} 6.2 2025", "https://example.test/wrong", price=1,
                available=True),
        Variant("right", f"{name} {version} 2027 на 7 пользователей на 2 года новая Linux",
                "https://example.test/right", price=90,
                params=[{"name": "Версия", "value": "не определено", "unit": None}],
                raw_fields={"nested": ["original"]}),
    ])


def test_a1_unconstrained_public_search_avoids_unused_sku_normalization(monkeypatch):
    product = synthetic_product()
    original = rank.normalize
    seen = []

    def counted(text):
        seen.append(text)
        return original(text)

    monkeypatch.setattr(rank, "normalize", counted)
    response = rank.search(product.name, [product])
    card = response["results"][0]
    assert response["understanding"]["constraints"] == {}
    assert card["relevant"] and card["constraint_status"] == {}
    assert [v["sku"] for v in card["variants"]] == ["wrong", "right"]
    assert card["selected_sku"] == "wrong" and card["price"] == 1
    assert not any(v.name in seen for v in product.variants)


@pytest.mark.parametrize("suffix,expected", [
    ("7.3", {"version": "match"}),
    ("2027", {"year": "match"}),
    ("7.3 2027 на 7 пользователей на 2 года новая лицензия на Linux", {
        "version": "match", "year": "match", "users": "match",
        "duration_months": "match", "license_type": "match", "os": "match",
    }),
])
def test_a2_constrained_public_search_still_selects_identity_and_purchase(suffix, expected):
    product = synthetic_product()
    before = deepcopy(product)
    # Alternate unconstrained/constrained calls: the fast path cannot carry state.
    rank.search(product.name, [product])
    card = rank.search(f"{product.name} {suffix}", [product])["results"][0]
    assert card["selected_sku"] == "right"
    assert card["constraint_status"] == expected
    assert card["price"] == 90 and card["url"].endswith("/right")
    assert product == before


def test_a2_interleaved_disjoint_catalogs_changed_inputs_and_response_isolation():
    first = [synthetic_product()]
    second = [synthetic_product("synthetic:other", "Synthetic Other", "8.4")]
    original = deepcopy(first)
    expected = rank.search("Synthetic Vault 7.3", first)
    returned = rank.search("Synthetic Vault 7.3", first)
    returned["results"][0]["variants"][0]["params"][0]["value"] = "corrupted"
    returned["results"][0]["variants"][0]["raw_fields"]["nested"].append("corrupted")
    assert rank.search("Synthetic Other 8.4", second)["results"][0]["product_key"] == (
        "synthetic:other"
    )
    assert rank.search("Synthetic Vault 7.3", first) == expected
    assert first == original
    # Same object/key, changed nested evidence, stock and price must be read anew.
    first[0].variants[0].name = "Synthetic Vault 7.3"
    first[0].variants[0].price = 3
    changed = rank.search("Synthetic Vault 7.3", first)["results"][0]
    assert changed["selected_sku"] == "wrong" and changed["price"] == 3
    assert changed["constraint_status"] == {"version": "match"}


def test_a2_json_only_fallback_and_unavailable_identity(tmp_path):
    products = [synthetic_product()]
    (tmp_path / "products.json").write_text(json.dumps([p.to_dict() for p in products]))
    loaded = load_products(tmp_path)
    for query in ("Synthetic Vault", "Synthetic Vault 7.3", "unseen qzxv"):
        assert rank.search(query, loaded, tmp_path) == rank.search(query, loaded)
    assert not (tmp_path / "search.sqlite3").exists()


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def canonical(response):
    # No measurement-only fields occur in rank.search; compare the entire payload.
    return json.dumps(response, ensure_ascii=False, sort_keys=True, allow_nan=False)


def stats(samples):
    ordered = sorted(samples)
    return {"count": len(samples), "p95_ms": ordered[math.ceil(.95 * len(samples)) - 1],
            "mean_ms": sum(samples) / len(samples), "samples_ms": samples}


def verify_raw_pair(before_path, after_path, expected):
    """Read durable artifacts independently; incomplete captures cannot pass."""
    count = 0
    with gzip.open(before_path, "rt", encoding="utf-8") as before, gzip.open(
        after_path, "rt", encoding="utf-8"
    ) as after:
        for row, left_line, right_line in zip(expected, before, after, strict=True):
            left, right = json.loads(left_line), json.loads(right_line)
            assert left["query_id"] == right["query_id"] == row["query_id"]
            left_payload, right_payload = canonical(left["response"]), canonical(right["response"])
            assert left_payload == right_payload
            assert hashlib.sha256(left_payload.encode()).hexdigest() == row["response_sha256"]
            count += 1
    return count


@pytest.mark.parametrize("control", ["equal", "changed", "empty", "extra"])
def test_a1_raw_capture_verification_rejects_changed_and_incomplete_controls(tmp_path, control):
    # Synthetic artifact controls, not full-feed measurement evidence.
    payload = {"query": "synthetic", "results": [{"selected_sku": "correct"}]}
    expected = [{"query_id": "synthetic", "response_sha256":
                 hashlib.sha256(canonical(payload).encode()).hexdigest()}]
    before, after = tmp_path / "before.gz", tmp_path / "after.gz"
    row = canonical({"query_id": "synthetic", "response": payload}) + "\n"
    with gzip.open(before, "wt", encoding="utf-8") as stream:
        stream.write(row)
    with gzip.open(after, "wt", encoding="utf-8") as stream:
        if control == "changed":
            stream.write(row.replace("correct", "wrong"))
        elif control == "extra":
            stream.write(row + row)
        elif control == "equal":
            stream.write(row)
    if control == "equal":
        assert verify_raw_pair(before, after, expected) == 1
    else:
        with pytest.raises((AssertionError, ValueError)):
            verify_raw_pair(before, after, expected)


def profile_rows(function, products, index):
    profile = cProfile.Profile()
    profile.enable()
    for query in MANUAL:
        function(query, products, index)
    profile.disable()
    rows = []
    for (filename, line, name), (primitive, calls, own, cumulative, _) in (
        pstats.Stats(profile).stats.items()
    ):
        rows.append({"function": f"{Path(filename).name}:{line}:{name}", "calls": calls,
                     "primitive_calls": primitive, "own_s": own, "cumulative_s": cumulative})
    return sorted(rows, key=lambda row: -row["cumulative_s"])[:30]


def run_profile():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline-rank", type=Path, required=True)
    parser.add_argument("--index", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("reports/search-profile.json"))
    args = parser.parse_args()
    # A failed/empty rerun must not leave a previous successful report in place.
    args.output.write_text(json.dumps({"status": "running"}) + "\n")
    spec = importlib.util.spec_from_file_location("baseline_rank", args.baseline_rank)
    baseline = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(baseline)
    tracked = subprocess.check_output(
        ["git", "ls-files", "src/search", "knowledge", "data/eval", "uv.lock",
         "tests/test_rank_performance_parity.py"], text=True
    ).splitlines()
    # Include the harness before its first commit too.
    tracked = sorted(set(tracked + [__file__]))
    inputs_before = {name: digest(name) for name in tracked}
    source = args.index.parent
    expected = json.loads((source / "expected.json").read_text())
    observed = {name: digest(source / name) for name in expected}
    assert observed == expected
    products = load_products(args.index)
    assert len(products) == 12538 and sum(len(p.variants) for p in products) == 136040
    functions = {"before": baseline.search, "after": rank.search}
    for function in functions.values():
        for query in MANUAL:
            function(query, products, args.index)
    wall = {key: [] for key in functions}
    cpu = {key: [] for key in functions}
    query_samples = {key: {query: [] for query in MANUAL} for key in functions}
    for repetition in range(7):
        # Same ordered 10-query batch per arm; alternate arm order to limit drift.
        order = ["before", "after"] if repetition % 2 == 0 else ["after", "before"]
        for key in order:
            for query in MANUAL:
                start_wall, start_cpu = time.perf_counter_ns(), time.process_time_ns()
                functions[key](query, products, args.index)
                elapsed_cpu = (time.process_time_ns() - start_cpu) / 1e6
                elapsed_wall = (time.perf_counter_ns() - start_wall) / 1e6
                wall[key].append(elapsed_wall)
                cpu[key].append(elapsed_cpu)
                query_samples[key][query].append(elapsed_wall)
        print(f"timing round {repetition + 1}/7", flush=True)
    profiles = {key: profile_rows(function, products, args.index)
                for key, function in functions.items()}
    # Only read dev query text/IDs; held-out labels and queries are not evaluated.
    with Path("data/eval/queries.csv").open() as stream:
        queries = [(row["query_id"], row["query"]) for row in csv.DictReader(stream)
                   if row["split"] == "dev"]
    assert len(queries) == 466
    parity = []
    for number, (query_id, query) in enumerate(queries, 1):
        before = canonical(baseline.search(query, products, args.index))
        after = canonical(rank.search(query, products, args.index))
        assert before == after, query_id
        parity.append({"query_id": query_id, "equal": True,
                       "response_sha256": hashlib.sha256(before.encode()).hexdigest()})
        if number % 50 == 0:
            print(f"exact dev parity {number}/466", flush=True)
    json_only = []
    for query in MANUAL:
        before = canonical(baseline.search(query, products))
        after = canonical(rank.search(query, products))
        assert before == after, query
        json_only.append({"query": query, "equal": True})
    inputs_after = {name: digest(name) for name in tracked}
    assert inputs_before == inputs_after, "Inputs changed during run: rerun on fixed tree"
    assert {name: digest(source / name) for name in expected} == expected
    report = {
        "schema_version": 1, "status": "complete",
        "baseline_revision": "8803f7f9ad160138d0d91e6b3a32022fc7d82b65",
        "baseline_rank_sha256": digest(args.baseline_rank),
        "candidate_rank_sha256": digest("src/search/rank.py"),
        "command": "uv run --offline --no-sync python tests/test_rank_performance_parity.py "
                   "--baseline-rank data/profile/baseline_rank.py --index data/full-handoff/index",
        "baseline_preparation": "git show 8803f7f:src/search/rank.py "
                                "> data/profile/baseline_rank.py",
        "environment": {"python": sys.version, "platform": platform.platform(),
                        "machine": platform.machine(), "processor": platform.processor()},
        "policy": {"entry_point": "search.rank.search", "http_measured": False,
                   "workers": 1, "concurrency": 1, "warmup_calls_per_arm": 10,
                   "repetitions": 7, "query_order": MANUAL, "gc": "Python default enabled",
                   "arm_order": "AB BA AB BA AB BA AB", "p95": "nearest rank ceil(.95*n)",
                   "cache": "existing bounded pure-text caches; no added cache; shared process",
                   "contention": "shared runner; no CPU affinity or exclusive resource reservation",
                   "timing_excludes": "loading, warmup, profiling, serialization for comparison",
                   "measurement_fields_excluded_from_parity": [],
                   "resource_maxrss": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                   "resource_maxrss_unit": "bytes on Darwin; KiB on Linux"},
        "catalog": {"products": len(products), "variants": 136040,
                    "expected_sha256": expected, "observed_sha256": observed,
                    "independent_manifest_message": 2082, "catalog_date": "2026-11-25"},
        "frozen_inputs_sha256": inputs_before, "inputs_unchanged": True,
        "wall": {key: stats(value) for key, value in wall.items()},
        "cpu": {key: stats(value) for key, value in cpu.items()},
        "per_query_wall": {key: {query: stats(samples) for query, samples in values.items()}
                           for key, values in query_samples.items()},
        "cpu_profiles": profiles,
        "dev_parity": {"count": len(parity), "equal": True, "responses": parity},
        "json_only_manual_parity": json_only,
        "optimization": "Return empty SKU status before normalizing SKU text "
                        "when constraints empty",
        "limits": "In-process shared-runner measurements, not HTTP or exclusive-machine SLA; "
                  "no held-out quality evaluation or synthetic-data extrapolation",
    }
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"wall": {k: {x: y for x, y in v.items() if x != "samples_ms"}
                              for k, v in report["wall"].items()}, "parity": len(parity)}))


def capture_raw_only():
    """Retain the completed fixed-tree timings; independently recapture parity."""
    parser = argparse.ArgumentParser(description=capture_raw_only.__doc__)
    parser.add_argument("--capture-raw-only", action="store_true", required=True)
    parser.add_argument("--baseline-rank", type=Path, required=True)
    parser.add_argument("--index", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("reports/search-profile.json"))
    parser.add_argument("--raw-dir", type=Path, default=Path("data/profile/raw"))
    args = parser.parse_args()
    report = json.loads(args.output.read_text())
    report["raw_parity"] = {"status": "running"}
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    try:
        assert digest(args.baseline_rank) == report["baseline_rank_sha256"]
        original = report["frozen_inputs_sha256"]
        # Only harness serialization changed after the completed timing run.
        for name, sha in original.items():
            if Path(name).resolve() != Path(__file__).resolve():
                assert digest(name) == sha, name
        frozen = {name: digest(name) for name in original}
        expected = report["catalog"]["expected_sha256"]
        source = args.index.parent
        assert {name: digest(source / name) for name in expected} == expected
        spec = importlib.util.spec_from_file_location("baseline_rank", args.baseline_rank)
        baseline = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(baseline)
        products = load_products(args.index)
        with Path("data/eval/queries.csv").open() as stream:
            queries = [(row["query_id"], row["query"]) for row in csv.DictReader(stream)
                       if row["split"] == "dev"]
        prior = report["dev_parity"]["responses"]
        assert len(queries) == len(prior) == 466
        args.raw_dir.mkdir(parents=True, exist_ok=True)
        paths = [args.raw_dir / f"{arm}.jsonl.gz" for arm in ("before", "after")]
        with gzip.open(paths[0], "wt", encoding="utf-8") as before_file, gzip.open(
            paths[1], "wt", encoding="utf-8"
        ) as after_file:
            for number, ((query_id, query), old) in enumerate(zip(queries, prior, strict=True), 1):
                before = canonical(baseline.search(query, products, args.index))
                after = canonical(rank.search(query, products, args.index))
                assert before == after
                assert old["query_id"] == query_id
                assert hashlib.sha256(before.encode()).hexdigest() == old["response_sha256"]
                for stream, payload in ((before_file, before), (after_file, after)):
                    stream.write('{"query_id":' + json.dumps(query_id) + ',"response":' +
                                 payload + '}\n')
                if number % 50 == 0:
                    print(f"retained raw parity {number}/466", flush=True)
        assert verify_raw_pair(*paths, prior) == 466
        assert {name: digest(name) for name in frozen} == frozen
        assert {name: digest(source / name) for name in expected} == expected
        manifest = {
            "status": "complete", "count": 466, "equal": True,
            "format": "gzip UTF-8 JSON lines: query_id plus entire public response",
            "measurement_fields_excluded": [],
            "files": {str(path): {"sha256": digest(path), "bytes": path.stat().st_size}
                      for path in paths},
            "frozen_inputs_sha256": frozen,
            "baseline_rank_sha256": report["baseline_rank_sha256"],
            "candidate_rank_sha256": report["candidate_rank_sha256"],
            "catalog_sha256": expected,
            "command": report["command"] + " --capture-raw-only",
        }
        manifest_path = args.raw_dir / "manifest.json"
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
        report["raw_parity"] = {**manifest, "manifest_path": str(manifest_path),
                                "manifest_sha256": digest(manifest_path)}
        print(json.dumps({"raw_count": 466, "files": manifest["files"]}), flush=True)
    except Exception as error:
        report["raw_parity"] = {"status": "failed", "error": str(error)}
        raise
    finally:
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    if "--capture-raw-only" in sys.argv:
        capture_raw_only()
    else:
        run_profile()
