"""Raw-token audit: synthetic JSON only, through real loader and public consumers.

Run this module directly with --record PATH to retain expected/actual observations.
No catalogue decoder is reimplemented here. A contradictory source must be rejected
or distinguishable from its unique-member control after loading and public search.
"""

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from search.api import create_app
from search.build import load_products
from search.inspect_product import inspect_product
from search.rank import search
from search.suggest import suggest

ROOT = Path(__file__).resolve().parents[1] / "docs/qa/json_duplicate_source_members"
MANIFEST = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
CASES = {case["id"]: case for case in MANIFEST["cases"]}
CONFLICTS = [case for case, spec in CASES.items() if spec["kind"] == "conflict"]
CONTROLS = [case for case, spec in CASES.items() if spec["kind"] == "control"]
QUERY, KEY = MANIFEST["query"], MANIFEST["product_key"]


def observe(case):
    """Retain real outcomes, including failure, without altering the raw source."""
    path = ROOT / "inputs" / f"{case}.json"
    before = path.read_bytes()
    result = {"case": case, "sha256": hashlib.sha256(before).hexdigest()}
    assert result["sha256"] == CASES[case]["sha256"], f"Source pin changed: {case}"
    try:
        products = load_products(path)
    except ValueError as error:
        result["loader"] = {"rejected": str(error)}
    else:
        result["loader"] = {"products": [product.to_dict() for product in products]}
        result["rank"] = search(QUERY, products)
        result["suggest"] = suggest("Synthetic Nimbus", products)
    try:
        result["inspection"] = {"report": inspect_product(path, KEY)}
    except ValueError as error:
        result["inspection"] = {"rejected": str(error)}
    # Startup independently reads the original file, rather than injecting models.
    try:
        with TestClient(create_app(index_dir=path)) as client:
            result["api"] = {}
            for name, route, params in [
                ("search", "/search", {"q": QUERY}),
                ("suggest", "/suggest", {"q": "Synthetic Nimbus"}),
                ("selection", "/variant-badges", {"product_key": KEY,
                                                  "sku": "SYN-LAST", "q": QUERY}),
                ("earlier_sku", "/variant-badges", {"product_key": KEY,
                                                    "sku": "SYN-FIRST", "q": QUERY}),
            ]:
                response = client.get(route, params=params)
                payload = response.json()
                if name == "search":
                    # The source filename is a UI label, not retained evidence.
                    result["catalog"] = payload.pop("catalog")
                result["api"][name] = {"status": response.status_code, "body": payload}
    except ValueError as error:
        result["api"] = {"rejected": str(error)}
    assert path.read_bytes() == before, f"Read-only entry point mutated {case}"
    return result


@pytest.fixture(scope="module")
def observed():
    return {case: observe(case) for case in CASES}


@pytest.mark.parametrize("case", CONFLICTS)
def test_a1_loader_cannot_erase_contradiction_into_unique_control(observed, case):
    actual = observed[case]["loader"]
    # Allows explicit rejection or retained evidence of any shape. It does not
    # prescribe an object_pairs_hook, a decoder policy or a new model field.
    assert "rejected" in actual or actual != observed["unique"]["loader"], (
        f"{case}: contradictory ordered source values "
        f"{CASES[case]['source_values_in_order']!r} became the unique control; "
        f"actual={actual!r}"
    )


@pytest.mark.parametrize("case", CONFLICTS)
def test_a1_public_api_cannot_certify_erased_contradiction(observed, case):
    actual = observed[case]["api"]
    assert "rejected" in actual or actual != observed["unique"]["api"], (
        f"{case}: /search, /suggest and exact SKU selection are indistinguishable "
        f"from an uncontradicted source; actual={actual!r}"
    )


@pytest.mark.parametrize("case", CONFLICTS)
def test_a1_inspector_explicitly_rejects_conflicting_member(observed, case):
    assert "Duplicate JSON field" in observed[case]["inspection"]["rejected"]


@pytest.mark.parametrize("case", CONTROLS)
def test_a2_controls_keep_documented_public_values_and_input_bytes(observed, case):
    result = observed[case]
    assert result["sha256"] == CASES[case]["sha256"]
    # A strict decoder may reject duplicate tokens even when values are equal.
    # Ordinary unique-member input and arbitrary nested metadata must load.
    if "rejected" in result["loader"]:
        assert CASES[case]["duplicate_members"]
        assert result["loader"]["rejected"]
        assert result["api"]["rejected"]
        return
    product = result["loader"]["products"][0]
    variant = product["variants"][0]
    assert (variant["sku"], variant["name"], variant["vendor_code"], variant["available"],
            variant["url"]) == (
        "SYN-LAST", "Synthetic Nimbus 5.0", "ARTICLE-LAST", True,
        "https://example.invalid/nimbus/last?x=1&x=2#sku",
    )
    assert result["api"]["search"]["status"] == 200
    assert result["api"]["suggest"]["status"] == 200
    assert result["api"]["selection"]["status"] == 200
    assert result["api"]["earlier_sku"]["status"] == 404
    assert result["api"]["search"]["body"] == result["rank"]
    assert result["api"]["suggest"]["body"] == result["suggest"]
    card = result["rank"]["results"][0]
    assert card["selected_sku"] == "SYN-LAST" and card["relevant"]
    assert card["constraint_status"] == {"version": "match"}
    if case == "same_values":
        assert result["loader"] == observed["unique"]["loader"]
        assert result["api"] == observed["unique"]["api"]
    if case == "metadata_unique":
        assert variant["raw_fields"]["annotation"] == {
            "sku": [7, "free text"], "available": "unparsed prose",
            "name": {"opaque": None}, "url": "not a source URL",
        }
    if case == "metadata_duplicate":
        assert variant["raw_fields"]["annotation"] == {
            "label": "final prose", "available": "not stock",
        }
    if CASES[case]["duplicate_members"]:
        assert "Duplicate JSON field" in result["inspection"]["rejected"]
    else:
        assert result["inspection"]["report"]["product"] == product


def test_a1_a2_inspection_cli_rejects_stock_conflict_without_overwriting(tmp_path):
    source = ROOT / "inputs/available.json"
    before = source.read_bytes()
    output = tmp_path / "inspection.json"
    output.write_text("previous retained observation", encoding="utf-8")
    completed = subprocess.run([
        sys.executable, "-m", "search.inspect_product", "--index", str(source),
        "--product-key", KEY, "--output", str(output),
    ], text=True, capture_output=True, timeout=20, check=False)
    assert completed.returncode == 1
    assert "Duplicate JSON field: available" in completed.stderr
    assert not completed.stdout and "Traceback" not in completed.stderr
    assert output.read_text(encoding="utf-8") == "previous retained observation"
    assert source.read_bytes() == before


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", type=Path, required=True)
    args = parser.parse_args()
    record = {
        "synthetic": True,
        "expected": {
            "A1": "Reject contradictory identity/offer members or retain distinguishable evidence",
            "A2": "Accept unique members/arbitrary metadata; document neutral duplicate policy",
        },
        "actual": {case: observe(case) for case in CASES},
    }
    args.record.write_text(json.dumps(record, indent=2, ensure_ascii=False, allow_nan=False)
                           + "\n", encoding="utf-8")
