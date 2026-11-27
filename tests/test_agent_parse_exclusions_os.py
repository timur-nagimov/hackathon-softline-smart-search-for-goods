"""Rules-fallback vendor exclusions and OS requirements of the agent parse (T-1658)."""

import json

import httpx
import pytest
from fastapi.testclient import TestClient

from search import project_path
from search.agent import parse
from search.agent.contracts import LLMResult
from search.agent.parse import clear_response_cache, parse_task
from search.api import create_app
from search.feed import parse_feed

REPLAYS = project_path("knowledge/agent_replay/parse_dev/r3")
CATALOGUE_MARKER = "Каталог магазина:"


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setenv("SEARCH_LLM_PROVIDER", "none")
    monkeypatch.delenv("SEARCH_LLM_API_KEY", raising=False)
    clear_response_cache()

    def forbidden(*args, **kwargs):
        pytest.fail("no network")

    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", forbidden)


@pytest.fixture(scope="module")
def products():
    return parse_feed(project_path("tests/fixtures/feed_sample.xml"))


@pytest.mark.parametrize(
    ("query", "vendor"),
    [
        ("антивирус кроме касперского", "Касперск"),
        ("антивирус не касперский", "Касперск"),
        ("антивирус без Касперского", "Касперск"),
        ("антивирус кроме kaspersky", "Касперск"),
        ("антивирус без Dr.Web", "Доктор Веб"),
        ("антивирус исключая доктор веб", "Доктор Веб"),
        ("антивирус за исключением Dr.Web", "Доктор Веб"),
        ("антивирус без доктора веба", "Доктор Веб"),
    ],
)
def test_vendor_exclusion_in_any_script_or_case(products, query, vendor):
    record, meta = parse_task(query, products, provider=None)
    assert any(vendor in name for name in record.vendors_exclude), record.vendors_exclude
    assert not record.vendors_include
    assert meta["llm"] is None
    assert vendor.split()[0].casefold() not in " ".join(record.search_queries).casefold()


def test_exclusion_keeps_os_and_devices(products):
    record, _ = parse_task("антивирус без Dr.Web на 7 устройств для Linux", products)
    assert any("Доктор Веб" in v for v in record.vendors_exclude)
    assert record.constraints.os == "Linux"
    assert record.constraints.devices == 7


@pytest.mark.parametrize(
    "query", ["не знаю какой антивирус", "антивирус на 5 устройств", "без лишних слов нужен офис"]
)
def test_no_brand_excludes_nothing(products, query):
    assert parse_task(query, products)[0].vendors_exclude == []


@pytest.mark.parametrize(
    ("query", "banned"),
    [
        ("антивирус кроме касперского", "каспер"),
        ("антивирус не касперский", "каспер"),
        ("антивирус без Dr.Web на 7 устройств для Linux", "доктор веб"),
    ],
)
def test_agent_search_returns_no_card_of_excluded_vendor(products, query, banned):
    with TestClient(create_app(products=products, knowledge_dir="knowledge")) as client:
        result = client.get("/agent/search", params={"q": query}).json()
        by_key = {p.product_key: p for p in client.app.state.products}
        assert result["cards"]
        for card in result["cards"]:
            assert banned not in by_key[card["product_key"]].vendor.casefold()


def recorded(query):
    for path in REPLAYS.glob("*.json"):
        stored = json.loads(path.read_text(encoding="utf-8"))
        if stored["request"]["user"].endswith(query):
            return stored
    raise AssertionError(query)


class Replay:
    def __init__(self, data):
        self.name = self.model = "replay"
        self.data = data

    def complete_json(self, *, system, user, schema, timeout_s=3.0):
        return LLMResult(
            data=self.data, model="replay", prompt_tokens=1, completion_tokens=1,
            latency_ms=1.0, cached=True,
        )


@pytest.mark.parametrize(
    "query",
    [
        "satra linux special edition",
        "Astra Linux Special Edition 2099 чем заменить",
        "перевести рабочие станции с Windows на российскую ОС",
    ],
)
def test_recorded_answer_gets_no_os_from_product_or_migration_source(
    products, monkeypatch, query
):
    stored = recorded(query)
    prompt = stored["request"]["system"].partition(CATALOGUE_MARKER)[0] + CATALOGUE_MARKER + "\n"
    monkeypatch.setattr(parse, "_SYSTEM_PROMPT", prompt)
    parse._catalogue_cache.clear()
    record, meta = parse_task(query, products, provider=Replay(stored["response"]["data"]))
    assert meta["error"] is None and record.source == "llm"
    assert record.constraints.os is None
    parse._catalogue_cache.clear()


@pytest.mark.parametrize(
    "query",
    [
        "Astra Linux Special Edition 2099 для бизнеса чем заменить",
        "перевести рабочие станции с Windows на российскую ОС для компании",
    ],
)
def test_purpose_clause_next_to_a_product_or_source_is_not_a_platform(
    products, monkeypatch, query
):
    base = query.replace(" для бизнеса", "").replace(" для компании", "")
    stored = recorded(base)
    prompt = stored["request"]["system"].partition(CATALOGUE_MARKER)[0] + CATALOGUE_MARKER + "\n"
    monkeypatch.setattr(parse, "_SYSTEM_PROMPT", prompt)
    parse._catalogue_cache.clear()
    record, meta = parse_task(query, products, provider=Replay(stored["response"]["data"]))
    assert meta["error"] is None and record.source == "llm"
    assert record.constraints.os is None
    parse._catalogue_cache.clear()


@pytest.mark.parametrize(
    "query", ["антивирус без касперского без Dr.Web", "антивирус не касперский не Dr.Web"]
)
def test_adjacent_refusals_exclude_both_vendors(products, query):
    record, _ = parse_task(query, products, provider=None)
    assert any("Касперск" in v for v in record.vendors_exclude)
    assert any("Доктор Веб" in v for v in record.vendors_exclude)
    assert record.search_queries == ["антивирус"]
    with TestClient(create_app(products=products, knowledge_dir="knowledge")) as client:
        result = client.get("/agent/search", params={"q": query}).json()
        by_key = {p.product_key: p for p in client.app.state.products}
        for card in result["cards"]:
            vendor = by_key[card["product_key"]].vendor.casefold()
            assert "каспер" not in vendor and "доктор веб" not in vendor


def test_platform_after_preposition_keeps_os(products):
    answer = {
        "intent": "category", "kind": "software", "category": "антивирус",
        "vendors_include": [], "vendors_exclude": [], "family": None, "edition": None,
        "version": None, "segment": None, "search_queries": ["антивирус"],
        "constraints": {
            "users": None, "devices": None, "duration_months": None, "os": None,
            "license_type": None, "budget_rub": None,
        },
    }
    for query in ("антивирус для astra linux", "антивирус под астру"):
        record, meta = parse_task(query, products, provider=Replay(answer))
        assert meta["error"] is None, meta["error"]
        assert record.constraints.os and "astra" in record.constraints.os.casefold()
