"""An absent software product gets software alternatives for its stated need, never hardware.

The pitch query 'Нужен Notion Enterprise для корпоративной базы знаний' once returned D-LINK and
LR-LINK network cards: Notion is not in the catalogue, and the core matched the other words
('корпоративной', 'базы') in network-card text. The two synthetic network cards below reproduce
that lexical match on the committed fixture; everything else is genuine fixture data.
"""

import json
import re
from pathlib import Path

import pytest

from search.agent import loop
from search.agent.contracts import TASK_RECORD_JSON_SCHEMA
from search.agent.llm import FakeProvider
from search.agent.loop import agent_search
from search.agent.parse import clear_response_cache
from search.agent.tools import CatalogTools
from search.feed import parse_feed
from search.models import Product, Variant
from search.rank import search

ROOT = Path(__file__).resolve().parents[1]
QUERY = "Нужен Notion Enterprise для корпоративной базы знаний"
ABSENT = "«Notion Enterprise» в каталоге нет"
# Fixture software filed under document category leaves: «Программное обеспечение для работы с
# документами» and «Работа с документами (SaaS)».
DOCUMENT_SOFTWARE = {
    "ContentReader PDF 15 Business",
    "ContentReader PDF 16 Business",
    "Stimulsoft PDF Forms",
    "Stimulsoft Forms.WEB",
    "Adobe Acrobat Standard",
    "Программное обеспечение MSDN Platforms",
}
NIC_KEYS = {"synthetic:dlink-dge560t", "synthetic:lrlink-lrec9812bf"}


def network_card(key, name, vendor):
    variant = Variant(
        sku=f"{key}-1", name=name, url=f"https://example.test/{key}/", price=4990.0,
        available=True,
    )
    return Product(
        f"synthetic:{key}", name, vendor=vendor, category_ids=["synthetic-nic"],
        category_path=["Сетевое оборудование", "Сетевые адаптеры"], product_type="электроника",
        variants=[variant], min_price=4990.0, available=True,
        description="Сетевая карта для корпоративной сети. Аппаратная база MAC-адресов.",
    )


@pytest.fixture(scope="module")
def products():
    return parse_feed(ROOT / "tests/fixtures/feed_sample.xml") + [
        network_card("dlink-dge560t", "Сетевой адаптер D-LINK DGE-560T Enterprise", "D-LINK"),
        network_card(
            "lrlink-lrec9812bf", "Сетевой адаптер LR-LINK LREC9812BF Enterprise Edition", "LR-LINK"
        ),
    ]


@pytest.fixture(scope="module")
def catalog(products):
    return {p.product_key: p for p in products}


@pytest.fixture(autouse=True)
def roomy(monkeypatch):
    """Which cards are chosen must not depend on a loaded runner's clock: no budget cut."""
    clear_response_cache()
    monkeypatch.setattr(loop, "WALL_BUDGET_S", 60.0)
    yield
    clear_response_cache()


def notion_provider(search_queries):
    """Parses the query as product 'Notion Enterprise' for the need 'база знаний'.

    Its judge keeps every candidate, so only the deterministic layers can drop hardware.
    """
    record = {
        "intent": "product",
        "kind": "software",
        "category": "база знаний",
        "vendors_include": [],
        "vendors_exclude": [],
        "family": "Notion Enterprise",
        "edition": None,
        "version": None,
        "constraints": dict.fromkeys(
            ("users", "devices", "duration_months", "os", "license_type", "budget_rub")
        ),
        "segment": None,
        "search_queries": search_queries,
    }

    def respond(*, system, user, schema):
        if schema == TASK_RECORD_JSON_SCHEMA:
            return record
        return {"items": [
            {"product_key": candidate["product_key"], "relevant": True, "reason": "подходит"}
            for candidate in json.loads(user)["candidates"]
        ]}

    return FakeProvider(respond)


def alternative_calls(result):
    return [
        call.args["alternatives"] for call in result.trace.tool_calls
        if call.tool == "search_catalog" and "alternatives" in call.args
    ]


def assert_software_only(result, catalog):
    keys = [card.product_key for card in result.cards]
    keys += [item["product_key"] for item in result.bundle]
    assert not NIC_KEYS & set(keys)
    assert all(catalog[key].product_type != "электроника" for key in keys)
    assert not any("link" in card.title.casefold() for card in result.cards)


def test_the_synthetic_cards_reproduce_the_lexical_network_card_match(products):
    found = search("корпоративная база знаний", products)
    assert found["understanding"]["entities"] == []
    relevant = {card["product_key"] for card in found["results"] if card["relevant"]}
    assert relevant == NIC_KEYS


