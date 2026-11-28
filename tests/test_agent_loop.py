"""agent_search on the committed fixture catalogue, without a provider or with stub providers."""

import gc
import json
import threading
from copy import deepcopy
from pathlib import Path
from time import perf_counter, thread_time

import pytest

from search.agent import loop
from search.agent import tools as tools_module
from search.agent.contracts import TASK_RECORD_JSON_SCHEMA, LLMResult, TaskRecord, ToolCall
from search.agent.loop import agent_search
from search.agent.parse import clear_response_cache, prepare_catalogue
from search.agent.tools import CatalogTools, vendor_matches
from search.agent.verify import _family
from search.build import build_index
from search.feed import normalize_vendor, parse_feed
from search.normalize import normalize

ROOT = Path(__file__).resolve().parents[1]
ASTRA_QUERY = "рабочее место на Astra на 10 пользователей"
PRICE_IN, PRICE_OUT = 0.4, 1.2
PARSE_USAGE, JUDGE_USAGE = (1200, 150), (900, 80)


def constraints(**values):
    names = ("users", "devices", "duration_months", "os", "license_type", "budget_rub")
    return {**dict.fromkeys(names), **values}


def llm_record(intent, search_queries, **fields):
    record = {
        "intent": intent,
        "kind": None,
        "category": None,
        "vendors_include": [],
        "vendors_exclude": [],
        "family": None,
        "edition": None,
        "version": None,
        "constraints": constraints(),
        "segment": None,
        "search_queries": search_queries,
    }
    return {**record, **fields}


ASTRA_RECORD = llm_record(
    "task",
    ["Astra Linux", "офисный пакет для Astra Linux", "антивирус для Astra Linux"],
    kind="software",
    category="операционная система",
    constraints=constraints(users=10, os="Astra Linux"),
)


class StubProvider:
    """A fixed task record for the parse schema, verdicts for the judge schema.

    ``reject`` lists product keys the judge calls irrelevant; every other candidate is
    retained. ``delay`` names the calls that wait (up to ``delay_s``) until ``release``.
    """

    name = "stub"
    model = "stub-model"

    def __init__(self, record, *, reject=(), cached=False, delay_s=0.0, delay=()):
        self.record = record
        self.reject = set(reject)
        self.cached = cached
        self.delay_s = delay_s
        self.delay = set(delay)
        self.release = threading.Event()
        self.calls = []

    def complete_json(self, *, system, user, schema, timeout_s):
        kind = "parse" if schema == TASK_RECORD_JSON_SCHEMA else "judge"
        self.calls.append((kind, timeout_s))
        if kind in self.delay:
            self.release.wait(self.delay_s)
        if kind == "parse":
            return LLMResult(deepcopy(self.record), self.model, *PARSE_USAGE, 12.0, self.cached)
        items = [
            {
                "product_key": candidate["product_key"],
                "relevant": candidate["product_key"] not in self.reject,
                "reason": "не подходит для задачи"
                if candidate["product_key"] in self.reject
                else "подходит",
            }
            for candidate in json.loads(user)["candidates"]
        ]
        return LLMResult({"items": items}, self.model, *JUDGE_USAGE, 8.0, self.cached)


@pytest.fixture(scope="module")
def products():
    return parse_feed(ROOT / "tests/fixtures/feed_sample.xml")


@pytest.fixture(scope="module")
def catalog(products):
    return {p.product_key: p for p in products}


FAST_TITLES = (
    "Kaspersky Small Office Security",
    "Astra Linux Special Edition",
    "Microsoft Office Standard 2019",
    "Dr.Web Desktop Security Suite",
    "Adobe InCopy",
)


@pytest.fixture(scope="module")
def warm(products):
    """Cold work outside any timed query: catalogue snapshot, caches and each first call."""
    prepare_catalogue(products)
    for title in FAST_TITLES:
        agent_search(title, products)
    agent_search(ASTRA_QUERY, products)


@pytest.fixture(autouse=True)
def isolated(monkeypatch):
    clear_response_cache()
    monkeypatch.delenv("SEARCH_LLM_PRICE_IN_RUB_PER_1K", raising=False)
    monkeypatch.delenv("SEARCH_LLM_PRICE_OUT_RUB_PER_1K", raising=False)
    yield
    clear_response_cache()


@pytest.fixture
def prices(monkeypatch):
    monkeypatch.setenv("SEARCH_LLM_PRICE_IN_RUB_PER_1K", str(PRICE_IN))
    monkeypatch.setenv("SEARCH_LLM_PRICE_OUT_RUB_PER_1K", str(PRICE_OUT))


def as_json(result):
    return json.loads(json.dumps(result.to_dict(), ensure_ascii=False, allow_nan=False))


def calls(result, tool):
    return [call for call in result.trace.tool_calls if call.tool == tool]


def budget_cut(result):
    """The loop's own notes that the wall budget skipped a round, search, kit or the judge."""
    cuts = (
        f"Бюджет {loop.WALL_BUDGET_S:g} с исчерпан",
        "LLM-судья пропущен",
        "LLM-судья не ответил",
    )
    return any(note.startswith(cuts) for note in result.trace.notes)


@pytest.fixture
def roomy(monkeypatch):
    """A wall budget that no loaded runner spends, for tests of what the judge decides.

    Their outcome must not depend on the machine's load: on a contended runner the
    catalogue work before the judge can outlast the 4 s budget, and the loop then rightly
    skips the judge. The 4 s budget itself is tested at its own value (A2 and the budget
    tests below).
    """
    monkeypatch.setattr(loop, "WALL_BUDGET_S", 60.0)


