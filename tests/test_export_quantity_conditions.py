"""Genuine CLI quantity evidence and explicitly synthetic hostile-note controls."""

import hashlib
import json
import subprocess
import sys
from copy import deepcopy
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from lxml import etree, html

from search.api import create_app
from search.build import build_index, load_products
from search.export_session import build_session, render_session
from search.models import Product, Variant

FIXTURE = Path(__file__).parent / "fixtures/feed_sample.xml"


@pytest.fixture(scope="module")
def genuine_index(tmp_path_factory):
    index = tmp_path_factory.mktemp("quantity-index")
    build_index(FIXTURE, index)
    return index


def cli(index, *args):
    return subprocess.run(
        [sys.executable, "-m", "search.export_session", "--index", str(index), *map(str, args)],
        capture_output=True, text=True, timeout=60,
    )


def test_a1_genuine_cli_quantity_terms_and_complete_payload(genuine_index, tmp_path):
    output, snapshot = tmp_path / "quantity.html", tmp_path / "quantity.json"
    queries = ["Kaspersky Security for xSP", "ContentReader PDF 15 Business"]
    result = cli(genuine_index, "--query", queries[0], "--query", queries[1],
                 "--output", output, "--json-output", snapshot)
    assert result.returncode == 0, result.stderr
    session = json.loads(snapshot.read_text())
    original = deepcopy(session)
    rendered = html.fromstring(render_session(session))
    document = html.fromstring(output.read_text())
    # JSON sorts mapping keys; the file-hash list can change order after reload.
    assert [etree.tostring(s) for s in rendered.xpath("//main/section")] == [
        etree.tostring(s) for s in document.xpath("//main/section")]
    assert session == original
    assert session["source"] == build_session(
        queries, load_products(genuine_index), genuine_index)["source"]
    for path, digest in session["source"]["file_sha256"].items():
        assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == digest
    assert session["source"]["build_metadata"]["source_sha256"] == hashlib.sha256(
        FIXTURE.read_bytes()).hexdigest()
    source_xml = etree.parse(str(FIXTURE))
    expected = [("group:3655", "3574", 1054.17, "Кол-во от 100 до 149 шт. "),
                ("group:205525", "324024", 13566.0, "Кол-во от 3 до 10 шт. ")]
    with TestClient(create_app(index_dir=genuine_index)) as client:
        for entry, section, (key, sku, price, note) in zip(
                session["queries"], document.xpath("//main/section"), expected, strict=True):
            api = client.get("/search", params={"q": entry["query"]}).json()
            api.pop("catalog")
            assert entry["response"] == api
            card = entry["response"]["results"][0]
            assert (card["product_key"], card["selected_sku"], card["price"]) == (key, sku, price)
            variant = next(v for v in card["variants"] if v["sku"] == sku)
            notes = source_xml.xpath(f'//offer[@id="{sku}"]/sales_notes/text()')
            assert notes == [note] == variant["raw_fields"]["fields"]["sales_notes"]
            article = section.xpath(".//article")[0]
            price_element = article.xpath('.//p[@class="price"]')[0]
            assert price_element.text == f"{price:g} RUR"
            condition = price_element.getnext()
            assert condition.get("class") == "quantity-condition"
            assert condition.xpath("./span/text()") == notes
            assert f"Выбранный SKU: {sku}" in article.text_content()


def synthetic_session(notes, price=23.123456789, currency="XTS<&"):
    """Synthetic notes, currency and prices are controls, not catalogue evidence."""
    target_fields = {} if notes is None else {"sales_notes": notes}
    product = Product("group:synthetic-quantity", "SYNTHETIC Indigo Quantity", variants=[
        Variant("foreign", "SYNTHETIC foreign", "https://example.invalid/foreign", price=99,
                raw_fields={"fields": {"sales_notes": ["FOREIGN SKU TERMS"]}}),
        Variant("chosen", "SYNTHETIC chosen", "https://example.invalid/chosen", price=price,
                currency=currency, raw_fields={"fields": target_fields}),
    ], raw_fields={"fields": {"sales_notes": ["FOREIGN PRODUCT TERMS"]}})
    # Unknown selected price is still selected by the real assembly on a one-SKU catalogue.
    if price is None:
        product.variants = product.variants[1:]
    session = build_session([product.name], [product])
    card = session["queries"][0]["response"]["results"][0]
    assert card["selected_sku"] == "chosen"
    return session, card


