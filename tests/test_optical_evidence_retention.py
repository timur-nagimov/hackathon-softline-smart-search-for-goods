"""Byte-level provenance and paired-response checks for the retained optical DEV run."""

import gzip
import hashlib
import json
import runpy
import subprocess
import sys
from copy import deepcopy
from pathlib import Path

import pytest

ARCHIVE = Path(__file__).resolve().parents[1] / "docs/hardware-optical-measurement-evidence"
MANIFEST_SHA256 = "a32ddcd3dbd036632d64ba516a08f207e5a7ded58c3ac9c914b3fab2668df4d5"
ORIGINAL_SHA256 = {
    "before-dev.jsonl.gz": "82c0fc183f7506d88b02d7ad07c91ae4ebc4fd5d4767f591efd41ba5559b0301",
    "after-dev.jsonl.gz": "336dfc6a5b25c2e9b7d915e3c160a140c4c4857572bf58bea29cb8e757820f5d",
    "comparison.json": "109c1d18601c968381b181031a17228a84031ac29e75262ea578ebebd239ecec",
    "controls.json.gz": "a420d4853d8b485e1b413d21c518c2fe9c7537880075b5be35333a43584857ee",
    "capture.py": "1eedfa610c89efc385077bee6fddc2dce1dbae67b5005688850337a05ea8d838",
}
ARMS = ("before", "after")
IDS = ("q-00000000000000a1", "q-00000000000000b2")


def sha(data):
    return hashlib.sha256(data).hexdigest()


@pytest.fixture(scope="module")
def verify():
    return runpy.run_path(str(ARCHIVE / "verify.py"))["verify"]


def test_original_capture_is_complete_and_byte_exact(tmp_path):
    assert sha((ARCHIVE / "manifest.json").read_bytes()) == MANIFEST_SHA256
    for name, expected in ORIGINAL_SHA256.items():
        assert sha((ARCHIVE / name).read_bytes()) == expected, name
    completed = subprocess.run(
        [sys.executable, "-B", "-E", str(ARCHIVE / "verify.py")],
        cwd=tmp_path, capture_output=True, text=True, timeout=180,
    )
    assert completed.returncode == 0, completed.stderr
    observed = json.loads(completed.stdout)
    assert observed["rows"] == 466
    assert observed["changed_ids"] == []
    assert observed["controls"] == 8
    assert observed["metrics"]["before"] == observed["metrics"]["after"]
    assert observed["metrics"]["before"]["counts"]["answerable"] == 460


