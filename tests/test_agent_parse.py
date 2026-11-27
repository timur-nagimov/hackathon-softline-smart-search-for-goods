"""Parse agent: rules fast path, validated LLM record and rules fallback (stub providers)."""

import copy
import datetime
import gc
import json
import random
import shutil
import time
from concurrent.futures import ThreadPoolExecutor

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
from search.agent.llm import FakeProvider, OpenAICompatibleProvider, ReplayProvider, cost_rub
from search.agent.parse import (
    clear_response_cache,
    parse_task,
    prepare_catalogue,
    provider_identity,
    system_prompt,
)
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


# T-1494 A1: successful answers are cached by normalized request.

CACHE_NOTE = "ответ LLM взят из кэша: новый вызов модели не понадобился"


@pytest.fixture
def responses(monkeypatch) -> parse._ResponseCache:
    """A private, empty response cache with the default limits: the test sees only its own."""
    cache = parse._ResponseCache()
    monkeypatch.setattr(parse, "_responses", cache)
    return cache


class EchoProvider(StubProvider):
    """Answers with the request's own text as the first search query, to tell answers apart."""

    def complete_json(self, *, system, user, schema, timeout_s):
        self.data = llm_record(search_queries=[user.removeprefix("Запрос покупателя: ")])
        return super().complete_json(system=system, user=user, schema=schema, timeout_s=timeout_s)


def test_repeated_request_is_answered_from_the_cache(products, responses):
    provider = StubProvider(llm_record())
    first, first_meta = parse_task(ASTRA_QUERY, products, provider=provider)
    # Only letter case, a no-break space, a tab and extra spaces differ.
    variant = "  НУЖНО защитить 10 пк на\tASTRA  кроме kaspersky "
    second, second_meta = parse_task(variant, products, provider=provider)
    assert len(provider.calls) == 1
    assert first.source == second.source == "llm"
    assert second.query == variant
    assert {**second.to_dict(), "query": ASTRA_QUERY} == first.to_dict()
    assert_valid(second)
    assert first_meta["llm"].cached is False
    hit = second_meta["llm"]
    assert isinstance(hit, LLMResult) and hit.cached is True
    # The modeled usage stays inspectable, but the hit costs nothing new.
    assert (hit.model, hit.prompt_tokens, hit.completion_tokens) == ("stub-model", 420, 80)
    assert hit.data == first_meta["llm"].data and hit.data is not first_meta["llm"].data
    assert cost_rub(first_meta["llm"], 1.0, 2.0) == pytest.approx(0.58)
    assert cost_rub(hit, 1.0, 2.0) == 0.0
    assert second_meta["fast_path"] is False and second_meta["error"] is None
    assert CACHE_NOTE in second_meta["notes"] and CACHE_NOTE not in first_meta["notes"]
    assert len(responses) == 1


def test_cache_hits_return_independent_records_meta_and_notes(products, responses):
    provider = StubProvider(llm_record(constraints={"devices": 5}))
    query = "нужно защитить 10 ПК на Astra на 1 год"
    first, first_meta = parse_task(query, products, provider=provider)
    expected_record = first.to_dict()
    expected_data = copy.deepcopy(first_meta["llm"].data)
    assert first_meta["notes"] == ["devices: в запросе 10, LLM предложила 5"]
    # Spoil everything the first call returned.
    first.vendors_exclude.append("Доктор Веб")
    first.search_queries[:] = ["испорчено"]
    first.constraints.devices = 99
    first_meta["llm"].data["category"] = "испорчено"
    first_meta["llm"].data["search_queries"].append("испорчено")
    first_meta["notes"].append("испорчено")
    second, second_meta = parse_task(query, products, provider=provider)
    assert second.to_dict() == expected_record
    assert second_meta["llm"].data == expected_data
    assert second_meta["notes"] == ["devices: в запросе 10, LLM предложила 5", CACHE_NOTE]
    # Spoiling a hit leaves the next hit alone as well.
    second.vendors_exclude.clear()
    second.constraints.os = "Windows"
    second_meta["llm"].data["constraints"]["os"] = "Windows"
    second_meta["notes"].clear()
    third, third_meta = parse_task(query, products, provider=provider)
    assert len(provider.calls) == 1
    assert third.to_dict() == expected_record
    assert third_meta["llm"].data == expected_data
    assert third_meta["notes"] == ["devices: в запросе 10, LLM предложила 5", CACHE_NOTE]
    assert third is not second and third.search_queries is not second.search_queries
    assert third_meta is not second_meta and third_meta["llm"] is not second_meta["llm"]


