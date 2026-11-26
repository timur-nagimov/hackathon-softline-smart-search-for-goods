"""Exercise the independent population auditor; all catalogue rows here are synthetic."""

import hashlib
import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from search.build import load_products

ROOT = Path(__file__).resolve().parents[1]
AUDITOR = ROOT / "scripts/audit_full_index_fidelity.py"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


@pytest.fixture
def synthetic_audit_inputs(tmp_path):
    """A tiny, novel control to test audit sensitivity, not production field-fidelity evidence."""
    root = ET.Element("yml_catalog", date="2026-11-26 19:00")
    shop = ET.SubElement(root, "shop")
    categories = ET.SubElement(shop, "categories")
    ET.SubElement(categories, "category", id="control-root").text = "Control root"
    ET.SubElement(categories, "category", id="audit-soft", parentId="control-root").text = (
        "Synthetic audit edition"
    )
    offers = ET.SubElement(shop, "offers")
    for sku, kind, price, availability in (
        ("control-zero", "софт", "0", None),
        ("control-positive", "софт", "17.250", "TRUE"),
        ("control-hardware", "электроника", None, "false"),
    ):
        attrs = {"id": sku, "source_extension": "original"}
        if kind == "софт":
            attrs["group_id"] = "audit-soft"
        if availability is not None:
            attrs["available"] = availability
        offer = ET.SubElement(offers, "offer", attrs)
        fields = [
            ("url", "https://example.test/control/?sku=" + sku + "&edition=%2F"),
            ("name", "Synthetic " + sku),
            ("categoryId", "audit-soft" if kind == "софт" else "control-root"),
            ("vendor", "  Программы и лицензии «Control   vendor»  "),
            ("vendorUrl", "https://example.test/vendor/"),
            ("vendorCode", "CONTROL-" + sku),
            ("oldprice", "0"),
            ("future_field", "first"), ("future_field", "second"),
            ("picture", "https://example.test/first.png"),
            ("picture", "https://example.test/second.png"),
            ("sales_notes", "Synthetic terms; not a promotion"),
        ]
        if price is not None:
            fields.extend([("price", price), ("currencyId", "RUB")])
        for tag, value in fields:
            ET.SubElement(offer, tag).text = value
        for name, value, unit in (
            ("Тип продукта", kind, None), ("Capacity", "1", "GB"),
            ("Capacity", "1024", "MB"), ("Capacity", "unspecified", None),
        ):
            param_attrs = {"name": name}
            if unit is not None:
                param_attrs["unit"] = unit
            ET.SubElement(offer, "param", param_attrs).text = value
    feed = tmp_path / "synthetic control.xml"
    ET.ElementTree(root).write(feed, encoding="utf-8", xml_declaration=True)
    output = tmp_path / "control index"
    built = subprocess.run(
        [sys.executable, "-m", "search.build", str(feed), "--output", str(output)],
        cwd=ROOT, capture_output=True, text=True,
    )
    assert built.returncode == 0, built.stderr
    # Resolve the completed generation once, never follow a moving publication pointer.
    products = (output / ".current").resolve() / "products.json"
    hashes = {"feed.xml": digest(feed), "products.json": digest(products)}
    return feed, products, hashes


def run_audit(feed, products, hashes, *extra):
    return subprocess.run(
        [sys.executable, str(AUDITOR), str(feed), str(products),
         "--expected-feed-sha256", hashes["feed.xml"],
         "--expected-products-sha256", hashes["products.json"], *extra],
        cwd=ROOT, capture_output=True, text=True,
    )


def test_a1_population_accounting_and_a2_intended_normalization(synthetic_audit_inputs, tmp_path):
    feed, products, hashes = synthetic_audit_inputs
    report_path = tmp_path / "audit.json"
    result = run_audit(feed, products, hashes, "--expected-offers", "3", "--expected-products", "2",
                       "--output", str(report_path))
    assert result.returncode == 0, result.stderr + result.stdout
    report = json.loads(result.stdout)
    assert report == json.loads(report_path.read_text())
    assert report["status"] == "pass"
    assert report["source_url"] is None  # Synthetic controls never inherit genuine feed provenance.
    assert report["mismatching_checks"] == 0
    assert report["diagnostics"] == []
    assert report["population"]["source_offers"] == report["population"]["index_variants"] == 3
    assert report["population"]["source_products"] == report["population"]["index_products"] == 2
    assert report["population"]["source_parameters"] == 12
    assert report["population"]["source_parameters_with_unit"] == 6
    assert report["population"]["offers_with_repeated_parameter_names"] == 3
    for field in ("parameter.name", "parameter.value", "parameter.unit"):
        assert report["field_counts"][field] == {"compared": 12, "matching": 12, "mismatching": 0}
    for field in ("variant.product_key", "variant.params", "variant.raw.fields.future_field",
                  "variant.raw.attributes.source_extension", "variant.price", "variant.oldprice",
                  "variant.raw.fields.oldprice", "variant.currency", "variant.available"):
        assert report["field_counts"][field] == {"compared": 3, "matching": 3, "mismatching": 0}
    assert report["normalizations"]["price.zero_to_null"] == 1
    assert report["normalizations"]["price.missing_or_blank"] == 1
    assert report["normalizations"]["oldprice.zero_to_null"] == 3
    assert report["normalizations"]["currency.default_RUR"] == 1
    assert report["normalizations"]["availability.missing_to_false"] == 1
    assert report["normalizations"]["product.vendor_cleaned"] == 2
    assert report["normalizations"]["category.group_to_parent"] == 2
    assert {"scripts/audit_full_index_fidelity.py", "src/search/feed.py", "src/search/build.py",
            "src/search/models.py", "knowledge/aliases.yaml"} == set(report["code"]["sha256"])
    for name, path in (("feed.xml", feed), ("products.json", products)):
        assert hashes[name] == digest(path) == report["inputs"][name]["sha256_after"]
        assert hashes[name] == report["inputs"][name]["sha256_before"]


