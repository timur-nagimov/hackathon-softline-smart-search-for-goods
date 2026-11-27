"""Replay the pinned public helper on explicitly recorded synthetic inputs."""

import hashlib
import json
import sys
import types
from copy import deepcopy
from pathlib import Path

from search.models import Product

ROOT = Path(__file__).resolve().parent


def verified_bytes(root=ROOT):
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    source = (root / "reviewed_source.py.txt").read_bytes()
    assert len(source) == manifest["size_bytes"], "reviewed source size mismatch"
    assert hashlib.sha256(source).hexdigest() == manifest["sha256"], "reviewed source SHA mismatch"
    return source


def load_helper(source):
    """Use the actual helper's imports without installing it as production code."""
    name = "search._exact_sku_preflight_snapshot"
    module = types.ModuleType(name)
    module.__package__ = "search"
    module.__file__ = str(ROOT / "reviewed_source.py.txt")
    previous = sys.modules.get(name)
    sys.modules[name] = module
    try:
        exec(compile(source, module.__file__, "exec"), module.__dict__)
    finally:
        if previous is None:
            del sys.modules[name]
        else:
            sys.modules[name] = previous
    return module.resolve_exact_sku


def assert_case(helper, case):
    products = [Product.from_dict(p) for p in deepcopy(case["input"]["products"])]
    before = deepcopy(products)
    actual = helper(case["input"]["query"], products)
    assert products == before, f'{case["id"]}: helper mutated caller products'
    assert actual == case["expected"], (
        f'{case["id"]}: expected {case["expected"]!r}, got {actual!r}'
    )
    return {**case, "actual": actual, "caller_unchanged": True}


def replay():
    helper = load_helper(verified_bytes())
    cases = json.loads((ROOT / "cases.json").read_text(encoding="utf-8"))
    return [assert_case(helper, case) for case in cases]


def replay_mutations(helper):
    """Change nested evidence in place, then restore it on the same catalogue."""
    cases = json.loads((ROOT / "cases.json").read_text(encoding="utf-8"))
    initial = next(case for case in cases if case["id"] == "nested-source-equal")
    products = [Product.from_dict(p) for p in deepcopy(initial["input"]["products"])]
    query = initial["input"]["query"]
    records = []
    for phase, date, expected in (
        ("agree", "2026-11-24", initial["expected"]),
        ("conflict", "2026-11-25", dict(
            product_key=None, sku="MUT-842Q", explicit=True, ambiguous=True,
        )),
        ("restore", "2026-11-24", initial["expected"]),
    ):
        products[0].variants[1].raw_fields["observations"][0]["date"] = date
        before = deepcopy(products)
        actual = helper(query, products)
        assert products == before, f"mutation {phase}: caller changed"
        assert actual == expected, f"mutation {phase}: expected {expected!r}, got {actual!r}"
        records.append(dict(
            id="nested-mutation-" + phase,
            input=dict(query=query, products=[p.to_dict() for p in before]),
            expected=expected, actual=actual, caller_unchanged=True,
        ))
    return records


if __name__ == "__main__":
    helper = load_helper(verified_bytes())
    print(json.dumps(dict(cases=replay(), mutations=replay_mutations(helper)),
                     ensure_ascii=False, indent=2, allow_nan=False))
