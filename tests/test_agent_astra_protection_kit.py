"""'нужно защитить 10 ПК на Astra Linux' gets a validated 10-device Astra protection kit (T-1675).

The kit is led by a business endpoint antivirus whose dated source lists Astra Linux, adds
the knowledge base's information-security complements, says how each SKU covers ten devices
and never offers a home edition. Synthetic templates pin the selection boundaries.
"""

import json
from copy import deepcopy
from datetime import UTC, datetime
from pathlib import Path

import pytest
import yaml

from search.agent import loop
from search.agent.bundle import build_bundle
from search.agent.contracts import TASK_RECORD_JSON_SCHEMA, Constraints, LLMResult, TaskRecord
from search.agent.loop import agent_search
from search.agent.parse import clear_response_cache
from search.feed import parse_feed
from search.models import Product, Variant

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 11, 27, 12, tzinfo=UTC)
QUERY = "нужно защитить 10 ПК на Astra Linux"
DRWEB, KESB, CSP, SCANNER = "group:4069", "group:3953", "group:22268", "group:46421"
# The LLM's reading of the query: a task, the need 'защита', Astra Linux, ten devices.
PARSED = {
    "intent": "task",
    "kind": "software",
    "category": "защита",
    "vendors_include": [],
    "vendors_exclude": [],
    "family": None,
    "edition": None,
    "version": None,
    "constraints": {"users": None, "devices": 10, "duration_months": None,
                    "os": "Astra Linux", "license_type": None, "budget_rub": None},
    "segment": None,
    "search_queries": ["антивирус для Astra Linux", "защита рабочих станций Astra Linux"],
}


class FakeProvider:
    """Answers the parse schema with ``PARSED``; the judge keeps every candidate."""

    name = "fake"
    model = "fake-model"
    cache_identity = None  # Never cached: each test sees its own calls.

    def __init__(self, record=PARSED):
        self.record = record
        self.calls = []

    def complete_json(self, *, system, user, schema, timeout_s):
        if schema == TASK_RECORD_JSON_SCHEMA:
            self.calls.append("parse")
            return LLMResult(deepcopy(self.record), self.model, 900, 120, 5.0, False)
        self.calls.append("judge")
        items = [{"product_key": c["product_key"], "relevant": True, "reason": "подходит"}
                 for c in json.loads(user)["candidates"]]
        return LLMResult({"items": items}, self.model, 700, 60, 5.0, False)


@pytest.fixture(autouse=True)
def frozen(monkeypatch):
    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return NOW

    monkeypatch.setattr("search.agent.bundle.datetime", Clock)
    monkeypatch.setattr(loop, "WALL_BUDGET_S", 60.0)  # Kit content, not latency, is tested.
    clear_response_cache()
    yield
    clear_response_cache()


@pytest.fixture(scope="module")
def products():
    return parse_feed(ROOT / "tests/fixtures/feed_sample.xml")


@pytest.fixture(scope="module")
def catalog(products):
    return {p.product_key: p for p in products}


def variant_of(catalog, key, sku):
    return next(v for v in catalog[key].variants if v.sku == sku)


def home_edition(product, variant):
    """Read from the catalogue directly: a home section or a licence for individuals only."""
    if "для дома" in " ".join(product.category_path).casefold():
        return True
    clients = {p["value"].casefold() for p in variant.params
               if p["name"] in {"Пользователь", "Тип клиента"}}
    return bool(clients) and clients <= {"физлицо"}


def task(query=QUERY, **fields):
    return TaskRecord(query=query, intent="task", **fields)


