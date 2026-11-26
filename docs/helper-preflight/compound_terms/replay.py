"""Replay the archived public helper; Python stdlib only, no product imports."""

import argparse
import hashlib
import json
import sys
import types
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE_SHA256 = "16fe91dbd2a8b5d5ad3133eef410110acbc617274007797f26ffd1bf0b55bdd7"
SOURCE_SIZE = 5668


def verified_bytes():
    data = (ROOT / "reviewed_source.py.txt").read_bytes()
    verify_bytes(data)
    return data


def verify_bytes(data):
    if len(data) != SOURCE_SIZE or hashlib.sha256(data).hexdigest() != SOURCE_SHA256:
        raise ValueError("Archived helper size/SHA-256 mismatch; refusing execution")


def isolated_helper(data):
    """Execute supplied bytes in a temporary module, never search.compound_terms.

    Normal replay verifies first. The separate mutation control intentionally
    supplies altered in-memory bytes, without changing the archive or pins.
    """
    name = "_compound_preflight_" + uuid.uuid4().hex
    module = types.ModuleType(name)
    sys.modules[name] = module  # dataclass decoration resolves its defining module
    try:
        exec(compile(data, str(ROOT / "reviewed_source.py.txt"), "exec"), module.__dict__)
        return module.parse_compound_duration
    finally:
        del sys.modules[name]


def cases():
    return json.loads((ROOT / "cases.json").read_text(encoding="utf-8"))


def assert_result(case, actual):
    assert actual == case["expected"], (
        f'{case["id"]}: expected {case["expected"]!r}, actual {actual!r}'
    )


def replay():
    helper = isolated_helper(verified_bytes())
    records = []
    for case in cases():
        original = case["input"]
        actual = helper(original)
        assert original == case["input"]
        assert_result(case, actual)
        records.append({**case, "actual": actual, "passed": True})
    return {"source_sha256": SOURCE_SHA256, "records": records}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = json.dumps(replay(), ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.write_text(report, encoding="utf-8")
    else:
        print(report, end="")


if __name__ == "__main__":
    main()
