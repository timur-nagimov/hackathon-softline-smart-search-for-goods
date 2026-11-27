"""Parse agent: rules fast path, validated LLM record and rules fallback (stub providers)."""

import copy
import json
import time

import pytest

from search import project_path
from search.agent import parse
from search.agent.contracts import (
    TASK_RECORD_JSON_SCHEMA,
    LLMError,
    LLMResult,
    Provider,
    TaskRecord,
)
from search.agent.parse import parse_task, prepare_catalogue, system_prompt
from search.feed import parse_feed
from search.models import Product, Variant

ASTRA_QUERY = "нужно защитить 10 ПК на Astra кроме Kaspersky"
NO_CONSTRAINTS = {
    "users": None,
    "devices": None,
    "duration_months": None,
    "os": None,
    "license_type": None,
    "budget_rub": None,
}


def llm_record(**changes) -> dict:
    """A schema-valid LLM answer; changes may replace top-level fields or constraints."""
    record = {
        "intent": "task",
        "kind": "software",
        "category": "антивирус",
        "vendors_include": [],
        "vendors_exclude": ["Kaspersky"],
        "family": None,
        "edition": None,
        "version": None,
        "constraints": {**NO_CONSTRAINTS, "devices": 10, "os": "Astra Linux"},
        "segment": None,
        "search_queries": ["антивирус для Astra Linux", "Dr.Web Desktop Security Suite"],
    }
    record["constraints"].update(changes.pop("constraints", {}))
    record.update(changes)
    return record


class StubProvider:
    """Implements the Provider protocol; records every call and never touches a network."""

    name = "stub"
    model = "stub-model"

    def __init__(self, data=None, *, error=None, delay=0.0, answer=None):
        self.data, self.error, self.delay, self.answer = data, error, delay, answer
        self.calls = []

    def complete_json(self, *, system, user, schema, timeout_s):
        self.calls.append(
            {"system": system, "user": user, "schema": schema, "timeout_s": timeout_s}
        )
        if self.delay:
            time.sleep(self.delay)
        if self.error is not None:
            raise self.error
        if self.answer is not None:
            return self.answer
        return LLMResult(
            data=copy.deepcopy(self.data),
            model=self.model,
            prompt_tokens=420,
            completion_tokens=80,
            latency_ms=15.0,
            cached=False,
        )


@pytest.fixture(scope="module")
def products() -> list[Product]:
    return parse_feed(project_path("tests/fixtures/feed_sample.xml"))


def assert_valid(record: TaskRecord) -> None:
    """Every record is a complete, serializable contract value."""
    assert TaskRecord.from_dict(record.to_dict()) == record
    json.dumps(record.to_dict(), ensure_ascii=False)


def test_stub_implements_provider_protocol():
    assert isinstance(StubProvider(), Provider)


# A1: rules fast path for exact catalogue identities.


@pytest.mark.parametrize(
    ("query", "vendor", "kind"),
    [
        ("Kaspersky Small Office Security", "Лаборатория Касперского", "software"),
        ("Dr.Web Desktop Security Suite", "Доктор Веб", "software"),
        ("МойОфис Стандартный 3", "МойОфис", "software"),
        ("Ноутбук LENOVO V15 G4 IRU Intel Core i5-13420H (черный)", "LENOVO", "hardware"),
    ],
)
def test_exact_fixture_title_is_answered_by_rules_without_llm(products, query, vendor, kind):
    assert any(product.name == query for product in products)
    provider = StubProvider(llm_record())
    record, meta = parse_task(query, products, provider=provider)
    assert provider.calls == []
    assert meta["fast_path"] is True
    assert meta["llm"] is None and meta["error"] is None
    assert meta["latency_ms"] >= 0
    assert record.source == "rules"
    assert record.intent == "product"
    assert record.family == query
    assert record.vendors_include == [vendor]
    assert record.kind == kind
    assert record.search_queries == [query]
    assert record.confidence == 1.0
    assert_valid(record)


