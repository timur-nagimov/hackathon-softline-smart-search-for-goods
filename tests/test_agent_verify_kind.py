"""Office software must not acquire storage or telephony cards during verification."""

import json
from copy import deepcopy
from pathlib import Path

import pytest

from search.agent import loop
from search.agent.contracts import (
    TASK_RECORD_JSON_SCHEMA,
    Constraints,
    LLMError,
    LLMResult,
    TaskRecord,
)
from search.agent.loop import agent_search
from search.agent.parse import clear_response_cache
from search.agent.tools import CatalogTools
from search.agent.verify import _platform, verify
from search.feed import parse_feed
from search.models import Product, Variant
from search.rank import _capacity


@pytest.fixture(scope="module")
def products():
    return parse_feed(Path(__file__).parent / "fixtures/feed_sample.xml")


@pytest.fixture(autouse=True)
def roomy(monkeypatch):
    """Which cards are chosen must not depend on a loaded runner's clock: no budget cut.

    Microsoft 365 Business Basic for 'нужны видеовстречи для компании' arrives only with
    the broadened round; a cold or loaded worker used to run out of the 4 s budget first.
    """
    clear_response_cache()
    monkeypatch.setattr(loop, "WALL_BUDGET_S", 60.0)
    yield
    clear_response_cache()


class OfficeProvider:
    """Parse the need explicitly; approve everything the deterministic gate sends."""

    def __init__(self, record=None, *, judge_error=False):
        self.judged = []
        self.record = record
        self.judge_error = judge_error

    def complete_json(self, *, system, user, schema, timeout_s):
        if schema == TASK_RECORD_JSON_SCHEMA:
            data = TaskRecord(
                "", "category", kind="software", category="офисный пакет",
                constraints=Constraints(os="Linux", users=10),
                # Reproduce a noisy retrieval plan from the pitch: hardware
                # reaches the verifier alongside genuine office software.
                search_queries=["VoIP-шлюз D-LINK DVG-5008SG", "офис Linux", "МойОфис"],
            ).to_dict()
            for field in ("query", "source", "confidence"):
                data.pop(field)
            if self.record is not None:
                data = deepcopy(self.record)
        else:
            if self.judge_error:
                raise LLMError("judge timeout")
            items = json.loads(user)["candidates"]
            self.judged.extend(item["product_key"] for item in items)
            data = {"items": [
                {"product_key": item["product_key"], "relevant": True, "reason": "Подходит"}
                for item in items
            ]}
        return LLMResult(data, "office-fake", 10, 5, 1.0, False)


@pytest.mark.parametrize("with_provider", [False, True])
@pytest.mark.parametrize("query", [
    "офис на 10 человек на линуксе",
    "офис на 17 человек на Linux",
])
def test_a1_agent_search_returns_office_software_with_selected_seat_evidence(
    products, with_provider, query,
):
    provider = OfficeProvider() if with_provider else None
    result = agent_search(query, products, provider=provider)
    catalog = {p.product_key: p for p in products}
    assert result.trace.understood.category == "офисный пакет"
    assert result.trace.understood.constraints.os == "Linux"
    users = result.trace.understood.constraints.users
    assert users == (17 if "17" in query else 10)
    assert len(result.cards) == 4
    for card in result.cards:
        product = catalog[card.product_key]
        assert product.product_type == "софт"
        assert product.category_path[0] == "Офисные программы"
        selected = next(v for v in product.variants if v.sku == card.selected_sku)
        seats = _capacity(selected, "users")
        if card.checks["users"] == "match":
            assert seats is not None and seats[0] <= users <= seats[1]
        else:
            assert card.checks["users"] == "unknown"
            assert "число пользователей" in " ".join(card.reasons)
        assert card.checks["os"] in {"match", "unknown"}
        if card.checks["os"] == "unknown":
            assert "Совместимость с Linux не подтверждена" in " ".join(card.reasons)
    if provider:
        assert provider.judged
        hardware = {p.product_key for p in products if p.product_type == "электроника"}
        assert any(r.product_key in hardware and r.reason_code == "irrelevant"
                   for r in result.trace.rejected)
        assert not hardware.intersection(provider.judged)


