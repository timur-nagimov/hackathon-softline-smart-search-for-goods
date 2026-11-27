"""Agent page acceptance through the real application lifespan and HTTP routes.

Optional one-shot Chromium flow: uv run --with playwright python
tests/test_agent_routes.py --browser (uses TestClient, never starts a server).
"""

import json

import httpx
import pytest
from fastapi.testclient import TestClient
from lxml import html

from search import project_path
from search.agent import llm, parse, routes
from search.agent.business import build_report
from search.agent.contracts import TASK_RECORD_JSON_SCHEMA, LLMError, LLMResult
from search.agent.routes import build_agent_router
from search.api import create_app
from search.events import append_event, build_event
from search.feed import parse_feed
from search.rank import search


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setenv("SEARCH_LLM_PROVIDER", "none")
    monkeypatch.delenv("SEARCH_LLM_API_KEY", raising=False)
    monkeypatch.delenv("SEARCH_BUSINESS_EVENTS", raising=False)
    parse.clear_response_cache()

    def forbidden(*args, **kwargs):
        pytest.fail("Agent acceptance must not call the external network")

    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", forbidden)


@pytest.fixture(scope="module")
def products():
    return parse_feed(project_path("tests/fixtures/feed_sample.xml"))


def app_for(products, *, knowledge_dir="knowledge"):
    app = create_app(products=products, knowledge_dir=knowledge_dir)
    # Production wiring is owned by T-1638; mount once here until it lands.
    app.include_router(build_agent_router(knowledge_dir=knowledge_dir))
    return app


@pytest.fixture
def client(products):
    with TestClient(app_for(products)) as client:
        yield client


def test_a1_landing_assets_exclusions_and_trace(client):
    landing = client.get("/agent")
    assert landing.status_code == 200
    assert landing.headers["content-type"].startswith("text/html")
    page = html.fromstring(landing.text)
    assert page.xpath('//textarea[@id="task"]')
    assert page.xpath('//label[@for="profile"]')[0].text == "Синтетический профиль"
    for asset in page.xpath('//script/@src | //link[@rel="stylesheet"]/@href'):
        assert client.get(asset).status_code == 200
    response = client.get("/agent/search", params={"q": "антивирус кроме Kaspersky"})
    assert response.status_code == 200
    result = response.json()
    assert len(result["cards"]) == 4
    assert len({card["product_key"] for card in result["cards"]}) == 4
    by_key = {p.product_key: p for p in client.app.state.products}
    for card in result["cards"]:
        assert "каспер" not in by_key[card["product_key"]].vendor.casefold()
        assert "kaspersky" not in by_key[card["product_key"]].vendor.casefold()
        assert card["selected_sku"] and card["url"] and card["reasons"]
        assert card["role"] in {"exact", "analog", "upsell"}
    trace = result["trace"]
    assert isinstance(trace["fast_path"], bool) and trace["latency_ms"] >= 0
    assert trace["rejected"] and trace["tool_calls"]
    assert result["clarifying_questions"] == []
    for path in ("%2e%2e%2findex.html", "%2e%2e%2f%2e%2e%2fSPEC.md", "missing.js"):
        assert client.get(f"/agent/assets/{path}").status_code == 404


def test_a2_stateless_questions_answers_and_profile_explanations(client):
    body = {"q": "нужна защита для офиса"}
    first = client.post("/agent/clarify", json=body).json()
    assert 0 < len(first["clarifying_questions"]) <= 2
    assert {q["id"] for q in first["clarifying_questions"]} == {"os", "users"}
    body["answers"] = {"os": "Astra Linux", "users": "10"}
    for _ in range(2):
        response = client.post("/agent/clarify", json=body)
        assert response.status_code == 200
        result = response.json()
        assert result["cards"] and result["clarifying_questions"] == []
        assert result["trace"]["understood"]["constraints"]["os"] == "Astra Linux"
        assert result["trace"]["understood"]["constraints"]["users"] == 10
    selected = {}
    for profile in ("gov", "enterprise"):
        result = client.get("/agent/search", params={"q": "офис", "profile": profile}).json()
        selected[profile] = [(c["product_key"], c["selected_sku"]) for c in result["cards"]]
        assert any(profile in note and "профил" in note for note in result["trace"]["notes"])
    assert selected["gov"] != selected["enterprise"]
    assert all(p["synthetic"] for p in client.get("/agent/profiles").json().values())