def forbidden_cache_key(*args, **kwargs):
    raise AssertionError("response cache consulted on the rules fast path")


def test_rules_fast_path_never_reaches_the_provider_or_the_cache(products, responses, monkeypatch):
    provider = StubProvider(llm_record())
    parse_task(ASTRA_QUERY, products, provider=provider)
    monkeypatch.setattr(parse, "_response_key", forbidden_cache_key)
    for _ in range(2):
        for query in (
            "Kaspersky Small Office Security",
            "МойОфис Стандартный 3",
            "Microsoft Office 2021",
            "Kaspersky Small Office Security для 10 ПК на 1 год",
            "?!",
        ):
            record, meta = parse_task(query, products, provider=provider)
            assert meta["fast_path"] is True and meta["llm"] is None
            assert record.source == "rules"
    assert len(provider.calls) == 1 and len(responses) == 1


# T-1494 A2: a changed request never reuses an answer.


@pytest.mark.parametrize(
    "variant",
    [
        "антивирус для 10 ПК на Astra",  # the exclusion is gone
        "антивирус для 10 ПК на Astra кроме Dr.Web",  # another vendor excluded
        "антивирус для 10 ПК на Astra без Kaspersky",  # another negation wording
        "антивирус для 100 ПК на Astra кроме Kaspersky",  # another number
        "антивирус для 1 0 ПК на Astra кроме Kaspersky",  # spacing inside a number
        "антивирус для １０ ПК на Astra кроме Kaspersky",  # full-width digits are kept
        "антивирус для 10 ПК на Astra кроме Kaspersky до 50 000 руб",  # a budget
        "антивирус для 10 ПК на Astra кроме Kaspersky на 2 года",  # a term
        "антивирус для 10 ПК на Astra, кроме Kaspersky",  # punctuation
        "антивирус для 10 ПК на Astra кроме Kaspersky?",
    ],
)
def test_changed_query_text_never_reuses_an_answer(products, responses, variant):
    base = "антивирус для 10 ПК на Astra кроме Kaspersky"
    provider = EchoProvider()
    assert parse_task(base, products, provider=provider)[0].search_queries == [base]
    record, meta = parse_task(variant, products, provider=provider)
    assert len(provider.calls) == 2 and meta["llm"].cached is False
    assert record.search_queries == [variant]
    # Both answers are kept apart and each is reused for its own request.
    assert parse_task(base.upper(), products, provider=provider)[0].search_queries == [base]
    assert parse_task(variant, products, provider=provider)[0].search_queries == [variant]
    assert len(provider.calls) == 2


def test_profile_is_part_of_the_cached_request(products, responses):
    provider = StubProvider(llm_record())
    query = "антивирус для 10 ПК"
    profiles = [
        None,
        {"segment": "smb"},
        {"segment": "gov"},
        {"segment": "gov", "users": 5},
        {"segment": "smb", "history": ["Astra Linux"]},
    ]
    for profile in profiles:
        parse_task(query, products, provider=provider, profile=profile)
    assert len(provider.calls) == len(profiles)
    for profile in profiles:
        record, meta = parse_task(query, products, provider=provider, profile=profile)
        assert meta["llm"].cached is True
        assert record.segment == (profile or {}).get("segment")
    # Key order does not matter: the same profile is the same request.
    parse_task(query, products, provider=provider, profile={"users": 5, "segment": "gov"})
    assert len(provider.calls) == len(profiles)
    # A profile JSON cannot express is never cached, but still answered.
    unusual = {"segment": "gov", "since": datetime.date(2026, 1, 1)}
    for _ in range(2):
        record, meta = parse_task(query, products, provider=provider, profile=unusual)
        assert record.source == "llm" and record.segment == "gov"
    assert len(provider.calls) == len(profiles) + 2


