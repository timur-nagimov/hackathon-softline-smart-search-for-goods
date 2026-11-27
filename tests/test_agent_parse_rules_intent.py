"""Offline fallback intent and clarification regressions; B2B DEV only."""

import csv
import json

import pytest

from search import project_path
from search.agent.clarify import clarifying_questions
from search.agent.contracts import LLMError
from search.agent.parse import parse_task
from search.feed import parse_feed
from search.models import Product


@pytest.fixture(scope="module")
def products():
    return parse_feed(project_path("tests/fixtures/feed_sample.xml"))


@pytest.mark.parametrize(
    ("query", "intent", "questions"),
    [
        ("рецепт торта", "nonsense", []),
        ("kasperski", "product", []),
        ("drweb", "product", []),
        ("нужно защитить ПК", "task", ["os", "devices"]),
        ("антивирус", "category", ["os", "users"]),
        ("подобрать антивирус", "task", ["os", "users"]),
        ("рабочее место бухгалтера", "task", ["os", "users"]),
        ("нужно подобрать решение для компьютеров", "task", ["os", "devices"]),
        ("рецепт торта на 10 человек до 5000 руб", "nonsense", []),
        ("нужно испечь торт", "nonsense", []),
        ("прогноз погоды", "nonsense", []),
    ],
)
def test_fallback_intent_and_clarification(products, query, intent, questions):
    record, meta = parse_task(query, products, provider=None)
    assert record.intent == intent
    assert [q["id"] for q in clarifying_questions(record)] == questions
    assert meta["llm"] is None
    if intent == "nonsense":
        assert record.search_queries == []


@pytest.mark.parametrize("query", ["kasperski", "drweb", "dr.web", "doktor veb"])
def test_brand_resolves_to_actual_catalogue_vendor(products, query):
    record, meta = parse_task(query, products)
    assert record.intent == "product"
    assert record.vendors_include
    assert set(record.vendors_include) <= {p.vendor for p in products}
    assert record.kind == "software"
    assert meta["fast_path"] is False  # spelling repair still permits an LLM call


def test_no_catalogue_cannot_invent_a_brand_or_task_domain():
    for query in ("kasperski", "drweb", "нужно защитить ПК"):
        assert parse_task(query, [])[0].intent == "nonsense"


def test_catalogue_prefix_collision_does_not_create_a_task():
    products = [Product("example", "Рецептор сигналов", vendor="Измеритель")]
    assert parse_task("рецепт торта", products)[0].intent == "nonsense"


def test_failed_provider_uses_the_same_intent_rules(products):
    class FailedProvider:
        def complete_json(self, **kwargs):
            raise LLMError("offline test failure")

    for query in ("рецепт торта", "kasperski", "drweb", "нужно защитить ПК", "антивирус"):
        expected = parse_task(query, products)[0]
        actual, meta = parse_task(query, products, provider=FailedProvider())
        assert actual == expected
        assert meta["error"] == "LLMError: offline test failure"


def dev_intents(products):
    """Read labels only for IDs selected by the frozen DEV manifest."""
    root = project_path("data/eval/agent_b2b")
    ids = set(json.loads((root / "manifest.json").read_text())["splits"]["dev"])
    mapping = {
        "software_category": "category", "hardware_category": "category", "vendor": "product"
    }
    with (root / "queries.csv").open(newline="", encoding="utf-8") as stream:
        rows = [row for row in csv.DictReader(stream) if row["id"] in ids]
    return [
        (row["id"], mapping.get(row["intent"], row["intent"]),
         parse_task(row["query"], products, provider=None)[0].intent)
        for row in rows
    ]


def test_b2b_dev_intent_accuracy_does_not_drop(products):
    results = dev_intents(products)
    assert len(results) == 25
    # Before T-1580: 12/25 with this same fixture catalogue and label mapping.
    correct = sum(expected == actual for _, expected, actual in results)
    assert correct >= 17, results
    print(f"B2B DEV fixture intent accuracy: {correct}/25 ({correct / 25:.0%}); before 12/25 (48%)")


@pytest.mark.parametrize(
    "query",
    ["КриптоПро CSP 5.0 продление на год", "Astra Linux Special Edition 2099 чем заменить"],
)
def test_known_family_with_unavailable_version_is_a_product(products, query):
    assert parse_task(query, products, provider=None)[0].intent == "product"
