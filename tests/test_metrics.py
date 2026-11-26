"""Independent, hand-ranked synthetic examples, never measured catalogue quality."""

import copy
import json

import pytest

from search.metrics import METRICS, QUALITY, evaluate, percentile95, safe_ratio


def row(query_id="q", keys="a", *, category="", answerable=True, tags="alias", intent="product"):
    return {
        "query_id": query_id,
        "query": "synthetic query",
        "expected_product_keys": keys,
        "expected_category": category,
        "answerable": str(answerable).lower(),
        "phenomenon": tags,
        "intent": intent,
        "split": "test",
    }


def response(*keys, intent="product"):
    return {"results": [{"product_key": key} for key in keys], "understanding": {"intent": intent}}


def test_a1_hand_computed_quality_cardinality_intent_and_coverage():
    rows = [
        row("a", "a|b", tags="alias|typo|alias"),
        row("b", "z", tags="typo"),
        row("c", "", answerable=False, tags="no_answer", intent="unknown"),
        row("d", "a", tags="empty"),
        row("e", "a", tags="alias"),
        row("f", "", answerable=False, tags="no_answer", intent="unknown"),
    ]
    rankings = {
        "a": response("x", "a", "y", "b", intent="vendor"),
        "b": response("z", "z", "x", "y"),
        "c": response("p", "q", "r", "s", intent="unknown"),
        "d": {"results": []},
        "e": None,
        # f has no cached observation at all.
    }
    result = evaluate(rows, rankings)
    per = result["per_query"]
    # a: relevant at ranks 2,4. DCG=.6309297536+.4306765581;
    # IDCG=1+.6309297536, so nDCG=.6509209298 and reciprocal rank=1/2.
    assert per["a"]["ndcg_at_10"] == pytest.approx(0.6509209298071326)
    assert per["a"]["recall_at_4"] == 1
    assert per["a"]["mrr"] == 0.5
    assert per["b"]["result_count"] == 3
    assert per["b"]["raw_result_count"] == 4
    assert per["b"]["duplicate_count"] == 1
    assert per["b"]["four_card_rate"] == 0
    assert all(per["c"][metric] is None for metric in QUALITY)
    assert per["c"]["relevance_status"] == "no_answer"
    assert per["d"]["empty_rate"] == 1
    assert all(per["d"][metric] == 0 for metric in QUALITY)
    for query_id in ("e", "f"):
        assert per[query_id]["observed"] is False
        assert per[query_id]["relevance_status"] == "unavailable"
        assert all(per[query_id][metric] is None for metric in METRICS)

    aggregate = result["aggregate"]
    assert aggregate["counts"] == {
        "queries": 6,
        "observed": 4,
        "unavailable": 2,
        "answerable": 4,
        "no_answer": 2,
        "answerable_observed": 3,
    }
    assert aggregate["hit_at_1"] == pytest.approx(1 / 3)
    assert aggregate["recall_at_4"] == pytest.approx(2 / 3)
    assert aggregate["ndcg_at_10"] == pytest.approx((0.6509209298071326 + 1) / 3)
    assert aggregate["mrr"] == 0.5
    assert aggregate["empty_rate"] == 0.25
    assert aggregate["four_card_rate"] == 0.5
    assert aggregate["intent_accuracy"] == pytest.approx(2 / 3)
    assert aggregate["denominators"] == {
        **dict.fromkeys(QUALITY, 3),
        "empty_rate": 4,
        "four_card_rate": 4,
        "intent_accuracy": 3,
    }
    assert aggregate["coverage"] == pytest.approx(4 / 6)
    assert aggregate["metric_coverage"]["hit_at_1"] == 0.75
    assert aggregate["metric_coverage"]["intent_accuracy"] == 0.5
    assert result["per_phenomenon"]["alias"]["counts"]["queries"] == 2
    assert result["per_phenomenon"]["alias"]["coverage"] == 0.5
    assert result["per_phenomenon"]["typo"]["hit_at_1"] == 0.5


@pytest.mark.parametrize("rankings", [{}, {"q": None}])
def test_a1_no_observations_are_unavailable_never_zero_quality(rankings):
    aggregate = evaluate([row()], rankings)["aggregate"]
    assert all(aggregate[metric] is None for metric in METRICS)
    assert all(count == 0 for count in aggregate["denominators"].values())
    assert aggregate["coverage"] == 0


def test_a1_zero_denominators_noanswer_and_unlabelled_rows():
    empty = evaluate([], {})["aggregate"]
    assert all(empty[metric] is None for metric in METRICS)
    assert empty["coverage"] is None
    assert all(value is None for value in empty["metric_coverage"].values())
    noanswer = evaluate([row(keys="", answerable=False)], {"q": response()})["aggregate"]
    assert all(noanswer[metric] is None for metric in QUALITY)
    assert noanswer["empty_rate"] == 1
    assert noanswer["four_card_rate"] == 0
    assert noanswer["intent_accuracy"] == 1
    unlabelled = evaluate([row(keys="", intent="")], {"q": response("a")})
    assert unlabelled["per_query"]["q"]["relevance_status"] == "missing_target"
    assert unlabelled["aggregate"]["intent_accuracy"] is None
    assert safe_ratio(0, 0) is None
    assert safe_ratio(0, 2) == 0


def test_a2_acceptable_alternatives_are_not_all_required_for_recall():
    per = evaluate([row(keys="a|b|a")], {"q": response("b")})["per_query"]["q"]
    assert per["hit_at_1"] == per["recall_at_4"] == per["mrr"] == 1
    assert per["relevant_set_size"] == 2
    # Only one of two equally relevant alternatives returned; IDCG=1+1/log2(3).
    assert per["ndcg_at_10"] == pytest.approx(0.6131471927654584)


