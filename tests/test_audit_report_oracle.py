"""Independent synthetic rankings over unchanged committed fixture rows (T-1308).

These controls audit accounting, never catalogue quality or genuine website coverage.
Expected discounts/cohort fractions are hand tabulated, not production helpers.
"""

import copy
import hashlib
import json
import subprocess
import sys

import pytest

from search import project_path
from search.baseline import LiteralBaseline, WebsiteBaseline
from search.compare_reports import compare_reports
from search.eval import evaluate_split, thresholds, validate_engine_response
from search.feed import parse_feed
from search.metrics import evaluate

FIELDS = (
    "hit_at_1", "recall_at_4", "ndcg_at_10", "mrr",
    "empty_rate", "four_card_rate", "intent_accuracy",
)
BACKUPS = ("group:173614", "group:173615", "group:442025", "group:444870")
OTHER_BACKUP = "group:158326"
ANYDESK = "group:306539"
# Independent tabulation: d4, d5, d10, IDCG3, IDCG4.
D4, D5, D10 = 0.43067655807339306, 0.38685280723454163, 0.2890648263178879
IDEAL3, IDEAL4 = 2.1309297535714578, 2.5616063116448506


def label(qid, keys=ANYDESK, **changes):
    return {
        "query_id": qid, "query": "SYNTHETIC audit " + qid,
        "expected_product_keys": keys, "expected_category": "", "intent": "product",
        "phenomenon": "audit|audit", "split": "test", "answerable": "true",
        "family": "synthetic:audit", "rationale": "Synthetic accounting control; no tuning",
        **changes,
    }


@pytest.fixture(scope="module")
def catalogue():
    return {p.product_key: p.to_dict() for p in parse_feed(
        project_path("tests/fixtures/feed_sample.xml")
    )}


def card(catalogue, key, variant=0, **annotations):
    product = catalogue[key]
    selected = product["variants"][variant]
    return {
        "product_key": key, "name": product["name"],
        "category_ids": copy.deepcopy(product["category_ids"]),
        "selected_sku": selected["sku"], "url": selected["url"],
        "params": copy.deepcopy(selected["params"]), "score": 7,
        **annotations,
    }


def response(cards, intent="product"):
    return {"results": cards, "understanding": {"intent": intent},
            "relevant_count": sum(c.get("relevant") is True for c in cards)}


def assert_values(record, expected):
    assert {f: record[f] for f in FIELDS} == pytest.approx(dict(zip(FIELDS, expected, strict=True)))


@pytest.mark.parametrize("reverse", [False, True])
def test_a1_a2_three_hits_straddle_both_cutoffs_with_tied_sku_duplicate(catalogue, reverse):
    # Twelve distinct real fixture families. Hits have ranks 4,10,11; reversing
    # ties moves them to 2,3,9. Duplicate insertion never consumes a family rank.
    keys = list(catalogue)[:12]
    rows = [label("tail", "|".join(keys[i] for i in (3, 9, 10)))]
    cards = [card(catalogue, k, relevant=True) for k in keys]
    if reverse:
        cards.reverse()
    cards.insert(1, copy.deepcopy(cards[0]))
    ranking = response(cards)
    inputs = copy.deepcopy((rows, ranking, catalogue))
    result = evaluate(rows, {"tail": ranking}, products=catalogue)
    per = result["per_query"]["tail"]
    dcg = 0.6309297535714575 + 0.5 + 0.3010299956639812 if reverse else D4 + D10
    assert_values(per, (0, 1, dcg / IDEAL3, 1 / 2 if reverse else 1 / 4, 0, 1, 1))
    assert (per["result_count"], per["raw_result_count"], per["duplicate_count"]) == (12, 13, 1)
    assert per["relevant_set_size"] == 3
    assert (rows, ranking, catalogue) == inputs
    # An irrelevant item's arbitrarily large score cannot reorder caller input.
    ranking["results"][0]["score"] = 1000000
    assert evaluate(rows, {"tail": ranking}, products=catalogue) == result


def test_a1_a2_first_real_sku_fallback_cannot_be_rescued_by_later_family_row(catalogue):
    cards = [card(catalogue, ANYDESK, relevant=False),
             card(catalogue, ANYDESK, variant=1, relevant=True)]
    cards += [card(catalogue, k, relevant=False) for k in BACKUPS[:3]]
    rows = [label("fallback")]
    ranking = response(cards)
    original = copy.deepcopy(ranking)
    per = evaluate(rows, {"fallback": ranking})["per_query"]["fallback"]
    assert_values(per, (0, 0, 0, 0, 0, 1, 1))
    assert (per["result_count"], per["raw_result_count"], per["duplicate_count"]) == (4, 5, 1)
    assert ranking == original
    # Swapping the actual two SKU observations changes first family evidence.
    changed = copy.deepcopy(ranking)
    changed["results"][:2] = reversed(changed["results"][:2])
    altered = evaluate(rows, {"fallback": changed})["per_query"]["fallback"]
    assert_values(altered, (1, 1, 1, 1, 0, 1, 1))
    assert ranking == original


