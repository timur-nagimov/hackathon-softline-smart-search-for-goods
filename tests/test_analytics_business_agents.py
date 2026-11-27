"""Analytics CLI integration; all events and measurements here are synthetic."""

import json
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

import pytest
from lxml import html

from search.agent.business import PROPOSAL, build_report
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
    # Exact catalogue identity still yields a review proposal when the search failed.
    record(events, products[0].name)
    record(events, products[0].name.upper())
    record(events, PAYLOAD)
    record(events, products[0].name, [{"product_key": products[0].product_key,
                                      "relevant": True, "constraint_status": {}}])
    expected = build_report(events, products)
    assert expected["analyst"]["clusters"]
    assert expected["content_manager"]["alias_proposals"][0]["status"] == PROPOSAL
    assert expected["content_manager"]["catalogue_gaps"]
    assert expected["product_manager"]["fixture"]["event_count"] == 4
    output, doc = run_report(tmp_path, [*command, "--events", str(events)])
    for key in ("analyst", "content_manager", "product_manager", "ecom"):
        group = doc.get_element_by_id(f"business-{key}")
        assert group.xpath("./h3")
        assert json.loads(group.xpath("./pre")[0].text_content()) == expected[key]
    assert "проверки человеком" in doc.get_element_by_id("business-agents").text_content()
    assert expected["ecom"]["baseline_model"]["assumptions"]["searches_per_day"] == 500
    assert PAYLOAD not in output and "&lt;script&gt;" in output
    assert not doc.xpath("//script|//img|//iframe|//*[@onerror]")
    first = output
    assert run_report(tmp_path, [*command, "--events", str(events)])[0] == first


@pytest.mark.parametrize("mode", ["omitted", "missing", "empty", "invalid"])
def test_a2_unavailable_events_show_recording_instructions(tmp_path, inputs, mode):
    _, command = inputs
    events = tmp_path / "events.jsonl"
    if mode in {"empty", "invalid"}:
        events.write_text("broken\n" if mode == "invalid" else "", encoding="utf-8")
    if mode != "omitted":
        command = [*command, "--events", str(events)]
    _, doc = run_report(tmp_path, command)
    group = doc.get_element_by_id("business-agents").text_content()
    for instruction in ("Нет доступных событий", "JSONL", "search.events.build_event",
                        "search.events.append_event", "--events events.jsonl", "fixture"):
        assert instruction in group
    if mode == "invalid":
        assert '"malformed_lines": 1' in group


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
        "./pre")[0].text_content())
    assert demand["fixture"]["event_count"] == 1