def test_unseen_query_and_profile_combinations_each_ask_once(products, responses):
    queries = [
        "антивирус для 10 ПК",
        "Антивирус  для 10 пк",  # the same request after normalization
        "антивирус для 12 ПК",
        "антивирус без Kaspersky для 10 ПК",
    ]
    profiles = [
        None,
        {"segment": "smb"},
        {"segment": "gov"},
        {"segment": "gov", "users": 5},
        {"users": 5, "segment": "gov"},  # the same profile
    ]
    order = [(query, profile) for query in queries for profile in profiles]
    random.Random(1494).shuffle(order)
    provider = EchoProvider()
    for query, profile in order + order:
        record, _ = parse_task(query, products, provider=provider, profile=profile)
        assert record.query == query
        assert record.search_queries[0].casefold().split() == query.casefold().split()
        assert record.segment == (profile or {}).get("segment")
    distinct = {
        (" ".join(query.casefold().split()), json.dumps(profile, sort_keys=True))
        for query, profile in order
    }
    assert len(distinct) == 12
    assert len(provider.calls) == len(distinct)


def test_another_provider_never_reuses_an_answer(products, responses):
    first = StubProvider(llm_record(category="антивирус"))
    second = StubProvider(llm_record(category="средство защиты"))  # same name and model
    assert parse_task(ASTRA_QUERY, products, provider=first)[0].category == "антивирус"
    assert parse_task(ASTRA_QUERY, products, provider=second)[0].category == "средство защиты"
    assert (len(first.calls), len(second.calls)) == (1, 1)
    # The same object reconfigured in place is another provider as well.
    second.model = "stub-model-2"
    second.data = llm_record(category="защита рабочих станций")
    assert parse_task(ASTRA_QUERY, products, provider=second)[0].category == (
        "защита рабочих станций"
    )
    assert len(second.calls) == 2
    assert parse_task(ASTRA_QUERY, products, provider=first)[0].category == "антивирус"
    assert len(first.calls) == 1


def test_a_provider_created_after_another_was_freed_gets_its_own_answers(products, responses):
    # Reference counting frees each provider at once, so its address is often reused.
    for index in range(10):
        provider = StubProvider(llm_record(category=f"категория {index}"))
        record, meta = parse_task(ASTRA_QUERY, products, provider=provider)
        assert len(provider.calls) == 1 and meta["llm"].cached is False
        assert record.category == f"категория {index}"
        del provider, meta


def test_a_dead_providers_serial_never_passes_to_an_object_at_its_address(monkeypatch):
    monkeypatch.setattr(parse, "_provider_serials", {})
    stale = StubProvider()
    serial = provider_identity(stale)[1]
    assert provider_identity(stale)[1] == serial
    reference = parse._provider_serials[id(stale)][0]
    del stale
    gc.collect()
    assert reference() is None  # only a weak reference was kept
    newcomer = StubProvider()
    parse._provider_serials[id(newcomer)] = (reference, serial)  # as if it took the address
    assert provider_identity(newcomer)[1] not in {serial, None}


def endpoint_provider(url="https://llm.example.test/v1", model="yandexgpt-lite", key="sk-1"):
    """A real OpenAI-compatible provider whose network call is replaced by a counter."""
    provider = OpenAICompatibleProvider(url, model, key)
    provider.asked = []

    def complete_json(*, system, user, schema, timeout_s=None):
        provider.asked.append(user)
        return LLMResult(llm_record(), model, 300, 40, 25.0, False)

    provider.complete_json = complete_json
    return provider


