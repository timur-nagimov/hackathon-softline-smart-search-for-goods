"""Russian report views over labelled synthetic observations; JSON stays unchanged."""

import hashlib
import json
import re
import subprocess
import sys
from copy import deepcopy
from datetime import UTC, datetime
from pathlib import Path

import pytest
from lxml import html

from search.agent.business import build_report, render_html
from search.analytics import _table, render_report
from search.events import append_event, build_event
from search.metrics import evaluate
from search.models import Product, Variant

ROOT = Path(__file__).resolve().parents[1]
# Product names, brands, metric/dataset identifiers and technical codes only.
LATIN_ALLOWLIST = {
    "Softline", "Kaspersky", "Small", "Office", "Security", "kasperski", "small", "ofice",
    "DEPO", "Race", "Rack", "SKU", "RUB", "RUR", "SPEC", "JSON", "JSONL", "UTC",
    "Hit", "Recall", "HTTP", "product", "natural", "test", "group", "cluster",
}


def _visible_nodes(document):
    # Closed evidence details and hidden pre blocks retain original machine JSON.
    return document.xpath(
        "//text()[not(ancestor::style) and not(ancestor::script) "
        "and not(ancestor::*[@hidden]) "
        "and not(ancestor::details and not(ancestor::summary))]"
    )


def _assert_russian(document):
    nodes = [node.strip() for node in _visible_nodes(document) if node.strip()]
    assert not {"None", "null", "nan"}.intersection(nodes)
    unexpected = {word for node in nodes for word in re.findall(r"\b[A-Za-z]{3,}\b", node)
                  if word not in LATIN_ALLOWLIST}
    assert not unexpected


@pytest.fixture
def inputs(tmp_path):
    products = [Product("group:3761", "Kaspersky Small Office Security", vendor="Kaspersky",
                        product_type="софт", variants=[
                            Variant("sku-1", "Kaspersky Small Office Security", 
                                    "https://example.org/product", price=100)])]
    events = tmp_path / "events.jsonl"
    for number, (query, success) in enumerate([
        ("неизвестное приложение", False), ("kasperski small ofice", True),
    ]):
        response = {"query": query, "understanding": {"intent": "product",
                    "mechanisms": [], "constraints": {}}, "results": [
                        {"product_key": "group:3761", "relevant": True,
                         "constraint_status": {}}] if success else [],
                    "relevant_count": int(success)}
        event = build_event(query, response, 7, context={"source": "mock"},
                            now=datetime(2026, 11, 27, 12, number, tzinfo=UTC))
        append_event(events, event)
    case = {"query_id": "q-1", "query": "неизвестное приложение",
            "expected_product_keys": "group:3761", "expected_category": "",
            "intent": "product", "phenomenon": "natural", "answerable": "true"}
    responses = {"naive": {"q-1": {"results": []}}, "website": {},
                 "engine": {"q-1": {"results": [{"product_key": "group:3761"}]}}}
    metrics = {"schema_version": 1, "quality": {"datasets": {"v1": {"splits": {
        "test": {"systems": {key: evaluate([case], rows) for key, rows in responses.items()},
                 "cases": [dict(case, systems={key: rows.get("q-1", {})
                                               for key, rows in responses.items()})]}
    }}}}}
    return products, events, metrics


def test_a1_both_cli_reports_are_russian_with_missing_cells(tmp_path, inputs):
    products, events, metrics = inputs
    index, measures = tmp_path / "products.json", tmp_path / "metrics.json"
    index.write_text(json.dumps([p.to_dict() for p in products]), encoding="utf-8")
    measures.write_text(json.dumps(metrics), encoding="utf-8")
    output = tmp_path / "analytics.html"
    commands = [
        ["search.analytics", "--metrics", str(measures), "--output", str(output)],
        ["search.agent.business", "--out", str(tmp_path / "business")],
    ]
    for command in commands:
        result = subprocess.run([sys.executable, "-m", *command, "--index", str(index),
                                 "--events", str(events)], capture_output=True, text=True)
        assert result.returncode == 0, result.stderr
    for path in (output, tmp_path / "business/business_agents.html"):
        document = html.fromstring(path.read_text(encoding="utf-8"))
        _assert_russian(document)
        assert "—" in _visible_nodes(document)
        assert "Предложение, нужна проверка человеком" in document.text_content()
        assert document.get("lang") == "ru"


@pytest.mark.parametrize("missing", [None, float("nan"), float("inf")])
def test_a1_missing_presentation_values(missing):
    document = html.fromstring(_table(["Значение"], [(missing,)]))
    assert document.xpath("//td/text()") == ["—"]


def test_a2_json_bytes_and_inputs_unchanged(inputs):
    products, events, metrics = inputs
    report = build_report(events, products)
    before = deepcopy((report, metrics, [p.to_dict() for p in products]))
    payload = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    # SHA-256 captured from the pre-localization build_report and CLI serialization.
    assert hashlib.sha256(payload.encode()).hexdigest() == "BASELINE"
    render_report(products, metrics, business_report=report)
    render_html(report)
    assert (report, metrics, [p.to_dict() for p in products]) == before
    assert json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n" == payload
