"""Russian report overviews and unchanged machine evidence, through both CLIs."""

import hashlib
import json
import re
import subprocess
import sys
from copy import deepcopy
from datetime import UTC, datetime

import pytest
from lxml import html

from search.agent.business import build_report, render_html
from search.analytics import _table, render_report
from search.catalog_audit import audit_catalog
from search.effect import catalogue_effect_scenarios
from search.events import append_event, build_event
from search.metrics import evaluate
from search.models import Product, Variant

# Brands, product/query spellings, identifiers, metrics and schema/source codes.
# Human advice and sentences must not be added here to make a failure pass.
ALLOWED = {
    "Softline",
    "Adobe",
    "InCopy",
    "adobe",
    "incopi",
    "DEPO",
    "Race",
    "Rack",
    "SKU",
    "RUB",
    "RUR",
    "SPEC",
    "JSON",
    "JSONL",
    "UTC",
    "HTTP",
    "Hit",
    "Recall",
    "Dev",
    "test",
    "challenge",
    "top",
    "natural",
    "product",
    "task",
    "vendor",
    "fixture",
    "mock",
    "group",
    "cluster",
    "v1",
    "synthetic",
    "typo",
    "case",
    "adobeincopy",
    "hit_at_1",
    "recall_at_4",
    "ndcg_at_10",
    "mrr",
    "intent_accuracy",
    "zero_results_rate",
    "four_results_rate",
    "empty_rate",
    "four_card_rate",
    "relevant",
    "false",
    "products",
    "variant_rows",
    "large_families",
    "unknown_price_variants",
    "raw_zero_price_variants",
    "all_unknown_price_products",
    "truncated_name_proxy",
    "duplicate_raw_names",
    "duplicate_display_names",
    "repeated_skus",
    "category_anomalies",
    "missing_descriptions",
}


def visible_nodes(document):
    """Closed details expose their summary, and hidden raw evidence stays hidden."""
    return document.xpath(
        "//text()[not(ancestor::style or ancestor::script or ancestor::*[@hidden])]"
        "[not(ancestor::details) or ancestor::summary]"
    )


def assert_russian(page):
    document = html.fromstring(page)
    assert document.get("lang") == "ru"
    nodes = visible_nodes(document)
    assert not [node for node in nodes if node.strip().lower() in {"none", "null", "nan"}]
    words = {
        word
        for node in nodes
        for word in re.findall(r"\b[A-Za-z][A-Za-z_]*\b", node)
        if len(word) >= 3
    }
    assert words <= ALLOWED, sorted(words - ALLOWED)
    return document


@pytest.fixture
def inputs(tmp_path):
    products = [
        Product(
            "group:1",
            "Adobe InCopy",
            vendor="Adobe",
            variants=[Variant("sku-1", "Adobe InCopy", "https://example.org/1")],
        )
    ]
    events = tmp_path / "events.jsonl"
    for query, success in (("adobe incopi", True), ("нет такой программы", False)):
        response = {
            "query": query,
            "understanding": {"intent": "product", "constraints": {}, "mechanisms": []},
            "results": [{"product_key": "group:1", "relevant": True, "constraint_status": {}}]
            if success
            else [],
            "relevant_count": int(success),
        }
        append_event(
            events,
            build_event(
                query,
                response,
                7,
                context={"source": "mock"},
                now=datetime(2026, 11, 27, tzinfo=UTC),
            ),
        )
    rows = [
        {
            "query_id": "case-1",
            "query": "нет такой программы",
            "intent": "product",
            "expected_product_keys": "group:1",
            "expected_category": "",
            "phenomenon": "natural",
            "answerable": "true",
        }
    ]
    observed = {"case-1": {"results": [], "understanding": {"intent": "product"}}}
    systems = {
        "engine": evaluate(rows, observed),
        "naive": evaluate(rows, observed),
        "website": evaluate(rows, {}),
    }
    metrics = {
        "schema_version": 1,
        "quality": {
            "datasets": {
                "v1": {
                    "splits": {"test": {"systems": systems, "cases": [dict(rows[0], systems={})]}}
                }
            }
        },
    }
    index = tmp_path / "products.json"
    index.write_text(json.dumps([p.to_dict() for p in products]), encoding="utf-8")
    measurements = tmp_path / "metrics.json"
    measurements.write_text(json.dumps(metrics), encoding="utf-8")
    return products, events, metrics, index, measurements


def test_a1_both_clis_show_russian_overviews_and_missing_cluster_dash(tmp_path, inputs):
    products, events, metrics, index, measurements = inputs
    protected = {path: path.read_bytes() for path in (events, index, measurements)}
    output = tmp_path / "analytics.html"
    for module, extra in (
        ("search.analytics", ["--metrics", str(measurements), "--output", str(output)]),
        ("search.agent.business", ["--out", str(tmp_path)]),
    ):
        result = subprocess.run(
            [sys.executable, "-m", module, "--index", str(index), "--events", str(events), *extra],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, result.stderr
    report = build_report(events, products)
    assert (tmp_path / "business_agents.json").read_bytes() == (
        json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    ).encode()
    assert {path: path.read_bytes() for path in protected} == protected
    assert report["content_manager"]["alias_proposals"][0]["cluster_id"] is None
    for path in (output, tmp_path / "business_agents.html"):
        document = assert_russian(path.read_text())
        assert document.xpath("//td[text()='—']")
        assert "предложение, нужна проверка человеком" in " ".join(visible_nodes(document))
    document = html.fromstring(output.read_text())
    assert document.xpath(
        "//code[text()='unknown_price_variants']/@title"
    ) == ["Варианты без известной цены"]
    # Both views retain exact evidence and do not mutate their arguments.
    snapshot = deepcopy((products, metrics, report))
    render_report(products, metrics, business_report=report)
    render_html(report)
    assert (products, metrics, report) == snapshot


@pytest.mark.parametrize("value", [None, "None", "null", "nan", float("nan"), float("inf")])
def test_a1_missing_cells_are_dashes(value):
    assert html.fromstring(_table(["Значение"], [[value]])).xpath("//td/text()") == ["—"]


def digest(value):
    return hashlib.sha256(
        (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()
    ).hexdigest()


def test_a2_machine_json_matches_before_translation(inputs):
    products, events, _, _, _ = inputs
    report = build_report(events, products)
    # Filled from the pre-change builders at 56b558fe, using these same inputs.
    assert digest(report) == "91f94225bffe89acb3a9097594ed32c9c2e2fdba45756b8fbd874eb2bc681140"
    assert (
        digest(audit_catalog(products))
        == "aa62bcf132f0e465b4d739a2fc5daa76dc957775d155c2e61ffe9a4da4fd1f88"
    )
    assert (
        digest(catalogue_effect_scenarios(products))
        == "9cd3d8dfd0d66c0b08ef27181dfa1b672a50deb94c6fd02ccca167450a043fe1"
    )
    document = html.fromstring(render_report(products, business_report=report))
    for key in ("analyst", "content_manager", "product_manager", "ecom"):
        raw = document.get_element_by_id("business-" + key).xpath("./details/pre")[0].text
        assert raw == json.dumps(report[key], ensure_ascii=False, indent=2, allow_nan=False)
