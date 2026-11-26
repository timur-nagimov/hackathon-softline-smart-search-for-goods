"""Tiny synthetic raw-JSON stock audit; no feed or frozen evaluation inputs.

Run this file with --record to retain exact input bytes and public observations.
The strict oracles permit conservative rejection without requiring an error string.
"""

import hashlib
import json
import sys
from copy import deepcopy
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from search.api import create_app
from search.build import load_products
from search.inspect_product import inspect_product
from search.rank import search
from search.suggest import suggest

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "docs/qa/json_stock_type_boundaries"
QUERY = "Synthetic Stockprobe"
INVALID = {
    "string-false": "false", "string-true": "true", "integer-zero": 0,
    "integer-one": 1, "empty-array": [], "empty-object": {}, "null": None,
    "nonempty-array": [False], "nonempty-object": {"in_stock": False},
}
CASES = [f"{scope}-{token}" for scope in ("variant", "aggregate") for token in INVALID]
CASES += ["valid-true", "valid-false", "aggregate-true-sku-false", "aggregate-false-sku-true"]
CASES += ["missing-variant", "missing-aggregate", "missing-both"]
CASES += [f"selection-{token}" for token in
          ("string-false", "integer-one", "nonempty-array", "nonempty-object")]


def canonical(value):
    # JSON comparison preserves the difference between false, 0, true and 1.
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False)


def sha(payload):
    return hashlib.sha256(payload).hexdigest()


def variant(sku, stock, price=40):
    return {
        "sku": sku, "name": QUERY, "url": f"https://example.test/synthetic/{sku}",
        "price": price, "oldprice": price + 20, "currency": "RUR", "available": stock,
        "params": [], "picture": None, "vendor_code": sku, "description": "",
        "raw_fields": {"synthetic": True, "source_stock": deepcopy(stock)},
    }


def input_rows(case):
    aggregate, stock = True, True
    variants = []
    if case.startswith("variant-"):
        stock = INVALID[case.removeprefix("variant-")]
    elif case.startswith("aggregate-") and case.removeprefix("aggregate-") in INVALID:
        aggregate, stock = INVALID[case.removeprefix("aggregate-")], False
    elif case == "valid-false" or case == "aggregate-true-sku-false":
        aggregate, stock = case != "valid-false", False
    elif case == "aggregate-false-sku-true":
        aggregate = False
    elif case.startswith("selection-"):
        stock = INVALID[case.removeprefix("selection-")]
        variants = [variant("z-boolean-true", True, 80)]
    rows = [{
        "product_key": "group:synthetic-stockprobe", "name": QUERY,
        "vendor": "Synthetic", "vendor_url": None, "category_ids": [],
        "category_path": [], "product_type": "софт",
        "variants": [variant("a-source", stock), *variants],
        "min_price": 40, "available": aggregate, "picture": None, "description": "",
        "raw_fields": {"synthetic": True, "catalog_date": "2026-11-25",
                       "note": "Invented raw JSON; not a supplied-feed observation"},
    }]
    if case in {"missing-variant", "missing-both"}:
        del rows[0]["variants"][0]["available"]
        del rows[0]["variants"][0]["raw_fields"]["source_stock"]
    if case in {"missing-aggregate", "missing-both"}:
        del rows[0]["available"]
    return rows


def attempt(call):
    try:
        return {"status": "accepted", "output": call()}
    except (ValueError, TypeError) as error:
        return {"status": "rejected", "error_type": type(error).__name__, "error": str(error)}


def observe(path):
    """Exercise real loader, rank, suggest, API startup and inspector on identical bytes."""
    before = path.read_bytes()
    rows = json.loads(before)
    result = {"input_sha256_before": sha(before), "source_rows": rows}
    loaded = []

    def load():
        loaded.extend(load_products(path))
        return [p.to_dict() for p in loaded]

    result["load"] = attempt(load)
    if result["load"]["status"] == "accepted":
        caller_before = canonical([p.to_dict() for p in loaded])
        result["rank"] = attempt(lambda: search(QUERY, loaded))
        result["suggest"] = attempt(lambda: suggest(QUERY, loaded))
        result["caller_preserved"] = caller_before == canonical([p.to_dict() for p in loaded])

    def api():
        # File-backed lifespan must take the same public load_products path.
        with TestClient(create_app(index_dir=path)) as client:
            output = {}
            requests = {
                "search": ("/search", {"q": QUERY}),
                "suggest": ("/suggest", {"q": QUERY}),
                "selection": ("/variant-badges", {
                    "product_key": rows[0]["product_key"], "sku": "a-source", "q": QUERY,
                }),
            }
            for name, (route, params) in requests.items():
                response = client.get(route, params=params)
                output[name] = {"http_status": response.status_code, "body": response.json()}
            output["catalogue_preserved"] = (
                canonical([p.to_dict() for p in client.app.state.products])
                == canonical(result["load"].get("output"))
            )
            return output

    result["api"] = attempt(api)
    result["inspection"] = attempt(lambda: inspect_product(path, rows[0]["product_key"]))
    result["input_sha256_after"] = sha(path.read_bytes())
    result["source_preserved"] = path.read_bytes() == before
    return result


