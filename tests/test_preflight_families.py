"""Dated T-1385 review of exact archived T-1377 bytes, independent of main integration."""

import hashlib
import json
from copy import deepcopy
from pathlib import Path
from types import ModuleType

import pytest

from search.models import Product

ROOT = Path(__file__).resolve().parents[1] / "docs/helper-preflight/families"
SOURCE_SHA = "9201ab4365e69c10d9243b8f3d803c48245f3441d02086a8d1e3d44632ef01d9"
PINS = {
    "reviewed_source.py.txt": (5030, SOURCE_SHA),
    "author_tests.py.txt": (
        14595, "48e93834b15e2599fdf8b4f33d9e0cccb58da5caf96d9ebca6065e5806b0a1b6"
    ),
    "author_interface.md.txt": (
        5342, "edb98e9135099f10c7f282b555315944efe01d9a4186236bcb6ed854b10d1588"
    ),
}
CASES = json.loads((ROOT / "cases.json").read_text(encoding="utf-8"))["cases"]


def _verify_source(source):
    if len(source) != 5030 or hashlib.sha256(source).hexdigest() != SOURCE_SHA:
        raise ValueError("reviewed helper size/SHA-256 mismatch")
    return source


def _compile_source(source):
    # No search.families import, package replacement, helper rewrite or persistent module state.
    module = ModuleType("t1385_isolated_archived_helper")
    code = compile(source, "T-1377@4bd408a:src/search/families.py", "exec")
    exec(code, module.__dict__)
    return module.hardware_family_identity


def _load_helper():
    return _compile_source(_verify_source((ROOT / "reviewed_source.py.txt").read_bytes()))


def _run_case(helper, case):
    products = [Product.from_dict(deepcopy(p)) for p in case["inputs"]]
    before = [p.to_dict() for p in products]
    actual = [helper(p) for p in products]
    assert [p.to_dict() for p in products] == before, case["id"]
    return actual


def _assert_case(case, actual):
    assert actual == case["expected"], case["id"]


def test_a2_archives_match_independent_pins():
    manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["revision"] == "4bd408a818fe3be4157c7591b8f8bf0658c4857a"
    assert {entry["archive"] for entry in manifest["files"]} == set(PINS)
    for entry in manifest["files"]:
        data = (ROOT / entry["archive"]).read_bytes()
        size, sha = PINS[entry["archive"]]
        assert entry["bytes"] == len(data) == size
        assert entry["sha256"] == hashlib.sha256(data).hexdigest() == sha
    frozen = json.loads((ROOT / "cases.json").read_text(encoding="utf-8"))
    assert frozen["source_sha256"] == SOURCE_SHA
    assert frozen["synthetic"] is True
    assert len(CASES) >= 6
    assert len({c["id"] for c in CASES}) == len(CASES)
    assert all(c["rationale"] and c["novelty"] for c in CASES)


@pytest.mark.parametrize("case", CASES, ids=lambda c: c["id"])
def test_a1_exact_public_helper_matches_independent_expectations(case):
    source_before = (ROOT / "reviewed_source.py.txt").read_bytes()
    actual = _run_case(_load_helper(), case)
    _assert_case(case, actual)
    observed = json.loads((ROOT / "observed.json").read_text(encoding="utf-8"))
    assert observed["source_sha256"] == SOURCE_SHA
    assert observed["actual"][case["id"]] == actual
    assert (ROOT / "reviewed_source.py.txt").read_bytes() == source_before


def test_a2_integrity_gate_rejects_altered_and_truncated_source():
    source = (ROOT / "reviewed_source.py.txt").read_bytes()
    for changed in (source[:-1], b"#" + source[1:]):
        with pytest.raises(ValueError, match="size/SHA-256 mismatch"):
            _compile_source(_verify_source(changed))


def test_a2_isolated_execution_errors_are_visible():
    # Explicit error controls must fail visibly, never become an unknown identity.
    with pytest.raises(SyntaxError):
        _compile_source(b"def broken(:\n")
    with pytest.raises(RuntimeError, match="review error control"):
        _compile_source(b'raise RuntimeError("review error control")\n')


def test_a2_helper_sensitive_control_detects_lost_vendor_cardinality():
    source = _verify_source((ROOT / "reviewed_source.py.txt").read_bytes())
    guard = b'or len(fields["vendor"]) != 1'
    assert source.count(guard) == 1
    # Only an isolated in-memory control changes; the reviewed archive stays exact.
    corrupted = source.replace(guard, b'or len(fields["vendor"]) < 1')
    case = next(c for c in CASES if c["id"] == "duplicate-identical-vendor")
    actual = _run_case(_compile_source(corrupted), case)
    assert actual[0]["proven"] is True  # The altered helper really crosses this boundary.
    with pytest.raises(AssertionError, match=case["id"]):
        _assert_case(case, actual)
    assert (ROOT / "reviewed_source.py.txt").read_bytes() == source


def test_a2_returned_evidence_mutation_and_reversal_cannot_contaminate_calls():
    helper = _load_helper()
    snapshots = {name: (ROOT / name).read_bytes() for name in PINS}
    frozen_cases = deepcopy(CASES)
    for case in reversed(CASES):
        products = [Product.from_dict(deepcopy(p)) for p in case["inputs"]]
        for product, expected in zip(products, case["expected"], strict=True):
            before = product.to_dict()
            result = helper(product)
            assert result == expected
            if result["evidence"]:
                result["evidence"][0]["vendor"]["value"] = "caller mutation"
            result["evidence"].append({"caller": "mutation"})
            result["key"] = "caller mutation"
            assert helper(product) == expected
            assert product.to_dict() == before
    assert CASES == frozen_cases
    assert {name: (ROOT / name).read_bytes() for name in PINS} == snapshots
