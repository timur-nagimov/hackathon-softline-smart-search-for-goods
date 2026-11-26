"""Bounded synthetic permutation audit; these are never benchmark observations.

Run this file with Python to emit the complete four public-entry-point outputs.
Expected fractions and discounts below are independently tabulated, not obtained
from production helpers. Ranking order is meaningful; unrelated input order is not.
"""

import copy
import hashlib
import json
import tempfile
from itertools import permutations
from pathlib import Path

import pytest

from search.baseline import LiteralBaseline, WebsiteBaseline
from search.eval import evaluate_split
from search.metrics import evaluate
from search.models import Product

FIELDS = (
    "hit_at_1", "recall_at_4", "ndcg_at_10", "mrr",
    "empty_rate", "four_card_rate", "intent_accuracy",
)
D2 = 0.6309297535714575  # binary DCG discount at rank 2
TWO_HITS = (D2 + 0.5) / (1 + D2)  # hits at 2,3; ideal at 1,2


def row(qid, **changes):
    return {
        "query_id": qid, "query": "needle", "expected_product_keys": "a|b",
        "expected_category": "", "intent": "product", "phenomenon": "synthetic|tie",
        "split": "test", "rationale": "Synthetic permutation audit, not customer data",
        "answerable": "true", "family": "synthetic", **changes,
    }


def response(keys, intent="product"):
    return {
        "results": [{"product_key": key, "score": 7} for key in keys],
        "understanding": {"intent": intent},
    }


def check_values(summary, values, denominators):
    assert summary["denominators"] == dict(zip(FIELDS, denominators, strict=True))
    for field, expected in zip(FIELDS, values, strict=True):
        assert summary[field] == (None if expected is None else pytest.approx(expected)), field


def cohort():
    rows = [
        row("tie"), row("zero"),
        row("no", answerable="false", expected_product_keys="", intent="unknown"),
        row("missing"),
    ]
    rankings = {
        "tie": response("xxba"), "zero": response(""),
        "no": response("abxy", "unknown"), "missing": None,
    }
    changed = copy.deepcopy(rankings)
    changed["tie"]["results"].reverse()
    return rows, {"valid": rankings, "rank_changed": changed, "unavailable": {}}


def test_a1_a2_row_and_system_call_orders_preserve_cohort_and_source():
    rows, systems = cohort()
    before = copy.deepcopy((rows, systems))
    reference = {name: evaluate(rows, ranking) for name, ranking in systems.items()}
    check_values(reference["valid"]["aggregate"],
                 (0, 0.5, TWO_HITS / 2, 0.25, 1 / 3, 1 / 3, 1), (2, 2, 2, 2, 3, 3, 3))
    check_values(reference["rank_changed"]["aggregate"],
                 (0.5, 0.5, 0.5, 0.5, 1 / 3, 1 / 3, 1), (2, 2, 2, 2, 3, 3, 3))
    check_values(reference["unavailable"]["aggregate"], (None,) * 7, (0,) * 7)
    assert reference["valid"]["aggregate"]["metric_coverage"] == dict(zip(
        FIELDS, (2 / 3, 2 / 3, 2 / 3, 2 / 3, 3 / 4, 3 / 4, 3 / 4), strict=True,
    ))
    assert reference["valid"]["per_query"]["tie"]["duplicate_count"] == 1
    for ordered_rows in permutations(rows):
        for names in permutations(systems):
            for name in names:
                # Dict insertion order changes too; score ties are never sorted.
                rankings = dict(reversed(list(systems[name].items())))
                assert evaluate(iter(ordered_rows), rankings) == reference[name]
    assert (rows, systems) == before


def empty_universe():
    rows = [row("empty-category", expected_product_keys="", expected_category="void"),
            row("unavailable", expected_product_keys="", expected_category="void")]
    products = {key: {"product_key": key, "category_ids": ["outside"]} for key in "xy"}
    rankings = {"empty-category": response("xyx")}
    return rows, rankings, products