def test_fast_path_keeps_purchase_constraints_of_an_exact_title(products):
    provider = StubProvider(llm_record())
    record, meta = parse_task(
        "Kaspersky Small Office Security для 10 ПК на 1 год продление до 30 000 руб",
        products,
        provider=provider,
    )
    assert provider.calls == [] and meta["fast_path"] is True
    assert record.source == "rules"
    assert record.constraints.to_dict() == {
        **NO_CONSTRAINTS,
        "devices": 10,
        "duration_months": 12,
        "license_type": "renewal",
        "budget_rub": 30000,
    }


def test_family_alias_and_platform_clause_stay_on_fast_path(products):
    record, meta = parse_task("Microsoft Office 2021", products)
    assert meta["fast_path"] is True and record.source == "rules"
    assert (record.family, record.version) == ("Microsoft Office", "2021")
    assert record.vendors_include == ["Microsoft Corporation"]
    record, meta = parse_task("Dr.Web Desktop Security Suite на Astra", products)
    assert meta["fast_path"] is True
    assert record.constraints.os == "Astra Linux"


@pytest.mark.parametrize(
    "query",
    [
        "Kaspersky Small Office Security для бухгалтерии",  # an unresolved extra need
        "kaspersky small ofice security",  # a typo repair is not an exact identity
        "Kaspersky Small Office Security или Dr.Web Desktop Security Suite",  # comparison
        "антивирус",  # a category, not a concrete product
    ],
)
def test_anything_beyond_a_literal_identity_goes_to_the_llm(products, query):
    provider = StubProvider(llm_record(intent="product", constraints={"devices": None}))
    record, meta = parse_task(query, products, provider=provider)
    assert len(provider.calls) == 1
    assert meta["fast_path"] is False
    assert record.source == "llm"


# A1: LLM record for a free-form task.


def test_llm_task_record_for_astra_query(products):
    provider = StubProvider(llm_record())
    record, meta = parse_task(ASTRA_QUERY, products, provider=provider)
    assert meta["fast_path"] is False and meta["error"] is None
    assert isinstance(meta["llm"], LLMResult) and meta["llm"].prompt_tokens == 420
    assert record.source == "llm"
    assert record.query == ASTRA_QUERY
    assert record.intent == "task"
    assert record.kind == "software"
    assert record.category == "антивирус"
    assert record.constraints.to_dict() == {**NO_CONSTRAINTS, "devices": 10, "os": "Astra Linux"}
    # The vocabulary label keeps its spelling and gains the catalogue's own vendor name.
    assert record.vendors_exclude == ["Kaspersky", "Лаборатория Касперского"]
    assert record.vendors_include == []
    assert 1 <= len(record.search_queries) <= 3
    assert record.search_queries == llm_record()["search_queries"]
    assert_valid(record)
    [call] = provider.calls
    assert call["schema"] == TASK_RECORD_JSON_SCHEMA
    assert call["timeout_s"] == 3.0
    assert ASTRA_QUERY in call["user"]


def test_system_prompt_is_russian_and_describes_the_schema(products):
    prompt = system_prompt(products)
    for phrase in (
        "intent",
        "product",
        "category",
        "task",
        "comparison",
        "nonsense",
        "vendors_exclude",
        "«кроме X», «не X», «без X»",
        "search_queries",
        "от 1 до 3",
        "широкий",
        "по одному на подходящего кандидата",
        "budget_rub",
        "segment",
    ):
        assert phrase in prompt
    # The catalogue digest comes from the supplied products' vocabulary.
    assert "Антивирусы и безопасность" in prompt
    assert "Kaspersky" in prompt


def novel_catalogue() -> list[Product]:
    return [
        Product(
            product_key="group:900001",
            name="Квазар Бэкап Сервер",
            vendor="Квазар Софт",
            category_ids=["900"],
            category_path=["Квантовые утилиты", "Резервирование квантов"],
        ),
        Product(
            product_key="group:900002",
            name="Квазар Бэкап Агент",
            vendor="Квазар Софт",
            category_ids=["900"],
            category_path=["Квантовые утилиты", "Резервирование квантов"],
        ),
    ]