@pytest.mark.parametrize("search_queries", [
    ["Notion Enterprise", "база знаний"],
    ["Notion Enterprise", "корпоративная база знаний"],
    ["Notion Enterprise", "корпоративная база знаний", "wiki"],
    ["Notion Enterprise для корпоративной базы знаний"],
])
def test_a1_fake_provider_gets_knowledge_base_software_and_no_network_card(
    products, catalog, search_queries
):
    provider = notion_provider(search_queries)
    result = agent_search(QUERY, products, provider=provider)
    trace = result.trace
    assert trace.understood.source == "llm" and trace.understood.family == "Notion Enterprise"
    assert_software_only(result, catalog)
    titles = {card.title for card in result.cards}
    assert "ContentReader PDF 15 Business" in titles and titles <= DOCUMENT_SOFTWARE
    assert all(card.role == "analog" for card in result.cards)
    # Notion is said to be absent, and every stand-in says how it differs from it.
    assert any(re.search(r"«Notion Enterprise» в каталоге (нет|не найден)", n) for n in trace.notes)
    assert any("Notion Enterprise" in call["absent"] for call in alternative_calls(result))
    for card in result.cards:
        assert any(
            reason.startswith("Отличие от запрошенного:") and "«Notion Enterprise»" in reason
            for reason in card.reasons
        )
        assert any(
            "Смежная категория" in reason and "задаче «база знаний» не подтверждено" in reason
            for reason in card.reasons
        )
    # A network card the words matched was traced as rejected, not shown.
    if any("корпоративная" in query for query in search_queries):
        rejected = {r.product_key: r.reason_code for r in trace.rejected}
        assert {rejected.get(key) for key in NIC_KEYS} <= {"irrelevant", None}
        assert sum(call["hardware_removed"] for call in alternative_calls(result)) >= 2


def test_a1_rules_path_without_provider_says_notion_is_absent(products, catalog):
    result = agent_search(QUERY, products)
    assert result.trace.understood.source != "llm" and result.trace.llm_calls == 0
    assert_software_only(result, catalog)
    titles = [card.title for card in result.cards]
    assert titles[0] == "ContentReader PDF 15 Business"
    assert set(titles) <= DOCUMENT_SOFTWARE and len(titles) == 4
    for card in result.cards:
        assert card.role == "analog"
        difference = next(r for r in card.reasons if r.startswith("Отличие от запрошенного:"))
        assert ABSENT in difference
        assert f"«{card.title}» — другой продукт, производитель" in difference
        assert "эквивалентность не подтверждена" in difference
    first = alternative_calls(result)[0]
    assert first["absent"] == ["Notion Enterprise"] and first["need"] == "база знаний"
    assert first["note"].startswith(ABSENT)


@pytest.mark.parametrize("query,expected", [
    ("Kaspersky Endpoint Security", "Kaspersky Endpoint Security Cloud"),
    ("Kaspersky Small Office Security", "Kaspersky Small Office Security"),
    ("Adobe Acrobat Standard", "Adobe Acrobat Standard"),
    ("ContentReader PDF 16 Business", "ContentReader PDF 16 Business"),
    ("Microsoft Office Standard 2019", "Microsoft Office Standard 2019"),
    ("МТС Линк Стандарт", "МТС Линк Стандарт"),
])
def test_a2_named_catalogue_products_still_come_first(products, query, expected):
    core = search(query, products)["results"][0]
    assert core["relevant"] and core["name"] == expected
    result = agent_search(query, products)
    assert result.cards[0].role == "exact" and result.cards[0].title == expected
    assert result.cards[0].product_key == core["product_key"]
    assert alternative_calls(result) == []
    tools = CatalogTools(products)
    assert tools.search_catalog(query, limit=4)[0]["product_key"] == core["product_key"]
    assert "alternatives" not in tools.calls[-1].args


def test_tool_puts_need_software_first_and_demotes_word_matched_hardware(products):
    tools = CatalogTools(products)
    cards = tools.search_catalog("корпоративная база знаний", limit=12)
    relevant = [card for card in cards if card["relevant"]]
    assert {card["title"] for card in relevant} == DOCUMENT_SOFTWARE
    assert all(card["kind"] == "software" and card["need"] == "база знаний" for card in relevant)
    assert all("role_hint" not in card and "absent" not in card for card in relevant)
    assert relevant[0]["reason"] == (
        "Смежная категория «Программное обеспечение для работы с документами». "
        "Соответствие задаче «база знаний» не подтверждено."
    )
    nics = [card for card in cards if card["product_key"] in NIC_KEYS]
    assert len(nics) == 2 and not any(card["relevant"] for card in nics)
    assert all(card["reason"].startswith(
        "Оборудование не предлагается: запрошено ПО для «база знаний», совпали только "
        "отдельные слова."
    ) for card in nics)
    call = tools.calls[-1]
    assert call.args["alternatives"] == {
        "absent": [], "need": "база знаний", "alternatives": 6, "context": [],
        "context_removed": 0, "hardware_removed": 2,
        "note": "подтверждено по назначению: 0, смежных: 6; "
        "Замену базы знаний в этом каталоге подтвердить не удалось; оборудование, "
        "совпавшее отдельными словами, не предлагается: 2.",
    }
    assert call.result_count == len(cards)
    json.dumps(call.to_dict(), ensure_ascii=False, allow_nan=False)


