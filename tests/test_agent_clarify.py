"""Synthetic customer tasks exercise the public clarification entry points."""

import json
import subprocess
import sys

import pytest

from search import project_path
from search.agent.clarify import apply_answers, clarifying_questions
from search.agent.contracts import Constraints, TaskRecord
from search.agent.parse import parse_task
from search.feed import parse_feed


def task(**kwargs):
    return TaskRecord(query="нужна защита для офиса", intent="task", **kwargs)


def ids(record, profile=None):
    return [q["id"] for q in clarifying_questions(record, profile)]


def test_a1_priority_and_product_intent():
    assert ids(task()) == ["os", "users"]
    assert ids(task(constraints=Constraints(os="Astra Linux"))) == ["users", "budget"]
    assert clarifying_questions(TaskRecord("Kaspersky", "product")) == []


@pytest.mark.parametrize("intent", ["product", "comparison", "nonsense"])
def test_other_intents_never_ask(intent):
    assert clarifying_questions(TaskRecord("что купить", intent)) == []


def test_category_and_device_capacity():
    record = TaskRecord("защита компьютеров", "category", kind="software")
    assert ids(record) == ["os", "devices"]
    assert ids(apply_answers(record, {"devices": "25"})) == ["os", "budget"]
    assert ids(task(constraints=Constraints(users=10))) == ["os", "budget"]


@pytest.mark.parametrize("kind", ["hardware", "service"])
def test_no_software_questions_for_other_kinds(kind):
    assert ids(TaskRecord("нужен сервер", "task", kind=kind)) == ["budget"]


@pytest.mark.parametrize(
    "profile",
    [
        {"os": "РЕД ОС", "users": 10},
        {"constraints": {"os": "РЕД ОС", "users": 10}},
        {"defaults": {"os": "РЕД ОС", "users": 10}},
        {"defaults": {"constraints": {"os": "РЕД ОС", "users": 10}}},
    ],
)
def test_profile_prevents_redundant_questions_without_mutation(profile):
    before = json.dumps(profile, ensure_ascii=False)
    record = task()
    assert ids(record, profile) == ["budget"]
    assert record.constraints == Constraints()
    assert json.dumps(profile, ensure_ascii=False) == before


@pytest.mark.parametrize(
    "query, expected",
    [
        ("защита для Astra Linux", ["users", "budget"]),
        ("защита для 10 ПК", ["os", "budget"]),
        ("офис для 25 сотрудников на Альт за 50 тыс. ₽", []),
        ("защита для Windows, бюджет до 200000", ["users"]),
        ("защита для 50users", ["os", "budget"]),
    ],
)
def test_already_stated_query_values_are_not_asked_again(query, expected):
    assert ids(TaskRecord(query, "task")) == expected


def test_all_known_needs_no_questions():
    assert ids(task(constraints=Constraints(os="Windows", users=5, budget_rub=50000))) == []


def test_a2_answers_are_typed_and_input_is_independent():
    original = task(vendors_exclude=["Kaspersky"], search_queries=["защита офиса"])
    before = original.to_dict()
    result = apply_answers(original, {"os": "Astra Linux", "users": "10"})
    assert result.constraints.os == "Astra Linux"
    assert result.constraints.users == 10
    assert original.to_dict() == before
    result.vendors_exclude.append("другой вендор")
    result.search_queries.append("антивирус")
    assert original.to_dict() == before
    with pytest.raises(ValueError):
        apply_answers(original, {"users": "-3"})


def test_every_suggested_option_can_be_applied():
    records = [
        task(),
        task(constraints=Constraints(os="Windows")),
        TaskRecord("защита устройств", "task", kind="software"),
    ]
    for record in records:
        questions = clarifying_questions(record)
        assert len(questions) <= 2
        for question in questions:
            assert set(question) == {"id", "text", "options"}
            assert "?" in question["text"]
            assert question["options"]
            for option in question["options"]:
                updated = apply_answers(record, {question["id"]: option})
                assert question["id"] not in ids(updated)
        json.dumps(questions, ensure_ascii=False, allow_nan=False)


def test_answers_preserve_other_fields_and_accept_valid_free_text():
    record = task(constraints=Constraints(duration_months=12, users=5))
    result = apply_answers(
        record,
        {
            "os": "  FreeBSD  ",
            "devices": 20,
            "license_type": "renewal",
            "budget": "200000",
        },
    )
    assert result.constraints == Constraints(
        os="FreeBSD",
        users=5,
        devices=20,
        license_type="renewal",
        budget_rub=200000,
        duration_months=12,
    )
    assert apply_answers(record, {"budget_rub": 50000}).constraints.budget_rub == 50000
    assert apply_answers(record, {"license_type": "new"}).constraints.license_type == "new"
    assert apply_answers(record, {}).to_dict() == record.to_dict()
    assert apply_answers(record, {}) is not record