@pytest.mark.parametrize("fake", [True, False], ids=["fake-llm", "rules"])
def test_a1_ten_pc_astra_task_gets_antivirus_led_validated_kit(products, catalog, fake):
    provider = FakeProvider() if fake else None
    result = agent_search(QUERY, products, provider=provider)
    understood = result.trace.understood
    assert understood.intent == "task"
    assert (understood.constraints.os, understood.constraints.devices) == ("Astra Linux", 10)
    if fake:
        assert understood.source == "llm" and understood.category == "защита"
        assert provider.calls == ["parse", "judge"] and result.trace.llm_calls == 2

    kit = result.bundle
    assert kit, result.trace.notes
    first = kit[0]
    product = catalog[first["product_key"]]
    selected = variant_of(catalog, first["product_key"], first["selected_sku"])
    # An endpoint antivirus for organisations, not a home edition, not a gateway or mail AV.
    assert first["role"] == "защита" and first["template_id"] == "astra_protection"
    assert first["product_key"] in {DRWEB, KESB}
    assert "Антивирусы для организаций" in product.category_path
    assert "Astra Linux" in first["source_os"] and first["source"].startswith("https://")
    # Ten devices: the SKU proves it or the caveat says how many are needed.
    assert first["checks"].get("devices") == "match" or "10 устройств" in first["caveat"]
    assert first["selected_sku"] == "5317" and "на 10 ПК" in selected.name
    # The catalogue lists Windows for this SKU: the source's Astra is not certified.
    assert first["checks"]["os"] == "unknown"
    assert "подтвердите у поставщика" in first["caveat"]

    roles = [card["role"] for card in kit]
    assert len(set(roles)) == len(roles) >= 2
    assert {"СЗИ", "сканер уязвимостей"} <= set(roles)
    assert len({card["product_key"] for card in kit}) == len(kit)
    for card in kit:
        variant = variant_of(catalog, card["product_key"], card["selected_sku"])
        assert variant.available and card["price"] == variant.price and card["url"] == variant.url
        assert card["why_together"] and card["source"].startswith("https://") and card["date"]
        assert "conflict" not in card["checks"].values()
        assert card["compatibility"] == "check_required"
        assert card["checks"].get("devices") == "match" or "10 устройств" in card["caveat"]
        assert not home_edition(catalog[card["product_key"]], variant)
    for card in result.cards:
        assert card.checks.get("os") != "conflict"
        product = catalog[card.product_key]
        if card.selected_sku is not None:
            assert not home_edition(product, variant_of(catalog, card.product_key,
                                                        card.selected_sku))
        assert "для дома" not in " ".join(product.category_path).casefold()


def test_kit_complements_state_their_licence_quantities(products, catalog):
    kit = {card["role"]: card for card in build_bundle(task(), [], products)}
    csp = kit["СЗИ"]
    assert csp["product_key"] == CSP
    assert "Astra Linux" in variant_of(catalog, CSP, csp["selected_sku"]).name
    # One licence per workstation: ten are needed, and the total is stated.
    assert "нужно 10 шт." in csp["caveat"] and "75 000 ₽" in csp["caveat"]
    scanner = kit["сканер уязвимостей"]
    name = variant_of(catalog, SCANNER, scanner["selected_sku"]).name
    # The smallest host tier covering ten: not the 1-, 4- or 8-address tiers.
    assert scanner["selected_sku"] == "487007" and "на 16 IP адресов" in name
    assert "Лицензия на 16 IP-адресов — не меньше нужных 10 устройств" in scanner["caveat"]


@pytest.mark.parametrize("record", [
    task("антивирус на 10 ПК", constraints=Constraints(os="Astra Linux SE 1.7")),
    task("Подберите комплект для отдела", category="антивирус",
         constraints=Constraints(os="Astra Linux", devices=10)),
    task("защита рабочих станций на Астре на 10 устройств"),
    task("Kaspersky или аналог для защиты 10 ПК на Astra", vendors_include=["Kaspersky"]),
])
def test_other_wordings_of_the_need_build_the_same_plan(products, record):
    kit = build_bundle(record, [], products)
    assert kit and kit[0]["role"] == "защита" and kit[0]["template_id"] == "astra_protection"
    assert "Astra Linux" in kit[0]["source_os"]


@pytest.mark.parametrize("record,template", [
    (task("нужно защитить 10 ПК на Windows"), "workplace"),
    (task("рабочее место на Astra Linux на 10 пользователей"), "workplace"),
    (task("защита от НСД на Astra"), "workplace"),
    (task("VPN для защиты рабочих мест на Astra"), "workplace"),
    (task("удалённый доступ и защита для офиса на Astra"), "remote_access"),
    (task("сканер уязвимостей и защита рабочих мест на Astra"), "vulnerability_protection"),
    (task("нужно защитить 10 ПК на Linux"), None),
    (task("защитить 10 ПК на РЕД ОС"), None),
])
def test_plan_is_for_antivirus_on_astra_only(products, record, template):
    kit = build_bundle(record, [], products)
    assert all(card["template_id"] != "astra_protection" for card in kit)
    assert {card["template_id"] for card in kit} == ({template} if template else set())


