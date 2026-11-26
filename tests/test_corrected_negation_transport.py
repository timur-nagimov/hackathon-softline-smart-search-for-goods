"""Tiny synthetic receipts, independent of unavailable full capture payloads."""

import hashlib
import importlib.util
import json
import subprocess
import sys
from copy import deepcopy
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "docs/negation-punctuation-transfer/transport.py"
SPEC = importlib.util.spec_from_file_location("corrected_transport", SCRIPT)
transport = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(transport)


@pytest.fixture
def sample(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    bodies = {"nested/novel; query.json": b"\x00new evidence\xff\n", "reader.py": b"inert\n"}
    rows = []
    for name, body in bodies.items():
        path = source / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
        rows.append({"original_path": name, "bytes": len(body),
                     "sha256": hashlib.sha256(body).hexdigest()})
    pins = {"revisions": {"corrected": "synthetic-new", "baseline": "synthetic-old"},
            "files": rows}
    return source, pins, bodies


def test_cli_exact_ordinary_readback(sample, tmp_path):
    source, pins, bodies = sample
    pin_file = tmp_path / "pins.json"
    pin_file.write_text(json.dumps(pins))
    published, receipt = tmp_path / "transport", tmp_path / "receipt"
    for mode, origin, destination in [("publish", source, published),
                                      ("materialize", published, receipt)]:
        run = subprocess.run([sys.executable, str(SCRIPT), mode, str(origin),
                              str(destination), "--pins", str(pin_file)],
                             capture_output=True, text=True, timeout=10)
        assert run.returncode == 0, run.stderr
    for name, body in bodies.items():
        assert (receipt / name).read_bytes() == body
        assert not (receipt / name).is_symlink()


@pytest.mark.parametrize("change", ["bytes", "digest", "missing", "extra", "duplicate",
                                  "original_escape", "blob_escape", "revision", "blob_duplicate"])
def test_bad_receipt_rejected_before_output(sample, tmp_path, change):
    source, pins, _ = sample
    published = tmp_path / "transport"
    transport.transfer(source, published, pins, publish=True)
    manifest_file = published / "manifest.json"
    manifest = json.loads(manifest_file.read_text())
    row = manifest["files"][0]
    if change == "bytes":
        (published / row["blob_path"]).write_bytes(b"x" * row["bytes"])
    elif change == "digest":
        row["sha256"] = "0" * 64
    elif change == "missing":
        manifest["files"].pop()
    elif change == "extra":
        manifest["files"].append({**row, "original_path": "extra", "blob_path": "extra.blob"})
    elif change == "duplicate":
        manifest["files"].append(deepcopy(row))
    elif change == "original_escape":
        row["original_path"] = "../outside"
    elif change == "blob_escape":
        row["blob_path"] = "../outside.blob"
    elif change == "revision":
        manifest["revisions"]["corrected"] = "invented"
    else:
        manifest["files"][1]["blob_path"] = row["blob_path"]
    manifest_file.write_text(json.dumps(manifest))
    with pytest.raises(ValueError):
        transport.transfer(published, tmp_path / "receipt", pins)
    assert not (tmp_path / "receipt").exists()
    assert not (tmp_path / "outside").exists()


@pytest.mark.parametrize("change", ["missing", "extra", "changed", "symlink", "bad_pin"])
def test_bad_source_rejected_before_publication(sample, tmp_path, change):
    source, pins, _ = sample
    path = source / pins["files"][0]["original_path"]
    if change == "missing":
        path.unlink()
    elif change == "extra":
        (source / "extra").write_bytes(b"extra")
    elif change == "changed":
        path.write_bytes(b"changed")
    elif change == "symlink":
        path.unlink()
        path.symlink_to(source / "reader.py")
    else:
        pins["files"][0]["sha256"] = "0" * 64
    with pytest.raises(ValueError):
        transport.transfer(source, tmp_path / "published", pins, publish=True)
    assert not (tmp_path / "published").exists()


@pytest.mark.parametrize("path", ["/absolute", "../escape", "a/../../escape", "a//b",
                                "a/./b", "a\\b", ""])
def test_producer_path_escape_rejected(sample, tmp_path, path):
    source, pins, _ = sample
    pins["files"][0]["original_path"] = path
    with pytest.raises(ValueError):
        transport.transfer(source, tmp_path / "published", pins, publish=True)
    assert not (tmp_path / "published").exists()


def test_independent_inventory_total():
    pins = json.loads((SCRIPT.parent / "producer-pins.json").read_text())
    assert len(transport.inventory(pins["files"])) == 9
    assert sum(row["bytes"] for row in pins["files"]) == 35_770_752
    assert pins["revisions"]["capture"] == "b63759f52a5dcf0e739c11dd7df49e20fe2ec1fc"


@pytest.mark.parametrize("change", ["missing_blob", "extra_blob", "symlink_blob"])
def test_transport_file_set_rejected(sample, tmp_path, change):
    source, pins, _ = sample
    published = tmp_path / "transport"
    transport.transfer(source, published, pins, publish=True)
    blob = published / (pins["files"][0]["original_path"] + ".blob")
    if change == "extra_blob":
        (published / "unexpected.blob").write_bytes(b"extra")
    else:
        blob.unlink()
        if change == "symlink_blob":
            blob.symlink_to(source / pins["files"][0]["original_path"])
    with pytest.raises(ValueError, match="missing or extra|nonordinary"):
        transport.transfer(published, tmp_path / "receipt", pins)
    assert not (tmp_path / "receipt").exists()


def test_output_symlink_parent_cannot_escape(sample, tmp_path):
    source, pins, _ = sample
    outside = tmp_path / "outside"
    outside.mkdir()
    alias = tmp_path / "alias"
    alias.symlink_to(outside, target_is_directory=True)
    with pytest.raises(ValueError, match="symlink"):
        transport.transfer(source, alias / "escape", pins, publish=True)
    assert list(outside.iterdir()) == []


def test_existing_output_preserved(sample, tmp_path):
    source, pins, _ = sample
    output = tmp_path / "published"
    output.mkdir()
    sentinel = output / "sentinel"
    sentinel.write_bytes(b"keep")
    with pytest.raises(ValueError, match="must not exist"):
        transport.transfer(source, output, pins, publish=True)
    assert sentinel.read_bytes() == b"keep"
