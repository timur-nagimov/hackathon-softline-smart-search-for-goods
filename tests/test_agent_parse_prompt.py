"""The LLM parse prompt on the B2B dev split, replayed offline from committed recordings (T-1545).

Only dev IDs of the frozen ``data/eval/agent_b2b`` split are parsed, plus this module's own
check queries; test rows are read only to check that none of them reached the prompt or a
recording. Each prompt revision was recorded live once with this module's command line
(docs/agent-parse-prompt.md). The tests replay every revision through ``parse_task`` with the
instructions it was recorded with, without a key, sockets or a provider configuration.
"""

import argparse
import contextlib
import csv
import hashlib
import json
import math
import os
import re
import shutil
import socket
import sys
from dataclasses import replace
from pathlib import Path

import httpx
import pytest

from search import project_path
from search.agent import parse
from search.agent.contracts import TASK_RECORD_JSON_SCHEMA, LLMError, LLMResult, TaskRecord
from search.agent.llm import ReplayProvider, cost_rub, get_provider
from search.agent.parse import clear_response_cache, parse_task
from search.feed import parse_feed
from search.models import Product

DATA = project_path("data/eval/agent_b2b")
REPLAYS = project_path("knowledge/agent_replay/parse_dev")
DOC = project_path("docs/agent-parse-prompt.md")
FIXTURE = project_path("tests/fixtures/feed_sample.xml")
# The prompt's instructions end here; the catalogue vocabulary rendered from knowledge/ and
# the products follows, so a knowledge edit elsewhere does not make the recordings stale.
CATALOGUE_MARKER = "Каталог магазина:"
USER_PREFIX = "Запрос покупателя: "
# Historical prices for the committed YandexGPT revisions only, not new recordings.
HISTORICAL_PRICES = (0.8, 0.8, 0.8)
# The recording deadline: long enough that every answer of a revision is kept once.
RECORD_TIMEOUT_S = 20.0
# Recorded revisions, oldest first, with the SHA-256 of the instructions each was recorded
# with: the main prompt before tuning (c9e0537), then each tuning revision. The last one is
# the prompt parse.py sends; r2 was withdrawn because one of its examples is part of a
# frozen test query (docs/agent-parse-prompt.md).
REVISIONS = {
    "baseline": "2e6c762bdbcf3dd867c83f0efde3c6cd618f2f0dbe84a2f1cf4c001a93d925df",
    "r1": "bf67de350b5d1753c09bcefdb8c3c1b4b65e4d6873285137599989edb18c1b5f",
    "r2": "1a982ed16460fd0416abcdfe1d3ff9fee0c3b55ca48389feb27defa7ec0b37ad",
    "r3": "ac57354a60beea2e7d70046a87aba3fce1aa51951833ca101803a129d416b4da",
}
FINAL = "r3"
FIELDS = ("vendors_exclude", "users", "devices", "duration_months", "license_type", "os")
# Label platform -> what the parsed os must name; a Linux label admits any Linux distribution.
PLATFORMS = {"Astra Linux": r"astra|астр", "Linux": r"linux|линукс", "macOS": r"mac"}
# What a credential or an authentication header would look like in a recording.
CREDENTIALS = (
    re.compile(r"authorization|bearer|api[-_ ]?key|x-folder-id|iam[-_ ]?token", re.IGNORECASE),
    re.compile(r"\bAQVN[\w-]{10,}"),  # Yandex Cloud API key
    re.compile(r"\bt1\.[\w.-]{20,}"),  # Yandex Cloud IAM token
    re.compile(r"gpt://(?!<folder-id>/)"),  # a model URI naming the operator's cloud folder
)

CONTRACT_QUERY = "антивирус кроме касперского на 10 компов под астру"
# Own checks outside the frozen set: query -> expected intent and labelled fields.
OWN_QUERIES = {
    CONTRACT_QUERY: {
        "intent": "category",
        "vendors_exclude": ["kaspersky|каспер"],
        "devices": 10,
        "os": ["Astra Linux"],
    },
    "ывапролджэ йцукен": {"intent": "nonsense"},
    "ноутбук для бухгалтера до 70 тысяч рублей": {"intent": "category"},
    "Kaspersky Endpoint Security или Dr.Web Enterprise Security Suite что лучше": {
        "intent": "comparison"
    },
    "нужно организовать удалённую работу для 15 сотрудников": {"intent": "task", "users": 15},
    "Kaspersky Endpoint Security для бизнеса Стандартный на 50 узлов продление на 2 года": {
        "intent": "product",
        "devices": 50,
        "duration_months": 24,
        "license_type": "renewal",
    },
    "сервер для 1С на 30 пользователей": {"intent": "category", "users": 30},
    "антивирус для macOS на 5 устройств": {"intent": "category", "devices": 5, "os": ["macOS"]},
    "Континент АП 2099 чем заменить": {"intent": "product", "vendors_exclude": []},
    "Windows 11 Pro или Astra Linux для бухгалтерии": {"intent": "comparison"},
    "рецепт пирога с вишней": {"intent": "nonsense"},
    "организовать защищённую почту для 40 сотрудников": {"intent": "task", "users": 40},
}