def test_filters_bound_the_alternatives_and_a_hardware_filter_keeps_hardware(products):
    tools = CatalogTools(products)
    cards = tools.search_catalog(
        "корпоративная база знаний", {"vendors_exclude": ["Adobe Systems"]}
    )
    assert cards and all(card["relevant"] for card in cards)
    assert {card["title"] for card in cards} == DOCUMENT_SOFTWARE - {"Adobe Acrobat Standard"}
    hardware = tools.search_catalog("корпоративная база знаний", {"kind": "hardware"})
    assert {card["product_key"] for card in hardware} == NIC_KEYS
    assert tools.calls[-1].args["alternatives"]["hardware_removed"] == 0


def test_a_missing_name_alone_never_lets_its_edition_words_pick_hardware(products):
    tools = CatalogTools(products)
    query = "Notion Enterprise Edition"
    core = search(query, products, limit=12)["results"]
    assert core[0]["product_key"] == "synthetic:lrlink-lrec9812bf" and core[0]["relevant"]
    cards = tools.search_catalog(query, limit=12)
    # No need is stated: no alternatives are invented, the word match stops being relevant.
    assert [card["product_key"] for card in cards] == [card["product_key"] for card in core]
    assert not any(card["relevant"] for card in cards)
    assert cards[0]["reason"].startswith(
        "Оборудование не предлагается: «Notion Enterprise Edition» в каталоге нет"
    )
    assert tools.calls[-1].args["alternatives"]["absent"] == ["Notion Enterprise Edition"]


def test_a_query_naming_the_hardware_category_still_gets_it(products):
    cards = CatalogTools(products).search_catalog("Notion Enterprise сетевой адаптер", limit=4)
    assert {card["product_key"] for card in cards if card["relevant"]} == NIC_KEYS


def test_a_typo_of_a_catalogue_name_is_not_reported_absent(products):
    tools = CatalogTools(products)
    cards = tools.search_catalog("kasperski для базы знаний", limit=4)
    assert {card["title"] for card in cards} <= DOCUMENT_SOFTWARE
    assert tools.calls[-1].args["alternatives"]["absent"] == []
    assert not any("в каталоге нет" in card["reason"] for card in cards)


@pytest.mark.parametrize("query,need", [
    ("нужна корпоративная вики", "база знаний"),
    ("система электронного документооборота", "документооборот"),
])
def test_a_stated_need_without_a_name_gets_software_and_no_absence_claim(
    products, catalog, query, need
):
    result = agent_search(query, products)
    assert result.cards
    assert_software_only(result, catalog)
    assert {card.title for card in result.cards} <= DOCUMENT_SOFTWARE
    for card in result.cards:
        assert not any("в каталоге нет" in reason for reason in card.reasons)
    calls = alternative_calls(result)
    assert calls[0]["need"] == need and calls[0]["absent"] == []


def test_another_absent_name_gets_the_same_honest_alternatives(products, catalog):
    result = agent_search("Confluence для совместной работы", products)
    assert result.cards
    assert_software_only(result, catalog)
    for card in result.cards:
        assert any(
            "«Confluence» в каталоге нет. Смежная категория" in r
            and "задаче «совместная работа» не подтверждено" in r
            for r in card.reasons
        )
    assert alternative_calls(result)[0]["absent"] == ["Confluence"]


SERVER_QUERY = "Нужен Notion Enterprise для корпоративной базы знаний на сервере"


