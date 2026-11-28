"""Synthetic evaluator examples are test data, never published measurements."""

import hashlib
import json
import re
import subprocess
import sys
from copy import deepcopy
from pathlib import Path

import pytest
from lxml import html

from search.analytics import render_report
from search.feed import parse_feed
from search.metrics import evaluate
from search.models import Product, Variant

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def products():
    # Independently calculable mean = (100 + 300) / 2 = 200, not mean product minima.
    return [Product("group:1", "Synthetic product", variants=[
        Variant("a", "a", "https://example.org/a", price=100),
        Variant("b", "b", "https://example.org/b", price=300),
        Variant("c", "c", "https://example.org/c", raw_fields={"fields": {"price": ["0"]}}),
    ], min_price=100), Product("group:2", "Other synthetic product")]


@pytest.fixture
def metrics(products):
    rows = [{"query_id": f"synthetic-{n}", "query": f"novel synthetic query {n}",
             "expected_product_keys": "group:1", "expected_category": "", "intent": "product",
             "phenomenon": "natural|typo" if n < 10 else "natural",
             "answerable": "true"} for n in range(12)]
    ours = {r["query_id"]: {"results": [{"product_key": "group:1"}],
                           "understanding": {"intent": "product"}} for r in rows}
    naive = {r["query_id"]: {"results": []} for r in rows}
    systems = {"engine": evaluate(rows, ours), "naive": evaluate(rows, naive),
               "website": evaluate(rows, {})}
    cases = [dict(r, systems={"engine": ours[r["query_id"]],
                             "naive": naive[r["query_id"]], "website": {}}) for r in rows]
    split = {"population": "Synthetic tests only", "systems": systems, "cases": cases,
             "website_evidence": {"statuses": {"unavailable_robots": 12}},
             "comparisons": {"website": {"status": "unavailable", "reason": "No cache"}}}
    return {"schema_version": 1, "quality": {"artifacts": {}, "limitations": ["Synthetic"],
            "datasets": {"v1": {"splits": {"test": split}}}},
            "latency": {"route_search": {"status": "unavailable"}}}


def test_a1_five_sections_twelve_observed_failure_analyses_and_missing_site(products, metrics):
    report = render_report(products, metrics, source_population="synthetic")
    doc = html.fromstring(report)
    assert doc.xpath("//section/@id") == [
        "catalog", "queries", "failures", "recommendations", "financial"]
    failures = doc.xpath("//article[@class='failure']")
    assert len(failures) == 12
    for failure in failures:
        text = failure.text_content()
        assert "0,00" in text and "1,00" in text
        assert "недоступно" in text and "group:1" in text
    assert "unavailable_robots" in report and "не нулевая точность сайта" in report
    assert not doc.xpath("//script|//link|//iframe|//img")
    assert all(not url.startswith("http") for url in doc.xpath("//a/@href"))


def test_a1_evaluator_null_website_results_remain_missing_observations(products, metrics):
    split = metrics["quality"]["datasets"]["v1"]["splits"]["test"]
    for case in split["cases"]:
        case["systems"]["website"] = {"results": None, "predicted_intent": None}
    report = render_report(products, metrics)
    failures = html.fromstring(report).xpath("//article[@class='failure']")
    assert len(failures) == 12
    for failure in failures:
        assert "Сайт: кэш: Сравнение недоступно" in failure.text_content()
        cards = failure.xpath(".//table[thead/tr/th='Позиция показа']/tbody/tr")
        assert not any(row.xpath("./td")[0].text_content() == "Сайт: кэш" for row in cards)


def test_a1_unobserved_and_no_answer_do_not_become_failure_analyses(products, metrics):
    for system in ("engine", "naive", "website"):
        for record in metrics["quality"]["datasets"]["v1"]["splits"]["test"][
                "systems"][system]["per_query"].values():
            record.update(observed=False, hit_at_1=None, recall_at_4=None)
    report = render_report(products, metrics)
    assert "минимум 10" in report
    assert not html.fromstring(report).xpath("//article[@class='failure']")


