"""Real fixture/API equivalence and explicitly synthetic hostile export controls."""

import hashlib
import json
import sqlite3
import subprocess
import sys
from copy import deepcopy
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from lxml import html

from search.api import create_app
from search.build import build_index, load_products
from search.export_session import MAX_QUERIES, build_session, render_session
from search.models import Product, Variant

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/fixtures/feed_sample.xml"


@pytest.fixture(scope="module")
def genuine(tmp_path_factory):
    index = tmp_path_factory.mktemp("export-index")
    build_index(FIXTURE, index)
    return index, load_products(index)


def cli(index, *args):
    return subprocess.run(
        [sys.executable, "-m", "search.export_session", "--index", str(index), *map(str, args)],
        capture_output=True, text=True, timeout=60,
    )


def test_a1_cli_matches_assembled_search_and_hashes(genuine, tmp_path):
    index, products = genuine
    output, snapshot = tmp_path / "session.html", tmp_path / "session.json"
    queries = ["astra linux", "крипто про csp 5.0 на 2 года"]
    result = cli(index, "--query", queries[0], "--query", queries[1],
                 "--output", output, "--json-output", snapshot)
    assert result.returncode == 0, result.stderr
    session = json.loads(snapshot.read_text())
    assert session["schema_version"] == 1
    assert session["created_at"].endswith("+00:00")
    assert session["source"]["population"] == {"products": len(products), "variants": 2263}
    assert session["source"]["catalog_dates"] == ["2026-11-25 14:12"]
    assert session["source"]["build_metadata"]["source_sha256"] == hashlib.sha256(
        FIXTURE.read_bytes()).hexdigest()
    for path, digest in session["source"]["file_sha256"].items():
        assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == digest
    assert len(session["source"]["file_sha256"]) == 8
    with TestClient(create_app(index_dir=index)) as client:
        for observation in session["queries"]:
            actual = client.get("/search", params={"q": observation["query"]}).json()
            actual.pop("catalog")  # API-only population label; export has its own source scope.
            assert observation["response"] == actual
    first = session["queries"][0]["response"]
    assert first["recommendations"] and first["results"][0]["badges"]
    assert first["results"][0]["selected_sku"]
    document = html.fromstring(output.read_text())
    assert len(document.xpath("//article")) >= 20
    assert "не текущее предложение" in document.text_content()
    assert "Рекомендации" in document.text_content()
    assert "Версия: 5.0" in document.text_content()
    assert "Срок, месяцев: 24" in document.text_content()
    for entry in session["queries"]:
        for card in entry["response"]["results"]:
            assert card["name"] in document.text_content()
            assert card["selected_sku"] in document.text_content()
            assert card["url"] in document.xpath("//a/@href")


def test_a1_absent_identity_unknown_price_and_small_catalogue(genuine):
    index, products = genuine
    query = "Microsoft Office 2021 для дома и бизнеса на 7 пользователей"
    session = build_session([query], products, index)
    response = session["queries"][0]["response"]
    assert response["relevant_count"] == 0
    assert response["understanding"]["constraints"]["unavailable_identity"]
    document = html.fromstring(render_session(session))
    assert "unavailable_identity" not in document.text_content()
    assert "Пользователей: 7" in document.text_content()
    assert response["results"][0]["explanation"] in document.text_content()
    synthetic = Product("group:synthetic", "SYNTHETIC неизвестная цена", variants=[
        Variant("unknown", "SYNTHETIC SKU", "https://example.invalid/unknown")])
    small = build_session(["SYNTHETIC неизвестная цена"], [synthetic])
    assert len(small["queries"][0]["response"]["results"]) == 1
    assert small["queries"][0]["response"]["results"][0]["price"] is None
    assert "Цена по запросу" in render_session(small)
    assert "Дата каталога: не указана" in render_session(small)
    empty = build_session(["novel-absent-product"], [])
    assert empty["queries"][0]["response"]["results"] == []
    assert "результатов нет" in render_session(empty)