def test_llm_prompt_vocabulary_is_scoped_to_the_supplied_products(products):
    provider = StubProvider(llm_record(vendors_exclude=[], constraints={"os": None}))
    parse_task("чем защитить кванты от сбоев", novel_catalogue(), provider=provider)
    [call] = provider.calls
    # The instructions use well-known names as examples; the catalogue section follows them.
    instructions, catalogue = call["system"].split("Каталог магазина:\n")
    assert "Квазар Софт" in catalogue and "Квазар Софт" not in instructions
    assert "Квантовые утилиты" in catalogue
    assert "Квазар Бэкап Сервер" in catalogue
    for unrelated in ("Kaspersky", "Касперского", "Microsoft", "LENOVO", "Антивирусы"):
        assert unrelated not in catalogue
    assert "LENOVO" not in instructions and "Microsoft" not in instructions
    # Switching back to the fixture rebuilds the digest instead of reusing a stale one.
    provider = StubProvider(llm_record())
    parse_task(ASTRA_QUERY, products, provider=provider)
    catalogue = provider.calls[0]["system"].split("Каталог магазина:\n")[1]
    assert "Квазар Софт" not in catalogue
    assert "Kaspersky" in catalogue and "LENOVO" in catalogue


def forbidden_vocabulary(*args, **kwargs):
    raise AssertionError("vocabulary built during a query")


@pytest.mark.parametrize("query", ["Adobe InCopy", "Kaspersky Small Office Security на 1 год", ""])
def test_fast_path_does_no_catalogue_work(products, monkeypatch, query):
    monkeypatch.setattr(parse, "_catalogue_cache", [])
    monkeypatch.setattr(parse, "build_vocabulary", forbidden_vocabulary)
    monkeypatch.setattr(parse, "_projection", forbidden_vocabulary)
    record, meta = parse_task(query, list(products))
    assert meta["fast_path"] is True and record.source == "rules"


def kvazar_variant(sku: str, licence: str) -> Variant:
    return Variant(
        sku=sku,
        name=f"Квазар {sku}",
        url=f"https://example.test/{sku}",
        params=[{"name": "Тип лицензии", "value": licence, "unit": None}],
    )


@pytest.mark.parametrize(
    "edit",
    [
        lambda ps: setattr(ps[0], "vendor", "Новый Вендор"),
        lambda ps: ps[0].category_path.__setitem__(slice(None), ["Новая Категория"]),
        lambda ps: ps[1].category_path.append("Квантовые архивы"),
        lambda ps: setattr(ps[1], "name", "Квазар Облако"),
        lambda ps: setattr(ps[0], "product_type", "электроника"),
        lambda ps: ps[0].raw_fields.__setitem__("vendor", "Квазар Холдинг"),
        lambda ps: ps[0].variants.append(kvazar_variant("Q-1", "Подписка")),
        lambda ps: ps.append(
            Product(product_key="group:900003", name="Квант Монитор", vendor="Квант Лаб")
        ),
    ],
    ids=[
        "vendor",
        "category-list",
        "category-append",
        "name",
        "product-type",
        "raw-vendor",
        "variant",
        "new-product",
    ],
)
def test_in_place_catalogue_edits_never_leave_a_stale_prompt(monkeypatch, edit):
    """Review T-1491: edits to the same list or Product objects rebuild the cached parts."""

    def observe(ps):
        provider = StubProvider(llm_record(vendors_exclude=[], constraints={"os": None}))
        parse_task("Квазар Холдинг для бэкапа", ps, provider=provider)
        answers = [parse_task(q, ps)[0].to_dict() for q in ("Квазар Софт", "Квазар Холдинг")]
        return provider.calls[0]["system"], system_prompt(ps), answers

    ps = novel_catalogue()
    prepare_catalogue(ps)
    before = observe(ps)
    edit(ps)
    after = observe(ps)
    monkeypatch.setattr(parse, "_catalogue_cache", [])
    cold = observe(copy.deepcopy(ps))
    assert after != before  # the edit is visible to a fresh build...
    assert after == cold  # ...and the reused catalogue shows exactly that