def test_a3_real_observations_once_and_fresh_app(products):
    with TestClient(app_for(products)) as client:
        assert client.get("/agent/stats").json()["requests"] == 0
        first = client.get("/agent/search", params={"q": "astra linux"}).json()["trace"]
        second = client.post("/agent/clarify", json={"q": "офис"}).json()["trace"]
        for path in ("/agent", "/agent/profiles", "/agent/assets/agent.css", "/agent/stats"):
            assert client.get(path).status_code == 200
        assert client.get("/agent/search", params={"profile": "unknown"}).status_code == 422
        stats = client.get("/agent/stats").json()
        assert stats["requests"] == stats["retained_samples"] == 2
        assert stats["fast_path_share"] == (first["fast_path"] + second["fast_path"]) / 2
        for field in ("cache_hits", "llm_calls", "prompt_tokens", "completion_tokens"):
            assert stats[field] == first[field] + second[field]
        assert stats["cost_rub_total"] == first["cost_rub"] + second["cost_rub"]
        assert stats["latency_p95_ms"] == max(first["latency_ms"], second["latency_ms"])
        assert stats["population"] == "actual_demo_requests"
    with TestClient(app_for(products)) as fresh:
        assert fresh.get("/agent/stats").json()["requests"] == 0


def test_a4_startup_prepares_actual_snapshots_once(products, monkeypatch):
    prepared, providers, built = [], [], []
    original_prepare, original_catalogue = parse.prepare_catalogue, parse._Catalogue

    def prepare(snapshot):
        prepared.append(snapshot)
        original_prepare(snapshot)

    def catalogue(*args, **kwargs):
        built.append(args[0])
        return original_catalogue(*args, **kwargs)

    def provider():
        providers.append(True)
        return None

    monkeypatch.setattr(parse, "prepare_catalogue", prepare)
    monkeypatch.setattr(parse, "_Catalogue", catalogue)
    monkeypatch.setattr(llm, "get_provider", provider)
    subsets = [products[:2], products[-2:]]
    for subset in subsets:
        with TestClient(app_for(subset)) as client:
            snapshot = client.app.state.products
            assert prepared[-1] is snapshot and snapshot == subset and snapshot is not subset
            startup_builds = len(built)
            # An unrecognized query needs catalogue vocabulary even offline.
            assert (
                client.get("/agent/search", params={"q": "нужна неизвестная защита"}).status_code
                == 200
            )
            assert len(built) == startup_builds
            cached = parse._catalogue_cache[0]
            assert cached.projection == parse._projection(snapshot)
            assert parse.system_prompt(snapshot) == cached.system_prompt
    assert len(prepared) == len(providers) == 2


class CachedProvider:
    name = "replay-test"
    model = "offline"

    def __init__(self, *, fail=False):
        self.fail = fail

    def complete_json(self, *, system, user, schema, timeout_s):
        if self.fail:
            raise LLMError("authored offline failure")
        if schema == TASK_RECORD_JSON_SCHEMA:
            data = {
                "intent": "task",
                "kind": "software",
                "category": "антивирус",
                "vendors_include": [],
                "vendors_exclude": [],
                "family": None,
                "edition": None,
                "version": None,
                "segment": None,
                "constraints": {
                    "users": 999,
                    "devices": None,
                    "duration_months": None,
                    "os": None,
                    "license_type": None,
                    "budget_rub": None,
                },
                "search_queries": ["антивирус"],
            }
        else:
            data = {
                "items": [
                    {
                        "product_key": c["product_key"],
                        "relevant": True,
                        "reason": "authored fixture verdict",
                    }
                    for c in json.loads(user)["candidates"]
                ]
            }
        return LLMResult(data, self.model, 100, 20, 1, True)


def test_a4_cached_tokens_cost_and_parser_notes(products, monkeypatch, tmp_path):
    provider = llm.ReplayProvider(tmp_path, inner=CachedProvider())
    monkeypatch.setattr(llm, "get_provider", lambda: provider)
    monkeypatch.setenv("SEARCH_LLM_PRICE_IN_RUB_PER_1K", "0.4")
    monkeypatch.setenv("SEARCH_LLM_PRICE_OUT_RUB_PER_1K", "1.2")
    with TestClient(app_for(products)) as client:
        trace = client.get(
            "/agent/search", params={"q": "нужна защита для 10 пользователей"}
        ).json()["trace"]
        assert trace["prompt_tokens"] > 0 and trace["completion_tokens"] > 0
        assert trace["cache_hits"] > 0 and trace["cost_rub"] == 0
        assert trace["understood"]["constraints"]["users"] == 10
        assert any("999" in note and "10" in note for note in trace["notes"])
        assert any("replay" in note and "Режим" in note for note in trace["notes"])
        assert any(
            "инкрементальная" in note and "не фактический счёт" in note for note in trace["notes"]
        )
    monkeypatch.setattr(llm, "get_provider", lambda: CachedProvider(fail=True))
    with TestClient(app_for(products)) as client:
        trace = client.get("/agent/search", params={"q": "нужна защита для офиса"}).json()["trace"]
        assert trace["understood"]["source"] == "rules_fallback"
        assert any("authored offline failure" in note for note in trace["notes"])


