"""Intent diagnostics use evaluator evidence; synthetic queries never tune retrieval."""

import hashlib
import json
import subprocess
import sys
from copy import deepcopy
from pathlib import Path

import pytest
from lxml import html

from search.analytics import render_report
from search.metrics import evaluate
from search.models import Product

ROOT = Path(__file__).resolve().parents[1]
PRODUCTS = [Product("group:synthetic", "Synthetic backup product")]


def _row(qid="novel-intent-only", *, expected="task", phenomenon="task|natural"):
    return {"query_id": qid, "query": "защитить архивы филиала от потери",
            "expected_product_keys": "group:synthetic", "expected_category": "",
            "intent": expected, "phenomenon": phenomenon, "answerable": True}


def _response(intent="product", *, hit=True):
    return {"results": [{"product_key": "group:synthetic" if hit else "group:other"}],
            "understanding": {"intent": intent}}


def _metrics(rows, responses):
    systems = {name: evaluate(rows, responses.get(name, {}))
               for name in ("engine", "naive", "website")}
    cases = []
    for row in rows:
        evidence = {}
        for name in systems:
            response = responses.get(name, {}).get(row["query_id"])
            evidence[name] = {
                "results": None if response is None else response["results"],
                "predicted_intent": None if response is None else
                response.get("understanding", {}).get("intent"),
            }
        cases.append(dict(row, systems=evidence))
    quality = {"datasets": {"synthetic": {"splits": {"dev": {
        "systems": systems, "cases": cases, "population": "Synthetic tests only"}}}}}
    digest = hashlib.sha256(json.dumps(quality, sort_keys=True).encode()).hexdigest()
    return {"schema_version": 1, "quality": quality, "quality_sha256": digest}


def _document(metrics):
    return html.fromstring(render_report(PRODUCTS, metrics, source_population="synthetic"))


def _table_rows(node, header):
    return [[cell.text_content() for cell in row.xpath("./td")]
            for row in node.xpath(".//table[thead/tr/th=$header]/tbody/tr", header=header)]


def test_a1_novel_intent_only_error_has_distinct_expected_prediction_and_perfect_ranking():
    row = _row()
    metrics = _metrics([row], {"engine": {row["query_id"]: _response()}})
    before = deepcopy(metrics)
    doc = _document(metrics)
    articles = doc.xpath("//article[@class='failure']")
    assert len(articles) == 1
    assert ["Наш поиск", "task", "product", "Ошибка намерения"] in _table_rows(
        articles[0], "Ожидаемое намерение")
    assert ["Наш поиск", "1,00", "1,00", "1", "измерено"] in _table_rows(
        articles[0], "Hit@1")
    assert "Цель найдена на первой позиции." in articles[0].text_content()
    assert "не доказывает причинность" in articles[0].text_content()
    for tag in ("task", "natural"):
        assert [tag, "Наш поиск", "1,00", "1,00", "1", "1", "0,00",
                "0 / 1", "1", "0", "1,00"] in _table_rows(doc, "Точность намерения")
    assert metrics == before
    assert metrics["quality_sha256"] in doc.text_content()