def test_endpoint_providers_share_answers_by_configuration_without_credentials(
    products, responses
):
    first = endpoint_provider(key="sk-secret-one")
    rebuilt = endpoint_provider(url="https://llm.example.test/v1/", key="sk-secret-two")
    for provider in (first, rebuilt):
        record, meta = parse_task(ASTRA_QUERY, products, provider=provider)
        assert record.source == "llm"
    # Rebuilt from the same endpoint and model settings: one completion, whatever the key.
    assert (len(first.asked), len(rebuilt.asked)) == (1, 0)
    assert meta["llm"].cached is True and meta["llm"].prompt_tokens == 300
    for other in (endpoint_provider(model="gigachat"), endpoint_provider(url="https://b.test/v1")):
        parse_task(ASTRA_QUERY, products, provider=other)
        assert len(other.asked) == 1
    for provider in (first, rebuilt):
        assert "sk-secret" not in repr(provider_identity(provider))
    assert "sk-secret" not in repr(responses._entries)
    assert "sk-secret" not in repr(parse._provider_serials)


def test_replay_and_fake_providers_are_told_apart(products, responses, tmp_path):
    asked = []

    def answer(*, system, user, schema):
        asked.append(user)
        return llm_record()

    fake = FakeProvider(answer)
    for provider in (ReplayProvider(tmp_path, inner=fake), ReplayProvider(tmp_path, inner=fake)):
        assert parse_task(ASTRA_QUERY, products, provider=provider)[0].source == "llm"
    assert len(asked) == 1  # a replay provider rebuilt with the same settings shares
    for provider in (fake, FakeProvider(answer), ReplayProvider(tmp_path / "other", inner=fake)):
        assert parse_task(ASTRA_QUERY, products, provider=provider)[0].source == "llm"
    assert len(asked) == 4
    assert provider_identity(ReplayProvider(tmp_path)) != provider_identity(
        ReplayProvider(tmp_path, inner=fake)
    )


def test_recording_reaches_the_provider_for_every_text_so_replay_finds_it(
    products, responses, tmp_path
):
    asked = []

    def answer(*, system, user, schema):
        asked.append(user)
        return llm_record()

    recording = ReplayProvider(tmp_path, inner=FakeProvider(answer), record=True)
    assert provider_identity(recording) is None
    texts = [ASTRA_QUERY, ASTRA_QUERY.upper()]
    for query in texts * 2:
        assert parse_task(query, products, provider=recording)[0].source == "llm"
    assert len(asked) == 2 and len(responses) == 0  # the second round came from the files
    assert len(list(tmp_path.glob("*.json"))) == 2
    # Offline, each recorded text is found on its own, then shared through the cache.
    for query in reversed(texts):
        clear_response_cache()
        record, meta = parse_task(query, products, provider=ReplayProvider(tmp_path))
        assert record.source == "llm" and meta["llm"].cached is True and meta["error"] is None


class SlottedProvider:
    """A provider without weak references: it cannot be told apart safely, so no caching."""

    __slots__ = ("calls",)
    name = "slotted"
    model = "slotted-model"

    def __init__(self):
        self.calls = 0

    def complete_json(self, *, system, user, schema, timeout_s):
        self.calls += 1
        return LLMResult(llm_record(), self.model, 1, 1, 1.0, False)


class Tally:
    """A per-request delegating wrapper, as an agent loop may build to count completions."""

    def __init__(self, inner, identity):
        self.inner, self.name, self.model = inner, inner.name, inner.model
        self.cache_identity = identity
        self.results = []

    def complete_json(self, **kwargs):
        self.results.append(self.inner.complete_json(**kwargs))
        return self.results[-1]