def cost(*usages):
    return sum(prompt * PRICE_IN + completion * PRICE_OUT for prompt, completion in usages) / 1000


def assert_real_skus(result, catalog):
    for card in result.cards:
        assert card.selected_sku in {v.sku for v in catalog[card.product_key].variants}


def assert_distinct_families(result, catalog):
    families = {
        _family(
            {"title": card.title, "sku": card.selected_sku},
            normalize(normalize_vendor(catalog[card.product_key].vendor)),
        )
        for card in result.cards
    }
    assert len(families) == len({card.product_key for card in result.cards}) == len(result.cards)
    assert sum(card.role == "exact" for card in result.cards) <= 2


# A1: no provider


def assert_fast_path(result, catalog, title):
    trace = result.trace
    assert trace.fast_path is True and trace.understood.source == "rules"
    exact = [card for card in result.cards if card.role == "exact"]
    assert exact and exact[0].title == title and exact[0].selected_sku
    assert_real_skus(result, catalog)
    first = calls(result, "select_sku")[0]
    assert first.args["product_key"] == exact[0].product_key
    assert (trace.llm_calls, trace.prompt_tokens, trace.completion_tokens) == (0, 0, 0)
    assert (trace.cost_rub, trace.cache_hits) == (0.0, 0)
    assert not any(call.args["judge"] for call in calls(result, "verify"))
    assert trace.rounds == 1 and result.bundle == [] and result.clarifying_questions == []
    as_json(result)


def assert_warm_fast_path(products, catalog, title, provider):
    # Measure only this thread's CPU work in the warm call, excluding scheduler waits
    # and other threads. Keep wall-clock trace/tool timings as failure diagnostics.
    timings = []
    for _ in range(3):
        gc.collect()
        started = thread_time()
        result = agent_search(title, products, provider=provider)
        cpu_ms = (thread_time() - started) * 1000
        assert_fast_path(result, catalog, title)
        timings.append(
            (
                cpu_ms,
                round(result.trace.latency_ms),
                [(c.tool, round(c.latency_ms)) for c in result.trace.tool_calls],
            )
        )
        if cpu_ms < 1000:
            break
    assert min(cpu_ms for cpu_ms, _, _ in timings) < 1000, f"warm-call CPU ms: {timings}"


@pytest.mark.parametrize("title", FAST_TITLES)
def test_a1_exact_title_takes_fast_path_without_any_llm_call(products, catalog, warm, title):
    provider = StubProvider(ASTRA_RECORD)
    for given in (None, provider):
        assert_warm_fast_path(products, catalog, title, given)
    # The rules fast path asks neither the parser's nor the judge's LLM.
    assert provider.calls == []


@pytest.mark.parametrize("delay", ["cpu", "wait"])
def test_fast_path_cpu_gate_distinguishes_work_from_waiting(
    products, catalog, warm, monkeypatch, delay
):
    product_path = loop._product
    attempts = []

    def delayed_product(*args, **kwargs):
        product_path(*args, **kwargs)
        attempts.append(delay)
        if delay == "cpu":
            started = thread_time()
            while thread_time() - started < 1.2:
                pass
        else:
            threading.Event().wait(1.2)

    monkeypatch.setattr(loop, "_product", delayed_product)
    if delay == "cpu":
        with pytest.raises(AssertionError, match="warm-call CPU ms"):
            assert_warm_fast_path(products, catalog, "Astra Linux Special Edition", None)
        assert attempts == ["cpu"] * 3
    else:
        assert_warm_fast_path(products, catalog, "Astra Linux Special Edition", None)
        assert attempts == ["wait"]


def test_a_named_product_costs_one_catalogue_ranking(products, catalog, warm, monkeypatch):
    # A vendor filter on a product query made search_catalog re-rank the catalogue
    # with a doubling limit until it filled with that vendor's unrelated products.
    rankings = []
    search = tools_module.search

    def counted(query, ranked, *args, **kwargs):
        if len(ranked) == len(catalog):
            rankings.append(query)
        return search(query, ranked, *args, **kwargs)

    monkeypatch.setattr(tools_module, "search", counted)
    for title in ("Adobe InCopy", "Dr.Web Desktop Security Suite"):
        rankings.clear()
        result = agent_search(title, products)
        assert_fast_path(result, catalog, title)
        assert rankings == [title]
        assert calls(result, "search_catalog")[0].args["filters"] == {}
        # The requested vendor still binds the exact card, through the verifier.
        assert result.trace.understood.vendors_include
        exact = next(card for card in result.cards if card.role == "exact")
        assert any(
            vendor_matches(catalog[exact.product_key].vendor, vendor)
            for vendor in result.trace.understood.vendors_include
        )


