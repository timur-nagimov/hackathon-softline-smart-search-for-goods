"""Deployment hardware must not veto the software a buyer actually requests."""

import json
from pathlib import Path

import pytest

from search.agent import loop
from search.agent.contracts import TASK_RECORD_JSON_SCHEMA, TaskRecord
from search.agent.llm import FakeProvider
from search.agent.loop import agent_search
from search.agent.parse import clear_response_cache
from search.agent.verify import verify
from search.feed import parse_feed


@pytest.fixture(scope="module")
def products():
    return parse_feed(Path(__file__).parent / "fixtures/feed_sample.xml")


@pytest.fixture(autouse=True)
def request_budget(monkeypatch):
    clear_response_cache()
    monkeypatch.setattr(loop, "WALL_BUDGET_S", 60.0)
    yield
    clear_response_cache()


def notion_provider(query):
    record = TaskRecord(
        query, "product", kind="software", category="база знаний",
        family="Notion Enterprise", search_queries=[query],
    ).to_dict()
    for field in ("query", "source", "confidence"):
        record.pop(field)

    def respond(*, system, user, schema):
        if schema == TASK_RECORD_JSON_SCHEMA:
            return record
        return {"items": [
            {"product_key": item["product_key"], "relevant": True, "reason": "Подходит"}
            for item in json.loads(user)["candidates"]
        ]}

    return FakeProvider(respond)


@pytest.mark.parametrize("with_provider", [False, True], ids=["rules", "fake-llm"])
@pytest.mark.parametrize("query", [
    "Нужен Notion Enterprise для корпоративной базы знаний на сервере",
    "Нужен Notion Enterprise для корпоративной базы знаний на своих серверах",
    "корпоративная вики на ноутбуках для сотрудников",
])
def test_a1_a2_deployment_does_not_displace_software(products, with_provider, query):
    result = agent_search(
        query, products, provider=notion_provider(query) if with_provider else None,
    )
    catalog = {p.product_key: p for p in products}
    assert len(result.cards) == 4
    keys = [card.product_key for card in result.cards]
    keys += [item["product_key"] for item in result.bundle]
    assert all(catalog[key].product_type == "софт" for key in keys)
    assert result.cards[0].title == "ContentReader PDF 15 Business"
    assert all(card.role == "analog" for card in result.cards)
    assert not any(
        r.product_key in keys and "Тип товара" in r.reason for r in result.trace.rejected
    )


@pytest.mark.parametrize("query", [
    "сервер для офиса", "сервер для корпоративной вики", "сервер на Linux",
])
def test_a2_requested_servers_stay_hardware(products, query):
    result = agent_search(query, products)
    catalog = {p.product_key: p for p in products}
    assert len(result.cards) == 4
    assert all(catalog[card.product_key].product_type == "электроника" for card in result.cards)
    assert all("сервер" in card.title.casefold() for card in result.cards)


def test_a1_context_cannot_corroborate_a_stale_category_kind():
    record = TaskRecord(
        "база знаний на сервере", "category", kind="hardware", category="сервер",
    )
    software = {"product_key": "documents", "title": "Document software", "kind": "software"}
    cards, rejected = verify(record, [software])
    assert [card.product_key for card in cards] == ["documents"]
    assert not rejected
