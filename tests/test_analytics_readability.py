"""Readable presentation through the renderer and actual analytics CLI."""

import json
import pickle
import re
import subprocess
import sys
from pathlib import Path

import pytest
from lxml import html

from search.agent.business import build_report
from search.analytics import render_report
from search.event_analytics import load_events
from search.feed import parse_feed

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def parsed_feed():
    # Only bytes and text are shared; parsing is the slow part (157 ms vs 26 ms CPU).
    products = parse_feed(ROOT / "tests/fixtures/feed_sample.xml")
    return pickle.dumps(products), json.dumps([p.to_dict() for p in products])


@pytest.fixture
def inputs(tmp_path, parsed_feed):
    snapshot, exported = parsed_feed
    # Every test gets its own objects, exactly as a fresh parse returns them.
    products = pickle.loads(snapshot)
    index = tmp_path / "products.json"
    index.write_text(exported)
    metrics = tmp_path / "metrics.json"
    metrics.write_text(json.dumps({"schema_version": 1, "quality": {"datasets": {}}}))
    command = [sys.executable, "-m", "search.analytics", "--index", str(index),
               "--metrics", str(metrics), "--source-population", "synthetic"]
    return products, index, metrics, command


def test_a1_real_metrics_and_fixture_are_readable(inputs):
    products, _, _, _ = inputs
    metrics = json.loads((ROOT / "reports/metrics.json").read_text())
    business = build_report(ROOT / "tests/fixtures/business_demo/events.jsonl", products)
    document = html.fromstring(render_report(products, metrics, business_report=business))
    for detail in document.xpath("//details"):
        detail.getparent().remove(detail)
    for cell in document.xpath("//td"):
        text = cell.text_content()
        if re.fullmatch(r"[\d\s.,%₽/…—–+-]+", text):
            assert not re.search(r"\d\.\d", text), text
        if "₽" in text and cell.getparent()[0].text_content() != "Медианная цена, RUB":
            assert not re.search(r"\d,\d", text), text
    median = document.xpath("//tr[td[1]='Медианная цена, RUB']/td[2]")
    assert [cell.text_content() for cell in median] == ["66 168,90 ₽"]


@pytest.mark.parametrize("value,target,passed", [
    (152 / 169, .90, False), (.90000000000001, .9, True),
    (.89999999999999, .9, False), (4.99999, 5, False),
])
def test_a1_threshold_difference_survives_rounding(inputs, value, target, passed):
    products, _, _, _ = inputs
    thresholds = {"recall_at_4": {"value": value, "target": target, "passed": passed}}
    metrics = {"schema_version": 1, "quality": {"datasets": {"synthetic": {"splits": {
        "test": {"systems": {"engine": {"aggregate": {"recall_at_4": value}}},
                 "thresholds": thresholds}}}}}}
    document = html.fromstring(render_report(products, metrics))
    row = document.xpath("//tr[td[1]='recall_at_4' and td[4]='%s']/td" % (
        "Пройден" if passed else "Не пройден"))[0:4]
    assert row[1].text != row[2].text
    assert "." not in row[1].text + row[2].text
    aggregate = document.xpath("//tr[td[1]='Наш поиск' and td[2]='recall_at_4']/td[3]")
    assert [cell.text for cell in aggregate] == [row[1].text]
    details = document.xpath("//details[summary='Покрытие сайта, сравнения и пороги']/pre")
    assert json.loads(details[0].text)["thresholds"] == thresholds


@pytest.mark.parametrize("contents,malformed", [
    ("\n\n  \n", 0), (" \t\r\n\t", 0), ("garbage\ngarbage\n", 2),
    ("\n  \ngarbage\n", 1), ("\u00a0\n\u2003\t", 0), ("\u00a0garbage\n", 1),
])
def test_a2_empty_and_unreadable_logs(tmp_path, inputs, contents, malformed):
    _, _, _, command = inputs
    events, output = tmp_path / "events.jsonl", tmp_path / "report.html"
    events.write_text(contents)
    result = subprocess.run([*command, "--events", str(events), "--output", str(output)],
                            capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    document = html.fromstring(output.read_text())
    group = document.get_element_by_id("business-agents")
    for detail in group.xpath(".//details"):
        detail.getparent().remove(detail)
    text = group.text_content()
    assert ("Нечитаемые строки лога" in text) == bool(malformed)
    assert ("не найдено читаемых событий" in text) == bool(malformed)
    assert ("Запишите JSONL" in text) == (not malformed)
    _, diagnostics = load_events(events)
    assert diagnostics["malformed_lines"] == malformed
    if contents == "\n  \ngarbage\n":
        assert diagnostics["issues"] == [{"line": 3, "kind": "malformed"}]


@pytest.mark.parametrize("source", [
    "metrics", "index", "index_directory", "index_metadata", "index_file_metadata",
])
@pytest.mark.parametrize("alias", ["same", "dot", "symlink", "hardlink"])
def test_a2_cli_preserves_inputs(tmp_path, inputs, source, alias):
    _, index, metrics, command = inputs
    original_path = metrics if source == "metrics" else index
    if source == "index_directory":
        directory = tmp_path / "index"
        directory.mkdir()
        index.rename(directory / "products.json")
        original_path = directory / "products.json"
        command[command.index("--index") + 1] = str(directory)
    elif source == "index_metadata":
        directory = tmp_path / "index"
        directory.mkdir()
        index.rename(directory / "products.json")
        original_path = directory / "metadata.json"
        original_path.write_text('{"source_population":"synthetic"}')
        command[command.index("--index") + 1] = str(directory)
    elif source == "index_file_metadata":
        original_path = index.parent / "metadata.json"
        original_path.write_text('{"source_population":"synthetic"}')
    original = original_path.read_bytes()
    output = original_path
    if alias == "dot":
        output = str(original_path.parent) + "/./" + original_path.name
    elif alias in {"symlink", "hardlink"}:
        output = tmp_path / "alias.json"
        if alias == "symlink":
            output.symlink_to(original_path)
        else:
            output.hardlink_to(original_path)
    result = subprocess.run([*command, "--output", str(output)], capture_output=True, text=True)
    assert result.returncode != 0
    assert f"--{source.split('_')[0]} and --output must be different files" in result.stderr
    assert original_path.read_bytes() == Path(output).read_bytes() == original