@pytest.mark.parametrize("role", [None, "analog", "upsell"])
@pytest.mark.parametrize("with_kind", [False, True])
def test_a1_real_hardware_is_rejected_before_permissive_judge(products, role, with_kind):
    tools = CatalogTools(products)
    hardware = [
        p for p in products if p.product_type == "электроника"
        and any(word in p.name for word in ("Атлас", "VoIP", "TP-LINK", "Grandstream"))
    ]
    assert hardware and any("VoIP" in p.name for p in hardware)
    assert any("Атлас SE" in p.name for p in hardware)
    assert any("TP-LINK" in p.name for p in hardware)
    items = [tools._item({"product_key": p.product_key}) for p in hardware]
    office = next(p for p in products if p.name == "МойОфис Стандартный 3")
    items.append(tools._item({"product_key": office.product_key}))
    for item in items:
        item["role_hint"] = role
        if not with_kind:
            # loop._kit currently supplies catalogue identity/category but no
            # kind, unlike the same product arriving from search_catalog.
            item.pop("kind")
    before = deepcopy(items)
    provider = OfficeProvider()
    cards, rejected = verify(
        TaskRecord("офис на 10 человек на линуксе", "task", kind="software",
                   category="офисный пакет", constraints=Constraints(os="Linux", users=10)),
        items, provider=provider,
    )
    assert [c.product_key for c in cards] == [office.product_key]
    assert {r.product_key for r in rejected} == {p.product_key for p in hardware}
    assert all(r.reason_code == "irrelevant" and "тип" in r.reason.lower() for r in rejected)
    assert provider.judged == [office.product_key]
    assert items == before


@pytest.mark.parametrize("with_provider", [False, True])
def test_a2_server_for_office_keeps_hardware(products, with_provider):
    class ServerProvider(OfficeProvider):
        def complete_json(self, **kwargs):
            result = super().complete_json(**kwargs)
            if kwargs["schema"] == TASK_RECORD_JSON_SCHEMA:
                result.data.update(kind="hardware", category="сервер",
                                   constraints=Constraints().to_dict(),
                                   search_queries=["сервер для офиса"])
            return result

    result = agent_search(
        "сервер для офиса", products, provider=ServerProvider() if with_provider else None,
    )
    catalog = {p.product_key: p for p in products}
    assert len(result.cards) == 4
    assert result.trace.understood.kind == "hardware"
    assert all(catalog[c.product_key].product_type == "электроника" for c in result.cards)
    assert all("сервер" in c.title.lower() for c in result.cards)


def test_a2_hardware_category_rejects_software_and_preserves_unknown_kind():
    cards, rejected = verify(
        TaskRecord("сервер для офиса", "category", kind="hardware", category="сервер"),
        [
            {"product_key": "software", "title": "Server OS", "kind": "software"},
            {"product_key": "hardware", "title": "Rack server", "kind": "hardware"},
            {"product_key": "unknown", "title": "Legacy catalogue server"},
        ],
    )
    assert [c.product_key for c in cards] == ["hardware", "unknown"]
    assert [(r.product_key, r.reason_code) for r in rejected] == [("software", "irrelevant")]


def test_a2_product_cross_sell_and_untyped_task_can_mix_kinds():
    items = [
        {"product_key": "server", "title": "Rack server", "kind": "hardware"},
        {"product_key": "os", "title": "Server OS", "kind": "software", "role_hint": "upsell"},
    ]
    for record in [
        TaskRecord("Rack server", "product", kind="hardware", family="Rack server"),
        TaskRecord("оборудовать офис", "task"),
    ]:
        cards, rejected = verify(record, items)
        assert len(cards) == 2 and not rejected


def test_a1_linux_and_seat_checks_belong_to_selected_sku():
    product = Product(
        "office", "Example Office", category_path=["Офисные программы"],
        variants=[
            Variant("win-1", "Example Office для Windows, 1 пользователь", "/win", params=[
                {"name": "ОС", "value": "Windows", "unit": None},
            ]),
            Variant("linux-10", "Example Office для Linux, 10 пользователей", "/linux", params=[
                {"name": "ОС", "value": "Linux", "unit": None},
            ]),
            Variant("linux-1", "Example Office для Linux, 1 пользователь", "/linux-1", params=[
                {"name": "ОС", "value": "Linux", "unit": None},
            ]),
        ],
    )
    tools = CatalogTools([product])
    record = TaskRecord("офис на 10 человек на линуксе", "category", kind="software",
                        category="офисный пакет", constraints=Constraints(os="Linux", users=10))
    item = tools._item({"product_key": product.product_key})
    item.update(tools.select_sku(product.product_key, {"os": "Linux", "users": 10}))
    # Keep full variant evidence so an upstream OS match cannot mask a
    # contradiction when the selected SKU changes to a Windows edition.
    item["variants"] = [v.to_dict() for v in product.variants]
    cards, rejected = verify(record, [item])
    assert not rejected and cards[0].selected_sku == "linux-10"
    assert cards[0].checks == {"os": "match", "users": "match"}
    item["sku"] = "win-1"
    assert verify(record, [item])[1][0].reason_code == "wrong_platform"
    item.update(sku="linux-1", checks={"os": "match", "users": "conflict"})
    assert verify(record, [item])[1][0].reason_code == "constraint_conflict"