def test_a1_published_dev_task_zero_of_four_is_visible_without_changing_inputs():
    source = ROOT / "reports/metrics.json"
    source_before = source.read_bytes()
    metrics = json.loads(source_before)
    dev = metrics["quality"]["datasets"]["v1"]["splits"]["dev"]
    # Use existing dev evidence only, with no ranking run or held-out tuning.
    metrics["quality"]["datasets"] = {"v1": {"splits": {"dev": dev}}}
    before = deepcopy(metrics)
    doc = _document(metrics)
    task = next(row for row in _table_rows(doc, "Точность намерения")
                if row[:2] == ["task", "Наш поиск"])
    assert task[6:] == ["0,00", "0 / 4", "4", "0", "1,00"]
    article = next(a for a in doc.xpath("//article[@class='failure']")
                   if "q-4338e0419ce90e66" in a.text_content())
    case = next(case for case in dev["cases"] if case["query_id"] == "q-4338e0419ce90e66")
    record = dev["systems"]["engine"]["per_query"][case["query_id"]]
    expected = record["expected_intent"]
    predicted = case["systems"]["engine"]["predicted_intent"]
    assert expected == case["intent"] == "task" and predicted and predicted != expected
    assert record["intent_accuracy"] == 0 and record["observed"] is True
    assert ["Наш поиск", expected, predicted, "Ошибка намерения"] in _table_rows(
        article, "Ожидаемое намерение")
    assert record["hit_at_1"] == record["recall_at_4"] == 1
    assert ["Наш поиск", f"{record['hit_at_1']:.2f}".replace(".", ","),
            f"{record['recall_at_4']:.2f}".replace(".", ","),
            str(record["result_count"]), "измерено"] in _table_rows(
        article, "Hit@1")
    assert metrics == before
    assert source.read_bytes() == source_before


def test_a1_intent_only_error_survives_twenty_example_limit():
    rows = [_row(f"relevance-{i}", expected="product", phenomenon=f"unique-{i}")
            for i in range(25)] + [_row()]
    rankings = {row["query_id"]: _response(hit=False) for row in rows[:-1]}
    rankings[rows[-1]["query_id"]] = _response()
    doc = _document(_metrics(rows, {"engine": rankings}))
    articles = doc.xpath("//article[@class='failure']")
    assert len(articles) == 20
    assert any("novel-intent-only" in article.text_content() for article in articles)


def test_a2_mixed_errors_missing_predictions_and_unavailable_site_have_measured_coverage():
    rows = [_row(qid) for qid in ("correct", "intent-only", "mixed", "missing", "unavailable")]
    rows.append(_row("unlabeled", expected=""))
    metrics = _metrics(rows, {"engine": {
        "correct": _response("task"), "intent-only": _response(),
        "mixed": _response(hit=False), "missing": _response(None),
        "unlabeled": _response(),
    }})
    doc = _document(metrics)
    articles = doc.xpath("//article[@class='failure']")
    assert len(articles) == 2
    assert all(any(f"; {qid}." in a.text_content() for a in articles)
               for qid in ("intent-only", "mixed"))
    assert all(["Сайт: кэш", "task", "Недоступно", "Недоступно"] in _table_rows(
        a, "Ожидаемое намерение") for a in articles)
    mixed = next(a for a in articles if "; mixed." in a.text_content())
    assert ["Наш поиск", "task", "product", "Ошибка намерения"] in _table_rows(
        mixed, "Ожидаемое намерение")
    assert ["Наш поиск", "0,00", "0,00", "1", "измерено"] in _table_rows(mixed, "Hit@1")
    summaries = _table_rows(doc, "Точность намерения")
    engine = next(row for row in summaries if row[:2] == ["task", "Наш поиск"])
    site = next(row for row in summaries if row[:2] == ["task", "Сайт: кэш"])
    assert engine[6:] == ["0,33", "1 / 3", "5", "2", "0,60"]
    assert site[6:] == ["Недоступно", "0 / 0", "5", "5", "0,00"]


@pytest.mark.parametrize("intent", ["task", None])
def test_a2_correct_or_unmeasured_intents_do_not_create_errors(intent):
    row = _row()
    doc = _document(_metrics([row], {"engine": {row["query_id"]: _response(intent)}}))
    assert not doc.xpath("//article[@class='failure']")
    assert "Измеренные разборы провалов: 0" in doc.text_content()
    engine = next(row for row in _table_rows(doc, "Точность намерения")
                  if row[:2] == ["task", "Наш поиск"])
    expected = ["1,00", "1 / 1", "1", "0", "1,00"] if intent else [
        "Недоступно", "0 / 0", "1", "1", "0,00"]
    assert engine[6:] == expected


