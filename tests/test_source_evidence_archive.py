"""Portable historical bytes and synthetic corruption controls; no network access."""

import hashlib
import json
import shutil
import stat
import subprocess
import sys
import warnings
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "docs/audits/source-evidence-archive"
MANIFEST = ROOT / "docs/audits/source-evidence-20261126/manifest.json"
EXPECTED_MANIFEST = "26b0b2cb2d75f38f6804d7630e000a61c17c500e9c815342f17050b36e47861f"


def run_verifier(cwd, *args, script=ARCHIVE / "verify.py"):
    return subprocess.run(
        [sys.executable, str(script), *map(str, args)],
        cwd=cwd,
        text=True,
        capture_output=True,
        check=False,
        timeout=20,
    )


def test_portable_checkout_from_unrelated_cwd(tmp_path):
    checkout = tmp_path / "fresh checkout"
    archive_copy = checkout / "docs/audits/source-evidence-archive"
    shutil.copytree(ARCHIVE, archive_copy, ignore=shutil.ignore_patterns("__pycache__"))
    manifest_copy = checkout / "docs/audits/source-evidence-20261126/manifest.json"
    manifest_copy.parent.mkdir(parents=True)
    shutil.copyfile(MANIFEST, manifest_copy)
    cwd = tmp_path / "unrelated directory"
    cwd.mkdir()
    result = run_verifier(cwd, script=archive_copy / "verify.py")
    assert result.returncode == 0, result.stderr
    verified = json.loads(result.stdout)
    assert verified["verified_bodies"] == 18
    assert verified["manifest_sha256"] == EXPECTED_MANIFEST
    assert verified["conclusions"] == {"supported": 10, "partial": 7}
    assert not (checkout / "data").exists()
    assert list(cwd.iterdir()) == []  # Verifier never extracts captures.


def test_committed_budget_original_bindings_and_all_bodies():
    manifest_bytes = MANIFEST.read_bytes()
    assert hashlib.sha256(manifest_bytes).hexdigest() == EXPECTED_MANIFEST
    original = json.loads(manifest_bytes)
    inventory = json.loads((ARCHIVE / "inventory.json").read_bytes())
    assert len(inventory["sources"]) == 18
    with zipfile.ZipFile(ARCHIVE / "original-bodies.zip") as bundle:
        assert len(bundle.infolist()) == 18
        for ref, source in original["sources"].items():
            entry = inventory["sources"][ref]
            assert entry["observation"] == source  # URLs, original timestamps and SHA.
            data = bundle.read(source["capture"])
            assert hashlib.sha256(data).hexdigest() == source["sha256"]
            assert len(data) == entry["bytes"]
    additions = [p for p in ARCHIVE.rglob("*") if p.is_file() and "__pycache__" not in p.parts]
    assert sum(p.stat().st_size for p in additions) + Path(__file__).stat().st_size <= 20 * 1024**2


