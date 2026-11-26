"""Independent oracle for the fixed 70-name evidence, without running retrieval."""

import copy
import gzip
import hashlib
import json
from pathlib import Path
from xml.etree import ElementTree

import pytest

ROOT = Path(__file__).resolve().parents[1] / "docs/audits/catalogue-name-sample"
OFFSETS = (0, 2000, 4000, 6000, 8000, 10000, 12000)


def read(name):
    path = ROOT / name
    return json.loads(gzip.decompress(path.read_bytes()) if name.endswith(".gz")
                      else path.read_bytes())


def observed_metrics(record):
    """Missing/malformed evidence is unscored; an observed empty list is a miss."""
    response = record.get("response")
    if record.get("status") != "observed" or not isinstance(response, dict):
        return None
    if response.get("query") != record["query"]:
        return None
    cards = response.get("results")
    if not isinstance(cards, list) or any(
        not isinstance(c, dict) or not isinstance(c.get("product_key"), str)
        or not isinstance(c.get("relevant"), bool) for c in cards
    ):
        return None
    if len({c["product_key"] for c in cards}) != len(cards):
        return None
    top = cards[:4]
    return (bool(top and top[0]["product_key"] == record["product_key"]
                 and top[0]["relevant"]),
            any(c["product_key"] == record["product_key"] and c["relevant"] for c in top))


def test_a1_fixed_plan_source_hashes_and_complete_observations():
    plan = read("plan.json")
    assert plan["offsets"] == list(OFFSETS) and plan["limit"] == 10
    assert plan["population"] == 12538 and plan["selected"] == 70
    source = read("selected-source.json.gz")
    assert len(source) == len(plan["names"]) == 70
    assert len({p["product_key"] for p in source}) == 70
    assert plan["names"] == [{"product_key": p["product_key"], "query": p["name"]}
                             for p in source]
    verification = read("verification.json")
    assert verification["expected"] == verification["observed"] == read("expected.json")
    assert verification["fts_products"] == 12538 and verification["sqlite_integrity"] == "ok"
    assert verification["observed"]["feed.xml"] == (
        "27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148")
    assert verification["observed"]["index/products.json"] == (
        "f59dc02ce25f843b2b735a3ab2ff0526926881ad0d3c98549cce9da64d21f4ab")
    totals = [0, 0]
    inventories = []
    all_rows = []
    for i, offset in enumerate(OFFSETS):
        report, raw = read(f"report-{offset}.json"), read(f"raw-{offset}.json.gz")
        assert read(f"command-{offset}.json")["returncode"] == 0
        assert report["status"] == raw["status"] == "observed"
        assert report["stable_inputs"] is True
        assert report["catalogue"]["products"] == 12538
        assert report["catalogue"]["variants"] == 136040
        assert report["selection"]["offset"] == offset
        assert report["selection"]["count"] == 10
        assert report["observed_at"] == raw["observed_at"]
        assert report["provenance"] == raw["provenance"]
        before = report["provenance"]["before"]
        assert before == report["provenance"]["after"]
        inventories.append(before["sha256"])
        for group, files in before["files"].items():
            assert all(r["stable_read"] for r in files.values())
            assert before["sha256"][group] == hashlib.sha256(json.dumps(
                {name: r["sha256"] for name, r in files.items()}, sort_keys=True,
            ).encode()).hexdigest()
        for name, info in before["files"]["catalogue"].items():
            assert info["sha256"] == verification["observed"]["index/" + name]
        assert {"knowledge/" + name: r["sha256"]
                for name, r in before["files"]["knowledge"].items()} == plan["knowledge"]
        assert len(report["rows"]) == len(raw["records"]) == 10
        measured = []
        for j, (row, record) in enumerate(zip(report["rows"], raw["records"], strict=True)):
            expected = plan["names"][i * 10 + j]
            assert {k: row[k] for k in expected} == expected
            assert {k: record[k] for k in expected} == expected
            metrics = observed_metrics(record)
            assert metrics is not None
            assert metrics == (row["self_hit1"], row["self_recall4"])
            cards = record["response"]["results"][:4]
            assert row["observed_top4_keys"] == [c["product_key"] for c in cards]
            assert row["relevant_top4_keys"] == [c["product_key"] for c in cards
                                                 if c["relevant"]]
            assert row["name_collision_keys"] == report["catalogue"][
                "name_collision_groups"].get(row["query"], [])
            measured.append(metrics)
        for column, metric in enumerate(("self_hit1", "self_recall4")):
            count = sum(pair[column] for pair in measured)
            assert report["summary"][metric] == {
                "numerator": count, "denominator": 10, "rate": count / 10}
            totals[column] += count
        all_rows.extend(report["rows"])
    assert all(inv == inventories[0] for inv in inventories)
    summary = read("summary.json")
    assert summary["self_hit1"] == totals[0]
    assert summary["self_recall4"] == totals[1]
    assert summary["observed"] == len(all_rows) == 70
    assert summary["selected_collision_rows"] == sum(bool(r["name_collision_keys"])
                                                     for r in all_rows)
    assert totals == [69, 69]
    assert summary["selected_collision_rows"] == 1
    assert summary["catalogue_exact_name_collision_groups"] == 584
    assert summary["catalogue_exact_name_collision_products"] == 1352


