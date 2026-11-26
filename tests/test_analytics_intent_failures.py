"""Intent diagnostics use evaluator evidence; synthetic queries never tune retrieval."""

import hashlib
import json
from copy import deepcopy
from pathlib import Path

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
    assert ["Наш поиск", "1.0000", "1.0000", "1", "измерено"] in _table_rows(
        articles[0], "Hit@1")
    assert "Цель найдена на первой позиции." in articles[0].text_content()
    assert "не доказывает причинность" in articles[0].text_content()
    for tag in ("task", "natural"):
        assert [tag, "Наш поиск", "1.0000", "1.0000", "1", "1", "0.0000",
                "0 / 1", "1", "0", "1.0000"] in _table_rows(doc, "Точность намерения")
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
    assert task[6:] == ["0.0000", "0 / 4", "4", "0", "1.0000"]
    article = next(a for a in doc.xpath("//article[@class='failure']")
                   if "q-4338e0419ce90e66" in a.text_content())
    assert ["Наш поиск", "task", "product", "Ошибка намерения"] in _table_rows(
        article, "Ожидаемое намерение")
    assert ["Наш поиск", "1.0000", "1.0000", "10", "измерено"] in _table_rows(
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
