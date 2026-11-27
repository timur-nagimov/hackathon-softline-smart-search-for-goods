"""Knowledge-base substitutions must be supported by the proposed software itself."""

import re

import pytest
from test_agent_absent_product_alternatives import DOCUMENT_SOFTWARE, QUERY, SERVER_QUERY

from search import project_path
from search.agent import loop
from search.agent.loop import agent_search
from search.feed import parse_feed
from search.models import Product, Variant

UNCONFIRMED = "замену базы знаний в этом каталоге подтвердить не удалось"


@pytest.fixture(autouse=True)
def roomy(monkeypatch):
    monkeypatch.setattr(loop, "WALL_BUDGET_S", 60.0)


def synthetic_editor(*, name="Редактор Атлас", description="", params=()):
    variant = Variant(
        "atlas-test", "Синтетическая лицензия", "https://example.test/atlas",
        available=True, price=1200, params=list(params),
    )
    return Product(
        "synthetic:atlas", name, category_path=["ПО", "Работа с документами"],
        product_type="софт", variants=[variant], min_price=1200, available=True,
        description=description,
    )


def visible_explanations(result):
    notes = [*result.trace.notes]
    for call in result.trace.tool_calls:
        alternatives = call.args.get("alternatives")
        if alternatives:
            notes.append(alternatives["note"])
    notes.extend(reason for card in result.cards for reason in card.reasons)
    return "\n".join(notes).casefold()


def test_fixture_document_software_is_adjacent_and_declares_the_unconfirmed_need_once():
    products = parse_feed(project_path("tests/fixtures/feed_sample.xml"))
    catalog = {product.product_key: product for product in products}
    result = agent_search(SERVER_QUERY, products, provider=None)
    assert result.trace.llm_calls == 0
    assert result.cards and {card.title for card in result.cards} <= DOCUMENT_SOFTWARE
    for card in result.cards:
        product = catalog[card.product_key]
        assert card.role == "analog" and product.product_type == "софт"
        assert any("смежн" in reason.casefold() and product.category_path[-1] in reason
                   for reason in card.reasons)
    assert all(catalog[item["product_key"]].product_type == "софт" for item in result.bundle)
    assert any("на сервере" in call.args.get("alternatives", {}).get("context", [])
               for call in result.trace.tool_calls)
    assert visible_explanations(result).count(UNCONFIRMED) == 1


@pytest.mark.parametrize(
    ("source", "text"),
    [
        ("name", "Meridian Wiki"),
        ("description", "База знаний Полярис"),
        ("parameter", "Встроенная wiki Альтаир"),
    ],
)
def test_an_alternative_quotes_its_own_catalogue_evidence(source, text):
    if source == "parameter":
        product = synthetic_editor(params=[{"name": "Возможности", "value": text, "unit": None}])
    else:
        product = synthetic_editor(**{source: text})

    result = agent_search(QUERY, [product], provider=None)
    card, = result.cards
    assert card.product_key == product.product_key and card.selected_sku == product.variants[0].sku
    assert card.role == "analog"
    citation = rf"В каталоге указано: «[^»]*{re.escape(text)}[^»]*»"
    assert any(re.search(citation, reason) for reason in card.reasons)
    assert UNCONFIRMED not in visible_explanations(result)


@pytest.mark.parametrize("fields", [
    {"description": "Без встроенной wiki"},
    {"params": [{"name": "База знаний", "value": "Нет", "unit": None}]},
])
def test_explicitly_unavailable_function_is_not_evidence(fields):
    product = synthetic_editor(**fields)
    result = agent_search(QUERY, [product], provider=None)
    card, = result.cards
    assert card.product_key == product.product_key
    assert any("смежная категория" in reason.casefold() for reason in card.reasons)
    assert all("В каталоге указано:" not in reason for reason in card.reasons)
    assert visible_explanations(result).count(UNCONFIRMED) == 1
