"""Capture bounded public-entry evidence without swallowing the strict test failures."""

import hashlib
import json
import os
import platform
import runpy
import subprocess
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
TEST = ROOT / "tests/test_context_profile_conflicts.py"


def source_hashes():
    paths = [
        *sorted((ROOT / "src/search").glob("*.py")),
        *sorted((ROOT / "knowledge").glob("*")),
        TEST, Path(__file__), ROOT / "SPEC.md", ROOT / "docs/context-contract.md",
        ROOT / "pyproject.toml", ROOT / "uv.lock",
    ]
    return {
        str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in paths if path.is_file()
    }


if __name__ == "__main__":
    before = source_hashes()
    audit = runpy.run_path(str(TEST))
    records = {
        "synthetic": True,
        "negative_source_cases": [audit["negative_observation"](case) for case in audit[
            "NEGATIVE_CASES"
        ]],
        "explicit_constraints": [audit["explicit_observation"](query) for query in audit[
            "EXPLICIT_QUERIES"
        ]],
        "ties": audit["tied_observation"](),
        "invalid_profiles": [audit["invalid_observation"](profile) for profile in audit[
            "INVALID_PROFILES"
        ]],
    }
    assert source_hashes() == before
    payload = {
        "capture_utc": datetime.now(UTC).isoformat(),
        "hostname": platform.node(), "python": platform.python_version(),
        "pythonhashseed": os.environ.get("PYTHONHASHSEED"),
        "application_and_test_commit": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "origin_main": subprocess.check_output(
            ["git", "rev-parse", "origin/main"], cwd=ROOT, text=True
        ).strip(),
        "source_hashes_before_and_after": before,
        "notice": "Synthetic observations, not a successful strict test run or quality certificate",
        "records": records,
    }
    destination = Path(__file__).with_name("observations.json")
    destination.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    )
    print(f"Captured {len(records['negative_source_cases'])} negative-platform observations; "
          "strict pytest assertions remain authoritative.")
    print(f"{destination.name}: {destination.stat().st_size} bytes; "
          f"sha256={hashlib.sha256(destination.read_bytes()).hexdigest()}")
