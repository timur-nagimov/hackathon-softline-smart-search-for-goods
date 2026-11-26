"""Actual CLI evidence from genuine KSOS rows and labelled synthetic controls."""

import hashlib
import json
import os
import subprocess
import sys
from collections import Counter
from copy import deepcopy
from pathlib import Path
from xml.etree import ElementTree

import pytest
from lxml import html

from search.feed import parse_feed
from search.models import Product, Variant
from search.variant_facets import render_html, variant_facets

FIXTURE = Path(__file__).parent / "fixtures/feed_sample.xml"
KEY = "group:3761"


def cli(index, output, *args, key=KEY):
    return subprocess.run(
        [sys.executable, "-m", "search.variant_facets", "--index", str(index),
         "--product-key", key, "--output", str(output), *args],
        capture_output=True, text=True, check=False, timeout=30,
    )


def write_index(path, product):
    path.write_text(json.dumps([product.to_dict()], ensure_ascii=False), encoding="utf-8")
    return path


@pytest.fixture(scope="module")
def genuine(tmp_path_factory):
    """Genuine fixture rows; no full feed, FTS build or fabricated catalogue rows."""
    path = tmp_path_factory.mktemp("facets-genuine") / "products.json"
    product = next(p for p in parse_feed(FIXTURE) if p.product_key == KEY)
    return write_index(path, product)


def test_a1_genuine_cli_counts_and_sku_bindings(genuine, tmp_path):
    output = tmp_path / "ksos.json"
    source_before, fixture_before = genuine.read_bytes(), FIXTURE.read_bytes()
    result = cli(genuine.parent, output)
    assert result.returncode == 0, result.stderr
    report = json.loads(output.read_text())
    offers = ElementTree.parse(FIXTURE).findall(".//offer[@group_id='3761']")
    assert len(offers) == 31
    assert report["denominators"] == {
        "variant_rows": 31, "unique_skus": 31, "missing_sku_rows": 0,
    }
    assert report["matched_variant_rows"] == report["matched_unique_skus"] == 31
    assert report["source"]["products_sha256"] == hashlib.sha256(source_before).hexdigest()
    assert report["source"]["catalog_date"] == "2026-11-25 14:12"
    expected = Counter()
    for index, (offer, row) in enumerate(zip(offers, report["rows"], strict=True)):
        v = row["variant"]
        params = [{"name": p.get("name"), "value": p.text or "", "unit": p.get("unit")}
                  for p in offer.findall("param")]
        assert row["variant_index"] == index
        assert v["sku"] == offer.get("id")
        assert v["name"] == offer.findtext("name")
        assert v["url"] == offer.findtext("url")
        assert v["price"] == (float(offer.findtext("price") or "0") or None)
        assert v["currency"] == offer.findtext("currencyId")
        assert v["available"] == (offer.get("available") == "true")
        assert v["params"] == params
        assert v["raw_fields"]["fields"].get("sales_notes", []) == [
            p.text or "" for p in offer.findall("sales_notes")]
        expected.update((p["name"], p["value"], p["unit"]) for p in params)
    actual = {(f["name"], b["value"], b["unit"]): b["occurrence_count"]
              for f in report["facets"] for b in f["values"]}
    assert actual == expected
    for facet in report["facets"]:
        missing = [i for i, o in enumerate(offers)
                   if not any(p.get("name") == facet["name"] for p in o.findall("param"))]
        assert facet["missing_variant_indices"] == missing
        for b in facet["values"]:
            rows = {o["variant_index"] for o in b["occurrences"]}
            assert b["variant_row_count"] == b["unique_sku_count"] == len(rows)
    # The exact chosen source value need not correspond to a query interpretation.
    facet = next(f for f in report["facets"] if f["name"] == "Тип лицензии")
    value = facet["values"][0]["value"]
    filtered = tmp_path / "filtered.json"
    result = cli(genuine, filtered, "--param", facet["name"], "--value", value)
    assert result.returncode == 0, result.stderr
    filtered_report = json.loads(filtered.read_text())
    selected = [r for r in report["rows"] if any(
        p["name"] == facet["name"] and p["value"] == value for p in r["variant"]["params"])]
    assert [r["variant"] for r in filtered_report["rows"]] == [r["variant"] for r in selected]
    assert 0 < filtered_report["matched_variant_rows"] == len(selected)
    assert filtered_report["facets"] == report["facets"]
    page_path = tmp_path / "filtered.html"
    assert cli(genuine, page_path, "--param", facet["name"], "--value", value).returncode == 0
    page = html.fromstring(page_path.read_text())
    assert page.xpath("//article//a/@href") == [r["variant"]["url"] for r in selected]
    assert len(page.xpath("//article")) == len(selected)
    assert genuine.read_bytes() == source_before
    assert FIXTURE.read_bytes() == fixture_before