def test_a2_missing_prediction_in_relevance_failure_stays_unavailable():
    row = _row()
    doc = _document(_metrics([row], {"engine": {row["query_id"]: _response(None, hit=False)}}))
    article, = doc.xpath("//article[@class='failure']")
    assert ["Наш поиск", "task", "Недоступно", "Недоступно"] in _table_rows(
        article, "Ожидаемое намерение")
    assert "Ошибка намерения" not in article.text_content()


def test_a2_no_answer_intent_error_is_measured_separately_from_unavailable_relevance():
    row = _row(expected="unknown")
    row["answerable"] = False
    doc = _document(_metrics([row], {"engine": {row["query_id"]: _response()}}))
    article, = doc.xpath("//article[@class='failure']")
    assert ["Наш поиск", "unknown", "product", "Ошибка намерения"] in _table_rows(
        article, "Ожидаемое намерение")
    assert ["Наш поиск", "Недоступно", "Недоступно", "1", "измерено"] in _table_rows(
        article, "Hit@1")


def test_a2_empty_rerun_has_no_stale_failures_or_intent_success():
    row = _row()
    assert _document(_metrics([row], {"engine": {row["query_id"]: _response()}})).xpath(
        "//article[@class='failure']")
    doc = _document(_metrics([], {}))
    assert not doc.xpath("//article[@class='failure']")
    assert not _table_rows(doc, "Точность намерения")
    assert "Измеренные разборы провалов: 0" in doc.text_content()


def test_a2_malicious_intent_evidence_is_escaped_and_catalog_financial_sections_unchanged():
    malicious = '<script>alert("intent")</script><img src=x onerror=alert(1)>'
    row = _row(expected=malicious, phenomenon=f"task|{malicious}")
    row["query"] = malicious
    row["query_id"] = malicious
    metrics = _metrics([row], {"engine": {row["query_id"]: _response("vendor" + malicious)}})
    before = deepcopy(metrics)
    report = render_report(PRODUCTS, metrics, source_population="synthetic")
    doc = html.fromstring(report)
    article, = doc.xpath("//article[@class='failure']")
    assert ["Наш поиск", malicious, "vendor" + malicious, "Ошибка намерения"] in _table_rows(
        article, "Ожидаемое намерение")
    assert malicious not in report
    assert not doc.xpath("//script|//img|//*[@onerror]")
    for section in ("catalog", "financial"):
        assert html.tostring(doc.get_element_by_id(section)) == html.tostring(
            _document(None).get_element_by_id(section))
    assert metrics == before


def test_a2_cli_intent_report_preserves_quality_digest_frozen_inputs_and_published_files(tmp_path):
    row = _row()
    metrics = _metrics([row], {"engine": {row["query_id"]: _response()}})
    index = tmp_path / "products.json"
    index.write_text(json.dumps([p.to_dict() for p in PRODUCTS]), encoding="utf-8")
    measurements = tmp_path / "metrics.json"
    measurements.write_text(json.dumps(metrics), encoding="utf-8")
    protected = [index, measurements, *sorted((ROOT / "data/eval").glob("*")),
                 *sorted((ROOT / "reports").glob("*"))]
    before = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in protected if p.is_file()}
    output = tmp_path / "analytics.html"
    result = subprocess.run([
        sys.executable, "-m", "search.analytics", "--index", str(index),
        "--metrics", str(measurements), "--output", str(output),
        "--source-population", "synthetic"], cwd=tmp_path, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    doc = html.fromstring(output.read_text(encoding="utf-8"))
    article, = doc.xpath("//article[@class='failure']")
    assert ["Наш поиск", "task", "product", "Ошибка намерения"] in _table_rows(
        article, "Ожидаемое намерение")
    assert metrics["quality_sha256"] in doc.text_content()
    assert {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in before} == before
    assert hashlib.sha256(json.dumps(metrics["quality"], sort_keys=True).encode()).hexdigest() == (
        metrics["quality_sha256"])
