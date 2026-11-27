"""The LLM parse prompt on the B2B dev split, replayed offline from committed recordings (T-1545).

Only dev IDs of the frozen ``data/eval/agent_b2b`` split are parsed; test rows are read only to
check that none of them reached the prompt. Recordings were made live once per prompt
revision with this module's command line (docs/agent-parse-prompt.md); the tests replay them
without a key, sockets or a provider configuration.
"""

import argparse
import csv
import hashlib
import json
import math
import os
import re
import socket
import sys
from pathlib import Path

import httpx
import pytest

from search import project_path
from search.agent import parse
from search.agent.contracts import TASK_RECORD_JSON_SCHEMA, LLMError, LLMResult, TaskRecord
from search.agent.llm import get_provider
from search.agent.parse import clear_response_cache, parse_task, system_prompt
from search.feed import parse_feed
from search.models import Product

DATA = project_path("data/eval/agent_b2b")
REPLAYS = project_path("knowledge/agent_replay/parse_dev")
BASELINE = REPLAYS / "baseline"
FIXTURE = project_path("tests/fixtures/feed_sample.xml")
# The prompt's instructions end here; the catalogue vocabulary rendered from knowledge/ and
# the products follows, so a knowledge edit elsewhere does not make the recordings stale.
CATALOGUE_MARKER = "Каталог магазина:"
# The operator's configured YandexGPT price on R-1001 when recording: ₽ per 1000 tokens,
# input and output alike. Configuration, not a tariff claim.
PRICE_RUB_PER_1K = 0.8
# The recording deadline: long enough that every answer of a revision is kept once.
RECORD_TIMEOUT_S = 20.0
# SHA-256 of the instructions sent before tuning (main c9e0537), checked in the baseline files.
BASELINE_INSTRUCTIONS_SHA256 = "2e6c762bdbcf3dd867c83f0efde3c6cd618f2f0dbe84a2f1cf4c001a93d925df"
FIELDS = ("vendors_exclude", "users", "devices", "duration_months", "license_type", "os")
# Label platform -> what the parsed os must name; a Linux label admits any Linux distribution.
PLATFORMS = {"Astra Linux": r"astra|астр", "Linux": r"linux|линукс", "macOS": r"mac"}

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


class Recordings:
    """Recorded answers by user text, valid only for the instructions they were recorded with.

    The catalogue vocabulary after CATALOGUE_MARKER may differ; ``instructions_sha256``
    defaults to the current prompt's instructions, so any prompt edit needs a new recording.
    """

    name = "recordings"
    model = "recordings"

    def __init__(self, directory: Path, instructions_sha256: str | None = None):
        self.directory = directory
        self.expected = instructions_sha256 or sha256(instructions(parse._SYSTEM_PROMPT))
        self.by_user: dict[str, dict] = {}
        for path in sorted(directory.glob("*.json")):
            stored = json.loads(path.read_text(encoding="utf-8"))
            self.by_user[stored["request"]["user"]] = stored
        self.used: set[str] = set()

    def complete_json(self, *, system, user, schema, timeout_s=3.0) -> LLMResult:
        stored = self.by_user.get(user)
        if stored is None:
            raise LLMError("No recorded LLM response for this request")
        request = stored["request"]
        if sha256(instructions(request["system"])) != self.expected:
            raise LLMError("Recorded under other prompt instructions")
        if sha256(instructions(system)) != self.expected or request["schema"] != schema:
            raise LLMError("The current prompt or schema differs from the recording")
        self.used.add(user)
        return LLMResult(**{**stored["response"], "cached": True})


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def p95(values: list[float]) -> float:
    """Nearest-rank 95th percentile."""
    ordered = sorted(values)
    return ordered[max(0, math.ceil(0.95 * len(ordered)) - 1)] if ordered else 0.0


def measure(products: list[Product], provider, queries: list[tuple[str, dict]], timeout_s=3.0):
    """Parse each query once; return per-query rows and the summary of one revision."""
    clear_response_cache()
    results = []
    for query, expected in queries:
        record, meta = parse_task(query, products, provider=provider, timeout_s=timeout_s)
        llm = meta["llm"]
        checks = {
            name: field_ok(name, expected.get(name), record)
            for name in FIELDS
            if name in expected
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
        "cost_rub": tokens * PRICE_RUB_PER_1K / 1000,
        "tokens": tokens,
    }
    return results, summary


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


def main(argv: list[str]) -> int:
    """Record one prompt revision live (once), or print a revision's measurement."""
    options = argparse.ArgumentParser(description=__doc__)
    options.add_argument("mode", choices=["record", "measure", "rules"])
    options.add_argument("directory", type=Path, nargs="?")
    options.add_argument("--instructions-sha256")
    options.add_argument(
        "--via-proxy",
        action="store_true",
        help="record through the *_proxy environment variables (the runner sandbox's only egress)",
    )
    arguments = options.parse_args(argv)
    products = parse_feed(FIXTURE)
    queries = dev_queries() + own_queries()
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
        for query, expected in queries:
            # One query at a time: a provider failing before any answer was recorded (a
            # configuration or network fault) stops the run; a later rejected answer counts.
            results, _ = measure(products, provider, [(query, expected)], RECORD_TIMEOUT_S)
            error = results[0]["error"]
            if error is not None:
                print(f"live error for {query!r}: {error}", file=sys.stderr)
                if not any(directory.glob("*.json")):
                    sys.exit("recording stopped: no answer recorded yet")
        # The model URI names the operator's cloud folder; it is not committed.
        for path in directory.glob("*.json"):
            text = path.read_text(encoding="utf-8")
            path.write_text(re.sub(r"gpt://[^/\"]+/", "gpt://<folder-id>/", text), "utf-8")
        provider = Recordings(directory)
    elif arguments.mode == "rules":
        provider = None
    else:
        provider = Recordings(arguments.directory.resolve(), arguments.instructions_sha256)
    for label, subset in (("dev", queries[: len(dev_queries())]), ("own", own_queries())):
        results, summary = measure(products, provider, subset)
        for row in results:
            wrong = [name for name, ok in row["fields"].items() if not ok]
            mark = "ok " if row["intent"] == row["expected"] else "BAD"
            print(
                f"{label} {mark} {row['expected']:>10} <- {row['intent']:<10} {row['source']:<14}"
                f" {row['latency_ms'] or 0:7.0f} ms fields-wrong={wrong} {row['query']}"
                + (f" error={row['error']}" if row["error"] else "")
            )
        print(label, json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