@pytest.mark.parametrize(
    "query", ["антивирус кроме Kaspersky", "антивирус не Kaspersky", "антивирусы, кроме Kaspersky"]
)
def test_a1_excluded_vendor_is_never_a_card_and_its_rejections_are_traced(products, catalog, query):
    result = agent_search(query, products)
    trace = result.trace
    assert trace.understood.source == "rules_fallback" and trace.understood.vendors_exclude
    assert len(result.cards) == 4
    assert not any(vendor_matches(catalog[c.product_key].vendor, "Kaspersky") for c in result.cards)
    # Nor a product built on the excluded brand's engine, whoever sells it.
    assert not any("kaspersky" in card.title.casefold() for card in result.cards)
    rejections = [r for r in trace.rejected if r.reason_code == "excluded_vendor"]
    excluded = {r.product_key for r in rejections}
    assert excluded
    for rejection in rejections:
        product = catalog[rejection.product_key]
        if vendor_matches(product.vendor, "Kaspersky"):
            assert rejection.reason == "Производитель исключён условиями запроса."
        else:
            assert "powered by Kaspersky" in product.name
            assert rejection.reason.startswith("Бренд базового продукта или движка исключён")
    # Every Kaspersky product an unfiltered search shows was rejected, not silently hidden.
    unfiltered = CatalogTools(products).search_catalog(
        trace.understood.search_queries[0], None, loop._SEARCH_LIMIT
    )
    shown = {c["product_key"] for c in unfiltered if vendor_matches(c["vendor"], "Kaspersky")}
    assert shown and shown <= excluded
    searches = calls(result, "search_catalog")
    assert searches[0].args["filters"]["vendors_exclude"] == trace.understood.vendors_exclude
    assert any(not (call.args["filters"] or {}).get("vendors_exclude") for call in searches)
    assert any(note.startswith("Исключены производители:") for note in trace.notes)
    assert_distinct_families(result, catalog)
    as_json(result)


@pytest.mark.parametrize("query", ["qzxvplm123", "zzqx vvbn 9876", "!!!"])
def test_a1_gibberish_is_an_honest_empty_result(products, query):
    result = agent_search(query, products)
    trace = result.trace
    assert trace.understood.intent == "nonsense"
    assert result.cards == [] and result.bundle == [] and result.clarifying_questions == []
    assert trace.rounds == 0 and trace.tool_calls == [] and trace.rejected == []
    assert any("карточки не подставлены" in note for note in trace.notes)
    assert any(note.startswith("Уточните запрос") for note in trace.notes)
    assert trace.llm_calls == 0
    as_json(result)


# A2: stub provider


def test_a2_astra_task_gets_verified_cards_kit_and_priced_trace(products, catalog, warm, prices):
    # At the real 4 s budget. A loaded runner can spend it before the judge (the loop notes
    # that); only such a cut is retried, at most 3 tries. Every check runs on the last.
    for _ in range(3):
        clear_response_cache()
        gc.collect()
        provider = StubProvider(ASTRA_RECORD)
        result = agent_search(ASTRA_QUERY, products, provider=provider)
        if not budget_cut(result):
            break
    trace = result.trace
    understood = trace.understood
    assert (understood.source, understood.intent) == ("llm", "task")
    assert (understood.constraints.users, understood.constraints.os) == (10, "Astra Linux")
    assert 1 <= len(result.cards) <= 4
    assert_distinct_families(result, catalog)
    assert_real_skus(result, catalog)
    assert any(card.title == "Astra Linux Special Edition" for card in result.cards)
    assert result.bundle
    for item in result.bundle:
        product = catalog[item["product_key"]]
        assert item["selected_sku"] in {v.sku for v in product.variants}
        assert item["why_together"] and item["source"].startswith("https://")
    assert 1 <= trace.rounds <= 3
    assert trace.tool_calls and all(isinstance(call, ToolCall) for call in trace.tool_calls)
    tools = {call.tool for call in trace.tool_calls}
    assert {"search_catalog", "select_sku", "verify", "build_bundle"} <= tools
    searched = [call.args["query"] for call in calls(result, "search_catalog")]
    assert searched[:3] == ASTRA_RECORD["search_queries"]
    assert calls(result, "select_sku")[0].args["constraints"] == {"users": 10, "os": "Astra Linux"}
    # One parse and one judge batch; the judge kept every candidate and still counts.
    assert [kind for kind, _ in provider.calls] == ["parse", "judge"]
    assert [call.args["judge"] for call in calls(result, "verify")][-1] is True
    assert trace.llm_calls == 2 and trace.cache_hits == 0
    assert trace.prompt_tokens == PARSE_USAGE[0] + JUDGE_USAGE[0]
    assert trace.completion_tokens == PARSE_USAGE[1] + JUDGE_USAGE[1]
    assert trace.cost_rub == pytest.approx(cost(PARSE_USAGE, JUDGE_USAGE))
    assert len(result.clarifying_questions) <= 2
    data = as_json(result)
    assert data["trace"]["cost_rub"] == pytest.approx(cost(PARSE_USAGE, JUDGE_USAGE))
    assert data["trace"]["understood"]["intent"] == "task"
    assert len(data["cards"]) == len(result.cards)


@pytest.mark.parametrize("slow", [("parse", "judge"), ("judge",)])
def test_a2_provider_sleeping_past_the_budget_still_returns_in_time(products, warm, slow):
    # The loop's own measured latency carries the 4.5 s bound; the wall clock around the
    # call only gets scheduler slack on a loaded runner. What depends on the time left
    # is retried, at most 3 tries: the bound, the kit (after a parse that used its full
    # 3 s, under 1 s remains) and whether the judge was started before it ran out.
    # Every other check holds on each try.
    tries = []
    for _ in range(3):
        provider = StubProvider(ASTRA_RECORD, delay_s=30, delay=slow)
        clear_response_cache()
        gc.collect()  # Earlier tests' garbage is not this request's latency.
        try:
            started = perf_counter()
            result = agent_search(ASTRA_QUERY, products, provider=provider)
            elapsed = perf_counter() - started
        finally:
            provider.release.set()
        trace = result.trace
        kinds = [kind for kind, _ in provider.calls]
        assert all(timeout <= loop.PARSE_TIMEOUT_S for _, timeout in provider.calls)
        assert budget_cut(result)
        if "parse" in slow:
            assert trace.understood.source == "rules_fallback"
            assert trace.llm_calls == 0 and trace.cost_rub == 0.0
            assert any(note.startswith("Разбор LLM не использован") for note in trace.notes)
            # Less than JUDGE_MIN_S is left after it: the judge is never started.
            assert kinds == ["parse"]
        else:
            assert trace.understood.source == "llm"
            assert trace.llm_calls == 1 and trace.prompt_tokens == PARSE_USAGE[0]
            # The judge got at most what was left of the wall budget, never a fresh 3 s.
            assert all(timeout < loop.WALL_BUDGET_S - 0.25 for _, timeout in provider.calls[1:])
        judge_timed_out = kinds == ["parse", "judge"] and any(
            note.startswith("LLM-судья не ответил") for note in trace.notes
        )
        as_json(result)
        in_time = trace.latency_ms <= 4500 and elapsed <= 6.0
        tries.append((round(trace.latency_ms), round(elapsed, 2), len(result.bundle), trace.notes))
        if in_time and result.cards and result.bundle and ("parse" in slow or judge_timed_out):
            break
    else:
        pytest.fail(f"no try within the budget with cards, kit and judge: {tries}")