def test_a2_multiple_hostile_notes_are_verbatim_ordered_text_for_selected_sku():
    notes = ['  От 7 до 11 шт. & "условия"  ', '<script>alert("x")</script>',
             '<img src=x onerror="alert(1)"><a href="javascript:x">условия</a>',
             "первая строка\nвторая строка", "От 7 до 11 шт.", "От 7 до 11 шт."]
    session, card = synthetic_session(["", " \t", " N/A ", *notes, "не указано"])
    card["badges"] = [{"label": "SYNTHETIC badge", "conditions": "BADGE TERMS"}]
    session["queries"][0]["response"]["recommendations"] = [deepcopy(card)]
    before = deepcopy(session)
    document = html.fromstring(render_session(session))
    assert session == before
    assert not document.xpath("//script|//img|//*[@onerror]")
    assert all(href.startswith("https://") for href in document.xpath("//a/@href"))
    for article in document.xpath("//article"):
        assert article.xpath('.//p[@class="quantity-condition"]/span/text()') == notes
        assert article.xpath('.//p[@class="price"]/text()') == ["23.123456789 XTS<&"]
        assert article.xpath('.//p[@class="badge"]/text()') == ["SYNTHETIC badge"]
        assert "BADGE TERMS" in article.text_content()
        assert "FOREIGN" not in article.text_content()
        assert "Выбранный SKU: chosen" in article.text_content()


@pytest.mark.parametrize("notes", [
    None, [], ["", " \t\n"], [None, 7, {}, []], "not a list",
    ["-", "–", "—", " N/a ", "Другое или отсутствует", "НЕ ОПРЕДЕЛЕНО",
     "не определен", "не определена", " не указано "],
])
def test_a2_missing_or_nontext_notes_do_not_invent_conditions(notes):
    session, _ = synthetic_session(notes)
    document = html.fromstring(render_session(session))
    assert not document.xpath('//p[@class="quantity-condition"]')
    assert "FOREIGN" not in document.text_content()
    assert document.xpath('//p[@class="price"]/text()') == ["23.123456789 XTS<&"]


def test_a2_missing_selected_sku_never_uses_foreign_notes():
    session, card = synthetic_session(["CHOSEN TERMS"])
    card["selected_sku"] = "absent"
    document = html.fromstring(render_session(session))
    assert not document.xpath('//p[@class="quantity-condition"]')
    assert "TERMS" not in document.text_content()


def test_a2_unknown_price_retains_only_source_terms_without_inference():
    session, card = synthetic_session(["Кол-во от 13 до 17 шт. "], price=None)
    before = deepcopy(card)
    document = html.fromstring(render_session(session))
    assert card == before and card["price"] is None
    assert document.xpath('//p[@class="price"]/text()') == ["Цена по запросу"]
    assert document.xpath('//p[@class="quantity-condition"]/span/text()') == [
        "Кол-во от 13 до 17 шт. "]
    assert not document.xpath('//p[@class="badge"]')
    assert not any(word in document.text_content() for word in ["Скидка", "Итого", "Бесплатно"])


@pytest.mark.parametrize("failure", ["input-output", "missing-parent", "same-output"])
def test_a2_quantity_cli_validation_preserves_inputs_and_existing_outputs(
        genuine_index, tmp_path, failure):
    output, snapshot = tmp_path / "quantity.html", tmp_path / "quantity.json"
    output.write_text("previous HTML")
    snapshot.write_text("previous JSON")
    catalog = genuine_index / "products.json"
    before = catalog.read_bytes()
    html_path = catalog if failure == "input-output" else output
    json_path = (tmp_path / "missing" / "quantity.json" if failure == "missing-parent"
                 else output if failure == "same-output" else snapshot)
    result = cli(genuine_index, "--query", "Kaspersky Security for xSP", "--output", html_path,
                 "--json-output", json_path)
    assert result.returncode == 2 and "Traceback" not in result.stderr
    assert output.read_text() == "previous HTML" and snapshot.read_text() == "previous JSON"
    assert catalog.read_bytes() == before
    assert {p.name for p in tmp_path.iterdir()} == {"quantity.html", "quantity.json"}


def test_a2_staging_failure_cleans_temporary_output(genuine_index, tmp_path, monkeypatch):
    import search.export_session as exporter

    output, snapshot = tmp_path / "quantity.html", tmp_path / "quantity.json"
    output.write_text("previous HTML")
    snapshot.write_text("previous JSON")
    original = exporter.tempfile.NamedTemporaryFile
    calls = 0

    def fail_second_staging(*args, **kwargs):
        nonlocal calls
        calls += 1
        if calls == 2:
            raise OSError("SYNTHETIC staging failure")
        return original(*args, **kwargs)

    monkeypatch.setattr(exporter.tempfile, "NamedTemporaryFile", fail_second_staging)
    monkeypatch.setattr(sys, "argv", ["export_session", "--index", str(genuine_index),
                                     "--query", "Kaspersky Security for xSP", "--output",
                                     str(output), "--json-output", str(snapshot)])
    with pytest.raises(SystemExit) as error:
        exporter.main()
    assert error.value.code == 2
    assert output.read_text() == "previous HTML" and snapshot.read_text() == "previous JSON"
    assert {p.name for p in tmp_path.iterdir()} == {"quantity.html", "quantity.json"}