def test_cache_identity_lets_wrappers_share_and_unknown_identities_never_cache(
    products, responses
):
    slotted = SlottedProvider()
    for _ in range(2):
        assert parse_task(ASTRA_QUERY, products, provider=slotted)[0].source == "llm"
    assert slotted.calls == 2 and len(responses) == 0
    inner = StubProvider(llm_record())
    for _ in range(3):
        wrapper = Tally(inner, provider_identity(inner))
        record, meta = parse_task(ASTRA_QUERY, products, provider=wrapper)
        assert record.source == "llm"
    assert len(inner.calls) == 1 and meta["llm"].cached is True
    parse_task(ASTRA_QUERY, products, provider=inner)  # the wrapped provider itself shares
    assert len(inner.calls) == 1
    for unusable in (["list"], ("object", object()), "not a tuple"):
        for _ in range(2):
            parse_task(ASTRA_QUERY, products, provider=Tally(inner, unusable))
    assert len(inner.calls) == 7


def test_subset_catalogue_never_reuses_the_full_catalogues_answer(products, responses):
    subset = [product for product in products if "Касперск" not in product.vendor]
    assert 0 < len(subset) < len(products)
    provider = StubProvider(llm_record())
    full_record, _ = parse_task(ASTRA_QUERY, products, provider=provider)
    subset_record, meta = parse_task(ASTRA_QUERY, subset, provider=provider)
    assert len(provider.calls) == 2 and meta["llm"].cached is False
    assert provider.calls[1]["system"] != provider.calls[0]["system"]
    assert full_record.vendors_exclude == ["Kaspersky", "Лаборатория Касперского"]
    assert subset_record.vendors_exclude == ["Kaspersky"]
    # Each catalogue keeps its own answer, read against its own vendor names.
    for catalogue, record in [(products, full_record), (subset, subset_record)] * 2:
        hit, meta = parse_task(ASTRA_QUERY, catalogue, provider=provider)
        assert meta["llm"].cached is True and hit == record
    assert len(provider.calls) == 2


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
        lambda ps: ps.pop(),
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
        "removed-product",
    ],
)
def test_in_place_catalogue_edits_never_reuse_an_answer(responses, edit):
    ps = novel_catalogue()
    provider = StubProvider(llm_record(vendors_exclude=[], constraints={"os": None}))
    query = "чем защитить кванты от сбоев"
    for _ in range(2):
        parse_task(query, ps, provider=provider)
    assert len(provider.calls) == 1
    edit(ps)
    record, meta = parse_task(query, ps, provider=provider)
    assert len(provider.calls) == 2 and meta["llm"].cached is False
    assert provider.calls[1]["system"] == system_prompt(ps)
    assert parse_task(query, ps, provider=provider)[1]["llm"].cached is True
    assert len(provider.calls) == 2


def test_hit_after_an_edit_the_prompt_never_sees_equals_a_fresh_answer(responses):
    """Variant parameters never reach the provider; the rules reading them always run again."""
    ps = novel_catalogue()
    ps[0].variants.append(kvazar_variant("Q-1", "Продление"))
    answer = llm_record(vendors_exclude=[], constraints={"os": None})
    query = "Квазар Бэкап Сервер для кванты на 2 года"
    provider = StubProvider(answer)
    parse_task(query, ps, provider=provider)
    ps[0].variants[0].params[0]["value"] = "Полная версия"
    hit, meta = parse_task(query, ps, provider=provider)
    assert len(provider.calls) == 1 and meta["llm"].cached is True
    clear_response_cache()
    cold, cold_meta = parse_task(query, copy.deepcopy(ps), provider=StubProvider(answer))
    assert cold_meta["llm"].cached is False
    assert hit == cold