def test_empty_rerun_does_not_inherit_populated_report_conclusions(products, metrics):
    populated = html.fromstring(render_report(products, metrics))
    assert len(populated.xpath("//article[@class='failure']")) == 12
    empty = html.fromstring(render_report([], None, source_population="full_catalog"))
    assert "Продуктов: 0; вариантов: 0" in empty.xpath("//header")[0].text_content()
    assert not empty.xpath("//article[@class='failure']")
    queries = empty.get_element_by_id("queries").text_content()
    assert "метрики и состав корпуса не переданы" in queries
    assert "минимум 10" in empty.get_element_by_id("failures").text_content()
    financial = empty.get_element_by_id("financial").text_content()
    assert "Недоступно" in financial
    assert '"known_count": 0' in financial
    assert '"mean": null' in financial
    assert "200 ₽ … 400 ₽" not in financial


def test_a1_no_answer_observations_are_not_judged_failures(products, metrics):
    for system in ("engine", "naive", "website"):
        for record in metrics["quality"]["datasets"]["v1"]["splits"]["test"][
                "systems"][system]["per_query"].values():
            record.update(observed=True, answerable=False, hit_at_1=None, recall_at_4=None)
    report = render_report(products, metrics)
    assert not html.fromstring(report).xpath("//article[@class='failure']")


def test_a1_observed_missing_quality_does_not_claim_success(products, metrics):
    for record in metrics["quality"]["datasets"]["v1"]["splits"]["test"][
            "systems"]["website"]["per_query"].values():
        record.update(observed=True, hit_at_1=None, recall_at_4=None)
    report = render_report(products, metrics)
    failures = html.fromstring(report).xpath("//article[@class='failure']")
    assert all("Сайт: кэш: Выдача наблюдалась, но метрика релевантности недоступна."
               in failure.text_content() for failure in failures)


def test_a1_missing_top_four_measurement_does_not_imply_target_found(products, metrics):
    records = metrics["quality"]["datasets"]["v1"]["splits"]["test"][
        "systems"]["naive"]["per_query"]
    for record in records.values():
        record.update(hit_at_1=0, recall_at_4=None)
    metrics["command"] = "actual measurement command <unsafe>"
    metrics["quality_sha256"] = "measured-quality-hash"
    report = render_report(products, metrics)
    failures = html.fromstring(report).xpath("//article[@class='failure']")
    assert len(failures) == 12
    assert all("Наличие цели в top-4 не измерено." in f.text_content() for f in failures)
    assert all("Цель найдена в пределах top-4." not in f.text_content() for f in failures)
    assert "measured-quality-hash" in report
    assert "actual measurement command &lt;unsafe&gt;" in report


def test_a3_missing_phenomena_and_intent_are_not_customer_statistics(products, metrics):
    split = metrics["quality"]["datasets"]["v1"]["splits"]["test"]
    for case in split["cases"]:
        case["phenomenon"] = "slang|typo"
        case["intent"] = "task"
    report = render_report(products, metrics)
    query_section = html.fromstring(report).get_element_by_id("queries")
    rows = [row.text_content() for row in query_section.xpath(".//tbody/tr")]
    assert "slang12" in rows and "typo12" in rows and "task12" in rows
    assert "Теги пересекаются" in query_section.text_content()


def test_a2_independent_financial_ranges_and_zero_exclusion(products):
    doc = html.fromstring(render_report(products))
    financial = doc.get_element_by_id("financial").text_content()
    # 500*.4*.1 = 20 recovered/day; * .05-.10 = 1-2 orders; *200 = 200-400 RUB.
    assert "200 ₽ … 400 ₽" in financial
    assert "6 000 ₽ … 12 000 ₽" in financial
    # 25% recovery: 50 recovered/day -> 2.5-5 orders -> 500-1000 RUB/day.
    assert "500 ₽ … 1 000 ₽" in financial
    assert "1 000 ₽ … 2 000 ₽" in financial  # 50% recovery
    assert '"mean": 200.0' in financial
    assert '"known_count": 2' in financial and '"excluded_unknown_count": 1' in financial
    assert "не фактический средний чек" in financial
    assert "Сценарная модель" in financial


def test_a2_unknown_prices_produce_no_money_claim(products):
    for variant in products[0].variants:
        variant.price = None
    report = render_report(products)
    financial = html.fromstring(report).get_element_by_id("financial").text_content()
    assert "Недоступно" in financial
    assert "No positive known variant prices" in financial
    assert '"mean": null' in financial