@pytest.mark.parametrize(("sku", "expected_amount"), [
    ("542027", "1100488"),
    ("542029", "1057007"),
    ("3574", "1054.17"),
    ("205735", "8315970.3"),
])
def test_a1_genuine_selected_prices_render_exact_plain_amounts(genuine, sku, expected_amount):
    _, products = genuine
    product = next(p for p in products if any(v.sku == sku for v in p.variants))
    session = build_session([product.name], [product])
    card = session["queries"][0]["response"]["results"][0]
    assert card["selected_sku"] == sku
    assert Decimal(str(card["price"])) == Decimal(expected_amount)
    document = html.fromstring(render_session(session))
    assert document.xpath('//p[@class="price"]/text()') == [expected_amount + " RUR"]


def test_a1_cli_server_and_fractional_prices_match_snapshot(genuine, tmp_path):
    index, _ = genuine
    output, snapshot = tmp_path / "prices.html", tmp_path / "prices.json"
    result = cli(index, "--query", "купить сервер", "--query", "Kaspersky Security for xSP",
                 "--query", "Kaspersky Threat Intelligence Аналитические отчеты об АРТ-угрозах",
                 "--output", output, "--json-output", snapshot)
    assert result.returncode == 0, result.stderr
    session = json.loads(snapshot.read_text())
    document = html.fromstring(output.read_text())
    observations = document.xpath("//main/section")
    selected_prices = {}
    for entry, section in zip(session["queries"], observations, strict=True):
        cards = entry["response"]["results"] + entry["response"]["recommendations"]
        articles = section.xpath('.//article')
        for card, article in zip(cards, articles, strict=True):
            text = article.xpath('.//p[@class="price"]/text()')[0]
            if card["price"] is None:
                assert text == "Цена по запросу"
                continue
            amount, _ = text.rsplit(" ", 1)
            assert "e" not in amount.lower()
            assert Decimal(amount) == Decimal(str(card["price"]))
            selected_prices[card["selected_sku"]] = amount
    assert selected_prices["542027"] == "1100488"
    assert selected_prices["542029"] == "1057007"
    assert selected_prices["3574"] == "1054.17"
    assert selected_prices["205735"] == "8315970.3"


def test_a1_pure_helpers_isolate_inputs_and_later_calls():
    product = Product("group:synthetic", "SYNTHETIC Indigo Desk", variants=[
        Variant("synthetic", "Indigo licence", "https://example.invalid/sku",
                params=[{"name": "Тип лицензии", "value": "новая", "unit": None}])])
    before = deepcopy(product.to_dict())
    session = build_session(["Indigo Desk"], [product])
    original = deepcopy(session)
    render_session(session)
    assert session == original
    session["queries"][0]["response"]["results"][0]["variants"][0]["params"][0]["value"] = "x"
    assert product.to_dict() == before
    again = build_session(["Indigo Desk"], [product])
    assert again["queries"] == original["queries"]


@pytest.mark.parametrize("unsafe", [
    "javascript:alert(1)", "data:text/html,<script>alert(1)</script>",
    "//evil.invalid/path", "file:///etc/passwd", "https://user:pass@evil.invalid/",
    "https://example.invalid/\nattack", "https://[", "https:\\evil.invalid",
])
def test_a2_hostile_content_is_text_and_unsafe_links_are_not_anchors(unsafe):
    hostile = '<script>window.exportInjected=1</script><img src=x onerror="alert(1)">'
    product = Product("group:synthetic", hostile, variants=[
        Variant("synthetic", hostile, unsafe)])
    session = build_session([hostile], [product])
    response = session["queries"][0]["response"]
    response["results"][0]["sources"] = [{"source": unsafe, "date": hostile}]
    response["results"][0]["badges"] = [{"label": hostile, "source": unsafe,
                                             "conditions": {"internal_secret": hostile}}]
    response["recommendations"] = [deepcopy(response["results"][0])]
    document = html.fromstring(render_session(session))
    assert not document.xpath("//script|//img|//*[@onerror]|//iframe|//object|//form")
    assert not document.xpath("//a")
    assert hostile in document.text_content()
    assert "internal_secret" not in document.text_content()
    assert document.xpath('//meta[@name="viewport"]')
    assert document.xpath('//meta[@http-equiv="Content-Security-Policy"]')
    assert "@media(max-width:480px)" in render_session(session)