@pytest.mark.parametrize("with_provider", [True, False], ids=["fake-llm", "rules"])
def test_a1_deployment_server_is_a_condition_not_the_requested_product(
    products, catalog, with_provider
):
    # The core resolves 'сервере' to its complete-server category: that alone used to
    # return four DEPO servers for knowledge-base software.
    core = search(SERVER_QUERY, products)
    assert [e["name"] for e in core["understanding"]["entities"]] == ["servers"]
    assert all(card["product_type"] == "электроника" for card in core["results"][:4])
    provider = notion_provider([SERVER_QUERY]) if with_provider else None
    result = agent_search(SERVER_QUERY, products, provider=provider)
    assert_software_only(result, catalog)
    titles = [card.title for card in result.cards]
    assert titles[0] == "ContentReader PDF 15 Business" and set(titles) <= DOCUMENT_SOFTWARE
    for card in result.cards:
        assert card.role == "analog"
        assert any(ABSENT in reason for reason in card.reasons)
    call = alternative_calls(result)[0]
    assert call["absent"] == ["Notion Enterprise"] and call["need"] == "база знаний"
    # The loop asks for 12 results: every server the core found for them is set aside.
    assert call["context"] == ["на сервере"] and call["context_removed"] == 12
    assert "«на сервере» — условие запроса, а не запрошенный товар" in call["note"]


@pytest.mark.parametrize("query,context", [
    ("вики на своём сервере для 50 сотрудников", "на своем сервере"),
    ("база знаний на сервере", "на сервере"),
    ("Нужен Notion Enterprise для корпоративной базы знаний на ноутбуках", "на ноутбуках"),
])
def test_other_deployment_conditions_are_set_aside_too(products, catalog, query, context):
    result = agent_search(query, products)
    assert result.cards
    assert_software_only(result, catalog)
    assert {card.title for card in result.cards} <= DOCUMENT_SOFTWARE
    assert alternative_calls(result)[0]["context"] == [context]
    tools = CatalogTools(products)
    cards = tools.search_catalog(query, limit=12)
    set_aside = [card for card in cards if card["kind"] == "hardware"]
    assert set_aside and not any(card["relevant"] for card in set_aside)
    assert all(card["reason"].startswith(
        f"Не предлагается: «{context}» — условие запроса, а не запрошенный товар;"
    ) for card in set_aside)


def test_a_server_asked_for_outside_a_condition_is_still_a_server(products):
    query = "сервер для базы знаний"
    core = search(query, products, limit=4)["results"]
    tools = CatalogTools(products)
    cards = tools.search_catalog(query, limit=4)
    assert [card["product_key"] for card in cards] == [card["product_key"] for card in core]
    assert all(card["relevant"] and card["kind"] == "hardware" for card in cards)
    assert "alternatives" not in tools.calls[-1].args


@pytest.mark.parametrize("query", [
    "Astra Linux Special Edition на сервере",
    "Kaspersky Small Office Security на 5 ПК",
    "Microsoft Office Standard 2019 под Windows",
    "МТС Линк для совместной работы",
])
def test_named_catalogue_products_with_conditions_stay_with_the_core(products, query):
    core = search(query, products, limit=4)["results"]
    tools = CatalogTools(products)
    cards = tools.search_catalog(query, limit=4)
    assert [card["product_key"] for card in cards] == [card["product_key"] for card in core]
    assert [card["relevant"] for card in cards] == [card["relevant"] for card in core]
    assert "alternatives" not in tools.calls[-1].args


def test_a_category_word_inside_a_missing_name_is_part_of_the_name(products):
    tools = CatalogTools(products)
    # The core transliterates 'Server' to its complete-server category.
    entity = search("Confluence Server", products)["understanding"]["entities"][0]
    assert entity["name"] == "servers"
    alone = tools.search_catalog("Confluence Server", limit=4)
    assert alone and not any(card["relevant"] for card in alone)
    call = tools.calls[-1].args["alternatives"]
    assert call["absent"] == ["Confluence Server"] and call["context"] == ["Confluence Server"]
    assert "слова из названия «Confluence Server» не задают категорию товара" in call["note"]
    cards = tools.search_catalog("Confluence Server для базы знаний", limit=4)
    assert {card["title"] for card in cards} <= DOCUMENT_SOFTWARE
    assert all(card["relevant"] and card["absent"] == ["Confluence Server"] for card in cards)


@pytest.mark.parametrize("query", [
    "knowledge base", "wiki", "corporate wiki", "document management", "Wiki-система",
])
def test_english_need_phrases_are_needs_not_missing_names(products, query):
    tools = CatalogTools(products)
    cards = tools.search_catalog(query, limit=4)
    assert cards and {card["title"] for card in cards} <= DOCUMENT_SOFTWARE
    assert tools.calls[-1].args["alternatives"]["absent"] == []
    assert not any("в каталоге нет" in card["reason"] for card in cards)


@pytest.mark.parametrize("query", ["Notion wiki", "wiki Notion для команды"])
def test_a_need_word_next_to_a_missing_name_leaves_the_name(products, query):
    tools = CatalogTools(products)
    cards = tools.search_catalog(query, limit=4)
    assert tools.calls[-1].args["alternatives"]["absent"] == ["Notion"]
    assert all(card["reason"].startswith("«Notion» в каталоге нет.") for card in cards)
