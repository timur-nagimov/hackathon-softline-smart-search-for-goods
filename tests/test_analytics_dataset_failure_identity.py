"""Synthetic evaluator evidence: local IDs and display labels are not global identities."""

import hashlib
import json
import subprocess
import sys
from copy import deepcopy
from html import escape
from pathlib import Path

import pytest
from lxml import html

from search.analytics import render_report
from search.metrics import evaluate
from search.models import Product

ROOT = Path(__file__).resolve().parents[1]
PRODUCTS = [Product("group:synthetic-identity", "Synthetic identity control")]
LABEL_PAIRS = [
    ('<b>Я & "X"</b>', '&lt;b&gt;Я & "X"&lt;/b&gt;'),
    ("Caf\u00e9", "Cafe\u0301"),
    ('\u202e<b>архив & "ב"</b>\u202c', '\u202e&lt;b&gt;архив & "ב"&lt;/b&gt;\u202c'),
]


def _row(query, qid="reused-local-id", **extra):
    return {"query_id": qid, "query": query, "expected_product_keys": PRODUCTS[0].product_key,
            "expected_category": "", "intent": "task", "phenomenon": "natural|task",
            "answerable": True, **extra}


def _response(*, hit=False, intent="task"):
    return {"results": [{"product_key": PRODUCTS[0].product_key if hit else "group:other"}],
            "understanding": {"intent": intent}}


def _split(rows, rankings):
    systems = {name: evaluate(rows, rankings if name == "engine" else {})
               for name in ("naive", "website", "engine")}
    cases = [dict(row, systems={
        name: {"results": response["results"] if response else None,
               "predicted_intent": response["understanding"]["intent"] if response else None}
        for name in systems
        for response in [rankings.get(row["query_id"]) if name == "engine" else None]
    }) for row in rows]
    return {"systems": systems, "cases": cases, "population": "Synthetic identity tests only"}


def _metrics(entries):
    datasets = {}
    for dataset, split, data in entries:
        datasets.setdefault(dataset, {"splits": {}})["splits"][split] = data
    quality = {"datasets": datasets, "artifacts": {}}
    return {"schema_version": 1, "quality": quality}


def _render(metrics):
    before = deepcopy(metrics)
    report = render_report(PRODUCTS, metrics, source_population="synthetic")
    assert metrics == before
    doc = html.fromstring(report)
    assert not doc.xpath("//script|//img|//b|//*[@onerror]")
    return report, doc.xpath("//article[@class='failure']")


def _assert_case(article, dataset, split, query, qid="reused-local-id"):
    assert article.xpath("./h4")[0].text_content() == query
    assert article.xpath("./p")[0].text_content().startswith(f"{dataset} / {split}; {qid}.")


@pytest.mark.parametrize("labels", LABEL_PAIRS)
@pytest.mark.parametrize("reverse", [False, True])
@pytest.mark.parametrize("same_query", [False, True])
@pytest.mark.parametrize("splits", [("test", "test"), ("dev", "test")])
def test_a1_original_dataset_identity_survives_display_labels_and_order(
    labels, reverse, same_query, splits,
):
    queries = ['синтетический архив <A> & "Я"', 'синтетический архив <A> & "Я"'
               if same_query else "другой синтетический запрос אב"]
    entries = []
    for label, split, query in zip(labels, splits, queries, strict=True):
        row = _row(query)
        data = _split([row], {row["query_id"]: _response()})
        assert data["systems"]["engine"]["per_query"][row["query_id"]]["hit_at_1"] == 0
        entries.append((label, split, data))
    metrics = _metrics(entries[::-1] if reverse else entries)
    report, articles = _render(metrics)
    assert len(articles) == 2
    for label, split, query in zip(labels, splits, queries, strict=True):
        article, = [a for a in articles if a.xpath("./p")[0].text_content().startswith(
            f"{label} / {split};")]
        _assert_case(article, label, split, query)
        assert escape(label, quote=True) in report


def test_a2_duplicate_cases_stay_local_and_split_and_query_cases_remain_distinct():
    rows = [_row("первая задача"), _row("другая задача", "other-local-id"),
            _row("первая задача", "same-text-other-id")]
    data = _split(rows, {r["query_id"]: _response() for r in rows})
    data["cases"] += [deepcopy(data["cases"][0])] * 3
    metrics = _metrics([("v1", "dev", deepcopy(data)), ("v1", "test", data)])
    _, articles = _render(metrics)
    assert len(articles) == 6
    for split in ("test", "dev"):
        for row in rows:
            article, = [a for a in articles if a.xpath("./p")[0].text_content().startswith(
                f"v1 / {split}; {row['query_id']}.")]
            _assert_case(article, "v1", split, row["query"], row["query_id"])
    # All failure kinds/phenomena are equal here: retain test-before-dev ordering.
    assert [a.xpath("./p")[0].text_content().split(";")[0] for a in articles[:2]] == [
        "v1 / test", "v1 / dev"]


