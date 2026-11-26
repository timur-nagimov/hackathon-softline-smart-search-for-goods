"""T-1342: tiny synthetic retained reports, independent arithmetic, no feed access."""

import copy
import hashlib
import json
import subprocess
import sys

import pytest

from search.compare_reports import compare_reports
from search.metrics import evaluate


def encoded(value, *, sort_keys=True):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, sort_keys=sort_keys).encode()


def sign(report):
    report["quality_sha256"] = hashlib.sha256(encoded(report["quality"])).hexdigest()
    return report


def response(keys, intent="product"):
    return {"results": [{"product_key": key} for key in keys],
            "understanding": {"intent": intent}}


def report_pair():
    # Latin e-acute and Cyrillic ie are distinct IDs despite matching query text.
    rows = [
        {"query_id": qid, "query": query, "expected_product_keys": key,
         "expected_category": "", "intent": intent, "phenomenon": "аудит|ordre",
         "answerable": answerable, "family": "SYNTHETIC:多言語",
         "rationale": "Synthetic identity/order control; not website evidence"}
        for qid, query, key, intent, answerable in (
            ("é:2", "архив / archive", "group:α", "product", True),
            ("е:2", "архив / archive", "group:β", "product", True),
            ("無:0", "нет такого / absent", "", "unknown", False),
        )
    ]
    rankings = (
        {"é:2": response(["group:β", "group:α"]),
         "е:2": response([], None),
         "無:0": response(["group:α", "group:β", "group:γ", "group:δ"], "unknown")},
        {"é:2": response(["group:α"]), "е:2": response(["group:β"], "vendor"),
         "無:0": response([], "unknown")},
    )
    reports = []
    for side, engine in enumerate(rankings):
        website = {rows[side]["query_id"]: response([rows[side]["expected_product_keys"]])}
        systems = {"engine": engine, "naive": {}, "website": website}
        cases = [dict(row, systems={name: {
            "results": observations.get(row["query_id"], {}).get("results")
        } for name, observations in systems.items()}) for row in rows]
        block = {"population": 3, "cases": cases,
                 "systems": {name: evaluate(rows, observations)
                             for name, observations in systems.items()}}
        dataset = {
            "csv_sha256": hashlib.sha256(encoded(rows)).hexdigest(),
            "manifest_sha256": None, "population": 6,
            "freeze": "SYNTHETIC order audit, never frozen evaluation data",
            "split_counts": {"dev": 3, "test": 3},
            "metrics_contract": "binary relevance, macro available observations",
            "splits": {"dev": copy.deepcopy(block), "test": block},
        }
        quality = {
            "catalogue": {"products": 4, "variants": 4, "scope": "SYNTHETIC",
                          "source_sha256": hashlib.sha256(b"synthetic catalogue").hexdigest()},
            "artifacts": {name: {"sha256": hashlib.sha256(content).hexdigest(),
                                 "bytes": len(content)} for name, content in (
                ("products.json", b"SYNTHETIC catalogue identity"),
                ("src/search/metrics.py", b"SYNTHETIC pinned metric identity"))},
            "datasets": {"v1": dataset, "challenge": copy.deepcopy(dataset)},
        }
        reports.append(sign({"schema_version": 1, "quality": quality,
                             "latency": {"note": "SYNTHETIC; no timing measurement"}}))
    return reports


def permuted(report):
    """Reverse object insertion order and case order, preserving ranked lists."""
    def reverse_objects(value):
        if isinstance(value, dict):
            return {key: reverse_objects(item) for key, item in reversed(value.items())}
        if isinstance(value, list):
            return [reverse_objects(item) for item in value]
        return value

    result = reverse_objects(report)
    for dataset in result["quality"]["datasets"].values():
        for block in dataset["splits"].values():
            block["cases"].reverse()
    return sign(result)


