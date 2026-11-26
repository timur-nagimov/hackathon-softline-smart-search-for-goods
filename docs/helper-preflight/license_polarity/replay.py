"""Replay an inert pinned helper, without importing production search modules."""

import hashlib
import json
from pathlib import Path
from types import ModuleType

ROOT = Path(__file__).resolve().parent
COMMIT = "c8f431d526453c3b3842f2d29a6e50ba06403544"
SOURCE_SHA256 = "a8e02601a06ff4d8dd0a58379557e2b4d9e4a8a9f54c94c0dddcad04740bacf9"
SOURCE_SIZE = 6178


def verified_source(data=None):
    if data is None:
        data = (ROOT / "reviewed_source.py.txt").read_bytes()
    assert len(data) == SOURCE_SIZE, "reviewed helper size mismatch"
    assert hashlib.sha256(data).hexdigest() == SOURCE_SHA256, "reviewed helper SHA mismatch"
    return data


def load_helper(data=None):
    """Mutated bytes are accepted only for explicitly named test controls."""
    module = ModuleType("preflight_license_polarity_snapshot")
    exec(compile(verified_source() if data is None else data, str(ROOT / "reviewed_source.py.txt"),
                 "exec"), module.__dict__)
    return module.parse_license_polarity


def cases():
    return json.loads((ROOT / "cases.json").read_text(encoding="utf-8"))


def expected_result(case):
    # The declarative oracle lists exact purchase phrases, independently of regexes.
    # Locate repeated phrases in order, not by searching for a type in the helper.
    cursor = 0
    spans = []
    for phrase in case["phrases"]:
        start = case["text"].index(phrase, cursor)
        cursor = start + len(phrase)
        spans.append([start, cursor])
    return {"license_type": case["positive"], "excluded_license_types": case["excluded"],
            "ambiguous": case["ambiguous"], "spans": spans}


def assert_case(helper, case):
    text = case["text"]
    original = text.encode("utf-8")
    actual = helper(text)
    assert text.encode("utf-8") == original, "caller input changed"
    assert actual == expected_result(case), f"{case['id']}: {actual!r}"


def replay():
    helper = load_helper()
    records = []
    for case in cases():
        expected = expected_result(case)
        actual = helper(case["text"])
        records.append({"id": case["id"], "input": case["text"], "reason": case["reason"],
                        "expected": expected, "actual": actual, "matches": actual == expected})
    return {"commit": COMMIT, "source_sha256": SOURCE_SHA256, "size_bytes": SOURCE_SIZE,
            "records": records}


if __name__ == "__main__":
    result = replay()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(0 if all(row["matches"] for row in result["records"]) else 1)