def test_a3_external_text_is_escaped_everywhere(products, metrics):
    malicious = '<script>alert("x")</script><img src=x onerror=alert(1)>'
    products[0].name = malicious
    products[0].category_path = [malicious]
    products[0].variants[0].name = malicious
    data = metrics["quality"]["datasets"].pop("v1")
    metrics["quality"]["datasets"][malicious] = data
    data["splits"]["test"]["cases"][0]["query"] = malicious
    report = render_report(products, metrics, source_metadata={"source": malicious})
    assert malicious not in report
    assert "&lt;script&gt;" in report
    doc = html.fromstring(report)
    assert not doc.xpath("//script|//img|//*[@onerror]")
    assert malicious in doc.text_content()
    assert "а не реальный клиентский трафик" in doc.text_content()


def test_natural_product_discovery_is_bounded_and_multi_target_not_attributed(products, metrics):
    data = metrics["quality"]["datasets"]["v1"]["splits"]["test"]
    for record in data["systems"]["engine"]["per_query"].values():
        record["recall_at_4"] = 0
    report = render_report(products, metrics)
    recs = html.fromstring(report).get_element_by_id("recommendations").text_content()
    assert "novel synthetic query 0" in recs
    assert "не означает невозможность" in recs
    for case in data["cases"]:
        case["expected_product_keys"] = "group:1|group:2"
    report = render_report(products, metrics)
    recs = html.fromstring(report).get_element_by_id("recommendations").text_content()
    assert "novel synthetic query 0" not in recs


@pytest.mark.parametrize("reason", ["generated", "outside_index"])
def test_natural_discovery_excludes_generated_and_outside_index_targets(products, metrics, reason):
    data = metrics["quality"]["datasets"]["v1"]["splits"]["test"]
    for case in data["cases"]:
        if reason == "generated":
            case["phenomenon"] = "natural|generated|typo"
        else:
            case["expected_product_keys"] = "group:absent"
    for record in data["systems"]["engine"]["per_query"].values():
        record["recall_at_4"] = 0
    recs = html.fromstring(render_report(products, metrics)).get_element_by_id("recommendations")
    assert "novel synthetic query 0" not in recs.text_content()
    assert "Цели вне индекса" in recs.text_content()


def test_fixture_population_depo_conflict_and_no_mutation(metrics):
    products = parse_feed(ROOT / "tests/fixtures/feed_sample.xml")
    before = [p.to_dict() for p in products]
    metrics_before = deepcopy(metrics)
    report = render_report(products, metrics, source_population="stratified_fixture")
    assert "not full-catalogue prevalence" in report
    assert "DEPO Race ST918" in report and "Rack-серверы" in report
    assert "Workstation identity" in report
    assert [p.to_dict() for p in products] == before
    assert metrics == metrics_before


@pytest.mark.parametrize("currency", ["USD", "EUR"])
def test_currency_guard(products, currency):
    products[0].variants[0].currency = currency
    with pytest.raises(ValueError, match="RUB/RUR"):
        render_report(products)


def test_unknown_metrics_schema_rejected(products, metrics):
    metrics["schema_version"] = 2
    with pytest.raises(ValueError, match="schema_version"):
        render_report(products, metrics)


@pytest.mark.parametrize("index_kind", ["directory", "json_file"])
def test_cli_real_entrypoint_with_synthetic_metrics_and_index_hash(
        tmp_path, products, metrics, index_kind):
    index = tmp_path / "products.json"
    index.write_text(json.dumps([p.to_dict() for p in products]))
    metrics["quality"]["artifacts"][str(index)] = {
        "sha256": hashlib.sha256(index.read_bytes()).hexdigest()}
    measurements = tmp_path / "metrics.json"
    measurements.write_text(json.dumps(metrics))
    output = tmp_path / "report.html"
    input_path = tmp_path if index_kind == "directory" else index
    command = [sys.executable, "-m", "search.analytics", "--index", str(input_path),
               "--metrics", str(measurements), "--output", str(output),
               "--source-population", "synthetic"]
    result = subprocess.run(command, capture_output=True, text=True, cwd=tmp_path)
    assert result.returncode == 0, result.stderr
    assert len(html.fromstring(output.read_text()).xpath("//section")) == 5
    first = output.read_bytes()
    subprocess.run(command, check=True, capture_output=True)
    assert first == output.read_bytes()
    metrics["quality"]["artifacts"][str(index)]["sha256"] = "wrong"
    measurements.write_text(json.dumps(metrics))
    result = subprocess.run(command, capture_output=True, text=True)
    assert result.returncode != 0 and "differs from report index" in result.stderr