def test_a2_keys_preserve_vendor_scope_even_when_category_also_labelled():
    ranking = response("other-vendor", "a")
    for card in ranking["results"]:
        card["category_ids"] = ["backup"]
    per = evaluate([row(category="backup")], {"q": ranking})["per_query"]["q"]
    assert per["hit_at_1"] == 0
    assert per["recall_at_4"] == 1
    assert per["mrr"] == 0.5
    assert per["ndcg_at_10"] == pytest.approx(0.6309297535714575)


@pytest.mark.parametrize(
    "category,field", [("cat-1", "category_ids"), ("Серверы", "category_path")]
)
def test_a2_category_only_uses_actual_membership_without_inventing_fullset(category, field):
    ranking = response("x", "a", "b")
    ranking["results"][0][field] = ["not-" + category]
    ranking["results"][0]["name"] = category
    for card in ranking["results"][1:]:
        card[field] = [category]
    result = evaluate([row(keys="", category=category)], {"q": ranking})
    per = result["per_query"]["q"]
    assert per["hit_at_1"] == 0
    assert per["recall_at_4"] == 1
    assert per["mrr"] == 0.5
    assert per["ndcg_at_10"] is None
    assert per["relevant_set_size"] is None
    assert result["aggregate"]["denominators"]["ndcg_at_10"] == 0
    assert result["aggregate"]["metric_coverage"]["ndcg_at_10"] == 0


def test_a2_complete_category_catalogue_provides_ideal_and_enriches_cards():
    products = {
        "a": {"category_ids": ["cat"]},
        "b": {"category_ids": ["cat"]},
        "c": {"category_ids": ["cat"]},
        "x": {"category_ids": ["other"]},
    }
    result = evaluate([row(keys="", category="cat")], {"q": response("x", "a")}, products=products)
    per = result["per_query"]["q"]
    assert per["relevant_set_size"] == 3
    # Relevant at rank 2; IDCG=1+.6309297536+.5.
    assert per["ndcg_at_10"] == pytest.approx(0.2960819109658652)
    assert per["recall_at_4"] == 1
    assert result["aggregate"]["metric_coverage"]["ndcg_at_10"] == 1


def test_a2_unknown_category_metadata_differs_from_known_empty_category():
    unknown = evaluate([row(keys="", category="cat")], {"q": response("a")})
    assert unknown["per_query"]["q"]["relevance_status"] == "missing_category_metadata"
    assert all(unknown["aggregate"][metric] is None for metric in QUALITY)
    ranking = response("a")
    ranking["results"][0]["category_ids"] = []
    known = evaluate([row(keys="", category="cat")], {"q": ranking})
    assert known["aggregate"]["hit_at_1"] == 0
    assert known["aggregate"]["recall_at_4"] == 0
    assert known["aggregate"]["mrr"] == 0


def test_a2_deduplicate_before_cutoffs_ignore_skus_and_preserve_score_ties():
    ranking = response("x", "x", "y", "z", "a")
    for index, card in enumerate(ranking["results"]):
        card.update(score=5, selected_sku=str(index), variants=[{"sku": str(index)}])
    per = evaluate([row()], {"q": ranking})["per_query"]["q"]
    assert per["result_count"] == 4
    assert per["four_card_rate"] == per["recall_at_4"] == 1
    assert per["mrr"] == 0.25
    assert per["ndcg_at_10"] == pytest.approx(0.43067655807339306)
    ranking["results"].reverse()
    assert evaluate([row()], {"q": ranking})["aggregate"]["hit_at_1"] == 1


def test_a2_cutoff_ten_and_mrr_use_correct_horizons():
    at_five = evaluate([row()], {"q": response("b", "c", "d", "e", "a")})["aggregate"]
    assert at_five["recall_at_4"] == 0
    assert at_five["mrr"] == 0.2
    assert at_five["ndcg_at_10"] == pytest.approx(0.38685280723454163)
    beyond_ten = response(*(f"x{i}" for i in range(10)), "a")
    per = evaluate([row()], {"q": beyond_ten})["per_query"]["q"]
    assert per["ndcg_at_10"] == per["recall_at_4"] == 0
    assert per["mrr"] == pytest.approx(1 / 11)


@pytest.mark.parametrize("size,expected", [(1, 1), (2, 2), (20, 19), (21, 20), (100, 95)])
def test_a2_p95_nearest_rank_reproducible_including_ties(size, expected):
    assert percentile95(reversed(range(1, size + 1))) == expected
    assert percentile95([7] * size) == 7
    assert percentile95([]) is None
    assert percentile95([0, 0.25]) == 0.25


@pytest.mark.parametrize("invalid", [True, False, "1", None, float("nan"), float("inf"), -1])
def test_a2_p95_rejects_invalid_samples(invalid):
    with pytest.raises(ValueError, match="finite nonnegative"):
        percentile95([1, invalid])


def test_a1_a2_json_serializable_deterministic_and_inputs_unchanged():
    rows, rankings = [row()], {"q": response("x", "a")}
    before = copy.deepcopy((rows, rankings))
    first = evaluate(rows, rankings)
    assert json.loads(json.dumps(first, allow_nan=False)) == first
    assert evaluate(iter(rows), rankings) == first
    assert (rows, rankings) == before
    first["definitions"]["recall_at_4"] = "caller modified its result"
    assert evaluate(rows, rankings)["definitions"] != first["definitions"]
