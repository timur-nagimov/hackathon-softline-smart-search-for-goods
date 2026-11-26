"""Tiny synthetic measured cohorts through the public comparison CLI, never search quality."""

import copy
import hashlib
import json
import subprocess
import sys

import pytest

from search import project_path
from search.metrics import evaluate

DATASET = "SYNTHETIC-cohort-boundaries"
FIELDS = (
    "hit_at_1", "recall_at_4", "ndcg_at_10", "mrr", "empty_rate",
    "four_card_rate", "intent_accuracy",
)
# Independent arithmetic: before ranks are [2, absent], after [1, 1].
# log2(3) discount is tabulated, not computed with the implementation under test.
BEFORE = (0, 0.5, 0.31546487678572875, 0.25, 0.5, 0.5, 0.5)
AFTER = (1, 1, 1, 1, 0, 1, 1)
DELTAS = (1, 0.5, 0.6845351232142712, 0.75, -0.5, 0.5, 0.5)


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()


def digest(content):
    return hashlib.sha256(content).hexdigest()


def sign(report):
    report["quality_sha256"] = digest(canonical(report["quality"]))
    return report


def block(report):
    return next(iter(next(iter(report["quality"]["datasets"].values()))["splits"].values()))


def measured_report(improved=False):
    """Measure two invented observations with evaluate; no full feed or frozen data."""
    products = {
        key: {"product_key": key, "name": f"SYNTHETIC {key}",
              "category_ids": ["cat|«suite»`" if key == "a" else "other"]}
        for key in ("a", "x", "y", "z")
    }
    rows = [
        {"query_id": "q|left\n`1`", "query": 'SYNTHETIC «suite|one», "quoted"\nline',
         "expected_product_keys": "a|a", "expected_category": "", "intent": "product",
         "phenomenon": "synthetic|delimiter", "answerable": "true",
         "family": "alpha|beta", "rationale": "gamma"},
        {"query_id": "q:left|2", "query": "SYNTHETIC category;two",
         "expected_product_keys": "", "expected_category": "cat|«suite»`", "intent": "product",
         "phenomenon": "synthetic|category", "answerable": "true",
         "family": "delta", "rationale": "SYNTHETIC; no customer evidence"},
    ]

    def response(keys, intent="product"):
        return {"results": [products[key] for key in keys], "understanding": {"intent": intent}}

    ids = [row["query_id"] for row in rows]
    engine = dict(zip(ids, (
        [response("axyz"), response("axyz")] if improved
        else [response("xayz"), response("", "software")]
    ), strict=True))
    responses = {"engine": engine, "naive": dict.fromkeys(ids, response("")),
                 "website": dict.fromkeys(ids)}
    cases = [
        {**row, "systems": {
            name: {"results": None if values[row["query_id"]] is None
                   else values[row["query_id"]]["results"]}
            for name, values in responses.items()
        }} for row in rows
    ]
    artifacts = {
        "products.json": canonical(products),
        "src/search/metrics.py": project_path("src/search/metrics.py").read_bytes(),
        "src/search/rank.py": b"SYNTHETIC implementation after\n" if improved
        else b"SYNTHETIC implementation before\n",
    }
    quality = {
        "catalogue": {"products": 4, "variants": 0, "scope": "SYNTHETIC, no full-feed claim",
                      "source_sha256": digest(b"SYNTHETIC source snapshot 2026-11-27\n")},
        "artifacts": {name: {"sha256": digest(content), "bytes": len(content)}
                      for name, content in artifacts.items()},
        "datasets": {DATASET: {
            "csv_sha256": digest(canonical(rows)), "manifest_sha256": None,
            "population": 2, "freeze": "SYNTHETIC unfrozen control",
            "split_counts": {"test": 2}, "metrics_contract": "SYNTHETIC binary control",
            "splits": {"test": {"population": 2, "cases": cases,
                                "systems": {name: evaluate(rows, values, products=products)
                                            for name, values in responses.items()}}},
        }},
    }
    return sign({"schema_version": 1, "quality": quality})


def reordered(value):
    """Reverse every JSON object's insertion order; preserve meaningful list order."""
    if isinstance(value, dict):
        return {key: reordered(item) for key, item in reversed(value.items())}
    if isinstance(value, list):
        return [reordered(item) for item in value]
    return value


def run_cli(tmp_path, before, after):
    paths = [tmp_path / "SYNTHETIC before.json", tmp_path / "SYNTHETIC after.json"]
    paths[0].write_bytes(canonical(before))
    paths[1].write_text(json.dumps(reordered(after), ensure_ascii=False, indent=2) + "\n")
    originals = [path.read_bytes() for path in paths]
    output = tmp_path / "comparison.md"
    command = [sys.executable, "-m", "search.compare_reports", *map(str, paths),
               "--output", str(output)]
    process = subprocess.run(command, capture_output=True, text=True, check=False, timeout=20)
    assert [path.read_bytes() for path in paths] == originals
    text = output.read_text()
    for side, content in zip(("before", "after"), originals, strict=True):
        assert f"{side} report file SHA256: `{digest(content)}`" in text
    return process, text