def test_missing_metrics_cli_fails_without_publishing(tmp_path, products):
    index = tmp_path / "products.json"
    index.write_text(json.dumps([p.to_dict() for p in products]))
    output = tmp_path / "report.html"
    result = subprocess.run([sys.executable, "-m", "search.analytics", "--index", str(index),
                             "--metrics", str(tmp_path / "absent.json"),
                             "--output", str(output)], capture_output=True, text=True)
    assert result.returncode != 0
    assert not output.exists()


def test_published_actual_report_matches_measured_artifacts():
    measurements = ROOT / "reports/metrics.json"
    metrics = json.loads(measurements.read_text())
    report = (ROOT / "reports/analytics.html").read_text()
    doc = html.fromstring(report)
    assert doc.xpath("//section/@id") == [
        "catalog", "queries", "failures", "recommendations", "financial"]
    assert hashlib.sha256(measurements.read_bytes()).hexdigest() in report
    assert metrics["quality_sha256"] in report
    product_hashes = [v["sha256"] for k, v in metrics["quality"]["artifacts"].items()
                      if Path(k).name == "products.json"]
    assert product_hashes and all(value in report for value in product_hashes)
    catalogue = metrics["quality"]["catalogue"]
    counts_text = re.search(
        r"Продуктов: ([\d\s\u202f]+); вариантов: ([\d\s\u202f]+)", doc.text_content()
    )
    assert counts_text is not None
    assert [int(re.sub(r"\s", "", value)) for value in counts_text.groups()] == [
        catalogue["products"], catalogue["variants"]
    ]
    cases = {}
    for dataset in metrics["quality"]["datasets"].values():
        for split in dataset["splits"].values():
            for case in split["cases"]:
                cases[case["query_id"]] = (case, split["systems"])
    articles = doc.xpath("//article[@class='failure']")
    assert len(articles) >= 10
    intent_only_witnesses = 0
    for article in articles:
        text = article.text_content()
        matches = [(case, systems) for qid, (case, systems) in cases.items()
                   if f"; {qid}." in text]
        assert len(matches) == 1
        case, systems = matches[0]
        assert article.xpath("./h4")[0].text_content() == case["query"]
        records = [system["per_query"].get(case["query_id"], {})
                   for system in systems.values()]
        relevance_failure = any(
            r.get("observed") is True and r.get("answerable") is True
            and (r.get("hit_at_1") == 0 or r.get("recall_at_4") == 0) for r in records
        )
        intent_failure = any(
            r.get("observed") is True and r.get("intent_accuracy") == 0
            and case["systems"][name].get("predicted_intent")
            for name, measured in systems.items()
            if (r := measured["per_query"].get(case["query_id"], {}))
        )
        assert relevance_failure or intent_failure
        intent_rows = [
            [cell.text_content() for cell in row.xpath("./td")]
            for row in article.xpath(".//table[thead/tr/th='Ожидаемое намерение']/tbody/tr")
        ]
        for name, measured in systems.items():
            record = measured["per_query"][case["query_id"]]
            if record["observed"] and record["intent_accuracy"] == 0:
                expected = record["expected_intent"]
                predicted = case["systems"][name]["predicted_intent"]
                assert expected and predicted and expected != predicted
                assert any(row[1:] == [expected, predicted, "Ошибка намерения"]
                           for row in intent_rows)
                if name == "engine" and record["hit_at_1"] == record["recall_at_4"] == 1:
                    intent_only_witnesses += 1
    assert intent_only_witnesses >= 1
    test = metrics["quality"]["datasets"]["v1"]["splits"]["test"]
    counts = test["systems"]["website"]["aggregate"]["counts"]
    assert f"Покрытие сайта: наблюдалось {counts['observed']} из {counts['queries']}" in report
    challenge = metrics["quality"]["datasets"]["challenge"]["splits"]["test"]
    for metric, threshold in challenge["thresholds"].items():
        if threshold["passed"] is False:
            assert any(metric in row.text_content() and "Не пройден" in row.text_content()
                       for row in doc.xpath("//table[thead/tr/th='Порог движка']/tbody/tr"))
    assert "а не реальный клиентский трафик" in report
    assert "не фактический средний чек" in report
    assert not doc.xpath("//script|//link|//iframe|//img")
