"""Agent page acceptance through the real application lifespan and HTTP routes.

Optional one-shot Chromium flow: uv run --with playwright python
tests/test_agent_routes.py --browser (uses TestClient, never starts a server).
"""

import json
import subprocess
import sys
from urllib.parse import urlsplit

import httpx
import pytest
from fastapi.testclient import TestClient
from lxml import html

from search import project_path
from search.agent import llm, parse, routes
from search.agent.business import build_report
from search.agent.contracts import TASK_RECORD_JSON_SCHEMA, LLMError, LLMResult
from search.agent.routes import build_agent_router
from search.agent.telemetry import AgentTelemetry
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
    for value in (0, -1, "100+", "1.5", True):
        response = client.post("/agent/clarify", json={"q": "защита", "answers": {"users": value}})
        assert response.status_code == 422


def test_input_validation_and_native_navigation(client):
    page = html.fromstring(client.get("/").text)
    (link,) = page.xpath('//nav/a[@href="/agent"]')
    assert client.get(link.get("href")).status_code == 200
    assert client.get("/agent/search", params={"q": "x" * 1001}).status_code == 422
    assert client.post("/agent/clarify", json={"q": "\x00"}).status_code == 422
    assert client.post("/agent/clarify", json={"q": "офис", "extra": True}).status_code == 422


def test_a3_a4_a5_dom_economics_questions_and_inert_text(client):
    result = client.get("/agent/search", params={"q": "astra linux"}).json()
    result["cards"][0]["title"] = '<img src=x onerror="alert(1)">'
    result["cards"][0]["url"] = "javascript:alert(1)"
    result["trace"].update(
        cost_rub=0.1, latency_ms=-0.0, prompt_tokens=100, completion_tokens=20, cache_hits=1
    )
    stats = AgentTelemetry()
    for _ in range(3):
        stats.observe(result["trace"])
    assert stats.snapshot()["cost_rub_total"] == 0.30000000000000004
    # Cached completions retain tokens with zero incremental cost.
    result["trace"]["cost_rub"] = 0
    result["trace"]["notes"] = ["Режим провайдера: replay / кэш."]
    questions = [
        {"id": "users", "text": "Пользователи", "options": ["10", "100"]},
        {"id": "budget", "text": "Бюджет", "options": ["50000", "200000", "500000"]},
    ]
    payload = {
        "result": result,
        "stats": stats.snapshot(),
        "questions": questions,
        "script": str(project_path("web/agent/agent.js")),
    }
    node_script = r"""
const fs = require('fs'), vm = require('vm'), assert = require('assert/strict');
const data = JSON.parse(fs.readFileSync(0, 'utf8'));
class Element {
  constructor(tag='div') { this.tagName=tag; this.children=[]; this.events={};
    this.dataset={}; this.attributes={}; this.value=''; this.hidden=false; this._text=''; }
  set textContent(value) { this._text=String(value); this.children=[]; }
  get textContent() { return this._text + this.children.map(c=>c.textContent).join(''); }
  set innerHTML(value) { throw Error('Dynamic markup must use textContent'); }
  get childElementCount() { return this.children.length; }
  append(...nodes) { this.children.push(...nodes); }
  replaceChildren(...nodes) { this._text=''; this.children=nodes; }
  setAttribute(k,v) { this.attributes[k]=String(v); }
  addEventListener(k, fn) { this.events[k]=fn; }
  querySelectorAll(tag) { return descendants(this).filter(e=>e.tagName===tag); }
}
const descendants = e => e.children.flatMap(c=>[c,...descendants(c)]);
const ids = {}, get = id => ids[id] ||= new Element();
const modes = [new Element('input'),new Element('input')];
modes[0].value='search'; modes[1].value='task'; let mode=modes[0];
global.document = {getElementById:get, createElement:tag=>new Element(tag),
  querySelector:()=>mode, querySelectorAll:()=>modes};
global.fetch = async url => ({ok:true, json:async()=>
  url.includes('/stats') ? data.stats : url.includes('/profiles') ? {} : data.result});
global.FormData = class { constructor(form) { return [['users','17'],['budget','123456']]; } };
vm.runInThisContext(fs.readFileSync(data.script,'utf8'));
const flush = () => new Promise(resolve=>setImmediate(resolve));
const submit = async () => {
  get('agent-form').events.submit({preventDefault(){}}); await flush();
};
const metric = (id,label) => get(id).children.find(
  c=>c.children[0].textContent===label).children[1].textContent;
(async()=>{
  await flush();
  assert.equal(metric('stats-metrics','Инкрементальная стоимость всего'),'0,30 ₽');
  assert(!get('stats-metrics').textContent.includes('30000000000000004'));
  assert(get('stats-samples').textContent.includes('Недавних наблюдений: 3'));
  get('query').value='astra linux'; await submit();
  assert.equal(get('cards').children.length,4);
  assert(get('cards').textContent.includes('<img src=x onerror="alert(1)">'));
  assert(!descendants(get('cards')).some(e=>e.tagName==='img'));
  assert(!descendants(get('cards')).some(e=>e.href?.startsWith('javascript:')));
  assert.equal(metric('trace-metrics','Задержка'),'0 мс');
  assert.equal(metric('trace-metrics','Инкрементальная стоимость'),'0 ₽');
  assert.equal(metric('trace-metrics','Токены вход / выход'),'100 / 20');
  assert(get('notes').textContent.includes('replay / кэш'));
  data.result.trace.cost_rub=0.000001; await submit();
  assert.notEqual(metric('trace-metrics','Инкрементальная стоимость'),'0 ₽');
  assert(!metric('trace-metrics','Инкрементальная стоимость').includes('000000000000000'));
  data.result.clarifying_questions=data.questions;
  mode=modes[1]; mode.events.change(); get('task').value='защита'; await submit();
  const [users,budget] = get('questions').children;
  const userButtons=users.querySelectorAll('button');
  assert.equal(userButtons[1].textContent,'100');
  const budgetButtons=budget.querySelectorAll('button');
  assert.deepEqual(budgetButtons.map(e=>e.textContent.replaceAll('\u00a0',' ')),
    ['До 50 000 ₽','До 200 000 ₽','До 500 000 ₽']);
  budgetButtons[2].events.click();
  assert.equal(budget.querySelectorAll('input')[0].value,'500000');
  for (const group of [users,budget]) {
    const input=group.querySelectorAll('input')[0];
    assert.equal(input.type,'number'); assert.equal(input.min,'1');
    assert.equal(input.step,'1');
  }
  assert(!get('questions').textContent.includes('100+'));
  console.log('DOM: costs, negative zero, cached tokens, inert text, numeric caps pass');
})().catch(e=>{console.error(e);process.exitCode=1;});
"""
    completed = subprocess.run(
        ["node", "-e", node_script],
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        check=False,
    )
    assert completed.returncode == 0, completed.stdout + completed.stderr


