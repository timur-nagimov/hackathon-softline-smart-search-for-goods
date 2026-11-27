"""Office as a workplace versus office software, on the offline agent entry points."""

import pytest

from search import project_path
from search.agent.contracts import LLMError
from search.agent.loop import agent_search
from search.agent.parse import parse_task
from search.feed import parse_feed


@pytest.fixture(scope="module")
def products():
    return parse_feed(project_path("tests/fixtures/feed_sample.xml"))


@pytest.mark.parametrize("query", [
    "нужна защита для офиса", "антивирус для офиса на 20 ПК", "безопасность офиса",
    "защитить компьютеры в офисе", "защита нашего офиса", "защищать ПК для офиса",
])
def test_office_security_need(products, query):
    record, meta = parse_task(query, products, provider=None)
    assert record.intent in {"task", "category"}
    assert record.category == "антивирус"
    assert record.kind == "software"
    assert record.search_queries == ["антивирус"]
    assert meta["llm"] is None
    if "20" in query:
        assert record.constraints.devices == 20


def test_security_need_returns_protection_cards(products):
    result = agent_search("нужна защита для офиса", products, provider=None)
    assert result.trace.understood.category == "антивирус"
    assert result.trace.llm_calls == 0
    by_key = {p.product_key: p for p in products}
    assert result.cards
    # Security for Microsoft Office 365 is protection software, not an Office suite.
    assert not any(card.title.casefold().startswith("microsoft office") for card in result.cards)
    assert any(
        "антивирус" in " ".join(by_key[card.product_key].category_path).casefold()
        or "endpoint protection" in card.title.casefold()
        for card in result.cards
    )


@pytest.mark.parametrize("query", [
    "офисный пакет для офиса", "microsoft office для офиса на 5 пользователей",
    "ворд и эксель", "офисные программы для нашего офиса", "офис",
])
def test_explicit_office_suite_stays_office(products, query):
    record, _ = parse_task(query, products, provider=None)
    assert record.intent in {"product", "category", "task"}
    assert record.category == "офисный пакет" or "office" in (record.family or "").casefold()
    if "5" in query:
        assert record.constraints.users == 5


@pytest.mark.parametrize("query", ["для офиса", "в офисе", "оснастить офисы для офиса"])
def test_place_alone_does_not_select_suite(products, query):
    assert parse_task(query, products, provider=None)[0].category != "офисный пакет"


@pytest.mark.parametrize(("query", "intent"), [
    ("рецепт торта", "nonsense"), ("нужно защитить ПК", "task"), ("антивирус", "category"),
])
def test_previous_intent_contract(products, query, intent):
    assert parse_task(query, products, provider=None)[0].intent == intent


def test_provider_error_uses_security_fallback(products):
    class FailedProvider:
        def complete_json(self, **kwargs):
            raise LLMError("offline failure")

    query = "нужна защита для офиса"
    expected, _ = parse_task(query, products, provider=None)
    actual, meta = parse_task(query, products, provider=FailedProvider())
    assert actual == expected
    assert meta["error"] == "LLMError: offline failure"


@pytest.mark.parametrize(("query", "kind", "category", "category_ids"), [
    ("нужен защищённый сервер для офиса", "hardware", "сервер", {"86563", "87268"}),
    ("резервное копирование для защиты офиса", "software", "backup", {"1033"}),
    ("защищённый ноутбук для офиса", "hardware", "ноутбук", {"70824"}),
])
def test_security_words_preserve_requested_category(products, query, kind, category, category_ids):
    record, _ = parse_task(query, products, provider=None)
    assert record.kind == kind
    assert record.category == category
    assert record.search_queries == [query]

    result = agent_search(query, products, provider=None, deterministic=True)
    assert result.trace.understood.to_dict() == record.to_dict()
    assert result.trace.llm_calls == 0
    assert len(result.cards) == 4
    by_key = {product.product_key: product for product in products}
    assert all(category_ids.intersection(by_key[card.product_key].category_ids)
               for card in result.cards)
    if category == "сервер":
        assert all(by_key[card.product_key].raw_fields["complete_server"] for card in result.cards)