def test_a1_original_xml_names_and_separate_selected_sku_observations():
    source = {p["product_key"]: p for p in read("selected-source.json.gz")}
    originals = read("original-names.json")
    observations = read("observations.json")
    raw_by_key = {r["product_key"]: r for offset in OFFSETS
                  for r in read(f"raw-{offset}.json.gz")["records"]}
    requirement_states, relevant_cards = [], 0
    all_states = []
    for observation in observations:
        response = raw_by_key[observation["product_key"]]["response"]
        assert observation["constraints"] == response["understanding"]["constraints"]
        assert observation["all_top4_constraint_status"] == [
            {k: c[k] for k in ("product_key", "selected_sku", "relevant", "constraint_status")}
            for c in response["results"][:4]]
        all_states.extend(v for c in response["results"][:4]
                          for v in c["constraint_status"].values())
        product = source[observation["product_key"]]
        if product["product_key"].startswith("group:"):
            group = product["product_key"].split(":", 1)[1]
            assert ElementTree.fromstring(originals["categories"][group]).text == product["name"]
        else:
            assert originals["offers"][product["variants"][0]["sku"]]["name"] == product["name"]
        status = observation["self_constraint_status"]
        if status is not None:
            requirement_states.extend(status.values())
            selected = next(v for v in product["variants"]
                            if v["sku"] == observation["selected_sku"])
            assert selected == observation["selected_source"]
        else:
            assert observation["selected_source"] is None
        relevant_cards += observation["relevant_top4_count"]
    # These are engine assertions, not a manual suitability certification.
    assert requirement_states == ["match", "match"]
    assert all_states.count("unknown") == 6 and all_states.count("conflict") == 0
    assert read("summary.json")["all_top4_requirement_status_counts"] == {
        "unknown": 6, "match": 2}
    assert sum(r["self_constraint_status"] == {} for r in observations) == 67
    assert relevant_cards == 70
    assert sum(r["intent"] == "unknown" for r in observations) == 0
    assert sum(r["self_constraint_status"] is None for r in observations) == 1


def test_a1_archive_hashes():
    manifest = read("manifest.json")
    assert sum(p.stat().st_size for p in ROOT.rglob("*") if p.is_file()) < 15_000_000
    for name, expected in manifest.items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == expected


@pytest.mark.parametrize("damage", ["missing", "null", "malformed", "query", "relevance",
                                   "empty", "fallback", "duplicate"])
def test_a2_synthetic_missing_invalid_empty_cannot_be_success(damage):
    record = copy.deepcopy(read("raw-0.json.gz")["records"][0])
    if damage == "missing":
        record.pop("response")
    elif damage == "null":
        record["response"] = None
    elif damage == "malformed":
        record["response"]["results"] = {}
    elif damage == "query":
        record["response"]["query"] = "synthetic wrong query"
    elif damage == "relevance":
        record["response"]["results"][0].pop("relevant")
    elif damage == "empty":
        record["response"]["results"] = []
    elif damage == "fallback":
        for card in record["response"]["results"]:
            card["relevant"] = False
    else:
        record["response"]["results"] *= 2
    metrics = observed_metrics(record)
    assert metrics == (False, False) if damage in {"empty", "fallback"} else metrics is None