def read_rows() -> tuple[list[dict], dict]:
    with (DATA / "queries.csv").open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    return rows, json.loads((DATA / "manifest.json").read_text(encoding="utf-8"))


def split_rows(name: str) -> list[dict]:
    rows, manifest = read_rows()
    ids = set(manifest["splits"][name])
    return [row for row in rows if row["id"] in ids]


def gold_intent(row: dict) -> str:
    """The parse intent of a frozen label: the set's own intents mapped onto INTENTS.

    Comparison rows are labelled with the category being compared; every other row keeps
    its label, with both catalogue categories becoming ``category``.
    """
    if row["category"] == "comparison":
        return "comparison"
    if row["intent"] in {"software_category", "hardware_category"}:
        return "category"
    return row["intent"]


def gold(row: dict) -> dict:
    rules = json.loads(row["unsuitable_rules"])
    return {
        "intent": gold_intent(row),
        "vendors_exclude": rules["excluded_vendor_patterns"],
        "users": rules["users"],
        "devices": rules["devices"],
        "duration_months": rules["duration_months"],
        "license_type": rules["license_type"],
        "os": rules["required_platform"],
    }


def field_ok(name: str, expected, record: TaskRecord) -> bool:
    """Whether a record field agrees with its label; an unlabelled field must stay empty."""
    if name == "vendors_exclude":
        if not expected:
            return not record.vendors_exclude
        return all(
            any(re.search(p, v, re.IGNORECASE) for v in record.vendors_exclude)
            and not any(re.search(p, v, re.IGNORECASE) for v in record.vendors_include)
            for p in expected
        )
    if name == "os":
        found = record.constraints.os
        if not expected:
            return found is None
        return found is not None and all(
            re.search(PLATFORMS[platform], found, re.IGNORECASE) for platform in expected
        )
    return getattr(record.constraints, name) == expected


def instructions(system: str) -> str:
    return system.partition(CATALOGUE_MARKER)[0]


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def recorded_prices(value):
    """Validate the optional recording metadata without admitting arbitrary fields."""
    if not isinstance(value, dict) or set(value) != {"input", "output", "cached"}:
        raise ValueError("Invalid recorded token tariff shape")
    if any(isinstance(v, bool) or not isinstance(v, (int, float))
           or not math.isfinite(v) or v < 0 for v in value.values()):
        raise ValueError("Invalid recorded token tariff value")
    return value["input"], value["output"], value["cached"]


class Recordings:
    """The recorded answers of one prompt revision, by user text.

    All recordings of a revision carry the same instructions. The catalogue vocabulary after
    CATALOGUE_MARKER may differ from today's, so a knowledge edit elsewhere does not make
    them stale; an answer is replayed only for exactly its instructions and schema.
    """

    name = "recordings"
    model = "recordings"

    def __init__(self, directory: Path):
        self.directory = directory
        self.by_user: dict[str, dict] = {}
        for path in sorted(directory.glob("*.json")):
            stored = json.loads(path.read_text(encoding="utf-8"))
            self.by_user[stored["request"]["user"]] = stored
        revisions = {instructions(stored["request"]["system"]) for stored in self.by_user.values()}
        if len(revisions) != 1:
            raise ValueError(f"{directory} holds {len(revisions)} prompt revisions, not one")
        [self.instructions] = revisions
        self.sha256 = sha256(self.instructions)

    @property
    def prompt(self) -> str:
        """The revision's ``parse._SYSTEM_PROMPT``."""
        return f"{self.instructions}{CATALOGUE_MARKER}\n"

    def complete_json(self, *, system, user, schema, timeout_s=3.0) -> LLMResult:
        stored = self.by_user.get(user)
        if stored is None:
            raise LLMError("No recorded LLM response for this request")
        if instructions(system) != self.instructions or stored["request"]["schema"] != schema:
            raise LLMError("The prompt or schema differs from the recording")
        return LLMResult(**{**stored["response"], "cached": True})

    def prices_for(self, query: str):
        """Prefer the recorded tariff; only frozen YandexGPT revisions default to 0.8."""
        stored = self.by_user.get(USER_PREFIX + query, {})
        if "token_prices_rub_per_1k" in stored:
            return recorded_prices(stored["token_prices_rub_per_1k"])
        if (self.sha256 in REVISIONS.values()
                and stored.get("response", {}).get("model") == "gpt://<folder-id>/yandexgpt-5.1"):
            return HISTORICAL_PRICES
        raise ValueError("Recording has no tariff metadata; select --current-prices explicitly")


