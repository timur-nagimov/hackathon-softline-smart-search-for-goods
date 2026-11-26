"""Tiny synthetic label audit; independent literal DOM/count oracles (T-1365)."""

import json
import subprocess
import sys
from copy import deepcopy
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

import pytest
from lxml import html

from search.analytics import render_report
from search.event_analytics import build_report, render_html
from search.events import build_event
from search.metrics import evaluate
from search.models import Product

LABELS = ['<b>Я & "X"</b>', '&lt;b&gt;Я & "X"&lt;/b&gt;', 'é', 'e\u0301']
SECTIONS = ['catalog', 'queries', 'failures', 'recommendations', 'financial']


def event(number, query, source="mock"):
    response = {
        "query": query, "understanding": {
            "intent": "product", "mechanisms": [query, query],
            "constraints": {"version": "5"}},
        "relevant_count": 1, "results": [
            {"product_key": "group:" + query, "relevant": True,
             "constraint_status": {"version": "unknown"}},
            {"product_key": "padding:" + query, "relevant": False,
             "constraint_status": {"version": "conflict"}}]}
    result = build_event(query, response, number, context={"source": source},
                         now=datetime(2026, 11, 27, tzinfo=UTC))
    result["event_id"] = str(UUID(int=number))
    return result


def event_input():
    # Repeated text represents two real synthetic observations, not UUID retries.
    return [event(i + 1, label) for i, label in enumerate([*LABELS, LABELS[0]])] + [
        event(6, LABELS[0], "offline_evaluation")]


def write_events(path, events):
    path.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in events),
                    encoding="utf-8")


def inert_document(output):
    doc = html.fromstring(output)
    assert not doc.xpath("//script|//b|//img|//iframe|//object|//*[@onerror]|//*[@onload]")
    return doc


def test_a1_entity_unicode_and_repeated_labels_remain_distinct(tmp_path):
    events = event_input()
    before = deepcopy(events)
    path = tmp_path / "events.jsonl"
    write_events(path, events)
    original = path.read_bytes()
    report = build_report(path)
    group = report["sources"]["mock"]
    assert report["valid_event_count"] == 6
    expected = [{"value": LABELS[0], "count": 2}] + [
        {"value": label, "count": 1} for label in sorted(LABELS[1:])]
    assert group["top_queries"] == expected
    # Mechanisms count once per event even when repeated inside that event.
    assert group["mechanisms"] == expected
    assert group["event_count"] == 5
    assert group["clusters"]["constraint_unknown"]["event_count"] == 5
    assert group["clusters"]["constraint_conflict"]["event_count"] == 0
    assert group["source_catalog_gaps"] == [
        {"target": "group:" + label, "requirement": "version", "status": "unknown",
         "observations": 2 if label == LABELS[0] else 1} for label in sorted(LABELS)]
    assert report["sources"]["offline_evaluation"]["top_queries"] == [expected[0] | {"count": 1}]
    assert report["sources"]["observed_traffic"]["event_count"] == 0
    doc = inert_document(render_html(report))
    section, = doc.xpath("//section[h2='Source: mock']")
    table, = section.xpath("./table[1]")
    assert [[c.text_content() for c in row.xpath('./td')]
            for row in table.xpath('./tbody/tr')] == [[r['value'], str(r['count'])]
                                                     for r in expected]
    assert report["cost"]["status"] == "unavailable"
    assert "revenue" not in report and "users" not in report
    assert events == before and path.read_bytes() == original


@pytest.mark.parametrize("corruption", ["missing_status", "contradictory_target", "absent_count"])
def test_a2_corrupted_outcomes_cannot_contribute_label_counts(tmp_path, corruption):
    good = event(1, LABELS[0])
    bad = event(2, LABELS[1])
    if corruption == "missing_status":
        bad["result_observations"][0]["constraint_status"] = {}
    elif corruption == "contradictory_target":
        bad["explicit_constraints"]["unavailable_identity"] = LABELS[1]
        bad["missing_targets"] = [LABELS[1]]  # Contradicts positive relevant_count.
    else:
        del bad["actual_relevant_count"]
    path = tmp_path / "events.jsonl"
    write_events(path, [good, bad])
    original = path.read_bytes()
    report = build_report(path)
    assert report["status"] == "partial"
    assert report["valid_event_count"] == 1
    assert report["diagnostics"]["issues"] == [{"line": 2, "kind": "malformed"}]
    assert report["sources"]["mock"]["top_queries"] == [{"value": LABELS[0], "count": 1}]
    assert LABELS[1] not in inert_document(render_html(report)).text_content()
    assert path.read_bytes() == original


