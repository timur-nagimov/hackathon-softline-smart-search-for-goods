"""A synthetic one-SKU catalogue and three original queries; no provider traffic."""

import importlib
import json
import os
import socket

import pytest
from test_agent_loop import StubProvider, llm_record

from search import project_path
from search.agent import loop
from search.agent.contracts import TASK_RECORD_JSON_SCHEMA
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


@pytest.fixture
def demo(monkeypatch):
    monkeypatch.syspath_prepend(str(project_path(".")))
    for key in list(os.environ):
        if key.startswith("SEARCH_LLM_"):
            monkeypatch.delenv(key)
    return importlib.import_module("scripts.record_agent_demo")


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


def test_dry_run_lists_the_numbered_pitch_without_index(demo, tmp_path, monkeypatch, capsys):
    index = tmp_path / "nonexistent-index"
    out = tmp_path / "dry-run"
    monkeypatch.setenv("SEARCH_LLM_API_KEY", KEY)

    def forbid_live(*args, **kwargs):
        pytest.fail("dry-run attempted to construct a live provider")

    monkeypatch.setattr(OpenAICompatibleProvider, "__init__", forbid_live)
    assert demo.main(["--mode", "dry-run", "--index", str(index), "--out-dir", str(out)]) == 0
    captured = capsys.readouterr()
    assert KEY not in captured.out + captured.err
    plan = json.loads(captured.out)
    assert plan["configured"]["SEARCH_LLM_API_KEY"] is True
    assert plan["queries"] == [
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
    assert "сервер" not in plan["queries"]
    assert not index.exists()
    assert not out.exists()


def test_record_with_only_dummy_key_describes_required_configuration(
    demo,
    tmp_path,
    monkeypatch,
    capsys,
):
    monkeypatch.setenv("SEARCH_LLM_API_KEY", KEY)
    out = tmp_path / "recording"
    assert demo.main(["--mode", "record", "--index", str(tmp_path), "--out-dir", str(out)]) != 0
    captured = capsys.readouterr()
    assert KEY not in captured.out + captured.err
    assert "SEARCH_LLM_PROVIDER" in captured.err and "openai" in captured.err
    assert "url" in captured.err.lower()
    assert "модел" in captured.err.lower() or "model" in captured.err.lower()
    assert not list(out.glob("responses/*.json"))


def test_pitch_replacement_binds_family_to_row_13_and_flags_an_exact_card(demo):
    pitch = demo.pitch_rows()
    queries = [row[0] for row in pitch]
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


def test_record_then_replay_three_queries_offline(demo_files, monkeypatch, capsys):
    demo, args, out = demo_files
    stub = StubProvider(llm_record("product", [TITLE], family=TITLE, kind="software"))

    def synthetic_completion(self, **kwargs):
        return stub.complete_json(**kwargs)

    monkeypatch.setattr(OpenAICompatibleProvider, "complete_json", synthetic_completion)
    monkeypatch.setattr(loop, "WALL_BUDGET_S", 60.0)
    monkeypatch.setenv("SEARCH_LLM_PROVIDER", "openai")
    monkeypatch.setenv("SEARCH_LLM_URL", "https://example.invalid/v1")
    monkeypatch.setenv("SEARCH_LLM_MODEL", stub.model)
    monkeypatch.setenv("SEARCH_LLM_API_KEY", KEY)
    network = []

    def offline(*args, **kwargs):
        network.append(True)
        raise AssertionError("offline demo attempted a network connection")

    monkeypatch.setattr(socket, "getaddrinfo", offline)
    monkeypatch.setattr(socket.socket, "connect", offline)
    seen = []
    manifest = out / "manifest.json"
    initial_record = True

    def observe(*args, **kwargs):
        if initial_record and len(seen) == 1:
            checkpoint = json.loads(manifest.read_bytes())
            assert checkpoint["complete"] is False
            (finished,) = checkpoint["queries"]
            assert finished["query"] == QUERIES[0] and finished["result"] == seen[0]
        result = loop.agent_search(*args, **kwargs)
        seen.append(result.to_dict())
        return result

    monkeypatch.setattr(demo, "agent_search", observe)
    assert demo.main(["--mode", "record", *args]) == 0
    initial_record = False
    original = manifest.read_bytes()
    recording = json.loads(original)
    assert recording["complete"] and recording["model"] == stub.model
    assert recording["catalogue"]["complete"] is False
    rows = recording["queries"]
    assert [row["query"] for row in rows] == QUERIES
    assert [row["path"] for row in rows] == ["rules_fast_path", "llm", "llm"]
    assert [row["result"] for row in rows] == seen
    assert [r["query"] for r in seen] == QUERIES
    assert seen[0]["trace"]["llm_calls"] == 0
    assert [kind for kind, _ in stub.calls].count("parse") == 2
    expected_skus = [[card["selected_sku"] for card in r["cards"]] for r in seen]
    assert expected_skus == [[SKU], [SKU], [SKU]]
    responses = sorted((out / "responses").glob("*.json"))
    assert len(responses) == len(stub.calls)
    assert all(KEY not in file.read_text(encoding="utf-8") for file in [manifest, *responses])

    calls = len(stub.calls)
    seen.clear()
    assert demo.main(["--mode", "record", *args]) == 0
    assert len(stub.calls) == calls
    assert [r["query"] for r in seen] == QUERIES
    assert all(r["trace"]["cache_hits"] == r["trace"]["llm_calls"] > 0 for r in seen[1:])

    for key in ("PROVIDER", "URL", "MODEL", "API_KEY"):
        monkeypatch.delenv("SEARCH_LLM_" + key)
    seen.clear()
    assert demo.main(["--mode", "replay", *args]) == 0
    assert [r["query"] for r in seen] == QUERIES
    assert [[c["selected_sku"] for c in r["cards"]] for r in seen] == expected_skus
    assert seen[0]["trace"]["llm_calls"] == 0
    assert all(r["trace"]["cache_hits"] == r["trace"]["llm_calls"] > 0 for r in seen[1:])
    assert manifest.read_bytes() == original

    # A previous successful replay in this process must not mask a missing parse response.
    recorded_requests = {
        path: json.loads(path.read_text(encoding="utf-8"))["request"] for path in responses
    }
    (missing,) = [
        path
        for path, request in recorded_requests.items()
        if request["schema"] == TASK_RECORD_JSON_SCHEMA and QUERIES[-1] in request["user"]
    ]
    original_response = missing.read_bytes()
    altered = json.loads(original_response)
    altered["response"]["model"] = "different-synthetic-model"
    missing.write_text(json.dumps(altered), encoding="utf-8")
    capsys.readouterr()
    try:
        assert demo.main(["--mode", "replay", *args]) != 0
        assert QUERIES[-1] in capsys.readouterr().err
    finally:
        missing.write_bytes(original_response)
    missing.unlink()
    capsys.readouterr()
    assert demo.main(["--mode", "replay", *args]) != 0
    assert QUERIES[-1] in capsys.readouterr().err
    assert len(stub.calls) == calls
    assert not network