@pytest.mark.parametrize("case", ["missing-index", "missing-query", "empty-query", "too-many",
                                  "invalid-json-output", "same-output", "input-output"])
def test_a2_cli_invalid_input_preserves_outputs(genuine, tmp_path, case):
    index, _ = genuine
    output = tmp_path / "existing.html"
    snapshot = tmp_path / "existing.json"
    output.write_text("existing HTML")
    snapshot.write_text("existing JSON")
    args = ["--query", "AnyDesk", "--output", output, "--json-output", snapshot]
    if case == "missing-index":
        index = tmp_path / "missing"
    elif case == "missing-query":
        args = args[2:]
    elif case == "empty-query":
        args[1] = "   "
    elif case == "too-many":
        args = ["--query", "AnyDesk"] * (MAX_QUERIES + 1) + args[2:]
    elif case == "invalid-json-output":
        args[-1] = tmp_path / "missing-parent" / "session.json"
    elif case == "same-output":
        args[-1] = output
    elif case == "input-output":
        args[3] = index / "products.json"
    result = cli(index, *args)
    assert result.returncode == 2
    assert result.stderr.strip() and "Traceback" not in result.stderr
    assert output.read_text() == "existing HTML"
    assert snapshot.read_text() == "existing JSON"
    assert load_products(genuine[0])


def test_a2_bad_sqlite_and_mismatched_catalogue_fail(genuine, tmp_path):
    index, products = genuine
    broken = tmp_path / "bad-index"
    broken.mkdir()
    (broken / "products.json").write_bytes((index / "products.json").read_bytes())
    (broken / "search.sqlite3").write_text("not sqlite")
    output = tmp_path / "existing.html"
    output.write_text("saved")
    result = cli(broken, "--query", "Indigo", "--output", output)
    assert result.returncode == 2 and "Traceback" not in result.stderr
    assert output.read_text() == "saved"
    with pytest.raises(ValueError, match="does not match"):
        build_session(["AnyDesk"], products[:-1], index)
    (broken / "search.sqlite3").unlink()
    with sqlite3.connect(broken / "search.sqlite3") as db:
        db.execute("CREATE VIRTUAL TABLE products_fts USING fts5("
                   "product_key,name,vendor,aliases,category,description)")
    with pytest.raises(ValueError, match="population"):
        build_session(["AnyDesk"], products, broken)


@pytest.mark.parametrize("malformed", ["{", "null", '{"bad": "shape"}', '[{}]'])
def test_a2_malformed_catalogue_exits_without_traceback_or_output_loss(tmp_path, malformed):
    index = tmp_path / "malformed"
    index.mkdir()
    (index / "products.json").write_text(malformed)
    (index / "search.sqlite3").write_text("unused invalid database")
    output = tmp_path / "existing.html"
    output.write_text("saved")
    result = cli(index, "--query", "Indigo Desk", "--output", output)
    assert result.returncode == 2 and "Traceback" not in result.stderr
    assert result.stderr.strip() and output.read_text() == "saved"


def test_a2_inputs_changed_during_export_are_rejected(genuine, tmp_path, monkeypatch):
    import search.export_session as exporter

    knowledge = tmp_path / "knowledge"
    knowledge.mkdir()
    aliases = knowledge / "aliases.yaml"
    aliases.write_text("schema_version: 1\nentries: []\n")
    real_search = exporter.search

    def changing_search(*args, **kwargs):
        response = real_search(*args, **kwargs)
        aliases.write_text("schema_version: 1\nentries: []\n# changed\n")
        return response

    monkeypatch.setattr(exporter, "search", changing_search)
    with pytest.raises(ValueError, match="inputs changed"):
        build_session(["AnyDesk"], genuine[1], knowledge_dir=knowledge)
