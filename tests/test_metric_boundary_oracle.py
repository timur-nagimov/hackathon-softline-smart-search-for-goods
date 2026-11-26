"""Synthetic combinatorial controls, never catalogue or website quality estimates."""

from fractions import Fraction
from itertools import permutations

import pytest

from search.metrics import evaluate

# Independently tabulated binary DCG discounts for ranks 1..4. No production
# metric constants/helpers are used to construct expected values.
DISCOUNTS = (1.0, 0.6309297535714575, 0.5, 0.43067655807339306)
FIELDS = (
    "hit_at_1", "recall_at_4", "ndcg_at_10", "mrr",
    "empty_rate", "four_card_rate", "intent_accuracy",
)


def label(query_id, keys="a", category="", tags="", intent="product", answerable=True):
    return {
        "query_id": query_id, "query": "synthetic boundary control",
        "expected_product_keys": keys, "expected_category": category,
        "phenomenon": tags, "intent": intent, "answerable": answerable,
    }


def observation(cards, intent=None):
    return {"results": cards, "understanding": {"intent": intent}}


@pytest.mark.parametrize("target", ["explicit_keys", "category"])
def test_a1_a2_all_duplicate_flag_permutations_with_conflicting_categories(target):
    # Every card lies about membership. The complete catalogue is authoritative;
    # explicit acceptable identities still override that catalogue's category.
    products = {
        "a": {"category_ids": ["outside"]},
        "b": {"category_ids": ["C"]},
        "c": {"category_ids": ["C"]},
        "x": {"category_ids": ["outside"]},
    }
    cards = [
        {"product_key": "a", "relevant": False, "category_ids": ["C"]},
        {"product_key": "a", "relevant": True, "category_ids": ["C"]},
        {"product_key": "b", "category_ids": ["outside"]},
        {"product_key": "x", "relevant": True, "category_ids": ["C"]},
        {"product_key": "x", "relevant": False, "category_ids": ["C"]},
        {"product_key": "c", "relevant": False, "category_ids": ["outside"]},
    ]
    expected_keys = {"a", "b"} if target == "explicit_keys" else {"b", "c"}
    rows = [label("q", keys=" a | b | a " if target == "explicit_keys" else "", category="C")]
    for order in permutations(range(6)):
        # Select first occurrences by index comparison, independently of the
        # implementation's dictionary deduplication and metadata enrichment.
        first_positions = [
            i for i in range(6)
            if all(cards[order[j]]["product_key"] != cards[order[i]]["product_key"]
                   for j in range(i))
        ]
        strict_keys = [
            cards[order[i]]["product_key"] for i in first_positions
            if cards[order[i]].get("relevant", True)
        ]
        relevant_ranks = [i + 1 for i, key in enumerate(strict_keys) if key in expected_keys]
        first_rank = relevant_ranks[0] if relevant_ranks else None
        expected = (
            int(first_rank == 1), int(bool(relevant_ranks)),
            sum(DISCOUNTS[r - 1] for r in relevant_ranks) / (1 + DISCOUNTS[1]),
            Fraction(1, first_rank) if first_rank else 0,
            0, 1, 1,
        )
        report = evaluate(rows, {"q": observation([cards[i] for i in order], "product")},
                          products=products)
        per = report["per_query"]["q"]
        assert (per["result_count"], per["raw_result_count"], per["duplicate_count"]) == (4, 6, 2)
        assert per["relevant_set_size"] == 2
        assert per["target"] == ("product_keys" if target == "explicit_keys" else "category")
        for field, value in zip(FIELDS, expected, strict=True):
            assert per[field] == pytest.approx(float(value)), (order, field)
            assert report["aggregate"][field] == pytest.approx(float(value)), (order, field)
            assert report["aggregate"]["denominators"][field] == 1


def assert_summary(summary, values, denominators, eligible, counts):
    """Check manually supplied cohort fractions, including every denominator."""
    count_fields = (
        "queries", "observed", "unavailable", "answerable", "no_answer", "answerable_observed",
    )
    assert summary["counts"] == dict(zip(count_fields, counts, strict=True))
    assert summary["coverage"] == pytest.approx(float(Fraction(counts[1], counts[0])))
    assert summary["denominators"] == dict(zip(FIELDS, denominators, strict=True))
    for field, value, denominator, population in zip(
        FIELDS, values, denominators, eligible, strict=True
    ):
        assert summary[field] == (None if value is None else pytest.approx(float(value)))
        coverage = Fraction(denominator, population) if population else None
        assert summary["metric_coverage"][field] == (
            None if coverage is None else pytest.approx(float(coverage))
        )


