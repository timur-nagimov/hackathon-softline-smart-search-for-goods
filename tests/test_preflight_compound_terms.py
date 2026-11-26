"""Independent, synthetic, exact-snapshot T-1382 preflight (not runtime acceptance)."""

import hashlib
import json
import runpy
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REVIEW = Path(__file__).resolve().parents[1] / "docs/helper-preflight/compound_terms"
REPLAY = runpy.run_path(str(REVIEW / "replay.py"))
CASES = REPLAY["cases"]()


@pytest.mark.parametrize("case", CASES, ids=lambda case: case["id"])
def test_a1_pinned_public_helper_with_independent_expectation(case):
    helper = REPLAY["isolated_helper"](REPLAY["verified_bytes"]())
    original = case["input"]
    REPLAY["assert_result"](case, helper(original))
    assert case["input"] == original
    if case["expected"] is not None:
        assert [original[start:end] for start, end in case["expected"]["spans"]] == (
            case["span_texts"]
        )


def test_a2_archive_and_recorded_evidence_are_reproducible():
    data = REPLAY["verified_bytes"]()
    provenance = json.loads((REVIEW / "provenance.json").read_text(encoding="utf-8"))
    assert provenance["size_bytes"] == len(data)
    assert provenance["sha256"] == hashlib.sha256(data).hexdigest()
    before = set(sys.modules)
    actual = REPLAY["replay"]()
    assert not any(
        name.startswith("_compound_preflight_") for name in set(sys.modules) - before
    )
    recorded = json.loads((REVIEW / "results.json").read_text(encoding="utf-8"))
    assert actual == recorded
    assert (REVIEW / "reviewed_source.py.txt").read_bytes() == data


def test_a2_corrupted_archive_is_rejected_before_execution():
    data = REPLAY["verified_bytes"]()
    for corrupted in (data + b"\n", data.replace(b"summed > 0", b"summed < 0")):
        with pytest.raises(ValueError, match="size/SHA-256 mismatch"):
            REPLAY["verify_bytes"](corrupted)


def test_a2_standalone_replay_without_checkout_or_git_objects(tmp_path):
    target = tmp_path / "detached-review"
    shutil.copytree(REVIEW, target, ignore=shutil.ignore_patterns("__pycache__"))
    completed = subprocess.run(
        [sys.executable, "-I", str(target / "replay.py")],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=True,
        timeout=10,
    )
    assert json.loads(completed.stdout) == REPLAY["replay"]()
    assert completed.stderr == ""


def test_a2_or_boundary_oracle_detects_changed_implementation():
    data = REPLAY["verified_bytes"]()
    needle = "(?:и|and)".encode()
    assert data.count(needle) == 1
    mutated = data.replace(needle, needle[:-1] + b"|or)")
    helper = REPLAY["isolated_helper"](mutated)
    case = next(case for case in CASES if case["id"] == "or-not-additive")
    actual = helper(case["input"])
    assert actual["duration_months"] == 32
    with pytest.raises(AssertionError, match="or-not-additive"):
        REPLAY["assert_result"](case, actual)
    assert (REVIEW / "reviewed_source.py.txt").read_bytes() == data


def test_a2_return_mutation_does_not_change_later_calls_or_input():
    helper = REPLAY["isolated_helper"](REPLAY["verified_bytes"]())
    case = next(case for case in CASES if case["id"] == "quoted-model-numbers")
    original = case["input"]
    first = helper(original)
    first["duration_months"] = -999
    first["spans"][0][0] = -999
    REPLAY["assert_result"](case, helper(original))
    assert case["input"] == original