@pytest.mark.parametrize(("path", "value", "diagnostic"), [
    (("params", 2, "unit"), "GB", "variant.params[2].unit"),
    (("params", 1, "value"), "1024", "variant.params[1].value"),
    (("raw_fields", "fields", "future_field", 1), "lost", "variant.raw.fields.future_field[1]"),
    (("raw_fields", "fields", "price", 0), "", "variant.raw.fields.price[0]"),
    (("raw_fields", "attributes", "source_extension"), "lost",
     "variant.raw.attributes.source_extension"),
    (("price",), 0.01, "variant.price"),
    (("oldprice",), 19.0, "variant.oldprice"),
    (("available",), True, "variant.available"),
    (("currency",), "USD", "variant.currency"),
    (("url",), "https://example.test/wrong/", "variant.url"),
    (("name",), "Wrong control", "variant.name"),
])
def test_a2_valid_altered_copy_exact_sku_and_field(
    synthetic_audit_inputs, tmp_path, path, value, diagnostic,
):
    feed, products, hashes = synthetic_audit_inputs
    rows = json.loads(products.read_text())
    variant = rows[0]["variants"][0]
    parent = variant
    for part in path[:-1]:
        parent = parent[part]
    parent[path[-1]] = value
    altered = tmp_path / "altered-valid-control.json"
    altered.write_text(json.dumps(rows, ensure_ascii=False))
    assert len(load_products(altered)) == 2  # The altered control remains a valid model payload.
    altered_hashes = {**hashes, "products.json": digest(altered)}
    result = run_audit(feed, altered, altered_hashes)
    assert result.returncode == 1, result.stderr + result.stdout
    report = json.loads(result.stdout)
    assert report["status"] == "fail"
    assert any(d["sku"] == "control-zero" and d["field"] == diagnostic
               for d in report["diagnostics"]), report["diagnostics"]
    field = diagnostic.split("[")[0]
    assert report["field_counts"][field]["mismatching"] == 1
    assert digest(feed) == hashes["feed.xml"]
    assert digest(products) == hashes["products.json"]
    assert digest(altered) == altered_hashes["products.json"]


@pytest.mark.parametrize("damage", ["missing", "extra", "duplicate", "wrong_group"])
def test_a1_coverage_rejects_missing_extra_duplicate_and_misgrouped_skus(
    synthetic_audit_inputs, tmp_path, damage,
):
    feed, products, hashes = synthetic_audit_inputs
    rows = json.loads(products.read_text())
    if damage == "missing":
        rows[0]["variants"].pop(0)
    elif damage in {"extra", "duplicate"}:
        variant = json.loads(json.dumps(rows[0]["variants"][0]))
        if damage == "extra":
            variant["sku"] = "control-extra"
        rows[0]["variants"].append(variant)
    else:
        rows[0]["product_key"] = "group:wrong-control"
    altered = tmp_path / "altered-coverage.json"
    altered.write_text(json.dumps(rows))
    result = run_audit(feed, altered, {**hashes, "products.json": digest(altered)})
    assert result.returncode == 1, result.stderr + result.stdout
    report = json.loads(result.stdout)
    if damage == "wrong_group":
        assert any(d["sku"] == "control-zero" and d["field"] == "variant.product_key"
                   for d in report["diagnostics"])
        assert report["field_counts"]["coverage.product_multiplicity"]["mismatching"] == 2
    else:
        sku = "control-extra" if damage == "extra" else "control-zero"
        assert any(d["sku"] == sku and d["field"] == "coverage.sku_multiplicity"
                   for d in report["diagnostics"])
        assert report["field_counts"]["coverage.sku_multiplicity"]["mismatching"] == 1
    assert digest(feed) == hashes["feed.xml"] and digest(products) == hashes["products.json"]