def metric_rows(text):
    return {cells[0]: cells[1:] for line in text.splitlines()
            if line.startswith(("| engine /", "| naive /", "| website /"))
            for cells in [[cell.strip() for cell in line.strip("|").split("|")]]}


def test_a2_cli_reordered_objects_delimited_labels_and_independent_deltas(tmp_path):
    before, after = measured_report(), measured_report(True)
    originals = copy.deepcopy((before, after))
    # Case order is immaterial to cohort identity, unlike ranked results order.
    block(after)["cases"].reverse()
    sign(after)
    process, text = run_cli(tmp_path, before, after)
    assert process.returncode == 0, process.stderr
    assert "Status: comparable." in text
    assert "Headline: v1/test unavailable." in text
    parsed = metric_rows(text)
    for field, left, right, delta in zip(FIELDS, BEFORE, AFTER, DELTAS, strict=True):
        cells = parsed[f"engine / {field}"]
        assert tuple(map(float, cells[:3])) == pytest.approx((left, right, delta), abs=0.00000051)
        assert cells[3:] == ["2", "2", "measured"]
        assert parsed[f"naive / {field}"][2] == "+0.000000"
        assert parsed[f"website / {field}"] == [
            "unavailable", "unavailable", "unavailable", "0", "0", "unavailable",
        ]
    for report in (before, after):
        assert f"Quality SHA256: `{report['quality_sha256']}`" in text
        dataset = report["quality"]["datasets"][DATASET]
        assert dataset["csv_sha256"] in text
        for artifact in report["quality"]["artifacts"].values():
            assert f"`{artifact['sha256']}` ({artifact['bytes']} bytes)" in text
    block(after)["cases"].reverse()
    sign(after)
    assert (before, after) == originals


def incompatible_report(change):
    after = measured_report(True)
    quality = after["quality"]
    dataset = quality["datasets"][DATASET]
    if change == "coherent-split-move":
        dataset["splits"]["dev"] = dataset["splits"].pop("test")
        dataset["split_counts"] = {"dev": 2}
    elif change == "corpus-substitution":
        quality["datasets"]["SYNTHETIC-replacement"] = quality["datasets"].pop(DATASET)
    elif change == "equal-population-catalogue":
        artifact = quality["artifacts"]["products.json"]
        artifact["sha256"] = digest(b"SYNTHETIC different four-product catalogue\n")
    elif change == "source-snapshot-only":
        quality["catalogue"]["source_sha256"] = digest(b"SYNTHETIC snapshot 2026-11-28\n")
    elif change == "delimiter-field-collision":
        # Joining fields with | would collide: alpha|beta|gamma in both reports.
        case = block(after)["cases"][0]
        case["family"], case["rationale"] = "alpha", "beta|gamma"
    else:
        raise AssertionError(change)
    return sign(after)


@pytest.mark.parametrize("change", [
    "coherent-split-move", "corpus-substitution", "equal-population-catalogue",
    "source-snapshot-only", "delimiter-field-collision",
])
def test_a1_cli_valid_identity_changes_cannot_publish_improving_deltas(tmp_path, change):
    after = incompatible_report(change)
    # Prove the changed input is individually valid, not accidentally rejected as malformed.
    valid, self_text = run_cli(tmp_path, after, after)
    assert valid.returncode == 0, (valid.stderr, self_text)
    process, text = run_cli(tmp_path, measured_report(), after)
    assert process.returncode == 1, process.stderr
    assert "Status: incomparable." in text
    assert "No quality deltas" in text
    assert "Invalid measured report" not in text
    assert not metric_rows(text)


@pytest.mark.parametrize("location", ["per-query", "aggregate", "denominator", "coverage"])
def test_a1_cli_omitted_metric_fields_never_become_improvements(tmp_path, location):
    after = measured_report(True)
    system = block(after)["systems"]["engine"]
    if location == "per-query":
        del next(iter(system["per_query"].values()))["mrr"]
    elif location == "aggregate":
        del system["aggregate"]["mrr"]
    elif location == "denominator":
        del system["aggregate"]["denominators"]["mrr"]
    else:
        del system["aggregate"]["metric_coverage"]["mrr"]
    process, text = run_cli(tmp_path, measured_report(), sign(after))
    assert process.returncode == 1, process.stderr
    assert "Status: incomparable." in text
    assert "Invalid measured report" in text
    assert "No quality deltas" in text
    assert not metric_rows(text)