def test_a2_mixed_observation_and_intent_controls_keep_eligibility_and_coverage():
    rows = [_row(qid, qid) for qid in (
        "miss", "intent-only", "missing-prediction", "unobserved", "explicit-null",
        "no-answer", "missing-prediction-miss")]
    rows[5]["answerable"] = False
    rankings = {"miss": _response(), "intent-only": _response(hit=True, intent="product"),
                "missing-prediction": _response(hit=True, intent=None), "explicit-null": None,
                "no-answer": _response(), "missing-prediction-miss": _response(intent=None)}
    data = _split(rows, rankings)
    metrics = _metrics([("controls", "test", data)])
    _, articles = _render(metrics)
    assert {a.xpath("./h4")[0].text_content() for a in articles} == {
        "miss", "intent-only", "missing-prediction-miss"}
    engine = data["systems"]["engine"]["aggregate"]
    assert engine["counts"]["observed"] == 5
    assert engine["denominators"]["intent_accuracy"] == 3
    assert engine["denominators"]["hit_at_1"] == 4
    intent_article, = [a for a in articles if a.xpath("./h4")[0].text == "intent-only"]
    assert "Ошибка намерения" in intent_article.text_content()
    assert "1.0000" in intent_article.text_content()
    miss_article, = [a for a in articles if a.xpath("./h4")[0].text == "missing-prediction-miss"]
    assert "Ошибка намерения" not in miss_article.text_content()


def test_a2_twenty_case_limit_still_reserves_cross_dataset_intent_failure():
    rows = [_row(f"miss {i}", f"local-{i}") for i in range(24)]
    data = _split(rows, {r["query_id"]: _response() for r in rows})
    intent = _row("separate dataset intent-only", rows[0]["query_id"])
    control = _split([intent], {intent["query_id"]: _response(hit=True, intent="product")})
    _, articles = _render(_metrics([("v1", "test", data), ("secondary", "test", control)]))
    assert len(articles) == 20
    _assert_case(articles[0], "v1", "test", rows[0]["query"], rows[0]["query_id"])
    _assert_case(articles[1], "secondary", "test", intent["query"], intent["query_id"])


def test_a1_a2_cli_preserves_inputs_public_sources_and_index_binding(tmp_path):
    entries = []
    for i, label in enumerate(reversed(LABEL_PAIRS[0])):
        row = _row(f"CLI synthetic miss {i}")
        entries.append((label, "test", _split([row], {row["query_id"]: _response()})))
    metrics = _metrics(entries)
    index = tmp_path / "products.json"
    index.write_text(json.dumps([p.to_dict() for p in PRODUCTS]), encoding="utf-8")
    product_hash = hashlib.sha256(index.read_bytes()).hexdigest()
    metrics["quality"]["artifacts"][str(index)] = {"sha256": product_hash}
    metrics["quality_sha256"] = hashlib.sha256(
        json.dumps(metrics["quality"], sort_keys=True).encode()).hexdigest()
    measurements = tmp_path / "metrics.json"
    measurements.write_text(json.dumps(metrics, ensure_ascii=False), encoding="utf-8")
    protected = [index, measurements, *sorted((ROOT / "data/eval").glob("*")),
                 *sorted((ROOT / "reports").glob("*"))]
    before = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in protected if p.is_file()}
    output = tmp_path / "report.html"
    command = [sys.executable, "-m", "search.analytics", "--index", str(index),
               "--metrics", str(measurements), "--output", str(output),
               "--source-population", "synthetic"]
    result = subprocess.run(command, cwd=tmp_path, capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stderr
    report = output.read_text(encoding="utf-8")
    articles = html.fromstring(report).xpath("//article[@class='failure']")
    assert len(articles) == 2
    for article, (label, split, data) in zip(articles, entries, strict=True):
        _assert_case(article, label, split, data["cases"][0]["query"])
    assert all(value in report for value in (product_hash, before[measurements],
                                           metrics["quality_sha256"]))
    assert {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in before} == before
    # The CLI must still reject an index unrelated to the evaluator's source binding.
    unrelated = tmp_path / "unrelated" / "products.json"
    unrelated.parent.mkdir()
    unrelated.write_text("[]", encoding="utf-8")
    rejected = tmp_path / "rejected.html"
    command[command.index(str(index))] = str(unrelated)
    command[command.index(str(output))] = str(rejected)
    result = subprocess.run(command, cwd=tmp_path, capture_output=True, text=True, timeout=30)
    assert result.returncode != 0
    assert "differs from report index" in result.stderr
    assert not rejected.exists()
    assert {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in before} == before