# Stub-judge economics and verification


def test_stub_judge_rejections_and_tokens_are_traced(products, roomy, prices):
    baseline = agent_search(ASTRA_QUERY, products, provider=StubProvider(ASTRA_RECORD))
    target = baseline.cards[-1].product_key
    clear_response_cache()
    provider = StubProvider(ASTRA_RECORD, reject={target})
    result = agent_search(ASTRA_QUERY, products, provider=provider)
    assert target not in {card.product_key for card in result.cards}
    rejection = next(r for r in result.trace.rejected if r.product_key == target)
    assert rejection.reason_code == "irrelevant"
    assert rejection.reason == "Не соответствует задаче: не подходит для задачи"
    assert [kind for kind, _ in provider.calls] == ["parse", "judge"]
    assert sum(call.args["judge"] for call in calls(result, "verify")) == 1
    assert result.trace.llm_calls == 2
    assert result.trace.cost_rub == pytest.approx(cost(PARSE_USAGE, JUDGE_USAGE))
    assert any(note.startswith("LLM-судья ответил на один пакет") for note in result.trace.notes)


def test_judge_is_skipped_rather_than_started_without_budget(products, monkeypatch):
    monkeypatch.setattr(loop, "JUDGE_MIN_S", loop.WALL_BUDGET_S)
    provider = StubProvider(ASTRA_RECORD)
    result = agent_search(ASTRA_QUERY, products, provider=provider)
    assert [kind for kind, _ in provider.calls] == ["parse"]
    assert not any(call.args["judge"] for call in calls(result, "verify"))
    assert result.trace.llm_calls == 1
    assert any(note.startswith("LLM-судья пропущен") for note in result.trace.notes)
    assert result.cards
    # What the A2 tests' retry reads as a budget cut.
    assert budget_cut(result)


def test_cached_answers_are_counted_once_and_cost_nothing(products, roomy, prices):
    provider = StubProvider(ASTRA_RECORD)
    first = agent_search(ASTRA_QUERY, products, provider=provider)
    second = agent_search(ASTRA_QUERY, products, provider=provider)
    # The wrapper forwards the provider's cache identity: the second parse is a cache hit.
    assert [kind for kind, _ in provider.calls] == ["parse", "judge", "judge"]
    assert first.trace.cache_hits == 0
    assert second.trace.llm_calls == 2 and second.trace.cache_hits == 1
    assert second.trace.prompt_tokens == PARSE_USAGE[0] + JUDGE_USAGE[0]
    assert second.trace.cost_rub == pytest.approx(cost(JUDGE_USAGE))
    assert any("кэша" in note for note in second.trace.notes)
    assert [c.product_key for c in second.cards] == [c.product_key for c in first.cards]
    clear_response_cache()
    replayed = agent_search(ASTRA_QUERY, products, provider=StubProvider(ASTRA_RECORD, cached=True))
    assert replayed.trace.llm_calls == replayed.trace.cache_hits == 2
    assert replayed.trace.prompt_tokens == PARSE_USAGE[0] + JUDGE_USAGE[0]
    assert replayed.trace.cost_rub == 0.0


def test_a_provider_that_opts_out_of_the_cache_is_asked_every_time(products, roomy):
    # E.g. a recording replay provider: every request text must reach it.
    provider = StubProvider(ASTRA_RECORD)
    provider.cache_identity = None
    first = agent_search(ASTRA_QUERY, products, provider=provider)
    second = agent_search(ASTRA_QUERY, products, provider=provider)
    assert [kind for kind, _ in provider.calls] == ["parse", "judge", "parse", "judge"]
    assert first.trace.cache_hits == second.trace.cache_hits == 0
    assert not any("кэша" in note for note in second.trace.notes)


def test_invalid_prices_leave_cost_unpriced_with_a_note(products, roomy, monkeypatch):
    monkeypatch.setenv("SEARCH_LLM_PRICE_IN_RUB_PER_1K", "-1")
    result = agent_search(ASTRA_QUERY, products, provider=StubProvider(ASTRA_RECORD))
    assert result.trace.cost_rub == 0.0 and result.trace.llm_calls == 2
    assert any(note.startswith("Цены SEARCH_LLM_PRICE_*") for note in result.trace.notes)


