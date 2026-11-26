"""Portable corrected-capture replay and adversarial complete-response miniatures."""

import gzip
import hashlib
import json
import runpy
import shutil
import subprocess
import sys
from copy import deepcopy
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "docs/hardware-optical-range-review-evidence"
MANIFEST_SHA = "070c13a02e1dfb7eb03f04e4530576d660da059ebb114779a0383dab6ab4031a"
ORIGINALS = {
    "before-dev.jsonl.gz": (16644716,
        "061e17cfd6419d8a23fdd51f1eb8dcdb98e46adb69b7dc22e933fb6a01450da4"),
    "after-dev.jsonl.gz": (16644715,
        "ee57c563016f60e04911dae6097dc849ca3c140e1ec05588d7a02ce09e708dec"),
    "controls.json.gz": (153436,
        "5907ae577fbb8c799984fba2d015260b21549440ee2a70283ce5656b70906258"),
    "comparison.json": (109752,
        "c7af2006da8ca16c4a3d4785a8279cc0324566f130ae591b4924404db5f87097"),
    "capture.py": (6403,
        "2c2f04328b168d1adca9718f3465fabfca315d7ad997c40cca9e214ba03df601"),
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False).encode()


def metadata(path):
    data = path.read_bytes()
    return {"bytes": len(data), "sha256": sha(data)}


@pytest.fixture(scope="module")
def driver():
    return runpy.run_path(str(ARCHIVE / "verify.py"))


def test_a1_offline_export_replays_all_corrected_bodies_and_official_metrics(tmp_path):
    assert sha((ARCHIVE / "manifest.json").read_bytes()) == MANIFEST_SHA
    for name, (size, pin) in ORIGINALS.items():
        assert metadata(ARCHIVE / name) == {"bytes": size, "sha256": pin}
    # A detached filesystem export: no project, environment, feed/index or cwd imports.
    export = tmp_path / "export/docs"
    export.mkdir(parents=True)
    for name in ("hardware-optical-range-review-evidence", "hardware-optical-measurement-evidence"):
        shutil.copytree(ROOT / "docs" / name, export / name)
    cwd = tmp_path / "unrelated"
    cwd.mkdir()
    done = subprocess.run([sys.executable, "-B", "-E", "-S",
                           str(export / ARCHIVE.name / "verify.py")],
                          cwd=cwd, capture_output=True, text=True, timeout=180)
    assert done.returncode == 0, done.stderr
    result = json.loads(done.stdout)
    expected = json.loads((ARCHIVE / "comparison.json").read_bytes())
    assert result == {"rows": 466, "controls": 38, "changed_ids": [],
                      "metrics": expected["metrics"]}
    assert result["metrics"]["before"]["counts"]["answerable"] == 460
    assert sum(p.stat().st_size for p in ARCHIVE.rglob("*") if p.is_file()) <= 50 * 2**20


@pytest.fixture
def miniature(tmp_path, driver):
    manifest = json.loads((ARCHIVE / "manifest.json").read_bytes())
    report = json.loads((ARCHIVE / "comparison.json").read_bytes())
    for name in manifest["files"]:
        if name not in {"before-dev.jsonl.gz", "after-dev.jsonl.gz", "comparison.json"}:
            shutil.copyfile(ARCHIVE / name, tmp_path / name)
    before = [{"query_id": f"novel-{i}", "response": {
        "query": f"камеры {i}", "results": [{"product_key": "mock:camera",
        "variants": [{"sku": "mock:sku", "currency": "RUR"}],
        "evidence": {"citations": ["исходный источник", {"observed": None}]}}]}}
        for i in range(3)]
    after = deepcopy(before)
    after[0]["response"]["results"][0]["evidence"]["citations"][1]["observed"] = "новое"
    after[2]["response"]["results"][0]["variants"][0]["currency"] = "USD"
    for arm, rows in (("before", before), ("after", after)):
        (tmp_path / f"{arm}-dev.jsonl.gz").write_bytes(
            gzip.compress(b"".join(encode(row) + b"\n" for row in rows), mtime=0))
    report["response_sha256"] = [{"query_id": left["query_id"],
        "before": driver["shared"]["body_digest"](left["response"]),
        "after": driver["shared"]["body_digest"](right["response"])}
        for left, right in zip(before, after, strict=True)]
    report["changes"] = [{"query_id": before[i]["query_id"],
        "before": before[i]["response"], "after": after[i]["response"]} for i in (0, 2)]
    report["dev_pairs"] = manifest["rows"] = 3
    return tmp_path, manifest, report, before, after


def seal(directory, manifest, report):
    for name in report["files"]:
        report["files"][name] = metadata(directory / name)
    (directory / "comparison.json").write_bytes(encode(report))
    for name in manifest["files"]:
        manifest["files"][name] = metadata(directory / name)
    data = encode(manifest)
    (directory / "manifest.json").write_bytes(data)
    return sha(data)


def test_a2_novel_changes_reconstruct_every_nested_field(miniature, driver):
    directory, manifest, report, before, after = miniature
    pin = seal(directory, manifest, report)
    pairs = []
    observed = driver["verify"](directory, expected_manifest_sha256=pin, replay_metrics=False,
                                consume_pair=lambda q, left, right: pairs.append((q, left, right)))
    assert observed["changed_ids"] == ["novel-0", "novel-2"]
    assert pairs == [(left["query_id"], left["response"], right["response"])
                     for left, right in zip(before, after, strict=True)]


@pytest.mark.parametrize("fault", ["truncated", "corrupted_body", "missing_change",
                                   "extra_change", "wrong_changed_body", "control_version",
                                   "control_price", "duplicate_control", "source_pin"])
def test_a2_rejects_resealed_corruptions(miniature, driver, fault):
    directory, manifest, report, before, after = miniature
    path = directory / "after-dev.jsonl.gz"
    if fault == "truncated":
        path.write_bytes(path.read_bytes()[:-7])
    elif fault == "corrupted_body":
        after[1]["response"]["results"][0]["variants"][0]["currency"] = "EUR"
        path.write_bytes(gzip.compress(b"".join(encode(r) + b"\n" for r in after), mtime=0))
    elif fault == "missing_change":
        report["changes"].pop()
    elif fault == "extra_change":
        report["changes"].append({"query_id": "novel-1", "before": before[1]["response"],
                                  "after": after[1]["response"]})
    elif fault == "wrong_changed_body":
        report["changes"][0]["after"] = before[0]["response"]
    elif fault == "source_pin":
        manifest["expected_and_observed"]["feed.xml"] = "0" * 64
    else:
        path = directory / "controls.json.gz"
        rows = json.loads(gzip.decompress(path.read_bytes()))
        if fault == "control_version":
            rows[0]["after"]["understanding"]["constraints"]["version"] = "2.8"
        elif fault == "control_price":
            rows[0]["after"]["results"][0]["price"] = 0
        else:
            rows[-1] = rows[0]
        path.write_bytes(gzip.compress(encode(rows), mtime=0))
    pin = seal(directory, manifest, report)
    with pytest.raises(ValueError):
        driver["verify"](directory, expected_manifest_sha256=pin, replay_metrics=False)


def test_a2_historical_archive_is_byte_identical(driver):
    manifest = json.loads((ARCHIVE / "manifest.json").read_bytes())
    for name, expected in manifest["historical_files"].items():
        assert metadata(driver["HISTORICAL"] / name) == expected