def test_a1_a2_sparse_evidence_cohort_has_independent_phenomenon_denominators():
    # q1: first a is padding, later a cannot rescue it. Strict ranks are x,b;
    # explicit keys exclude x despite its C category. DCG=1/log2(3), IDCG=1+DCG.
    rows = [
        label("q1", "a|b", "C", "alias|typo|alias"),
        label("q2", "", "C", "category|typo", "software_category"),
        label("q3", "", "C", "category|unmapped", "software_category"),
        label("q4", tags="no_answer|alias", intent="unknown", answerable=False),
        label("q5", tags="alias|unavailable_only"),
        label("q6", tags="no_answer|unavailable_only", intent="unknown", answerable=False),
        label("q7", tags="typo"),
        label("q8", intent=""),
        label("q9", keys="", tags="unlabelled|category", intent="vendor"),
    ]
    rankings = {
        "q1": observation([
            {"product_key": "a", "relevant": False},
            {"product_key": "a", "relevant": True},
            {"product_key": "x", "category_ids": ["C"]},
            {"product_key": "b", "relevant": True},
        ], "vendor"),
        "q2": observation([
            {"product_key": "padding", "relevant": False},
            {"product_key": "x", "category_ids": []},
            {"product_key": "b", "category_ids": ["C"]},
        ]),
        "q3": observation([{"product_key": "unknown-category"}], "vendor"),
        "q4": observation([
            {"product_key": key, "relevant": False} for key in "abcd"
        ], "unknown"),
        "q5": None,  # unavailable website observation normalized by the caller
        # q6 is absent altogether; neither form is an observed empty search.
        "q7": observation([]),
        "q8": observation([{"product_key": "a"}], "product"),
        "q9": observation([{"product_key": "x"}], "vendor"),
    }
    report = evaluate(rows, rankings)
    n = 0.38685280723454163  # q1's hand-calculated nDCG
    expected_per = [
        (0, 1, n, Fraction(1, 2), 0, 0, 0),
        (0, 1, None, Fraction(1, 2), 0, 0, None),
        (None, None, None, None, 0, 0, 0),
        (None, None, None, None, 0, 1, 1),
        (None,) * 7,
        (None,) * 7,
        (0, 0, 0, 0, 1, 0, None),
        (1, 1, 1, 1, 0, 0, None),
        (None, None, None, None, 0, 0, 1),
    ]
    for row, values in zip(rows, expected_per, strict=True):
        per = report["per_query"][row["query_id"]]
        for field, value in zip(FIELDS, values, strict=True):
            assert per[field] == (None if value is None else pytest.approx(float(value)))
    assert_summary(
        report["aggregate"],
        (Fraction(1, 4), Fraction(3, 4), (n + 1) / 3, Fraction(1, 2),
         Fraction(1, 7), Fraction(1, 7), Fraction(1, 2)),
        (4, 4, 3, 4, 7, 7, 4), (7, 7, 7, 7, 9, 9, 8), (9, 7, 2, 7, 2, 6),
    )
    # Each tag has its own hand-enumerated eligible population. A duplicate alias
    # tag counts once; the blank tag on q8 creates no extra phenomenon bucket.
    groups = {
        "alias": ((0, 1, n, Fraction(1, 2), 0, Fraction(1, 2), Fraction(1, 2)),
                  (1, 1, 1, 1, 2, 2, 2), (2, 2, 2, 2, 3, 3, 3), (3, 2, 1, 2, 1, 1)),
        "typo": ((0, Fraction(2, 3), n / 2, Fraction(1, 3), Fraction(1, 3), 0, 0),
                 (3, 3, 2, 3, 3, 3, 1), (3, 3, 3, 3, 3, 3, 3), (3, 3, 0, 3, 0, 3)),
        "category": ((0, 1, None, Fraction(1, 2), 0, 0, Fraction(1, 2)),
                     (1, 1, 0, 1, 3, 3, 2), (3, 3, 3, 3, 3, 3, 3), (3, 3, 0, 3, 0, 3)),
        "unmapped": ((None, None, None, None, 0, 0, 0),
                     (0, 0, 0, 0, 1, 1, 1), (1,) * 7, (1, 1, 0, 1, 0, 1)),
        "no_answer": ((None, None, None, None, 0, 1, 1),
                      (0, 0, 0, 0, 1, 1, 1), (0, 0, 0, 0, 2, 2, 2), (2, 1, 1, 0, 2, 0)),
        "unavailable_only": ((None,) * 7, (0,) * 7, (1, 1, 1, 1, 2, 2, 2),
                             (2, 0, 2, 1, 1, 0)),
        "unlabelled": ((None, None, None, None, 0, 0, 1),
                       (0, 0, 0, 0, 1, 1, 1), (1,) * 7, (1, 1, 0, 1, 0, 1)),
    }
    assert set(report["per_phenomenon"]) == set(groups)
    for tag, expected in groups.items():
        assert_summary(report["per_phenomenon"][tag], *expected)