@contextlib.contextmanager
def sending(prompt: str):
    """parse_task sends ``prompt`` (e.g. an earlier revision's) as its instructions meanwhile."""
    saved = parse._SYSTEM_PROMPT
    parse._SYSTEM_PROMPT = prompt
    parse._catalogue_cache.clear()
    try:
        yield
    finally:
        parse._SYSTEM_PROMPT = saved
        parse._catalogue_cache.clear()


def p95(values: list[float]) -> float:
    """Nearest-rank 95th percentile."""
    ordered = sorted(values)
    return ordered[max(0, math.ceil(0.95 * len(ordered)) - 1)] if ordered else 0.0


def measure(
    products: list[Product], provider, queries: list[tuple[str, dict]], timeout_s=3.0,
    *, prices=None,
):
    """Parse each query once; return per-query rows and the summary of one revision."""
    clear_response_cache()
    results = []
    for query, expected in queries:
        record, meta = parse_task(query, products, provider=provider, timeout_s=timeout_s)
        llm = meta["llm"]
        tariff = prices
        if llm is not None and tariff is None:
            tariff = provider.prices_for(query)
        recorded_cost = 0.0 if llm is None else cost_rub(replace(llm, cached=False), *tariff)
        checks = {
            name: field_ok(name, expected.get(name), record) for name in FIELDS if name in expected
        }
        results.append(
            {
                "query": query,
                "expected": expected["intent"],
                "intent": record.intent,
                "source": record.source,
                "fields": checks,
                "error": meta["error"],
                "latency_ms": None if llm is None else llm.latency_ms,
                "tokens": None if llm is None else [llm.prompt_tokens, llm.completion_tokens],
                "cached_tokens": 0 if llm is None else llm.cached_tokens,
                # Estimate the original calls' cost even when measuring a recording.
                "cost_rub": recorded_cost,
                "recorded_usage_cost_rub": recorded_cost,
                "incremental_provider_cost_rub": (
                    0.0 if llm is None else cost_rub(llm, *tariff)
                ),
                "record": record.to_dict(),
            }
        )
    calls = [row for row in results if row["tokens"] is not None]
    tokens = sum(sum(row["tokens"]) for row in calls)
    fields = [ok for row in results for ok in row["fields"].values()]
    summary = {
        "queries": len(results),
        "intent_correct": sum(row["intent"] == row["expected"] for row in results),
        "fields_correct": sum(fields),
        "fields": len(fields),
        "llm_calls": len(calls),
        "errors": sum(row["error"] is not None for row in results),
        "p95_latency_ms": p95([row["latency_ms"] for row in calls]),
        "cost_rub": sum(row["cost_rub"] for row in results),
        "recorded_usage_cost_rub": sum(row["recorded_usage_cost_rub"] for row in results),
        "incremental_provider_cost_rub": sum(
            row["incremental_provider_cost_rub"] for row in results
        ),
        "tokens": tokens,
    }
    return results, summary


def replay(products: list[Product], name: str, queries: list[tuple[str, dict]]):
    """Measure a recorded revision through parse_task with the instructions it was sent."""
    recordings = Recordings(REPLAYS / name)
    with sending(recordings.prompt):
        return measure(products, recordings, queries)


def table_cells(summary: dict) -> list[str]:
    """One revision's cells in the before/after table of docs/agent-parse-prompt.md."""
    intent = summary["intent_correct"] / summary["queries"]
    fields = summary["fields_correct"] / summary["fields"]
    return [
        f"{summary['intent_correct']}/{summary['queries']} = {intent:.2f}",
        f"{summary['fields_correct']}/{summary['fields']} = {fields:.2f}",
        f"{round(summary['p95_latency_ms'])} ms",
        f"{summary['cost_rub']:.2f} ₽",
    ]