def test_astra_workplace_asked_for_an_antivirus_gets_it_after_the_os(products):
    kit = build_bundle(task("рабочее место на Astra с антивирусом на 10 ПК"), [], products)
    assert {card["template_id"] for card in kit} == {"workplace"}
    assert [card["role"] for card in kit][:2] == ["основа", "защита"]
    assert kit[1]["product_key"] == DRWEB and "Astra Linux" in kit[1]["source_os"]
    plain = build_bundle(task("рабочее место на Astra на 10 ПК"), [], products)
    assert "защита" not in {card["role"] for card in plain}
    assert all(card["source_os"] == [] for card in plain)


@pytest.mark.parametrize("query", [
    "нужно защитить 10 серверов на Astra Linux",
    "защита файлового сервера на Astra",
    "антивирус для серверов Astra Linux на 10 устройств",
    "защитить 10 рабочих станций и сервер на Astra",
])
def test_server_task_gets_no_workstation_protection_plan(products, query):
    record = task(query, constraints=Constraints(os="Astra Linux", devices=10))
    assert build_bundle(record, [], products) == []


@pytest.mark.parametrize("fake", [True, False], ids=["fake-llm", "rules"])
def test_server_task_through_the_agent_offers_no_workstation_licence(products, fake):
    query = "нужно защитить 10 серверов на Astra Linux"
    provider = FakeProvider({**PARSED, "search_queries": ["антивирус для серверов Astra Linux"]})
    result = agent_search(query, products, provider=provider if fake else None)
    assert result.bundle == []


DECLINED = [
    "нужно защитить 10 ПК на Astra Linux без антивируса",
    "нужно защитить 10 ПК на Astra Linux, антивирус уже есть",
    "нужно защитить 10 ПК на Astra Linux, антивирус не нужен",
    "нужно защитить 10 ПК на Astra Linux, антивирусная защита уже есть",
    "нужно защитить 10 ПК на Astra Linux, Kaspersky уже есть",
]


@pytest.mark.parametrize("query", DECLINED)
def test_declined_or_owned_antivirus_is_not_offered(products, query):
    kit = build_bundle(task(query, constraints=Constraints(os="Astra Linux", devices=10)), [],
                       products)
    assert kit and {card["product_key"] for card in kit}.isdisjoint({DRWEB, KESB})
    assert [card["role"] for card in kit] == ["СЗИ", "сканер уязвимостей"]
    assert all(card["template_id"] == "astra_protection" for card in kit)
    assert "Не добавлены роли: антивирус" in kit[0]["applicability_limits"]


@pytest.mark.parametrize("fake", [True, False], ids=["fake-llm", "rules"])
@pytest.mark.parametrize("query", DECLINED[:2])
def test_declined_antivirus_through_the_agent(products, query, fake):
    result = agent_search(query, products, provider=FakeProvider() if fake else None)
    assert result.bundle
    assert {card["product_key"] for card in result.bundle}.isdisjoint({DRWEB, KESB})
    assert "защита" not in {card["role"] for card in result.bundle}


@pytest.mark.parametrize("query", [
    "нужно защитить 10 ПК на Astra Linux, антивируса пока нет",
    "нужно защитить 10 ПК на Astra Linux, есть ли у вас антивирус?",
])
def test_missing_antivirus_or_a_question_is_still_a_request(products, query):
    kit = build_bundle(task(query), [], products)
    assert kit[0]["role"] == "защита" and kit[0]["product_key"] == DRWEB


@pytest.mark.parametrize("query", ["рабочее место на Astra без антивируса",
                                   "рабочее место на Astra, антивирус уже есть"])
def test_workplace_without_antivirus_stays_without_it(products, query):
    kit = build_bundle(task(query), [], products)
    assert {card["template_id"] for card in kit} == {"workplace"}
    assert "защита" not in {card["role"] for card in kit}