def synthetic():
    """Synthetic repeated, conflicting, unit-sensitive and incomplete evidence."""
    return Product(product_key="group:synthetic", name="Synthetic 18-month licence", variants=[
        Variant(sku="same", name="First", url="https://example.test/first", price=19,
                currency="USD", available=True, params=[
                    {"name": "Term", "value": "18", "unit": "months"},
                    {"name": "Term", "value": "18", "unit": "months"},
                    {"name": "Term", "value": "24", "unit": "months"},
                    {"name": "Term", "value": "18", "unit": None},
                    {"name": "Term", "value": "18", "unit": ""},
                    {"name": "Term", "value": "", "unit": None}],
                raw_fields={"fields": {"sales_notes": ["From 7 seats", "Up to 11 seats"]}}),
        Variant(sku="same", name="Conflicting duplicate", url="https://example.test/second",
                currency="EUR", params=[{"name": "Term", "value": "18", "unit": "months"}]),
        Variant(sku="unique", name="18-month title is not metadata", url="https://example.test/3"),
        Variant(sku="", name="Missing SKU", url="https://example.test/4", params=[
            {"name": "term", "value": "18", "unit": "months"}]),
    ])


def test_a1_pure_repeats_units_missing_and_no_mutation():
    product = synthetic()
    before = deepcopy(product)
    report = variant_facets(product, param="Term", value="18")
    assert product == before
    assert report["denominators"] == {
        "variant_rows": 4, "unique_skus": 2, "missing_sku_rows": 1,
    }
    assert report["matched_variant_rows"] == 2
    assert report["matched_unique_skus"] == 1
    assert [r["variant_index"] for r in report["rows"]] == [0, 1]
    assert [r["matching_parameter_indices"] for r in report["rows"]] == [[0, 1, 3, 4], [0]]
    facet = report["facets"][0]
    assert facet["missing_variant_indices"] == [2, 3]
    assert facet["empty_value_variant_indices"] == [0]
    assert [(b["value"], b["unit"], b["occurrence_count"], b["variant_row_count"],
             b["unique_sku_count"]) for b in facet["values"]] == [
        ("18", "months", 3, 2, 1), ("24", "months", 1, 1, 1),
        ("18", None, 1, 1, 1), ("18", "", 1, 1, 1), ("", None, 1, 1, 1)]
    assert report["duplicate_skus"] == [
        {"sku": "same", "variant_indices": [0, 1], "ambiguous": True}]
    assert all(r["duplicate_sku"] for r in report["rows"])
    assert report["no_parameters_variant_indices"] == [2]
    report["rows"][0]["variant"]["params"][0]["value"] = "mutated report"
    assert product == before


@pytest.mark.parametrize("param,value,indices", [
    ("Term", "18", [0, 1]), ("Term", "", [0]), ("term", "18", [3]),
    ("TERM", "18", []), ("Term", " 18", []), ("Term", "18 months", []),
    ("Срок действия", "18", []), ("Term", "absent", []),
])
def test_a2_exact_cli_membership_and_empty_results(tmp_path, param, value, indices):
    product = synthetic()
    source = write_index(tmp_path / "products.json", product)
    before = source.read_bytes()
    output = tmp_path / "report.json"
    result = cli(source, output, "--param", param, "--value", value, key=product.product_key)
    assert result.returncode == 0, result.stderr
    report = json.loads(output.read_text())
    assert report["matched_variant_rows"] == len(indices)
    assert [r["variant_index"] for r in report["rows"]] == indices
    assert [r["variant"] for r in report["rows"]] == [
        product.variants[i].to_dict() for i in indices]
    page_path = tmp_path / "report.html"
    result = cli(source, page_path, "--param", param, "--value", value, key=product.product_key)
    assert result.returncode == 0, result.stderr
    page = html.fromstring(page_path.read_text())
    assert len(page.xpath("//article")) == len(indices)
    assert f"Matched rows: {len(indices)}" in page.text_content()
    missing = page.xpath("//table[@id='missing']/tbody/tr[td[1]=$name]", name=param)
    assert len(missing) == 1
    expected_missing = sum(not any(p["name"] == param for p in v.params)
                           for v in product.variants)
    assert missing[0].xpath("./td[2]/text()") == [str(expected_missing)]
    assert source.read_bytes() == before