def encode_json(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()


def archive_rows(rows):
    return gzip.compress(b"".join(encode_json(row) + b"\n" for row in rows), mtime=0)


def read_rows(directory, arm):
    packed = (directory / f"{arm}-dev.jsonl.gz").read_bytes()
    return [json.loads(row) for row in gzip.decompress(packed).splitlines()]


def metadata(path):
    data = path.read_bytes()
    return {"bytes": len(data), "sha256": sha(data)}


def seal(directory, report):
    """Refresh only outer hashes so corrupted miniatures reach semantic verification."""
    for name in ("before-dev.jsonl.gz", "after-dev.jsonl.gz", "controls.json.gz"):
        report["files"][name] = metadata(directory / name)
    (directory / "comparison.json").write_bytes(encode_json(report))
    manifest = {
        "schema_version": 1, "rows": 2, "control_count": 8,
        "baseline_revision": "a" * 40, "candidate_revision": "b" * 40,
        "files": {name: metadata(directory / name) for name in ORIGINAL_SHA256},
    }
    encoded = encode_json(manifest)
    (directory / "manifest.json").write_bytes(encoded)
    return sha(encoded)


@pytest.fixture
def miniature(tmp_path):
    for name in ("controls.json.gz", "capture.py"):
        (tmp_path / name).write_bytes((ARCHIVE / name).read_bytes())
    # The synthetic change is below the product key, ordering and relevance flag.
    old = [
        {"query_id": key, "response": {
            "query": "illustrative catalogue search " + key,
            "understanding": {"intent": "product", "constraints": {}},
            "results": [{"product_key": "mock:one", "relevant": True,
                         "variants": [{"sku": "mock:sku", "name": "старое название"}]}],
            "recommendations": [], "relevant_count": 1,
        }} for key in IDS
    ]
    new = deepcopy(old)
    new[0]["response"]["results"][0]["variants"][0]["name"] = "новое название"
    for arm, rows in zip(ARMS, (old, new), strict=True):
        (tmp_path / f"{arm}-dev.jsonl.gz").write_bytes(archive_rows(rows))
    report = {
        "dev_pairs": len(IDS), "seed": 0, "files": {},
        "response_sha256": [
            {"query_id": key, "before": sha(encode_json(left["response"])),
             "after": sha(encode_json(right["response"]))}
            for key, left, right in zip(IDS, old, new, strict=True)
        ],
        "changes": [{"query_id": IDS[0], "before": old[0]["response"],
                     "after": new[0]["response"]}],
        "metrics": {arm: {"counts": {"queries": len(IDS)}} for arm in ARMS},
    }
    return tmp_path, report


def contents(directory):
    return {path.name: sha(path.read_bytes()) for path in directory.iterdir() if path.is_file()}


def test_retains_both_distinct_bodies_for_the_same_id(miniature, verify):
    directory, report = miniature
    pin = seal(directory, report)
    original_files = contents(directory)
    pairs = []
    result = verify(directory, expected_manifest_sha256=pin,
                    consume_pair=lambda key, left, right: pairs.append((key, left, right)))
    assert result["rows"] == 2 and result["changed_ids"] == [IDS[0]]
    assert [row[0] for row in pairs] == list(IDS)
    assert pairs[0][1:] == (report["changes"][0]["before"], report["changes"][0]["after"])
    assert pairs[0][1] != pairs[0][2]
    assert pairs[1][1] == pairs[1][2]
    assert contents(directory) == original_files


@pytest.mark.parametrize("arm", ARMS)
@pytest.mark.parametrize("fault", ("truncated", "duplicate_id", "missing_row", "swapped_order",
                                   "unlisted_id", "body_digest"))
def test_each_response_stream_is_validated(miniature, verify, arm, fault):
    directory, report = miniature
    path = directory / f"{arm}-dev.jsonl.gz"
    rows = read_rows(directory, arm)
    if fault == "truncated":
        path.write_bytes(path.read_bytes()[:-5])
    elif fault == "body_digest":
        report["response_sha256"][0][arm] = "0" * 64
    else:
        if fault == "duplicate_id":
            rows[1]["query_id"] = IDS[0]
        elif fault == "missing_row":
            rows.pop()
        elif fault == "swapped_order":
            rows.reverse()
        elif fault == "unlisted_id":
            rows[1]["query_id"] = "q-00000000000000f9"
        path.write_bytes(archive_rows(rows))
    pin = seal(directory, report)
    before = contents(directory)
    with pytest.raises(ValueError):
        verify(directory, expected_manifest_sha256=pin)
    assert contents(directory) == before


@pytest.mark.parametrize("fault", ("wrong_manifest_pin", "control_corruption", "unreported_change",
                                   "wrong_changed_body", "duplicate_control", "duplicate_pair"))
def test_rejects_damaged_provenance_or_changed_inventory(miniature, verify, fault):
    directory, report = miniature
    if fault == "unreported_change":
        report["changes"] = []
    elif fault == "wrong_changed_body":
        report["changes"][0]["before"] = report["changes"][0]["after"]
    elif fault == "duplicate_control":
        path = directory / "controls.json.gz"
        rows = json.loads(gzip.decompress(path.read_bytes()))
        rows[-1] = rows[0]
        path.write_bytes(gzip.compress(encode_json(rows), mtime=0))
    elif fault == "duplicate_pair":
        # All three ordered ID lists agree, yet the second ID is a repeated observation.
        for arm in ARMS:
            rows = read_rows(directory, arm)
            rows[1]["query_id"] = IDS[0]
            (directory / f"{arm}-dev.jsonl.gz").write_bytes(archive_rows(rows))
        report["response_sha256"][1]["query_id"] = IDS[0]
    pin = seal(directory, report)
    if fault == "wrong_manifest_pin":
        manifest = directory / "manifest.json"
        manifest.write_bytes(manifest.read_bytes() + b"\n")
    elif fault == "control_corruption":
        controls = directory / "controls.json.gz"
        controls.write_bytes(controls.read_bytes()[:-5])
    before = contents(directory)
    with pytest.raises(ValueError):
        verify(directory, expected_manifest_sha256=pin)
    assert contents(directory) == before
