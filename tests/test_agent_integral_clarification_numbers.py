"""Check numeric notation through the actual task form and /agent/clarify."""

import pytest
from test_agent_partial_answers import COMPUTERS, OFFICE, WINDOWS, exercise
from test_agent_partial_answers import client as client

MAX_COUNT = "9007199254740991"


@pytest.mark.parametrize(
    ("query", "axis", "typed", "digits", "os"),
    [
        (OFFICE, "users", "10.0", "10", "Astra Linux"),
        (OFFICE, "users", "1e1", "10", "Astra Linux"),
        (OFFICE, "users", "0.5e2", "50", None),
        (COMPUTERS, "devices", "120e-1", "12", None),
        (OFFICE, "users", MAX_COUNT, MAX_COUNT, None),
        (COMPUTERS, "devices", "900719925474099.1e1", MAX_COUNT, None),
    ],
    ids=[
        "trailing-zero", "exponent", "fractional-mantissa", "devices-negative-exponent",
        "maximum", "maximum-as-exponent",
    ],
)
def test_integral_notation_posts_exact_digits(client, query, axis, typed, digits, os):
    other_answers = {"os": os} if os else {}
    posts, result, state = exercise(client, query, {axis: typed, **other_answers})
    assert posts == [{"q": query, "profile": None, "answers": {axis: digits, **other_answers}}]
    assert not result["clarifying_questions"] and state["hidden"] and state["cards"] > 0
    assert state["constraints"][axis] == int(digits)
    assert state["constraints"]["os"] == os


@pytest.mark.parametrize(
    ("query", "axis", "typed"),
    [
        (OFFICE, "users", "13e-1"),
        (OFFICE, "users", "0e2"),
        (COMPUTERS, "devices", "-1e1"),
        (OFFICE, "users", "1.0000000000000001"),
        (COMPUTERS, "devices", "9007199254740992"),
        (OFFICE, "users", "9007199254740991.1"),
        (OFFICE, "users", "9.007199254740992e15"),
    ],
    ids=[
        "fraction", "zero", "negative", "fraction-rounded-by-number", "above-maximum",
        "fraction-rounded-to-maximum", "above-maximum-as-exponent",
    ],
)
def test_invalid_notation_keeps_questions_without_post(client, query, axis, typed):
    posts, _, state = exercise(client, query, {axis: typed, "os": "Astra Linux"})
    assert posts == []
    assert not state["hidden"]


def test_integer_ruble_budget_has_no_count_limit(client):
    # Exactly representable in the browser, one rouble above the seat/device limit.
    budget = "9007199254740992"
    posts, _, state = exercise(client, WINDOWS, {"budget": budget})
    assert posts == [{"q": WINDOWS, "profile": None, "answers": {"budget": budget}}]
    assert state["constraints"]["budget_rub"] == int(budget)
    assert state["constraints"]["users"] is None and state["hidden"]


def test_fractional_ruble_budget_stays_on_form(client):
    posts, _, state = exercise(client, WINDOWS, {"budget": "1045.75"})
    assert posts == []
    assert not state["hidden"]


@pytest.mark.parametrize("action", ["skip", "submit"])
def test_empty_numeric_clarification_still_omits_both_answers(client, action):
    posts, result, state = exercise(client, COMPUTERS, {}, action)
    assert posts == [{"q": COMPUTERS, "profile": None, "answers": {}}]
    assert not result["clarifying_questions"] and state["hidden"]
    assert state["constraints"]["devices"] is None and state["constraints"]["os"] is None