def test_time_before_the_provider_call_shrinks_its_timeout(products, monkeypatch):
    # E.g. a cold catalogue snapshot: nobody called prepare_catalogue at startup.
    parse_task = loop.parse_task

    def cold_parse(*args, **kwargs):
        threading.Event().wait(1.0)
        return parse_task(*args, **kwargs)

    monkeypatch.setattr(loop, "parse_task", cold_parse)
    provider = StubProvider(ASTRA_RECORD)
    result = agent_search(ASTRA_QUERY, products, provider=provider)
    assert provider.calls[0][0] == "parse"
    assert provider.calls[0][1] <= loop.WALL_BUDGET_S - 1.0 - loop._ROUND_MIN_S
    assert result.trace.understood.source == "llm"


def test_searches_after_the_first_stop_when_the_budget_is_spent(products, monkeypatch):
    understood = TaskRecord.from_dict(
        {**ASTRA_RECORD, "query": ASTRA_QUERY, "source": "llm", "confidence": 0.8}
    )
    meta = {"fast_path": False, "llm": None, "error": None, "latency_ms": 0.0, "notes": []}
    monkeypatch.setattr(loop, "parse_task", lambda *a, **k: (deepcopy(understood), deepcopy(meta)))
    monkeypatch.setattr(loop, "WALL_BUDGET_S", 0.0)
    result = agent_search(ASTRA_QUERY, products)
    searched = [call.args["query"] for call in calls(result, "search_catalog")]
    assert searched == ASTRA_RECORD["search_queries"][:1]
    skipped = ", ".join(f"«{q}»" for q in ASTRA_RECORD["search_queries"][1:])
    assert f"Бюджет 0 с исчерпан: запросы {skipped} пропущены." in result.trace.notes
    assert result.trace.rounds == 1 and calls(result, "select_sku") == []
    as_json(result)


def test_wall_budget_stops_new_rounds_and_llm_calls(products, monkeypatch):
    monkeypatch.setattr(loop, "WALL_BUDGET_S", 0.0)
    provider = StubProvider(ASTRA_RECORD)
    result = agent_search(ASTRA_QUERY, products, provider=provider)
    # No call starts without budget; the rules still answer the first round.
    assert provider.calls == []
    assert result.trace.understood.source == "rules_fallback"
    assert result.trace.rounds == 1 and calls(result, "search_catalog")
    assert calls(result, "build_bundle") == [] and result.bundle == []
    assert any(note.startswith("Бюджет 0 с исчерпан") for note in result.trace.notes)
    assert result.trace.llm_calls == 0
    assert budget_cut(result)
    as_json(result)


# Strategy by intent


@pytest.mark.parametrize("max_rounds", [1, 2, 3])
def test_rounds_broaden_but_never_exceed_max_rounds(products, catalog, max_rounds):
    result = agent_search("Microsoft Office Standard 2016", products, max_rounds=max_rounds)
    assert result.trace.rounds == max_rounds
    queries = [call.args["query"] for call in calls(result, "search_catalog")]
    assert len(queries) == len(set(queries))
    if max_rounds > 1:
        assert any(note.startswith("Раунд 2:") for note in result.trace.notes)
    assert_distinct_families(result, catalog)


@pytest.mark.parametrize("max_rounds", [0, -1, True, 1.5])
def test_invalid_max_rounds_raise(products, max_rounds):
    with pytest.raises(ValueError, match="max_rounds"):
        agent_search("антивирус", products, max_rounds=max_rounds)


def test_rejected_exact_product_turns_to_analogs_at_once(products, catalog):
    result = agent_search("Microsoft Office Standard 2019 версии 2016", products)
    trace = result.trace
    assert trace.understood.version == "2016" and trace.rounds == 1
    wanted = next(p.product_key for p in products if p.name == "Microsoft Office Standard 2019")
    assert any(r.product_key == wanted and r.reason_code == "wrong_version" for r in trace.rejected)
    assert [call.args["product_key"] for call in calls(result, "find_analogs")] == [wanted]
    assert result.cards and all(card.role == "analog" for card in result.cards)
    for card in result.cards:
        assert any(reason.startswith("Отличие от запрошенного:") for reason in card.reasons)
        assert card.checks.get("version") != "conflict"
    # The requested version belongs to the product asked for, not to its alternatives.
    for call in calls(result, "select_sku"):
        if call.args["product_key"] != wanted:
            assert not {"year", "version", "edition"} & call.args["constraints"].keys()
    assert any("сразу показаны аналоги" in note for note in trace.notes)
    assert_real_skus(result, catalog)


def test_absent_product_broadens_to_honest_alternatives(products, roomy):
    record = llm_record(
        "product", ["Norton 360 Deluxe"], kind="software", category="антивирус", family="Norton 360"
    )
    result = agent_search("Norton 360 Deluxe", products, provider=StubProvider(record))
    trace = result.trace
    assert any("«Norton 360» в каталоге не найден" in note for note in trace.notes)
    assert trace.rounds >= 2
    assert result.cards and all(card.role != "exact" for card in result.cards)
    assert not any("Norton" in card.title for card in result.cards)
    # Each stand-in says it is another product and keeps how the tool found it.
    tools = CatalogTools(products)
    for card in result.cards:
        assert (
            f"Отличие от запрошенного: это «{card.title}», другой товар каталога, а не "
            "«Norton 360»; эквивалентность не подтверждена — сравните функции, платформу и "
            "условия лицензии."
        ) in card.reasons
        found = next(reason for reason in card.reasons if reason.startswith("Найден по запросу"))
        query = found.split("«", 1)[1].split("»", 1)[0]
        tool = next(c for c in tools.search_catalog(query) if c["product_key"] == card.product_key)
        assert found == f"Найден по запросу «{query}». {tool['reason']}"