def test_a1_hash_gate_and_a2_output_cannot_overwrite_original(synthetic_audit_inputs):
    feed, products, hashes = synthetic_audit_inputs
    result = run_audit(feed, products, {**hashes, "products.json": "0" * 64})
    assert result.returncode == 2 and "SHA-256 mismatch before measurement" in result.stderr
    assert not result.stdout  # Never report coverage for an unverified input.
    result = run_audit(feed, products, hashes, "--output", str(products))
    assert result.returncode == 2 and "must not overwrite" in result.stderr
    assert digest(feed) == hashes["feed.xml"] and digest(products) == hashes["products.json"]


def test_a1_full_population_guard_rejects_sample_claim(synthetic_audit_inputs):
    feed, products, hashes = synthetic_audit_inputs
    result = run_audit(feed, products, hashes, "--expected-offers", "136040",
                       "--expected-products", "12538")
    assert result.returncode == 1
    report = json.loads(result.stdout)
    assert report["field_counts"]["population.expected_offers"]["mismatching"] == 1
    assert report["field_counts"]["population.expected_products"]["mismatching"] == 1


@pytest.mark.parametrize("target", ["feed", "products"])
@pytest.mark.parametrize("alias", ["direct", "hardlink", "symlink", "parent_symlink"])
def test_t1147_a1_output_aliases_preserve_inputs(synthetic_audit_inputs, tmp_path, target, alias):
    feed, products, hashes = synthetic_audit_inputs
    original = feed if target == "feed" else products
    output = tmp_path / "report.json"
    if alias == "direct":
        output = original
    elif alias == "hardlink":
        output.hardlink_to(original)
    elif alias == "symlink":
        output.symlink_to(original)
    else:
        directory = tmp_path / "linked directory"
        directory.symlink_to(original.parent, target_is_directory=True)
        output = directory / original.name
    result = run_audit(feed, products, hashes, "--output", str(output))
    assert result.returncode == 2, result.stderr + result.stdout
    assert "must not overwrite an audited input" in result.stderr
    assert not result.stdout
    assert digest(feed) == hashes["feed.xml"]
    assert digest(products) == hashes["products.json"]
    assert digest(output) == hashes["feed.xml" if target == "feed" else "products.json"]


@pytest.mark.parametrize("empty", ["both", "feed", "products", "variants"])
def test_t1147_a2_empty_population_fails_without_count_guards(
    synthetic_audit_inputs, tmp_path, empty,
):
    original_feed, original_products, original_hashes = synthetic_audit_inputs
    feed, products = tmp_path / "population.xml", tmp_path / "population.json"
    tree = ET.parse(original_feed)
    if empty in {"both", "feed"}:
        tree.getroot().find("shop/offers").clear()
    tree.write(feed, encoding="utf-8", xml_declaration=True)
    rows = json.loads(original_products.read_text())
    if empty in {"both", "products"}:
        rows = []
    elif empty == "variants":
        for row in rows:
            row["variants"] = []
    products.write_text(json.dumps(rows))
    hashes = {"feed.xml": digest(feed), "products.json": digest(products)}
    output = tmp_path / "failed-report.json"
    result = run_audit(feed, products, hashes, "--output", str(output))
    assert result.returncode == 1, result.stderr + result.stdout
    report = json.loads(result.stdout)
    assert report == json.loads(output.read_text())
    assert report["status"] == "fail"
    failed = {d["field"] for d in report["diagnostics"]}
    field = "source_offers" if empty in {"both", "feed"} else (
        "index_products" if empty == "products" else "index_variants"
    )
    assert report["population"][field] == 0
    assert report["field_counts"]["population.nonempty_" + field]["mismatching"] == 1
    assert "population.nonempty_" + field in failed
    assert digest(feed) == hashes["feed.xml"]
    assert digest(products) == hashes["products.json"]
    assert digest(original_feed) == original_hashes["feed.xml"]
    assert digest(original_products) == original_hashes["products.json"]


def test_t1147_a1_a2_nonempty_separate_output_without_count_guards(
    synthetic_audit_inputs, tmp_path,
):
    feed, products, hashes = synthetic_audit_inputs
    output = tmp_path / "separate-report.json"
    output.write_text("previous report must be replaced")
    result = run_audit(feed, products, hashes, "--output", str(output))
    assert result.returncode == 0, result.stderr + result.stdout
    report = json.loads(result.stdout)
    assert report == json.loads(output.read_text())
    assert report["status"] == "pass"
    assert report["diagnostics"] == []
    for field in ("source_offers", "source_products", "index_products", "index_variants"):
        assert report["population"][field] > 0
        assert report["field_counts"]["population.nonempty_" + field]["matching"] == 1
    assert digest(feed) == hashes["feed.xml"]
    assert digest(products) == hashes["products.json"]
