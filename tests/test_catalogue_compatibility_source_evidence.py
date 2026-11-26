"""A1/A2: genuine selected SKU research, with synthetic damaged-report controls."""

import json
import runpy
import shutil
import subprocess
import sys
from copy import deepcopy
from pathlib import Path

import pytest

from search.feed import parse_feed

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "docs/audits/catalogue-compatibility-source"
VALIDATE = runpy.run_path(str(BASE / "verify.py"))["validate"]


@pytest.fixture
def evidence():
    return tuple(json.loads((BASE / name).read_text()) for name in (
        "frozen-candidates.json", "findings.json", "observed-responses.json"
    ))


def test_a1_original_fields_and_real_feed_entry_point(evidence):
    frozen, findings, sources = evidence
    VALIDATE(frozen, findings, sources)
    products = {p.product_key: p for p in parse_feed(ROOT / "tests/fixtures/feed_sample.xml")}
    for sku, record in frozen["skus"].items():
        product = products[record["product_key"]]
        variant = next(v for v in product.variants if v.sku == sku)
        fields = record["fields"]
        assert product.name == record["product_name"]
        assert variant.name == next(f["value"] for f in fields if f["tag"] == "name")
        assert variant.description == next(
            f["value"] for f in fields if f["tag"] == "description"
        )
        assert variant.params == [
            {"name": f["attributes"]["name"], "unit": f["attributes"].get("unit"),
             "value": f["value"]} for f in fields if f["tag"] == "param"
        ]


def test_a2_one_shot_entry_reports_no_complete_candidate():
    result = subprocess.run(
        [sys.executable, str(BASE / "verify.py")], capture_output=True, text=True, check=True
    )
    assert result.stdout.count(": unverified (") == 3
    assert "Recommended for certification: 0" in result.stdout


@pytest.mark.parametrize("defect", [
    "missing-observations", "unknown-observation", "error-response", "missing-hash",
    "wrong-sku-same-family", "source-build-inferred", "target-build-inferred",
    "promoted-status", "promoted-recommendation", "changed-original-field",
])
def test_a2_synthetic_damaged_report_cannot_confirm(evidence, defect):
    frozen, findings, sources = deepcopy(evidence)
    pair = findings["pairs"][0]
    if defect == "missing-observations":
        pair["observations"] = []
    elif defect == "unknown-observation":
        pair["observations"] = ["not-observed"]
    elif defect == "error-response":
        sources[0]["http_status"] = 403
    elif defect == "missing-hash":
        sources[0]["response_sha256"] = None
    elif defect == "wrong-sku-same-family":
        pair["target_sku"] = "25266"  # Genuine CSP4.0 SKU, different from selected CSP5.0.
    elif defect == "source-build-inferred":
        next(c for c in pair["conditions"] if c["dimension"] ==
             "source_update_kernel_configuration")["status"] = "match"
    elif defect == "target-build-inferred":
        next(c for c in pair["conditions"] if c["dimension"] ==
             "target_release_build")["status"] = "match"
    elif defect == "promoted-status":
        pair["status"] = "confirmed"
    elif defect == "promoted-recommendation":
        findings["recommended_for_certification"] = [pair["id"]]
    else:
        frozen["skus"]["488094"]["fields"][0]["value"] += " 1.8.4"
    with pytest.raises(AssertionError):
        VALIDATE(frozen, findings, sources)


@pytest.mark.parametrize("defect", ["missing", "corrupt"])
def test_a2_synthetic_missing_corrupt_excerpt_fails(evidence, tmp_path, defect):
    frozen, findings, sources = evidence
    shutil.copytree(BASE / "observations", tmp_path / "observations")
    path = tmp_path / sources[0]["excerpt_capture"]
    if defect == "missing":
        path.unlink()
    else:
        path.write_text("synthetic corrupt evidence")
    with pytest.raises(AssertionError, match=f"{defect} excerpt"):
        VALIDATE(frozen, findings, sources, tmp_path)
