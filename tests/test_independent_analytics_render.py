"""Independent tiny synthetic audit: no genuine traffic or catalogue measurements."""

import hashlib
import json
import subprocess
import sys
from copy import deepcopy

import pytest
from lxml import html

from search.analytics import render_report
from search.metrics import evaluate
from search.models import Product, Variant

PAYLOAD = '</pre></section><svg onload="alert(1330)"><a href="javascript:1330">&</a></svg>'
UNUSUAL = 'Бэкап e\u0301 / 備份 🧪 &lt;literal&gt; "quoted"\nnext\u2028line'
SECTIONS = ["catalog", "queries", "failures", "recommendations", "financial"]


def synthetic_inputs(all_unknown=False):
    products = [
        Product("group:a", PAYLOAD, category_path=[UNUSUAL], variants=[
            Variant("a1", UNUSUAL, "https://example.invalid/a1",
                    price=None if all_unknown else 12),
            Variant("a2", PAYLOAD, "https://example.invalid/a2",
                    price=None if all_unknown else 48),
            Variant("a3", PAYLOAD, "https://example.invalid/a3",
                    raw_fields={"fields": {"price": ["0"]}}),
        ]),
        Product("group:b", UNUSUAL, variants=[
            Variant("b1", PAYLOAD, "https://example.invalid/b1"),
            Variant("b2", UNUSUAL, "https://example.invalid/b2"),
        ]),
        Product("group:c", "Synthetic family without variants"),
    ]
    row = {"query_id": "independent-1330", "query": PAYLOAD + UNUSUAL,
           "expected_product_keys": "group:a", "expected_category": "",
           "phenomenon": "natural|unusual", "intent": "product", "answerable": True,
           "rationale": {"text": UNUSUAL, "evidence": [PAYLOAD]}}
    engine = {"results": [{"product_key": "group:a", "name": PAYLOAD,
                           "explanation": UNUSUAL}], "understanding": {"intent": "product"}}
    naive = {"results": [], "understanding": {"intent": "product"}}
    responses = {"engine": {row["query_id"]: engine}, "naive": {row["query_id"]: naive},
                 "website": {}}
    case = {**row, "systems": {"engine": engine, "naive": naive,
                               "website": {"results": None}}}
    split = {"population": "Synthetic independent audit; no genuine website observations",
             "cases": [case],
             "systems": {name: evaluate([row], response)
                         for name, response in responses.items()},
             "website_evidence": {"status": "unavailable", "reason": PAYLOAD},
             "comparisons": {"website": {"status": "unavailable", "reason": UNUSUAL}},
             "thresholds": {PAYLOAD: {"value": None, "target": .8, "passed": None}}}
    metrics = {"schema_version": 1, "command": PAYLOAD,
               "latency": {"status": "unavailable", "reason": UNUSUAL},
               "quality": {"artifacts": {}, "limitations": [PAYLOAD, UNUSUAL],
                           "datasets": {"synthetic-1330": {"splits": {"test": split}}}}}
    return products, metrics


def table_rows(section, first_heading):
    tables = section.xpath(".//table[thead/tr/th[1]=$heading]", heading=first_heading)
    assert len(tables) == 1
    return [[cell.text_content() for cell in row.xpath("./td")]
            for row in tables[0].xpath("./tbody/tr")]


