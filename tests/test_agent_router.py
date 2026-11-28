"""The deterministic simple/complex router in front of the agent loop (T-1696, T-1748)."""

import json
import re
from copy import deepcopy
from pathlib import Path

import pytest

from search.agent import loop
from search.agent import route as route_module
from search.agent.contracts import TASK_RECORD_JSON_SCHEMA, LLMResult
from search.agent.loop import agent_search
from search.agent.parse import clear_response_cache, parse_task
from search.agent.route import COMPLEX, SIGNS, SIMPLE, Route, route
from search.feed import parse_feed

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs/agent-router.md"


def llm_record(intent, search_queries, **fields):
    names = ("users", "devices", "duration_months", "os", "license_type", "budget_rub")
    record = {
        "intent": intent,
        "kind": None,
        "category": None,
        "vendors_include": [],
        "vendors_exclude": [],
        "family": None,
        "edition": None,
        "version": None,
        "constraints": dict.fromkeys(names),
        "segment": None,
        "search_queries": search_queries,
    }
    return {**record, **fields}


ANTIVIRUS = llm_record("category", ["антивирус"], kind="software", category="антивирус")


class CountingProvider:
    """A fixed parse record; every judge candidate is kept. Counts every call."""

    name = "counting"
    model = "counting-model"

    def __init__(self, record=ANTIVIRUS):
        self.record = record
        self.calls = []

    def complete_json(self, *, system, user, schema, timeout_s):
        if schema == TASK_RECORD_JSON_SCHEMA:
            self.calls.append("parse")
            return LLMResult(deepcopy(self.record), self.model, 1000, 100, 5.0, False)
        self.calls.append("judge")
        items = [
            {"product_key": candidate["product_key"], "relevant": True, "reason": "подходит"}
            for candidate in json.loads(user)["candidates"]
        ]
        return LLMResult({"items": items}, self.model, 800, 60, 5.0, False)


@pytest.fixture(scope="module")
def products():
    return parse_feed(ROOT / "tests/fixtures/feed_sample.xml")


@pytest.fixture(autouse=True)
def isolated(monkeypatch):
    clear_response_cache()
    # A loaded runner must not turn a route into a budget cut.
    monkeypatch.setattr(loop, "WALL_BUDGET_S", 60.0)
    yield
    clear_response_cache()


def decide(query, products):
    """The route agent_search takes: the rules' record and pipeline answer, no provider."""
    record, _ = parse_task(query, products)
    response, _, _ = loop._rules_answer(
        query, products, record, index_dir=None, knowledge_dir="knowledge"
    )
    return route(query, response["understanding"], record)


@pytest.mark.parametrize(
    "query, recognised",
    [
        ("антивирус", "категория «antivirus» (синоним)"),
        ("Kaspersky Standard", "товар «Kaspersky Standard»"),
        ("Dr.Web Security Space", "товар «Dr.Web Security Space»"),
        ("каспер", "производитель «Лаборатория Касперского» (сленг)"),
        ("rfcgthcrbq", "производитель «Лаборатория Касперского» (раскладка)"),
        ("vjqjabc cnfylfhnysq 3", "товар «МойОфис Стандартный 3» (раскладка)"),
        ("kasperski", "производитель «Лаборатория Касперского»"),
    ],
)
def test_recognised_queries_without_signs_are_simple(products, query, recognised):
    decision = decide(query, products)
    assert decision.kind == SIMPLE and decision.simple
    assert decision.signs == ()
    assert recognised in decision.recognised
    assert decision.reason == "правила узнали " + ", ".join(decision.recognised)


@pytest.mark.parametrize(
    "query, sign, detail",
    [
        ("антивирус для офиса", "task", "для офиса"),
        ("антивирус кроме Kaspersky", "exclusion", None),
        ("Kaspersky на 5 устройств", "count", None),
        ("Kaspersky Standard на 2 года", "duration", None),
        ("антивирус до 50000 руб", "budget", None),
        ("Kaspersky или Dr.Web", "comparison", "или"),
        ("Microsoft Office 2021 для дома и бизнеса", "absent", None),
        ("Photoshop", "unknown", None),
        ("qwertyzxcv", "unknown", None),
        ("Kaspersky Standard для Mac", "leftover", "mac"),
    ],
)
def test_each_sign_makes_a_query_complex(products, query, sign, detail):
    decision = decide(query, products)
    assert decision.kind == COMPLEX and not decision.simple
    assert sign in decision.signs
    assert SIGNS[sign] in decision.reason
    if detail is not None:
        assert f"{SIGNS[sign]}: «{detail}»" in decision.reason
    if sign not in {"unknown", "absent"}:
        # What the rules recognised is said next to the signs.
        assert decision.recognised and "правила узнали" in decision.reason


def test_a_sign_inside_the_recognised_name_does_not_count(products):
    # «для дома» is task wording, but here it is a word of the recognised product's name.
    decision = decide("Microsoft Office для дома и бизнеса", products)
    assert decision.simple, decision.reason
    assert "товар «Microsoft Office 2024 для дома и бизнеса» (синоним)" in decision.recognised


@pytest.mark.parametrize(
    "query", ["антивирус", "антивирус для офиса", "kasperski", "Kaspersky Standard для Mac"]
)
def test_the_route_is_deterministic(products, query):
    first = decide(query, products)
    assert all(decide(query, products) == first for _ in range(3))
    assert json.loads(json.dumps(first.to_dict(), ensure_ascii=False)) == {
        "kind": first.kind,
        "reason": first.reason,
        "signs": list(first.signs),
        "recognised": list(first.recognised),
    }