def browser_check():
    """Real HTTP via TestClient, real Chromium DOM, no mocked search responses."""
    from playwright.sync_api import expect, sync_playwright

    products = parse_feed(project_path("tests/fixtures/feed_sample.xml"))
    with TestClient(app_for(products)) as client, sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        try:
            for width in (320, 375, 1280):
                page = browser.new_page(viewport={"width": width, "height": 900})
                failures = []
                page.on("pageerror", lambda error, failures=failures: failures.append(str(error)))

                def serve(route):
                    parsed = urlsplit(route.request.url)
                    response = client.request(
                        route.request.method,
                        parsed.path + ("?" + parsed.query if parsed.query else ""),
                        content=route.request.post_data,
                        headers={"content-type": route.request.headers.get("content-type", "")},
                    )
                    route.fulfill(
                        status=response.status_code,
                        body=response.content,
                        headers={"content-type": response.headers["content-type"]},
                    )

                page.route("**/*", serve)
                page.goto("http://demo.test/")
                with page.expect_navigation() as navigation:
                    page.get_by_role("link", name="Агентский подбор", exact=True).click()
                assert navigation.value.status == 200
                page.locator("#query").fill("антивирус кроме Kaspersky")
                page.get_by_role("button", name="Подобрать решение").click()
                expect(page.locator("#cards .card")).to_have_count(4)
                expect(page.locator("#status")).to_have_text("Подборка готова: 4 семейств.")
                page.locator("#trace summary").click()
                expect(page.locator("#understood")).to_contain_text("vendors_exclude")
                expect(page.locator("#rejections")).to_contain_text("excluded_vendor")
                expect(page.locator("#stats-samples")).to_contain_text("Недавних наблюдений:")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                page.get_by_label("Опишите задачу", exact=True).first.check()
                page.locator("#task").fill("нужна защита для офиса")
                page.get_by_role("button", name="Подобрать решение").click()
                expect(page.locator("#questions .question")).to_have_count(2)
                page.get_by_role("button", name="Astra Linux", exact=True).click()
                page.get_by_role("button", name="10", exact=True).click()
                page.get_by_role("button", name="Показать подборку", exact=True).click()
                expect(page.locator("#questions-panel")).to_be_hidden()
                expect(page.locator("#cards .card").first).to_be_visible()
                expect(page.locator("#understood")).to_contain_text('"users": 10')
                expect(page.locator("#understood")).to_contain_text('"os": "Astra Linux"')
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                assert not failures, failures
                if width == 1280:
                    page.screenshot(
                        path=str(project_path("docs/agent-page/demo-desktop.png")), full_page=True
                    )
                if width == 375:
                    page.screenshot(
                        path=str(project_path("docs/agent-page/demo-mobile.png")), full_page=True
                    )
                print(
                    f"width={width}: native / -> /agent 200; four exclusion cards; "
                    "trace, two questions, Astra/10 answers, no overflow or JS errors"
                )
                page.close()
        finally:
            browser.close()


if __name__ == "__main__" and "--browser" in sys.argv:
    browser_check()