@pytest.mark.parametrize("devices,wanted", [(5, "5 устройств"), (1, "1 устройства")])
def test_fewer_pcs_get_the_ten_pc_pack_with_its_excess_stated(products, catalog, devices,
                                                               wanted):
    # The fixture's only Dr.Web licence is the 10-PC pack: it covers fewer PCs at extra cost.
    query = f"нужно защитить {devices} ПК на Astra Linux"
    kit = build_bundle(task(query), [], products)
    first = kit[0]
    assert (first["role"], first["product_key"], first["selected_sku"]) == ("защита", DRWEB,
                                                                            "5317")
    assert first["checks"]["devices"] == "unknown"
    assert (f"Лицензия рассчитана на большее число, чем нужно для {wanted} "
            "(от 10 устройств): подходящего SKU на меньшее число нет") in first["caveat"]
    csp = next(card for card in kit if card["role"] == "СЗИ")
    assert f"нужно {devices} шт." in csp["caveat"]
    scanner = next(card for card in kit if card["role"] == "сканер уязвимостей")
    covered = {5: "на 8 IP адресов", 1: "на 1 IP адрес"}[devices]
    assert covered in variant_of(catalog, SCANNER, scanner["selected_sku"]).name


def test_five_pc_task_through_the_agent_gets_the_kit_and_cards(products, catalog):
    result = agent_search("нужно защитить 5 ПК на Astra Linux", products, provider=None)
    assert result.trace.understood.constraints.devices == 5
    assert result.bundle and result.bundle[0]["product_key"] == DRWEB
    assert "от 10 устройств" in result.bundle[0]["caveat"]
    # Before, no antivirus SKU fitted 5 PCs: no kit, and no cards either.
    assert DRWEB in {card.product_key for card in result.cards}
    for card in result.cards:
        assert card.checks.get("os") != "conflict"
        if card.selected_sku is not None:
            variant = variant_of(catalog, card.product_key, card.selected_sku)
            assert not home_edition(catalog[card.product_key], variant)


def test_kit_without_its_antivirus_is_not_offered(products):
    # The fixture's other Astra antivirus (KESB) has only distribution media.
    for excluded in ("Dr.Web", "Доктор Веб"):
        assert build_bundle(task(vendors_exclude=[excluded]), [], products) == []
    assert build_bundle(task("нужно защитить 25 ПК на Astra Linux"), [], products) == []
    small = task(constraints=Constraints(budget_rub=15000))
    assert build_bundle(small, [], products) == []


def test_declined_complement_and_budget_keep_the_antivirus_first(products):
    kit = build_bundle(task("нужно защитить 10 ПК на Astra Linux без подписи"), [], products)
    assert [c["role"] for c in kit] == ["защита", "сканер уязвимостей"]
    kit = build_bundle(task(constraints=Constraints(budget_rub=50000)), [], products)
    assert kit[0]["product_key"] == DRWEB
    # Ten per-workstation CSP licences count against the budget, not one.
    total = sum(c["price"] * (10 if "нужно 10 шт." in c["caveat"] else 1) for c in kit)
    assert total <= 50000
    assert "сканер уязвимостей" not in {c["role"] for c in kit}


@pytest.fixture
def synthetic(tmp_path):
    """Synthetic identities, sources and licences used only for selection boundaries."""
    product = Product("synthetic:av", "Synthetic Antivirus", vendor="Synthetic Vendor",
                      category_path=["Антивирусы и безопасность", "Антивирусы для организаций"])
    role = {"role": "удалённый доступ", "product_keys": [product.product_key],
            "why_together": "Synthetic task reason", "source": "https://example.org/evidence",
            "date": "2026-11-26", "compatibility": "check_required", "caveat": "Check exact SKU"}
    data = {"schema_version": 1, "templates": [
        {"id": "remote_access", "title": "Synthetic kit", "trigger_categories": ["remote_access"],
         "applicability_limits": "Synthetic only", "roles": [role]}]}

    def write():
        (tmp_path / "bundle_templates.yaml").write_text(yaml.safe_dump(data), encoding="utf-8")

    write()
    return product, role, tmp_path, write


def offer(sku, name, price, **fields):
    return Variant(sku, name, f"https://example.org/{sku}", price=price, available=True, **fields)


