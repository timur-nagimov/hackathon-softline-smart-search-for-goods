"""Synthetic SKU price evidence controls through both actual financial CLIs."""

import json
import subprocess
import sys

from lxml import html

from search.models import Product, Variant


def _product(key, *observations):
    return Product(f"synthetic:{key}", f"Synthetic {key}", variants=[
        Variant(sku, f"Synthetic {sku}", f"https://example.test/{sku}",
                price=price, currency=currency)
        for sku, price, currency in observations
    ])


def _run_both(tmp_path, products):
    tmp_path.mkdir(parents=True, exist_ok=True)
    index = tmp_path / "products.json"
    index.write_text(json.dumps([p.to_dict() for p in products]), encoding="utf-8")
    metrics = tmp_path / "metrics.json"
    metrics.write_text(json.dumps({"schema_version": 1, "quality": {"datasets": {}}}))
    output = tmp_path / "analytics.html"
    effect = subprocess.run(
        [sys.executable, "-m", "search.effect", "--index", str(index)],
        capture_output=True, text=True, check=False,
    )
    analytics = subprocess.run(
        [sys.executable, "-m", "search.analytics", "--index", str(index),
         "--metrics", str(metrics), "--output", str(output),
         "--source-population", "synthetic"],
        capture_output=True, text=True, check=False,
    )
    return effect, analytics, output


def _models(tmp_path, products):
    effect, analytics, output = _run_both(tmp_path, products)
    assert effect.returncode == 0, effect.stderr
    assert analytics.returncode == 0, analytics.stderr
    document = html.fromstring(output.read_text(encoding="utf-8"))
    financial = document.get_element_by_id("financial")
    model = json.loads(financial.xpath(".//details/pre")[0].text_content())
    return json.loads(effect.stdout), model, document


def test_a1_identical_cross_product_repeat_does_not_weight_basket(tmp_path):
    baseline = [_product("a", ("A", 100, "RUB")), _product("b", ("B", 400, "RUR"))]
    duplicate = baseline + [_product("repeat", ("A", 100, "RUR"))]
    base_cli, base_report, _ = _models(tmp_path / "base", baseline)
    cli, report, document = _models(tmp_path / "duplicate", duplicate)
    for model in (base_cli, base_report, cli, report):
        assert model["prices"]["total_count"] == 2
        assert model["prices"]["known_count"] == 2
        assert model["prices"]["mean"] == model["prices"]["median"] == 250
        assert model["scenarios"][0]["modeled_incremental_revenue"]["daily"] == {
            "low": 250, "high": 500,
        }
    assert cli["scenarios"] == base_cli["scenarios"] == report["scenarios"]
    assert "repeated_skus" in document.get_element_by_id("catalog").text_content()
    assert cli["catalogue_price_population"]["raw_row_count"] == 3
    assert cli["catalogue_price_population"]["unique_sku_count"] == 2
    assert cli["catalogue_price_population"]["duplicate_row_count"] == 1