def test_judge_rejecting_the_product_turns_to_analogs_without_another_llm_call(
    products, roomy
):
    record = llm_record(
        "product",
        ["Microsoft Office Standard 2019"],
        kind="software",
        category="офисный пакет",
        family="Microsoft Office Standard",
    )
    wanted = next(p.product_key for p in products if p.name == "Microsoft Office Standard 2019")
    analogs = {c["product_key"] for c in CatalogTools(products).find_analogs(wanted)}
    provider = StubProvider(record, reject={wanted})
    query = "подбери Microsoft Office Standard для моей фирмы"
    result = agent_search(query, products, provider=provider)
    trace = result.trace
    # Parse and one judge batch only: the recovery round asks no LLM.
    assert [kind for kind, _ in provider.calls] == ["parse", "judge"]
    tools = [(call.tool, call.args.get("judge")) for call in trace.tool_calls]
    judged = tools.index(("verify", True))
    assert ("find_analogs", None) in tools[judged:] and ("verify", False) in tools[judged:]
    assert [c.args["product_key"] for c in calls(result, "find_analogs")] == [wanted]
    assert trace.rounds == 2
    assert result.cards and {card.product_key for card in result.cards} <= analogs
    assert all(card.role == "analog" for card in result.cards)
    for card in result.cards:
        assert any(reason.startswith("Отличие от запрошенного:") for reason in card.reasons)
    veto = next(r for r in trace.rejected if r.product_key == wanted)
    assert veto.reason_code == "irrelevant" and veto.reason.startswith("Не соответствует задаче")
    assert any(
        note.startswith("LLM-судья отклонил «Microsoft Office Standard 2019»")
        for note in trace.notes
    )
    assert any("без нового вызова LLM" in note for note in trace.notes)
    assert trace.llm_calls == 2
    # Without a round left, nothing unjudged is added and the trace says why.
    clear_response_cache()
    limited = agent_search(
        query, products, provider=StubProvider(record, reject={wanted}), max_rounds=1
    )
    assert limited.cards == [] and limited.trace.rounds == 1
    assert calls(limited, "find_analogs") == []
    assert any(note.startswith("Лимит 1 раунд") for note in limited.trace.notes)


def test_judge_rejections_stand_in_every_later_verification(products, roomy):
    name = "Kaspersky Small Office Security"
    record = llm_record("product", [name], kind="software", category="антивирус", family=name)
    wanted = next(p.product_key for p in products if p.name == name)
    tools = CatalogTools(products)
    # No catalogue analog: recovery broadens, and the broader search finds it again.
    assert tools.find_analogs(wanted) == []
    assert tools.search_catalog("антивирус", None, loop._SEARCH_LIMIT)[0]["product_key"] == wanted
    provider = StubProvider(record, reject={wanted})
    result = agent_search(f"{name} для офиса", products, provider=provider)
    trace = result.trace
    assert [kind for kind, _ in provider.calls] == ["parse", "judge"]
    judged = next(
        i for i, c in enumerate(trace.tool_calls) if c.tool == "verify" and c.args["judge"]
    )
    after = trace.tool_calls[judged + 1 :]
    assert any(c.tool == "search_catalog" and c.args["query"] == "антивирус" for c in after)
    assert result.cards and wanted not in {card.product_key for card in result.cards}
    assert [r.product_key for r in trace.rejected].count(wanted) == 1
    for card in result.cards:
        assert any(f"а не «{name}»" in reason for reason in card.reasons)


@pytest.mark.parametrize(
    "query, record",
    [
        (ASTRA_QUERY, ASTRA_RECORD),
        (
            "антивирус для офиса",
            llm_record("category", ["антивирус"], kind="software", category="антивирус"),
        ),
        (
            "Norton 360 Deluxe",
            llm_record("product", ["Norton 360 Deluxe"], category="антивирус", family="Norton 360"),
        ),
        (
            "Kaspersky Small Office Security или Dr.Web Desktop Security Suite",
            llm_record(
                "comparison", ["Kaspersky Small Office Security", "Dr.Web Desktop Security Suite"]
            ),
        ),
    ],
)
def test_a_request_makes_at_most_two_llm_calls(products, query, record):
    reject_all = StubProvider(record)
    reject_all.reject = {p.product_key for p in products}
    for provider in (StubProvider(record), reject_all):
        clear_response_cache()
        result = agent_search(query, products, provider=provider)
        assert [kind for kind, _ in provider.calls] in (["parse"], ["parse", "judge"])
        assert result.trace.llm_calls == len(provider.calls)
        assert sum(call.args["judge"] for call in calls(result, "verify")) <= 1
        if provider is reject_all:
            # Nothing the judge rejected is shown afterwards.
            assert not {c.product_key for c in result.cards} & {
                r.product_key for r in result.trace.rejected if r.reason_code == "irrelevant"
            }


def test_year_maps_to_version_for_sku_selection(products):
    result = agent_search("Microsoft Office 2019", products)
    assert result.trace.understood.version == "2019"
    first = calls(result, "select_sku")[0]
    assert first.args["constraints"] == {"year": "2019"}
    card = result.cards[0]
    assert card.role == "exact" and card.checks == {"version": "match"}