def dev_queries() -> list[tuple[str, dict]]:
    return [(row["query"], gold(row)) for row in split_rows("dev")]


def own_queries() -> list[tuple[str, dict]]:
    return list(OWN_QUERIES.items())


def normalized(text: str) -> str:
    return " ".join(re.findall(r"\w+", text.casefold()))


@pytest.fixture(scope="module")
def products() -> list[Product]:
    return parse_feed(FIXTURE)


@pytest.fixture
def offline(monkeypatch):
    """No provider settings, no key and no sockets: a network attempt fails the test."""
    for name in list(os.environ):
        if name.startswith("SEARCH_LLM_"):
            monkeypatch.delenv(name)

    def refuse(*args, **kwargs):
        raise AssertionError("the replayed parse opened a network connection")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)
    assert get_provider() is None


def test_tuned_prompt_reaches_the_intent_bar_on_the_dev_split(products, offline):
    recordings = Recordings(REPLAYS / FINAL)
    # The final recordings were made with exactly the instructions parse.py sends now.
    assert recordings.prompt == parse._SYSTEM_PROMPT
    assert recordings.sha256 == REVISIONS[FINAL]
    results, summary = measure(products, recordings, dev_queries())
    assert [row["query"] for row in results if row["source"] != "llm" or row["error"]] == []
    assert summary["intent_correct"] / summary["queries"] >= 0.85
    _, before = replay(products, "baseline", dev_queries())
    assert summary["intent_correct"] > before["intent_correct"]
    assert summary["fields_correct"] > before["fields_correct"]
    # The baseline called every absent-identity row a comparison and excluded the product it
    # names; now each is the named product, with nothing excluded.
    absent = {row["query"] for row in split_rows("dev") if row["category"] == "absent"}
    assert len(absent) == 5
    for row in results:
        if row["query"] in absent:
            assert (row["intent"], row["record"]["vendors_exclude"]) == ("product", [])


@pytest.mark.parametrize("name", list(REVISIONS))
def test_dev_replay_of_each_revision_matches_the_documented_table(products, offline, name):
    results, summary = replay(products, name, dev_queries())
    assert (summary["queries"], summary["llm_calls"], summary["errors"]) == (25, 25, 0)
    assert all(row["source"] == "llm" for row in results)
    rows = [
        line
        for line in DOC.read_text(encoding="utf-8").splitlines()
        if line.startswith(f"| `{name}`")
    ]
    assert len(rows) == 1, f"docs/agent-parse-prompt.md has no single row for {name}"
    for cell in table_cells(summary):
        assert f"| {cell} |" in rows[0], (name, cell)


def test_contract_query_is_a_category_without_kaspersky_on_ten_astra_computers(products, offline):
    clear_response_cache()
    record, meta = parse_task(CONTRACT_QUERY, products, provider=Recordings(REPLAYS / FINAL))
    assert meta["error"] is None and record.source == "llm"
    kaspersky = re.compile("kaspersky|каспер", re.IGNORECASE)
    assert record.intent == "category"
    assert any(kaspersky.search(vendor) for vendor in record.vendors_exclude)
    assert not any(kaspersky.search(vendor) for vendor in record.vendors_include)
    assert not any(kaspersky.search(query) for query in record.search_queries)
    assert record.constraints.devices == 10
    assert re.search("astra", record.constraints.os or "", re.IGNORECASE)
    # The model's own answer reads 'на 10 компов', not only the rules merged into it.
    assert meta["llm"].data["constraints"]["devices"] == 10


@pytest.mark.parametrize("query", list(OWN_QUERIES))
def test_own_queries_outside_the_frozen_set(products, offline, query):
    [row], _ = measure(products, Recordings(REPLAYS / FINAL), [(query, OWN_QUERIES[query])])
    assert row["error"] is None
    assert row["intent"] == OWN_QUERIES[query]["intent"]
    assert all(row["fields"].values()), row["fields"]


def test_an_unrecorded_query_falls_back_to_the_rules_offline(products, offline):
    clear_response_cache()
    query = "подберите МФУ для бухгалтерии на 3 человека"
    record, meta = parse_task(query, products, provider=Recordings(REPLAYS / FINAL))
    assert record.source == "rules_fallback"
    assert "No recorded LLM response" in meta["error"]