def test_a1_a2_binary_category_and_vendor_scoped_labels_with_grade_annotations(catalogue):
    # Category 1033 really has these five fixture families, one outside Cyberprotect.
    assert {k for k, p in catalogue.items() if "1033" in p["category_ids"]} == {
        OTHER_BACKUP, *BACKUPS,
    }
    cards = [card(catalogue, k, synthetic_grade=grade) for k, grade in zip(
        (OTHER_BACKUP, *BACKUPS), (3, 0, 1, 2, 9), strict=True
    )]
    rows = [
        label("category", "", expected_category="1033"),
        label("vendor", "|".join(BACKUPS), expected_category="1033"),
        label("single", BACKUPS[-1], expected_category="1033"),
    ]
    rankings = {r["query_id"]: response(copy.deepcopy(cards)) for r in rows}
    original = copy.deepcopy((rows, rankings, catalogue))
    result = evaluate(rows, rankings, products=catalogue)
    per = result["per_query"]
    assert_values(per["category"], (1, 1, 1, 1, 0, 1, 1))
    assert_values(per["vendor"], (0, 1, (0.6309297535714575 + 0.5 + D4 + D5) / IDEAL4,
                                  0.5, 0, 1, 1))
    assert_values(per["single"], (0, 0, D5, 0.2, 0, 1, 1))
    assert [per[q]["relevant_set_size"] for q in ("category", "vendor", "single")] == [5, 4, 1]
    assert (rows, rankings, catalogue) == original
    # Gains are binary by the frozen contract. Extra synthetic annotations cannot
    # turn category matches into partial gains or create product relevance.
    for ranking in rankings.values():
        for c in ranking["results"]:
            c["synthetic_grade"] = 100
    assert evaluate(rows, rankings, products=catalogue) == result
    assert (rows, catalogue) == (original[0], original[2])


def test_a1_a2_empty_category_universe_and_missing_target_have_distinct_denominators(catalogue):
    rows = [
        label("empty-category", "", expected_category="synthetic:absent-category"),
        label("missing-target", ""),
        label("no-answer", "", answerable="false", intent="unknown"),
        label("unavailable"),
    ]
    rankings = {
        "empty-category": response([]), "missing-target": response([]),
        "no-answer": response([], "unknown"), "unavailable": None,
    }
    result = evaluate(rows, rankings, products=catalogue)
    per = result["per_query"]
    assert_values(per["empty-category"], (0, 0, None, 0, 1, 0, 1))
    assert_values(per["missing-target"], (None, None, None, None, 1, 0, 1))
    assert_values(per["no-answer"], (None, None, None, None, 1, 0, 1))
    assert_values(per["unavailable"], (None,) * 7)
    assert [per[r["query_id"]]["relevance_status"] for r in rows] == [
        "available", "missing_target", "no_answer", "unavailable",
    ]
    assert per["empty-category"]["relevant_set_size"] == 0
    assert_values(result["aggregate"], (0, 0, None, 0, 1, 0, 1))
    assert result["aggregate"]["denominators"] == dict(zip(
        FIELDS, (1, 1, 0, 1, 3, 3, 3), strict=True
    ))
    assert result["aggregate"]["metric_coverage"] == pytest.approx(dict(zip(
        FIELDS, (1 / 3, 1 / 3, 0, 1 / 3, 3 / 4, 3 / 4, 3 / 4), strict=True
    )))
    assert all(t["passed"] is None for t in thresholds(result["aggregate"]).values())


def synthetic_report(catalogue, rows, rankings):
    # Real orchestration, literal baseline and missing-cache handling; fabricated
    # rankings/provenance belong solely to this clearly labelled audit dataset.
    products = parse_feed(project_path("tests/fixtures/feed_sample.xml"))
    split = evaluate_split(
        rows, rankings,
        LiteralBaseline(project_path("tests/fixtures/feed_sample.xml"), products),
        WebsiteBaseline([], products), catalogue,
    )
    fixture = project_path("tests/fixtures/feed_sample.xml").read_bytes()
    metric_code = project_path("src/search/metrics.py").read_bytes()

    def canonical(value):
        return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()

    quality = {
        "catalogue": {"products": len(catalogue), "variants": sum(
            len(p["variants"]) for p in catalogue.values()), "scope": "SYNTHETIC fixture audit",
            "source_sha256": hashlib.sha256(fixture).hexdigest()},
        "artifacts": {name: {"sha256": hashlib.sha256(content).hexdigest(), "bytes": len(content)}
                      for name, content in (("products.json", canonical(catalogue)),
                                            ("src/search/metrics.py", metric_code))},
        "datasets": {"synthetic-audit": {
            "csv_sha256": hashlib.sha256(canonical(rows)).hexdigest(), "manifest_sha256": None,
            "population": len(rows), "freeze": "SYNTHETIC, not a frozen evaluation set",
            "split_counts": {"test": len(rows)}, "metrics_contract": "binary audit control",
            "splits": {"test": split},
        }},
    }
    return {"schema_version": 1, "quality": quality,
            "quality_sha256": hashlib.sha256(canonical(quality)).hexdigest()}