def test_selected_sku_requirements_are_all_stated_constraints_edition_and_version(products):
    stated = constraints(
        users=10, devices=10, duration_months=12, os="Windows", license_type="new", budget_rub=50000
    )
    record = llm_record(
        "product",
        ["Kaspersky Small Office Security"],
        kind="software",
        family="Kaspersky Small Office Security",
        edition="Standard",
        version="21",
        constraints=stated,
    )
    query = "Kaspersky Small Office Security Standard 21 на 10 пользователей и 10 ПК на год"
    result = agent_search(query, products, provider=StubProvider(record))
    understood = result.trace.understood
    expected = {k: v for k, v in understood.constraints.to_dict().items() if v is not None}
    expected.update(edition=understood.edition, version=understood.version)
    assert expected == {**stated, "edition": "Standard", "version": "21"}
    first = calls(result, "select_sku")[0]
    assert first.args == {"product_key": "group:3761", "constraints": expected}


def test_comparison_shows_the_exact_card_of_each_compared_product(products, catalog):
    names = ["Kaspersky Small Office Security", "Dr.Web Desktop Security Suite"]
    record = llm_record("comparison", names, kind="software")
    result = agent_search(" или ".join(names), products, provider=StubProvider(record))
    assert {card.title: card.role for card in result.cards} == dict.fromkeys(names, "exact")
    assert [call.args["query"] for call in calls(result, "search_catalog")] == names
    assert result.bundle == [] and result.clarifying_questions == []
    assert_real_skus(result, catalog)


def test_alternate_vendor_labels_count_as_one_identity(products, catalog):
    record = llm_record(
        "category",
        ["антивирус"],
        kind="software",
        category="антивирус",
        vendors_exclude=["Kaspersky", "Лаборатория Касперского"],
    )
    result = agent_search("антивирус кроме касперского", products, provider=StubProvider(record))
    note = next(n for n in result.trace.notes if n.startswith("Исключены производители:"))
    assert note == "Исключены производители: Kaspersky; их товары отклоняет проверка."
    assert not any(vendor_matches(catalog[c.product_key].vendor, "Kaspersky") for c in result.cards)
    assert any(r.reason_code == "excluded_vendor" for r in result.trace.rejected)


def test_kit_components_become_cards_only_through_the_verifier(products, catalog):
    result = agent_search(ASTRA_QUERY, products)
    trace = result.trace
    kit = {item["product_key"]: item for item in result.bundle}
    assert {"основа", "удалённый доступ"} <= {item["role"] for item in result.bundle}
    tools = [call.tool for call in trace.tool_calls]
    bundled = tools.index("build_bundle")
    assert "verify" in tools[bundled:]
    from_kit = [
        card
        for card in result.cards
        if any(reason.startswith("Из готового комплекта:") for reason in card.reasons)
    ]
    assert from_kit
    inspected = {call.args["product_key"] for call in calls(result, "get_product")}
    for card in from_kit:
        assert card.product_key in kit and card.product_key in inspected
        assert card.role == "upsell" and card.selected_sku == kit[card.product_key]["selected_sku"]
    assert_distinct_families(result, catalog)
    # An excluded vendor is removed from the kit and from every card.
    record = deepcopy(ASTRA_RECORD)
    record["vendors_exclude"] = ["RuDesktop"]
    excluded = agent_search(ASTRA_QUERY, products, provider=StubProvider(record))
    for key in [c.product_key for c in excluded.cards] + [
        i["product_key"] for i in excluded.bundle
    ]:
        assert not vendor_matches(catalog[key].vendor, "RuDesktop")


# Clarification, profiles and parser integration


def test_questions_come_once_and_answers_apply_before_the_profile(products):
    asked = agent_search("антивирус", products, profile="gov")
    assert 1 <= len(asked.clarifying_questions) <= 2
    assert {q["id"] for q in asked.clarifying_questions} <= {"os", "users", "devices", "budget"}
    assert asked.cards  # Best effort alongside the questions.
    answered = agent_search(
        "антивирус", products, profile="smb", answers={"os": "Astra Linux", "users": "25"}
    )
    assert answered.clarifying_questions == []
    understood = answered.trace.understood
    assert (understood.constraints.os, understood.constraints.users) == ("Astra Linux", 25)
    # The answer beats the smb default; the profile's own provenance survives.
    assert "constraints.users" not in understood.profile_defaults
    assert understood.profile_defaults["segment"]["synthetic"] is True
    assert any(note.startswith("Применены ответы") for note in answered.trace.notes)
    first = calls(answered, "select_sku")[0]
    assert first.args["constraints"] == {"users": 25, "os": "Astra Linux"}
    assert agent_search("антивирус", products, answers={}).clarifying_questions == []
    with pytest.raises(ValueError):
        agent_search("антивирус", products, answers={"users": "many"})


def test_product_queries_ask_no_questions(products):
    assert agent_search("Kaspersky Small Office Security", products).clarifying_questions == []


def test_profiles_change_results_with_labelled_synthetic_assumptions(products, catalog):
    plain = agent_search("антивирус", products)
    smb = agent_search("антивирус", products, profile="smb")
    enterprise = agent_search("антивирус", products, profile="enterprise")
    assert plain.trace.understood.constraints.users is None
    assert smb.profile == "smb" and smb.trace.understood.segment == "smb"
    assert smb.trace.understood.constraints.users == 10
    assert enterprise.trace.understood.constraints.users == 250
    assert any(
        note.startswith("Синтетическое допущение профиля smb: constraints.users = 10.")
        for note in smb.trace.notes
    )
    keys = [[c.product_key for c in r.cards] for r in (plain, smb, enterprise)]
    assert len({tuple(k) for k in keys}) == 3
    for name, result in (("smb", smb), ("enterprise", enterprise)):
        explained = [c for c in result.cards if any("Синтетическ" in r for r in c.reasons)]
        assert explained
        # The candidate's profile reason, which AgentCard has no field for, is in the trace.
        for card in explained:
            assert any(
                note.startswith(f"Синтетический профиль {name} учтён для «{card.title}»: ")
                for note in result.trace.notes
            )
        # Profile order never skips SKU selection: every shown SKU was checked.
        selected = {call.args["product_key"] for call in calls(result, "select_sku")}
        assert {card.product_key for card in result.cards} <= selected
        assert_distinct_families(result, catalog)
        assert_real_skus(result, catalog)