@pytest.mark.parametrize("name", list(REVISIONS))
def test_each_revision_was_recorded_once_from_dev_and_own_queries_only(name):
    recordings = Recordings(REPLAYS / name)
    assert recordings.sha256 == REVISIONS[name]
    users = set(recordings.by_user)
    dev = {USER_PREFIX + query for query, _ in dev_queries()}
    own = {USER_PREFIX + query for query in OWN_QUERIES}
    frozen = {USER_PREFIX + row["query"] for row in split_rows("test")}
    assert len(frozen) == 35
    assert dev <= users <= dev | own
    assert not users & frozen
    # One file per request, so each query of a revision was answered once.
    assert len(list((REPLAYS / name).glob("*.json"))) == len(users)


@pytest.mark.parametrize("name", list(REVISIONS))
def test_recordings_replay_through_the_product_replay_provider(name, offline):
    provider = ReplayProvider(REPLAYS / name)
    for path in sorted((REPLAYS / name).glob("*.json")):
        stored = json.loads(path.read_text(encoding="utf-8"))
        assert stored["request"]["schema"] == TASK_RECORD_JSON_SCHEMA
        result = provider.complete_json(**stored["request"])
        assert result.cached and result.data == stored["response"]["data"]


def test_recordings_hold_no_credential_or_authorization_header():
    files = sorted(path for path in REPLAYS.rglob("*") if path.is_file())
    recordings = [path for name in REVISIONS for path in (REPLAYS / name).glob("*.json")]
    assert len(files) == len(recordings) > 0
    key = os.environ.get("SEARCH_LLM_API_KEY")
    for path in files:
        text = path.read_text(encoding="utf-8")
        for pattern in CREDENTIALS:
            assert not pattern.search(text), (path.relative_to(REPLAYS), pattern.pattern)
        assert not key or key not in text
        # Only the replay request, answer and optional reproducible tariffs are stored.
        stored = json.loads(text)
        assert set(stored) in ({"request", "response"},
                               {"request", "response", "token_prices_rub_per_1k"})
        if "token_prices_rub_per_1k" in stored:
            recorded_prices(stored["token_prices_rub_per_1k"])
        assert set(stored["request"]) == {"system", "user", "schema"}
        # Older recordings predate the optional provider-cache token count.
        expected = set(LLMResult.__dataclass_fields__) - {"cached_tokens"}
        assert set(stored["response"]) in (expected, expected | {"cached_tokens"})
        assert LLMResult(**stored["response"]).cached_tokens >= 0
        assert stored["response"]["model"].startswith("gpt://<folder-id>/")


@pytest.mark.parametrize(
    "sample",
    [
        '"Authorization": "Api-Key secret"',
        "authorization: bearer secret",
        '"x-folder-id": "b1gexample"',
        "AQVN1a2b3c4d5e6f7g8h9i0jklmnopqrst",
        "t1.9euelZqXmJ2Wk5SalZyNkpCMz8yWkp6SnQ",
        '"model": "gpt://b1gexamplefolder/yandexgpt-5.1"',
    ],
)
def test_the_credential_scan_catches_keys_and_headers(sample):
    assert any(pattern.search(sample) for pattern in CREDENTIALS)
    assert not any(pattern.search('"gpt://<folder-id>/yandexgpt-5.1"') for pattern in CREDENTIALS)


@pytest.mark.parametrize("split", ["test", "dev"])
def test_prompt_examples_hold_no_frozen_query(split):
    text = normalized(instructions(parse._SYSTEM_PROMPT))
    queries = [row["query"] for row in split_rows(split)]
    assert len(queries) == {"test": 35, "dev": 25}[split]
    assert [query for query in queries if normalized(query) in text] == []


def test_no_quoted_prompt_example_is_part_of_a_frozen_test_query():
    """An example of three or more words could teach a test row's answer, so none is part of one.

    Dev rows may share such phrases ('на рабочее место'): tuning on dev is the point.
    """
    quoted = re.findall(r"«([^»]+)»", instructions(parse._SYSTEM_PROMPT))
    examples = [normalized(q) for q in quoted if len(normalized(q).split()) >= 3]
    assert len(examples) >= 10
    queries = [normalized(row["query"]) for row in split_rows("test")]
    assert [example for example in examples for query in queries if example in query] == []


def test_prompt_examples_hold_no_own_check_query():
    text = normalized(instructions(parse._SYSTEM_PROMPT))
    assert [query for query in OWN_QUERIES if normalized(query) in text] == []