def assert_oracle(result):
    assert result["status"] == "comparable", result["reasons"]
    assert result["headline_available"] is True
    assert result["headline"] == "v1/test"
    # One rank-2 hit plus an empty answerable query -> two rank-1 hits.
    # nDCG before = (1/log2(3) + 0)/2, independently tabulated here.
    expectations = {
        "hit_at_1": (0, 1, 2), "recall_at_4": (0.5, 1, 2),
        "mrr": (0.25, 1, 2), "ndcg_at_10": (0.31546487678572877, 1, 2),
        "empty_rate": (1 / 3, 1 / 3, 3), "four_card_rate": (1 / 3, 0, 3),
    }
    assert set(result["datasets"]) == {"v1", "challenge"}
    for dataset in result["datasets"].values():
        assert set(dataset) == {"dev", "test"}
        for block in dataset.values():
            assert block["population"] == 3
            engine = block["systems"]["engine"]
            for metric, (before, after, n) in expectations.items():
                assert engine[metric] == {
                    "before": pytest.approx(before), "after": pytest.approx(after),
                    "delta": pytest.approx(after - before), "status": "measured",
                    "denominator_before": n, "denominator_after": n,
                    "coverage_before": 1, "coverage_after": 1,
                }
            assert engine["intent_accuracy"] == {
                "before": 1, "after": 2 / 3, "delta": None,
                "status": "different observations", "denominator_before": 2,
                "denominator_after": 3, "coverage_before": 2 / 3, "coverage_after": 1,
            }
            for metric, value in block["systems"]["naive"].items():
                assert value == {
                    "before": None, "after": None, "delta": None, "status": "unavailable",
                    "denominator_before": 0, "denominator_after": 0,
                    "coverage_before": 0, "coverage_after": 0,
                }, metric
            for metric, value in block["systems"]["website"].items():
                score = 0 if metric in {"empty_rate", "four_card_rate"} else 1
                coverage = 0.5 if metric in {
                    "hit_at_1", "recall_at_4", "mrr", "ndcg_at_10"
                } else 1 / 3
                assert value == {
                    "before": score, "after": score, "delta": None,
                    "status": "different observations", "denominator_before": 1,
                    "denominator_after": 1, "coverage_before": coverage,
                    "coverage_after": coverage,
                }, metric


@pytest.mark.parametrize("left_order,right_order", [(False, False), (True, False),
                                                   (False, True), (True, True)])
def test_a1_a2_keyed_order_and_repeated_public_calls(left_order, right_order):
    before, after = report_pair()
    reference = compare_reports(before, after)
    before = permuted(before) if left_order else before
    after = permuted(after) if right_order else after
    original = encoded([before, after], sort_keys=False)
    outputs = [compare_reports(before, after) for _ in range(3)]
    for result in outputs:
        assert_oracle(result)
        assert result["datasets"] == reference["datasets"]
    assert all(encoded(result) == encoded(outputs[0]) for result in outputs)
    assert encoded([before, after], sort_keys=False) == original
    # Returned provenance/latency must not provide a route to mutate the sources.
    outputs[0]["provenance"]["before"]["datasets"]["v1"]["split_counts"].clear()
    outputs[0]["provenance"]["after"]["catalogue"].clear()
    outputs[0]["latency"]["after"].clear()
    assert encoded([before, after], sort_keys=False) == original


def test_a1_a2_identical_text_does_not_replace_multilingual_query_identity():
    before, after = report_pair()
    block = after["quality"]["datasets"]["v1"]["splits"]["test"]
    block["cases"][0]["expected_product_keys"], block["cases"][1]["expected_product_keys"] = (
        block["cases"][1]["expected_product_keys"], block["cases"][0]["expected_product_keys"]
    )
    result = compare_reports(before, sign(after))
    assert result["status"] == "incomparable"
    assert result["datasets"] == {}
    assert "v1/test query identities or labels differ" in result["reasons"]


def test_a1_a2_repeated_module_cli_preserves_original_bytes(tmp_path):
    before, after = report_pair()
    paths = [tmp_path / "до.json", tmp_path / "後.json"]
    # Different encodings of whitespace/key insertion order are intentional.
    paths[0].write_bytes(json.dumps(before, ensure_ascii=True, indent=1).encode())
    paths[1].write_bytes(json.dumps(permuted(after), ensure_ascii=False, indent=3).encode())
    originals = [path.read_bytes() for path in paths]
    rendered = []
    for number in range(2):
        output = tmp_path / f"comparison-{number}.md"
        process = subprocess.run(
            [sys.executable, "-m", "search.compare_reports", *map(str, paths),
             "--output", str(output)], capture_output=True, text=True, timeout=20,
        )
        assert process.returncode == 0, process.stderr
        rendered.append(output.read_bytes())
        assert [path.read_bytes() for path in paths] == originals
    assert rendered[0] == rendered[1]
    text = rendered[0].decode()
    assert "Status: comparable" in text
    assert "| engine / mrr | 0.250000 | 1.000000 | +0.750000 | 2 | 2 | measured |" in text
    assert "| naive / hit_at_1 | unavailable | unavailable | unavailable | 0 | 0 |" in text
    assert "| website / hit_at_1 | 1.000000 | 1.000000 | unavailable | 1 | 1 |" in text
    for side, content in zip(("before", "after"), originals, strict=True):
        assert f"{side} report file SHA256: `{hashlib.sha256(content).hexdigest()}`" in text