def test_stated_segment_wins_over_the_ui_profile_and_is_explained(products, roomy):
    record = llm_record(
        "category", ["антивирус"], kind="software", category="антивирус", segment="enterprise"
    )
    query = "антивирус для крупной компании"
    chosen = agent_search(query, products, provider=StubProvider(record), profile="smb")
    clear_response_cache()
    same = agent_search(query, products, provider=StubProvider(record), profile="enterprise")
    understood = chosen.trace.understood
    assert chosen.profile == "smb" and understood.segment == "enterprise"
    assert understood.constraints.users == 250
    assert any(
        note.startswith("Сегмент в запросе — enterprise, выбран профиль smb")
        for note in chosen.trace.notes
    )
    assert [c.product_key for c in chosen.cards] == [c.product_key for c in same.cards]


def test_unknown_profile_raises(products):
    with pytest.raises(ValueError, match="unknown synthetic profile"):
        agent_search("антивирус", products, profile="startup")


def test_parser_notes_and_fallback_reasons_reach_the_trace(products, roomy):
    overridden = deepcopy(ASTRA_RECORD)
    overridden["constraints"]["users"] = 5
    result = agent_search(ASTRA_QUERY, products, provider=StubProvider(overridden))
    assert "users: в запросе 10, LLM предложила 5" in result.trace.notes
    assert result.trace.understood.constraints.users == 10
    clear_response_cache()
    invalid = {**ASTRA_RECORD, "intent": "shopping"}
    provider = StubProvider(invalid)
    result = agent_search(ASTRA_QUERY, products, provider=provider)
    assert result.trace.understood.source == "rules_fallback"
    assert any(
        n.startswith("Разбор LLM не использован: invalid LLM record") for n in result.trace.notes
    )
    # A rejected answer was still a paid completion.
    assert result.trace.llm_calls == 2 and result.trace.prompt_tokens == sum(
        (PARSE_USAGE[0], JUDGE_USAGE[0])
    )
    assert result.cards


def test_no_provider_notes_rules_and_never_judges(products):
    result = agent_search("антивирус", products)
    assert "LLM не подключена: запрос разобран правилами" in result.trace.notes
    assert not any(call.args["judge"] for call in calls(result, "verify"))
    assert result.trace.llm_calls == 0


def test_result_shape_and_inputs_stay_unchanged(products):
    before = [p.to_dict() for p in products]
    result = agent_search(ASTRA_QUERY, iter(products), profile="smb")
    assert [p.to_dict() for p in products] == before
    data = as_json(result)
    assert set(data) == {"query", "profile", "cards", "bundle", "clarifying_questions", "trace"}
    assert data["query"] == ASTRA_QUERY and data["profile"] == "smb"
    assert {"llm_calls", "prompt_tokens", "completion_tokens", "cost_rub", "cache_hits"} <= set(
        data["trace"]
    )
    assert data["trace"]["latency_ms"] > 0


def test_index_dir_reaches_the_catalogue_tools(products, tmp_path):
    index = tmp_path / "index"
    build_index(ROOT / "tests/fixtures/feed_sample.xml", index)
    plain = agent_search("антивирус кроме Kaspersky", products)
    indexed = agent_search("антивирус кроме Kaspersky", products, index_dir=index)
    assert [c.product_key for c in indexed.cards] == [c.product_key for c in plain.cards]
    assert indexed.trace.rejected == plain.trace.rejected


def test_empty_catalogue_answers_honestly(products):
    result = agent_search("антивирус", [])
    assert result.cards == [] and result.bundle == []
    assert any(note.startswith("Подходящих товаров не найдено") for note in result.trace.notes)
    as_json(result)


def test_kit_component_supersedes_its_own_search_padding(products, roomy):
    # This search shows Astra Linux SE only as padding (relevant False); the kit names it
    # as the workplace base, and that evidence, not the padding, reaches the verifier.
    query = "офисный пакет для Astra Linux"
    astra = next(p.product_key for p in products if p.name == "Astra Linux Special Edition")
    padding = CatalogTools(products).search_catalog(query, None, loop._SEARCH_LIMIT)
    assert any(c["product_key"] == astra and c["relevant"] is False for c in padding)
    record = {**deepcopy(ASTRA_RECORD), "search_queries": [query]}
    result = agent_search(ASTRA_QUERY, products, provider=StubProvider(record))
    base = next(item for item in result.bundle if item["product_key"] == astra)
    card = next(card for card in result.cards if card.product_key == astra)
    assert card.role == "upsell" and card.selected_sku == base["selected_sku"]
    assert any(reason.startswith("Из готового комплекта:") for reason in card.reasons)
    assert not any(r.product_key == astra for r in result.trace.rejected)
    # A broader later round fills free slots only: the round-1 kit cards keep theirs.
    assert result.trace.rounds >= 2
    kit_cards = [
        c.product_key
        for c in result.cards
        if c.product_key in {i["product_key"] for i in result.bundle}
    ]
    assert len(kit_cards) == len(result.bundle)
    assert [c.product_key for c in result.cards][: len(kit_cards)] == kit_cards