@pytest.mark.parametrize("cached_price, expected_cost", [("0.05", 0.11), (None, 0.23), ("0", 0.07)])
def test_record_command_uses_configured_prices(
    monkeypatch, tmp_path, capsys, offline, cached_price, expected_cost
):
    recordings = Recordings(REPLAYS / FINAL)
    queries = own_queries()[:2]
    monkeypatch.setattr(sys.modules[__name__], "dev_queries", lambda: queries[:1])
    monkeypatch.setattr(sys.modules[__name__], "own_queries", lambda: queries[1:])
    for name, value in {
        "SEARCH_LLM_PRICE_IN_RUB_PER_1K": "0.2",
        "SEARCH_LLM_PRICE_OUT_RUB_PER_1K": "0.3",
    }.items():
        monkeypatch.setenv(name, value)
    if cached_price is not None:
        monkeypatch.setenv("SEARCH_LLM_PRICE_CACHED_RUB_PER_1K", cached_price)

    class Synthetic:
        name = model = "synthetic"

        def complete_json(self, *, user, **kwargs):
            data = recordings.by_user[user]["response"]["data"]
            return LLMResult(data, self.model, 1000, 100, 1.0, False, cached_tokens=800)

    def fake_provider(environment):
        return ReplayProvider(environment["SEARCH_LLM_REPLAY_DIR"], Synthetic(), record=True)

    monkeypatch.setattr(sys.modules[__name__], "get_provider", fake_provider)
    assert main(["record", str(tmp_path)]) == 0
    output = capsys.readouterr().out.splitlines()
    live = [json.loads(line.split(" ", 1)[1]) for line in output
            if line.startswith("recording {")]
    assert live == [{"incremental_provider_cost_rub": pytest.approx(2 * expected_cost),
                     "following_measurements": "offline replay"}]
    summaries = [json.loads(line.split(" ", 1)[1]) for line in output
                 if line.startswith(("dev {", "own {"))]
    assert len(summaries) == 2
    assert all(summary["cost_rub"] == pytest.approx(expected_cost) for summary in summaries)
    assert len(list(tmp_path.glob("*.json"))) == 2
    for path in tmp_path.glob("*.json"):
        stored = json.loads(path.read_text())
        assert stored["token_prices_rub_per_1k"] == {
            "input": 0.2, "output": 0.3,
            "cached": 0.2 if cached_price is None else float(cached_price),
        }
    # A later process/environment must reproduce the tariff recorded with the usage.
    for name in ("IN", "OUT", "CACHED"):
        monkeypatch.setenv(f"SEARCH_LLM_PRICE_{name}_RUB_PER_1K", "0.8")
    assert main(["measure", str(tmp_path)]) == 0
    measured = [json.loads(line.split(" ", 1)[1])
                for line in capsys.readouterr().out.splitlines()
                if line.startswith(("dev {", "own {"))]
    assert measured == summaries
    assert all(s["recorded_usage_cost_rub"] == pytest.approx(expected_cost) for s in measured)
    assert all(s["incremental_provider_cost_rub"] == 0 for s in measured)
    assert main(["measure", str(tmp_path), "--current-prices"]) == 0
    selected = [json.loads(line.split(" ", 1)[1])
                for line in capsys.readouterr().out.splitlines()
                if line.startswith(("dev {", "own {"))]
    assert all(s["cost_rub"] == pytest.approx(0.88) for s in selected)


@pytest.mark.parametrize("changed_prompt", [False, True])
def test_future_revision_requires_recorded_or_explicit_tariff(
    tmp_path, products, offline, changed_prompt
):
    original = Recordings(REPLAYS / FINAL)
    query, expected = own_queries()[0]
    stored = json.loads(json.dumps(original.by_user[USER_PREFIX + query]))
    if changed_prompt:
        stored["request"]["system"] = "Future Qwen instructions.\n" + original.prompt
    stored["response"].update(
        model="qwen3.6-35b", prompt_tokens=1000, completion_tokens=100, cached_tokens=800
    )
    path = tmp_path / "authored.json"
    path.write_text(json.dumps(stored))
    recordings = Recordings(tmp_path)
    with sending(recordings.prompt):
        with pytest.raises(ValueError, match="no tariff metadata"):
            measure(products, recordings, [(query, expected)])
        _, selected = measure(products, recordings, [(query, expected)], prices=(0.2, 0.3, 0.05))
    assert selected["cost_rub"] == pytest.approx(0.11)
    stored["token_prices_rub_per_1k"] = {"input": 0.2, "output": 0.3, "cached": 0.05}
    path.write_text(json.dumps(stored))
    recordings = Recordings(tmp_path)
    with sending(recordings.prompt):
        _, recorded = measure(products, recordings, [(query, expected)])
    assert recorded == selected
    assert recorded["recorded_usage_cost_rub"] == pytest.approx(0.11)
    assert recorded["incremental_provider_cost_rub"] == 0


