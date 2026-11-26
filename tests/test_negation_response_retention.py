"""Exercise complete changed bodies and reject malformed paired response streams."""

import gzip
import hashlib
import json
import runpy
import subprocess
import sys
from copy import deepcopy
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
OPTICAL = ROOT / "docs/hardware-optical-measurement-evidence/verify.py"
AUDIT = ROOT / "docs/negation-response-evidence/audit.py"


def encoded(body):
    return json.dumps(body, ensure_ascii=False, sort_keys=True, allow_nan=False).encode()


def digest(body):
    return hashlib.sha256(encoded(body)).hexdigest()


@pytest.fixture
def miniature(tmp_path):
    old = [{"query_id": f"novel-{i}", "response": {
        "query": f"synthetic query {i}", "results": [],
        "recommendations": [{"sources": [{"url": "https://example.org/old"}]}],
        "understanding": {"constraints": {"excluded_entities": []}},
    }} for i in range(3)]
    new = deepcopy(old)
    new[1]["response"]["understanding"]["constraints"]["excluded_entities"] = [
        {"kind": "vendor", "target": "synthetic vendor", "matched": "without synthetic vendor"}]
    new[1]["response"]["recommendations"][0]["sources"][0]["url"] = "https://example.org/new"
    report = {
        "response_sha256": [{"query_id": left["query_id"],
                             "before": digest(left["response"]),
                             "after": digest(right["response"])}
                            for left, right in zip(old, new, strict=True)],
        "changes": [{"query_id": "novel-1", "before": old[1]["response"],
                     "after": new[1]["response"]}],
    }
    return tmp_path, old, new, report


def write_streams(directory, old, new):
    for arm, rows in (("before", old), ("after", new)):
        (directory / f"{arm}-dev.jsonl.gz").write_bytes(
            gzip.compress(b"".join(encoded(row) + b"\n" for row in rows), mtime=0))


def test_complete_changed_bodies_are_delivered(miniature):
    directory, old, new, report = miniature
    write_streams(directory, old, new)
    pairs = []
    count, changed = runpy.run_path(str(OPTICAL))["read_pairs"](
        directory, report, lambda key, left, right: pairs.append((key, left, right)))
    assert count == 3 and changed == ["novel-1"]
    assert pairs == [(left["query_id"], left["response"], right["response"])
                     for left, right in zip(old, new, strict=True)]
    assert pairs[1][1] != pairs[1][2]


def producer_inventory(report):
    report = deepcopy(report)
    for row in report["changes"]:
        for arm in ("before", "after"):
            row[arm] = digest(row[arm])
    return report


def test_original_hash_inventory_adapter_preserves_complete_arms(miniature):
    directory, old, new, report = miniature
    write_streams(directory, old, new)
    original = producer_inventory(report)
    snapshot = deepcopy(original)
    pairs = []
    result = runpy.run_path(str(AUDIT))["read_final_pairs"](
        directory, original, lambda key, left, right: pairs.append((key, left, right)))
    assert result == (3, ["novel-1"])
    assert pairs[1] == ("novel-1", old[1]["response"], new[1]["response"])
    assert original == snapshot


def test_standalone_entry_point_rejects_missing_corpus_from_unrelated_cwd(tmp_path):
    completed = subprocess.run(
        [sys.executable, "-B", "-E", str(AUDIT), str(tmp_path)],
        cwd=tmp_path, capture_output=True, text=True, timeout=10,
    )
    assert completed.returncode == 1
    assert "Verification failed: missing ordinary artifact: before-dev.jsonl.gz" in completed.stderr
    assert not completed.stdout


@pytest.mark.parametrize("arm", ("before", "after"))
@pytest.mark.parametrize("fault", ("missing", "extra", "corrupt", "truncated", "body", "order"))
def test_malformed_complete_arm_fails(miniature, arm, fault):
    directory, old, new, report = miniature
    rows = old if arm == "before" else new
    if fault == "missing":
        rows.pop()
    elif fault == "extra":
        rows.append(deepcopy(rows[-1]))
    elif fault == "body":
        rows[0]["response"]["recommendations"] = []
    elif fault == "order":
        rows.reverse()
    write_streams(directory, old, new)
    path = directory / f"{arm}-dev.jsonl.gz"
    if fault == "corrupt":
        packed = bytearray(path.read_bytes())
        packed[0] ^= 255
        path.write_bytes(packed)
    elif fault == "truncated":
        path.write_bytes(path.read_bytes()[:-6])
    with pytest.raises((ValueError, OSError, EOFError)):
        runpy.run_path(str(OPTICAL))["read_pairs"](directory, report, None)
    with pytest.raises((ValueError, OSError, EOFError)):
        runpy.run_path(str(AUDIT))["read_final_pairs"](directory, producer_inventory(report))