def test_source_listed_os_leaves_catalogue_platform_unconfirmed(synthetic):
    product, role, path, write = synthetic
    product.variants = [offer("win", "Synthetic Antivirus лицензия", 100,
                              description="Платформа: Windows 10/Windows 11")]
    record = task("Synthetic task", category="remote_access",
                  constraints=Constraints(os="Astra Linux"))
    assert build_bundle(record, [], [product], path) == []  # No source: Windows conflicts.
    role.update(source_os=["Astra Linux"], source_sku=r"лицензи")
    write()
    card = build_bundle(record, [], [product], path)[0]
    assert card["checks"]["os"] == "unknown" and card["source_os"] == ["Astra Linux"]
    assert "подтвердите у поставщика" in card["caveat"]
    # The SKU's own title names its platform, or the source does not cover this licence.
    product.variants[0].name = "Synthetic Antivirus лицензия для Windows"
    assert build_bundle(record, [], [product], path) == []
    product.variants[0].name = "Synthetic Antivirus сертификат"
    assert build_bundle(record, [], [product], path) == []
    # A source listing another OS proves nothing for Astra.
    product.variants[0].name = "Synthetic Antivirus лицензия"
    role["source_os"] = ["РЕД ОС"]
    write()
    assert build_bundle(record, [], [product], path) == []


@pytest.mark.parametrize("bad", [{"source_os": "Astra Linux"}, {"source_os": [1]},
                                 {"source_sku": ["лицензи"]}])
def test_malformed_source_os_evidence_is_not_displayed(synthetic, bad):
    product, role, path, write = synthetic
    product.variants = [offer("base", "Synthetic Antivirus лицензия", 100)]
    role.update(bad)
    write()
    assert build_bundle(task("Synthetic task", category="remote_access"), [], [product],
                        path) == []


@pytest.mark.parametrize("home_variant", [
    {"params": [{"name": "Пользователь", "value": "Физлицо", "unit": None}]},
    {"description": "Срок действия: 12 мес. • Тип клиента: физлицо"},
])
def test_home_licence_is_not_offered_for_an_organisations_task(synthetic, home_variant):
    product, _, path, _ = synthetic
    product.variants = [offer("home", "Synthetic Antivirus лицензия", 50, **home_variant),
                        offer("business", "Synthetic Antivirus лицензия для бизнеса", 90,
                              params=[{"name": "Пользователь", "value": "Юрлицо", "unit": None}])]
    record = task("Synthetic task", category="remote_access")
    assert build_bundle(record, [], [product], path)[0]["selected_sku"] == "business"
    product.variants.pop()
    assert build_bundle(record, [], [product], path) == []
    home = task("Synthetic task для домашнего компьютера", category="remote_access")
    assert build_bundle(home, [], [product], path)[0]["selected_sku"] == "home"


def test_home_catalogue_section_is_not_offered(synthetic):
    product, _, path, _ = synthetic
    product.category_path = ["Антивирусы и безопасность", "Антивирусы для дома"]
    product.variants = [offer("base", "Synthetic Antivirus лицензия", 50,
                              params=[{"name": "Пользователь", "value": "Юрлицо", "unit": None}])]
    assert build_bundle(task("Synthetic task", category="remote_access"), [], [product],
                        path) == []


def test_host_tiers_cover_the_requested_devices(synthetic):
    product, _, path, _ = synthetic
    product.variants = [
        offer("t4", "Synthetic Scanner лицензия на 4 IP адреса", 40),
        offer("t16", "Synthetic Scanner лицензия на 16 IP адресов", 160),
        offer("t64", "Synthetic Scanner лицензия на 64 IP адреса", 640),
        offer("all", "Synthetic Scanner лицензия без ограничения IP адресов", 900),
        offer("unknown", "Synthetic Scanner лицензия", 10),
        offer("addon", "Synthetic Scanner (дополнительный IP к лицензии)", 5),
        offer("switch", "Synthetic Scanner лицензия при переходе с других средств, на 16 IP", 80),
    ]

    def chosen(devices):
        record = task("Synthetic task", category="remote_access",
                      constraints=Constraints(devices=devices))
        return build_bundle(record, [], [product], path)[0]

    card = chosen(10)
    assert card["selected_sku"] == "t16" and card["checks"]["devices"] == "unknown"
    assert "Лицензия на 16 IP-адресов — не меньше нужных 10 устройств" in card["caveat"]
    assert chosen(3)["selected_sku"] == "t4"
    assert chosen(21)["selected_sku"] == "t64"
    card = chosen(100)
    assert card["selected_sku"] == "all"
    assert "без ограничения IP-адресов — не меньше нужных 100 устройств" in card["caveat"]
    # Without a count, the unproven cheapest licence stays a candidate; add-ons never are.
    record = task("Synthetic task", category="remote_access")
    assert build_bundle(record, [], [product], path)[0]["selected_sku"] == "unknown"


