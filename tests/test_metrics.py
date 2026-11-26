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


@pytest.mark.parametrize("strict_count", [0, 1])
def test_padding_a1_expected_product_only_in_fallback_has_zero_quality(strict_count):
    ranking = response("x", "a", "y", "z")
    for index, card in enumerate(ranking["results"]):
        card["relevant"] = index < strict_count
    result = evaluate([row()], {"q": ranking})
    per = result["per_query"]["q"]
    assert all(per[metric] == 0 for metric in QUALITY)
    assert per["result_count"] == per["raw_result_count"] == 4
    assert per["empty_rate"] == 0
    assert per["four_card_rate"] == per["intent_accuracy"] == 1
    assert result["aggregate"]["coverage"] == 1
    assert all(result["aggregate"]["denominators"][metric] == 1 for metric in METRICS)


@pytest.mark.parametrize(
    "strict_rank,hit,recall,ndcg,mrr",
    [
        (1, 1, 1, 1, 1),
        (4, 0, 1, 0.43067655807339306, 0.25),
        (10, 0, 0, 0.2890648263178879, 0.1),
        (11, 0, 0, 0, 1 / 11),
    ],
)
def test_padding_a1_cutoffs_use_positions_after_fallback_removal(
    strict_rank, hit, recall, ndcg, mrr
):
    ranking = response("padding", *(f"x{i}" for i in range(strict_rank - 1)), "a")
    ranking["results"][0]["relevant"] = False
    for card in ranking["results"][1:]:
        card["relevant"] = True
    per = evaluate([row()], {"q": ranking})["per_query"]["q"]
    assert per["hit_at_1"] == hit
    assert per["recall_at_4"] == recall
    assert per["ndcg_at_10"] == pytest.approx(ndcg)
    assert per["mrr"] == pytest.approx(mrr)


def test_padding_a1_category_fallback_does_not_require_retrieved_metadata():
    ranking = response("a", "x", "y", "z")
    for card in ranking["results"]:
        card["relevant"] = False
    products = {"a": {"category_ids": ["cat"]}}
    per = evaluate([row(keys="", category="cat")], {"q": ranking}, products=products)["per_query"][
        "q"
    ]
    assert all(per[metric] == 0 for metric in QUALITY)
    assert per["relevant_set_size"] == 1
    assert per["empty_rate"] == 0
    assert per["four_card_rate"] == 1


def test_padding_a1_first_duplicate_wins_before_relevance_filtering():
    ranking = response("a", "a", "x", "y", "z")
    ranking["results"][0]["relevant"] = False
    ranking["results"][1]["relevant"] = True
    per = evaluate([row()], {"q": ranking})["per_query"]["q"]
    assert all(per[metric] == 0 for metric in QUALITY)
    assert per["duplicate_count"] == 1
    assert per["result_count"] == 4
    assert per["four_card_rate"] == 1


@pytest.mark.parametrize("section", ["Популярное в категории", "Точное совпадение", "Fallback"])
def test_padding_a2_unflagged_baselines_use_labels_regardless_of_section(section):
    ranking = response("x", "a", "y", "z")
    for card in ranking["results"]:
        card["section"] = section
    per = evaluate([row()], {"q": ranking})["per_query"]["q"]
    assert per["hit_at_1"] == 0
    assert per["recall_at_4"] == 1
    assert per["mrr"] == 0.5
    assert per["ndcg_at_10"] == pytest.approx(0.6309297535714575)
    assert per["empty_rate"] == 0
    assert per["four_card_rate"] == 1


def test_padding_a2_noanswer_and_unavailable_keep_coverage_and_intent_semantics():
    ranking = response("a", "b", "c", "d", intent="unknown")
    for card in ranking["results"]:
        card["relevant"] = False
    rows = [row("observed", answerable=False, intent="unknown"), row("unavailable")]
    result = evaluate(rows, {"observed": ranking, "unavailable": None})
    observed = result["per_query"]["observed"]
    assert observed["relevance_status"] == "no_answer"
    assert all(observed[metric] is None for metric in QUALITY)
    assert observed["empty_rate"] == 0
    assert observed["four_card_rate"] == observed["intent_accuracy"] == 1
    assert all(result["per_query"]["unavailable"][metric] is None for metric in METRICS)
    assert result["aggregate"]["coverage"] == 0.5
    assert all(result["aggregate"]["denominators"][metric] == 0 for metric in QUALITY)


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


