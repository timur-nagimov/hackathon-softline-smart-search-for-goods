"""Deterministic mode: the LLM prompts follow from the answers alone, never from the clock.

A provider slower than the wall budget gets the same prompts in deterministic mode as one
that answers at once. The prompts are compared by the SHA-256 keys that name the replay
files. The default mode keeps its budget. The demo recorder records against such a slow
provider, and the recording replays without network or key. Every answer comes from the
labelled stub below on the committed fixture catalogue: none is a recorded model response.
"""

import hashlib
import json
import time
from copy import deepcopy
from pathlib import Path
from time import perf_counter

import pytest
from test_agent_demo_recording import demo as demo
from test_agent_demo_recording import drop_provider, use_stub
from test_agent_demo_recording import network as network
from test_agent_loop import ASTRA_QUERY, ASTRA_RECORD, JUDGE_USAGE, PARSE_USAGE, llm_record

from search.agent import loop
from search.agent.contracts import TASK_RECORD_JSON_SCHEMA, LLMResult
from search.agent.llm import _canonical
from search.agent.loop import agent_search
from search.agent.parse import clear_response_cache, prepare_catalogue
from search.build import build_index
from search.feed import parse_feed

ROOT = Path(__file__).resolve().parents[1]
FEED = ROOT / "tests/fixtures/feed_sample.xml"
PARSE_PREFIX = "Запрос покупателя: "
WALL_BUDGET_S = loop.WALL_BUDGET_S
# Real waits use a small budget: the provider still sleeps past it on every call.
BUDGET_S, SLEEP_S = 0.1, 0.15
FAST = "Kaspersky Small Office Security"
OFFICE = "Microsoft Office Standard 2019"
EXCLUSION = "антивирус кроме касперского"
RECORDS = {
    # A task: three searches, SKU selection, the ready kit, then the judge.
    ASTRA_QUERY: ASTRA_RECORD,
    # A category: broader rounds until four families.
    "антивирус для офиса": llm_record(
        "category", ["антивирус"], kind="software", category="антивирус"
    ),
    # An excluded vendor: one more search shows what the exclusion removed.
    EXCLUSION: llm_record(
        "category",
        ["антивирус"],
        kind="software",
        category="антивирус",
        vendors_exclude=["Kaspersky", "Лаборатория Касперского"],
    ),
    # An absent product: analogs and broader rounds.
    "Norton 360 Deluxe": llm_record(
        "product", ["Norton 360 Deluxe"], kind="software", category="антивирус", family="Norton 360"
    ),
    "Kaspersky Small Office Security или Dr.Web Desktop Security Suite": llm_record(
        "comparison", [FAST, "Dr.Web Desktop Security Suite"], kind="software"
    ),
    # The judge rejects the named product: a round of analogs without the LLM follows.
    "подбери Microsoft Office Standard для моей фирмы": llm_record(
        "product",
        [OFFICE],
        kind="software",
        category="офисный пакет",
        family="Microsoft Office Standard",
    ),
}


def prompt_key(system, user, schema):
    """The key of one prompt: the name of its response file in a recording."""
    prompt = _canonical({"system": system, "user": user, "schema": schema})
    return hashlib.sha256(prompt.encode("utf-8")).hexdigest()


class Clock:
    """Stands in for the loop's perf_counter: the wall clock plus the provider's waits."""

    def __init__(self):
        self.offset = 0.0

    def __call__(self):
        return perf_counter() + self.offset


class PacedProvider:
    """A labelled stub: each query's parse record, judge verdicts, after a wait per call.

    ``sleep_s`` is spent on the wall clock. ``clock_s`` moves ``clock`` forward instead, so
    the loop sees a provider that slow at no real cost. ``reject`` lists the product keys
    the judge calls irrelevant. Every prompt is kept by its key, before the wait, and every
    call's timeout as it was given.
    """

    name = "paced-stub"
    model = "paced-stub-model"
    # Every prompt reaches the provider: none is answered from the parse cache.
    cache_identity = None

    def __init__(self, *, sleep_s=0.0, clock=None, clock_s=0.0, reject=()):
        self.sleep_s = sleep_s
        self.clock = clock
        self.clock_s = clock_s
        self.reject = set(reject)
        self.prompts = []
        self.timeouts = []

    def complete_json(self, *, system, user, schema, timeout_s):
        self.prompts.append(prompt_key(system, user, schema))
        self.timeouts.append(timeout_s)
        if self.sleep_s:
            time.sleep(self.sleep_s)
        if self.clock is not None:
            self.clock.offset += self.clock_s
        if schema == TASK_RECORD_JSON_SCHEMA:
            record = RECORDS[user.removeprefix(PARSE_PREFIX)]
            return LLMResult(deepcopy(record), self.model, *PARSE_USAGE, 12.0, False)
        items = [
            {
                "product_key": key,
                "relevant": key not in self.reject,
                "reason": "не подходит для задачи" if key in self.reject else "подходит",
            }
            for key in (candidate["product_key"] for candidate in json.loads(user)["candidates"])
        ]
        return LLMResult({"items": items}, self.model, *JUDGE_USAGE, 8.0, False)