def assert_report(report, all_unknown):
    doc = html.fromstring(report)
    assert doc.xpath("//section/@id") == SECTIONS
    assert doc.xpath("//nav/a/@href") == ["#" + name for name in SECTIONS]
    assert not doc.xpath("//svg|//script|//iframe|//img|//object|//*[@onload]|//*[@onerror]")
    assert not doc.xpath("//*[@href and starts-with(@href, 'javascript:')]")
    assert PAYLOAD in doc.text_content()
    assert UNUSUAL in doc.text_content()
    assert PAYLOAD not in report
    # Decode the escaped evidence JSON independently, preserving nested rationale verbatim.
    evidence = [json.loads(pre.text_content()) for pre in doc.xpath("//pre")]
    case = next(value for value in evidence
                if isinstance(value, dict) and value.get("query_id") == "independent-1330")
    assert case["rationale"] == {"text": UNUSUAL, "evidence": [PAYLOAD]}
    assert case["systems"]["engine"]["results"][0]["explanation"] == UNUSUAL
    catalog = doc.get_element_by_id("catalog")
    diagnostics = {row[0]: row[1:4] for row in table_rows(catalog, "Диагностика")}
    assert diagnostics["unknown_price_variants"] == ["5" if all_unknown else "3",
                                                       "5", "variant_rows"]
    assert diagnostics["raw_zero_price_variants"] == ["1", "5", "variant_rows"]
    assert diagnostics["all_unknown_price_products"] == ["2" if all_unknown else "1",
                                                           "3", "products"]
    failures = doc.get_element_by_id("failures")
    assert "Покрытие сайта: наблюдалось 0 из 1 запросов; недоступно 1" in failures.text_content()
    assert "это не нулевая точность сайта" in failures.text_content()
    rows = [
        [cell.text_content() for cell in row.xpath("./td")]
        for row in failures.xpath(".//table[thead/tr/th='Метрика']/tbody/tr")]
    site_rows = [row for row in rows if row[0] == "Сайт: кэш"]
    assert len(site_rows) == 7
    assert all(row[2:] == ["Недоступно", "0"] for row in site_rows)
    assert "Сайт: кэш: Сравнение недоступно: фактической выдачи нет." in failures.text_content()
    baseline = next(value for value in evidence
                    if isinstance(value, dict) and "comparisons" in value)
    assert baseline["comparisons"] == {
        "website": {"status": "unavailable", "reason": UNUSUAL}}
    assert baseline["website_evidence"] == {"status": "unavailable", "reason": PAYLOAD}
    assert table_rows(failures, "Порог движка") == [
        [PAYLOAD, "Недоступно", "0.8000", "Недоступно"]]
    assert any(isinstance(value, dict) and value.get("command") == PAYLOAD for value in evidence)
    assert any(isinstance(value, dict) and value.get("limitations") == [PAYLOAD, UNUSUAL]
               for value in evidence)
    assert "а не реальный клиентский трафик" in doc.get_element_by_id("queries").text_content()
    assert "не означает невозможность" in doc.get_element_by_id("recommendations").text_content()
    financial = doc.get_element_by_id("financial")
    values = dict(table_rows(financial, "Допущение / показатель"))
    assert values["Уникальных SKU (знаменатель)"] == "5"
    assert values["SKU с положительной непротиворечивой ценой"] == ("0" if all_unknown else "2")
    assert values["SKU только с неизвестной/нулевой ценой"] == ("5" if all_unknown else "3")
    assert values["Средняя цена / прокси корзины, RUB"] == ("None" if all_unknown else "30.0")
    scenarios = table_rows(financial, "Допущение восстановления")
    # Independently: 500*.4*.1 = 20 recoveries/day, 1-2 orders, mean (12+48)/2=30.
    assert scenarios[0] == ["10%", "20.0", "1.00 … 2.00", "30.00 … 60.00",
                            "Недоступно" if all_unknown else "30.00 … 60.00",
                            "Недоступно" if all_unknown else "900.00 … 1800.00"]
    assert "Сценарная модель, не измерение и не обещание роста выручки" in financial.text_content()
    assert "не фактический средний чек" in financial.text_content()
    model = next(value for value in evidence
                 if isinstance(value, dict) and value.get("kind") == "financial_scenario_model")
    assert model["assumptions"]["causal_uplift_claimed"] is False
    assert model["assumptions"]["measured_order_data_available"] is False
    assert "Synthetic test population; not catalogue observations" in doc.text_content()


@pytest.mark.parametrize("all_unknown", [False, True], ids=["mixed-prices", "unknown-prices"])
def test_a1_render_unusual_nested_evidence_without_mutating_inputs(all_unknown):
    products, metrics = synthetic_inputs(all_unknown)
    before = deepcopy(([p.to_dict() for p in products], metrics))
    assert_report(render_report(products, metrics, source_population="synthetic"), all_unknown)
    assert ([p.to_dict() for p in products], metrics) == before


@pytest.mark.parametrize("all_unknown", [False, True], ids=["mixed-prices", "unknown-prices"])
def test_a2_real_cli_preserves_original_input_bytes(tmp_path, all_unknown):
    products, metrics = synthetic_inputs(all_unknown)
    index = tmp_path / "products.json"
    index.write_text(json.dumps([p.to_dict() for p in products], ensure_ascii=False),
                     encoding="utf-8")
    metrics["quality"]["artifacts"][str(index)] = {
        "sha256": hashlib.sha256(index.read_bytes()).hexdigest()}
    measurements = tmp_path / "metrics.json"
    measurements.write_text(json.dumps(metrics, ensure_ascii=False), encoding="utf-8")
    metadata = tmp_path / "metadata.json"
    metadata.write_text(json.dumps({"source_population": "synthetic", "note": PAYLOAD,
                                    "source_date": "2026-11-26"}), encoding="utf-8")
    originals = {path: path.read_bytes() for path in (index, measurements, metadata)}
    output = tmp_path / "audit.html"
    command = [sys.executable, "-m", "search.analytics", "--index", str(index),
               "--metrics", str(measurements), "--output", str(output)]
    result = subprocess.run(command, capture_output=True, text=True, cwd=tmp_path, timeout=30)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == f"Wrote {output}"
    report = output.read_text(encoding="utf-8")
    assert_report(report, all_unknown)
    assert hashlib.sha256(originals[index]).hexdigest() in report
    assert hashlib.sha256(originals[measurements]).hexdigest() in report
    assert all(path.read_bytes() == content for path, content in originals.items())
