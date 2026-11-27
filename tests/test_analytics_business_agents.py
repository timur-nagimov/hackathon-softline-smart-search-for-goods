"""Analytics CLI integration; all events and measurements here are synthetic."""

import json
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

import pytest
from lxml import html

from search.agent.business import PROPOSAL, build_report
from search.event_analytics import load_events
from search.events import append_event, build_event
from search.feed import parse_feed

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL_SECTIONS = ["catalog", "queries", "failures", "recommendations", "financial"]
PAYLOAD = '<script>alert("business")</script><img src=x onerror="alert(1)">'


@pytest.fixture
def inputs(tmp_path):
    products = parse_feed(ROOT / "tests/fixtures/feed_sample.xml")
    index = tmp_path / "products.json"
    index.write_text(json.dumps([p.to_dict() for p in products]), encoding="utf-8")
    metrics = tmp_path / "metrics.json"
    metrics.write_text(json.dumps({"schema_version": 1, "quality": {"datasets": {}}}))
    command = [sys.executable, "-m", "search.analytics", "--index", str(index),
               "--metrics", str(metrics), "--output", str(tmp_path / "analytics.html"),
               "--source-population", "stratified_fixture"]
    return products, command


def run_report(tmp_path, command):
    result = subprocess.run(command, cwd=tmp_path, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    output = (tmp_path / "analytics.html").read_text(encoding="utf-8")
    doc = html.fromstring(output)
    assert doc.xpath("//section/@id") == ORIGINAL_SECTIONS
    assert doc.xpath("//nav/a/@href") == [f"#{key}" for key in ORIGINAL_SECTIONS]
    assert doc.xpath("//nav//a/@href") == [
        *(f"#{key}" for key in ORIGINAL_SECTIONS), "#business-agents"]
    assert doc.get_element_by_id("business-agents").xpath("./h2/text()") == [
        "Агенты для бизнеса"]
    return output, doc


def record(path, query, results=None):
    response = {"query": query, "understanding": {
        "intent": "product", "mechanisms": [], "constraints": {}},
        "results": results or [], "relevant_count": len(results or [])}
    append_event(path, build_event(query, response, 7, context={"source": "fixture"},
                                  now=datetime(2026, 11, 27, tzinfo=UTC)))


def test_a1_cli_four_business_outputs_and_escaped_text(tmp_path, inputs):
    products, command = inputs
    events = tmp_path / "events.jsonl"
    # Known names are suppressed; a novel typo still exercises proposal rendering.
    record(events, products[0].name)
    record(events, products[0].name.upper())
    record(events, "Adobe InCopi")
    record(events, PAYLOAD)
    record(events, products[0].name, [{"product_key": products[0].product_key,
                                      "relevant": True, "constraint_status": {}}])
    expected = build_report(events, products)
    assert expected["analyst"]["clusters"]
    proposals = expected["content_manager"]["alias_proposals"]
    assert len(proposals) == 1
    assert proposals[0]["query_term"] == "adobe incopi"
    assert proposals[0]["target_product_keys"] == [products[0].product_key]
    assert proposals[0]["status"] == PROPOSAL
    assert expected["content_manager"]["catalogue_gaps"]
    assert expected["product_manager"]["fixture"]["event_count"] == 5
    output, doc = run_report(tmp_path, [*command, "--events", str(events)])
    for key in ("analyst", "content_manager", "product_manager", "ecom"):
        group = doc.get_element_by_id(f"business-{key}")
        assert group.xpath("./h3")
        assert group.xpath(".//table/tbody/tr")
        assert not group.xpath("./pre|.//details[@open]")
        assert json.loads(group.xpath("./details/pre")[0].text_content()) == expected[key]
        assert doc.xpath(f"//a[@href='#business-{key}']")
    clusters = doc.get_element_by_id("business-analyst").xpath(".//tbody/tr")
    assert len(clusters) == len(expected["analyst"]["clusters"])
    assert PROPOSAL in doc.get_element_by_id("business-content_manager").text_content()
    assert "fixture" in doc.get_element_by_id("business-product_manager").text_content()
    assert "проверки человеком" in doc.get_element_by_id("business-agents").text_content()
    assert expected["ecom"]["baseline_model"]["assumptions"]["searches_per_day"] == 500
    assert PAYLOAD not in output and "&lt;script&gt;" in output
    assert not doc.xpath("//script|//img|//iframe|//*[@onerror]")
    first = output
    assert run_report(tmp_path, [*command, "--events", str(events)])[0] == first


@pytest.mark.parametrize("mode", ["omitted", "missing", "directory", "empty", "invalid"])
def test_a2_unavailable_events_show_recording_instructions(tmp_path, inputs, mode):
    _, command = inputs
    events = tmp_path / "events.jsonl"
    if mode in {"empty", "invalid"}:
        events.write_text("broken\n" if mode == "invalid" else "", encoding="utf-8")
    if mode == "directory":
        events.mkdir()
    if mode != "omitted":
        command = [*command, "--events", str(events)]
    if mode in {"missing", "directory"}:
        result = subprocess.run(command, cwd=tmp_path, capture_output=True, text=True)
        assert result.returncode != 0
        assert "--events" in result.stderr and str(events) in result.stderr
        assert "JSONL file" in result.stderr
        assert "Traceback" not in result.stderr
        assert not (tmp_path / "analytics.html").exists()
        return
    _, doc = run_report(tmp_path, command)
    group = doc.get_element_by_id("business-agents").text_content()
    if mode == "invalid":
        assert "Нечитаемые строки лога: 1" in group
        assert "Запишите JSONL" not in group
        assert '"malformed_lines": 1' in group
        return
    for instruction in ("Нет доступных событий", "JSONL", "search.events.build_event",
                        "search.events.append_event", "--events events.jsonl", "fixture"):
        assert instruction in group


def test_partial_events_keep_valid_observations_and_diagnostics(tmp_path, inputs):
    products, command = inputs
    events = tmp_path / "events.jsonl"
    record(events, products[0].name)
    with events.open("a", encoding="utf-8") as stream:
        stream.write("malformed\n")
    _, doc = run_report(tmp_path, [*command, "--events", str(events)])
    group = doc.get_element_by_id("business-agents").text_content()
    assert "partial" in group and '"malformed_lines": 1' in group
    demand = json.loads(doc.get_element_by_id("business-product_manager").xpath(
        "./details/pre")[0].text_content())
    assert demand["fixture"]["event_count"] == 1
    assert "Данные неполные" in group and "валидные уникальные" in group


@pytest.mark.parametrize("mode", ["missing", "file"])
def test_a2_invalid_knowledge_directory_names_configured_path(tmp_path, inputs, mode):
    products, command = inputs
    events = tmp_path / "events.jsonl"
    record(events, products[0].name)
    knowledge = tmp_path / "typo-knowledge"
    if mode == "file":
        knowledge.write_text("not a directory", encoding="utf-8")
    result = subprocess.run([*command, "--events", str(events), "--knowledge", str(knowledge)],
                            cwd=tmp_path, capture_output=True, text=True)
    assert result.returncode != 0
    assert "--knowledge" in result.stderr and str(knowledge) in result.stderr
    assert "knowledge directory" in result.stderr
    assert "Traceback" not in result.stderr
    assert not (tmp_path / "analytics.html").exists()


def test_a1_large_ecom_payload_is_collapsed_and_overviews_are_bounded(tmp_path, inputs):
    products, command = inputs
    events = tmp_path / "events.jsonl"
    # Distinct failures exercise the ten allocated models and a >20KB raw e-com output.
    for number in range(30):
        record(events, f"synthetic missing identity {number:04d} {PAYLOAD}")
    expected = build_report(events, products)
    assert len(json.dumps(expected["ecom"], ensure_ascii=False)) > 20000
    _, doc = run_report(tmp_path, [*command, "--events", str(events)])
    business = doc.get_element_by_id("business-agents")
    assert not business.xpath(".//pre[not(ancestor::details)]|.//details[@open]")
    for key in ("analyst", "content_manager", "product_manager", "ecom"):
        group = doc.get_element_by_id(f"business-{key}")
        assert json.loads(group.xpath("./details/pre")[0].text_content()) == expected[key]
        for table in group.xpath(".//table"):
            assert len(table.xpath("./tbody/tr")) <= 20
    ecom = doc.get_element_by_id("business-ecom")
    assert "Показано 18 из 33" in ecom.text_content()
    assert ecom.xpath(".//td[text()='Базовый сценарий']")
    assert ecom.xpath(".//td[text()='fixture']")
    assert not doc.xpath("//script|//img|//iframe|//*[@onerror]")


def test_a2_committed_synthetic_log_validates_and_reproduces_cli(tmp_path, inputs):
    products, command = inputs
    events = ROOT / "tests/fixtures/business_demo/events.jsonl"
    records, diagnostics = load_events(events)
    assert diagnostics["input_status"] == "available"
    assert diagnostics["lines"] == len(records) > 0
    assert not any(diagnostics[key] for key in (
        "malformed_lines", "duplicate_events", "conflicting_event_ids"))
    assert {r["context"]["source"] for r in records} == {"fixture", "mock"}
    expected = build_report(events, products)
    assert expected["analyst"]["clusters"]
    assert expected["content_manager"]["alias_proposals"] == []
    assert expected["content_manager"]["catalogue_gaps"]
    assert set(expected["product_manager"]) == {"fixture", "mock"}
    _, doc = run_report(tmp_path, [*command, "--events", str(events)])
    for key in ("analyst", "content_manager", "product_manager", "ecom"):
        assert json.loads(doc.get_element_by_id(f"business-{key}").xpath(
            "./details/pre")[0].text_content()) == expected[key]