def test_recorded_future_revision_passes_committed_tree_checks(
    tmp_path, monkeypatch, offline, products, capsys
):
    original = Recordings(REPLAYS / FINAL)
    copied = tmp_path / "parse_dev"
    shutil.copytree(REPLAYS, copied)
    directory = copied / "future"
    monkeypatch.setenv("SEARCH_LLM_PRICE_IN_RUB_PER_1K", "0.2")
    monkeypatch.setenv("SEARCH_LLM_PRICE_OUT_RUB_PER_1K", "0.3")
    monkeypatch.setenv("SEARCH_LLM_PRICE_CACHED_RUB_PER_1K", "0.05")

    class Synthetic:
        name = "synthetic"
        model = "gpt://private-folder/qwen3.6-35b"

        def complete_json(self, *, user, **kwargs):
            return LLMResult(original.by_user[user]["response"]["data"], self.model,
                             1000, 100, 1.0, False, cached_tokens=800)

    def fake_provider(environment):
        return ReplayProvider(environment["SEARCH_LLM_REPLAY_DIR"], Synthetic(), record=True)

    monkeypatch.setattr(sys.modules[__name__], "get_provider", fake_provider)
    with sending("Future revision instructions.\n" + original.prompt):
        assert main(["record", str(directory)]) == 0
    revision = Recordings(directory)
    monkeypatch.setattr(sys.modules[__name__], "REPLAYS", copied)
    monkeypatch.setattr(sys.modules[__name__], "REVISIONS",
                        {**REVISIONS, "future": revision.sha256})
    test_each_revision_was_recorded_once_from_dev_and_own_queries_only("future")
    test_recordings_replay_through_the_product_replay_provider("future", offline)
    test_recordings_hold_no_credential_or_authorization_header()
    _, summary = replay(products, "future", dev_queries())
    assert summary["recorded_usage_cost_rub"] == pytest.approx(25 * 0.11)
    assert summary["incremental_provider_cost_rub"] == 0
    documentation = tmp_path / "prompt.md"
    documentation.write_text(DOC.read_text() + "\n| `future` | "
                             + " | ".join(table_cells(summary)) + " |\n")
    monkeypatch.setattr(sys.modules[__name__], "DOC", documentation)
    test_dev_replay_of_each_revision_matches_the_documented_table(products, offline, "future")
    assert main(["measure", str(directory)]) == 0
    assert "offline replay" in capsys.readouterr().out


@pytest.mark.parametrize("value", [None, {}, {"input": 0, "output": 0},
    {"input": 0, "output": 0, "cached": 0, "extra": 0},
    *({"input": 0.2, "output": 0.3, "cached": bad}
      for bad in (-1, float("nan"), float("inf"), "0.05", True))])
def test_recorded_tariffs_reject_invalid_metadata(value):
    with pytest.raises(ValueError, match="Invalid recorded token tariff"):
        recorded_prices(value)


@pytest.mark.parametrize("mode", ["record", "rules"])
def test_current_prices_flag_requires_measure(mode, capsys):
    with pytest.raises(SystemExit) as error:
        main([mode, "--current-prices"])
    assert error.value.code == 2
    assert "only supported by measure" in capsys.readouterr().err