def test_the_router_never_calls_a_provider(products, monkeypatch):
    # The router reads the rules only: parse_task runs without a provider, and the
    # provider is asked, on a complex route, only after the route is decided.
    seen = []
    real = route_module.route
    provider = CountingProvider()

    def spy(query, understanding, record):
        seen.append((record.source, list(provider.calls)))
        return real(query, understanding, record)

    monkeypatch.setattr(loop, "route", spy)
    agent_search("антивирус для офиса", products, provider=provider)
    assert seen == [("rules_fallback", [])]
    assert provider.calls and provider.calls[0] == "parse"


def test_a_bare_category_is_simple_with_zero_provider_calls(products):
    provider = CountingProvider()
    result = agent_search("антивирус", products, provider=provider)
    assert provider.calls == []
    trace = result.trace
    assert trace.llm_calls == 0 and trace.fast_path is True
    assert trace.understood.source == "rules"
    assert (trace.prompt_tokens, trace.completion_tokens, trace.cost_rub) == (0, 0, 0.0)
    assert trace.notes.count(Route(SIMPLE, decide("антивирус", products).reason).note()) == 1
    assert (
        "Маршрут: простой запрос — правила узнали категория «antivirus» (синоним); "
        "отвечают правила, LLM не нужна."
    ) in trace.notes
    assert "LLM не подключена: запрос разобран правилами" not in trace.notes
    assert result.cards and all(card.role == "exact" for card in result.cards[:1])


def test_a_category_task_is_complex_and_the_agent_asks_the_llm(products):
    provider = CountingProvider()
    result = agent_search("антивирус для офиса", products, provider=provider)
    assert provider.calls[0] == "parse" and len(provider.calls) <= 2
    trace = result.trace
    assert trace.llm_calls == len(provider.calls) and trace.fast_path is False
    assert trace.understood.source == "llm"
    notes = [note for note in trace.notes if note.startswith("Маршрут:")]
    assert notes == [
        "Маршрут: сложный запрос — формулировка задачи («нужно», «для офиса», «защитить»): "
        "«для офиса»; правила узнали категория «antivirus» (синоним); запрос разбирает агент."
    ]
    assert result.cards


@pytest.mark.parametrize("provider", [None, "counting"])
def test_every_answer_carries_exactly_one_route_note(products, provider):
    for query in ("антивирус", "антивирус для офиса", "qwertyzxcv", "kasperski"):
        clear_response_cache()
        given = CountingProvider() if provider else None
        result = agent_search(query, products, provider=given)
        notes = [note for note in result.trace.notes if note.startswith("Маршрут:")]
        assert notes == [decide(query, products).note()], query
        json.dumps(result.to_dict(), ensure_ascii=False, allow_nan=False)


def test_without_a_provider_complex_routes_still_answer_from_rules(products):
    result = agent_search("антивирус для офиса", products)
    assert result.trace.llm_calls == 0
    assert result.trace.understood.source == "rules_fallback"
    assert any(note.startswith("Маршрут: сложный запрос") for note in result.trace.notes)
    assert result.cards


@pytest.mark.parametrize(
    "argv, message",
    [
        (["--split", "test"], "--final is required"),
        (["--split", "all"], "--final is required"),
        (["--split", "test", "--final", "--details"], "--details is for dev only"),
    ],
)
def test_the_cli_keeps_the_test_splits_frozen(tmp_path, capsys, argv, message):
    with pytest.raises(SystemExit) as stopped:
        route_module.main(["--index", str(tmp_path), *argv])
    assert stopped.value.code == 2
    assert message in capsys.readouterr().err


def doc_rows():
    rows = {}
    for line in DOC.read_text(encoding="utf-8").splitlines():
        match = re.match(
            r"\| (Main|B2B) (dev|test) \| (\d+) \| (\d+) \| (\d+) \| ([\d.]+%|—) \| ([\d.]+%|—) \|",
            line,
        )
        if match:
            rows[(match[1], match[2])] = tuple(int(match[i]) for i in (3, 4, 5)) + (
                match[6],
                match[7],
            )
    return rows


def test_the_doc_reports_dev_next_to_test_and_the_targets_hold():
    rows = doc_rows()
    assert set(rows) == {("Main", "dev"), ("Main", "test"), ("B2B", "dev"), ("B2B", "test")}
    for total, simple, complex_, *_ in rows.values():
        assert simple + complex_ == total
    main_test, b2b_test = rows[("Main", "test")], rows[("B2B", "test")]
    assert main_test[:3] == (169, 159, 10) and main_test[3] == "5.92%"
    assert b2b_test[:3] == (35, 1, 34) and b2b_test[4] == "97.1%"
    # At most 10% of main test goes to the LLM; at least 90% of B2B test to the agent.
    assert main_test[2] / main_test[0] <= 0.10
    assert b2b_test[2] / b2b_test[0] >= 0.90
    for (dataset, _), (total, _, complex_, to_llm, to_agent) in rows.items():
        rate = to_llm if dataset == "Main" else to_agent
        assert float(rate.rstrip("%")) == pytest.approx(100 * complex_ / total, abs=0.05)
    text = DOC.read_text(encoding="utf-8")
    assert "c2afe7be" in text and "--split all --final" in text
