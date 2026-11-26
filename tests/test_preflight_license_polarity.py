"""Strict repair review and historical failure evidence, never integration evidence."""

import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1] / "docs/helper-preflight/license_polarity"
SPEC = importlib.util.spec_from_file_location(
    "license_polarity_preflight_replay", ROOT / "repaired/replay.py",
)
REPLAY = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(REPLAY)
CASES = REPLAY.cases()
HISTORICAL = REPLAY.HISTORICAL


@pytest.mark.parametrize("snapshot", [HISTORICAL, REPLAY], ids=["original", "repair"])
def test_a2_archive_matches_independent_pins_and_manifest(snapshot):
    data = snapshot.verified_source()
    manifest = json.loads((snapshot.ROOT / "source_manifest.json").read_text())
    assert manifest["commit"] == snapshot.COMMIT
    assert manifest["path"] == "src/search/license_polarity.py"
    assert manifest["size_bytes"] == len(data) == snapshot.SOURCE_SIZE
    assert manifest["sha256"] == hashlib.sha256(data).hexdigest() == snapshot.SOURCE_SHA256


@pytest.mark.parametrize("case", CASES, ids=lambda case: case["id"])
def test_a1_a2_strict_public_helper_boundary(case):
    # The exact same strict oracle now executes against the separately pinned repair.
    # Historical failures are still required below; no expected semantics changed.
    before = REPLAY.verified_source()
    try:
        REPLAY.assert_case(REPLAY.load_helper(), case)
    finally:
        assert REPLAY.verified_source() == before


@pytest.mark.parametrize("snapshot", [HISTORICAL, REPLAY], ids=["original", "repair"])
def test_a2_committed_records_replay_exactly(snapshot):
    recorded = json.loads((snapshot.ROOT / "results.json").read_text())
    assert snapshot.replay() == recorded


@pytest.mark.parametrize("snapshot", [HISTORICAL, REPLAY], ids=["original", "repair"])
def test_a2_corrupt_source_is_rejected_before_execution(snapshot):
    data = snapshot.verified_source()
    corrupted = b"!" + data[1:]
    with pytest.raises(AssertionError, match="SHA mismatch"):
        snapshot.verified_source(corrupted)
    with pytest.raises(AssertionError, match="size mismatch"):
        snapshot.verified_source(data[:-1])
    assert snapshot.verified_source() == data


def test_a2_helper_sensitive_control_rejects_lost_coordination():
    data = REPLAY.verified_source()
    original = b"or (previous_negative and not boundaries and _COORDINATION.fullmatch(prefix))"
    assert data.count(original) == 1
    corrupted = data.replace(original, b"or False")
    case = next(case for case in CASES if case["id"] == "coordinated-negative-bare-control")
    REPLAY.assert_case(REPLAY.load_helper(), case)
    with pytest.raises(AssertionError, match=case["id"]):
        REPLAY.assert_case(REPLAY.load_helper(corrupted), case)
    assert REPLAY.verified_source() == data


def test_a1_original_defects_remain_reproducible_with_unchanged_strict_oracle():
    before = HISTORICAL.verified_source()
    try:
        original = HISTORICAL.replay()
        assert [row["id"] for row in original["records"] if not row["matches"]] == [
            "defect-any-in-coordinated-negative-list",
            "defect-the-in-coordinated-negative-list",
        ]
        assert REPLAY.cases()[:12] == HISTORICAL.cases()
        for case in HISTORICAL.cases():
            if case["id"].startswith("defect-"):
                with pytest.raises(AssertionError, match=case["id"]):
                    HISTORICAL.assert_case(HISTORICAL.load_helper(), case)
            else:
                HISTORICAL.assert_case(HISTORICAL.load_helper(), case)
    finally:
        assert HISTORICAL.verified_source() == before


def test_a2_repair_sensitive_control_rejects_original_coordination_grammar():
    before = REPLAY.verified_source()
    try:
        data = before.decode("utf-8")
        original = HISTORICAL.verified_source().decode("utf-8")
        start, end = "_COORDINATION =", "_BARE_NEW ="
        repaired_block = data[data.index(start):data.index(end)]
        original_block = original[original.index(start):original.index(end)]
        assert repaired_block != original_block
        corrupted = data.replace(repaired_block, original_block).encode("utf-8")
        case = next(case for case in CASES
                    if case["id"] == "defect-any-in-coordinated-negative-list")
        REPLAY.assert_case(REPLAY.load_helper(), case)
        with pytest.raises(AssertionError, match=case["id"]):
            REPLAY.assert_case(REPLAY.load_helper(corrupted), case)
    finally:
        assert REPLAY.verified_source() == before


def test_a2_detached_archive_cli_needs_no_checkout_git_or_production_modules(tmp_path):
    detached = tmp_path / "archive"
    shutil.copytree(ROOT, detached, ignore=shutil.ignore_patterns("__pycache__"))
    for relative, expected_exit in [(".", 1), ("repaired", 0)]:
        snapshot = detached / relative
        before = (snapshot / "reviewed_source.py.txt").read_bytes()
        result = subprocess.run(
            [sys.executable, "-I", str(snapshot / "replay.py")], cwd=tmp_path,
            capture_output=True, text=True, check=False,
        )
        assert result.returncode == expected_exit, result.stderr
        assert json.loads(result.stdout) == json.loads((snapshot / "results.json").read_text())
        assert (snapshot / "reviewed_source.py.txt").read_bytes() == before
