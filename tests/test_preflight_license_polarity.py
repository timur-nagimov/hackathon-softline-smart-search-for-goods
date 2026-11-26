"""Independent strict review of c8f431d, never current-main integration evidence."""

import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1] / "docs/helper-preflight/license_polarity"
SPEC = importlib.util.spec_from_file_location(
    "license_polarity_preflight_replay", ROOT / "replay.py",
)
REPLAY = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(REPLAY)
CASES = REPLAY.cases()


def test_a2_archive_matches_independent_pins_and_manifest():
    data = REPLAY.verified_source()
    manifest = json.loads((ROOT / "source_manifest.json").read_text())
    assert manifest["commit"] == REPLAY.COMMIT
    assert manifest["path"] == "src/search/license_polarity.py"
    assert manifest["size_bytes"] == len(data) == REPLAY.SOURCE_SIZE
    assert manifest["sha256"] == hashlib.sha256(data).hexdigest() == REPLAY.SOURCE_SHA256


@pytest.mark.parametrize("case", CASES, ids=lambda case: case["id"])
def test_a1_a2_strict_public_helper_boundary(case):
    # Intentional strict failures preserve confirmed source defects until formal repair.
    # No xfail/skip or observed-wrong-value oracle is substituted for requirements.
    before = REPLAY.verified_source()
    try:
        REPLAY.assert_case(REPLAY.load_helper(), case)
    finally:
        assert REPLAY.verified_source() == before


def test_a2_committed_records_replay_exactly():
    recorded = json.loads((ROOT / "results.json").read_text())
    assert REPLAY.replay() == recorded


def test_a2_corrupt_source_is_rejected_before_execution():
    data = REPLAY.verified_source()
    corrupted = b"!" + data[1:]
    with pytest.raises(AssertionError, match="SHA mismatch"):
        REPLAY.verified_source(corrupted)
    with pytest.raises(AssertionError, match="size mismatch"):
        REPLAY.verified_source(data[:-1])
    assert REPLAY.verified_source() == data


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
