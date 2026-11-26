"""Real fixture entry-point evidence and explicitly synthetic, handcounted audits."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from search.build import build_index
from search.catalog_audit import audit_catalog
from search.models import Product, Variant

FIXTURE = Path(__file__).parent / "fixtures/feed_sample.xml"


def cli(path, *args):
    completed = subprocess.run(
        [sys.executable, "-m", "search.catalog_audit", "--index", str(path), *args],
        check=True,
        capture_output=True,
        text=True,
    )
    return json.loads(completed.stdout)


def test_genuine_fixture_cli_population_and_raw_anomaly(tmp_path):
    index = tmp_path / "index"
    build_index(FIXTURE, index)
    report = cli(index)
    assert report["population"]["kind"] == "stratified_fixture"
    assert "not full-catalogue" in report["population"]["label"]
    assert report["counts"]["products"] == 348
    assert report["counts"]["variant_rows"] == 2263
    assert report["counts"]["unique_skus"] == 2263
    for group in ("by_root", "by_type"):
        assert sum(row["products"] for row in report["counts"][group]) == 348
        assert sum(row["variant_rows"] for row in report["counts"][group]) == 2263
    diagnostic = report["diagnostics"]["category_anomalies"]
    assert diagnostic["denominator"] == 348
    depo = next(
        row
        for row in diagnostic["examples"]
        if row["product_key"] == "url:https://store.softline.ru/depo/depo-race-st918-535372/"
    )
    assert depo["name"] == "Рабочая станция DEPO Race ST918"
    assert depo["category_path"] == ["Серверы и опции", "Rack-серверы"]
    assert depo["category_ids"] == ["86563"]
    assert "Workstation identity" in depo["reasons"][0]
    assert depo["variants"][0]["raw_fields"]["fields"]["categoryId"] == ["86563"]
    assert depo["variants"][0]["params"]
    assert report["not_measured"]["orphan_categories"].startswith("not_measured")
    # File form of the public loader/CLI has the same population and counts.
    assert cli(index / "products.json")["counts"] == report["counts"]


def test_synthetic_handcounted_families_duplicates_prices_and_threshold():
    variants = [
        Variant(str(i), f"synthetic licence {i}", f"https://example.test/{i}") for i in range(1000)
    ]
    variants[0].name = "я" * 119
    variants[0].raw_fields = {"fields": {"price": ["0"]}}
    variants[1].name = "synthetic repeated name"
    variants[1].raw_fields = {"fields": {"price": ["0.00"]}}
    variants[2].name = "synthetic repeated name"
    products = [
        Product("synthetic:a", "synthetic display", variants=variants),
        Product(
            "synthetic:b",
            "synthetic display",
            variants=[
                Variant("0", "synthetic repeated name", "https://example.test/b", price=10),
                Variant("b", "z" * 120, "https://example.test/c"),
            ],
        ),
        Product("synthetic:empty", "synthetic empty"),
    ]
    before = [p.to_dict() for p in products]
    report = audit_catalog(products, source_population="synthetic")
    assert report["population"]["kind"] == "synthetic"
    assert report["counts"]["variant_rows"] == 1002
    assert report["counts"]["unique_skus"] == 1001
    expected = {
        "large_families": (1, 3),
        "unknown_price_variants": (1001, 1002),
        "raw_zero_price_variants": (2, 1002),
        "all_unknown_price_products": (1, 3),
        "truncated_name_proxy": (1, 1002),
        "duplicate_raw_names": (3, 1002),
        "duplicate_display_names": (2, 3),
        "repeated_skus": (2, 1002),
        "category_anomalies": (0, 3),
        "missing_descriptions": (3, 3),
    }
    for key, (count, denominator) in expected.items():
        metric = report["diagnostics"][key]
        assert (metric["count"], metric["denominator"]) == (count, denominator), key
        assert metric["unit"] in {"products", "variant_rows"}
        assert len(metric["examples"]) <= 10
    assert report["diagnostics"]["duplicate_raw_names"]["examples"][0]["group_rows"] == 3
    assert [p.to_dict() for p in products] == before
    assert audit_catalog(list(reversed(products)), source_population="synthetic") == report
    assert json.loads(json.dumps(report, allow_nan=False)) == report
    for recommendation in report["recommendations"]:
        assert recommendation["action"]
        assert recommendation["denominator"] in {3, 1002}
        assert all(e["product_key"].startswith("synthetic:") for e in recommendation["examples"])
    products[0].variants.pop()
    assert audit_catalog(products)["diagnostics"]["large_families"]["count"] == 0


def test_synthetic_category_contradictions_preserve_repeated_params():
    params = [
        {"name": "Тип продукта", "value": "электроника", "unit": None},
        {"name": "Тип продукта", "value": "софт", "unit": None},
    ]
    products = [
        Product(
            "synthetic:bank",
            "Внешний аккумулятор Test",
            product_type="электроника",
            category_path=["Портативные компьютеры", "Аккумуляторы"],
            variants=[
                Variant(
                    "bank",
                    "Внешний аккумулятор Test",
                    "https://example.test/b",
                    params=params,
                    raw_fields={"original": ["one", "two"]},
                )
            ],
        ),
        Product(
            "synthetic:incidental",
            "Rack-сервер Test",
            product_type="электроника",
            category_path=["Серверы и опции", "Rack-серверы"],
            description="Совместим с рабочая станция и powerbank",
        ),
    ]
    report = audit_catalog(products, source_population="synthetic")
    metric = report["diagnostics"]["category_anomalies"]
    assert (metric["count"], metric["denominator"]) == (1, 2)
    evidence = metric["examples"][0]
    assert len(evidence["reasons"]) == 2
    assert "Powerbank identity" in evidence["reasons"][0]
    assert evidence["variants"][0]["params"] == params
    assert evidence["variants"][0]["raw_fields"] == {"original": ["one", "two"]}
    evidence["variants"][0]["params"].clear()
    assert products[0].variants[0].params == params


def test_synthetic_cli_metadata_flags_and_unavailable_tree(tmp_path):
    (tmp_path / "products.json").write_text("[]", encoding="utf-8")
    assert cli(tmp_path)["population"]["kind"] == "unspecified"
    metadata = {"source_population": "full_catalog", "source": "declared complete export"}
    (tmp_path / "metadata.json").write_text(json.dumps(metadata), encoding="utf-8")
    assert cli(tmp_path)["population"]["kind"] == "full_catalog"
    report = cli(tmp_path, "--source-population", "synthetic")
    assert report["population"]["kind"] == "synthetic"
    assert report["population"]["source_metadata"] == metadata
    assert all(m["count"] == m["denominator"] == 0 for m in report["diagnostics"].values())
    assert report["recommendations"] == []
    assert "no complete category tree" in report["not_measured"]["orphan_categories"]
    with pytest.raises(ValueError, match="Unknown source population"):
        audit_catalog([], source_population="guessed")