def test_a2_idcg_is_capped_at_ten_and_truncation_cannot_make_ndcg_perfect():
    keys = [f"a{i}" for i in range(12)]
    labels = [row(keys="|".join(keys))]
    complete = evaluate(labels, {"q": response(*keys)})["aggregate"]
    assert complete["ndcg_at_10"] == 1
    truncated = evaluate(labels, {"q": response(keys[0])})["aggregate"]
    # Ten ideal discounts sum to 4.5435593381; a lone top hit scores 1/IDCG.
    assert truncated["ndcg_at_10"] == pytest.approx(0.22009176629808017)
    assert truncated["recall_at_4"] == 1


def test_a2_partial_or_empty_category_universe_never_has_perfect_ndcg():
    labels = [row(keys="", category="cat")]
    partial = {"a": {"category_ids": ["cat"]}, "b": {}}
    per = evaluate(labels, {"q": response("a")}, products=partial)["per_query"]["q"]
    assert per["hit_at_1"] == 1
    assert per["relevant_set_size"] is per["ndcg_at_10"] is None
    empty = evaluate(labels, {"q": response()}, products={})["per_query"]["q"]
    assert empty["relevant_set_size"] == 0
    assert empty["ndcg_at_10"] is None
    assert empty["hit_at_1"] == empty["recall_at_4"] == empty["mrr"] == 0
    omitted = response("a")
    omitted["results"][0]["category_ids"] = ["cat"]
    with pytest.raises(ValueError, match="omits a returned"):
        evaluate(labels, {"q": omitted}, products={})


@pytest.mark.parametrize("understanding", [None, {}, {"intent": None}, {"intent": ""}])
def test_a1_missing_intent_has_separate_coverage_from_observed_ranking(understanding):
    ranking = response("a")
    ranking["understanding"] = understanding
    aggregate = evaluate([row()], {"q": ranking})["aggregate"]
    assert aggregate["hit_at_1"] == aggregate["coverage"] == 1
    assert aggregate["intent_accuracy"] is None
    assert aggregate["denominators"]["intent_accuracy"] == 0
    assert aggregate["metric_coverage"]["intent_accuracy"] == 0


@pytest.mark.parametrize("answerable", [True, False, "TRUE", " false "])
def test_a1_json_and_csv_answerability_agree(answerable):
    labels = row()
    labels["answerable"] = answerable
    result = evaluate([labels], {"q": response("a")})["per_query"]["q"]
    expected = answerable is True or answerable == "TRUE"
    assert result["answerable"] is expected
    assert result["hit_at_1"] == (1 if expected else None)


@pytest.mark.parametrize("answerable", [None, 1, 0, "", "yes"])
def test_a1_ambiguous_answerability_is_rejected(answerable):
    labels = row()
    labels["answerable"] = answerable
    with pytest.raises(ValueError, match="answerable"):
        evaluate([labels], {})


@pytest.mark.parametrize("query_id", [None, "", " ", 1])
def test_a1_invalid_query_ids_are_rejected(query_id):
    labels = row()
    labels["query_id"] = query_id
    with pytest.raises(ValueError, match="query_id"):
        evaluate([labels], {})


def test_a1_duplicate_query_id_cannot_overwrite_evidence():
    with pytest.raises(ValueError, match="unique"):
        evaluate([row(), row()], {"q": response("a")})


@pytest.mark.parametrize(
    "ranking",
    [
        [],
        {},
        {"results": None},
        {"results": ["a"]},
        {"results": [{}]},
        {"results": [{"product_key": " "}]},
        {"results": [], "understanding": "product"},
        {"results": [], "understanding": {"intent": 1}},
    ],
)
def test_a1_malformed_observations_are_rejected_instead_of_missing_or_zero(ranking):
    with pytest.raises(ValueError):
        evaluate([row()], {"q": ranking})


@pytest.mark.parametrize("metadata", [{"category_ids": "cat"}, {"category_path": [1]}])
def test_a2_malformed_category_metadata_is_rejected(metadata):
    ranking = response("a")
    ranking["results"][0].update(metadata)
    with pytest.raises(ValueError, match="lists of strings"):
        evaluate([row(keys="", category="cat")], {"q": ranking})


@pytest.mark.parametrize(
    "products", [[], {"a": None}, {1: {}}, {"": {}}, {"a": {"product_key": "b"}}]
)
def test_a2_malformed_catalogue_identities_are_rejected(products):
    with pytest.raises(ValueError):
        evaluate([row()], {"q": response("a")}, products=products)


@pytest.mark.parametrize(
    "field", ["intent", "phenomenon", "expected_product_keys", "expected_category"]
)
def test_a1_malformed_csv_labels_are_rejected_even_without_observations(field):
    labels = row()
    labels[field] = None
    with pytest.raises(ValueError, match=field):
        evaluate([labels], {})
