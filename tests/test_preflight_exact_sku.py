"""Strict review of the archived d92737d helper, independent of production imports."""

import hashlib
import importlib.util
import json
import sys
from copy import deepcopy
from itertools import permutations
from pathlib import Path

import pytest

from search.models import Product

ROOT = Path(__file__).resolve().parents[1] / "docs/helper-preflight/exact_sku"
SOURCE_SHA = "d4c0460493641c3d56b46ab204c60230ad51d5cde8b3226be6219d26cc54b277"
spec = importlib.util.spec_from_file_location("sku_preflight_replay", ROOT / "replay.py")
replay = importlib.util.module_from_spec(spec)
spec.loader.exec_module(replay)
cases = json.loads((ROOT / "cases.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def helper():
    return replay.load_helper(replay.verified_bytes())


def test_a2_archive_matches_independent_pin_and_author_material():
    source = replay.verified_bytes()
    assert len(source) == 2092
    assert hashlib.sha256(source).hexdigest() == SOURCE_SHA
    manifests = json.loads((ROOT / "author_manifest.json").read_text())
    names = {"src/search/exact_sku.py": "reviewed_source.py.txt",
             "tests/test_exact_sku_lookup.py": "author_tests.py.txt",
             "docs/exact-sku-lookup.md": "author_doc.md.txt"}
    assert {m["path"] for m in manifests} == set(names)
    for record in manifests:
        data = (ROOT / names[record["path"]]).read_bytes()
        assert len(data) == record["bytes"]
        assert hashlib.sha256(data).hexdigest() == record["sha256"]
        assert record["revision"] == "d92737da85ec1dc23e27ed0763e8b9362a78d5df"


@pytest.mark.parametrize("case", cases, ids=lambda case: case["id"])
def test_a1_strict_public_helper_records_and_permutations(helper, case):
    before = deepcopy(case)
    assert replay.assert_case(helper, case)["actual"] == case["expected"]
    for ordered in permutations(case["input"]["products"]):
        permuted = deepcopy(case)
        permuted["input"]["products"] = list(deepcopy(ordered))
        for product in permuted["input"]["products"]:
            product["variants"].reverse()
        replay.assert_case(helper, permuted)
    assert case == before


def test_a1_a2_nested_mutation_restore_has_no_stale_resolution(helper):
    records = replay.replay_mutations(helper)
    assert [r["actual"]["ambiguous"] for r in records] == [False, True, False]


def test_a2_recorded_outputs_replay_unchanged(helper):
    recorded = json.loads((ROOT / "results.json").read_text(encoding="utf-8"))
    assert recorded == dict(cases=replay.replay(), mutations=replay.replay_mutations(helper))


@pytest.mark.parametrize("damage", ["truncate", "same-size"])
def test_a2_corrupted_archive_rejected_before_execution(tmp_path, damage):
    source = replay.verified_bytes()
    damaged = source[:-1] if damage == "truncate" else b"!" + source[1:]
    (tmp_path / "reviewed_source.py.txt").write_bytes(damaged)
    (tmp_path / "manifest.json").write_bytes((ROOT / "manifest.json").read_bytes())
    with pytest.raises(AssertionError, match="size mismatch|SHA mismatch"):
        replay.verified_bytes(tmp_path)


@pytest.mark.parametrize("boundary,old,new", [
    ("ordered-source-list-conflict", " or variant != first", ""),
    ("nfc-distinct", "if variant.sku != token:",
     'if __import__("unicodedata").normalize("NFC", variant.sku) != '
     '__import__("unicodedata").normalize("NFC", token):'),
])
def test_a2_actual_helper_mutants_fail_strict_boundary_oracle(boundary, old, new):
    source = replay.verified_bytes().decode("utf-8")
    assert source.count(old) == 1
    mutant = replay.load_helper(source.replace(old, new).encode("utf-8"))
    case = next(case for case in cases if case["id"] == boundary)
    with pytest.raises(AssertionError, match="expected"):
        replay.assert_case(mutant, case)
    assert hashlib.sha256(replay.verified_bytes()).hexdigest() == SOURCE_SHA


def test_a2_mutating_helper_control_exposes_caller_changes():
    case = next(case for case in cases if case["id"] == "nested-source-equal")

    def bad_helper(query, products):
        products[0].variants[0].raw_fields["observations"][0]["date"] = "changed"
        return deepcopy(case["expected"])

    with pytest.raises(AssertionError, match="mutated caller"):
        replay.assert_case(bad_helper, case)


def test_a2_isolated_import_restores_module_and_results_are_fresh(helper):
    name = "search._exact_sku_preflight_snapshot"
    before = sys.modules.get(name)
    replay.load_helper(replay.verified_bytes())
    assert sys.modules.get(name) is before
    case = next(case for case in cases if case["id"] == "nested-source-equal")
    products = [Product.from_dict(deepcopy(p)) for p in case["input"]["products"]]
    actual = helper(case["input"]["query"], products)
    actual["product_key"] = "changed-by-caller"
    assert helper(case["input"]["query"], products) == case["expected"]
