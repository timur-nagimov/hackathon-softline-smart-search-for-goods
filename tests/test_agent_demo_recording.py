"""A synthetic one-SKU catalogue and three original queries; no provider traffic.

Every model answer here comes from the deterministic StubProvider behind the real provider
factory. Nothing in these tests is, or may be described as, a recorded YandexGPT response.
"""

import importlib
import json
import os
import re
import socket

import pytest
from test_agent_loop import StubProvider, llm_record

from search import project_path
from search.agent import loop
from search.agent.contracts import TASK_RECORD_JSON_SCHEMA, LLMError
from search.agent.llm import OpenAICompatibleProvider
from search.build import build_index, load_products

TITLE = "Inkfolio Aurora Studio"
SKU = "synthetic-inkfolio-7"
QUERIES = [
    TITLE,
    "Подберите программу для подготовки макета научного буклета",
    "Чем отредактировать иллюстрации для настенного календаря?",
]
KEY = "synthetic-demo-key-never-store"
PITCH = [
    "astra linux",
    "Microsoft Office для дома и бизнеса",
    "kaspersky small office security",
    "крипто про csp 5.0",
    "anydesk",
    "кибер бэкап",
    "сканер-вс",
    "мтс",
    "max patrol",
    "365",
    "антивирус кроме Kaspersky",
    "нужно защитить 10 ПК на Astra Linux",
    "Notion Enterprise для корпоративной базы знаний",
    "офис на 10 человек на линуксе",
    "kaspersky или dr.web для 50 пользователей",
]


@pytest.fixture
def demo(monkeypatch):
    monkeypatch.syspath_prepend(str(project_path(".")))
    for key in list(os.environ):
        if key.startswith("SEARCH_LLM_"):
            monkeypatch.delenv(key)
    return importlib.import_module("scripts.record_agent_demo")


@pytest.fixture
def network(monkeypatch):
    """Every attempted connection; each one also fails the test where it happens."""
    attempts = []

    def refuse(*args, **kwargs):
        attempts.append(args)
        raise AssertionError("the offline demo attempted a network connection")

    monkeypatch.setattr(socket, "getaddrinfo", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)
    monkeypatch.setattr(socket.socket, "connect", refuse)
    return attempts


@pytest.fixture
def demo_files(tmp_path, demo):
    feed = tmp_path / "synthetic.xml"
    feed.write_text(
        '<yml_catalog><shop><categories><category id="1">Редакторы</category>'
        f'<category id="2" parentId="1">{TITLE}</category></categories><offers>'
        f'<offer id="{SKU}" group_id="2" available="true"><name>{TITLE}</name>'
        "<url>https://example.org/synthetic/inkfolio</url><categoryId>2</categoryId>"
        "<price>120</price><vendor>Inkfolio</vendor></offer></offers></shop></yml_catalog>",
        encoding="utf-8",
    )
    index = tmp_path / "index"
    build_index(feed, index)
    queries = tmp_path / "synthetic-queries.txt"
    queries.write_text("\n".join(QUERIES) + "\n", encoding="utf-8")
    out = tmp_path / "recording"
    return demo, ["--index", str(index), "--queries", str(queries), "--out-dir", str(out)], out


@pytest.fixture
def runs(demo_files, monkeypatch):
    """Each agent_search result the CLI computes; ``before`` hooks run ahead of each call."""
    demo = demo_files[0]
    # A loaded runner never cuts a pass short; the tests below cut passes on purpose.
    monkeypatch.setattr(loop, "WALL_BUDGET_S", 60.0)
    seen = []
    before = []

    def observe(query, *args, **kwargs):
        for hook in before:
            hook(query)
        result = loop.agent_search(query, *args, **kwargs)
        seen.append(result.to_dict())
        return result

    monkeypatch.setattr(demo, "agent_search", observe)
    return seen, before