@pytest.mark.parametrize("judge_error", [False, True])
@pytest.mark.parametrize("prefix,query,min_cards,expected_title", [
    ("8026bcc1242f", "нужны видеовстречи для компании", 4,
     "Облачная платформа Microsoft 365 Business Basic"),
    ("1fb6909f8d97", "ищем уязвимости в корпоративной сети", 2,
     "MaxPatrol Endpoint Protection Platform"),
])
def test_review_recorded_service_tasks_keep_catalogue_solutions(
    products, prefix, query, min_cards, expected_title, judge_error,
):
    replay = Path(__file__).parents[1] / "knowledge/agent_replay/parse_dev/r3"
    recording = json.loads(next(replay.glob(prefix + "*.json")).read_text())
    record = recording["response"]["data"]
    assert record["kind"] == "service"
    result = agent_search(
        query, products, provider=OfficeProvider(record, judge_error=judge_error),
    )
    assert result.trace.understood.kind == "service"
    assert len(result.cards) >= min_cards
    assert expected_title in {card.title for card in result.cards}
    assert not any("Тип товара" in r.reason for r in result.trace.rejected)


@pytest.mark.parametrize("query,category,search_query,min_cards", [
    ("токен для электронной подписи", "токен", "Рутокен", 4),
    ("usb токен рутокен", "USB токен", "Рутокен", 4),
    ("межсетевой экран для офиса", "межсетевой экран", "межсетевой экран", 2),
])
def test_review_uncorroborated_hardware_parse_keeps_software_labelled_solutions(
    products, query, category, search_query, min_cards,
):
    record = TaskRecord(
        "", "category", kind="hardware", category=category, search_queries=[search_query],
    ).to_dict()
    for field in ("query", "source", "confidence"):
        record.pop(field)
    result = agent_search(query, products, provider=OfficeProvider(record))
    assert len(result.cards) >= min_cards
    catalog = {p.product_key: p for p in products}
    assert all(catalog[c.product_key].product_type == "софт" for c in result.cards)
    assert not any("Тип товара" in r.reason for r in result.trace.rejected)


def test_review_hardware_task_can_offer_software_cross_sell():
    record = TaskRecord("сервер для офиса", "task", kind="hardware", category="сервер")
    items = [
        {"product_key": "server", "title": "Rack server", "kind": "hardware"},
        {"product_key": "os", "title": "Server OS", "kind": "software", "role_hint": "upsell"},
    ]
    cards, rejected = verify(record, items)
    assert [c.product_key for c in cards] == ["server", "os"]
    assert cards[1].role == "upsell" and not rejected


def test_review_unknown_category_does_not_make_llm_kind_a_veto():
    record = TaskRecord("средство для рабочего процесса", "task", kind="hardware",
                        category="средство для рабочего процесса")
    item = {"product_key": "solution", "title": "Workflow", "kind": "software"}
    cards, rejected = verify(record, [item])
    assert len(cards) == 1 and not rejected


@pytest.mark.parametrize("title", [
    "Microsoft Office Standard for Mac 2021",
    "Office для macOS",
])
def test_review_explicit_mac_title_conflicts_with_linux(title):
    assert _platform("Linux", {"title": title}) == "conflict"


@pytest.mark.parametrize("title", [
    "Office migration from Mac to Linux",
    "Office for Mac planned",
    "Office for Mac?",
])
def test_review_incidental_or_uncertain_mac_title_does_not_prove_platform(title):
    assert _platform("Linux", {"title": title}) == "unknown"