def query_metrics(*, same_id=False):
    datasets = {}
    for n, label in enumerate(LABELS[:2]):
        qid = "reused-local-id" if same_id else f"id-{n}"
        row = {"query_id": qid, "query": label, "expected_product_keys": "group:synthetic",
               "intent": "product", "phenomenon": "natural|" + label + "|" + label,
               "answerable": True}
        response = {"results": [], "understanding": {"intent": "product"}}
        systems = {name: evaluate([row], {qid: response} if name == "engine" else {})
                   for name in ("engine", "naive", "website")}
        case = dict(row, systems={"engine": response})
        datasets[label] = {"splits": {"test": {"systems": systems, "cases": [case],
                                               "population": "Synthetic T-1365 only"}}}
    return {"schema_version": 1, "quality": {"datasets": datasets}}


def query_document(metrics):
    before = deepcopy(metrics)
    output = render_report([Product("group:synthetic", LABELS[0])], metrics,
                           source_population="synthetic")
    assert metrics == before
    doc = inert_document(output)
    assert doc.xpath('//section/@id') == SECTIONS
    assert doc.xpath('//nav/a/@href') == ['#' + key for key in SECTIONS]
    assert len(set(doc.xpath('//*[@id]/@id'))) == len(doc.xpath('//*[@id]/@id'))
    query = doc.get_element_by_id('queries')
    assert query.xpath('./h3/text()') == [label + ' / test' for label in LABELS[:2]]
    for table, label in zip(query.xpath(".//table[thead/tr/th='Явление в корпусе']"),
                            LABELS[:2], strict=True):
        assert [[c.text_content() for c in row.xpath('./td')]
                for row in table.xpath('./tbody/tr')] == [[label, '1'], ['natural', '1']]
    model = next(json.loads(p.text_content()) for p in doc.xpath('//pre')
                 if 'financial_scenario_model' in p.text_content())
    assert model['assumptions']['measured_order_data_available'] is False
    assert model['prices']['mean'] is None
    return doc


def test_a1_dataset_labels_do_not_merge_failure_examples():
    doc = query_document(query_metrics())
    assert doc.xpath("//article[@class='failure']/h4/text()") == LABELS[:2]


def test_a1_reused_local_query_id_does_not_merge_distinct_dataset_cases():
    doc = query_document(query_metrics(same_id=True))
    # Dataset plus split plus local ID identifies a case; these queries differ.
    assert doc.xpath("//article[@class='failure']/h4/text()") == LABELS[:2]


def test_a2_event_cli_outputs_and_preserves_source(tmp_path):
    path = tmp_path / 'events.jsonl'
    write_events(path, event_input())
    original = path.read_bytes()
    output, machine = tmp_path / 'events.html', tmp_path / 'report.json'
    command = [sys.executable, '-m', 'search.event_analytics', '--events', str(path),
               '--output', str(output), '--json-output', str(machine)]
    result = subprocess.run(command, cwd=tmp_path, capture_output=True, text=True, timeout=20)
    assert result.returncode == 0, result.stderr
    assert result.stdout == (
        'available: 6 valid events; 0 malformed lines; 0 conflicting event IDs\n')
    assert json.loads(machine.read_text()) == build_report(path)
    assert output.read_text() == render_html(build_report(path))
    inert_document(output.read_text())
    assert path.read_bytes() == original


if __name__ == '__main__':
    # Bounded reproducer prints complete public results, including standalone HTML.
    import tempfile

    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / 'events.jsonl'
        events = event_input()
        write_events(path, events)
        observed = build_report(path)
        outputs = {"events_input": events, "events_report": observed,
                   "events_html": render_html(observed)}
        for corruption in ('missing_status', 'contradictory_target', 'absent_count'):
            good, bad = event(1, LABELS[0]), event(2, LABELS[1])
            if corruption == 'missing_status':
                bad['result_observations'][0]['constraint_status'] = {}
            elif corruption == 'contradictory_target':
                bad['explicit_constraints']['unavailable_identity'] = LABELS[1]
                bad['missing_targets'] = [LABELS[1]]
            else:
                del bad['actual_relevant_count']
            write_events(path, [good, bad])
            observed = build_report(path)
            outputs[corruption] = {"input": [good, bad], "report": observed,
                                   "html": render_html(observed)}
        for same_id in (False, True):
            metrics = query_metrics(same_id=same_id)
            outputs[f"query_same_id_{same_id}"] = {
                "input": metrics,
                "html": render_report([Product('group:synthetic', LABELS[0])], metrics,
                                      source_population='synthetic')}
        print(json.dumps(outputs, ensure_ascii=False, indent=2))