def use_stub(monkeypatch, stub):
    """The provider factory builds the live provider; its completion is the labelled stub."""

    def synthetic_completion(self, **kwargs):
        return stub.complete_json(**kwargs)

    monkeypatch.setattr(OpenAICompatibleProvider, "complete_json", synthetic_completion)
    monkeypatch.setenv("SEARCH_LLM_PROVIDER", "openai")
    monkeypatch.setenv("SEARCH_LLM_URL", "https://example.invalid/v1")
    monkeypatch.setenv("SEARCH_LLM_MODEL", stub.model)
    monkeypatch.setenv("SEARCH_LLM_API_KEY", KEY)


def drop_provider(monkeypatch):
    for key in ("PROVIDER", "URL", "MODEL", "API_KEY"):
        monkeypatch.delenv("SEARCH_LLM_" + key)


def last_results(seen):
    """The final pass for each query, in the order the CLI ran them."""
    return list({result["query"]: result for result in seen}.values())


def synthetic_stub():
    return StubProvider(llm_record("product", [TITLE], family=TITLE, kind="software"))


@pytest.fixture
def recorded(demo_files, runs, network, monkeypatch, capsys):
    demo, args, out = demo_files
    stub = synthetic_stub()
    use_stub(monkeypatch, stub)
    assert demo.main(["--mode", "record", *args]) == 0
    capsys.readouterr()
    return stub


@pytest.mark.parametrize("key", [None, KEY], ids=["no-key", "key-set"])
def test_dry_run_lists_the_fifteen_pitch_queries_without_network(
    demo, tmp_path, monkeypatch, capsys, network, key
):
    index = tmp_path / "nonexistent-index"
    out = tmp_path / "dry-run"
    if key:
        monkeypatch.setenv("SEARCH_LLM_API_KEY", key)

    def forbid_live(*args, **kwargs):
        pytest.fail("dry-run attempted to construct a live provider")

    monkeypatch.setattr(OpenAICompatibleProvider, "__init__", forbid_live)
    assert demo.main(["--mode", "dry-run", "--index", str(index), "--out-dir", str(out)]) == 0
    captured = capsys.readouterr()
    assert KEY not in captured.out + captured.err
    plan = json.loads(captured.out)
    assert plan["mode"] == "dry-run"
    assert plan["configured"] == {
        "SEARCH_LLM_PROVIDER": False,
        "SEARCH_LLM_MODEL": False,
        "SEARCH_LLM_URL": False,
        "SEARCH_LLM_API_KEY": key is not None,
    }
    assert plan["queries"] == PITCH
    assert "сервер" not in plan["queries"]
    assert not index.exists()
    assert not out.exists()
    assert not network


@pytest.mark.parametrize(
    "settings",
    [
        {},
        {"SEARCH_LLM_API_KEY": KEY},
        {"SEARCH_LLM_PROVIDER": "openai", "SEARCH_LLM_API_KEY": KEY},
        {"SEARCH_LLM_PROVIDER": "replay", "SEARCH_LLM_URL": "https://example.invalid/v1"},
    ],
    ids=["nothing", "key-only", "no-url-or-model", "replay-provider"],
)
def test_record_without_a_configured_provider_names_the_settings(
    demo, tmp_path, monkeypatch, capsys, network, settings
):
    for name, value in settings.items():
        monkeypatch.setenv(name, value)
    out = tmp_path / "recording"
    assert demo.main(["--mode", "record", "--index", str(tmp_path), "--out-dir", str(out)]) == 1
    captured = capsys.readouterr()
    assert KEY not in captured.out + captured.err
    assert captured.out == ""
    assert "Провайдер для record не настроен" in captured.err
    expected = {
        "SEARCH_LLM_PROVIDER не равен openai": settings.get("SEARCH_LLM_PROVIDER") != "openai",
        "SEARCH_LLM_URL не задан": "SEARCH_LLM_URL" not in settings,
        "SEARCH_LLM_MODEL не задан": True,
        "SEARCH_LLM_API_KEY не задан": "SEARCH_LLM_API_KEY" not in settings,
    }
    assert {text: text in captured.err for text in expected} == expected
    assert "SEARCH_LLM_PROVIDER=openai" in captured.err
    assert "dry-run" in captured.err and "replay" in captured.err
    assert not out.exists()
    assert not network