def main(argv: list[str]) -> int:
    """Record one prompt revision live (once), or print a recorded revision's measurement."""
    options = argparse.ArgumentParser(description=__doc__)
    options.add_argument("mode", choices=["record", "measure", "rules"])
    options.add_argument("directory", type=Path, nargs="?")
    options.add_argument(
        "--current-prices", action="store_true",
        help="explicitly price usage with SEARCH_LLM_PRICE_* instead of recorded tariffs",
    )
    options.add_argument(
        "--via-proxy",
        action="store_true",
        help="record through the *_proxy environment variables (the runner sandbox's only egress)",
    )
    arguments = options.parse_args(argv)
    if arguments.current_prices and arguments.mode != "measure":
        options.error("--current-prices is only supported by measure")
    products = parse_feed(FIXTURE)
    queries = dev_queries() + own_queries()
    prices = None
    if arguments.current_prices:
        if not all(os.environ.get(name) is not None for name in (
            "SEARCH_LLM_PRICE_IN_RUB_PER_1K", "SEARCH_LLM_PRICE_OUT_RUB_PER_1K"
        )):
            options.error("--current-prices requires configured input and output tariffs")
        prices = (
            os.environ["SEARCH_LLM_PRICE_IN_RUB_PER_1K"],
            os.environ["SEARCH_LLM_PRICE_OUT_RUB_PER_1K"],
            os.environ.get("SEARCH_LLM_PRICE_CACHED_RUB_PER_1K"),
        )
    if arguments.via_proxy:
        # The provider ignores proxy variables by design; this recording process alone lets
        # httpx use them. TLS to the endpoint stays end-to-end and verified.
        class ProxiedClient(httpx.Client):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **{**kwargs, "trust_env": True})

        httpx.Client = ProxiedClient
    if arguments.mode == "record":
        directory = arguments.directory.resolve()
        if any(directory.glob("*.json")):
            sys.exit(f"{directory} already holds recordings: each revision is recorded once")
        environment = {
            **os.environ,
            "SEARCH_LLM_REPLAY_DIR": str(directory),
            "SEARCH_LLM_RECORD": "1",
            "SEARCH_LLM_TIMEOUT_S": str(RECORD_TIMEOUT_S),
        }
        provider = get_provider(environment)
        if provider is None or provider.inner is None:
            sys.exit("set SEARCH_LLM_PROVIDER=openai with its URL, model and key")
        prices = (
            environment.get("SEARCH_LLM_PRICE_IN_RUB_PER_1K", "0"),
            environment.get("SEARCH_LLM_PRICE_OUT_RUB_PER_1K", "0"),
            environment.get("SEARCH_LLM_PRICE_CACHED_RUB_PER_1K"),
        )
        cost_rub(LLMResult({}, "validation", 0, 0, 0, True), *prices)
        live_cost = 0.0
        for query, expected in queries:
            # One query at a time: a provider failing before any answer was recorded (a
            # configuration or network fault) stops the run; a later rejected answer counts.
            results, _ = measure(
                products, provider, [(query, expected)], RECORD_TIMEOUT_S, prices=prices
            )
            live_cost += results[0]["incremental_provider_cost_rub"]
            error = results[0]["error"]
            if error is not None:
                print(f"live error for {query!r}: {error}", file=sys.stderr)
                if not any(directory.glob("*.json")):
                    sys.exit("recording stopped: no answer recorded yet")
        # The model URI names the operator's cloud folder; it is not committed.
        for path in directory.glob("*.json"):
            text = path.read_text(encoding="utf-8")
            stored = json.loads(re.sub(r"gpt://[^/\"]+/", "gpt://<folder-id>/", text))
            stored["token_prices_rub_per_1k"] = {
                "input": float(prices[0]), "output": float(prices[1]),
                "cached": float(prices[0] if prices[2] is None else prices[2]),
            }
            path.write_text(json.dumps(stored, ensure_ascii=False, indent=2) + "\n", "utf-8")
        # The final offline pass reads back exactly the tariff saved with each answer.
        print("recording", json.dumps({"incremental_provider_cost_rub": live_cost,
                                       "following_measurements": "offline replay"}))
        prices = None
    prompt, provider = parse._SYSTEM_PROMPT, None
    if arguments.mode != "rules":
        provider = Recordings(arguments.directory.resolve())
        prompt = provider.prompt
    with sending(prompt):
        for label, subset in (("dev", dev_queries()), ("own", own_queries())):
            results, summary = measure(products, provider, subset, prices=prices)
            for row in results:
                wrong = [name for name, ok in row["fields"].items() if not ok]
                mark = "ok " if row["intent"] == row["expected"] else "BAD"
                print(
                    f"{label} {mark} {row['expected']:>10} <- {row['intent']:<10}"
                    f" {row['source']:<14} {row['latency_ms'] or 0:7.0f} ms"
                    f" fields-wrong={wrong} {row['query']}"
                    + (f" error={row['error']}" if row["error"] else "")
                )
            print(label, json.dumps(summary, ensure_ascii=False))
            if label == "dev":
                print("table:", " | ".join(table_cells(summary)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
