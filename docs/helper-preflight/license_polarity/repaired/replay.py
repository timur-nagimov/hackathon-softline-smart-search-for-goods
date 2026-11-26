"""Replay repaired Git bytes with the unchanged independent preflight oracle."""

import hashlib
import importlib.util
import json
from pathlib import Path
from types import ModuleType

ROOT = Path(__file__).resolve().parent
COMMIT = "bf3ad7158d4673e44efe7824f2f9e4f6e79f1933"
SOURCE_SHA256 = "e75935b20094ea50c88d99e6965c2d3bdfa1978ddd7ae4902055aaf4ab4119d8"
SOURCE_SIZE = 6357
SPEC = importlib.util.spec_from_file_location("historical_preflight", ROOT.parent / "replay.py")
HISTORICAL = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(HISTORICAL)
expected_result = HISTORICAL.expected_result
assert_case = HISTORICAL.assert_case


def verified_source(data=None):
    if data is None:
        data = (ROOT / "reviewed_source.py.txt").read_bytes()
    assert len(data) == SOURCE_SIZE, "reviewed helper size mismatch"
    assert hashlib.sha256(data).hexdigest() == SOURCE_SHA256, "reviewed helper SHA mismatch"
    return data


def load_helper(data=None):
    """Unverified explicit bytes are only for named in-memory mutation controls."""
    module = ModuleType("preflight_license_polarity_repaired_snapshot")
    exec(compile(verified_source() if data is None else data, str(ROOT / "reviewed_source.py.txt"),
                 "exec"), module.__dict__)
    return module.parse_license_polarity


def cases():
    # Original input/expected records remain the only oracle for those same 12 cases.
    return [*HISTORICAL.cases(),
            *json.loads((ROOT / "additional_cases.json").read_text(encoding="utf-8"))]


def replay():
    before = verified_source()
    helper = load_helper()
    records = []
    try:
        for case in cases():
            text = case["text"]
            original = text.encode("utf-8")
            expected = expected_result(case)
            actual = helper(text)
            assert text.encode("utf-8") == original, "caller input changed"
            records.append({"id": case["id"], "input": text, "reason": case["reason"],
                            "expected": expected, "actual": actual, "matches": actual == expected})
    finally:
        assert verified_source() == before
    return {"commit": COMMIT, "source_sha256": SOURCE_SHA256, "size_bytes": SOURCE_SIZE,
            "records": records}


if __name__ == "__main__":
    result = replay()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(0 if all(row["matches"] for row in result["records"]) else 1)