@pytest.fixture(scope="module")
def products():
    products = parse_feed(FEED)
    prepare_catalogue(products)
    return products


@pytest.fixture(scope="module")
def rejected(products):
    return {next(p.product_key for p in products if p.name == OFFICE)}


@pytest.fixture(autouse=True)
def isolated(monkeypatch):
    clear_response_cache()
    monkeypatch.delenv("SEARCH_LLM_PRICE_IN_RUB_PER_1K", raising=False)
    monkeypatch.delenv("SEARCH_LLM_PRICE_OUT_RUB_PER_1K", raising=False)
    yield
    clear_response_cache()


def outcome(result):
    """The whole result but its timings: cards, kit, questions, trace and its tool calls."""
    data = result.to_dict()
    data["trace"].pop("latency_ms")
    for call in data["trace"]["tool_calls"]:
        call.pop("latency_ms")
    return data


def budget_notes(result):
    """The notes in which the wall budget skipped a search, round, kit or the judge."""
    cuts = ("Бюджет", "LLM-судья пропущен", "LLM-судья не ответил", "Разбор LLM не использован")
    return [note for note in result.trace.notes if note.startswith(cuts)]


def deterministic_note(result):
    return [note for note in result.trace.notes if note.startswith("Детерминированный режим")]


@pytest.fixture(scope="module")
def instant(products, rejected):
    """A query's prompt keys and outcome in deterministic mode, from a provider without waits."""
    answers = {}

    def answer(query):
        if query not in answers:
            provider = PacedProvider(reject=rejected)
            result = agent_search(query, products, provider=provider, deterministic=True)
            # Parse and the judge.
            assert len(provider.prompts) == 2
            answers[query] = (provider.prompts, outcome(result))
        return deepcopy(answers[query])

    return answer


# A1: the same prompts, however slow the provider


@pytest.mark.parametrize("query", list(RECORDS))
def test_a1_a_provider_sleeping_past_the_budget_gets_the_same_prompts(
    products, rejected, instant, monkeypatch, query
):
    prompts, expected = instant(query)
    monkeypatch.setattr(loop, "WALL_BUDGET_S", BUDGET_S)
    slow = PacedProvider(sleep_s=SLEEP_S, reject=rejected)
    assert SLEEP_S > loop.WALL_BUDGET_S
    result = agent_search(query, products, provider=slow, deterministic=True)
    # Parse and the judge, both waited for although each takes longer than the budget.
    assert slow.prompts == prompts
    assert outcome(result) == expected
    # Neither the budget nor the judge's 3 s limits a call: the provider's own timeout does.
    assert slow.timeouts == [loop.DETERMINISTIC_TIMEOUT_S] * 2
    trace = result.trace
    assert trace.understood.source == "llm" and trace.llm_calls == 2
    assert any(call.tool == "verify" and call.args["judge"] for call in trace.tool_calls)
    assert budget_notes(result) == [] and deterministic_note(result)
    # Latency is still measured: it holds both waits.
    assert trace.latency_ms >= 2 * SLEEP_S * 1000
    assert result.cards


@pytest.mark.parametrize("query", list(RECORDS))
def test_a1_no_decision_reads_the_clock_at_the_real_budget(
    products, rejected, instant, monkeypatch, query
):
    """Each call moves the loop's clock past the whole 4 s budget, without a real wait."""
    prompts, expected = instant(query)
    clock = Clock()
    monkeypatch.setattr(loop, "perf_counter", clock)
    assert loop.WALL_BUDGET_S == WALL_BUDGET_S
    step = WALL_BUDGET_S + 1.0
    slow = PacedProvider(clock=clock, clock_s=step, reject=rejected)
    result = agent_search(query, products, provider=slow, deterministic=True)
    assert slow.prompts == prompts
    assert outcome(result) == expected
    assert budget_notes(result) == []
    assert result.trace.latency_ms >= 2 * step * 1000

    # The default mode keeps its budget: after the slow parse the judge is skipped.
    default = PacedProvider(clock=clock, clock_s=step, reject=rejected)
    cut = agent_search(query, products, provider=default)
    assert default.prompts == prompts[:1]
    assert cut.trace.llm_calls == 1 and cut.trace.understood.source == "llm"
    assert any(note.startswith("LLM-судья пропущен") for note in cut.trace.notes)
    assert not deterministic_note(cut)