@pytest.mark.parametrize("url,clickable", [
    ("javascript:alert(1)", False), ("data:text/html,<svg onload=x>", False),
    ("file:///tmp/report.html", False), ("//example.test", False),
    ("https://[broken", False), ("https://example.test/\nonload=x", False),
    ("https://example.test/\\evil", False), ("https://user:pass@example.test/", False),
    ('https://example.test/?x="onclick="alert(1)&y=2', True),
])
def test_a2_hostile_html_and_source_conditions(tmp_path, url, clickable):
    product = synthetic()
    product.name = '<img src=x onerror="alert(1)">'
    v = product.variants[0]
    v.url = url
    v.params.append({"name": "</td><script>x</script>", "value": '<svg onload="x">',
                     "unit": '<iframe src="x">'})
    source = write_index(tmp_path / "products.json", product)
    output = tmp_path / "safe.html"
    result = cli(source, output, key=product.product_key)
    assert result.returncode == 0, result.stderr
    page = html.fromstring(output.read_text())
    assert not page.xpath("//script|//img|//svg|//iframe|//*[@onclick or @onload or @onerror]")
    assert page.xpath("//article[1]//a/@href") == ([url] if clickable else [])
    assert product.name in page.text_content()
    assert "</td><script>x</script>" in page.text_content()
    assert "From 7 seats" in page.text_content() and "Up to 11 seats" in page.text_content()
    assert "currency: USD" in page.text_content() and "currency: EUR" in page.text_content()
    assert "unknown / цена по запросу" in page.text_content()
    assert "source available: False" in page.text_content()
    assert "default-src 'none'" in page.xpath("//meta[@http-equiv]/@content")[0]


def test_a2_bounded_html_and_complete_json(tmp_path):
    product = synthetic()
    product.variants[0].params = [{"name": "Synthetic", "value": str(i) + "x" * 3000,
                                   "unit": None} for i in range(103)]
    product.variants = [deepcopy(product.variants[0]) for _ in range(53)]
    source = write_index(tmp_path / "products.json", product)
    output = tmp_path / "bounded.html"
    assert cli(source, output, key=product.product_key).returncode == 0
    page = html.fromstring(output.read_text())
    assert len(page.xpath("//article")) == 50
    assert len(page.xpath("//table[@id='facets']/tbody/tr")) == 100
    assert len(page.xpath("//article[1]//tbody/tr")) == 100
    assert "omitted rows: 3" in page.text_content()
    assert "Facet buckets: 103; displayed: 100; omitted: 3" in page.text_content()
    assert "Parameters: 103; omitted: 3" in page.text_content()
    assert "truncated; complete in JSON" in page.text_content()
    complete = tmp_path / "complete.json"
    assert cli(source, complete, "--limit", "1", key=product.product_key).returncode == 0
    report = json.loads(complete.read_text())
    assert len(report["rows"]) == 53
    assert len(report["rows"][0]["variant"]["params"]) == 103
    assert len(report["facets"][0]["values"]) == 103
    assert report["rows"][0]["variant"] == product.variants[0].to_dict()


@pytest.mark.parametrize("target_kind", ["source", "hardlink", "symlink", "dangling", "existing"])
def test_a2_output_aliases_preserve_all_source_bytes(tmp_path, target_kind):
    product = synthetic()
    source = write_index(tmp_path / "products.json", product)
    output = tmp_path / "alias.json"
    if target_kind == "source":
        output = source
    elif target_kind == "hardlink":
        os.link(source, output)
    elif target_kind == "symlink":
        output.symlink_to(source)
    elif target_kind == "dangling":
        output.symlink_to(tmp_path / "absent.json")
    else:
        output.write_bytes(b"existing document")
    before = source.read_bytes()
    target_before = output.read_bytes() if output.exists() else None
    result = cli(source, output, key=product.product_key)
    assert result.returncode != 0
    assert "new file" in result.stderr
    assert source.read_bytes() == before
    assert (output.read_bytes() if output.exists() else None) == target_before
    assert not (tmp_path / "absent.json").exists()


@pytest.mark.parametrize("args", [
    ["--param", "Term"], ["--value", "18"], ["--limit", "0"], ["--limit", "101"],
    ["--product-key", "missing"],
])
def test_a2_invalid_requests_do_not_create_output(genuine, tmp_path, args):
    output = tmp_path / "never-created.html"
    result = cli(genuine, output, *args)
    assert result.returncode != 0
    assert not output.exists()
    assert "Traceback" not in result.stderr


@pytest.mark.parametrize("payload", ["{", "{}", '[{"product_key":"x","name":"x",'
    '"name":"duplicate"}]', '[{"product_key":"x","name":"x","min_price":NaN}]'])
def test_a2_malformed_index_never_creates_output(tmp_path, payload):
    source = tmp_path / "bad.json"
    source.write_text(payload)
    output = tmp_path / "absent.json"
    assert cli(source, output).returncode != 0
    assert not output.exists()
    assert source.read_text() == payload


def test_a2_empty_family_and_pure_validation():
    report = variant_facets(Product(product_key="empty", name="Empty"), param="Term", value="18")
    assert report["matched_variant_rows"] == 0
    assert report["denominators"]["variant_rows"] == 0
    assert report["facets"] == [{"name": "Term", "missing_variant_indices": [],
                                  "empty_value_variant_indices": [], "values": []}]
    assert "Matched rows: 0" in render_html(report)
    with pytest.raises(ValueError, match="together"):
        variant_facets(synthetic(), param="Term")