def test_knowledge_source_is_part_of_the_cached_request(products, responses, tmp_path):
    knowledge = tmp_path / "knowledge"
    shutil.copytree(
        project_path("knowledge"), knowledge, ignore=shutil.ignore_patterns("agent_replay")
    )
    provider = StubProvider(llm_record())
    parse_task(ASTRA_QUERY, products, provider=provider)
    parse_task(ASTRA_QUERY, products, str(knowledge), provider=provider)
    assert len(provider.calls) == 2
    parse_task(ASTRA_QUERY, products, knowledge, provider=provider)  # the same directory
    assert len(provider.calls) == 2
    with (knowledge / "aliases.yaml").open("a", encoding="utf-8") as stream:
        stream.write("\n# edited\n")
    parse_task(ASTRA_QUERY, products, knowledge, provider=provider)
    assert len(provider.calls) == 3


def repair(provider: StubProvider) -> None:
    provider.data, provider.error, provider.answer, provider.delay = llm_record(), None, None, 0


@pytest.mark.parametrize(
    "broken",
    [
        {"error": LLMError("LLM request timed out")},
        {"error": RuntimeError("socket closed")},
        {"data": llm_record(constraints={"devices": "ten"})},
        {"data": llm_record(vendors_include=["Kaspersky"])},  # included and excluded at once
        {"data": {"intent": "task"}},
        {"answer": llm_record()},  # a dict, not an LLMResult
        {"data": llm_record(), "delay": 0.6},  # past the deadline
    ],
    ids=["llm-error", "crash", "bad-value", "clash", "incomplete", "wrong-type", "hung"],
)
def test_failed_or_rejected_answers_are_asked_again(products, responses, broken):
    provider = StubProvider(**broken)
    record, meta = parse_task(ASTRA_QUERY, products, provider=provider, timeout_s=0.1)
    assert record.source == "rules_fallback" and meta["error"]
    assert len(responses) == 0
    repair(provider)
    record, meta = parse_task(ASTRA_QUERY, products, provider=provider, timeout_s=0.1)
    assert len(provider.calls) == 2
    assert record.source == "llm" and meta["llm"].cached is False
    record, meta = parse_task(ASTRA_QUERY, products, provider=provider, timeout_s=0.1)
    assert len(provider.calls) == 2 and meta["llm"].cached is True


def test_a_kept_answer_that_no_longer_merges_is_dropped_and_asked_again(
    products, responses, monkeypatch
):
    provider = StubProvider(llm_record())
    parse_task(ASTRA_QUERY, products, provider=provider)
    real = parse._llm_record
    failures = []

    def failing(*args, **kwargs):
        if failures:
            raise failures.pop()
        return real(*args, **kwargs)

    monkeypatch.setattr(parse, "_llm_record", failing)
    # The kept answer fails; the provider's new answer replaces it.
    failures[:] = [ValueError("record rejected")]
    record, meta = parse_task(ASTRA_QUERY, products, provider=provider)
    assert len(provider.calls) == 2 and record.source == "llm"
    assert meta["llm"].cached is False and meta["error"] is None
    assert CACHE_NOTE not in meta["notes"]
    assert parse_task(ASTRA_QUERY, products, provider=provider)[1]["llm"].cached is True
    # Both fail: the rules answer, and no failing answer is left for the next request.
    failures[:] = [ValueError("record rejected")] * 2
    record, meta = parse_task(ASTRA_QUERY, products, provider=provider)
    assert len(provider.calls) == 3 and record.source == "rules_fallback"
    assert meta["error"] == "invalid LLM record: record rejected"
    assert len(responses) == 0
    record, meta = parse_task(ASTRA_QUERY, products, provider=provider)
    assert len(provider.calls) == 4 and record.source == "llm"


# T-1494 A2: documented bounds and expiry.


def test_documented_limits_are_the_defaults():
    cache = parse._ResponseCache()
    assert (cache.max_entries, cache.max_bytes, cache.max_entry_bytes) == (256, 1 << 20, 16 << 10)
    assert cache.ttl_s == 3600.0
    for phrase in ("one hour", "256", "1 MiB", "16 KiB", "least recently used"):
        assert phrase in parse.__doc__
    assert (parse._responses.max_entries, parse._responses.ttl_s) == (256, 3600.0)