def block(report):
    return report["quality"]["datasets"]["synthetic-audit"]["splits"]["test"]


def comparison_inputs(catalogue):
    rows = [label("left"), label("right"),
            label("no-answer", "", answerable="false", intent="unknown")]
    one = card(catalogue, ANYDESK, relevant=True)
    before = {"left": response([one]), "right": response([]),
              "no-answer": response([], "unknown")}
    after = copy.deepcopy(before)
    # Quality shares IDs; intent has different IDs despite equal denominators.
    before["right"]["understanding"] = {}
    after["left"]["understanding"] = {}
    after["right"] = response([copy.deepcopy(one)])
    return synthetic_report(catalogue, rows, before), synthetic_report(catalogue, rows, after)


def test_a1_a2_real_eval_comparison_distinguishes_metric_observation_sets(catalogue):
    before, after = comparison_inputs(catalogue)
    original = copy.deepcopy((before, after))
    result = compare_reports(before, after)
    assert result["status"] == "comparable", result["reasons"]
    assert result["headline_available"] is False
    measured = result["datasets"]["synthetic-audit"]["test"]["systems"]
    for metric in FIELDS[:4]:
        assert measured["engine"][metric] == {
            "before": 0.5, "after": 1, "delta": 0.5, "status": "measured",
            "denominator_before": 2, "denominator_after": 2,
            "coverage_before": 1, "coverage_after": 1,
        }
    assert measured["engine"]["intent_accuracy"] == {
        "before": 1, "after": 1, "delta": None, "status": "different observations",
        "denominator_before": 2, "denominator_after": 2,
        "coverage_before": 2 / 3, "coverage_after": 2 / 3,
    }
    for metric in FIELDS:
        assert measured["website"][metric] == {
            "before": None, "after": None, "delta": None, "status": "unavailable",
            "denominator_before": 0, "denominator_after": 0,
            "coverage_before": 0, "coverage_after": 0,
        }
    assert block(before)["website_evidence"]["statuses"] == {"unavailable_missing": 3}
    assert block(before)["comparisons"]["website"]["status"] == "blocked"
    assert block(before)["comparisons"]["website"]["paired_queries"] == 0
    assert (before, after) == original


def test_a1_a2_comparison_cli_valid_and_rehashed_denominator_error_preserve_inputs(
    catalogue, tmp_path,
):
    before, after = comparison_inputs(catalogue)
    paths = [tmp_path / "SYNTHETIC-before.json", tmp_path / "SYNTHETIC-after.json"]
    for path, report in zip(paths, (before, after), strict=True):
        path.write_text(json.dumps(report), encoding="utf-8")
    output = tmp_path / "comparison.md"
    command = [sys.executable, "-m", "search.compare_reports", *map(str, paths),
               "--output", str(output)]
    originals = [p.read_bytes() for p in paths]
    process = subprocess.run(command, capture_output=True, text=True, check=False)
    assert process.returncode == 0, process.stderr
    assert "different observations" in output.read_text()
    assert originals == [p.read_bytes() for p in paths]
    broken = copy.deepcopy(after)
    block(broken)["systems"]["engine"]["aggregate"]["denominators"]["mrr"] += 1
    broken["quality_sha256"] = hashlib.sha256(json.dumps(
        broken["quality"], sort_keys=True, ensure_ascii=False, allow_nan=False
    ).encode()).hexdigest()
    paths[1].write_text(json.dumps(broken), encoding="utf-8")
    altered = [p.read_bytes() for p in paths]
    process = subprocess.run(command, capture_output=True, text=True, check=False)
    assert process.returncode == 1, process.stderr
    result = compare_reports(before, broken)
    assert result["status"] == "incomparable" and result["datasets"] == {}
    assert result["reasons"] == [
        "Invalid measured report: Denominator contradicts per-query evidence: mrr"
    ]
    assert "No quality deltas" in output.read_text()
    assert altered == [p.read_bytes() for p in paths]
    assert (before, after) == comparison_inputs(catalogue)


@pytest.mark.parametrize("error", ["missing-count", "nonbool-flag", "understated-count"])
def test_a1_a2_engine_evidence_rejection_is_distinct_from_unavailable(catalogue, error):
    ranking = response([card(catalogue, ANYDESK, relevant=True)])
    validate_engine_response(ranking)
    changed = copy.deepcopy(ranking)
    if error == "missing-count":
        del changed["relevant_count"]
    elif error == "nonbool-flag":
        changed["results"][0]["relevant"] = 1
    else:
        changed["relevant_count"] = 0
    original = copy.deepcopy(changed)
    message = ("Engine relevant_count contradicts displayed retrieval cards"
               if error == "understated-count"
               else "Engine requires relevant_count and boolean card.relevant evidence")
    with pytest.raises(ValueError, match=message):
        validate_engine_response(changed)
    assert changed == original
    assert ranking["relevant_count"] == 1 and ranking["results"][0]["relevant"] is True