def test_a1_the_default_mode_does_not_wait_for_a_slow_parse(products, monkeypatch):
    agent_search(ASTRA_QUERY, products)  # Cold work before the budget is shortened.
    # The parse starts with under 0.7 s left and is abandoned; rules answer.
    monkeypatch.setattr(loop, "WALL_BUDGET_S", 1.0)
    slow = PacedProvider(sleep_s=5.0)
    result = agent_search(ASTRA_QUERY, products, provider=slow)
    trace = result.trace
    # The parse got only what was left of the budget, and was not waited for beyond it.
    assert len(slow.prompts) == 1 and slow.timeouts[0] < loop.WALL_BUDGET_S
    assert trace.understood.source == "rules_fallback" and trace.llm_calls == 0
    assert any(note.startswith("Разбор LLM не использован") for note in trace.notes)
    assert result.cards and not deterministic_note(result)


def test_a1_the_fast_path_stays_free_of_llm_calls(products):
    provider = PacedProvider(sleep_s=SLEEP_S)
    result = agent_search(FAST, products, provider=provider, deterministic=True)
    assert result.trace.fast_path is True and provider.prompts == []
    assert result.trace.llm_calls == 0 and result.cards[0].title == FAST
    assert outcome(result) == outcome(agent_search(FAST, products, deterministic=True))


@pytest.mark.parametrize("value", [None, 1, "yes"])
def test_a1_deterministic_must_be_a_bool(products, value):
    with pytest.raises(ValueError, match="deterministic"):
        agent_search(FAST, products, deterministic=value)


# A2: record against a slow provider, replay offline


def test_a2_a_slow_recording_replays_offline_with_the_recorded_cards(
    demo, network, products, rejected, tmp_path, monkeypatch, capsys
):
    index = tmp_path / "index"
    build_index(FEED, index)
    # The exclusion query, the slowest on this catalogue, is left to the A1 tests.
    queries = [FAST, *(query for query in RECORDS if query != EXCLUSION)]
    listed = tmp_path / "queries.txt"
    listed.write_text("\n".join(queries) + "\n", encoding="utf-8")
    out = tmp_path / "recording"
    args = ["--index", str(index), "--queries", str(listed), "--out-dir", str(out)]
    seen = []

    def observe(query, *args, **kwargs):
        result = loop.agent_search(query, *args, **kwargs)
        seen.append((kwargs.get("deterministic"), result.to_dict()))
        return result

    monkeypatch.setattr(demo, "agent_search", observe)
    monkeypatch.setattr(loop, "WALL_BUDGET_S", BUDGET_S)
    slow = PacedProvider(sleep_s=SLEEP_S, reject=rejected)
    use_stub(monkeypatch, slow)
    assert demo.main(["--mode", "record", *args]) == 0
    captured = capsys.readouterr()
    assert captured.err == ""
    assert all(deterministic is True for deterministic, _ in seen)
    recording = json.loads((out / "manifest.json").read_bytes())
    assert recording["complete"] and recording["model"] == slow.model
    rows = recording["queries"]
    assert [row["query"] for row in rows] == queries
    assert all(row["usable"] and row["issue"] is None for row in rows)
    assert [row["path"] for row in rows] == ["rules_fast_path"] + ["llm"] * (len(queries) - 1)
    printed = [json.loads(line) for line in captured.out.splitlines()]
    for row, line in zip(rows, printed, strict=True):
        first = row["recording_passes"][0]
        assert line["latency_ms"] == round(first["latency_ms"])
        if row["path"] == "llm":
            # Parse and judge were live in the first pass, each slower than the budget;
            # the stored pass asked the same from disk.
            assert [p["live_calls"] for p in row["recording_passes"]] == [2, 0]
            assert first["latency_ms"] >= 2 * SLEEP_S * 1000
            trace = row["result"]["trace"]
            assert trace["llm_calls"] == trace["cache_hits"] == 2
    # The live prompts are exactly the prompts the stored passes ask.
    assert [key for row in rows for key in row["request_keys"]] == slow.prompts
    assert set(slow.timeouts) == {loop.DETERMINISTIC_TIMEOUT_S}

    # Replay at the product's budget, with no key and no network: every response is found.
    drop_provider(monkeypatch)
    monkeypatch.setattr(loop, "WALL_BUDGET_S", WALL_BUDGET_S)
    seen.clear()
    assert demo.main(["--mode", "replay", *args]) == 0
    captured = capsys.readouterr()
    assert captured.err == ""
    assert all(deterministic is True for deterministic, _ in seen)
    replayed = [result for _, result in seen]
    assert [result["query"] for result in replayed] == queries
    assert [result["cards"] for result in replayed] == [row["result"]["cards"] for row in rows]
    assert [demo.buyer_outcome(result) for result in replayed] == [
        demo.buyer_outcome(row["result"]) for row in rows
    ]
    printed = [json.loads(line) for line in captured.out.splitlines()]
    assert [line["cards"] for line in printed] == [
        [list(card) for card in demo.selections(row["result"])[0]] for row in rows
    ]
    assert all(line["live_calls"] == 0 for line in printed)
    # The provider was not asked again.
    assert len(slow.prompts) == sum(len(row["request_keys"]) for row in rows)
    assert not network