@pytest.fixture(scope="module", params=CASES)
def observation(request, tmp_path_factory):
    path = tmp_path_factory.mktemp(request.param) / "products.json"
    payload = json.dumps(input_rows(request.param), ensure_ascii=False, indent=2) + "\n"
    path.write_text(payload, encoding="utf-8")
    return request.param, observe(path)


def ranked_outputs(record):
    if record.get("rank", {}).get("status") == "accepted":
        yield "rank", record["rank"]["output"]
    if record["api"]["status"] == "accepted":
        response = record["api"]["output"]["search"]
        assert response["http_status"] == 200
        yield "api", response["body"]


def test_a1_only_boolean_true_proves_stock(observation):
    case, record = observation
    originals = {v["sku"]: v for v in record["source_rows"][0]["variants"]}
    for entry, output in ranked_outputs(record):
        card, = output["results"]
        source = originals[card["selected_sku"]]
        bonus = card["score_components"]["availability"]
        stock = source.get("available", False)
        assert (bonus > 0) == (stock is True), (case, entry, source, bonus)
        selected = next(v for v in card["variants"] if v["sku"] == card["selected_sku"])
        # Raw unknown values may be retained only with an explicitly unknown verdict.
        if type(stock) is not bool:
            assert selected["available"] in (None, False) and type(
                selected["available"]
            ) in (type(None), bool), (case, entry, selected)
        else:
            assert selected["available"] is stock


def test_a1_true_sku_beats_malformed_stock_in_selection(observation):
    case, record = observation
    if not case.startswith("selection-"):
        return
    for entry, output in ranked_outputs(record):
        assert output["results"][0]["selected_sku"] == "z-boolean-true", (case, entry)
    suggestions = []
    if record.get("suggest", {}).get("status") == "accepted":
        suggestions.append(record["suggest"]["output"])
    if record["api"]["status"] == "accepted":
        suggestions.append(record["api"]["output"]["suggest"]["body"])
    for output in suggestions:
        assert output["products"][0]["url"].endswith("/z-boolean-true"), case


def test_a1_selection_evidence_requires_boolean_true(observation):
    case, record = observation
    if record["api"]["status"] == "rejected":
        return
    response = record["api"]["output"]["selection"]
    assert response["http_status"] == 200
    source = record["source_rows"][0]["variants"][0]
    assert bool(response["body"]["badges"]) == (source.get("available", False) is True), case


def test_a2_source_and_selected_sku_attribution(observation):
    case, record = observation
    assert record["source_preserved"]
    assert record["input_sha256_before"] == record["input_sha256_after"]
    if record["load"]["status"] == "accepted":
        assert record["caller_preserved"], case
    if record["api"]["status"] == "accepted":
        assert record["api"]["output"]["catalogue_preserved"], case
    originals = {v["sku"]: v for v in record["source_rows"][0]["variants"]}
    for entry, output in ranked_outputs(record):
        card, = output["results"]
        source = originals[card["selected_sku"]]
        assert card["url"] == source["url"], (case, entry)
        assert card["price"] == source["price"], (case, entry)
        assert card["variants"][0]["raw_fields"] == source["raw_fields"], (case, entry)


def test_a2_inspection_validates_stock_and_preserves_evidence(observation):
    case, record = observation
    rows = record["source_rows"]
    malformed = type(rows[0].get("available", False)) is not bool or any(
        type(v.get("available", False)) is not bool for v in rows[0]["variants"]
    )
    if malformed:
        assert record["inspection"]["status"] == "rejected", case
    else:
        report = record["inspection"]["output"]
        expected = deepcopy(rows[0])
        expected.setdefault("available", False)
        for sku in expected["variants"]:
            sku.setdefault("available", False)
        assert canonical(report["product"]) == canonical(expected), case
        assert report["source"]["products_sha256"] == record["input_sha256_before"]


def test_a1_valid_boolean_controls_are_accepted(observation):
    case, record = observation
    if case not in {"valid-true", "valid-false", "aggregate-true-sku-false",
                    "aggregate-false-sku-true", "missing-variant", "missing-aggregate",
                    "missing-both"}:
        return
    for entry in ("load", "rank", "suggest", "api", "inspection"):
        assert record[entry]["status"] == "accepted", (case, entry, record[entry])
    for entry in ("search", "suggest", "selection"):
        assert record["api"]["output"][entry]["http_status"] == 200
    for output in (record["suggest"]["output"],
                   record["api"]["output"]["suggest"]["body"]):
        assert output["products"][0]["url"] == record["source_rows"][0]["variants"][0]["url"]


def record_evidence():
    inputs = EVIDENCE / "inputs"
    inputs.mkdir(parents=True, exist_ok=True)
    observations = {}
    for case in CASES:
        path = inputs / f"{case}.json"
        payload = json.dumps(input_rows(case), ensure_ascii=False, indent=2) + "\n"
        # Refuse to overwrite previously captured source bytes with different data.
        if path.exists():
            assert path.read_bytes() == payload.encode("utf-8")
        else:
            path.write_text(payload, encoding="utf-8")
        observations[case] = observe(path)
    (EVIDENCE / "observations.json").write_text(
        json.dumps(observations, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(f"Recorded {len(observations)} synthetic cases in {EVIDENCE}")


if __name__ == "__main__":
    assert sys.argv[1:] == ["--record"]
    record_evidence()