def test_cache_keeps_at_most_its_entry_limit():
    cache = parse._ResponseCache()
    result = LLMResult(llm_record(), "m", 1, 1, 1.0, False)
    for index in range(300):
        cache.put(f"key-{index}", result)
    assert len(cache) == 256
    assert cache.get("key-43") is None and cache.get("key-44") is not None
    assert 0 < cache.bytes <= cache.max_bytes


def test_least_recently_used_answer_is_evicted_first(products, monkeypatch):
    cache = parse._ResponseCache(max_entries=2)
    monkeypatch.setattr(parse, "_responses", cache)
    provider = StubProvider(llm_record())

    def ask(devices):
        return parse_task(f"антивирус для {devices} ПК", products, provider=provider)[1]

    ask(10), ask(20)
    assert ask(10)["llm"].cached is True  # 20 is now the least recently used
    ask(30)
    assert len(cache) == 2 and len(provider.calls) == 3
    assert ask(10)["llm"].cached is True
    assert ask(20)["llm"].cached is False
    assert len(provider.calls) == 4


def test_answers_expire_an_hour_after_the_provider_gave_them(products, monkeypatch):
    now = [1000.0]
    cache = parse._ResponseCache(clock=lambda: now[0])
    monkeypatch.setattr(parse, "_responses", cache)
    provider = StubProvider(llm_record())
    parse_task(ASTRA_QUERY, products, provider=provider)
    now[0] += 3599
    assert parse_task(ASTRA_QUERY, products, provider=provider)[1]["llm"].cached is True
    now[0] += 1  # hits never extend the hour
    assert parse_task(ASTRA_QUERY, products, provider=provider)[1]["llm"].cached is False
    assert len(provider.calls) == 2
    assert parse_task(ASTRA_QUERY, products, provider=provider)[1]["llm"].cached is True
    # Expired answers are also swept when a new one is stored.
    parse_task("антивирус для 10 ПК", products, provider=provider)
    now[0] += 7200
    parse_task("антивирус для 20 ПК", products, provider=provider)
    assert len(cache) == 1


def test_cache_memory_is_bounded(products, monkeypatch):
    cache = parse._ResponseCache(max_bytes=4096)
    monkeypatch.setattr(parse, "_responses", cache)
    provider = StubProvider(llm_record())
    for devices in range(2, 12):
        parse_task(f"антивирус для {devices} ПК", products, provider=provider)
        assert cache.bytes <= 4096
    assert 0 < len(cache) < 10
    # An answer above the per-answer limit is used but never kept.
    small = parse._ResponseCache(max_entry_bytes=600)
    monkeypatch.setattr(parse, "_responses", small)
    for _ in range(2):
        record, meta = parse_task(ASTRA_QUERY, products, provider=provider)
        assert record.source == "llm" and meta["llm"].cached is False
    assert len(small) == 0 and small.bytes == 0


def test_clear_response_cache_forgets_every_answer(products, responses):
    provider = StubProvider(llm_record())
    parse_task(ASTRA_QUERY, products, provider=provider)
    clear_response_cache()
    assert len(responses) == 0 and responses.bytes == 0
    assert parse_task(ASTRA_QUERY, products, provider=provider)[1]["llm"].cached is False
    assert len(provider.calls) == 2


def test_concurrent_requests_share_one_consistent_cache(products, responses):
    provider = StubProvider(llm_record())
    queries = [ASTRA_QUERY, ASTRA_QUERY.upper()] * 6
    with ThreadPoolExecutor(max_workers=6) as pool:
        answers = list(pool.map(lambda q: parse_task(q, products, provider=provider), queries))
    records = {json.dumps({**r.to_dict(), "query": None}, sort_keys=True) for r, _ in answers}
    assert len(records) == 1
    assert all(record.source == "llm" for record, _ in answers)
    assert 1 <= len(provider.calls) <= len(queries) and len(responses) == 1