def test_replay_without_a_recording_names_every_query(demo_files, capsys, network):
    demo, args, out = demo_files
    assert demo.main(["--mode", "replay", *args]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "manifest.json" in captured.err
    assert all(f"«{query}»" in captured.err for query in QUERIES)
    assert not out.exists()
    assert not network


def test_guide_commands_and_links_match_the_cli(demo):
    guide_path = project_path("docs/agent-demo-replay.md")
    guide = guide_path.read_text(encoding="utf-8")
    command = "python scripts/record_agent_demo.py"
    commands = [line for line in guide.splitlines() if command in line]
    assert len(commands) == 6
    modes = {re.search(r"--mode (\S+)", line).group(1) for line in commands}
    assert modes == {"dry-run", "record", "replay"}
    # Every documented command reads its key from the environment, never from an argument.
    assert all("KEY" not in line.split("record_agent_demo.py")[1] for line in commands)
    defaults = demo.options(["--mode", "dry-run"])
    assert defaults.out_dir == project_path("data/agent-demo-replay")
    assert defaults.index == project_path("data/index")
    assert "`data/agent-demo-replay`" in guide and "`data/index`" in guide
    for target in re.findall(r"\]\(([^)\s]+)\)", guide):
        if target.startswith("http"):
            continue
        name, _, anchor = target.partition("#")
        linked = (guide_path.parent / name).resolve()
        assert linked.is_file(), target
        if anchor:
            headings = re.findall(r"^#+ (.+)$", linked.read_text(encoding="utf-8"), re.M)
            slugs = {re.sub(r"[^\w-]", "", h.strip().lower().replace(" ", "-")) for h in headings}
            assert anchor in slugs, target


def test_pitch_replacement_binds_family_to_row_13_and_flags_an_exact_card(demo):
    pitch = demo.pitch_rows()
    queries = [row[0] for row in pitch]
    assert queries == PITCH
    family = "Inkfolio Atlas"
    queries[12] = f"{family} для хранения схем"
    assert demo.absent_pitch_row(queries, pitch, family) == (queries[12], family)
    with pytest.raises(ValueError, match="13"):
        demo.absent_pitch_row(queries, pitch, "anydesk")

    card = {"product_key": "synthetic:atlas", "role": "analog"}
    result = {"cards": [card], "trace": {"fast_path": False, "understood": {}}}
    assert demo.pitch_differences(13, "агент", result, {}, project_path("knowledge")) == []
    card["role"] = "exact"
    differences = demo.pitch_differences(13, "агент", result, {}, project_path("knowledge"))
    assert any("точное совпадение" in note for note in differences)


def test_absence_requires_full_source_and_includes_possible_variant_matches(demo_files, tmp_path):
    demo, _, _ = demo_files
    index = tmp_path / "index"
    knowledge = project_path("knowledge")
    products = load_products(index)
    provenance = demo.catalogue_provenance(index, products, knowledge)
    assert provenance["complete"] is False
    candidate = "Notion Enterprise"
    absent_on_fixture = demo.absent_family(candidate, products, knowledge, provenance)
    assert absent_on_fixture["status"] == "fixture_limited"
    assert absent_on_fixture["matching_keys"] == []

    # A misleading copy of the full feed's metadata cannot authenticate a one-SKU index.
    metadata = index / "metadata.json"
    pin = provenance["pin"]
    metadata.write_text(
        json.dumps(
            {
                "source_sha256": pin["feed_sha256"],
                "catalog_date": pin["catalog_date"],
                "products": pin["products"],
                "variants": pin["variants"],
            }
        ),
        encoding="utf-8",
    )
    provenance = demo.catalogue_provenance(index, products, knowledge)
    assert provenance["complete"] is False
    (product,) = products
    product.variants[0].name = "Notion Team для синтетического теста"
    possible = demo.absent_family(candidate, products, knowledge, provenance)
    assert possible["status"] in {"uncertain", "present"}
    assert possible["matching_keys"] == [product.product_key]
    product.variants[0].name = candidate
    present = demo.absent_family(candidate, products, knowledge, provenance)
    assert present["status"] == "present"
    assert present["confirmed_keys"] == [product.product_key]


def test_record_three_novel_queries_marks_rules_and_cached_llm(
    demo_files, runs, network, monkeypatch, capsys
):
    demo, args, out = demo_files
    seen, before = runs
    stub = synthetic_stub()
    use_stub(monkeypatch, stub)
    manifest = out / "manifest.json"

    def checkpoint(query):
        # The fast-path row is saved before the first LLM query starts.
        if query == QUERIES[1] and len(seen) == 1:
            saved = json.loads(manifest.read_bytes())
            assert saved["complete"] is False
            (finished,) = saved["queries"]
            assert finished["query"] == QUERIES[0] and finished["result"] == seen[0]

    before.append(checkpoint)
    assert demo.main(["--mode", "record", *args]) == 0
    printed = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    recording = json.loads(manifest.read_bytes())
    assert recording["complete"] and recording["model"] == stub.model
    assert recording["catalogue"]["complete"] is False
    assert recording["catalogue"]["scope"] == "fixture_or_unverified"
    assert recording["absent_family"] is None
    assert recording["inputs"] == QUERIES and recording["query_source"] == "custom"
    rows = recording["queries"]
    assert [row["query"] for row in rows] == QUERIES
    assert [row["usable"] for row in rows] == [True, True, True]
    assert [row["path"] for row in rows] == ["rules_fast_path", "llm", "llm"]
    assert [line["path"] for line in printed] == ["rules_fast_path", "llm", "llm"]
    assert [line["live_calls"] for line in printed] == [
        sum(p["live_calls"] for p in row["recording_passes"]) for row in rows
    ]
    assert printed[0]["live_calls"] == 0 and all(line["live_calls"] > 0 for line in printed[1:])

    # Rules answered the first query: no model request, response or cost is attributed to it.
    fast = rows[0]
    assert fast["request_keys"] == [] and fast["response_sha256"] == {}
    assert fast["result"]["trace"]["fast_path"] is True
    assert fast["result"]["trace"]["llm_calls"] == 0
    assert [p["live_calls"] for p in fast["recording_passes"]] == [0]

    # The LLM rows were answered live once, then stored as the pass served from the files.
    for row in rows[1:]:
        trace = row["result"]["trace"]
        assert trace["understood"]["source"] == "llm"
        assert trace["llm_calls"] == trace["cache_hits"] == len(row["request_keys"]) > 0
        assert set(row["response_sha256"]) == set(row["request_keys"])
        first, last = row["recording_passes"][0], row["recording_passes"][-1]
        assert first["live_calls"] == first["llm_calls"] > 0 and first["cache_hits"] == 0
        assert last["live_calls"] == 0 and last["cache_hits"] == last["llm_calls"]
    assert [row["result"] for row in rows] == last_results(seen)
    assert [[c["selected_sku"] for c in row["result"]["cards"]] for row in rows] == [[SKU]] * 3
    assert [kind for kind, _ in stub.calls].count("parse") == 2

    # Each live answer is one canonical file; nothing written holds the credential.
    responses = sorted((out / "responses").glob("*.json"))
    assert len(responses) == len(stub.calls)
    assert {file.stem for file in responses} == {key for row in rows for key in row["request_keys"]}
    assert all(KEY not in file.read_text(encoding="utf-8") for file in [manifest, *responses])

    # A repeat record reuses every file: no model call and the original row timings stay.
    calls, original = len(stub.calls), manifest.read_bytes()
    before.clear()
    seen.clear()
    assert demo.main(["--mode", "record", *args]) == 0
    assert len(stub.calls) == calls
    assert manifest.read_bytes() == original
    assert all(r["trace"]["cache_hits"] == r["trace"]["llm_calls"] > 0 for r in seen[1:])
    assert not network


def test_replay_matches_the_recording_without_a_provider_or_network(
    demo_files, recorded, runs, network, monkeypatch, capsys
):
    demo, args, out = demo_files
    seen, _ = runs
    drop_provider(monkeypatch)
    manifest = out / "manifest.json"
    rows = json.loads(manifest.read_bytes())["queries"]
    files = {file: file.read_bytes() for file in (out / "responses").iterdir()}
    original, calls = manifest.read_bytes(), len(recorded.calls)
    inners = []

    class Spy(demo.DemoProvider):
        def __init__(self, path, inner, expected_model):
            inners.append(inner)
            super().__init__(path, inner, expected_model)

    monkeypatch.setattr(demo, "DemoProvider", Spy)
    seen.clear()
    assert demo.main(["--mode", "replay", *args]) == 0
    captured = capsys.readouterr()
    assert captured.err == ""
    assert inners == [None, None, None]
    assert [r["query"] for r in seen] == QUERIES
    assert [demo.buyer_outcome(r) for r in seen] == [demo.buyer_outcome(r["result"]) for r in rows]
    assert [[c["selected_sku"] for c in r["cards"]] for r in seen] == [[SKU]] * 3
    assert seen[0]["trace"]["llm_calls"] == 0
    assert all(r["trace"]["cache_hits"] == r["trace"]["llm_calls"] > 0 for r in seen[1:])
    printed = [json.loads(line) for line in captured.out.splitlines()]
    assert [(line["query"], line["path"]) for line in printed] == [
        (row["query"], row["path"]) for row in rows
    ]
    assert [line["cards"] for line in printed] == [[["group:2", SKU, "exact"]]] * 3
    assert [line["live_calls"] for line in printed] == [0, 0, 0]
    assert manifest.read_bytes() == original
    assert {file: file.read_bytes() for file in (out / "responses").iterdir()} == files
    assert len(recorded.calls) == calls
    assert not network


def test_replay_names_the_query_whose_record_is_missing(
    demo_files, recorded, runs, network, monkeypatch, capsys, tmp_path
):
    demo, args, out = demo_files
    drop_provider(monkeypatch)
    manifest = out / "manifest.json"
    original = manifest.read_bytes()
    responses = sorted((out / "responses").glob("*.json"))
    (parse_file,) = [
        file
        for file in responses
        if (request := json.loads(file.read_text(encoding="utf-8"))["request"])["schema"]
        == TASK_RECORD_JSON_SCHEMA
        and QUERIES[-1] in request["user"]
    ]

    def replay_error():
        code = demo.main(["--mode", "replay", *args])
        assert code == 1
        return capsys.readouterr().err

    # A response recorded for another model is refused for its query.
    content = parse_file.read_bytes()
    altered = json.loads(content)
    altered["response"]["model"] = "different-synthetic-model"
    parse_file.write_text(json.dumps(altered), encoding="utf-8")
    error = replay_error()
    assert f"«{QUERIES[-1]}»" in error
    assert all(f"«{query}»" not in error for query in QUERIES[:-1])

    # A deleted response names its query and the file to restore.
    parse_file.unlink()
    error = replay_error()
    assert f"«{QUERIES[-1]}»" in error and f"responses/{parse_file.name}" in error
    parse_file.write_bytes(content)

    # A recording interrupted before the last query names that query.
    interrupted = json.loads(original)
    interrupted["queries"] = interrupted["queries"][:-1]
    interrupted["complete"] = False
    manifest.write_text(json.dumps(interrupted, ensure_ascii=False), encoding="utf-8")
    error = replay_error()
    assert f"«{QUERIES[-1]}»: Нет завершённой записи запроса." in error
    manifest.write_bytes(original)

    # A query list with a query that was never recorded names it before any search runs.
    novel = "Синтетический редактор открыток для школьной ярмарки"
    changed = tmp_path / "changed-queries.txt"
    changed.write_text("\n".join([*QUERIES[:2], novel]) + "\n", encoding="utf-8")
    seen, _ = runs
    seen.clear()
    code = demo.main(["--mode", "replay", *args[:2], "--queries", str(changed), *args[4:]])
    assert code == 1
    error = capsys.readouterr().err
    assert f"«{novel}»" in error and f"«{QUERIES[0]}»" not in error
    assert seen == []

    assert demo.main(["--mode", "replay", *args]) == 0
    assert manifest.read_bytes() == original
    assert not network


class FirstJudgeFails(StubProvider):
    """The first judge request fails as a live timeout would; later ones are answered."""

    def complete_json(self, *, system, user, schema, timeout_s):
        if schema != TASK_RECORD_JSON_SCHEMA and all(kind != "judge" for kind, _ in self.calls):
            self.calls.append(("judge", timeout_s))
            raise LLMError("LLM request timed out")
        return super().complete_json(system=system, user=user, schema=schema, timeout_s=timeout_s)


@pytest.mark.parametrize("cut", ["judge-skipped", "judge-timed-out"])
def test_record_stores_the_pass_that_replay_reproduces(
    demo_files, runs, network, monkeypatch, capsys, cut
):
    """A live pass a failed call cut short is answered again until it runs from the files.

    The wall budget cuts no pass: record runs the agent in deterministic mode.
    """
    demo, args, out = demo_files
    seen, before = runs
    judge_min_s = loop.JUDGE_MIN_S
    stub = synthetic_stub()
    if cut == "judge-timed-out":
        stub = FirstJudgeFails(stub.record)
    else:

        def no_judge_budget_on_first_pass(query):
            first = all(result["query"] != query for result in seen)
            monkeypatch.setattr(loop, "JUDGE_MIN_S", 1e9 if first else judge_min_s)

        before.append(no_judge_budget_on_first_pass)
    use_stub(monkeypatch, stub)
    assert demo.main(["--mode", "record", *args]) == 0
    capsys.readouterr()
    rows = json.loads((out / "manifest.json").read_bytes())["queries"]
    assert all(row["usable"] for row in rows)
    first_pass = [row["recording_passes"][0] for row in rows[1:]]
    if cut == "judge-skipped":
        # No judge budget on the first pass skips nothing: parse and judge are live at once.
        assert first_pass == [p | {"live_calls": 2, "llm_calls": 2} for p in first_pass]
        live = [[p["live_calls"] for p in row["recording_passes"]] for row in rows[1:]]
        assert live == [[2, 0], [2, 0]]
    else:
        live = [[p["live_calls"] for p in row["recording_passes"]] for row in rows[1:]]
        assert live == [[2, 1, 0], [2, 0]]
    for row in rows[1:]:
        trace = row["result"]["trace"]
        assert trace["llm_calls"] == trace["cache_hits"] == 2
        assert not any("судья пропущен" in note or "не ответил" in note for note in trace["notes"])

    # Replay runs with the product's budget and every response already on disk.
    calls = len(stub.calls)
    before.clear()
    monkeypatch.setattr(loop, "JUDGE_MIN_S", judge_min_s)
    drop_provider(monkeypatch)
    seen.clear()
    assert demo.main(["--mode", "replay", *args]) == 0
    assert capsys.readouterr().err == ""
    assert [demo.buyer_outcome(r) for r in seen] == [demo.buyer_outcome(r["result"]) for r in rows]
    assert len(stub.calls) == calls
    assert not network