@pytest.mark.parametrize("key", ["users", "devices", "budget", "budget_rub"])
@pytest.mark.parametrize(
    "value",
    [
        0,
        -3,
        "-3",
        "0",
        True,
        False,
        None,
        1.5,
        10.0,
        "1.5",
        "100+",
        "",
        "many",
        [],
        {},
        float("inf"),
    ],
)
def test_bad_numbers_raise_atomically(key, value):
    record = task()
    before = record.to_dict()
    with pytest.raises(ValueError):
        apply_answers(record, {"os": "Windows", key: value})
    assert record.to_dict() == before


@pytest.mark.parametrize(
    "answers",
    [
        {"os": " "},
        {"os": 10},
        {"os": None},
        {"os": ["Windows"]},
        {"license_type": "продление"},
        {"license_type": None},
        {"license_type": True},
        {"unknown": "value"},
        {"budget": 10, "budget_rub": 20},
        None,
        [],
        "users=10",
    ],
)
def test_invalid_answers_raise_value_error(answers):
    with pytest.raises(ValueError):
        apply_answers(task(), answers)


def test_question_options_are_independent_per_call():
    first = clarifying_questions(task())
    first[0]["options"].clear()
    assert clarifying_questions(task())[0]["options"]


@pytest.fixture(scope="module")
def catalogue():
    return parse_feed(project_path("tests/fixtures/feed_sample.xml"))


@pytest.mark.parametrize(
    "requirement, expected",
    [
        ("на 10 лицензий", ["os", "budget"]),
        ("для 20 рабочих мест", ["os", "budget"]),
        ("на 15 компов", ["os", "budget"]),
        ("для 10 серверов", ["os", "budget"]),
        ("на 1 000 пользователей", ["os", "budget"]),
        ("для мака", ["users", "budget"]),
        ("версии 10", ["os", "users"]),
        ("на 0 рабочих мест", ["os", "users"]),
        ("на -3 лицензии", ["os", "users"]),
        ("на 5–10 пользователей", ["os", "users"]),
        ("для 2.5 устройств", ["os", "devices"]),
        ("на 10 или 25 рабочих мест", ["os", "users"]),
        ("от 5 до 10 лицензий", ["os", "users"]),
        ("без 5 лицензий и 10 пользователей", ["os", "users"]),
    ],
)
def test_offline_parse_clarifies_only_missing_requirements(catalogue, requirement, expected):
    record, _ = parse_task(f"Нужен антивирус {requirement}", catalogue, provider=None)
    assert ids(record) == expected


@pytest.mark.parametrize(
    "requirement, needs_os",
    [
        ("без Windows", True),
        ("без Windows 11 и Linux", True),
        ("кроме Linux", True),
        ("не для Windows", True),
        ("without Windows", True),
        ("except Linux", True),
        ("not for Windows", True),
        ("для Linux, кроме Windows", False),
        ("без Windows, нужен macOS", False),
        ("для мака без Windows", False),
    ],
)
def test_offline_parse_distinguishes_excluded_and_requested_os(catalogue, requirement, needs_os):
    record, _ = parse_task(f"Нужен антивирус {requirement}", catalogue, provider=None)
    assert ids(record) == (["os", "users"] if needs_os else ["users", "budget"])


def test_excluded_parsed_os_allows_a_different_clarification_answer():
    record = TaskRecord("Нужен антивирус, кроме Linux", "task", constraints=Constraints(os="Linux"))
    assert "os" in ids(record)
    assert "os" not in ids(apply_answers(record, {"os": "Windows"}))


@pytest.mark.parametrize(
    "requirement, field, option, typed",
    [("до 10 пользователей", "users", "10", 10), ("без Windows", "os", "Windows", "Windows")],
)
def test_chosen_option_resolves_ambiguous_query(catalogue, requirement, field, option, typed):
    record, _ = parse_task(f"Нужен антивирус {requirement}", catalogue, provider=None)
    original = record.to_dict()
    offered = {q["id"]: q["options"] for q in clarifying_questions(record)}
    assert option in offered[field]

    updated = apply_answers(record, {field: option})
    assert field not in ids(updated)
    expected_constraints = {**original["constraints"], field: typed}
    assert updated.to_dict() == {**original, "constraints": expected_constraints}
    assert record.to_dict() == original
    assert field in ids(record)


def test_long_customer_requirements_reach_the_final_constraints_within_timeout():
    program = """
from search.agent.clarify import clarifying_questions
from search.agent.contracts import TaskRecord
inventory = "Инвентарные номера: " + " ".join(str(i) for i in range(20000, 27000)) + ". "
request = "Нужен антивирус для мака на 15 компов до 50000 руб."
record = TaskRecord(inventory + request, "task")
assert len(record.query) > 40000
assert clarifying_questions(record) == []
"""
    subprocess.run([sys.executable, "-c", program], timeout=10, check=True)