def test_review_scenario_vendor_and_category_edit_reaches_record_and_prompt():
    ps = [
        Product(
            "group:900001",
            "Квазар Бэкап Сервер",
            vendor="Квазар Софт",
            category_path=["Квантовые утилиты"],
        )
    ]
    prepare_catalogue(ps)
    assert parse_task("Квазар Софт", ps)[0].vendors_include == ["Квазар Софт"]
    ps[0].vendor = "Новый Вендор"
    ps[0].category_path[:] = ["Новая Категория"]
    record, _ = parse_task("Квазар Софт", ps)
    assert record.vendors_include == [] and record.intent == "task"
    catalogue = system_prompt(ps).split("Каталог магазина:\n")[1]
    assert "Новый Вендор" in catalogue and "Новая Категория" in catalogue
    assert "Квазар Софт" not in catalogue and "Квантовые утилиты" not in catalogue


def test_variant_parameters_are_not_in_the_prompt_so_their_edits_cannot_go_stale(monkeypatch):
    ps = novel_catalogue()
    ps[0].variants.append(kvazar_variant("Q-1", "Продление"))
    prepare_catalogue(ps)
    ps[0].variants[0].params[0]["value"] = "Полная версия"
    prompt = system_prompt(ps)
    monkeypatch.setattr(parse, "_catalogue_cache", [])
    assert prompt == system_prompt(copy.deepcopy(ps))
    for value in ("license_types", "os_values", "Продление", "Полная версия"):
        assert value not in prompt


def test_unchanged_catalogue_reuses_one_build(products, monkeypatch):
    builds = []
    real = parse.build_vocabulary

    def counted(*args, **kwargs):
        builds.append(1)
        return real(*args, **kwargs)

    monkeypatch.setattr(parse, "_catalogue_cache", [])
    monkeypatch.setattr(parse, "build_vocabulary", counted)
    ps = novel_catalogue()
    prepare_catalogue(ps)
    for query in ("чем защитить кванты", "Квазар Софт", "qzxvplm123"):
        parse_task(query, ps, provider=StubProvider(llm_record()))
    assert len(builds) == 1
    ps[1].name = "Квазар Облако"
    parse_task("чем защитить кванты", ps, provider=StubProvider(llm_record()))
    parse_task("Квазар Софт", ps)
    assert len(builds) == 2
    assert len(parse._catalogue_cache) == 1


def test_prepared_catalogue_spares_every_query_the_vocabulary_work(products, monkeypatch):
    monkeypatch.setattr(parse, "_catalogue_cache", [])
    prepare_catalogue(products)
    monkeypatch.setattr(parse, "build_vocabulary", forbidden_vocabulary)
    provider = StubProvider(llm_record())
    record, _ = parse_task(ASTRA_QUERY, products, provider=provider)
    assert record.vendors_exclude == ["Kaspersky", "Лаборатория Касперского"]
    assert provider.calls[0]["system"] == system_prompt(products)
    record, _ = parse_task("Kaspersky", products)
    assert record.vendors_include == ["Лаборатория Касперского"]
    record, _ = parse_task("qzxvplm123", products)
    assert record.intent == "nonsense"


# A2: rules fallback.


def test_no_provider_returns_rules_fallback_with_rules_constraints(products):
    record, meta = parse_task("антивирус для 10 ПК", products)
    assert record.source == "rules_fallback"
    assert meta == {
        "fast_path": False,
        "llm": None,
        "error": None,
        "latency_ms": meta["latency_ms"],
        "notes": ["LLM не подключена: запрос разобран правилами"],
    }
    assert record.intent == "task"
    assert record.category == "антивирус"
    assert record.kind == "software"
    assert record.constraints.devices == 10
    assert record.search_queries == ["антивирус для 10 ПК"]
    assert_valid(record)