def test_a4_bad_optional_provider_configuration_preserves_offline(products, monkeypatch):
    def broken():
        raise LLMError("secret configured path must not be exposed")

    monkeypatch.setattr(llm, "get_provider", broken)
    with TestClient(app_for(products)) as client:
        response = client.get("/agent/search", params={"q": "anydesk"})
        assert response.status_code == 200 and response.json()["cards"]
        assert "Настройка LLM недоступна" in response.text
        assert "secret configured" not in response.text


def test_a5_business_reports_use_app_catalogue_and_custom_knowledge(
    products, tmp_path, monkeypatch
):
    from shutil import copytree

    knowledge = tmp_path / "knowledge"
    copytree(project_path("knowledge"), knowledge)
    events = tmp_path / "fixture.jsonl"
    for query in ("астра линукс", "несуществующее решение"):
        result = {**search(query, products), "results": [], "relevant_count": 0}
        append_event(events, build_event(query, result, 12, context={"source": "fixture"}))
    monkeypatch.setenv("SEARCH_BUSINESS_EVENTS", str(events))
    calls = []
    original_search = routes.loop.agent_search

    def observed(*args, **kwargs):
        calls.append(kwargs["knowledge_dir"])
        return original_search(*args, **kwargs)

    monkeypatch.setattr(routes.loop, "agent_search", observed)
    # A subset proves reports use the application's catalogue, not a separate feed.
    subset = products[:5]
    with TestClient(app_for(subset, knowledge_dir=knowledge)) as client:
        assert client.get("/agent/search", params={"q": "astra linux"}).status_code == 200
        assert calls == [knowledge]
        report = client.get("/agent/business/report")
        assert report.status_code == 200
        assert report.json() == build_report(
            events, client.app.state.products, knowledge_dir=knowledge
        )
        assert report.json()["source_counts"] == [{"value": "fixture", "count": 2}]
        for key in ("analyst", "content_manager", "product_manager", "ecom"):
            assert report.json()[key]
        page = client.get("/agent/business")
        assert page.status_code == 200
        document = html.fromstring(page.text)
        for key in ("analyst", "content_manager", "product_manager", "ecom"):
            assert (
                json.loads(document.get_element_by_id(key).find("pre").text) == report.json()[key]
            )
        assert html.fromstring(client.get("/agent").text).xpath('//a[@href="/agent/business"]')
        assert client.get("/agent/stats").json()["requests"] == 1
        # Prove custom knowledge is consumed, even though the default remains valid.
        (knowledge / "aliases.yaml").write_text("[broken", encoding="utf-8")
        assert client.get("/agent/business/report").status_code == 503


def test_a5_business_unavailable_without_log(client):
    for path in ("/agent/business", "/agent/business/report"):
        response = client.get(path)
        assert response.status_code == 503
        assert "No events log configured" in response.text
        assert "build_event" in response.text and "fixture" in response.text


def test_a5_exact_numeric_options_and_custom_answers(client):
    first = client.post("/agent/clarify", json={"q": "нужна защита для офиса"}).json()
    users = next(q for q in first["clarifying_questions"] if q["id"] == "users")
    assert "100" in users["options"] and "100+" not in users["options"]
    result = client.post(
        "/agent/clarify", json={"q": "нужна защита для 10 пользователей на Astra Linux"}
    ).json()
    budget = next(q for q in result["clarifying_questions"] if q["id"] == "budget")
    assert budget["options"] == ["50000", "200000", "500000"]
    result = client.post(
        "/agent/clarify",
        json={
            "q": "нужна защита для офиса",
            "profile": "enterprise",
            "answers": {"users": "17", "os": "Astra Linux", "budget": "123456"},
        },
    ).json()
    assert not result["clarifying_questions"]
    assert result["trace"]["understood"]["constraints"]["users"] == 17
    assert result["trace"]["understood"]["constraints"]["budget_rub"] == 123456
    for value in (0, -1, "100+", "1.5"):
        response = client.post("/agent/clarify", json={"q": "защита", "answers": {"users": value}})
        assert response.status_code == 422


def test_input_validation_and_native_navigation(client):
    page = html.fromstring(client.get("/").text)
    (link,) = page.xpath('//nav/a[@href="/agent"]')
    assert client.get(link.get("href")).status_code == 200
    assert client.get("/agent/search", params={"q": "x" * 1001}).status_code == 422
    assert client.post("/agent/clarify", json={"q": "\x00"}).status_code == 422
    assert client.post("/agent/clarify", json={"q": "офис", "extra": True}).status_code == 422
