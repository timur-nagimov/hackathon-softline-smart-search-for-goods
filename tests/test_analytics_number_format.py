"""Display and CLI regressions using explicitly synthetic local inputs."""

import json
import re
import subprocess
import sys
from collections import Counter
from copy import deepcopy
from pathlib import Path

import pytest
from lxml import html

from search.agent.business import build_report
from search.analytics import render_report
from search.events import append_event, build_event
from search.feed import parse_feed

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def inputs(tmp_path):
    products = parse_feed(ROOT / "tests/fixtures/feed_sample.xml")
    index = tmp_path / "products.json"
    index.write_text(json.dumps([p.to_dict() for p in products]), encoding="utf-8")
    metrics = tmp_path / "metrics.json"
    metrics.write_text(json.dumps({"schema_version": 1, "quality": {"datasets": {}}}))
    command = [sys.executable, "-m", "search.analytics", "--index", str(index),
               "--metrics", str(metrics), "--source-population", "stratified_fixture"]
    return products, command


def money(value):
    # Independent expectation: Russian separator, two kopeck digits for fractions.
    rounded = round(value, 2)
    places = 0 if rounded == int(rounded) else 2
    return f"{rounded:,.{places}f}".replace(",", "\u202f").replace(".", ",") + " ₽"


def test_a1_fixture_display_and_exact_json(inputs):
    products, _ = inputs
    report = build_report(ROOT / "tests/fixtures/business_demo/events.jsonl", products)
    before = deepcopy(report)
    doc = html.fromstring(render_report(products, business_report=report))
    for section in ("financial", "business-ecom"):
        group = doc.get_element_by_id(section)
        payload = json.loads(group.xpath("./details/pre")[0].text_content())
        model = payload if section == "financial" else payload["baseline_model"]
        assert model == report["ecom"]["baseline_model"]
        values = dict((row[0].text_content(), row[1].text_content())
                      for row in group.xpath("./div/table[1]/tbody/tr"))
        mean_label = next(label for label in values if label.startswith("Средняя цена"))
        assert values[mean_label] == money(model["prices"]["mean"])
        assert "500" in values.values()
        assert "40,0%" in values.values()
        scenarios = group.xpath("./div[2]/table/tbody/tr")
        for row, scenario in zip(scenarios, model["scenarios"], strict=section == "financial"):
            revenue = scenario["modeled_incremental_revenue"]["period"]
            assert row[-1].text_content() == money(revenue["low"]) + " … " + money(revenue["high"])
    # JSON details deliberately retain precise source values and identifiers.
    for node in doc.xpath("//details"):
        node.getparent().remove(node)
    for cell in doc.xpath("//td"):
        text = cell.text_content()
        # Numeric display cells only: never rewrite product IDs, years, URLs or user text.
        if re.fullmatch(r"[\d\s.,%₽/…—–+-]+", text):
            assert not re.search(r"[.,]\d{3,}", text), text
            assert not re.search(r"\d{5,}", text), text
            assert not re.fullmatch(r"\d+\.0", text), text
    assert report == before


@pytest.mark.parametrize("alias", ["same", "dot", "symlink", "hardlink"])
def test_a2_input_output_collision_is_non_destructive(tmp_path, inputs, alias):
    _, command = inputs
    events = tmp_path / "events.jsonl"
    original = b'garbage\n{"x":1}\n'
    events.write_bytes(original)
    output = events
    if alias == "dot":
        output = str(tmp_path) + "/./events.jsonl"
    elif alias in {"symlink", "hardlink"}:
        output = tmp_path / "alias.jsonl"
        if alias == "symlink":
            output.symlink_to(events)
        else:
            output.hardlink_to(events)
    result = subprocess.run([*command, "--events", str(events), "--output", str(output)],
                            capture_output=True, text=True, cwd=tmp_path)
    assert result.returncode != 0
    assert "--events and --output must be different files" in result.stderr
    assert events.read_bytes() == original
    assert Path(output).read_bytes() == original


@pytest.mark.parametrize("contents,malformed", [("", 0), ('garbage\n{"x":1}\n', 2)])
def test_a2_unreadable_log_is_distinct_from_empty(tmp_path, inputs, contents, malformed):
    _, command = inputs
    events, output = tmp_path / "events.jsonl", tmp_path / "report.html"
    events.write_text(contents, encoding="utf-8")
    result = subprocess.run([*command, "--events", str(events), "--output", str(output)],
                            capture_output=True, text=True, cwd=tmp_path)
    assert result.returncode == 0, result.stderr
    doc = html.fromstring(output.read_text(encoding="utf-8"))
    group = doc.get_element_by_id("business-agents")
    for details in group.xpath(".//details"):
        details.getparent().remove(details)
    visible = group.text_content()
    assert ("Нечитаемые строки лога: 2" in visible) == bool(malformed)
    assert ("Запишите JSONL" in visible) == (not malformed)


def test_a2_ten_clusters_are_never_cut_in_middle(tmp_path, inputs):
    products, _ = inputs
    events = tmp_path / "events.jsonl"
    for number in range(10):
        query = f"synthetic absent application {number}"
        append_event(events, build_event(query, {"query": query, "results": [], "relevant_count": 0,
                     "understanding": {"intent": "product", "constraints": {},
                                       "mechanisms": []}}, 7,
                     context={"source": "fixture"}))
    report = build_report(events, products)
    assert len(report["ecom"]["top_cluster_scenarios"]) == 10
    doc = html.fromstring(render_report(products, business_report=report))
    group = doc.get_element_by_id("business-ecom")
    rows = group.xpath("./div[2]/table/tbody/tr")
    assert len(rows) == 18
    counts = Counter(row[0].text_content() for row in rows)
    expected = {row["cluster_id"]: len(row["model"]["scenarios"])
                for row in report["ecom"]["top_cluster_scenarios"]}
    expected["Базовый сценарий"] = len(report["ecom"]["baseline_model"]["scenarios"])
    assert all(count == expected[key] for key, count in counts.items())
    assert "Показано 18 из 33" in group.text_content()
    assert json.loads(group.xpath("./details/pre")[0].text_content()) == report["ecom"]