@pytest.mark.parametrize(
    "error", [LLMError("timeout after 3 s"), RuntimeError("socket closed"), KeyError("data")]
)
def test_raising_provider_falls_back_and_never_raises(products, error):
    provider = StubProvider(error=error)
    record, meta = parse_task("антивирус для 10 ПК", products, provider=provider)
    assert len(provider.calls) == 1
    assert record.source == "rules_fallback"
    assert record.constraints.devices == 10
    assert meta["llm"] is None
    assert meta["error"].startswith(type(error).__name__)


def test_invalid_llm_values_fall_back_but_keep_the_spent_result(products):
    provider = StubProvider(llm_record(constraints={"devices": "ten"}))
    record, meta = parse_task("антивирус для 10 ПК", products, provider=provider)
    assert record.source == "rules_fallback"
    assert record.constraints.devices == 10
    assert meta["error"].startswith("invalid LLM record: constraints.devices")
    # The tokens were spent, so the trace can still count them.
    assert isinstance(meta["llm"], LLMResult)


@pytest.mark.parametrize(
    "data",
    [
        llm_record(search_queries=[]),
        llm_record(search_queries=["a", "b", "c", "d"]),
        llm_record(intent="buy"),
        llm_record(vendors_include=["Kaspersky"]),  # included and excluded at once
        {"intent": "task"},
        ["not", "an", "object"],
        None,
    ],
)
def test_schema_violations_fall_back(products, data):
    provider = StubProvider(data)
    record, meta = parse_task(ASTRA_QUERY, products, provider=provider)
    assert record.source == "rules_fallback"
    assert meta["error"].startswith("invalid LLM record")
    assert record.constraints.devices == 10
    assert record.constraints.os == "Astra Linux"


def test_provider_answer_of_the_wrong_type_falls_back(products):
    provider = StubProvider(answer=llm_record())  # a dict, not an LLMResult
    record, meta = parse_task(ASTRA_QUERY, products, provider=provider)
    assert record.source == "rules_fallback"
    assert meta["error"].startswith("LLMError: provider returned dict")


def test_hung_provider_is_abandoned_at_the_deadline(products):
    provider = StubProvider(llm_record(), delay=3.0)
    started = time.perf_counter()
    record, meta = parse_task("антивирус для 10 ПК", products, provider=provider, timeout_s=0.2)
    assert time.perf_counter() - started < 1.5
    assert record.source == "rules_fallback"
    assert record.constraints.devices == 10
    assert "did not answer within 0.2 s" in meta["error"]


def test_explicit_query_numbers_win_over_the_llm(products):
    provider = StubProvider(
        llm_record(constraints={"devices": 5, "duration_months": 24, "budget_rub": 999})
    )
    record, meta = parse_task(
        "нужно защитить 10 ПК на Astra на 1 год бюджет 50 тыс", products, provider=provider
    )
    assert record.source == "llm"
    assert record.constraints.devices == 10
    assert record.constraints.duration_months == 12
    assert record.constraints.budget_rub == 50000
    assert record.constraints.os == "Astra Linux"
    assert "devices: в запросе 10, LLM предложила 5" in meta["notes"]


def test_llm_keeps_values_the_rules_did_not_read(products):
    provider = StubProvider(llm_record(constraints={"devices": 7, "os": None, "users": 3}))
    record, _ = parse_task("антивирус для семи компьютеров на Astra", products, provider=provider)
    assert record.constraints.devices == 7  # 'семи' is not an explicit digit
    assert record.constraints.users == 3
    assert record.constraints.os == "Astra Linux"  # missing in the answer, read by the rules


def test_rules_exclusions_fill_an_llm_answer_without_them(products):
    provider = StubProvider(llm_record(vendors_exclude=[]))
    record, _ = parse_task("антивирус без Kaspersky для 10 ПК", products, provider=provider)
    assert record.source == "llm"
    assert record.vendors_exclude == ["Лаборатория Касперского"]