def test_a1_a2_empty_category_idcg_remains_unavailable_across_orders():
    rows, rankings, products = empty_universe()
    before = copy.deepcopy((rows, rankings, products))
    reference = evaluate(rows, rankings, products=products)
    check_values(reference["aggregate"], (0, 0, None, 0, 0, 0, 1), (1, 1, 0, 1, 1, 1, 1))
    assert reference["per_query"]["empty-category"]["relevant_set_size"] == 0
    for ordered_rows in permutations(rows):
        for keys in permutations(products):
            assert evaluate(ordered_rows, rankings, products={k: products[k] for k in keys}) == (
                reference
            )
    # Corrupting the universe to put x in the target category must be detectable.
    changed = copy.deepcopy(products)
    changed["x"]["category_ids"] = ["void"]
    check_values(evaluate(rows, rankings, products=changed)["aggregate"],
                 (1, 1, 1, 1, 0, 0, 1), (1,) * 7)
    assert (rows, rankings, products) == before


def write_snapshot(root, results, stamp, *, corrupt=False, query="needle"):
    root.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(results, sort_keys=True).encode()
    (root / "synthetic.saved.json").write_bytes(raw)
    record = {
        "query": query, "source_url": f"https://store.softline.ru/search/?query={query}",
        "fetched_at": stamp, "status": "ok", "provenance": "manual_import",
        "saved_by": "synthetic permutation control", "raw_path": "synthetic.saved.json",
        "sha256": "0" * 64 if corrupt else hashlib.sha256(raw).hexdigest(), "results": results,
    }
    (root / "record.json").write_text(json.dumps(record), encoding="utf-8")


def cache_inputs(root):
    products = [Product("a", "Alpha"), Product("b", "Beta")]
    roots = [root / name for name in ("a", "z", "newer-corrupt", "empty")]
    def card(name):
        return [{"name": name, "url": f"https://store.softline.ru/{name}/"}]
    write_snapshot(roots[0], card("Alpha"), "2026-11-26T12:00:00+00:00")
    # Same instant, different timezone spelling; lexical path breaks the tie.
    write_snapshot(roots[1], card("Beta"), "2026-11-26T15:00:00+03:00")
    write_snapshot(roots[2], card("Alpha"), "2026-11-27T12:00:00+00:00", corrupt=True)
    write_snapshot(roots[3], [], "2026-11-26T12:00:00+00:00", query="empty")
    rows = [row("one"), row("two", query="empty"), row("three", query="absent")]
    return roots, products, rows


def file_bytes(root):
    return {str(path): path.read_bytes() for path in root.rglob("*") if path.is_file()}


def test_a1_a2_equal_instant_cache_and_catalogue_orders_preserve_evidence(tmp_path):
    roots, products, rows = cache_inputs(tmp_path)
    before = file_bytes(tmp_path), copy.deepcopy((roots, products, rows))
    reference = WebsiteBaseline(roots, products).evaluate_queries(rows)
    assert reference[0]["one"]["results"][0]["product_key"] == "b"
    assert reference[0]["two"] == {"results": []}
    assert reference[0]["three"] is None
    assert reference[1]["statuses"] == {"ok": 2, "unavailable_missing": 1}
    for ordered_roots in permutations(roots):
        for ordered_products in permutations(products):
            for ordered_rows in permutations(rows):
                assert WebsiteBaseline(ordered_roots, ordered_products).evaluate_queries(
                    ordered_rows
                ) == reference
    # An invalid newer snapshot must not win, but making its hash valid changes
    # the selected result: this is a meaningful corrupted/valid control pair.
    only_corrupt = WebsiteBaseline([roots[2]], products).observation("needle")
    assert only_corrupt[0] is None
    assert only_corrupt[1]["status"] == "unavailable_raw_hash"
    assert (file_bytes(tmp_path), (roots, products, rows)) == before
    record = roots[2] / "record.json"
    data = json.loads(record.read_text())
    data["sha256"] = hashlib.sha256((roots[2] / data["raw_path"]).read_bytes()).hexdigest()
    record.write_text(json.dumps(data))
    assert WebsiteBaseline(roots, products).observation("needle")[0]["results"][0][
        "product_key"
    ] == "a"


def split_inputs(root):
    roots, website_products, _ = cache_inputs(root)
    # The source feed's offer order is deliberately opposite the product order.
    products = [Product("group:a", "Alpha"), Product("group:b", "Beta")]
    feed = root / "synthetic.xml"
    feed.write_text(
        '<yml_catalog><shop><offers><offer id="1" group_id="b"><name>needle B</name>'
        '<url>https://store.softline.ru/b/</url></offer><offer id="2" group_id="a">'
        '<name>needle A</name><url>https://store.softline.ru/a/</url></offer>'
        '</offers></shop></yml_catalog>'
    )
    rows = [row("one", expected_product_keys="group:a"),
            row("two", expected_product_keys="group:b"),
            row("three", query="absent", expected_product_keys="group:a")]
    rankings = {"one": response(["group:a"]), "two": None, "three": response([])}
    for product in website_products:
        product.product_key = "group:" + product.product_key
    return rows, rankings, products, feed, roots, website_products