@pytest.mark.parametrize(
    ("defect", "message"),
    [
        ("altered", "body SHA-256 mismatch"),
        ("shortened", "body size mismatch"),
        ("missing", "missing or extra archive member"),
        ("extra", "missing or extra archive member"),
        ("duplicate", "duplicate archive member"),
        ("parent", "unsafe archive member"),
        ("absolute", "unsafe archive member"),
        ("backslash", "unsafe archive member"),
        ("drive", "unsafe archive member"),
        ("dot", "unsafe archive member"),
        ("symlink", "non-regular archive member"),
        ("directory", "non-regular archive member"),
        ("broken-zip", "Verification failed"),
        ("archive-comment", "archive SHA-256 mismatch"),
        ("nul", "unsafe archive member"),
        ("crc", "Bad CRC-32"),
        ("deflate", "Verification failed"),
    ],
)
def test_synthetic_archive_corruptions_fail_without_extraction(tmp_path, defect, message):
    changed = tmp_path / "changed.zip"
    with zipfile.ZipFile(ARCHIVE / "original-bodies.zip") as source:
        members = [(item, source.read(item)) for item in source.infolist()]
    first, body = members[0]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)  # Deliberate duplicate member control.
        with zipfile.ZipFile(changed, "w", compression=zipfile.ZIP_DEFLATED) as bundle:
            for index, (info, data) in enumerate(members):
                if index == 0:
                    if defect == "crc":
                        info.compress_type = zipfile.ZIP_STORED
                    if defect == "missing":
                        continue
                    if defect == "altered":
                        data = bytes([data[0] ^ 1]) + data[1:]
                    if defect == "shortened":
                        data = data[:-1]
                    if defect == "symlink":
                        info.external_attr = (stat.S_IFLNK | 0o777) << 16
                    if defect == "directory":
                        info.external_attr = (stat.S_IFDIR | 0o755) << 16
                bundle.writestr(info, data)
            extra = {
                "extra": "unexpected.html",
                "parent": "../escaped.html",
                "absolute": "/escaped.html",
                "backslash": "..\\escaped.html",
                "drive": "C:/escaped.html",
                "dot": "software/./escaped.html",
            }.get(defect)
            if extra:
                bundle.writestr(extra, b"synthetic unsafe/extra control")
            if defect == "duplicate":
                bundle.writestr(first, body)
            if defect == "archive-comment":
                bundle.comment = b"synthetic changed container"
    if defect == "broken-zip":
        changed.write_bytes(b"synthetic invalid ZIP")
    elif defect == "nul":
        name = first.filename.encode()
        changed.write_bytes(changed.read_bytes().replace(name, name[:-1] + b"\x00"))
    elif defect == "crc":
        changed.write_bytes(changed.read_bytes().replace(body, b"!" + body[1:], 1))
    elif defect == "deflate":
        import struct

        raw = bytearray(changed.read_bytes())
        name_length, extra_length = struct.unpack_from("<HH", raw, 26)
        raw[30 + name_length + extra_length] = 0xFF  # Invalid DEFLATE block type.
        changed.write_bytes(raw)
    before = set(tmp_path.rglob("*"))
    result = run_verifier(tmp_path, "--archive", changed)
    assert result.returncode == 1
    assert message in result.stderr, result.stderr
    assert result.stdout == ""
    assert set(tmp_path.rglob("*")) == before


@pytest.mark.parametrize("defect", ["url", "timestamp", "hash", "verdict", "whitespace"])
def test_synthetic_original_manifest_changes_fail(tmp_path, defect):
    original = json.loads(MANIFEST.read_bytes())
    if defect == "url":
        original["sources"]["S04"]["url"] = "https://example.invalid/synthetic"
    elif defect == "timestamp":
        original["sources"]["S04"]["retrieved_at"] = "2026-11-27T00:00:00+00:00"
    elif defect == "hash":
        original["sources"]["S04"]["sha256"] = "0" * 64
    elif defect == "verdict":
        original["records"][1]["verdict"] = "supported"
    changed = tmp_path / "manifest.json"
    changed.write_text(json.dumps(original) + ("\n\n" if defect == "whitespace" else ""))
    result = run_verifier(tmp_path, "--manifest", changed)
    assert result.returncode == 1
    assert "original manifest SHA-256 mismatch" in result.stderr


@pytest.mark.parametrize("field", ["url", "final_url", "retrieved_at", "sha256", "capture"])
def test_synthetic_inventory_binding_changes_fail(tmp_path, field):
    inventory = json.loads((ARCHIVE / "inventory.json").read_bytes())
    inventory["sources"]["S04"]["observation"][field] = "synthetic changed binding"
    changed = tmp_path / "inventory.json"
    changed.write_text(json.dumps(inventory))
    result = run_verifier(tmp_path, "--inventory", changed)
    assert result.returncode == 1
    assert "inventory source binding mismatch: S04" in result.stderr