@pytest.mark.parametrize(
    ("query", "intent", "expected"),
    [
        (
            "kaspersky small ofice security",
            "product",
            {"family": "Kaspersky Small Office Security"},
        ),
        ("Kaspersky", "product", {"vendors_include": ["Лаборатория Касперского"]}),
        ("ноутбук", "category", {"category": "ноутбук", "kind": "hardware"}),
        ("сервер до 300 тыс. руб", "category", {"category": "сервер"}),
        ("антивирус для 10 ПК", "task", {"category": "антивирус"}),
        ("купить 10 компьютеров", "task", {"search_queries": ["купить 10 компьютеров"]}),
        ("qzxvplm123", "nonsense", {"search_queries": [], "confidence": 0.0}),
    ],
)
def test_fallback_intent_comes_from_the_rules(products, query, intent, expected):
    record, meta = parse_task(query, products)
    assert record.source == "rules_fallback" and meta["fast_path"] is False
    assert record.intent == intent
    for name, value in expected.items():
        assert getattr(record, name) == value
    assert_valid(record)


def test_fallback_reads_krome_as_a_vendor_exclusion(products):
    record, _ = parse_task("антивирус кроме Kaspersky", products)
    assert record.intent == "category"
    assert record.vendors_exclude == ["Лаборатория Касперского"]
    assert record.search_queries == ["антивирус"]
    record, _ = parse_task(ASTRA_QUERY, products)
    assert record.intent == "task"
    assert record.vendors_exclude == ["Лаборатория Касперского"]
    assert record.constraints.to_dict() == {**NO_CONSTRAINTS, "devices": 10, "os": "Astra Linux"}
    assert record.search_queries == ["нужно защитить 10 ПК на Astra"]


@pytest.mark.parametrize(
    ("text", "budget"),
    [
        ("антивирус до 50 000 руб", 50000),
        ("антивирус не дороже 5000р", 5000),
        ("антивирус бюджетом 1,5 млн", 1500000),
        ("антивирус за 1.200.000 ₽", 1200000),
        ("антивирус от 5000 руб", None),
        ("бюджетный ноутбук 15 дюймов", None),
        ("антивирус до 2 лет", None),
    ],
)
def test_budget_is_read_only_as_an_explicit_rouble_upper_bound(products, text, budget):
    record, _ = parse_task(text, products)
    assert record.constraints.budget_rub == budget


@pytest.mark.parametrize("query", ["", "   ", "?!"])
def test_blank_query_is_nonsense_without_an_llm_call(products, query):
    provider = StubProvider(llm_record())
    record, meta = parse_task(query, products, provider=provider)
    assert provider.calls == []
    assert record.intent == "nonsense" and record.search_queries == []
    assert meta["fast_path"] is True
    assert_valid(record)


def test_profile_only_fills_segment(products):
    record, _ = parse_task("антивирус для 10 ПК", products, profile={"segment": "gov"})
    assert record.segment == "gov"
    assert record.constraints.devices == 10
    record, _ = parse_task("Adobe InCopy", products, profile={"segment": "smb", "users": 5})
    assert record.segment == "smb" and record.constraints.users is None
    record, _ = parse_task("Adobe InCopy", products, profile={"segment": "household"})
    assert record.segment is None
    provider = StubProvider(llm_record())
    record, _ = parse_task(ASTRA_QUERY, products, provider=provider, profile={"segment": "smb"})
    assert record.segment == "smb"
    provider = StubProvider(llm_record(segment="gov"))
    record, _ = parse_task(ASTRA_QUERY, products, provider=provider, profile={"segment": "smb"})
    assert record.segment == "gov"  # the query's own statement wins


@pytest.mark.parametrize("timeout_s", [0, -1, float("nan"), float("inf"), "3"])
def test_invalid_timeout_is_rejected(products, timeout_s):
    with pytest.raises(ValueError, match="timeout_s"):
        parse_task(ASTRA_QUERY, products, timeout_s=timeout_s)