def test_a1_a2_public_split_pairs_by_identity_not_repeated_query_or_row_order(tmp_path):
    rows, rankings, products, feed, roots, site_products = split_inputs(tmp_path)
    before = file_bytes(tmp_path), copy.deepcopy((rows, rankings, products, site_products))
    metadata = {p.product_key: p.to_dict() for p in products}
    naive = LiteralBaseline(feed, products)
    website = WebsiteBaseline(roots, site_products)
    reference = evaluate_split(rows, rankings, naive, website, metadata)
    check_values(reference["systems"]["engine"]["aggregate"],
                 (0.5, 0.5, 0.5, 0.5, 0.5, 0, 1), (2,) * 7)
    check_values(reference["systems"]["naive"]["aggregate"],
                 (1 / 3, 2 / 3, (1 + D2) / 3, 0.5, 1 / 3, 0, None), (3,) * 6 + (0,))
    check_values(reference["systems"]["website"]["aggregate"],
                 (0.5, 0.5, 0.5, 0.5, 0, 0, None), (2,) * 6 + (0,))
    paired = reference["comparisons"]["website"]
    assert paired["paired_queries"] == 1
    assert paired["delta"] == dict.fromkeys(FIELDS[:4], 1.0)
    assert paired["better_hit_and_recall"] is True
    assert paired["status"] == "blocked" and paired["superiority_established"] is False
    naive_pair = reference["comparisons"]["naive"]
    assert naive_pair["paired_queries"] == 2
    for field, expected in zip(FIELDS[:4], (0.5, 0, (1 - D2) / 2, 0.25), strict=True):
        assert naive_pair["delta"][field] == pytest.approx(expected)
    assert naive_pair["better_hit_and_recall"] is False
    assert all(check["passed"] is None for check in reference["thresholds"].values())
    reference["cases"].sort(key=lambda case: case["query_id"])
    for ordered_rows in permutations(rows):
        for ordered_products in permutations(products):
            actual = evaluate_split(
                ordered_rows, dict(reversed(list(rankings.items()))),
                LiteralBaseline(feed, ordered_products),
                WebsiteBaseline(reversed(roots), site_products),
                {p.product_key: p.to_dict() for p in ordered_products},
            )
            # Cases intentionally follow the supplied row order; compare by ID.
            assert [case["query_id"] for case in actual["cases"]] == [
                r["query_id"] for r in ordered_rows
            ]
            actual["cases"].sort(key=lambda case: case["query_id"])
            assert actual == reference
    assert (file_bytes(tmp_path), (rows, rankings, products, site_products)) == before


def public_outputs(root):
    """Complete actual public results for the report, with no metric projection."""
    rows, systems = cohort()
    first = {name: evaluate(rows, ranking) for name, ranking in systems.items()}
    rows, rankings, products = empty_universe()
    changed = copy.deepcopy(products)
    changed["x"]["category_ids"] = ["void"]
    second = {"empty_universe": evaluate(rows, rankings, products=products),
              "changed_universe": evaluate(rows, rankings, products=changed)}
    roots, products, rows = cache_inputs(root / "cache")
    third = {
        "selected": WebsiteBaseline(roots, products).evaluate_queries(rows),
        "corrupt_only": WebsiteBaseline([roots[2]], products).observation("needle"),
    }
    record = roots[2] / "record.json"
    data = json.loads(record.read_text())
    data["sha256"] = hashlib.sha256((roots[2] / data["raw_path"]).read_bytes()).hexdigest()
    record.write_text(json.dumps(data))
    third["repaired_hash"] = WebsiteBaseline(roots, products).observation("needle")
    rows, rankings, products, feed, roots, site_products = split_inputs(root / "split")
    fourth = evaluate_split(rows, rankings, LiteralBaseline(feed, products),
                            WebsiteBaseline(roots, site_products),
                            {p.product_key: p.to_dict() for p in products})
    return {"P1": first, "P2": second, "P3": third, "P4": fourth}


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="synthetic-metric-permutation-") as directory:
        print(json.dumps(public_outputs(Path(directory)), sort_keys=True, allow_nan=False))