def test_a_larger_fixed_pack_is_the_last_resort_with_its_excess_stated(synthetic):
    product, _, path, _ = synthetic
    product.variants = [
        offer("p3", "Synthetic Antivirus лицензия на 3 ПК", 30),
        offer("p10", "Synthetic Antivirus лицензия на 10 ПК", 100),
        offer("p25", "Synthetic Antivirus лицензия на 25 ПК", 250),
        # Disjoint evidence (title 10, field 25) proves no capacity at all.
        offer("odd", "Synthetic Antivirus лицензия на 10 ПК", 1,
              params=[{"name": "Количество устройств", "value": "25", "unit": None}]),
    ]

    def chosen(devices=None, users=None, budget=None):
        record = task("Synthetic task", category="remote_access",
                      constraints=Constraints(devices=devices, users=users, budget_rub=budget))
        kit = build_bundle(record, [], [product], path)
        return kit[0] if kit else None

    assert chosen(3)["selected_sku"] == "p3" and chosen(3)["checks"]["devices"] == "match"
    assert chosen(10)["selected_sku"] == "p10"
    # No exact pack: the smallest pack that covers the request, with the excess stated.
    card = chosen(5)
    assert card["selected_sku"] == "p10" and card["checks"]["devices"] == "unknown"
    assert ("Лицензия рассчитана на большее число, чем нужно для 5 устройств "
            "(от 10 устройств)") in card["caveat"]
    assert chosen(11)["selected_sku"] == "p25"
    assert chosen(26) is None  # A pack smaller than the request is never offered.
    # A pack is bought once: the budget counts its price, not one per device.
    assert chosen(5, budget=120)["selected_sku"] == "p10"
    assert chosen(5, budget=90) is None
    # Any licence that does not overshoot wins over a larger pack.
    product.variants.append(offer("plain", "Synthetic Antivirus лицензия", 500))
    card = chosen(5)
    assert card["selected_sku"] == "plain"
    assert "Число устройств в SKU не указано" in card["caveat"]
    product.variants = [offer("u50", "Synthetic Office лицензия на 50 пользователей", 900)]
    card = chosen(users=10)
    assert card["selected_sku"] == "u50"
    assert "нужно для 10 пользователей (от 50 пользователей)" in card["caveat"]


def test_per_workstation_licence_quantity_and_unknown_capacity_are_stated(synthetic):
    product, _, path, _ = synthetic
    product.variants = [offer("each", "Synthetic CSP лицензия на одном рабочем месте", 1500)]
    record = task("Synthetic task", category="remote_access", constraints=Constraints(devices=21))
    card = build_bundle(record, [], [product], path)[0]
    assert "для 21 устройства нужно 21 шт. — около 31 500 ₽" in card["caveat"]
    # The budget counts every licence of the quantity.
    record.constraints.budget_rub = 30000
    assert build_bundle(record, [], [product], path) == []
    product.variants = [offer("plain", "Synthetic CSP лицензия", 1500)]
    record = task("Synthetic task", category="remote_access", constraints=Constraints(users=10))
    card = build_bundle(record, [], [product], path)[0]
    assert ("Число пользователей в SKU не указано: убедитесь, что лицензия покрывает "
            "10 пользователей") in card["caveat"]
    product.variants = [offer("ten", "Synthetic CSP лицензия на 10 ПК", 1500)]
    record = task("Synthetic task", category="remote_access", constraints=Constraints(devices=10))
    card = build_bundle(record, [], [product], path)[0]
    assert card["checks"]["devices"] == "match" and "10 устройств" not in card["caveat"]
